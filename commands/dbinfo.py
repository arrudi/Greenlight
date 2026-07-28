import argparse
import sqlite3
from db.database import get_connection
from core.requests import list_requests
from core.status import Status


#
# handler definition for time command, including paramenters
#
def add_command_dbinfo(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser("dbinfo", help=handler_dbinfo.__doc__)
    p.set_defaults(handler=handler_dbinfo)

#
# function to handle the dbinfo command 
#
def handler_dbinfo() -> None:
    """Shows information about the database."""

    SHOW_ROWS = 4
    TABLE_NAME = "lcon_requests"
    with get_connection() as conn:

        # Confirm that the table exists.
        exists = conn.execute("""SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?""", (TABLE_NAME,),).fetchone()
        if exists is None:
            available = [row[0] for row in conn.execute("""SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'""").fetchall()]
            print(f"Table '{TABLE_NAME}' does not exist in the database.")
            print(f"Available tables: {', '.join(available)}")
            return

        create_statement = exists[0]

        # Database-level information.
        page_size = conn.execute("PRAGMA page_size").fetchone()[0]
        page_count = conn.execute("PRAGMA page_count").fetchone()[0]
        database_size = page_size * page_count

        # Table information.
        row_count = conn.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}").fetchone()[0]
        columns = conn.execute(f"PRAGMA table_info({TABLE_NAME})").fetchall()
        column_names = [column[1] for column in columns]
        primary_key_columns = [ column[1] for column in sorted(columns, key=lambda column: column[5]) if column[5] > 0 ]
        indexes = conn.execute(f"PRAGMA index_list({TABLE_NAME})").fetchall()
        foreign_keys = conn.execute(f"PRAGMA foreign_key_list({TABLE_NAME})").fetchall()

        # dbstat may not be available in every SQLite installation.

        table_size: int | None = None
        try:
            table_size = conn.execute(f"SELECT SUM(pgsize) FROM dbstat WHERE name = ?", (TABLE_NAME,)).fetchone()[0]
        except sqlite3.OperationalError as e:
            pass

        print("=" * 80)
        print(f"SQLite table: {TABLE_NAME}")
        print("-" * 80)
        print(f"Allocated database:     {_format_bytes(database_size)}")
        print(f"Approximate table size: {_format_bytes(table_size)}")
        print(f"Number of rows:         {row_count:,}")
        print(f"Number of columns:      {len(columns)}")
        print(f"Primary key:            {', '.join(primary_key_columns) or 'None'}")
        print("=" * 80)
        print("Status:")

        rows = list_requests({"limit": -1})

        if rows.get("success") == True:
            rows = rows.get("data", [])
        else:
            print("Failed to retrieve rows from the database. Error:", rows.get("error"))
            return

        for status in  Status:
            count = sum(1 for item in rows if item.get("status") == status.value)       
            print(f" - {status.value}: {count} rows")
        print("-" * 80)





def _format_bytes(size: int | None) -> str:

    if size is None:
        return "Unavailable"

    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:,.2f} {unit}"
        value /= 1024

    return f"{size:,} B"


