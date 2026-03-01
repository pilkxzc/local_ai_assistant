import sqlite3
import threading
from datetime import datetime
from config import DB_PATH
from utils import logger


_local = threading.local()


def _get_conn() -> sqlite3.Connection:
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
        _local.conn.row_factory = sqlite3.Row
        _local.conn.execute("PRAGMA journal_mode=WAL")
        _local.conn.execute("PRAGMA synchronous=NORMAL")
    return _local.conn


def init_db():
    conn = _get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            due_at TEXT NOT NULL,
            notified INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS long_term_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            info TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        );

        CREATE TABLE IF NOT EXISTS conversation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now', 'localtime'))
        );

        CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id);
        CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(due_at);
        CREATE INDEX IF NOT EXISTS idx_memory_user ON long_term_memory(user_id);
        CREATE INDEX IF NOT EXISTS idx_conv_user ON conversation_history(user_id);
    """)
    conn.commit()
    logger.info("Database initialized at %s", DB_PATH)


# ---- Tasks ----

def create_task(user_id: int, title: str, due_at: str) -> int:
    conn = _get_conn()
    cur = conn.execute(
        "INSERT INTO tasks (user_id, title, due_at) VALUES (?, ?, ?)",
        (user_id, title, due_at),
    )
    conn.commit()
    return cur.lastrowid


def list_tasks(user_id: int) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT id, title, due_at, notified FROM tasks WHERE user_id = ? ORDER BY due_at",
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def delete_task(task_id: int, user_id: int) -> bool:
    conn = _get_conn()
    cur = conn.execute(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
    )
    conn.commit()
    return cur.rowcount > 0


def get_pending_reminders() -> list[dict]:
    conn = _get_conn()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = conn.execute(
        "SELECT id, user_id, title, due_at FROM tasks WHERE notified = 0 AND due_at <= ?",
        (now,),
    ).fetchall()
    return [dict(r) for r in rows]


def mark_notified(task_id: int):
    conn = _get_conn()
    conn.execute("UPDATE tasks SET notified = 1 WHERE id = ?", (task_id,))
    conn.commit()


# ---- Long-term memory ----

def save_memory(user_id: int, info: str):
    conn = _get_conn()
    conn.execute(
        "INSERT INTO long_term_memory (user_id, info) VALUES (?, ?)",
        (user_id, info),
    )
    conn.commit()


def recall_memory(user_id: int, query: str, limit: int = 5) -> list[str]:
    conn = _get_conn()
    pattern = f"%{query}%"
    rows = conn.execute(
        "SELECT info FROM long_term_memory WHERE user_id = ? AND info LIKE ? "
        "ORDER BY created_at DESC LIMIT ?",
        (user_id, pattern, limit),
    ).fetchall()
    return [r["info"] for r in rows]


# ---- Conversation history ----

def add_message(user_id: int, role: str, content: str):
    conn = _get_conn()
    conn.execute(
        "INSERT INTO conversation_history (user_id, role, content) VALUES (?, ?, ?)",
        (user_id, role, content),
    )
    conn.commit()


def get_history(user_id: int, limit: int = 20) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT role, content FROM conversation_history "
        "WHERE user_id = ? ORDER BY id DESC LIMIT ?",
        (user_id, limit),
    ).fetchall()
    return [dict(r) for r in reversed(rows)]


def trim_history(user_id: int, keep: int = 40):
    conn = _get_conn()
    conn.execute(
        "DELETE FROM conversation_history WHERE user_id = ? AND id NOT IN "
        "(SELECT id FROM conversation_history WHERE user_id = ? ORDER BY id DESC LIMIT ?)",
        (user_id, user_id, keep),
    )
    conn.commit()
