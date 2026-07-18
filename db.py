"""SQLite helpers for NorthStarOS. All plan data is scoped per user."""
import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "priority.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


# ---- Users -------------------------------------------------------------

def create_user(username, pw_hash):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, hash) VALUES (?, ?)", (username, pw_hash)
        )
        return cur.lastrowid


def get_user_by_name(username):
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None


# ---- Dumps / items / plans (all scoped by user) ------------------------

def save_dump(user_id, raw_text):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO dumps (user_id, raw_text) VALUES (?, ?)", (user_id, raw_text)
        )
        return cur.lastrowid


def save_items(dump_id, items):
    with get_db() as conn:
        for it in items:
            conn.execute(
                """INSERT INTO items
                   (dump_id, text, kind, type, next_action, score_impact,
                    score_urgency, score_effort, priority_rank, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    dump_id,
                    it.get("text", ""),
                    it.get("kind", "task"),
                    it.get("type", "one-time"),
                    it.get("next_action"),
                    it.get("impact"),
                    it.get("urgency"),
                    it.get("effort"),
                    it.get("priority"),
                    it.get("status", "in_plan"),
                ),
            )


def save_plan(dump_id, summary, plan):
    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO plans (dump_id, summary, plan_json) VALUES (?, ?, ?)",
            (dump_id, summary, json.dumps(plan)),
        )
        return cur.lastrowid


def get_plan(user_id, plan_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT p.* FROM plans p JOIN dumps d ON d.id = p.dump_id
               WHERE p.id = ? AND d.user_id = ?""",
            (plan_id, user_id),
        ).fetchone()
        return dict(row) if row else None


def get_latest_plan(user_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT p.* FROM plans p JOIN dumps d ON d.id = p.dump_id
               WHERE d.user_id = ? ORDER BY p.id DESC LIMIT 1""",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def get_plans(user_id):
    with get_db() as conn:
        rows = conn.execute(
            """SELECT p.*, d.raw_text FROM plans p JOIN dumps d ON d.id = p.dump_id
               WHERE d.user_id = ? ORDER BY p.id DESC""",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_items_for_dump(dump_id):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM items WHERE dump_id = ? ORDER BY priority_rank DESC",
            (dump_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_unfinished_items(user_id):
    """One-time items still in_plan from the user's most recent dump."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT i.* FROM items i JOIN dumps d ON d.id = i.dump_id
               WHERE d.user_id = ?
                 AND i.status = 'in_plan'
                 AND i.type = 'one-time'
                 AND i.dump_id = (SELECT MAX(id) FROM dumps WHERE user_id = ?)""",
            (user_id, user_id),
        ).fetchall()
        return [dict(r) for r in rows]


def get_item(user_id, item_id):
    with get_db() as conn:
        row = conn.execute(
            """SELECT i.* FROM items i JOIN dumps d ON d.id = i.dump_id
               WHERE i.id = ? AND d.user_id = ?""",
            (item_id, user_id),
        ).fetchone()
        return dict(row) if row else None


def set_item_status(item_id, status):
    with get_db() as conn:
        conn.execute("UPDATE items SET status = ? WHERE id = ?", (status, item_id))


def mark_carried_over(item_ids):
    with get_db() as conn:
        conn.executemany(
            "UPDATE items SET status = 'carried_over' WHERE id = ?",
            [(i,) for i in item_ids],
        )
