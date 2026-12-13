# ServeDesk

An IT service desk for one company: employees report a problem or order equipment, agents work the tickets against live SLA clocks, and managers watch queues, changes and customer satisfaction. One Python file, one SQLite database, no sign-up.

- **One ticket, one record.** Whatever the channel (portal, email, phone, walk-in), the ticket holds the caller, the category, the asset, impact and urgency, the assignment group and the whole conversation.
- **SLA clocks you can see.** Every priority has a response target and a resolution target in settings, in minutes. The clock starts when the ticket opens and again when the first reply goes out, and it pauses on hold. The list shows each ticket's SLA state, and it reads worst first: breached, then warning, then the rest, least time left at the top.
- **The ticket is a thread.** Updates carry who wrote them and when, and each one is a work note (internal) or a customer comment. Reply from the ticket; a stock reply fills the box in one click.
- **Four states, with the detail kept.** New, Open, Pending, Solved. The finer meaning stays on the record rather than being thrown away: a ticket being worked is Open, a held one is Pending with the reason it is waiting, and a solved ticket remembers whether it was resolved, closed later by the auto-close job, or cancelled with its reason. Every move is stamped with who made it and when, in the ticket's activity.
- **Around it:** problems and known errors, changes with approvals and risk, equipment requests from a catalog, knowledge articles, surveys, on-call, groups and the manager dashboard with SLA performance.

The database that ships with the app is made-up sample data: invented people, invented tickets, for a fictional company. Nothing in it is a real ticket or a real customer.

| Screenshot | What it shows |
| --- | --- |
| ![The ticket list](docs/screenshots/01-ticket-list.png) | The incident list: priority, caller, state, SLA state and age, breached first |
| ![A ticket](docs/screenshots/02-ticket-detail.png) | One ticket: the thread with timestamps, the reply box with the stock replies, the SLA clocks |
| ![A new ticket](docs/screenshots/03-new-ticket.png) | Reporting a new incident |
| ![Phone width](docs/screenshots/04-phone-ticket-list.png) | The same list at 390 px wide: each ticket stacks as a block with every field labelled |

---

## Desktop window

`python app.py` opens the app in a window of its own, never in a browser tab:

1. **pywebview** - a real desktop window (WebView2 on Windows). Install it once with
   `pip install pywebview`. The app still runs without it.
2. **Microsoft Edge or Google Chrome in app mode** - a window with no tabs and no
   address bar, used when pywebview is not installed.
3. **Your default browser** - the last resort, so the app always opens.

The server picks a free port every time, so all the projects can run at the same
time. Closing the window stops the server.

| Switch | What it does |
|---|---|
| `python app.py` | open the app window (the normal way) |
| `python app.py --browser` | use the default browser instead of a window |
| `python app.py --no-window` | serve only, open nothing (tests, servers) |
| `python app.py --check` | build everything and exit |

Building the .exe with auto-py-to-exe: **One File**, **Window Based**, Script
Location `app.py`, Additional Files `web` -> `web` and `data` -> `data`, an icon of your own
(this repository does not ship one), and in Advanced -> Hidden Imports add `webview`,
`webview.platforms.winforms`, `webview.platforms.edgechromium`, `clr` and
`clr_loader`. PyInstaller's bundled hooks then copy the WebView2 and .NET files
by themselves.

## Diagrams

The four design diagrams for the project, drawn before the build, are in `docs/`:

![Use case diagram](docs/01-use-case-diagram.png)
![Activity diagram](docs/02-activity-diagram.png)
![Sequence diagram](docs/03-sequence-diagram.png)
![Data flow diagram](docs/04-data-flow-diagram.png)

## Licence

MIT, in [LICENSE](LICENSE).
