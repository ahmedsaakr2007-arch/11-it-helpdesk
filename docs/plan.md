# Plan (ServeDesk, IT helpdesk)

## Users
| User | What they do |
| --- | --- |
| Employee | Reports issues, follows tickets, orders from the catalog, reads knowledge articles, rates resolved tickets |
| Agent | Works the queue: incidents, problems, changes, requests, approvals, knowledge, assets |
| Manager or admin | Watches SLAs and load on the dashboard, reads reports, edits SLA targets and settings |

## Look
Modelled on ServiceNow: Wasabi Green #62D84E on Infinite Blue #032D42, a dark teal sidebar for agents, a top bar portal for employees, a state ribbon on forms, priority and SLA colour chips. Dark mode uses lighter teal surfaces. Light backgrounds carry dark text, dark backgrounds light text.

## Rules (H1-H20)
See README section 3. Enforced in logic/core.py, incidents.py and service.py, covered by tests/test_hub.py.

## Data (24 tables)
See README section 5.

## Demo data
First run builds 135 people, 360 incidents over 60 days with SLA clocks, 200 assets with dependencies, 52 requests with approvals, 12 changes, 6 problems, 23 knowledge articles and 194 ratings.

## Pages
Employee: Home, My tickets, Ticket, Report an issue, Catalog, Cart, My requests, Knowledge, Article, Notifications. Agent: Workspace, Incidents, Incident, Problems, Problem, Changes, Change, Requests, Request, Approvals, Knowledge, Article editor, Assets, Asset, Service map, People, Groups. Manager: Dashboard, Reports, SLA and settings, Activity.
