PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS activity_log;
DROP TABLE IF EXISTS surveys;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS approvals;
DROP TABLE IF EXISTS sla_clocks;
DROP TABLE IF EXISTS kb_feedback;
DROP TABLE IF EXISTS kb_articles; DROP TABLE IF EXISTS canned_replies;
DROP TABLE IF EXISTS asset_links;
DROP TABLE IF EXISTS assets;
DROP TABLE IF EXISTS change_tasks;
DROP TABLE IF EXISTS changes;
DROP TABLE IF EXISTS problems;
DROP TABLE IF EXISTS request_items;
DROP TABLE IF EXISTS requests;
DROP TABLE IF EXISTS catalog_items;
DROP TABLE IF EXISTS incident_updates;
DROP TABLE IF EXISTS incidents;
DROP TABLE IF EXISTS on_call;
DROP TABLE IF EXISTS sla_defs;
DROP TABLE IF EXISTS group_members;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS groups;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS settings;

CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE categories (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, parent TEXT NOT NULL DEFAULT '', icon TEXT NOT NULL DEFAULT 'wrench', color TEXT NOT NULL DEFAULT '#2D8FDD'
);

CREATE TABLE groups (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, description TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '', color TEXT NOT NULL DEFAULT '#2D8FDD'
);

CREATE TABLE users (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, title TEXT NOT NULL DEFAULT '', department TEXT NOT NULL DEFAULT '',
  location TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
  role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user','agent','manager','admin')),
  vip INTEGER NOT NULL DEFAULT 0, manager_id INTEGER REFERENCES users(id), active INTEGER NOT NULL DEFAULT 1, avatar TEXT NOT NULL DEFAULT ''
);

CREATE TABLE group_members (
  group_id INTEGER NOT NULL REFERENCES groups(id), user_id INTEGER NOT NULL REFERENCES users(id), lead INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (group_id, user_id)
);

CREATE TABLE on_call (
  id INTEGER PRIMARY KEY, group_id INTEGER NOT NULL REFERENCES groups(id), user_id INTEGER NOT NULL REFERENCES users(id), starts TEXT NOT NULL, ends TEXT NOT NULL
);

CREATE TABLE sla_defs (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, priority INTEGER NOT NULL, kind TEXT NOT NULL CHECK (kind IN ('response','resolution')), minutes INTEGER NOT NULL
);

CREATE TABLE assets (
  id INTEGER PRIMARY KEY, tag TEXT NOT NULL UNIQUE, name TEXT NOT NULL, kind TEXT NOT NULL, model TEXT NOT NULL DEFAULT '', serial TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'in_use' CHECK (status IN ('in_stock','in_use','repair','retired')), owner_id INTEGER REFERENCES users(id), location TEXT NOT NULL DEFAULT '',
  criticality INTEGER NOT NULL DEFAULT 3, purchased TEXT NOT NULL DEFAULT '', warranty_end TEXT NOT NULL DEFAULT '', cost REAL NOT NULL DEFAULT 0
);

CREATE TABLE asset_links (
  parent_id INTEGER NOT NULL REFERENCES assets(id), child_id INTEGER NOT NULL REFERENCES assets(id), relation TEXT NOT NULL DEFAULT 'runs on', PRIMARY KEY (parent_id, child_id)
);

CREATE TABLE problems (
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', category_id INTEGER REFERENCES categories(id),
  state TEXT NOT NULL DEFAULT 'new' CHECK (state IN ('new','analysis','known_error','resolved','closed')), priority INTEGER NOT NULL DEFAULT 3,
  root_cause TEXT NOT NULL DEFAULT '', workaround TEXT NOT NULL DEFAULT '', group_id INTEGER REFERENCES groups(id), assignee_id INTEGER REFERENCES users(id),
  opened TEXT NOT NULL, resolved TEXT NOT NULL DEFAULT ''
);

CREATE TABLE incidents (
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, short TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
  caller_id INTEGER NOT NULL REFERENCES users(id), category_id INTEGER REFERENCES categories(id), asset_id INTEGER REFERENCES assets(id),
  channel TEXT NOT NULL DEFAULT 'portal', impact INTEGER NOT NULL DEFAULT 3, urgency INTEGER NOT NULL DEFAULT 3, priority INTEGER NOT NULL DEFAULT 4,
  state TEXT NOT NULL DEFAULT 'new' CHECK (state IN ('new','open','pending','solved')), hold_reason TEXT NOT NULL DEFAULT '',
  stage TEXT NOT NULL DEFAULT '',
  group_id INTEGER REFERENCES groups(id), assignee_id INTEGER REFERENCES users(id), problem_id INTEGER REFERENCES problems(id), parent_id INTEGER REFERENCES incidents(id),
  major INTEGER NOT NULL DEFAULT 0, opened TEXT NOT NULL, first_response TEXT NOT NULL DEFAULT '', resolved TEXT NOT NULL DEFAULT '', closed TEXT NOT NULL DEFAULT '',
  resolution_code TEXT NOT NULL DEFAULT '', resolution_notes TEXT NOT NULL DEFAULT '', reopen_count INTEGER NOT NULL DEFAULT 0, kb_id INTEGER
);

CREATE TABLE incident_updates (
  id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL REFERENCES incidents(id), author_id INTEGER NOT NULL REFERENCES users(id),
  kind TEXT NOT NULL DEFAULT 'work_note' CHECK (kind IN ('work_note','comment','system')), body TEXT NOT NULL, created TEXT NOT NULL
);

