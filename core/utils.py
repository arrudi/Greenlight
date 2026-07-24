#
# utils.py
#
# helpers file

from datetime import datetime, timezone


def now() -> str:
    """
    UTC timestamp as 'YYYY-MM-DD HH:MM:SS' -- deliberately the same
    format SQLite's own DATETIME('now') produces, so timestamps this
    app writes from Python and timestamps SQLite writes itself
    (column defaults, the updated_at trigger) can be compared with
    plain string comparison and with SQLite's date/time functions,
    with no format mismatch between the two.
    """
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
