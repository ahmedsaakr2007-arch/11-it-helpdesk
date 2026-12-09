"""Demo data for ServeDesk: a mid-size company with 60 days of IT history, built relative to today."""

from __future__ import annotations

import os
import random
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import Database  # noqa: E402
from logic import core  # noqa: E402

FIRST = ["Ahmed", "Omar", "Youssef", "Karim", "Mostafa", "Hassan", "Tarek", "Khaled", "Mahmoud", "Ali", "Sara", "Mona", "Nour", "Laila", "Dina", "Salma", "Hana", "Yasmin", "Rania", "Heba", "Amira", "Farah", "Nadia", "Reem", "Maya", "Jana", "Lina", "Mariam", "Aya", "Noha", "Daniel", "Emma", "Liam", "Olivia", "Noah", "Sofia", "Lucas", "Mia", "Ethan", "Chloe"]
LAST = ["Hassan", "Farouk", "Nabil", "Haddad", "Mostafa", "Sabry", "Rizk", "Tawfik", "Reyes", "Brooks", "Nguyen", "Khalil", "Mansour", "Fahmy", "Saleh", "Amin", "Gamal", "Zaki", "Ismail", "Soliman", "Adel", "Kamal", "Lotfy", "Yassin", "Bakr", "Schmidt", "Rossi", "Silva", "Patel", "Kim"]
DEPTS = ["Finance", "Sales", "Marketing", "Human Resources", "Operations", "Legal", "Engineering", "Customer Support", "Procurement", "Executive Office"]
LOCS = ["Cairo HQ", "Alexandria Office", "Dubai Office", "London Office", "Remote"]

CATS = [("Hardware", "Laptop", "laptop", "#2D8FDD"), ("Hardware", "Printer", "printer", "#2D8FDD"), ("Hardware", "Monitor and dock", "monitor", "#2D8FDD"), ("Hardware", "Mobile phone", "phone", "#2D8FDD"),
        ("Software", "Office apps", "app", "#8952A1"), ("Software", "ERP", "app", "#8952A1"), ("Software", "CRM", "app", "#8952A1"), ("Software", "Browser", "app", "#8952A1"),
        ("Network", "VPN", "shield", "#00AE91"), ("Network", "Wi-Fi", "wifi", "#00AE91"), ("Network", "Internet outage", "wifi", "#00AE91"),
        ("Accounts", "Password reset", "key", "#F08A24"), ("Accounts", "Access request", "key", "#F08A24"), ("Accounts", "MFA", "key", "#F08A24"),
        ("Security", "Phishing", "alert", "#D13B3B"), ("Security", "Malware", "alert", "#D13B3B"), ("Security", "Lost device", "alert", "#D13B3B"),
        ("Email", "Mailbox", "mail", "#0C9ED9"), ("Email", "Calendar", "mail", "#0C9ED9")]

TITLES = {
    "Laptop": ["Laptop will not turn on", "Laptop battery drains in an hour", "Laptop screen flickers", "Laptop very slow after update", "Keyboard keys not working"],
    "Printer": ["Printer on 3rd floor offline", "Printer jams on every page", "Cannot print to the finance printer", "Scanner does not send email"],
    "Monitor and dock": ["Second monitor not detected", "Docking station not charging laptop", "Monitor shows blue tint"],
    "Mobile phone": ["Company phone cannot sync email", "Phone screen cracked", "Need a new SIM card"],
    "Office apps": ["Excel crashes when opening large file", "Word keeps freezing", "Teams cannot share screen", "Outlook add-in missing"],
    "ERP": ["ERP invoice posting error", "ERP report returns empty", "Cannot approve purchase order in ERP"],
    "CRM": ["CRM contact sync failed", "CRM dashboard will not load", "Duplicate accounts in CRM"],
    "Browser": ["Browser blocks internal site certificate", "Pop-ups on every page"],
    "VPN": ["VPN disconnects every 10 minutes", "VPN says authentication failed", "VPN very slow from home"],
    "Wi-Fi": ["Wi-Fi drops in meeting room B", "Cannot join guest Wi-Fi", "Wi-Fi slow on 2nd floor"],
    "Internet outage": ["No internet at the branch office", "Internet very slow for the whole floor"],
    "Password reset": ["Forgot my password", "Account locked after too many tries", "Password expired while travelling"],
    "Access request": ["Need access to the shared finance folder", "Need access to the CRM admin role", "Cannot open the HR portal"],
    "MFA": ["New phone, need to move authenticator", "MFA code not arriving"],
    "Phishing": ["Suspicious email asking for gift cards", "Clicked a link in a strange email", "Fake invoice from unknown vendor"],
    "Malware": ["Antivirus found a threat on my laptop", "Browser redirects to ad sites"],
    "Lost device": ["Lost my company phone at the airport", "Laptop stolen from car"],
    "Mailbox": ["Mailbox is full", "Cannot send to external addresses", "Shared mailbox missing in Outlook"],
    "Calendar": ["Meeting invites show wrong time zone", "Cannot see colleague's calendar"],
}
RES_CODES = ["Fixed by agent", "Restarted service", "Replaced hardware", "User training", "Password reset", "Configuration change", "Workaround given", "Vendor fix", "Cannot reproduce"]

