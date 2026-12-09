"""Pure business rules of ServeDesk (no database here, so they are easy to test).

Rules H1-H20 live next to the code that enforces them:
  H1  priority comes from impact x urgency: P1 critical ... P5 planning (sum of both minus one)
  H2  a VIP caller raises the priority by one level (never above P1)
  H3  every incident starts a response clock and a resolution clock sized by its priority
  H4  the clocks pause while an incident is on hold and run again afterwards
  H5  a clock is breached when its running time passes the target, and it warns at 75 %
  H6  the first agent comment or the move to In progress stops the response clock
  H7  an incident cannot be resolved without a resolution code and notes
  H8  an incident on hold needs a reason; a P1 incident can never be put on hold
  H9  a resolved incident closes by itself after the auto-close days unless the caller reopens it (reopen window = same days)
  H10 only members of the assignment group can own an incident; auto-assign picks the least loaded member
  H11 a P1 incident is a major incident: the group leads and managers are notified
  H12 resolving a parent incident resolves its child incidents
  H13 a problem needs a workaround to become a known error and a root cause to be resolved
  H14 a request item that needs approval goes to the requester's manager; totals above the limit also need the IT manager
  H15 a request is fulfilled only when every item is done; one rejection cancels it
  H16 standard changes are approved by policy, normal changes need 2 approvals (CAB), emergency changes need 1; high risk needs a backout and a test plan
  H17 a change cannot be implemented before it is authorized, must end after it starts, and may not overlap another change on the same asset or a freeze window
  H18 a knowledge article is published only with a category; an article untouched for 180 days is stale
  H19 only the caller can rate a resolved incident, once
  H20 a retired asset cannot be attached to a new incident; a warranty ending in 60 days is flagged
"""

from __future__ import annotations

from datetime import datetime, timedelta

FMT = "%Y-%m-%d %H:%M"

PRIORITY_NAMES = {1: "Critical", 2: "High", 3: "Moderate", 4: "Low", 5: "Planning"}
PRIORITY_COLORS = {1: "#D13B3B", 2: "#F08A24", 3: "#F2C037", 4: "#2D8FDD", 5: "#81B5A1"}
STATES = ["new", "open", "pending", "solved"]
# The four states above are the ones people see. `stage` keeps the finer meaning the
# app used to carry in the state itself, so the archive, the reports and the
# auto-close job still know work in progress from held, solved, closed and cancelled.
STAGES = ["in_progress", "on_hold", "resolved", "closed", "canceled"]
STAGE_OF = {"open": "in_progress", "pending": "on_hold", "solved": "resolved"}
HOLD_REASONS = ["awaiting_caller", "awaiting_vendor", "awaiting_change", "awaiting_problem"]
SLA_DEFAULTS = {1: (15, 240), 2: (30, 480), 3: (120, 1440), 4: (480, 4320), 5: (1440, 10080)}   # (response, resolution) minutes
RISK_LEVELS = ["low", "moderate", "high"]
CHANGE_FLOW = ["draft", "assess", "authorize", "scheduled", "implement", "review", "closed"]
REQUEST_LIMIT = 1000.0
WARN_AT = 0.75


def now() -> datetime:
    return datetime.now().replace(second=0, microsecond=0)


def stamp(dt: datetime | None = None) -> str:
    return (dt or now()).strftime(FMT)


def parse(text: str) -> datetime | None:
    try:
        return datetime.strptime(text, FMT) if text else None
    except ValueError:
        return None


def priority_of(impact: int, urgency: int, vip: bool = False) -> int:
    """H1 and H2."""
    base = max(1, min(5, int(impact) + int(urgency) - 1))
    return max(1, base - 1) if vip else base


def sla_minutes(priority: int, kind: str, overrides: dict[tuple[int, str], int] | None = None) -> int:
    if overrides and (priority, kind) in overrides:
        return overrides[(priority, kind)]
    pair = SLA_DEFAULTS.get(priority, SLA_DEFAULTS[5])
    return pair[0] if kind == "response" else pair[1]


def clock_elapsed(started: str, paused_minutes: float, paused_at: str, stopped: str, at: datetime | None = None) -> float:
    """Running minutes of a clock (H4): wall time minus the paused time."""
    start = parse(started)
    if start is None:
        return 0.0
    end = parse(stopped) or (at or now())
    total = (end - start).total_seconds() / 60.0
    paused = float(paused_minutes)
    pa = parse(paused_at)
    if pa is not None and not stopped:
        paused += max(0.0, ((at or now()) - pa).total_seconds() / 60.0)
    return max(0.0, total - paused)


def clock_status(target: int, elapsed: float, stopped: bool, paused: bool) -> str:
    """H5: ok, warn, breached, met (stopped in time) or paused."""
    if stopped:
        return "met" if elapsed <= target else "breached"
    if elapsed > target:
        return "breached"
    if paused:
        return "paused"
    return "warn" if elapsed >= target * WARN_AT else "ok"


def next_states(state: str) -> list[str]:
    """Which states an incident may move to."""
    return {
        "new": ["open", "pending", "solved"],
        "open": ["pending", "solved"],
        "pending": ["open", "solved"],
        "solved": ["open"],
    }.get(state, [])


def approvals_needed(kind: str, risk: str) -> int:
    """H16: how many approvals a change needs."""
    if kind == "standard":
        return 0
    return 1 if kind == "emergency" else 2


def windows_overlap(a_start: str, a_end: str, b_start: str, b_end: str) -> bool:
    s1, e1, s2, e2 = parse(a_start), parse(a_end), parse(b_start), parse(b_end)
    if not (s1 and e1 and s2 and e2):
        return False
    return s1 < e2 and s2 < e1


def is_stale(updated: str, days: int = 180) -> bool:
    dt = parse(updated + " 00:00" if len(updated) == 10 else updated)
    return dt is not None and (now() - dt) > timedelta(days=days)


def fmt_minutes(m: float) -> str:
    m = int(round(m))
    if m < 60:
        return f"{m}m"
    if m < 1440:
        return f"{m // 60}h {m % 60}m"
    return f"{m // 1440}d {(m % 1440) // 60}h"
