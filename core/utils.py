#
# utils.py
#
# helpers file

from datetime import datetime, timezone
#from turtle import width
from config import Config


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


def id_to_string(value: int) -> str:

    if value < 0:
        raise ValueError("value must be non-negative")

    if len(str(value)) > Config.ID_LENGTH:
        raise ValueError(f"{value} does not fit within {Config.ID_LENGTH} digits")

    return f"{Config.PREFIX}{value:0{Config.ID_LENGTH}d}"


def string_to_id(value: str) -> int:
    
    if not value.startswith(Config.PREFIX):
        raise ValueError(f"{value} does not start with prefix {Config.PREFIX}")

    numeric_part = value[len(Config.PREFIX):]

    if len(numeric_part) != Config.ID_LENGTH:
        raise ValueError(f"{value} does not have the correct length after prefix")

    try:
        return int(numeric_part)
    except ValueError:
        raise ValueError(f"{value} has a non-numeric part after prefix")