# The seed is written in the old six-state vocabulary; this is where it lands.
SEED_STATE = {
    "new": ("new", ""),
    "in_progress": ("open", "in_progress"),
    "on_hold": ("pending", "on_hold"),
    "resolved": ("solved", "resolved"),
    "closed": ("solved", "closed"),
    "canceled": ("solved", "canceled"),
}
CHANNELS = ["portal", "portal", "portal", "email", "phone", "chat", "walk-up"]
NOTES = ["Called the user and confirmed the symptom.", "Checked the logs, nothing unusual yet.", "Asked the user to restart and test again.", "Remote session started, looking at the settings.", "Escalated to the second line.", "Waiting for a part to arrive.", "Tested on another device, same result.", "Applied the standard fix from the knowledge base."]

KB = [
    ("Reset your password", "Accounts", "password reset account locked", "Open the sign-in page and choose Forgot password. Enter your work email. You get a code on your phone. Pick a new password of 12 characters or more. If the account is locked, wait 15 minutes or ask the Service Desk."),
    ("Set up multi-factor authentication on a new phone", "Accounts", "mfa authenticator phone", "Install the authenticator app. Open the security page, choose Add device, scan the code. Keep your old phone until the new one works. The Service Desk can reset MFA after a call-back check."),
    ("Connect to the company VPN", "Network", "vpn remote home", "Open the VPN client and choose Northwind. Sign in with your work account and approve the MFA prompt. If it disconnects, switch from Wi-Fi to cable and update the client from the software portal."),
    ("Fix slow Wi-Fi in the office", "Network", "wifi slow wireless", "Forget the network and join again. Move closer to an access point. Turn off the VPN for a test. Report the room and time so Network Operations can check the access point."),
    ("Printer is offline: what to do", "Hardware", "printer offline print queue", "Check the printer screen for errors. Remove stuck jobs from the queue. Restart the Print Spooler service. If the printer shows offline for everyone, log an incident with the printer tag."),
    ("Laptop will not start", "Hardware", "laptop boot power battery", "Hold the power button for 15 seconds, then plug in the charger for 30 minutes. If a light shows, start again. If nothing happens, log an incident and we arrange a loan laptop."),
    ("Second monitor is not detected", "Hardware", "monitor display dock hdmi", "Reseat the cable at both ends. Press Windows + P and choose Extend. Update the display driver from the software portal. Try another port on the dock."),
    ("Excel crashes on large files", "Software", "excel crash large file", "Open Excel in safe mode (hold Ctrl while starting). Turn off add-ins one by one. Save the file as .xlsb to shrink it. If it still crashes send us the file name."),
    ("Teams: share your screen", "Software", "teams screen share meeting", "In the call choose Share, then pick a window or the whole screen. On a Mac allow screen recording in System Settings. Restart Teams after you grant the permission."),
    ("Report a phishing email", "Security", "phishing email suspicious", "Do not click links or open files. Use the Report Phishing button in Outlook. If you already clicked, call the Service Desk now and change your password."),
    ("Lost or stolen device checklist", "Security", "lost stolen device laptop phone", "Tell the Service Desk at once, day or night. We lock the account and wipe the device. File a police report for theft. You get a loan device within one working day."),
    ("Request access to a shared folder", "Accounts", "access shared folder permission", "Open the Service Catalog and choose Shared folder access. Name the folder and say why you need it. Your manager approves, then Identity and Access grants it, usually within one working day."),
    ("Free up space in your mailbox", "Email", "mailbox full quota archive", "Empty Deleted Items, then turn on Online Archive in Outlook. Large attachments are best moved to OneDrive. The mailbox limit is 50 GB."),
    ("Outlook shows the wrong time zone", "Email", "calendar time zone invite", "Set the time zone in Windows first, then in Outlook options under Calendar. Remove and re-add the meeting if it still shows the old time."),
    ("Install software from the portal", "Software", "install software portal approved", "Open the Software Portal from the Start menu, find the app and press Install. If it is not listed, request it from the catalog. Paid software needs manager approval."),
    ("Join guest Wi-Fi", "Network", "guest wifi visitor", "Choose Northwind-Guest and open any web page. Enter the visitor code from reception. The code works for 24 hours."),
    ("Set up your company phone email", "Hardware", "phone email sync mobile", "Install the Outlook app. Sign in with your work email and approve the device management profile. Do not use the built-in mail app."),
    ("Clear browser cache and cookies", "Software", "browser cache cookies site", "Press Ctrl + Shift + Delete, choose All time, tick cookies and cache and clear. Close the browser and open the site again."),
    ("ERP: how to post an invoice", "Software", "erp invoice post finance", "Open Accounts Payable, choose the invoice, check the three-way match and press Post. If you see a period error, ask Finance to open the period."),
    ("What to do when the internet is down at a branch", "Network", "internet outage branch router", "Check the router lights. Power the router off for 30 seconds and on again. If lights stay red, call Network Operations with your branch code. A 4G backup router is kept at reception."),
]

