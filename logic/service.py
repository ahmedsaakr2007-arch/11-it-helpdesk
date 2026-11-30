"""Requests and approvals, changes, problems, knowledge, assets (rules H13-H18, H20)."""

from __future__ import annotations

import re
from typing import Any

from data.database import Database
from logic import core
from logic.exceptions import ValidationError


class ServiceMixin:
    db: Database

    # helpers supplied by IncidentMixin (declared for the type checker)
    def need(self, ok: bool, message: str, rule: str | None = None) -> None: ...
    def log(self, actor: int | None, action: str, subject: str = "", detail: str = "") -> None: ...
    def notify(self, user_id: int, title: str, body: str = "", link: str = "") -> None: ...
    def next_number(self, table: str, prefix: str, width: int = 7) -> str: ...
    def user(self, uid: int) -> dict[str, Any]: ...
    def is_agent(self, uid: int) -> bool: ...
    def is_manager(self, uid: int) -> bool: ...
    def setting(self, key: str, default: str = "") -> str: ...

    # ============================================================ catalog and requests (H14, H15)
    def catalog(self, text: str = "") -> list[dict[str, Any]]:
        where, args = "WHERE c.active = 1", []
        if text:
            where += " AND (c.name LIKE ? OR c.description LIKE ?)"
            args = [f"%{text}%", f"%{text}%"]
        return self.db.rows(f"SELECT c.*, g.name AS group_name FROM catalog_items c LEFT JOIN groups g ON g.id = c.fulfil_group_id {where} ORDER BY c.popular DESC, c.category, c.name", args)

    def place_request(self, actor: int, items: list[dict[str, Any]], justification: str = "", for_user: int | None = None) -> dict[str, Any]:
        self.need(len(items) > 0, "Add at least one item to the cart.")
        requester = self.user(actor)
        lines, total, approval = [], 0.0, False
        for it in items:
            cat = self.db.row("SELECT * FROM catalog_items WHERE id = ? AND active = 1", [int(it.get("catalog_id", 0))])
            self.need(cat is not None, "That catalog item is not available.")
            assert cat is not None
            qty = int(it.get("qty") or 1)
            self.need(1 <= qty <= 20, "Quantity is 1 to 20.")
            total += cat["price"] * qty
            approval = approval or bool(cat["needs_approval"])
            lines.append((cat, qty))
        if approval:
            self.need(len(justification.strip()) >= 5, "Tell your manager why you need it (at least 5 characters).", "H14")
        group_id = lines[0][0]["fulfil_group_id"]
        days = max(c["delivery_days"] for c, _ in lines)
        rid = self.db.insert("requests", {"number": self.next_number("requests", "REQ", 7), "requester_id": actor, "for_user_id": for_user, "state": "awaiting_approval" if approval else "approved",
                                          "opened": core.stamp(), "due": core.stamp(core.now() + __import__("datetime").timedelta(days=days)), "total": round(total, 2), "justification": justification.strip(), "group_id": group_id})
        for cat, qty in lines:
            self.db.insert("request_items", {"request_id": rid, "catalog_id": cat["id"], "qty": qty, "price": cat["price"], "state": "pending"})
        number = self.db.value("SELECT number FROM requests WHERE id = ?", [rid], "")
        if approval:
            approvers = []
            if requester["manager_id"]:
                approvers.append(int(requester["manager_id"]))
            if total > core.REQUEST_LIMIT:
                boss = self.db.row("SELECT id FROM users WHERE role = 'manager' AND active = 1 ORDER BY id")
                if boss and boss["id"] not in approvers:
                    approvers.append(int(boss["id"]))
            self.need(len(approvers) > 0, "You have no manager on file to approve this.")
            for a in approvers:
                self.db.insert("approvals", {"subject": "request", "subject_id": rid, "approver_id": a, "state": "requested", "created": core.stamp()})
                self.notify(a, f"Approval needed for {number}", f"{requester['name']} requests ${total:.2f}", f"#/a/approvals")
        self.log(actor, "request.create", number, f"${total:.2f}")
        return self.request(rid)

    _REQ = ("SELECT r.*, u.name AS requester, u.department AS requester_dept, g.name AS group_name, a.name AS assignee FROM requests r JOIN users u ON u.id = r.requester_id "
            "LEFT JOIN groups g ON g.id = r.group_id LEFT JOIN users a ON a.id = r.assignee_id ")

    def request(self, rid: int) -> dict[str, Any]:
        row = self.db.row(self._REQ + "WHERE r.id = ?", [rid])
        self.need(row is not None, "Request not found.")
        assert row is not None
        row["items"] = self.db.rows("SELECT i.*, c.name, c.icon, c.category FROM request_items i JOIN catalog_items c ON c.id = i.catalog_id WHERE i.request_id = ?", [rid])
        row["approvals"] = self.db.rows("SELECT a.*, u.name AS approver FROM approvals a JOIN users u ON u.id = a.approver_id WHERE a.subject = 'request' AND a.subject_id = ? ORDER BY a.id", [rid])
        return row

    def requests(self, requester: int = 0, state: str = "", group: int = 0) -> list[dict[str, Any]]:
        where, args = ["1=1"], []
        if requester:
            where.append("r.requester_id = ?")
            args.append(requester)
        if state == "open":
            where.append("r.state IN ('submitted','awaiting_approval','approved','in_progress')")
        elif state:
            where.append("r.state = ?")
            args.append(state)
        if group:
            where.append("r.group_id = ?")
            args.append(group)
        rows = self.db.rows(self._REQ + "WHERE " + " AND ".join(where) + " ORDER BY r.opened DESC LIMIT 300", args)
        for r in rows:
            r["item_names"] = ", ".join(x["name"] for x in self.db.rows("SELECT c.name FROM request_items i JOIN catalog_items c ON c.id = i.catalog_id WHERE i.request_id = ?", [r["id"]]))
        return rows

    def cancel_request(self, actor: int, rid: int) -> dict[str, Any]:
        r = self.request(rid)
        self.need(actor == r["requester_id"] or self.is_agent(actor), "Only the requester or an agent can cancel.")
        self.need(r["state"] in ("submitted", "awaiting_approval", "approved"), "Work has started, so it cannot be canceled now.")
        self.db.update("requests", rid, {"state": "canceled", "closed": core.stamp()})
        self.db.run("UPDATE request_items SET state = 'canceled' WHERE request_id = ?", [rid])
        self.db.run("UPDATE approvals SET state = 'rejected', decided = ?, comment = 'Request canceled' WHERE subject = 'request' AND subject_id = ? AND state = 'requested'", [core.stamp(), rid])
        return self.request(rid)

    def start_request(self, actor: int, rid: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can work on requests.")
        r = self.request(rid)
        self.need(r["state"] == "approved", "A request must be approved before work starts.", "H14")
        self.db.update("requests", rid, {"state": "in_progress", "assignee_id": actor})
        self.db.run("UPDATE request_items SET state = 'in_progress' WHERE request_id = ? AND state = 'pending'", [rid])
        return self.request(rid)

    def complete_item(self, actor: int, item_id: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can complete items.")
        it = self.db.row("SELECT * FROM request_items WHERE id = ?", [item_id])
        self.need(it is not None, "Item not found.")
        assert it is not None
        r = self.request(it["request_id"])
        self.need(r["state"] == "in_progress", "Start the request first.")
        self.db.update("request_items", item_id, {"state": "done"})
        left = self.db.value("SELECT COUNT(*) FROM request_items WHERE request_id = ? AND state NOT IN ('done','canceled')", [r["id"]], 0)
        if left == 0:                                       # H15
            self.db.update("requests", r["id"], {"state": "fulfilled", "closed": core.stamp()})
            self.notify(r["requester_id"], f"{r['number']} is fulfilled", "Everything you asked for is ready.", f"#/p/request/{r['id']}")
        return self.request(r["id"])

    # ============================================================ approvals
    def my_approvals(self, uid: int, state: str = "requested") -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT a.*, u.name AS approver FROM approvals a JOIN users u ON u.id = a.approver_id WHERE a.approver_id = ? AND a.state = ? ORDER BY a.created DESC", [uid, state])
        for a in rows:
            if a["subject"] == "request":
                r = self.db.row("SELECT r.number, r.total, r.justification, u.name AS who FROM requests r JOIN users u ON u.id = r.requester_id WHERE r.id = ?", [a["subject_id"]])
                a["title"] = f"{r['number']} from {r['who']}" if r else "Request"
                a["detail"] = (f"${r['total']:.2f}. {r['justification']}" if r else "")
            else:
                c = self.db.row("SELECT c.number, c.title, c.risk, c.kind FROM changes c WHERE c.id = ?", [a["subject_id"]])
                a["title"] = f"{c['number']}: {c['title']}" if c else "Change"
                a["detail"] = f"{c['kind']} change, {c['risk']} risk" if c else ""
        return rows

    def decide(self, actor: int, approval_id: int, approve: bool, comment: str = "") -> dict[str, Any]:
        a = self.db.row("SELECT * FROM approvals WHERE id = ?", [approval_id])
        self.need(a is not None, "Approval not found.")
        assert a is not None
        self.need(a["approver_id"] == actor, "This approval is for someone else.")
        self.need(a["state"] == "requested", "This was already decided.")
        if not approve:
            self.need(len(comment.strip()) >= 3, "Say why you reject it.")
        self.db.update("approvals", approval_id, {"state": "approved" if approve else "rejected", "comment": comment.strip(), "decided": core.stamp()})
        self.log(actor, "approval." + ("approve" if approve else "reject"), f"{a['subject']} {a['subject_id']}", comment.strip())
        if a["subject"] == "request":
            r = self.request(a["subject_id"])
            if not approve:                                   # H15
                self.db.update("requests", r["id"], {"state": "rejected", "closed": core.stamp()})
                self.db.run("UPDATE request_items SET state = 'canceled' WHERE request_id = ?", [r["id"]])
                self.db.run("UPDATE approvals SET state = 'rejected', decided = ?, comment = 'Another approver rejected' WHERE subject = 'request' AND subject_id = ? AND state = 'requested'", [core.stamp(), r["id"]])
                self.notify(r["requester_id"], f"{r['number']} was rejected", comment.strip(), f"#/p/request/{r['id']}")
            elif self.db.value("SELECT COUNT(*) FROM approvals WHERE subject = 'request' AND subject_id = ? AND state <> 'approved'", [r["id"]], 0) == 0:
                self.db.update("requests", r["id"], {"state": "approved"})
                self.notify(r["requester_id"], f"{r['number']} was approved", "It goes to fulfilment now.", f"#/p/request/{r['id']}")
            return self.request(r["id"])
        ch = self.change(a["subject_id"])
        if not approve:
            self.db.update("changes", ch["id"], {"state": "draft", "outcome": "Rejected: " + comment.strip()})
            self.notify(ch["requester_id"], f"{ch['number']} was rejected", comment.strip(), f"#/a/change/{ch['id']}")
        elif self.db.value("SELECT COUNT(*) FROM approvals WHERE subject = 'change' AND subject_id = ? AND state = 'approved'", [ch["id"]], 0) >= core.approvals_needed(ch["kind"], ch["risk"]):
            self.db.update("changes", ch["id"], {"state": "scheduled"})
            self.notify(ch["requester_id"], f"{ch['number']} is authorized", "It is scheduled.", f"#/a/change/{ch['id']}")
        return self.change(ch["id"])

    # ============================================================ changes (H16, H17)
    _CHG = ("SELECT c.*, u.name AS requester, a.name AS assignee, g.name AS group_name, s.name AS asset FROM changes c JOIN users u ON u.id = c.requester_id "
            "LEFT JOIN users a ON a.id = c.assignee_id LEFT JOIN groups g ON g.id = c.group_id LEFT JOIN assets s ON s.id = c.asset_id ")

    def changes(self, state: str = "", kind: str = "") -> list[dict[str, Any]]:
        where, args = ["1=1"], []
        if state == "open":
            where.append("c.state NOT IN ('closed','canceled')")
        elif state:
            where.append("c.state = ?")
            args.append(state)
        if kind:
            where.append("c.kind = ?")
            args.append(kind)
        return self.db.rows(self._CHG + "WHERE " + " AND ".join(where) + " ORDER BY CASE WHEN c.start_at = '' THEN 1 ELSE 0 END, c.start_at DESC LIMIT 300", args)

    def change(self, cid: int) -> dict[str, Any]:
        row = self.db.row(self._CHG + "WHERE c.id = ?", [cid])
        self.need(row is not None, "Change not found.")
        assert row is not None
        row["tasks"] = self.db.rows("SELECT t.*, u.name AS assignee FROM change_tasks t LEFT JOIN users u ON u.id = t.assignee_id WHERE t.change_id = ? ORDER BY t.position, t.id", [cid])
        row["approvals"] = self.db.rows("SELECT a.*, u.name AS approver FROM approvals a JOIN users u ON u.id = a.approver_id WHERE a.subject = 'change' AND a.subject_id = ? ORDER BY a.id", [cid])
        row["needed"] = core.approvals_needed(row["kind"], row["risk"])
        row["conflicts"] = self.change_conflicts(row)
        return row

    def change_conflicts(self, ch: dict[str, Any]) -> list[str]:
        out: list[str] = []
        if not (ch["start_at"] and ch["end_at"]):
            return out
        if ch["asset_id"]:
            for o in self.db.rows("SELECT number, start_at, end_at FROM changes WHERE asset_id = ? AND id <> ? AND state NOT IN ('closed','canceled','draft')", [ch["asset_id"], ch["id"]]):
                if core.windows_overlap(ch["start_at"], ch["end_at"], o["start_at"], o["end_at"]):
                    out.append(f"Overlaps {o['number']} on the same asset")
        fs, fe = self.setting("freeze_start"), self.setting("freeze_end")
        if fs and fe and ch["kind"] != "emergency" and core.windows_overlap(ch["start_at"], ch["end_at"], fs + " 00:00", fe + " 23:59"):
            out.append(f"Inside the change freeze {fs} to {fe}")
        return out

    def save_change(self, actor: int, data: dict[str, Any], cid: int | None = None) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can plan changes.")
        title = str(data.get("title", "")).strip()
        self.need(len(title) >= 5, "Give the change a title of at least 5 characters.")
        kind, risk = str(data.get("kind", "normal")), str(data.get("risk", "moderate"))
        self.need(kind in ("standard", "normal", "emergency") and risk in core.RISK_LEVELS, "Choose a type and a risk.")
        start, end = str(data.get("start_at", "")), str(data.get("end_at", ""))
        if start and end:
            s, e = core.parse(start), core.parse(end)
            self.need(s is not None and e is not None, "Dates look like 2026-12-05 22:00.")
            assert s is not None and e is not None
            self.need(e > s, "The change must end after it starts.", "H17")
        vals = {"title": title, "description": str(data.get("description", "")), "kind": kind, "risk": risk, "group_id": data.get("group_id") or None, "assignee_id": data.get("assignee_id") or None,
                "asset_id": data.get("asset_id") or None, "start_at": start, "end_at": end, "backout_plan": str(data.get("backout_plan", "")), "test_plan": str(data.get("test_plan", ""))}
        if cid is None:
            vals.update({"number": self.next_number("changes", "CHG", 7), "requester_id": actor, "state": "draft", "opened": core.stamp()})
            cid = self.db.insert("changes", vals)
            self.log(actor, "change.create", vals["number"], title)
        else:
            cur = self.change(cid)
            self.need(cur["state"] in ("draft", "assess"), "A change can only be edited before it is authorized.")
            self.db.update("changes", cid, vals)
        return self.change(cid)

    def add_task(self, actor: int, cid: int, title: str, assignee_id: int | None = None) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can add tasks.")
        self.need(len(title.strip()) >= 3, "Describe the task.")
        pos = int(self.db.value("SELECT COUNT(*) FROM change_tasks WHERE change_id = ?", [cid], 0))
        self.db.insert("change_tasks", {"change_id": cid, "title": title.strip(), "assignee_id": assignee_id, "done": 0, "position": pos})
        return self.change(cid)

    def toggle_task(self, actor: int, task_id: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can tick tasks.")
        t = self.db.row("SELECT * FROM change_tasks WHERE id = ?", [task_id])
        self.need(t is not None, "Task not found.")
        assert t is not None
        self.db.update("change_tasks", task_id, {"done": 0 if t["done"] else 1})
        return self.change(t["change_id"])

    def advance_change(self, actor: int, cid: int, target: str = "", outcome: str = "") -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can move a change.")
        ch = self.change(cid)
        state = ch["state"]
        if target == "canceled":
            self.need(state not in ("closed", "canceled"), "Already finished.")
            self.db.update("changes", cid, {"state": "canceled"})
            return self.change(cid)
        if state == "draft":
            self.need(bool(ch["start_at"] and ch["end_at"]), "Set the planned start and end first.")
            if ch["risk"] == "high":
                self.need(len(ch["backout_plan"].strip()) >= 10 and len(ch["test_plan"].strip()) >= 10, "High risk changes need a backout plan and a test plan.", "H16")
            self.need(not ch["conflicts"], "; ".join(ch["conflicts"]), "H17")
            if ch["kind"] == "standard":
                self.db.update("changes", cid, {"state": "scheduled"})
            else:
                self.db.update("changes", cid, {"state": "authorize"})
                self._request_cab(actor, ch)
        elif state == "assess":
            self.db.update("changes", cid, {"state": "authorize"})
            self._request_cab(actor, ch)
        elif state == "authorize":
            self.need(False, "Waiting for the approvers. Approvals move it on.", "H16")
        elif state == "scheduled":
            self.db.update("changes", cid, {"state": "implement"})
        elif state == "implement":
            self.need(all(t["done"] for t in ch["tasks"]), "Finish every task before review.")
            self.db.update("changes", cid, {"state": "review"})
        elif state == "review":
            self.need(len(outcome.strip()) >= 3, "Write the outcome (successful, partial or failed).")
            self.db.update("changes", cid, {"state": "closed", "outcome": outcome.strip()})
        else:
            self.need(False, "This change is finished.")
        self.log(actor, "change.advance", ch["number"], target or state)
        return self.change(cid)

    def _request_cab(self, actor: int, ch: dict[str, Any]) -> None:
        pool = [r["id"] for r in self.db.rows("SELECT id FROM users WHERE role IN ('manager','admin') AND active = 1 AND id <> ? ORDER BY id", [ch["requester_id"]])]
        need = core.approvals_needed(ch["kind"], ch["risk"])
        for uid in pool[:max(need, 1) + (1 if need == 2 else 0)]:
            self.db.insert("approvals", {"subject": "change", "subject_id": ch["id"], "approver_id": uid, "state": "requested", "created": core.stamp()})
            self.notify(uid, f"CAB approval: {ch['number']}", ch["title"], "#/a/approvals")

    # ============================================================ problems (H13)
    def problems(self, state: str = "") -> list[dict[str, Any]]:
        where = "WHERE p.state = ?" if state else ""
        rows = self.db.rows("SELECT p.*, g.name AS group_name, a.name AS assignee, (SELECT COUNT(*) FROM incidents i WHERE i.problem_id = p.id) AS incidents FROM problems p LEFT JOIN groups g ON g.id = p.group_id LEFT JOIN users a ON a.id = p.assignee_id " + where + " ORDER BY p.priority, p.opened DESC", [state] if state else [])
        return rows

    def problem(self, pid: int) -> dict[str, Any]:
        row = self.db.row("SELECT p.*, g.name AS group_name, a.name AS assignee FROM problems p LEFT JOIN groups g ON g.id = p.group_id LEFT JOIN users a ON a.id = p.assignee_id WHERE p.id = ?", [pid])
        self.need(row is not None, "Problem not found.")
        assert row is not None
        row["incidents"] = self.db.rows("SELECT id, number, short, state, priority, opened FROM incidents WHERE problem_id = ? ORDER BY opened DESC", [pid])
        return row

    def create_problem(self, actor: int, title: str, description: str = "", incident_ids: list[int] | None = None, group_id: int | None = None) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can open problems.")
        self.need(len(title.strip()) >= 5, "Give the problem a title.")
        pid = self.db.insert("problems", {"number": self.next_number("problems", "PRB", 7), "title": title.strip(), "description": description, "state": "new", "priority": 3, "group_id": group_id, "assignee_id": actor, "opened": core.stamp()})
        for i in incident_ids or []:
            self.link_problem(actor, i, pid)
        return self.problem(pid)

    def link_problem(self, actor: int, iid: int, pid: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can link problems.")
        self.db.update("incidents", iid, {"problem_id": pid})
        n = int(self.db.value("SELECT COUNT(*) FROM incidents WHERE problem_id = ?", [pid], 0))
        if n >= 3:                                            # three incidents make it worth a higher priority
            self.db.run("UPDATE problems SET priority = MIN(priority, 2) WHERE id = ?", [pid])
        return self.problem(pid)

    def update_problem(self, actor: int, pid: int, data: dict[str, Any]) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can edit problems.")
        p = self.problem(pid)
        state = str(data.get("state", p["state"]))
        root = str(data.get("root_cause", p["root_cause"])).strip()
        work = str(data.get("workaround", p["workaround"])).strip()
        if state == "known_error":
            self.need(len(work) >= 5, "A known error needs a workaround.", "H13")
        if state in ("resolved", "closed"):
            self.need(len(root) >= 5, "Write the root cause before you resolve a problem.", "H13")
        vals: dict[str, Any] = {"state": state, "root_cause": root, "workaround": work}
        if state == "resolved" and p["state"] != "resolved":
            vals["resolved"] = core.stamp()
        self.db.update("problems", pid, vals)
        if state == "resolved":
            self.db.run("UPDATE incidents SET hold_reason = '' WHERE problem_id = ? AND state = 'on_hold' AND hold_reason = 'awaiting_problem'", [pid])
        return self.problem(pid)

    # ============================================================ knowledge (H18)
    def kb(self, text: str = "", category: int = 0, state: str = "published") -> list[dict[str, Any]]:
        where, args = ["1=1"], []
        if state:
            where.append("a.state = ?")
            args.append(state)
        if category:
            where.append("a.category_id = ?")
            args.append(category)
        if text:
            where.append("(a.title LIKE ? OR a.body LIKE ? OR a.tags LIKE ?)")
            args += [f"%{text}%"] * 3
        rows = self.db.rows("SELECT a.id, a.number, a.title, a.state, a.views, a.updated, a.tags, c.name AS category, u.name AS author, substr(a.body, 1, 160) AS snippet, "
                            "(SELECT COUNT(*) FROM kb_feedback f WHERE f.article_id = a.id AND f.helpful = 1) AS up, (SELECT COUNT(*) FROM kb_feedback f WHERE f.article_id = a.id AND f.helpful = 0) AS down "
                            "FROM kb_articles a LEFT JOIN categories c ON c.id = a.category_id LEFT JOIN users u ON u.id = a.author_id WHERE " + " AND ".join(where) + " ORDER BY a.views DESC LIMIT 200", args)
        for r in rows:
            r["stale"] = core.is_stale(r["updated"])
        return rows

    def article(self, aid: int, count_view: bool = False) -> dict[str, Any]:
        row = self.db.row("SELECT a.*, c.name AS category, u.name AS author FROM kb_articles a LEFT JOIN categories c ON c.id = a.category_id LEFT JOIN users u ON u.id = a.author_id WHERE a.id = ?", [aid])
        self.need(row is not None, "Article not found.")
        assert row is not None
        if count_view:
            self.db.run("UPDATE kb_articles SET views = views + 1 WHERE id = ?", [aid])
            row["views"] += 1
        row["up"] = self.db.value("SELECT COUNT(*) FROM kb_feedback WHERE article_id = ? AND helpful = 1", [aid], 0)
        row["down"] = self.db.value("SELECT COUNT(*) FROM kb_feedback WHERE article_id = ? AND helpful = 0", [aid], 0)
        row["stale"] = core.is_stale(row["updated"])
        return row

    def suggest_kb(self, text: str, limit: int = 5) -> list[dict[str, Any]]:
        words = [w for w in re.findall(r"[a-zA-Z]{4,}", text.lower())][:12]
        if not words:
            return []
        scored: dict[int, int] = {}
        for a in self.db.rows("SELECT id, title, body, tags FROM kb_articles WHERE state = 'published'"):
            hay = (a["title"] + " " + a["tags"] + " " + a["body"]).lower()
            s = sum(2 if w in a["title"].lower() else 1 for w in words if w in hay)
            if s:
                scored[a["id"]] = s
        best = sorted(scored, key=lambda k: -scored[k])[:limit]
        return [self.db.row("SELECT id, number, title FROM kb_articles WHERE id = ?", [i]) or {} for i in best]

    def save_article(self, actor: int, data: dict[str, Any], aid: int | None = None) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can write articles.")
        title, body = str(data.get("title", "")).strip(), str(data.get("body", "")).strip()
        self.need(len(title) >= 5 and len(body) >= 20, "An article needs a title and at least 20 characters of text.")
        state = str(data.get("state", "draft"))
        if state == "published":
            self.need(bool(data.get("category_id")), "Pick a category before you publish.", "H18")
        vals = {"title": title, "body": body, "category_id": data.get("category_id") or None, "state": state, "tags": str(data.get("tags", "")), "updated": core.stamp()[:10]}
        if aid is None:
            vals.update({"number": self.next_number("kb_articles", "KB", 7), "author_id": actor, "views": 0})
            aid = self.db.insert("kb_articles", vals)
        else:
            self.db.update("kb_articles", aid, vals)
        return self.article(aid)

    def feedback(self, actor: int, aid: int, helpful: bool) -> dict[str, Any]:
        self.need(not self.db.value("SELECT 1 FROM kb_feedback WHERE article_id = ? AND user_id = ?", [aid, actor], 0), "You already voted on this article.")
        self.db.insert("kb_feedback", {"article_id": aid, "user_id": actor, "helpful": 1 if helpful else 0, "created": core.stamp()})
        return self.article(aid)

    def kb_from_incident(self, actor: int, iid: int) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can write articles.")
        inc = self.db.row("SELECT * FROM incidents WHERE id = ?", [iid])
        self.need(inc is not None and inc["state"] in ("resolved", "closed"), "Resolve the incident first.")
        assert inc is not None
        art = self.save_article(actor, {"title": "How to fix: " + inc["short"], "body": f"Symptom\n{inc['short']}\n\nSteps that fixed it\n{inc['resolution_notes']}", "category_id": inc["category_id"], "state": "draft", "tags": inc["resolution_code"]})
        self.db.update("incidents", iid, {"kb_id": art["id"]})
        return art

    # ============================================================ assets (H20)
    def assets(self, text: str = "", kind: str = "", status: str = "") -> list[dict[str, Any]]:
        where, args = ["1=1"], []
        if text:
            where.append("(a.name LIKE ? OR a.tag LIKE ? OR a.serial LIKE ? OR a.model LIKE ?)")
            args += [f"%{text}%"] * 4
        if kind:
            where.append("a.kind = ?")
            args.append(kind)
        if status:
            where.append("a.status = ?")
            args.append(status)
        rows = self.db.rows("SELECT a.*, u.name AS owner, (SELECT COUNT(*) FROM incidents i WHERE i.asset_id = a.id) AS incidents FROM assets a LEFT JOIN users u ON u.id = a.owner_id WHERE " + " AND ".join(where) + " ORDER BY a.tag LIMIT 400", args)
        for r in rows:
            r["warranty_soon"] = bool(r["warranty_end"]) and r["status"] != "retired" and (core.parse(r["warranty_end"] + " 00:00") or core.now()) - core.now() <= __import__("datetime").timedelta(days=60)
        return rows

    def asset(self, aid: int) -> dict[str, Any]:
        row = self.db.row("SELECT a.*, u.name AS owner FROM assets a LEFT JOIN users u ON u.id = a.owner_id WHERE a.id = ?", [aid])
        self.need(row is not None, "Asset not found.")
        assert row is not None
        row["incidents"] = self.db.rows("SELECT id, number, short, state, priority, opened FROM incidents WHERE asset_id = ? ORDER BY opened DESC LIMIT 30", [aid])
        row["depends_on"] = self.db.rows("SELECT a.id, a.tag, a.name, l.relation FROM asset_links l JOIN assets a ON a.id = l.parent_id WHERE l.child_id = ?", [aid])
        row["supports"] = self.db.rows("SELECT a.id, a.tag, a.name, l.relation FROM asset_links l JOIN assets a ON a.id = l.child_id WHERE l.parent_id = ?", [aid])
        row["changes"] = self.db.rows("SELECT id, number, title, state, start_at FROM changes WHERE asset_id = ? ORDER BY start_at DESC LIMIT 10", [aid])
        return row

    def set_asset_status(self, actor: int, aid: int, status: str) -> dict[str, Any]:
        self.need(self.is_agent(actor), "Only agents can change assets.")
        self.need(status in ("in_stock", "in_use", "repair", "retired"), "Unknown status.")
        if status == "retired":
            open_inc = self.db.value("SELECT COUNT(*) FROM incidents WHERE asset_id = ? AND state IN ('new','in_progress','on_hold')", [aid], 0)
            self.need(open_inc == 0, "Close the open incidents on this asset before you retire it.", "H20")
        self.db.update("assets", aid, {"status": status})
        return self.asset(aid)
