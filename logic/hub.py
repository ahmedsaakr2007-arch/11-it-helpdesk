"""ServeDeskHub: the one object the UI talks to. Reports and lookups live here, the rest in the mixins."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from data.database import Database
from logic import core
from logic.incidents import IncidentMixin
from logic.service import ServiceMixin


class ServeDeskHub(IncidentMixin, ServiceMixin):
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------ who and lookups
    def who(self) -> dict[str, Any]:
        users = self.db.rows("SELECT id, name, title, role, department, vip FROM users WHERE active = 1 ORDER BY CASE role WHEN 'admin' THEN 0 WHEN 'manager' THEN 1 WHEN 'agent' THEN 2 ELSE 3 END, name")
        return {"agents": [u for u in users if u["role"] != "user"], "users": [u for u in users if u["role"] == "user"][:40]}

    def lookups(self) -> dict[str, Any]:
        return {
            "categories": self.db.rows("SELECT * FROM categories ORDER BY parent, name"),
            "groups": self.db.rows("SELECT * FROM groups ORDER BY name"),
            "priorities": [{"id": k, "name": v, "color": core.PRIORITY_COLORS[k]} for k, v in core.PRIORITY_NAMES.items()],
            "hold_reasons": core.HOLD_REASONS,
            "assets": self.db.rows("SELECT id, tag, name, kind FROM assets WHERE status <> 'retired' ORDER BY tag"),
            "agents": self.db.rows("SELECT id, name FROM users WHERE role <> 'user' AND active = 1 ORDER BY name"),
            "users": self.db.rows("SELECT id, name, department FROM users WHERE active = 1 ORDER BY name"),
            "settings": {r["key"]: r["value"] for r in self.db.rows("SELECT key, value FROM settings")},
            "today": core.stamp(),
        }

    # ------------------------------------------------------------ self-service portal home
    def portal_home(self, uid: int) -> dict[str, Any]:
        u = self.user(uid)
        return {
            "user": u,
            "open": self.incidents(state="active", caller=uid, limit=20),
            "recent": [r for r in self.incidents(caller=uid, limit=30) if r["state"] == "solved"][:5],
            "requests": [r for r in self.requests(requester=uid)][:6],
            "popular": self.catalog()[:8],
            "kb": self.kb()[:6],
            "unread": self.db.value("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND read = 0", [uid], 0),
        }

    def notifications(self, uid: int) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM notifications WHERE user_id = ? ORDER BY created DESC, id DESC LIMIT 60", [uid])

    def read_notifications(self, uid: int) -> int:
        self.db.run("UPDATE notifications SET read = 1 WHERE user_id = ?", [uid])
        return 0

    # ------------------------------------------------------------ agent workspace
    def workspace(self, uid: int) -> dict[str, Any]:
        mine = self.incidents(state="active", assignee=uid, limit=1000)
        groups = [r["group_id"] for r in self.db.rows("SELECT group_id FROM group_members WHERE user_id = ?", [uid])]
        queue = [i for i in self.incidents(state="active", limit=1000) if i["assignee_id"] is None and i["group_id"] in groups]
        breaching = [i for i in mine if i["sla"] in ("breached", "warn")]
        return {
            "mine": mine, "mine_total": len(mine), "queue": queue[:40], "queue_total": len(queue),
            "approvals": len(self.my_approvals(uid)),
            "breaching": breaching[:10], "breaching_total": len(breaching),
            "changes": [c for c in self.changes(state="open") if c["assignee_id"] == uid][:8],
            "on_call": self.db.rows("SELECT g.name AS group_name, o.starts, o.ends FROM on_call o JOIN groups g ON g.id = o.group_id WHERE o.user_id = ? AND o.ends >= ? ORDER BY o.starts LIMIT 4", [uid, core.stamp()]),
            "unread": self.db.value("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND read = 0", [uid], 0),
        }

    # ------------------------------------------------------------ dashboard and reports
    def _days(self, n: int) -> list[str]:
        today = core.now().date()
        return [(today - timedelta(days=n - 1 - i)).isoformat() for i in range(n)]

    def dashboard(self) -> dict[str, Any]:
        act = self.incidents(state="active", limit=1000)
        by_pri = {p: 0 for p in range(1, 6)}
        for i in act:
            by_pri[i["priority"]] += 1
        days = self._days(14)
        opened = {r["d"]: r["n"] for r in self.db.rows("SELECT substr(opened, 1, 10) AS d, COUNT(*) AS n FROM incidents WHERE opened >= ? GROUP BY d", [days[0]])}
        solved = {r["d"]: r["n"] for r in self.db.rows("SELECT substr(resolved, 1, 10) AS d, COUNT(*) AS n FROM incidents WHERE resolved >= ? GROUP BY d", [days[0]])}
        res = self.db.rows("SELECT opened, resolved FROM incidents WHERE resolved <> ''")
        mttr = 0.0
        if res:
            tot = 0.0
            for r in res:
                a, b = core.parse(r["opened"]), core.parse(r["resolved"])
                if a and b:
                    tot += (b - a).total_seconds() / 60.0
            mttr = tot / len(res)
        closed_n = int(self.db.value("SELECT COUNT(*) FROM sla_clocks WHERE kind = 'resolution' AND stopped <> ''", [], 0))
        met = int(self.db.value("SELECT COUNT(*) FROM sla_clocks WHERE kind = 'resolution' AND stopped <> '' AND breached = 0", [], 0))
        csat = self.db.value("SELECT AVG(score) FROM surveys", [], 0)
        return {
            "kpi": {"open": len(act), "unassigned": len([i for i in act if i["assignee_id"] is None]), "breached": len([i for i in act if i["sla"] == "breached"]), "warn": len([i for i in act if i["sla"] == "warn"]),
                    "major": len([i for i in act if i["major"]]), "mttr": core.fmt_minutes(mttr), "sla_met": round(100 * met / closed_n) if closed_n else 100, "csat": round(float(csat), 2),
                    "requests": self.db.value("SELECT COUNT(*) FROM requests WHERE state IN ('awaiting_approval','approved','in_progress')", [], 0),
                    "changes": self.db.value("SELECT COUNT(*) FROM changes WHERE state NOT IN ('closed','canceled')", [], 0), "problems": self.db.value("SELECT COUNT(*) FROM problems WHERE state NOT IN ('resolved','closed')", [], 0)},
            "by_priority": [{"priority": p, "name": core.PRIORITY_NAMES[p], "color": core.PRIORITY_COLORS[p], "n": n} for p, n in by_pri.items()],
            "trend": {"days": days, "opened": [opened.get(d, 0) for d in days], "resolved": [solved.get(d, 0) for d in days]},
            "by_category": self.db.rows("SELECT c.parent AS name, COUNT(*) AS n FROM incidents i JOIN categories c ON c.id = i.category_id WHERE i.state IN ('new','open','pending') GROUP BY c.parent ORDER BY n DESC"),
            "by_group": self.db.rows("SELECT g.name, g.color, COUNT(*) AS n FROM incidents i JOIN groups g ON g.id = i.group_id WHERE i.state IN ('new','open','pending') GROUP BY g.id ORDER BY n DESC"),
            "hot": act[:8],
            "major": [i for i in act if i["major"]][:5],
            "top_assets": self.db.rows("SELECT a.id, a.tag, a.name, COUNT(*) AS n FROM incidents i JOIN assets a ON a.id = i.asset_id WHERE i.opened >= ? GROUP BY a.id ORDER BY n DESC LIMIT 5", [core.stamp(core.now() - timedelta(days=30))]),
            "load": self.db.rows("SELECT u.id, u.name, COUNT(i.id) AS n FROM users u LEFT JOIN incidents i ON i.assignee_id = u.id AND i.state IN ('new','open','pending') WHERE u.role IN ('agent','manager') AND u.active = 1 GROUP BY u.id ORDER BY n DESC"),
        }

    def reports(self) -> dict[str, Any]:
        agents = self.db.rows("SELECT u.name, COUNT(i.id) AS solved, AVG((julianday(i.resolved) - julianday(i.opened)) * 1440) AS mins FROM users u JOIN incidents i ON i.assignee_id = u.id AND i.resolved <> '' GROUP BY u.id ORDER BY solved DESC LIMIT 12")
        for a in agents:
            a["avg"] = core.fmt_minutes(a["mins"] or 0)
        return {
            "agents": agents,
            "csat": self.db.rows("SELECT score, COUNT(*) AS n FROM surveys GROUP BY score ORDER BY score"),
            "by_channel": self.db.rows("SELECT channel AS name, COUNT(*) AS n FROM incidents GROUP BY channel ORDER BY n DESC"),
            "by_resolution": self.db.rows("SELECT resolution_code AS name, COUNT(*) AS n FROM incidents WHERE resolution_code <> '' GROUP BY resolution_code ORDER BY n DESC"),
            "sla": self.db.rows("SELECT c.priority, SUM(CASE WHEN s.breached = 0 THEN 1 ELSE 0 END) AS met, SUM(s.breached) AS breached FROM sla_clocks s JOIN incidents c ON c.id = s.incident_id WHERE s.kind = 'resolution' AND s.stopped <> '' GROUP BY c.priority ORDER BY c.priority"),
            "kb_top": self.db.rows("SELECT number, title, views FROM kb_articles WHERE state = 'published' ORDER BY views DESC LIMIT 8"),
            "kb_stale": [a for a in self.kb() if a["stale"]][:8],
            "reopened": self.db.rows("SELECT number, short, reopen_count FROM incidents WHERE reopen_count > 0 ORDER BY reopen_count DESC LIMIT 8"),
            "warranty": [a for a in self.assets() if a["warranty_soon"]][:10],
            "requests_by_item": self.db.rows("SELECT c.name, SUM(i.qty) AS n FROM request_items i JOIN catalog_items c ON c.id = i.catalog_id GROUP BY c.id ORDER BY n DESC LIMIT 8"),
        }

    def search(self, q: str) -> dict[str, Any]:
        q = q.strip()
        if len(q) < 2:
            return {"incidents": [], "kb": [], "assets": [], "users": []}
        return {"incidents": self.incidents(text=q, limit=6), "kb": self.kb(text=q)[:5], "assets": self.assets(text=q)[:5],
                "users": self.db.rows("SELECT id, name, title, department FROM users WHERE name LIKE ? OR email LIKE ? LIMIT 5", [f"%{q}%", f"%{q}%"])}

    # ------------------------------------------------------------ people, groups, settings
    def people(self, text: str = "") -> list[dict[str, Any]]:
        where, args = "", []
        if text:
            where, args = "WHERE u.name LIKE ? OR u.department LIKE ?", [f"%{text}%", f"%{text}%"]
        return self.db.rows("SELECT u.*, m.name AS manager, (SELECT COUNT(*) FROM incidents i WHERE i.caller_id = u.id) AS tickets FROM users u LEFT JOIN users m ON m.id = u.manager_id " + where + " ORDER BY u.name LIMIT 300", args)

    def groups(self) -> list[dict[str, Any]]:
        rows = self.db.rows("SELECT g.*, (SELECT COUNT(*) FROM incidents i WHERE i.group_id = g.id AND i.state IN ('new','open','pending')) AS open FROM groups g ORDER BY g.name")
        for g in rows:
            g["members"] = self.group_members(g["id"])
        return rows

    def save_settings(self, actor: int, values: dict[str, Any]) -> dict[str, Any]:
        self.need(self.db.value("SELECT 1 FROM users WHERE id = ? AND role = 'admin'", [actor], 0) == 1, "Only an admin can change settings.")
        for k in ("auto_close_days", "freeze_start", "freeze_end", "company"):
            if k in values:
                v = str(values[k]).strip()
                if k == "auto_close_days":
                    self.need(v.isdigit() and 1 <= int(v) <= 30, "Auto-close is 1 to 30 days.")
                self.db.run("INSERT INTO settings(key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", [k, v])
        for row in values.get("sla", []):
            self.need(int(row["minutes"]) >= 1, "SLA minutes must be at least 1.")
            self.db.run("UPDATE sla_defs SET minutes = ? WHERE priority = ? AND kind = ?", [int(row["minutes"]), int(row["priority"]), row["kind"]])
        self.log(actor, "settings.save")
        return {"settings": self.lookups()["settings"], "sla": self.db.rows("SELECT * FROM sla_defs ORDER BY priority, kind")}

    def sla_table(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT * FROM sla_defs ORDER BY priority, kind")

    def activity(self) -> list[dict[str, Any]]:
        return self.db.rows("SELECT a.*, u.name AS actor FROM activity_log a LEFT JOIN users u ON u.id = a.actor_id ORDER BY a.id DESC LIMIT 200")

    def cmdb_map(self) -> dict[str, Any]:
        return {"nodes": self.db.rows("SELECT id, tag, name, kind, status, criticality FROM assets WHERE kind IN ('Server','Network','Application','Database','Service') ORDER BY criticality, tag"),
                "links": self.db.rows("SELECT parent_id, child_id, relation FROM asset_links")}