CATALOG = [
    ("New laptop", "Hardware", "A standard company laptop with dock.", "laptop", 1450.0, 1, "Field Support", 5, 1),
    ("Laptop loan", "Hardware", "A loan laptop for up to 14 days.", "laptop", 0.0, 0, "Field Support", 1, 1),
    ("Extra monitor", "Hardware", "A 27 inch monitor with cable.", "monitor", 220.0, 1, "Field Support", 3, 1),
    ("Headset", "Hardware", "A wired USB headset.", "headset", 45.0, 0, "Field Support", 2, 0),
    ("New mobile phone", "Hardware", "Company mobile phone with a SIM.", "phone", 780.0, 1, "Field Support", 5, 0),
    ("Shared folder access", "Access", "Read or write access to a shared folder.", "folder", 0.0, 1, "Identity and Access", 1, 1),
    ("New starter account", "Access", "Accounts, mailbox and groups for a new colleague.", "user", 0.0, 1, "Identity and Access", 2, 1),
    ("VPN access", "Access", "Remote access for staff who travel or work from home.", "shield", 0.0, 1, "Network Operations", 1, 1),
    ("Install software", "Software", "Ask for an app that is not in the portal.", "app", 120.0, 1, "Applications", 3, 1),
    ("Adobe Creative license", "Software", "One year of Adobe Creative Cloud.", "app", 650.0, 1, "Applications", 2, 0),
    ("Meeting room setup", "Services", "Set up a room with screen and camera for an event.", "monitor", 0.0, 0, "Service Desk", 2, 0),
    ("Mailbox size increase", "Services", "Raise your mailbox limit to 100 GB.", "mail", 0.0, 1, "Applications", 1, 0),
    ("Phone number forwarding", "Services", "Forward your desk phone to a mobile.", "phone", 0.0, 0, "Network Operations", 1, 0),
    ("Data restore", "Services", "Restore a deleted file or folder from backup.", "database", 0.0, 0, "Applications", 1, 1),
    ("Security review", "Services", "Ask Security Operations to review a vendor or app.", "shield", 0.0, 0, "Security Operations", 5, 0),
    ("Office move", "Services", "Move your desk equipment to a new seat or floor.", "box", 0.0, 0, "Field Support", 3, 0),
]

ASSET_KINDS = [("Laptop", "Dell Latitude 7440", 1450), ("Laptop", "MacBook Pro 14", 2100), ("Laptop", "HP EliteBook 840", 1380), ("Monitor", "Dell U2723QE", 520), ("Phone", "iPhone 15", 780), ("Printer", "HP LaserJet M507", 640)]


def P(text: str):
    return core.parse(text) or core.now()


