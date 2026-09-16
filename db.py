import sqlite3
from contextlib import contextmanager
from datetime import date, datetime

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    requester TEXT NOT NULL,
    phone TEXT NOT NULL,
    headcount INTEGER NOT NULL,
    room TEXT NOT NULL,
    start_dt TEXT NOT NULL,
    end_dt TEXT NOT NULL,
    purpose TEXT NOT NULL,
    note TEXT,
    created_by INTEGER,
    created_at TEXT NOT NULL
)
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(SCHEMA)


def find_conflicts(room: str, start_dt: datetime, end_dt: datetime):
    """겹치는 시간대에 같은 장소로 잡힌 예약을 반환한다."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM reservations WHERE room = ? AND start_dt < ? AND end_dt > ? "
            "ORDER BY start_dt",
            (room, end_dt.isoformat(), start_dt.isoformat()),
        ).fetchall()
    return rows


def create_reservation(
    requester: str,
    phone: str,
    headcount: int,
    room: str,
    start_dt: datetime,
    end_dt: datetime,
    purpose: str,
    note: str,
    created_by: int,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO reservations
               (requester, phone, headcount, room, start_dt, end_dt, purpose, note, created_by, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                requester,
                phone,
                headcount,
                room,
                start_dt.isoformat(),
                end_dt.isoformat(),
                purpose,
                note,
                created_by,
                datetime.now().isoformat(),
            ),
        )
        return cur.lastrowid


def list_upcoming(room: str | None = None, on_date: date | None = None):
    query = "SELECT * FROM reservations WHERE end_dt >= ?"
    params: list = [datetime.now().isoformat()]
    if room:
        query += " AND room = ?"
        params.append(room)
    if on_date:
        query += " AND date(start_dt) = date(?)"
        params.append(on_date.isoformat())
    query += " ORDER BY start_dt"
    with get_conn() as conn:
        return conn.execute(query, params).fetchall()


def get_reservation(res_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM reservations WHERE id = ?", (res_id,)
        ).fetchone()


def delete_reservation(res_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM reservations WHERE id = ?", (res_id,))
        return cur.rowcount > 0
