#
# database.py
#
import contextlib
import sqlite3
from pathlib import Path

from config import Config

_SCHEMA_TEMPLATE = """
CREATE TABLE IF NOT EXISTS lcon_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    own_id TEXT,
    lcon_name TEXT NOT NULL,
    phone_number TEXT NOT NULL,          -- E.164, e.g. +15551234567
    address TEXT NOT NULL,
    template_id TEXT NOT NULL,
    template_vars TEXT,                  -- JSON dict: extra template variables
    message_type TEXT NOT NULL DEFAULT 'whatsapp',
    status TEXT NOT NULL DEFAULT 'QUEUED',
    max_attempts INTEGER NOT NULL DEFAULT 3,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    retry_interval_hours INTEGER NOT NULL DEFAULT 24,
    twilio_message_sid TEXT,             -- SID of the most recent outbound send
    channel_used TEXT,                   -- 'sms' or 'whatsapp': channel actually
                                          -- used for the last send. Can differ from
                                          -- message_type when a whatsapp send falls
                                          -- back to SMS (see core/messaging.py).
    last_attempt_time TEXT,              -- last time we sent / attempted
    last_check_time TEXT,                -- last time we matched a reply against this row
    response_body TEXT,                  -- raw reply text from the LCON
    response_date TEXT,                  -- when the reply / CALLBACK resolution landed
    error_message TEXT,                  -- populated when status = FAILED
    created_at TEXT NOT NULL DEFAULT (DATETIME('now')),
    updated_at TEXT NOT NULL DEFAULT (DATETIME('now')),

    -- Generated from the Status enum below at startup, so this can
    -- never silently drift out of sync with the Python side.
    CHECK (status IN ({status_values})),
    CHECK (message_type IN ('sms', 'whatsapp'))
);

CREATE INDEX IF NOT EXISTS idx_lcon_requests_status
    ON lcon_requests(status);
CREATE INDEX IF NOT EXISTS idx_lcon_requests_phone_status
    ON lcon_requests(phone_number, status);
CREATE INDEX IF NOT EXISTS idx_lcon_requests_status_retry
    ON lcon_requests(status, last_attempt_time);
CREATE INDEX IF NOT EXISTS idx_lcon_requests_twilio_sid
    ON lcon_requests(twilio_message_sid);

-- SQLite has no "ON UPDATE CURRENT_TIMESTAMP" like MySQL, so a
-- trigger keeps updated_at honest on every UPDATE without every
-- call site in requests_service.py having to remember to set it.
CREATE TRIGGER IF NOT EXISTS trg_lcon_requests_updated_at
AFTER UPDATE ON lcon_requests
FOR EACH ROW
BEGIN
    UPDATE lcon_requests SET updated_at = DATETIME('now') WHERE id = NEW.id;
END;

-- Small key/value table. Today it only holds one row -- the cursor
-- for Twilio polling ("last time we asked Twilio for new inbound
-- messages") -- so poll_inbound() never re-processes a message it
-- already handled.
CREATE TABLE IF NOT EXISTS app_state (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

def _schema_sql() -> str:
    from core.status import Status  # local import: status.py doesn't need db.py
    values = ", ".join(f"'{s.value}'" for s in Status)
    return _SCHEMA_TEMPLATE.format(status_values=values)


@contextlib.contextmanager
def get_connection():
    conn = sqlite3.connect(Config.DATABASE_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    Path(Config.DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(_schema_sql())