def seed(path: str) -> None:
    rnd = random.Random(2026)
    if os.path.exists(path):
        os.remove(path)
    db = Database(path)
    db.init_schema()
    now = core.now()

    def ts(minutes_ago: float) -> str:
        return core.stamp(now - timedelta(minutes=minutes_ago))

    def day(days_ago: float) -> str:
        return core.stamp(now - timedelta(days=days_ago))

    for k, v in {"company": "Northwind Systems", "auto_close_days": "3", "freeze_start": (now + timedelta(days=21)).date().isoformat(), "freeze_end": (now + timedelta(days=24)).date().isoformat()}.items():
        db.insert("settings", {"key": k, "value": v})
    for pr in range(1, 6):
        r, s = core.SLA_DEFAULTS[pr]
        db.insert("sla_defs", {"name": f"P{pr} response", "priority": pr, "kind": "response", "minutes": r})
        db.insert("sla_defs", {"name": f"P{pr} resolution", "priority": pr, "kind": "resolution", "minutes": s})

    cat_id: dict[str, int] = {}
    for parent, name, icon, color in CATS:
        cat_id[name] = db.insert("categories", {"name": name, "parent": parent, "icon": icon, "color": color})

    groups = {"Service Desk": ("First line support for everything.", "#62D84E"), "Network Operations": ("Network, VPN, Wi-Fi and internet.", "#00AE91"), "Applications": ("Business apps, ERP, CRM and mail.", "#8952A1"),
              "Security Operations": ("Phishing, malware and lost devices.", "#D13B3B"), "Identity and Access": ("Accounts, passwords, MFA and access.", "#F08A24"), "Field Support": ("Hardware, loans and on-site work.", "#2D8FDD")}
    gid: dict[str, int] = {}
    for name, (desc, color) in groups.items():
        gid[name] = db.insert("groups", {"name": name, "description": desc, "email": name.lower().replace(" ", ".") + "@northwind.example", "color": color})

    # ---------------------------------------------------------------- people
    used: set[str] = set()

    def person(role: str, title: str, dept: str, vip: int = 0, manager: int | None = None, name: str | None = None) -> int:
        while True:
            nm = name or f"{rnd.choice(FIRST)} {rnd.choice(LAST)}"
            if nm not in used:
                used.add(nm)
                break
            name = None
        email = nm.lower().replace(" ", ".") + "@northwind.example"
        return db.insert("users", {"name": nm, "email": email, "title": title, "department": dept, "location": rnd.choice(LOCS), "phone": f"+20 10 {rnd.randint(1000, 9999)} {rnd.randint(1000, 9999)}", "role": role, "vip": vip, "manager_id": manager, "avatar": ""})

    admin = person("admin", "IT Director", "IT", 1, None, "Dina Farouk")
    mgr1 = person("manager", "Service Delivery Manager", "IT", 0, admin, "Omar Haddad")
    mgr2 = person("manager", "Infrastructure Manager", "IT", 0, admin, "Salma Nabil")
    agent_titles = ["Service Desk Analyst", "Network Engineer", "Applications Engineer", "Security Analyst", "Identity Engineer", "Field Technician"]
    agents = [person("agent", agent_titles[i % 6], "IT", 0, mgr1 if i % 2 == 0 else mgr2) for i in range(12)]
    group_order = ["Service Desk", "Network Operations", "Applications", "Security Operations", "Identity and Access", "Field Support"]
    for i, a in enumerate(agents):
        g = group_order[i % 6]
        db.insert("group_members", {"group_id": gid[g], "user_id": a, "lead": 1 if i < 6 else 0})
        if i % 4 == 0:
            db.insert("group_members", {"group_id": gid["Service Desk"], "user_id": a, "lead": 0}) if g != "Service Desk" else None
    for m in (mgr1, mgr2):
        db.insert("group_members", {"group_id": gid["Service Desk"], "user_id": m, "lead": 0})
    heads = [person("user", f"{d} Director", d, 1, None) for d in DEPTS]
    staff: list[int] = []
    for d in DEPTS:
        boss = heads[DEPTS.index(d)]
        for _ in range(11):
            staff.append(person("user", rnd.choice(["Analyst", "Specialist", "Coordinator", "Associate", "Officer"]), d, 0, boss))
    everyone = heads + staff
    for g in group_order:
        start = now - timedelta(days=now.weekday())
        for w in range(4):
            members = [r["user_id"] for r in db.rows("SELECT user_id FROM group_members WHERE group_id = ?", [gid[g]])]
            db.insert("on_call", {"group_id": gid[g], "user_id": members[w % len(members)], "starts": core.stamp(start + timedelta(days=7 * w - 7)), "ends": core.stamp(start + timedelta(days=7 * w))})

    # department heads report to the IT director so every request has an approver
    db.run("UPDATE users SET manager_id = 1 WHERE role = 'user' AND manager_id IS NULL")

    # ---------------------------------------------------------------- assets
    infra: dict[str, int] = {}
    infra_defs = [("Server", "SRV-DC01", "Domain controller 1", 1), ("Server", "SRV-DC02", "Domain controller 2", 1), ("Server", "SRV-ERP01", "ERP application server", 1), ("Database", "DB-ERP01", "ERP database (SQL)", 1), ("Server", "SRV-MAIL01", "Mail gateway", 2),
                  ("Server", "SRV-FILE01", "File server", 2), ("Server", "SRV-PRINT01", "Print server", 3), ("Network", "NET-CORE01", "Core switch Cairo", 1), ("Network", "NET-FW01", "Edge firewall", 1), ("Network", "NET-VPN01", "VPN concentrator", 1),
                  ("Network", "NET-WLC01", "Wi-Fi controller", 2), ("Network", "NET-BR-ALX", "Alexandria branch router", 3), ("Application", "APP-CRM", "CRM (cloud)", 2), ("Application", "APP-HR", "HR portal", 3), ("Service", "SVC-EMAIL", "Email service", 1), ("Service", "SVC-VPN", "Remote access service", 1), ("Service", "SVC-ERP", "Finance ERP service", 1)]
    for kind, tag, name, crit in infra_defs:
        infra[tag] = db.insert("assets", {"tag": tag, "name": name, "kind": kind, "model": "", "serial": f"SN{rnd.randint(100000, 999999)}", "status": "in_use", "owner_id": None, "location": "Data center" if kind in ("Server", "Database", "Network") else "Cloud", "criticality": crit, "purchased": (now - timedelta(days=rnd.randint(200, 1500))).date().isoformat(), "warranty_end": (now + timedelta(days=rnd.randint(20, 900))).date().isoformat(), "cost": float(rnd.randint(2000, 40000))})
    for parent, child, rel in [("SRV-DC01", "SVC-EMAIL", "authenticates"), ("SRV-MAIL01", "SVC-EMAIL", "runs"), ("NET-VPN01", "SVC-VPN", "runs"), ("NET-FW01", "NET-VPN01", "protects"), ("NET-CORE01", "NET-FW01", "connects"), ("SRV-ERP01", "SVC-ERP", "runs"), ("DB-ERP01", "SRV-ERP01", "stores data for"), ("NET-CORE01", "NET-WLC01", "connects"), ("NET-CORE01", "NET-BR-ALX", "connects"), ("SRV-PRINT01", "SRV-FILE01", "shares"), ("SRV-DC02", "SRV-DC01", "replicates")]:
        db.insert("asset_links", {"parent_id": infra[parent], "child_id": infra[child], "relation": rel})
    devices: list[tuple[int, int]] = []
    for n, uid in enumerate(everyone):
        kind, model, cost = rnd.choice(ASSET_KINDS[:3])
        warranty = (now + timedelta(days=rnd.randint(-100, 800))).date().isoformat()
        aid = db.insert("assets", {"tag": f"LT-{1000 + n}", "name": f"{kind} {model}", "kind": kind, "model": model, "serial": f"SN{rnd.randint(100000, 999999)}", "status": "in_use", "owner_id": uid, "location": rnd.choice(LOCS), "criticality": 3, "purchased": (now - timedelta(days=rnd.randint(30, 1400))).date().isoformat(), "warranty_end": warranty, "cost": float(cost)})
        devices.append((aid, uid))
        if n % 3 == 0:
            db.insert("assets", {"tag": f"MN-{1000 + n}", "name": "Monitor Dell U2723QE", "kind": "Monitor", "model": "Dell U2723QE", "serial": f"SN{rnd.randint(100000, 999999)}", "status": "in_use", "owner_id": uid, "location": "Cairo HQ", "criticality": 4, "purchased": (now - timedelta(days=rnd.randint(30, 900))).date().isoformat(), "warranty_end": (now + timedelta(days=rnd.randint(100, 900))).date().isoformat(), "cost": 520.0})
    for n in range(8):
        db.insert("assets", {"tag": f"PR-{200 + n}", "name": f"Printer floor {n % 4 + 1}", "kind": "Printer", "model": "HP LaserJet M507", "serial": f"SN{rnd.randint(100000, 999999)}", "status": "in_use", "owner_id": None, "location": f"Cairo HQ floor {n % 4 + 1}", "criticality": 4, "purchased": (now - timedelta(days=500)).date().isoformat(), "warranty_end": (now + timedelta(days=rnd.randint(10, 400))).date().isoformat(), "cost": 640.0})
    for n in range(10):
        db.insert("assets", {"tag": f"LT-S{n}", "name": "Laptop Dell Latitude 7440", "kind": "Laptop", "model": "Dell Latitude 7440", "serial": f"SN{rnd.randint(100000, 999999)}", "status": "in_stock", "owner_id": None, "location": "IT store", "criticality": 4, "purchased": (now - timedelta(days=60)).date().isoformat(), "warranty_end": (now + timedelta(days=900)).date().isoformat(), "cost": 1450.0})
    for n in range(4):
        db.insert("assets", {"tag": f"LT-X{n}", "name": "Laptop HP EliteBook 840", "kind": "Laptop", "model": "HP EliteBook 840", "serial": f"SN{rnd.randint(100000, 999999)}", "status": "retired", "owner_id": None, "location": "Disposal", "criticality": 5, "purchased": (now - timedelta(days=1700)).date().isoformat(), "warranty_end": (now - timedelta(days=500)).date().isoformat(), "cost": 1100.0})
    db.insert("assets", {"tag": "LT-R1", "name": "Laptop Dell Latitude 7440", "kind": "Laptop", "model": "Dell Latitude 7440", "serial": "SN555001", "status": "repair", "owner_id": None, "location": "Repair bench", "criticality": 4, "purchased": (now - timedelta(days=400)).date().isoformat(), "warranty_end": (now + timedelta(days=300)).date().isoformat(), "cost": 1450.0})

    # ---------------------------------------------------------------- knowledge
    kb_ids: list[int] = []
    for n, (title, cat, tags, body) in enumerate(KB):
        cname = {"Accounts": "Password reset", "Network": "VPN", "Hardware": "Laptop", "Software": "Office apps", "Security": "Phishing", "Email": "Mailbox"}[cat]
        kb_ids.append(db.insert("kb_articles", {"number": f"KB{n + 1:07d}", "title": title, "body": body, "category_id": cat_id[cname], "author_id": rnd.choice(agents), "state": "published", "views": rnd.randint(40, 1800), "updated": (now - timedelta(days=rnd.randint(5, 260))).date().isoformat(), "tags": tags}))
    for n, t in enumerate(["Draft: new starter checklist", "Draft: MFA on Android 15", "Review: guest Wi-Fi policy"]):
        db.insert("kb_articles", {"number": f"KB{len(KB) + n + 1:07d}", "title": t, "body": "Work in progress. Steps will be added after review by the owning group.", "category_id": cat_id["MFA"], "author_id": rnd.choice(agents), "state": "draft" if n < 2 else "review", "views": 0, "updated": now.date().isoformat(), "tags": "draft"})
    for kid in kb_ids:
        for _ in range(rnd.randint(2, 10)):
            db.insert("kb_feedback", {"article_id": kid, "user_id": rnd.choice(everyone), "helpful": 1 if rnd.random() < 0.82 else 0, "created": day(rnd.randint(1, 50))})
    # one vote per (article, user): the loop above can repeat a user, so remove duplicates
    db.run("DELETE FROM kb_feedback WHERE id NOT IN (SELECT MIN(id) FROM kb_feedback GROUP BY article_id, user_id)")

    # ---------------------------------------------------------------- problems
    pdefs = [("Intermittent VPN disconnects on firmware 9.1", "VPN", "analysis", 2, "", "Switch to the TCP profile or cable."), ("Printer spooler crashes on SRV-PRINT01", "Printer", "known_error", 3, "Memory leak in driver 7.2", "Restart the Print Spooler service."),
             ("ERP invoice posting times out at month end", "ERP", "analysis", 2, "", ""), ("Phishing wave using fake payroll notices", "Phishing", "resolved", 2, "Mail filter rule missed the sender domain", "Report and delete."),
             ("Outlook add-in crashes after update 16.0.18", "Office apps", "new", 3, "", ""), ("Wi-Fi drops in meeting room B", "Wi-Fi", "known_error", 3, "Channel overlap with the neighbour access point", "Use the cable dock in room B.")]
    prob_ids = []
    for n, (title, cat, state, pr, root, work) in enumerate(pdefs):
        g = gid["Network Operations"] if cat in ("VPN", "Wi-Fi") else gid["Applications"] if cat in ("ERP", "Office apps") else gid["Security Operations"] if cat == "Phishing" else gid["Field Support"]
        prob_ids.append(db.insert("problems", {"number": f"PRB{n + 1:07d}", "title": title, "description": "Several incidents point to the same cause.", "category_id": cat_id[cat], "state": state, "priority": pr, "root_cause": root, "workaround": work, "group_id": g, "assignee_id": rnd.choice(agents), "opened": day(rnd.randint(10, 40)), "resolved": day(3) if state == "resolved" else ""}))

    # ---------------------------------------------------------------- incidents (60 days of history)
    cat_names = list(TITLES.keys())
    weights = [6, 3, 2, 2, 6, 3, 2, 2, 5, 4, 2, 9, 5, 3, 2, 1, 1, 4, 2]
    prob_cat = {"VPN": prob_ids[0], "Printer": prob_ids[1], "ERP": prob_ids[2], "Phishing": prob_ids[3], "Office apps": prob_ids[4], "Wi-Fi": prob_ids[5]}
    members_of = {g: [r["user_id"] for r in db.rows("SELECT user_id FROM group_members WHERE group_id = ?", [gid[g]])] for g in gid}
    route = {"Hardware": "Field Support", "Software": "Applications", "Network": "Network Operations", "Accounts": "Identity and Access", "Security": "Security Operations", "Email": "Applications"}
    parent_of = {n: p for p, n, _, _ in CATS}
    vips = {r["id"] for r in db.rows("SELECT id FROM users WHERE vip = 1")}

    def add_incident(n: int, opened_ago_min: float, state: str, force_p: int | None = None, cname: str | None = None, hold: str = "") -> int:
        cname = cname or rnd.choices(cat_names, weights)[0]
        caller = rnd.choice(everyone)
        impact = rnd.choices([1, 2, 3], [1, 3, 8])[0] if force_p is None else 1
        urgency = rnd.choices([1, 2, 3], [1, 4, 8])[0] if force_p is None else 1
        pr = core.priority_of(impact, urgency, caller in vips)
        group = gid[route[parent_of[cname]]] if rnd.random() < 0.9 else gid["Service Desk"]
        gname = next(k for k, v in gid.items() if v == group)
        assignee = rnd.choice(members_of[gname]) if state != "new" or rnd.random() < 0.3 else None
        opened = ts(opened_ago_min)
        asset_id = None
        if cname in ("Laptop", "Monitor and dock", "Mobile phone") and rnd.random() < 0.8:
            asset_id = rnd.choice(devices)[0]
        elif cname == "Printer":
            asset_id = db.value("SELECT id FROM assets WHERE kind = 'Printer' ORDER BY RANDOM() LIMIT 1", [], None)
        elif cname == "VPN":
            asset_id = infra["NET-VPN01"]
        elif cname in ("Wi-Fi",):
            asset_id = infra["NET-WLC01"]
        elif cname == "ERP":
            asset_id = infra["SRV-ERP01"]
        elif cname in ("Mailbox", "Calendar"):
            asset_id = infra["SVC-EMAIL"]
        title = rnd.choice(TITLES[cname])
        pid = prob_cat.get(cname) if rnd.random() < 0.18 else None
        resolved_at, closed_at, first = "", "", ""
        rcode, rnotes, reopen = "", "", 0
        resp_min, res_min = core.sla_minutes(pr, "response"), core.sla_minutes(pr, "resolution")
        if state in ("resolved", "closed"):
            took = res_min * rnd.choice([0.15, 0.3, 0.5, 0.7, 0.9, 1.2, 0.4, 0.6]) if rnd.random() < 0.88 else res_min * rnd.uniform(1.1, 2.5)
            took = min(took, opened_ago_min - 5) if opened_ago_min > 10 else took
            resolved_at = core.stamp(P(opened) + timedelta(minutes=max(5, took))) if P(opened) else ""
            first = core.stamp(P(opened) + timedelta(minutes=max(1, min(took, resp_min * rnd.choice([0.2, 0.5, 0.8, 1.4]))))) if P(opened) else ""
            rcode = rnd.choice(RES_CODES)
            rnotes = f"{rcode}. Confirmed with the caller that it works now."
            reopen = 1 if rnd.random() < 0.05 else 0
            if state == "closed":
                closed_at = core.stamp(P(resolved_at) + timedelta(days=3)) if P(resolved_at) else ""
        elif state == "in_progress" or (state == "on_hold"):
            first = core.stamp(P(opened) + timedelta(minutes=min(resp_min * 0.6, opened_ago_min * 0.5))) if P(opened) else ""
        iid = db.insert("incidents", {"number": f"INC{n:07d}", "short": title, "description": f"{title}. Reported by {db.value('SELECT name FROM users WHERE id = ?', [caller], '')} from {db.value('SELECT location FROM users WHERE id = ?', [caller], '')}.", "caller_id": caller, "category_id": cat_id[cname], "asset_id": asset_id, "channel": rnd.choice(CHANNELS),
                                      "impact": impact, "urgency": urgency, "priority": pr, "state": SEED_STATE[state][0], "stage": SEED_STATE[state][1], "hold_reason": hold, "group_id": group, "assignee_id": assignee, "problem_id": pid, "major": 1 if pr == 1 else 0, "opened": opened,
                                      "first_response": first, "resolved": resolved_at, "closed": closed_at, "resolution_code": rcode, "resolution_notes": rnotes, "reopen_count": reopen})
        # clocks
        for kind, target in (("response", resp_min), ("resolution", res_min)):
            stopped = ""
            breached = 0
            if kind == "response" and first:
                stopped = first
                breached = 1 if (P(first) - P(opened)).total_seconds() / 60 > target else 0 
            if kind == "resolution" and resolved_at:
                stopped = resolved_at
                breached = 1 if (P(resolved_at) - P(opened)).total_seconds() / 60 > target else 0 
            paused_at = ts(rnd.randint(30, 300)) if (state == "on_hold" and kind == "resolution") else ""
            db.insert("sla_clocks", {"incident_id": iid, "kind": kind, "target_minutes": target, "started": opened, "paused_minutes": 0, "paused_at": paused_at, "stopped": stopped, "breached": breached})
        db.insert("incident_updates", {"incident_id": iid, "author_id": caller, "kind": "system", "body": f"Incident opened as P{pr} {core.PRIORITY_NAMES[pr]}", "created": opened})
        if state != "new" and assignee:
            db.insert("incident_updates", {"incident_id": iid, "author_id": assignee, "kind": "work_note", "body": rnd.choice(NOTES), "created": first or opened})
            if rnd.random() < 0.6:
                db.insert("incident_updates", {"incident_id": iid, "author_id": assignee, "kind": "comment", "body": "Hello, I am looking at this now. I will update you soon.", "created": first or opened})
        if resolved_at:
            db.insert("incident_updates", {"incident_id": iid, "author_id": assignee or agents[0], "kind": "system", "body": f"State changed to solved: {rnotes}", "created": resolved_at})
            if rnd.random() < 0.55:
                score = rnd.choices([5, 4, 3, 2, 1], [9, 5, 2, 1, 1])[0]
                db.insert("surveys", {"incident_id": iid, "user_id": caller, "score": score, "comment": rnd.choice(["Fast and friendly", "Fixed, thanks", "Took a while", "Great help", "Had to ask twice", ""]), "created": resolved_at})
        return iid

    n = 1
    for d in range(60, 0, -1):
        for _ in range(rnd.randint(4, 9) if d % 7 not in (1, 2) else rnd.randint(1, 3)):
            age = d * 1440 - rnd.randint(0, 1000)
            state = "closed" if d > 4 else rnd.choice(["resolved", "closed", "resolved"])
            add_incident(n, age, state)
            n += 1
    # today's work in progress
    for _ in range(26):
        add_incident(n, rnd.randint(20, 2400), rnd.choice(["in_progress", "in_progress", "new", "in_progress"]))
        n += 1
    for hold in ("awaiting_caller", "awaiting_vendor", "awaiting_change", "awaiting_caller", "awaiting_problem"):
        add_incident(n, rnd.randint(600, 4000), "on_hold", hold=hold)
        n += 1
    for _ in range(5):                      # old and breaching
        add_incident(n, rnd.randint(3000, 9000), "in_progress", cname=rnd.choice(["Access request", "CRM", "Mailbox"]))
        n += 1
    major1 = add_incident(n, 52, "in_progress", force_p=1, cname="VPN")
    n += 1
    major2 = add_incident(n, 18, "new", force_p=1, cname="Internet outage")
    n += 1
    db.update("incidents", major1, {"short": "VPN down for all remote staff", "asset_id": infra["NET-VPN01"], "problem_id": prob_ids[0]})
    db.update("incidents", major2, {"short": "Alexandria branch has no internet", "asset_id": infra["NET-BR-ALX"]})
    for k in range(4):                      # children of the major incident
        cid = add_incident(n, rnd.randint(5, 45), "in_progress", cname="VPN")
        db.update("incidents", cid, {"parent_id": major1})
        n += 1
    for iid in db.rows("SELECT id FROM incidents WHERE state = 'solved' AND stage = 'closed' AND reopen_count = 0 LIMIT 1"):
        pass

    # ---------------------------------------------------------------- catalog and requests
    cat_item_ids: list[int] = []
    for name, category, desc, icon, price, appr, grp, days, pop in CATALOG:
        cat_item_ids.append(db.insert("catalog_items", {"name": name, "category": category, "description": desc, "icon": icon, "price": price, "needs_approval": appr, "fulfil_group_id": gid[grp], "delivery_days": days, "active": 1, "popular": pop}))
    states = ["fulfilled"] * 28 + ["in_progress"] * 8 + ["awaiting_approval"] * 7 + ["approved"] * 4 + ["rejected"] * 3 + ["canceled"] * 2
    for i, st in enumerate(states):
        req = rnd.choice(staff)
        manager = db.value("SELECT manager_id FROM users WHERE id = ?", [req], None)
        chosen = rnd.sample(range(len(CATALOG)), rnd.randint(1, 2))
        if st == "awaiting_approval":
            chosen = [c for c in chosen if CATALOG[c][5]] or [0]
        total = sum(CATALOG[c][4] for c in chosen)
        opened_ago = rnd.randint(1, 50) if st in ("fulfilled", "rejected", "canceled") else rnd.randint(0, 5)
        rid = db.insert("requests", {"number": f"REQ{i + 1:07d}", "requester_id": req, "for_user_id": None, "state": st, "opened": day(opened_ago), "due": day(opened_ago - max(CATALOG[c][7] for c in chosen)), "total": total, "justification": "Needed for my daily work." if any(CATALOG[c][5] for c in chosen) else "",
                                      "group_id": gid[CATALOG[chosen[0]][6]], "assignee_id": rnd.choice(agents) if st in ("in_progress", "fulfilled") else None, "closed": day(max(0, opened_ago - 3)) if st in ("fulfilled", "rejected", "canceled") else ""})
        for c in chosen:
            istate = {"fulfilled": "done", "in_progress": "in_progress", "rejected": "canceled", "canceled": "canceled"}.get(st, "pending")
            db.insert("request_items", {"request_id": rid, "catalog_id": cat_item_ids[c], "qty": 1, "price": CATALOG[c][4], "state": istate})
        if any(CATALOG[c][5] for c in chosen) and manager:
            a_state = {"awaiting_approval": "requested", "rejected": "rejected", "canceled": "rejected"}.get(st, "approved")
            db.insert("approvals", {"subject": "request", "subject_id": rid, "approver_id": manager, "state": a_state, "comment": "Not in budget." if st == "rejected" else "", "created": day(opened_ago), "decided": day(max(0, opened_ago - 1)) if a_state != "requested" else ""})
            if total > core.REQUEST_LIMIT:
                db.insert("approvals", {"subject": "request", "subject_id": rid, "approver_id": mgr1, "state": a_state if a_state != "requested" else "requested", "comment": "", "created": day(opened_ago), "decided": day(max(0, opened_ago - 1)) if a_state != "requested" else ""})

    # ---------------------------------------------------------------- changes
    chg = [("Patch domain controllers (monthly)", "standard", "low", "closed", "SRV-DC01", -20), ("Upgrade VPN firmware to 9.2", "normal", "high", "scheduled", "NET-VPN01", 5), ("Replace core switch fan modules", "normal", "moderate", "authorize", "NET-CORE01", 9),
           ("Migrate file server to new storage", "normal", "high", "assess", "SRV-FILE01", 14), ("Emergency fix: mail gateway TLS certificate", "emergency", "high", "closed", "SRV-MAIL01", -6), ("ERP month-end index rebuild", "standard", "low", "scheduled", "DB-ERP01", 3),
           ("Roll out Wi-Fi channel plan", "normal", "moderate", "implement", "NET-WLC01", 0), ("Retire old print server", "normal", "low", "draft", "SRV-PRINT01", 18), ("Firewall rule review", "standard", "low", "review", "NET-FW01", -1), ("Change DNS forwarders", "normal", "moderate", "closed", "SRV-DC02", -30),
           ("Install CRM connector update", "standard", "low", "closed", "SRV-ERP01", -12), ("Add branch router backup link", "normal", "moderate", "scheduled", "NET-BR-ALX", 7)]
    for i, (title, kind, risk, state, tag, off) in enumerate(chg):
        start = now + timedelta(days=off, hours=-now.hour + 22)
        cid = db.insert("changes", {"number": f"CHG{i + 1:07d}", "title": title, "description": "Planned work by the owning group during the maintenance window.", "kind": kind, "risk": risk, "state": state, "requester_id": rnd.choice(agents), "group_id": gid["Network Operations"] if tag.startswith("NET") else gid["Applications"],
                                    "assignee_id": rnd.choice(agents), "asset_id": infra[tag], "start_at": core.stamp(start), "end_at": core.stamp(start + timedelta(hours=3)), "backout_plan": "Restore the saved configuration and reboot." if risk == "high" else "", "test_plan": "Check the service and run the smoke test." if risk == "high" else "", "outcome": "Successful" if state == "closed" else "", "opened": day(abs(off) + 5)})
        for t, title2 in enumerate(["Take a backup", "Apply the change", "Test the service", "Tell the Service Desk"]):
            db.insert("change_tasks", {"change_id": cid, "title": title2, "assignee_id": rnd.choice(agents), "done": 1 if state in ("review", "closed") or (state == "implement" and t < 2) else 0, "position": t})
        if state in ("authorize", "scheduled", "implement", "review", "closed") and kind != "standard":
            for ap in (mgr1, mgr2, admin)[: core.approvals_needed(kind, risk) + (1 if state == "authorize" else 0)]:
                a_state = "requested" if state == "authorize" and ap == (mgr1, mgr2, admin)[1] else "approved"
                db.insert("approvals", {"subject": "change", "subject_id": cid, "approver_id": ap, "state": a_state, "comment": "", "created": day(abs(off) + 3), "decided": day(abs(off) + 2) if a_state == "approved" else ""})

    # ---------------------------------------------------------------- canned replies
    canned = [
        ("Password reset sent", "I have sent a password reset link to your work email. It expires in 30 minutes. If it does not arrive, check the junk folder and reply here."),
        ("Need more detail", "Thanks for reporting this. Could you tell me what you were doing when it happened, and the exact message you saw? A screenshot of the screen helps."),
        ("VPN: reconnect steps", "Please sign out of the VPN client, quit it completely, then sign in again. If it still fails, tell me the error code you see."),
        ("Printer: add it again", "I have removed the printer from your machine. Restart, then add it again from the print server with the same queue name."),
        ("Access granted", "Access has been granted. Sign out and back in for the new permissions to apply."),
        ("Equipment request approved, awaiting stock", "Your request is approved. We are waiting for stock and you will get an email when it is ready to collect at the IT desk."),
        ("Planned work, tracked as a change", "This is planned work and is being tracked as a change. I will update this ticket when the window closes."),
        ("Resolved, reopening window", "This should be working now, so I am marking it resolved. Reply within three days if it comes back and I will reopen it."),
    ]
    for title, body in canned:
        db.insert("canned_replies", {"title": title, "body": body, "category": "General"})

    # ---------------------------------------------------------------- notifications and activity
    for uid in (admin, mgr1, mgr2, *agents[:4]):
        for t in ["New incident assigned to you", "SLA warning: 75 % used", "Change authorized", "Approval needed"]:
            db.insert("notifications", {"user_id": uid, "title": t, "body": "Open to see more.", "link": "#/a/incidents", "created": ts(rnd.randint(10, 3000)), "read": rnd.choice([0, 1])})
    for uid in staff[:6]:
        db.insert("notifications", {"user_id": uid, "title": "Your incident was updated", "body": "An agent added a comment.", "link": "#/p/home", "created": ts(rnd.randint(10, 3000)), "read": 0})
    for k in range(40):
        db.insert("activity_log", {"at": ts(rnd.randint(5, 6000)), "actor_id": rnd.choice(agents), "action": rnd.choice(["incident.state", "incident.assign", "change.advance", "approval.approve", "incident.priority"]), "subject": f"INC{rnd.randint(1, n):07d}", "detail": ""})
    db.connect().commit()
    db.close()


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "servedesk.db"))
    print("Seeded")
