"""Hàng đợi job bằng SQLite. Job 'main' là video gốc, job 'clip' là Reels cắt ra từ nó."""
import json
import sqlite3
import time
from config import DB_PATH

# Trạng thái: new -> analyzing -> review -> publishing -> published | failed | rejected


def _conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute(
        """CREATE TABLE IF NOT EXISTS jobs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL,
            fb_id TEXT,
            error TEXT,
            created REAL,
            updated REAL)"""
    )
    c.execute(
        """CREATE TABLE IF NOT EXISTS posts(
            job_id INTEGER NOT NULL,
            page_key TEXT NOT NULL,
            fb_id TEXT,
            scheduled_at REAL,
            created REAL,
            PRIMARY KEY(job_id, page_key))"""
    )
    c.execute("CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS uploads(job_id INTEGER, page_key TEXT, data TEXT, PRIMARY KEY(job_id, page_key))")
    pcols = {r["name"] for r in c.execute("PRAGMA table_info(posts)")}
    if "commented" not in pcols:
        c.execute("ALTER TABLE posts ADD COLUMN commented INTEGER DEFAULT 0")
    cols = {r["name"] for r in c.execute("PRAGMA table_info(jobs)")}
    if "kind" not in cols:
        c.execute("ALTER TABLE jobs ADD COLUMN kind TEXT DEFAULT 'main'")
    if "parent_id" not in cols:
        c.execute("ALTER TABLE jobs ADD COLUMN parent_id INTEGER")
    return c


def add(path):
    with _conn() as c:
        now = time.time()
        cur = c.execute(
            "INSERT OR IGNORE INTO jobs(path,status,kind,created,updated) VALUES(?,?,?,?,?)",
            (str(path), "new", "main", now, now))
        return cur.lastrowid if cur.rowcount else None


def add_child(path, parent_id, kind="clip"):
    with _conn() as c:
        now = time.time()
        c.execute("DELETE FROM jobs WHERE path=? AND kind=?", (str(path), kind))
        cur = c.execute(
            "INSERT INTO jobs(path,status,kind,parent_id,created,updated) VALUES(?,?,?,?,?,?)",
            (str(path), "review", kind, parent_id, now, now))
        return cur.lastrowid


def get(job_id):
    with _conn() as c:
        return c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()


def get_by_path(path):
    with _conn() as c:
        return c.execute("SELECT * FROM jobs WHERE path=?", (str(path),)).fetchone()


def children(parent_id):
    with _conn() as c:
        return c.execute("SELECT * FROM jobs WHERE parent_id=? ORDER BY id", (parent_id,)).fetchall()


def by_status(status, kind="main"):
    with _conn() as c:
        return c.execute("SELECT * FROM jobs WHERE status=? AND kind=? ORDER BY id",
                         (status, kind)).fetchall()


def all_jobs(limit=60):
    with _conn() as c:
        return c.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def known_paths():
    with _conn() as c:
        return {r["path"] for r in c.execute("SELECT path FROM jobs")}


def update(job_id, **fields):
    fields["updated"] = time.time()
    keys = ", ".join(f"{k}=?" for k in fields)
    with _conn() as c:
        c.execute(f"UPDATE jobs SET {keys} WHERE id=?", (*fields.values(), job_id))


# ----- Bài đã đăng theo từng Page -----
def add_post(job_id, page_key, fb_id, scheduled_at=None):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO posts(job_id,page_key,fb_id,scheduled_at,created) VALUES(?,?,?,?,?)",
                  (job_id, page_key, fb_id, scheduled_at, time.time()))


def posts_for(job_id):
    """{page_key: row} các Page đã đăng job này."""
    with _conn() as c:
        rows = c.execute("SELECT * FROM posts WHERE job_id=?", (job_id,)).fetchall()
    return {r["page_key"]: r for r in rows}


def remove_post(job_id, page_key):
    with _conn() as c:
        c.execute("DELETE FROM posts WHERE job_id=? AND page_key=?", (job_id, page_key))


def mark_commented(job_id, page_key):
    with _conn() as c:
        c.execute("UPDATE posts SET commented=1 WHERE job_id=? AND page_key=?", (job_id, page_key))


def last_scheduled():
    """Thời điểm (timestamp) của bài hẹn giờ xa nhất còn ở tương lai, hoặc None."""
    with _conn() as c:
        r = c.execute("SELECT MAX(scheduled_at) AS m FROM posts WHERE scheduled_at > ?", (time.time(),)).fetchone()
    return r["m"]


def get_meta(key, default=None):
    with _conn() as c:
        r = c.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return r["value"] if r else default


def set_meta(key, value):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", (key, str(value)))


# ----- Phiên upload dở (để dừng/tắt máy rồi chạy lại vẫn upload tiếp, không về 0%) -----
def get_upload(job_id, page_key):
    with _conn() as c:
        r = c.execute("SELECT data FROM uploads WHERE job_id=? AND page_key=?", (job_id, page_key)).fetchone()
    return json.loads(r["data"]) if r else None


def set_upload(job_id, page_key, data):
    with _conn() as c:
        c.execute("INSERT OR REPLACE INTO uploads(job_id,page_key,data) VALUES(?,?,?)",
                  (job_id, page_key, json.dumps(data)))


def clear_upload(job_id, page_key):
    with _conn() as c:
        c.execute("DELETE FROM uploads WHERE job_id=? AND page_key=?", (job_id, page_key))
