"""Incident handling: creation, SLA clocks, assignment, state changes (rules H1-H12, H19, H20)."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from data.database import Database
from logic import core
from logic.exceptions import ValidationError


class IncidentMixin:
    db: Database

    def suggest_kb(self, text: str, limit: int = 5) -> list[dict[str, Any]]: ...

    def need(self, ok: bool, message: str, rule: str | None = None) -> None:
        if not ok:
            raise ValidationError(message, rule)

    # ------------------------------------------------------------ basics
    def log(self, actor: int | None, action: str, subject: str = "", detail: str = "") -> None:
        self.db.insert("activity_log", {"at": core.stamp(), "actor_id": actor, "action": action, "subject": subject, "detail": detail})

    def notify(self, user_id: int, title: str, body: str = "", link: str = "") -> None:
        self.db.insert("notifications", {"user_id": user_id, "title": title, "body": body, "link": link, "created": core.stamp(), "read": 0})

    def setting(self, key: str, default: str = "") -> str:
        return str(self.db.value("SELECT value FROM settings WHERE key = ?", [key], default))

    def next_number(self, table: str, prefix: str, width: int = 7) -> str:
        n = int(self.db.value(f"SELECT COUNT(*) FROM {table}", [], 0)) + 1
        return f"{prefix}{n:0{width}d}"

    def user(self, uid: int) -> dict[str, Any]:
        row = self.db.row("SELECT * FROM users WHERE id = ?", [uid])
        self.need(row is not None, "Person not found.")
        assert row is not None
        return row

    def is_agent(self, uid: int) -> bool:
        return bool(self.db.value("SELECT 1 FROM users WHERE id = ? AND active = 1 AND role IN ('agent','manager','admin')", [uid], 0))

    def is_manager(self, uid: int) -> bool:
        return bool(self.db.value("SELECT 1 FROM users WHERE id = ? AND active = 1 AND role IN ('manager','admin')", [uid], 0))

    # ------------------------------------------------------------ SLA clocks (H3-H6)
    def sla_overrides(self) -> dict[tuple[int, str], int]:
        return {(r["priority"], r["kind"]): r["minutes"] for r in self.db.rows("SELECT priority, kind, minutes FROM sla_defs")}

    def start_clocks(self, incident_id: int, priority: int, at: str | None = None) -> None:
        over = self.sla_overrides()
        for kind in ("response", "resolution"):
            self.db.insert("sla_clocks", {"incident_id": incident_id, "kind": kind, "target_minutes": core.sla_minutes(priority, kind, over), "started": at or core.stamp()})

    def clocks(self, incident_id: int) -> list[dict[str, Any]]:
        out = []
        for c in self.db.rows("SELECT * FROM sla_clocks WHERE incident_id = ? ORDER BY kind DESC", [incident_id]):
            el = core.clock_elapsed(c["started"], c["paused_minutes"], c["paused_at"], c["stopped"])
            stopped = bool(c["stopped"])
            c["elapsed"] = round(el, 1)
            c["left"] = round(c["target_minutes"] - el, 1)
            c["pct"] = round(min(1.5, el / max(1, c["target_minutes"])) * 100)
            c["status"] = core.clock_status(c["target_minutes"], el, stopped, bool(c["paused_at"]))
            c["label"] = core.fmt_minutes(abs(c["left"])) + (" over" if c["left"] < 0 else " left")
            out.append(c)
        return out

    def _pause(self, incident_id: int) -> None:
        self.db.run("UPDATE sla_clocks SET paused_at = ? WHERE incident_id = ? AND stopped = '' AND paused_at = ''", [core.stamp(), incident_id])

    def _resume(self, incident_id: int) -> None:
        for c in self.db.rows("SELECT * FROM sla_clocks WHERE incident_id = ? AND stopped = '' AND paused_at <> ''", [incident_id]):
            pa = core.parse(c["paused_at"])
            extra = max(0.0, (core.now() - pa).total_seconds() / 60.0) if pa else 0.0
            self.db.update("sla_clocks", c["id"], {"paused_minutes": c["paused_minutes"] + extra, "paused_at": ""})

    def _stop(self, incident_id: int, kind: str) -> None:
        for c in self.db.rows("SELECT * FROM sla_clocks WHERE incident_id = ? AND kind = ? AND stopped = ''", [incident_id, kind]):
            el = core.clock_elapsed(c["started"], c["paused_minutes"], c["paused_at"], "")
            pa = core.parse(c["paused_at"])
            extra = max(0.0, (core.now() - pa).total_seconds() / 60.0) if pa else 0.0
            self.db.update("sla_clocks", c["id"], {"stopped": core.stamp(), "paused_minutes": c["paused_minutes"] + extra, "paused_at": "", "breached": 1 if el > c["target_minutes"] else 0})

    def _restart_resolution(self, incident_id: int) -> None:
        row = self.db.row("SELECT * FROM sla_clocks WHERE incident_id = ? AND kind = 'resolution'", [incident_id])
        if row and row["stopped"]:
            self.db.update("sla_clocks", row["id"], {"stopped": "", "paused_at": ""})

    # ------------------------------------------------------------ assignment (H10)
    def group_members(self, group_id: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT u.id, u.name, g.lead, (SELECT COUNT(*) FROM incidents i WHERE i.assignee_id = u.id AND i.state IN ('new','open','pending')) AS load FROM group_members g JOIN users u ON u.id = g.user_id WHERE g.group_id = ? AND u.active = 1 ORDER BY load, u.name", [group_id])

    def auto_assignee(self, group_id: int) -> int | None:
        members = self.group_members(group_id)
        return members[0]["id"] if members else None

    def route_group(self, category_id: int | None) -> int | None:
        row = self.db.row("SELECT g.id FROM categories c JOIN groups g ON g.name = CASE c.parent WHEN 'Network' THEN 'Network Operations' WHEN 'Hardware' THEN 'Field Support' WHEN 'Email' THEN 'Applications' WHEN 'Software' THEN 'Applications' WHEN 'Security' THEN 'Security Operations' WHEN 'Accounts' THEN 'Identity and Access' ELSE 'Service Desk' END WHERE c.id = ?", [category_id or 0])
        if row:
            return int(row["id"])
        row = self.db.row("SELECT id FROM groups WHERE name = 'Service Desk'")
        return int(row["id"]) if row else None

    # ------------------------------------------------------------ create
    def create_incident(self, actor: int, data: dict[str, Any]) -> dict[str, Any]:
        short = str(data.get("short", "")).strip()
        self.need(len(short) >= 5, "Write a short description of at least 5 characters.")
        caller_id = int(data.get("caller_id") or actor)
        caller = self.user(caller_id)
        if actor != caller_id:
            self.need(self.is_agent(actor), "Only agents can log an incident for someone else.")
        impact = int(data.get("impact") or 3)
        urgency = int(data.get("urgency") or 3)
        self.need(impact in (1, 2, 3) and urgency in (1, 2, 3), "Impact and urgency are 1 (high), 2 (medium) or 3 (low).")
        priority = core.priority_of(impact, urgency, bool(caller["vip"]))
        asset_id = int(data["asset_id"]) if data.get("asset_id") else None
        if asset_id:
            asset = self.db.row("SELECT status FROM assets WHERE id = ?", [asset_id])
            self.need(asset is not None, "Asset not found.")
            self.need(asset is not None and asset["status"] != "retired", "A retired asset cannot be attached to a new incident.", "H20")
        category_id = int(data["category_id"]) if data.get("category_id") else None
        group_id = int(data["group_id"]) if data.get("group_id") else self.route_group(category_id)
        assignee_id = int(data["assignee_id"]) if data.get("assignee_id") else None
        if assignee_id and group_id:
            self.need(bool(self.db.value("SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?", [group_id, assignee_id], 0)), "That person is not in the assignment group.", "H10")
        elif group_id and self.is_agent(actor) and data.get("auto", True):
            assignee_id = self.auto_assignee(group_id) if priority <= 2 else None
        number = self.next_number("incidents", "INC", 7)
        iid = self.db.insert("incidents", {
            "number": number, "short": short, "description": str(data.get("description", "")), "caller_id": caller_id, "category_id": category_id, "asset_id": asset_id,
            "channel": str(data.get("channel", "portal")), "impact": impact, "urgency": urgency, "priority": priority, "state": "new", "group_id": group_id,
            "assignee_id": assignee_id, "major": 1 if priority == 1 else 0, "opened": core.stamp()})
        self.start_clocks(iid, priority)
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": "system", "body": f"Incident opened as P{priority} {core.PRIORITY_NAMES[priority]}" + (" (VIP caller)" if caller["vip"] else ""), "created": core.stamp()})
        self.log(actor, "incident.create", number, short)
        if priority == 1:
            self._major_alert(iid, number, short, group_id)
        if assignee_id:
            self.notify(assignee_id, f"{number} assigned to you", short, f"#/a/incident/{iid}")
        return self.incident(iid)

    def _major_alert(self, iid: int, number: str, short: str, group_id: int | None) -> None:
        targets = {r["id"] for r in self.db.rows("SELECT id FROM users WHERE role IN ('manager','admin') AND active = 1")}
        if group_id:
            targets |= {r["user_id"] for r in self.db.rows("SELECT user_id FROM group_members WHERE group_id = ? AND lead = 1", [group_id])}
        for uid in targets:
            self.notify(uid, f"MAJOR INCIDENT {number}", short, f"#/a/incident/{iid}")

    # ------------------------------------------------------------ read
    _SELECT = ("SELECT i.*, c.name AS caller, c.vip AS caller_vip, c.department AS caller_dept, c.location AS caller_location, a.name AS assignee, g.name AS group_name, "
               "cat.name AS category, cat.color AS category_color, ast.name AS asset, ast.tag AS asset_tag, p.number AS problem_number "
               "FROM incidents i JOIN users c ON c.id = i.caller_id LEFT JOIN users a ON a.id = i.assignee_id LEFT JOIN groups g ON g.id = i.group_id "
               "LEFT JOIN categories cat ON cat.id = i.category_id LEFT JOIN assets ast ON ast.id = i.asset_id LEFT JOIN problems p ON p.id = i.problem_id ")

    def _decorate(self, row: dict[str, Any]) -> dict[str, Any]:
        row["priority_name"] = core.PRIORITY_NAMES[row["priority"]]
        row["priority_color"] = core.PRIORITY_COLORS[row["priority"]]
        res = [c for c in self.clocks(row["id"]) if c["kind"] == "resolution"]
        row["sla"] = res[0]["status"] if res else "ok"
        row["sla_left"] = res[0]["label"] if res else ""
        row["sla_left_min"] = res[0]["left"] if res else None
        row["sla_pct"] = res[0]["pct"] if res else 0
        row["next_states"] = core.next_states(row["state"])
        return row

    def canned_replies(self) -> list[dict[str, Any]]:
        """The stock replies an agent can drop into a ticket in one click."""
        return self.db.rows("SELECT id, title, body FROM canned_replies ORDER BY title")

    def incident(self, iid: int) -> dict[str, Any]:
        row = self.db.row(self._SELECT + "WHERE i.id = ?", [iid])
        self.need(row is not None, "Incident not found.")
        assert row is not None
        row = self._decorate(row)
        row["clocks"] = self.clocks(iid)
        row["updates"] = self.db.rows("SELECT u.*, p.name AS author, p.role AS author_role FROM incident_updates u JOIN users p ON p.id = u.author_id WHERE u.incident_id = ? ORDER BY u.created DESC, u.id DESC", [iid])
        row["children"] = self.db.rows("SELECT id, number, short, state, priority FROM incidents WHERE parent_id = ?", [iid])
        row["survey"] = self.db.row("SELECT score, comment FROM surveys WHERE incident_id = ?", [iid])
        row["related_kb"] = self.suggest_kb(row["short"] + " " + row["description"], 4)
        row["canned"] = self.canned_replies()
        return row

    def incidents(self, state: str = "", mine_user: int = 0, assignee: int = 0, group: int = 0, priority: int = 0, text: str = "", caller: int = 0, limit: int = 300, sla: str = "") -> list[dict[str, Any]]:
        where, args = ["1=1"], []
        if state == "active":
            where.append("i.state IN ('new','open','pending')")
        elif state == "open":
            where.append("i.state <> 'solved'")
        elif state:
            where.append("i.state = ?")
            args.append(state)
        if assignee:
            where.append("i.assignee_id = ?")
            args.append(assignee)
        if mine_user:
            where.append("i.assignee_id = ?")
            args.append(mine_user)
        if group:
            where.append("i.group_id = ?")
            args.append(group)
        if priority:
            where.append("i.priority = ?")
            args.append(priority)
        if caller:
            where.append("i.caller_id = ?")
            args.append(caller)
        if text:
            where.append("(i.short LIKE ? OR i.number LIKE ? OR i.description LIKE ?)")
            args += [f"%{text}%"] * 3
        rows = self.db.rows(self._SELECT + "WHERE " + " AND ".join(where) + " ORDER BY i.priority, i.opened DESC LIMIT ?", [*args, limit])
        rows = [self._decorate(r) for r in rows]
        if sla:
            rows = [r for r in rows if r["sla"] == sla]
        return rows

    # ------------------------------------------------------------ change
    def comment(self, actor: int, iid: int, body: str, kind: str = "work_note") -> dict[str, Any]:
        inc = self.incident(iid)
        body = body.strip()
        self.need(len(body) > 0, "Write something first.")
        if kind == "work_note":
            self.need(self.is_agent(actor), "Only agents can add work notes.")
        else:
            self.need(self.is_agent(actor) or actor == inc["caller_id"], "Only the caller or an agent can comment.")
        self.need(not (inc["state"] == "solved" and inc["stage"] in ("closed", "canceled")), "This incident is closed.")
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": kind, "body": body, "created": core.stamp()})
        if kind == "comment" and self.is_agent(actor) and not inc["first_response"]:
            self.db.update("incidents", iid, {"first_response": core.stamp()})
            self._stop(iid, "response")
        if kind == "comment":
            target = inc["caller_id"] if actor != inc["caller_id"] else inc["assignee_id"]
            if target:
                self.notify(target, f"New comment on {inc['number']}", body[:120], f"#/p/ticket/{iid}" if target == inc["caller_id"] else f"#/a/incident/{iid}")
            if actor == inc["caller_id"] and inc["stage"] == "on_hold" and inc["hold_reason"] == "awaiting_caller":
                self.set_state(actor, iid, "open", note="Caller replied")
        return self.incident(iid)

    def assign(self, actor: int, iid: int, group_id: int | None, assignee_id: int | None) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can assign incidents.")
        inc = self.incident(iid)
        self.need(not (inc["state"] == "solved" and inc["stage"] in ("closed", "canceled")), "This incident is closed.")
        group_id = group_id or inc["group_id"]
        if assignee_id:
            self.need(bool(self.db.value("SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?", [group_id, assignee_id], 0)), "That person is not in the assignment group.", "H10")
        changes: dict[str, Any] = {"group_id": group_id, "assignee_id": assignee_id}
        self.db.update("incidents", iid, changes)
        who = self.user(assignee_id)["name"] if assignee_id else "nobody yet"
        gname = self.db.value("SELECT name FROM groups WHERE id = ?", [group_id], "")
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": "system", "body": f"Assigned to {gname} / {who}", "created": core.stamp()})
        if assignee_id:
            self.notify(assignee_id, f"{inc['number']} assigned to you", inc["short"], f"#/a/incident/{iid}")
        self.log(actor, "incident.assign", inc["number"], f"{gname} / {who}")
        return self.incident(iid)

    def auto_assign(self, actor: int, iid: int) -> dict[str, Any]:
        inc = self.incident(iid)
        self.need(bool(inc["group_id"]), "Pick an assignment group first.")
        who = self.auto_assignee(int(inc["group_id"]))
        self.need(who is not None, "That group has no members.")
        return self.assign(actor, iid, int(inc["group_id"]), who)

    def set_state(self, actor: int, iid: int, state: str = "", reason: str = "", code: str = "", notes: str = "", note: str = "", cancel: bool = False) -> dict[str, Any]:
        """Move a ticket between the four states people see, keeping the finer meaning in `stage`."""
        inc = self.incident(iid)
        is_caller = actor == inc["caller_id"]
        if cancel:
            self.need(inc["state"] != "solved", "This incident is already solved.")
            self.need(is_caller or self.is_agent(actor), "Only the caller or an agent can cancel it.")
            self.need(len(note.strip()) >= 5, "Say why it is being cancelled.", "H7")
            state, stage = "solved", "canceled"
        else:
            allowed = core.next_states(inc["state"])
            self.need(state in allowed, f"An incident that is {inc['state']} cannot move to {state}.")
            stage = core.STAGE_OF.get(state, "")
        if state == "open" and inc["state"] == "solved":
            self.need(is_caller or self.is_agent(actor), "Only the caller or an agent can reopen.")
            window = int(self.setting("auto_close_days", "3"))
            res = core.parse(inc["resolved"])
            self.need(res is None or core.now() - res <= timedelta(days=window), f"The reopen window of {window} days has passed.", "H9")
        elif stage == "canceled":
            pass
        elif state == "open":
            self.need(self.is_agent(actor) or (is_caller and inc["stage"] == "on_hold" and inc["hold_reason"] == "awaiting_caller"), "Only agents can change the state.")
        else:
            self.need(self.is_agent(actor), "Only agents can change the state.")
        upd: dict[str, Any] = {"state": state, "stage": stage}
        if state == "pending":
            self.need(reason in core.HOLD_REASONS, "Choose why it is on hold.", "H8")
            self.need(inc["priority"] != 1, "A P1 incident cannot be put on hold.", "H8")
            upd["hold_reason"] = reason
            self._pause(iid)
        else:
            upd["hold_reason"] = ""
            if inc["stage"] == "on_hold":
                self._resume(iid)
        if state == "open":
            if not inc["first_response"] and self.is_agent(actor):
                upd["first_response"] = core.stamp()
                self._stop(iid, "response")
            if inc["state"] == "solved":
                upd["resolved"] = ""
                upd["reopen_count"] = inc["reopen_count"] + 1
                self._restart_resolution(iid)
            if not inc["assignee_id"] and self.is_agent(actor) and self.db.value("SELECT 1 FROM group_members WHERE group_id = ? AND user_id = ?", [inc["group_id"] or 0, actor], 0):
                upd["assignee_id"] = actor
        if stage == "resolved":
            self.need(code.strip() != "" and len(notes.strip()) >= 5, "A resolution code and resolution notes are required.", "H7")
            upd.update({"resolved": core.stamp(), "resolution_code": code, "resolution_notes": notes.strip()})
            if not inc["first_response"]:
                upd["first_response"] = core.stamp()
                self._stop(iid, "response")
            self._stop(iid, "resolution")
            for ch in self.db.rows("SELECT id FROM incidents WHERE parent_id = ? AND state <> 'solved'", [iid]):
                self._cascade_resolve(ch["id"], actor, code, f"Resolved with parent {inc['number']}")
            self.notify(inc["caller_id"], f"{inc['number']} was solved", notes.strip()[:140], f"#/p/ticket/{iid}")
        if stage == "canceled":
            upd.update({"resolved": core.stamp(), "resolution_code": "canceled", "resolution_notes": note.strip()})
            self._stop(iid, "resolution")
        self.db.update("incidents", iid, upd)
        extra = f" ({reason.replace('_', ' ')})" if reason else ""
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": "system", "body": f"State changed to {state}{extra}" + (f": {note}" if note else ""), "created": core.stamp()})
        self.log(actor, "incident.state", inc["number"], state)
        return self.incident(iid)

    def _cascade_resolve(self, iid: int, actor: int, code: str, notes: str) -> None:
        self.db.update("incidents", iid, {"state": "solved", "stage": "resolved", "resolved": core.stamp(), "resolution_code": code, "resolution_notes": notes, "hold_reason": ""})
        self._stop(iid, "response")
        self._stop(iid, "resolution")
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": "system", "body": notes, "created": core.stamp()})

    def set_priority(self, actor: int, iid: int, impact: int, urgency: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can change the priority.")
        inc = self.incident(iid)
        self.need(impact in (1, 2, 3) and urgency in (1, 2, 3), "Impact and urgency are 1, 2 or 3.")
        pr = core.priority_of(impact, urgency, bool(inc["caller_vip"]))
        self.db.update("incidents", iid, {"impact": impact, "urgency": urgency, "priority": pr, "major": 1 if pr == 1 else inc["major"]})
        over = self.sla_overrides()
        for c in self.db.rows("SELECT id, kind FROM sla_clocks WHERE incident_id = ? AND stopped = ''", [iid]):
            self.db.update("sla_clocks", c["id"], {"target_minutes": core.sla_minutes(pr, c["kind"], over)})
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": "system", "body": f"Priority changed from P{inc['priority']} to P{pr}", "created": core.stamp()})
        if pr == 1 and inc["priority"] != 1:
            self._major_alert(iid, inc["number"], inc["short"], inc["group_id"])
        self.log(actor, "incident.priority", inc["number"], f"P{pr}")
        return self.incident(iid)

    def link_parent(self, actor: int, iid: int, parent_id: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can link incidents.")
        self.need(iid != parent_id, "An incident cannot be its own parent.")
        parent = self.incident(parent_id)
        self.need(parent["parent_id"] is None, "That incident is already a child.")
        self.db.update("incidents", iid, {"parent_id": parent_id})
        self.db.insert("incident_updates", {"incident_id": iid, "author_id": actor, "kind": "system", "body": f"Linked to parent {parent['number']}", "created": core.stamp()})
        return self.incident(iid)

    def auto_close(self) -> int:
        """H9: close incidents that were resolved more than auto_close_days ago."""
        days = int(self.setting("auto_close_days", "3"))
        limit = core.stamp(core.now() - timedelta(days=days))
        rows = self.db.rows("SELECT id, number FROM incidents WHERE state = 'solved' AND stage = 'resolved' AND resolved <> '' AND resolved < ?", [limit])
        for r in rows:
            self.db.update("incidents", r["id"], {"stage": "closed", "closed": core.stamp()})
            self.db.insert("incident_updates", {"incident_id": r["id"], "author_id": 1, "kind": "system", "body": f"Closed automatically after {days} days", "created": core.stamp()})
        return len(rows)

    def rate(self, actor: int, iid: int, score: int, comment: str = "") -> dict[str, Any]:
        inc = self.incident(iid)
        self.need(actor == inc["caller_id"], "Only the caller can rate this incident.", "H19")
        self.need(inc["state"] == "solved", "You can rate it after it is resolved.", "H19")
        self.need(inc["survey"] is None, "You already rated this incident.", "H19")
        self.need(1 <= score <= 5, "The score is 1 to 5.")
        self.db.insert("surveys", {"incident_id": iid, "user_id": actor, "score": score, "comment": comment.strip(), "created": core.stamp()})
        return self.incident(iid)
