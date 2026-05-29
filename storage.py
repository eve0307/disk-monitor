"""SQLite data layer for scan snapshots and directory sizes."""

import os
import sqlite3
import time
from contextlib import contextmanager

from config import DEFAULT_DATA_DIR, FALLBACK_DATA_DIR, IS_WINDOWS


def _ensure_data_dir() -> str:
    """Return the data directory path, creating it if possible.

    On Windows: use D:\\DiskMonitor, fall back to user profile.
    On Mac: use ~/DiskMonitorData.
    """
    if IS_WINDOWS:
        primary = "D:\\DiskMonitor"
        secondary = os.path.join(os.environ.get("USERPROFILE", "C:\\"), "DiskMonitor")
    else:
        primary = os.path.join(os.path.expanduser("~"), "DiskMonitorData")
        secondary = primary

    data_dir = primary if _can_write(primary) else secondary
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def _can_write(path: str) -> bool:
    """Check if we can create/write to a directory."""
    try:
        parent = os.path.dirname(path)
        if parent and not os.path.exists(parent):
            # Can't check parent that doesn't exist; assume False
            return False
        return os.access(parent, os.W_OK) if parent else True
    except Exception:
        return False


DATA_DIR = _ensure_data_dir()
DB_PATH = os.path.join(DATA_DIR, "disk_monitor.db")


def get_db_path() -> str:
    return DB_PATH


def get_data_dir() -> str:
    return DATA_DIR


@contextmanager
def get_connection():
    """Context manager yielding a sqlite3 connection with WAL mode."""
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create tables and indexes if they don't exist."""
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp REAL NOT NULL,
                scan_type TEXT NOT NULL DEFAULT 'full',
                root_path TEXT NOT NULL,
                interval_seconds INTEGER,
                total_size INTEGER,
                notes TEXT
            );

            CREATE TABLE IF NOT EXISTS directory_sizes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scan_id INTEGER NOT NULL,
                path TEXT NOT NULL COLLATE NOCASE,
                size INTEGER NOT NULL DEFAULT 0,
                file_count INTEGER NOT NULL DEFAULT 0,
                mtime REAL,
                FOREIGN KEY (scan_id) REFERENCES scans(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_dir_scan
                ON directory_sizes(scan_id, path COLLATE NOCASE);
            CREATE INDEX IF NOT EXISTS idx_dir_path
                ON directory_sizes(path COLLATE NOCASE);
        """)


def create_scan(root_path: str, scan_type: str = "full",
                interval_seconds: int | None = None) -> int:
    """Create a new scan record and return its ID."""
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO scans (timestamp, scan_type, root_path, interval_seconds) VALUES (?, ?, ?, ?)",
            (time.time(), scan_type, root_path, interval_seconds),
        )
        return cur.lastrowid


def save_directory_sizes(scan_id: int, entries: list[tuple[str, int, int, float]]):
    """Bulk-insert directory size entries.

    entries: list of (path, size_bytes, file_count, mtime)
    """
    with get_connection() as conn:
        conn.executemany(
            "INSERT INTO directory_sizes (scan_id, path, size, file_count, mtime) VALUES (?, ?, ?, ?, ?)",
            [(scan_id, path, size, fcount, mtime) for path, size, fcount, mtime in entries],
        )


def get_latest_scan(root_path: str) -> dict | None:
    """Return the most recent scan record for a root, or None."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, timestamp, scan_type FROM scans WHERE root_path = ? ORDER BY id DESC LIMIT 1",
            (root_path,),
        ).fetchone()
        if row is None:
            return None
        return {"id": row[0], "timestamp": row[1], "scan_type": row[2]}


def get_directory_sizes(scan_id: int) -> dict[str, dict]:
    """Return {path: {size, file_count, mtime}} for a scan."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT path, size, file_count, mtime FROM directory_sizes WHERE scan_id = ?",
            (scan_id,),
        ).fetchall()
    return {
        row[0]: {"size": row[1], "file_count": row[2], "mtime": row[3]}
        for row in rows
    }


def get_scan_timeseries(root_path: str, limit: int = 100) -> list[dict]:
    """Return recent scan metadata for charting, newest first."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, timestamp FROM scans WHERE root_path = ? ORDER BY id DESC LIMIT ?",
            (root_path, limit),
        ).fetchall()
    return [{"id": row[0], "timestamp": row[1]} for row in reversed(rows)]


def get_path_timeseries(root_path: str, target_path: str, limit: int = 100) -> list[dict]:
    """Return size history for a specific path across recent scans."""
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT s.id, s.timestamp, COALESCE(ds.size, 0)
               FROM scans s
               LEFT JOIN directory_sizes ds ON ds.scan_id = s.id AND ds.path = ?
               WHERE s.root_path = ?
               ORDER BY s.id DESC
               LIMIT ?""",
            (target_path, root_path, limit),
        ).fetchall()
    return [{"scan_id": row[0], "timestamp": row[1], "size": row[2]} for row in reversed(rows)]


def delete_old_scans(root_path: str, keep_count: int = 200):
    """Prune old scans, keeping the most recent `keep_count`."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM scans WHERE root_path = ? ORDER BY id DESC LIMIT 1 OFFSET ?",
            (root_path, keep_count),
        ).fetchone()
        if row is None:
            return
        cutoff_id = row[0]
        conn.execute("DELETE FROM directory_sizes WHERE scan_id <= ?", (cutoff_id,))
        conn.execute("DELETE FROM scans WHERE id <= ? AND root_path = ?", (cutoff_id, root_path))


def vacuum():
    """Reclaim disk space after large deletions."""
    with get_connection() as conn:
        conn.execute("VACUUM")
