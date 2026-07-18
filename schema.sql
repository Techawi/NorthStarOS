CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS dumps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    raw_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dump_id INTEGER NOT NULL REFERENCES dumps(id),
    text TEXT NOT NULL,
    kind TEXT NOT NULL DEFAULT 'task',           -- task|habit|project|goal|decision|idea
    type TEXT NOT NULL DEFAULT 'one-time',       -- one-time|recurring
    next_action TEXT,
    score_impact INTEGER,
    score_urgency INTEGER,
    score_effort INTEGER,
    priority_rank REAL,
    status TEXT NOT NULL DEFAULT 'pending'       -- pending|in_plan|done|dropped|carried_over|someday
);

CREATE TABLE IF NOT EXISTS plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dump_id INTEGER NOT NULL REFERENCES dumps(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    summary TEXT,
    plan_json TEXT NOT NULL
);