CREATE TABLE catalog_items (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', icon TEXT NOT NULL DEFAULT 'box', price REAL NOT NULL DEFAULT 0,
  needs_approval INTEGER NOT NULL DEFAULT 0, fulfil_group_id INTEGER REFERENCES groups(id), delivery_days INTEGER NOT NULL DEFAULT 3, active INTEGER NOT NULL DEFAULT 1, popular INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE requests (
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, requester_id INTEGER NOT NULL REFERENCES users(id), for_user_id INTEGER REFERENCES users(id),
  state TEXT NOT NULL DEFAULT 'submitted' CHECK (state IN ('submitted','awaiting_approval','approved','in_progress','fulfilled','rejected','canceled')),
  opened TEXT NOT NULL, due TEXT NOT NULL DEFAULT '', total REAL NOT NULL DEFAULT 0, justification TEXT NOT NULL DEFAULT '', group_id INTEGER REFERENCES groups(id), assignee_id INTEGER REFERENCES users(id), closed TEXT NOT NULL DEFAULT ''
);

CREATE TABLE request_items (
  id INTEGER PRIMARY KEY, request_id INTEGER NOT NULL REFERENCES requests(id), catalog_id INTEGER NOT NULL REFERENCES catalog_items(id), qty INTEGER NOT NULL DEFAULT 1,
  price REAL NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT 'pending' CHECK (state IN ('pending','in_progress','done','canceled')), notes TEXT NOT NULL DEFAULT ''
);

CREATE TABLE changes (
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, title TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT 'normal' CHECK (kind IN ('standard','normal','emergency')),
  risk TEXT NOT NULL DEFAULT 'moderate' CHECK (risk IN ('low','moderate','high')), state TEXT NOT NULL DEFAULT 'draft' CHECK (state IN ('draft','assess','authorize','scheduled','implement','review','closed','canceled')),
  requester_id INTEGER NOT NULL REFERENCES users(id), group_id INTEGER REFERENCES groups(id), assignee_id INTEGER REFERENCES users(id), asset_id INTEGER REFERENCES assets(id),
  start_at TEXT NOT NULL DEFAULT '', end_at TEXT NOT NULL DEFAULT '', backout_plan TEXT NOT NULL DEFAULT '', test_plan TEXT NOT NULL DEFAULT '', outcome TEXT NOT NULL DEFAULT '', opened TEXT NOT NULL
);

CREATE TABLE change_tasks (
  id INTEGER PRIMARY KEY, change_id INTEGER NOT NULL REFERENCES changes(id), title TEXT NOT NULL, assignee_id INTEGER REFERENCES users(id), done INTEGER NOT NULL DEFAULT 0, position INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE sla_clocks (
  id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL REFERENCES incidents(id), kind TEXT NOT NULL CHECK (kind IN ('response','resolution')), target_minutes INTEGER NOT NULL,
  started TEXT NOT NULL, paused_minutes REAL NOT NULL DEFAULT 0, paused_at TEXT NOT NULL DEFAULT '', stopped TEXT NOT NULL DEFAULT '', breached INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE approvals (
  id INTEGER PRIMARY KEY, subject TEXT NOT NULL CHECK (subject IN ('request','change')), subject_id INTEGER NOT NULL, approver_id INTEGER NOT NULL REFERENCES users(id),
  state TEXT NOT NULL DEFAULT 'requested' CHECK (state IN ('requested','approved','rejected')), comment TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT ''
);

CREATE TABLE canned_replies (
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'General'
);

CREATE TABLE kb_articles (
  id INTEGER PRIMARY KEY, number TEXT NOT NULL UNIQUE, title TEXT NOT NULL, body TEXT NOT NULL, category_id INTEGER REFERENCES categories(id), author_id INTEGER REFERENCES users(id),
  state TEXT NOT NULL DEFAULT 'published' CHECK (state IN ('draft','review','published','retired')), views INTEGER NOT NULL DEFAULT 0, updated TEXT NOT NULL, tags TEXT NOT NULL DEFAULT ''
);

CREATE TABLE kb_feedback (
  id INTEGER PRIMARY KEY, article_id INTEGER NOT NULL REFERENCES kb_articles(id), user_id INTEGER REFERENCES users(id), helpful INTEGER NOT NULL, created TEXT NOT NULL
);

CREATE TABLE surveys (
  id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL REFERENCES incidents(id), user_id INTEGER NOT NULL REFERENCES users(id), score INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5), comment TEXT NOT NULL DEFAULT '', created TEXT NOT NULL
);

CREATE TABLE notifications (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), title TEXT NOT NULL, body TEXT NOT NULL DEFAULT '', link TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, read INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE activity_log (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor_id INTEGER, action TEXT NOT NULL, subject TEXT NOT NULL DEFAULT '', detail TEXT NOT NULL DEFAULT ''
);

CREATE INDEX ix_inc_state ON incidents(state, priority);
CREATE INDEX ix_inc_assignee ON incidents(assignee_id);
CREATE INDEX ix_inc_caller ON incidents(caller_id);
CREATE INDEX ix_req_requester ON requests(requester_id);
CREATE INDEX ix_upd_inc ON incident_updates(incident_id);
CREATE INDEX ix_clock_inc ON sla_clocks(incident_id);
