"""Business rule tests for ServeDesk (rules H1-H20 in logic/core.py). Each test seeds a fresh temporary database."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data import seed  # noqa: E402
from data.database import Database  # noqa: E402
from logic import core  # noqa: E402
from logic.exceptions import ValidationError  # noqa: E402
from logic.hub import ServeDeskHub  # noqa: E402

AGENT, MANAGER, ADMIN, USER = 4, 2, 1, 20


class CoreRules(unittest.TestCase):
    def test_h1_priority_matrix(self):
        self.assertEqual(core.priority_of(1, 1), 1)
        self.assertEqual(core.priority_of(2, 2), 3)
        self.assertEqual(core.priority_of(3, 3), 5)

    def test_h2_vip_raises_priority_but_not_above_p1(self):
        self.assertEqual(core.priority_of(2, 2, True), 2)
        self.assertEqual(core.priority_of(1, 1, True), 1)

    def test_h5_clock_status(self):
        self.assertEqual(core.clock_status(100, 50, False, False), "ok")
        self.assertEqual(core.clock_status(100, 80, False, False), "warn")
        self.assertEqual(core.clock_status(100, 120, False, False), "breached")
        self.assertEqual(core.clock_status(100, 20, False, True), "paused")

    def test_h16_approvals_needed(self):
        self.assertEqual(core.approvals_needed("standard", "low"), 0)
        self.assertEqual(core.approvals_needed("normal", "moderate"), 2)
        self.assertEqual(core.approvals_needed("emergency", "high"), 1)

    def test_h17_overlap(self):
        self.assertTrue(core.windows_overlap("2026-12-01 10:00", "2026-12-01 12:00", "2026-12-01 11:00", "2026-12-01 13:00"))
        self.assertFalse(core.windows_overlap("2026-12-01 10:00", "2026-12-01 11:00", "2026-12-01 11:00", "2026-12-01 13:00"))

    def test_h18_stale(self):
        old = (core.now() - timedelta(days=200)).strftime("%Y-%m-%d")
        self.assertTrue(core.is_stale(old))
        self.assertFalse(core.is_stale(core.now().strftime("%Y-%m-%d")))


class HubRules(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "t.db")
        seed.seed(self.path) if hasattr(seed, "seed") else None
        self.hub = ServeDeskHub(Database(self.path))

    def new(self, short="Laptop will not boot", impact=3, urgency=3, caller=USER, **extra):
        return self.hub.create_incident(AGENT, {"short": short, "impact": impact, "urgency": urgency, "caller_id": caller, **extra})

    def test_h3_two_clocks_start(self):
        inc = self.new()
        self.assertEqual({c["kind"] for c in self.hub.incident(inc["id"])["clocks"]}, {"response", "resolution"})

    def test_canned_replies_reach_the_ticket(self):
        rows = self.hub.canned_replies()
        self.assertGreaterEqual(len(rows), 6)
        self.assertTrue(all(r["title"] and r["body"] for r in rows))
        inc = self.hub.incident(self.new()["id"])
        self.assertEqual(len(inc["canned"]), len(rows))

    def test_short_description_needed(self):
        with self.assertRaises(ValidationError):
            self.new(short="x")

    def test_h7_resolution_needs_code_and_notes(self):
        inc = self.new()
        self.hub.set_state(AGENT, inc["id"], "open")
        with self.assertRaises(ValidationError):
            self.hub.set_state(AGENT, inc["id"], "solved")
        done = self.hub.set_state(AGENT, inc["id"], "solved", code="Fixed by agent", notes="Replaced the battery and tested.")
        self.assertEqual(done["state"], "solved")

    def test_h8_hold_needs_reason_and_p1_cannot_hold(self):
        inc = self.new()
        self.hub.set_state(AGENT, inc["id"], "open")
        with self.assertRaises(ValidationError):
            self.hub.set_state(AGENT, inc["id"], "pending")
        held = self.hub.set_state(AGENT, inc["id"], "pending", reason="awaiting_caller")
        self.assertEqual(held["state"], "pending")
        p1 = self.new(short="Everything is down", impact=1, urgency=1)
        self.hub.set_state(AGENT, p1["id"], "open")
        with self.assertRaises(ValidationError):
            self.hub.set_state(AGENT, p1["id"], "pending", reason="awaiting_vendor")

    def test_h4_hold_pauses_clocks(self):
        inc = self.new()
        self.hub.set_state(AGENT, inc["id"], "open")
        self.hub.set_state(AGENT, inc["id"], "pending", reason="awaiting_caller")
        self.assertTrue(any(c["status"] == "paused" for c in self.hub.incident(inc["id"])["clocks"]))

    def test_h11_p1_is_major(self):
        inc = self.new(short="Mail is down for everyone", impact=1, urgency=1)
        self.assertEqual(self.hub.incident(inc["id"])["major"], 1)

    def test_h19_only_caller_rates_once(self):
        inc = self.new()
        self.hub.set_state(AGENT, inc["id"], "open")
        self.hub.set_state(AGENT, inc["id"], "solved", code="Fixed by agent", notes="Done and confirmed with the user.")
        with self.assertRaises(ValidationError):
            self.hub.rate(AGENT, inc["id"], 5)
        self.hub.rate(USER, inc["id"], 5)
        with self.assertRaises(ValidationError):
            self.hub.rate(USER, inc["id"], 4)

    def test_four_states_and_the_stage_they_came_from(self):
        inc = self.new()
        opened = self.hub.set_state(AGENT, inc["id"], "open")
        self.assertEqual((opened["state"], opened["stage"]), ("open", "in_progress"))
        held = self.hub.set_state(AGENT, inc["id"], "pending", reason="awaiting_caller")
        self.assertEqual((held["state"], held["stage"]), ("pending", "on_hold"))
        done = self.hub.set_state(AGENT, inc["id"], "solved", code="Fixed by agent", notes="Replaced the cable and tested it.")
        self.assertEqual((done["state"], done["stage"]), ("solved", "resolved"))
        back = self.hub.set_state(AGENT, inc["id"], "open")
        self.assertEqual((back["state"], back["stage"]), ("open", "in_progress"))
        self.assertEqual(back["reopen_count"], 1)

    def test_cancelled_ticket_lands_in_solved_with_its_reason(self):
        inc = self.new()
        self.hub.set_state(AGENT, inc["id"], "open")
        gone = self.hub.set_state(USER, inc["id"], cancel=True, note="Raised it by mistake, sorry about that.")
        self.assertEqual((gone["state"], gone["stage"]), ("solved", "canceled"))
        self.assertEqual(gone["resolution_code"], "canceled")
        self.assertIn("mistake", gone["resolution_notes"])

    def test_auto_close_still_closes_what_it_closed(self):
        inc = self.new()
        self.hub.set_state(AGENT, inc["id"], "open")
        self.hub.set_state(AGENT, inc["id"], "solved", code="Fixed by agent", notes="Restarted the service and confirmed it works.")
        old = core.stamp(core.now() - timedelta(days=10))
        self.hub.db.run("UPDATE incidents SET resolved = ? WHERE id = ?", [old, inc["id"]])
        self.assertGreaterEqual(self.hub.auto_close(), 1)
        after = self.hub.incident(inc["id"])
        self.assertEqual((after["state"], after["stage"]), ("solved", "closed"))
        self.assertNotEqual(after["closed"], "")

    def test_h20_retired_asset_cannot_get_new_incident(self):
        aid = self.hub.assets()[0]["id"]
        self.hub.set_asset_status(AGENT, aid, "retired") if not self.hub.asset(aid)["incidents"] else None
        row = self.hub.db.row("SELECT id FROM assets WHERE status = 'retired' LIMIT 1")
        if row:
            with self.assertRaises(ValidationError):
                self.new(asset_id=row["id"])

    def test_h14_request_needing_approval_creates_approval(self):
        item = self.hub.db.row("SELECT id FROM catalog_items WHERE needs_approval = 1 AND active = 1 LIMIT 1")
        assert item is not None
        req = self.hub.place_request(USER, [{"catalog_id": item["id"], "qty": 1}], "Needed for work")
        self.assertEqual(self.hub.request(req["id"])["state"], "awaiting_approval")

    def test_empty_cart_is_refused(self):
        with self.assertRaises(ValidationError):
            self.hub.place_request(USER, [])

    def test_h13_known_error_needs_workaround(self):
        prob = self.hub.create_problem(AGENT, "VPN drops every hour", "Seen by many callers")
        with self.assertRaises(ValidationError):
            self.hub.update_problem(AGENT, prob["id"], {"state": "known_error", "workaround": ""})
        ok = self.hub.update_problem(AGENT, prob["id"], {"state": "known_error", "workaround": "Reconnect from the tray icon."})
        self.assertEqual(ok["state"], "known_error")

    def test_h18_publish_needs_category(self):
        with self.assertRaises(ValidationError):
            self.hub.save_article(AGENT, {"title": "How to reset your password", "body": "Open the portal and choose reset password to start.", "state": "published"})

    def test_end_user_cannot_write_articles(self):
        with self.assertRaises(ValidationError):
            self.hub.save_article(USER, {"title": "How to reset your password", "body": "Open the portal and choose reset password to start.", "state": "draft"})

    def test_h10_auto_assign_picks_a_group_member(self):
        inc = self.new()
        self.hub.auto_assign(AGENT, inc["id"])
        got = self.hub.incident(inc["id"])
        members = {m["id"] for m in self.hub.group_members(got["group_id"])}
        self.assertIn(got["assignee_id"], members)

    def test_settings_admin_only(self):
        with self.assertRaises(ValidationError):
            self.hub.save_settings(AGENT, {"auto_close_days": "5"})
        self.hub.save_settings(ADMIN, {"auto_close_days": "5"})
        self.assertEqual(self.hub.setting("auto_close_days"), "5")

    def test_dashboard_numbers_add_up(self):
        d = self.hub.dashboard()
        self.assertEqual(sum(p["n"] for p in d["by_priority"]), d["kpi"]["open"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
