# Changes - ServeDesk

## Numbers that disagreed (25 December)

**What was wrong.** The manager dashboard cut the "Agent load" chart to the busiest eight
of fourteen agents, so the bars added up to 33 while the same screen said 42 open with 7
unassigned. The agent workspace also reported "Group queue" and "SLA at risk" from lists
capped at 40 and 10 rows, so either figure could under-report against the database.

**What changed.**

- The load query returns every agent and manager, so the bars now add up to the open
  count minus the unassigned ones (35 + 7 = 42).
- `workspace()` returns `mine_total`, `queue_total` and `breaching_total` counted over
  every active ticket, and the three KPI tiles show those totals while the lists below
  stay paged.

## Known issue, not fixed (25 December)

Landing directly on a staff URL while signed out (`#/a/dashboard`) and then signing in
leaves the sign-in form on screen: the router sets the same hash it is already on, so no
`hashchange` fires and the dashboard is never drawn. Entering through the doors on the
landing page works normally.
