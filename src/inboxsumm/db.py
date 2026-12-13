"""SQLite storage for delivery notes and their line items."""

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS dobavnice (
    id          INTEGER PRIMARY KEY,
    stevilka    TEXT,
    datum       TEXT,
    dobavitelj  TEXT,
    vir         TEXT NOT NULL UNIQUE,
    status      TEXT NOT NULL CHECK (status IN ('ok', 'pregled')),
    razlogi     TEXT NOT NULL DEFAULT '',
    ustvarjeno  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS postavke (
    id            INTEGER PRIMARY KEY,
    dobavnica_id  INTEGER NOT NULL REFERENCES dobavnice(id) ON DELETE CASCADE,
    artikel       TEXT,
    kolicina      REAL,
    enota         TEXT,
    cena          REAL
);
"""


def connect(path):
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    return con


def source_seen(con, vir):
    """True if this exact attachment was already processed."""
    return con.execute("SELECT 1 FROM dobavnice WHERE vir = ?", (vir,)).fetchone() is not None


def note_exists(con, dobavitelj, stevilka):
    """True if an accepted note with this supplier and number is stored."""
    row = con.execute(
        "SELECT 1 FROM dobavnice WHERE dobavitelj = ? AND stevilka = ? AND status = 'ok'",
        (dobavitelj, stevilka),
    ).fetchone()
    return row is not None


def save(con, note, vir, razlogi):
    """Store a note and its items together, or nothing at all."""
    status = "pregled" if razlogi else "ok"
    with con:
        cur = con.execute(
            "INSERT INTO dobavnice (stevilka, datum, dobavitelj, vir, status, razlogi)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (note.get("stevilka"), note.get("datum"), note.get("dobavitelj"),
             vir, status, "; ".join(razlogi)),
        )
        con.executemany(
            "INSERT INTO postavke (dobavnica_id, artikel, kolicina, enota, cena)"
            " VALUES (?, ?, ?, ?, ?)",
            [(cur.lastrowid, p.get("artikel"), p.get("kolicina"), p.get("enota"), p.get("cena"))
             for p in note.get("postavke") or []],
        )
    return status
