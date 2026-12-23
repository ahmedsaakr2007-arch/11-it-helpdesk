"""JSON routes of the ServeDesk web app. The signed-in person is passed as ?u=ID."""

from __future__ import annotations

from typing import Any, Callable

from logic.hub import ServeDeskHub

Route = Callable[[dict, dict], Any]


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def build_routes(hub: ServeDeskHub) -> dict[str, Route]:
    def me(q: dict, b: dict) -> int:
        return _int(q.get("u", b.get("u")), 0)

    def agent(fn: Route) -> Route:
        def inner(q: dict, b: dict) -> Any:
            hub.need(hub.is_agent(me(q, b)), "Only IT staff can open this.")
            return fn(q, b)
        return inner

    def manager(fn: Route) -> Route:
        def inner(q: dict, b: dict) -> Any:
            hub.need(hub.is_manager(me(q, b)), "Only IT managers can open this.")
            return fn(q, b)
        return inner

    def own_incident(q: dict, b: dict) -> dict[str, Any]:
        inc = hub.incident(_int(q.get("id", b.get("id"))))
        hub.need(hub.is_agent(me(q, b)) or inc["caller_id"] == me(q, b), "That is not your ticket.")
        if not hub.is_agent(me(q, b)):                     # callers never see internal work notes
            inc["updates"] = [u for u in inc["updates"] if u["kind"] != "work_note"]
        return inc

    def own_request(q: dict, b: dict) -> dict[str, Any]:
        r = hub.request(_int(q.get("id", b.get("id"))))
        hub.need(hub.is_agent(me(q, b)) or r["requester_id"] == me(q, b), "That is not your request.")
        return r

    def incident_list(q: dict, b: dict) -> Any:
        return hub.incidents(state=q.get("state", ""), assignee=_int(q.get("assignee")), group=_int(q.get("group")), priority=_int(q.get("priority")), text=q.get("q", ""), sla=q.get("sla", ""))

    def my_incidents(q: dict, b: dict) -> Any:
        return hub.incidents(caller=me(q, b), limit=100)

    def comment(q: dict, b: dict) -> Any:
        hub.need(hub.is_agent(me(q, b)) or hub.incident(_int(b.get("id")))["caller_id"] == me(q, b), "That is not your ticket.")
        return hub.comment(me(q, b), _int(b.get("id")), b.get("body", ""), b.get("kind", "comment"))

    def state(q: dict, b: dict) -> Any:
        return hub.set_state(me(q, b), _int(b.get("id")), b.get("state", ""), b.get("reason", ""), b.get("code", ""), b.get("notes", ""), b.get("note", ""), bool(b.get("cancel")))

    def read_article(q: dict, b: dict) -> Any:
        return hub.article(_int(q.get("id")), True)

    def my_requests(q: dict, b: dict) -> Any:
        return hub.requests(requester=me(q, b))

    def signin(q: dict, b: dict) -> Any:
        """The demo account the listing hands out. Nothing changes here."""
        hub.need(str(b.get("user", "")).strip().lower() == "demo" and str(b.get("pass", "")) == "demo1234",
                 "Wrong username or password.")
        return {"ok": True}

    routes: dict[str, Route] = {
        "/api/who": lambda q, b: hub.who(),
        "/api/signin": signin,
        "/api/lookups": lambda q, b: hub.lookups(),
        "/api/search": lambda q, b: hub.search(q.get("q", "")),
        # portal (everyone)
        "/api/portal/home": lambda q, b: hub.portal_home(me(q, b)),
        "/api/my/incidents": my_incidents,
        "/api/my/requests": my_requests,
        "/api/incident": own_incident,
        "/api/incident/create": lambda q, b: hub.create_incident(me(q, b), b),
        "/api/incident/comment": comment,
        "/api/incident/state": state,
        "/api/incident/rate": lambda q, b: hub.rate(me(q, b), _int(b.get("id")), _int(b.get("score")), b.get("comment", "")),
        "/api/catalog": lambda q, b: hub.catalog(q.get("q", "")),
        "/api/request/place": lambda q, b: hub.place_request(me(q, b), b.get("items", []), b.get("justification", "")),
        "/api/request": own_request,
        "/api/request/cancel": lambda q, b: hub.cancel_request(me(q, b), _int(b.get("id"))),
        "/api/kb": lambda q, b: hub.kb(q.get("q", ""), _int(q.get("category")), "published"),
        "/api/kb/article": read_article,
        "/api/kb/feedback": lambda q, b: hub.feedback(me(q, b), _int(b.get("id")), bool(b.get("helpful"))),
        "/api/kb/suggest": lambda q, b: hub.suggest_kb(q.get("q", ""), 5),
        "/api/notifications": lambda q, b: hub.notifications(me(q, b)),
        "/api/notifications/read": lambda q, b: hub.read_notifications(me(q, b)),
        # agent workspace
        "/api/workspace": agent(lambda q, b: hub.workspace(me(q, b))),
        "/api/incidents": agent(incident_list),
        "/api/incident/assign": agent(lambda q, b: hub.assign(me(q, b), _int(b.get("id")), _int(b.get("group_id")) or None, _int(b.get("assignee_id")) or None)),
        "/api/incident/auto-assign": agent(lambda q, b: hub.auto_assign(me(q, b), _int(b.get("id")))),
        "/api/incident/priority": agent(lambda q, b: hub.set_priority(me(q, b), _int(b.get("id")), _int(b.get("impact")), _int(b.get("urgency")))),
        "/api/incident/parent": agent(lambda q, b: hub.link_parent(me(q, b), _int(b.get("id")), _int(b.get("parent_id")))),
        "/api/incident/problem": agent(lambda q, b: hub.link_problem(me(q, b), _int(b.get("id")), _int(b.get("problem_id")))),
        "/api/incident/kb": agent(lambda q, b: hub.kb_from_incident(me(q, b), _int(b.get("id")))),
        "/api/group/members": agent(lambda q, b: hub.group_members(_int(q.get("id")))),
        "/api/problems": agent(lambda q, b: hub.problems(q.get("state", ""))),
        "/api/problem": agent(lambda q, b: hub.problem(_int(q.get("id")))),
        "/api/problem/create": agent(lambda q, b: hub.create_problem(me(q, b), b.get("title", ""), b.get("description", ""), [_int(x) for x in b.get("incident_ids", [])], _int(b.get("group_id")) or None)),
        "/api/problem/save": agent(lambda q, b: hub.update_problem(me(q, b), _int(b.get("id")), b)),
        "/api/changes": agent(lambda q, b: hub.changes(q.get("state", ""), q.get("kind", ""))),
        "/api/change": agent(lambda q, b: hub.change(_int(q.get("id")))),
        "/api/change/save": agent(lambda q, b: hub.save_change(me(q, b), b, _int(b.get("id")) or None)),
        "/api/change/task": agent(lambda q, b: hub.add_task(me(q, b), _int(b.get("id")), b.get("title", ""), _int(b.get("assignee_id")) or None)),
        "/api/change/tick": agent(lambda q, b: hub.toggle_task(me(q, b), _int(b.get("id")))),
        "/api/change/advance": agent(lambda q, b: hub.advance_change(me(q, b), _int(b.get("id")), b.get("target", ""), b.get("outcome", ""))),
        "/api/approvals": agent(lambda q, b: {"open": hub.my_approvals(me(q, b)), "done": hub.my_approvals(me(q, b), "approved") + hub.my_approvals(me(q, b), "rejected")}),
        "/api/approval/decide": agent(lambda q, b: hub.decide(me(q, b), _int(b.get("id")), bool(b.get("approve")), b.get("comment", ""))),
        "/api/requests": agent(lambda q, b: hub.requests(state=q.get("state", ""))),
        "/api/request/start": agent(lambda q, b: hub.start_request(me(q, b), _int(b.get("id")))),
        "/api/request/item": agent(lambda q, b: hub.complete_item(me(q, b), _int(b.get("id")))),
        "/api/assets": agent(lambda q, b: hub.assets(q.get("q", ""), q.get("kind", ""), q.get("status", ""))),
        "/api/asset": agent(lambda q, b: hub.asset(_int(q.get("id")))),
        "/api/asset/status": agent(lambda q, b: hub.set_asset_status(me(q, b), _int(b.get("id")), b.get("status", ""))),
        "/api/cmdb": agent(lambda q, b: hub.cmdb_map()),
        "/api/people": agent(lambda q, b: hub.people(q.get("q", ""))),
        "/api/groups": agent(lambda q, b: hub.groups()),
        "/api/kb/all": agent(lambda q, b: hub.kb(q.get("q", ""), _int(q.get("category")), q.get("state", ""))),
        "/api/kb/save": agent(lambda q, b: hub.save_article(me(q, b), b, _int(b.get("id")) or None)),
        "/api/sla": agent(lambda q, b: hub.sla_table()),
        # managers
        "/api/dashboard": manager(lambda q, b: hub.dashboard()),
        "/api/reports": manager(lambda q, b: hub.reports()),
        "/api/activity": manager(lambda q, b: hub.activity()),
        "/api/autoclose": manager(lambda q, b: {"closed": hub.auto_close()}),
        "/api/settings/save": lambda q, b: hub.save_settings(me(q, b), b),
    }
    return routes
