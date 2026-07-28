from __future__ import annotations
import argparse
import inspect
from dataclasses import dataclass
from copy import copy
from datetime import datetime
from typing import Any, Optional
from core.requests import list_requests
from core.utils import id_to_string

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet


#
# handler definition for template command, including paramenters
#
def add_command_template(subparsers: argparse._SubParsersAction) -> None:
    """Creates a template file template.xlsx for the user to fill in with their own data."""
    doc = inspect.getdoc(add_command_template)

    p = subparsers.add_parser("template", help=doc)
    p.add_argument("-o", "--output", type=str, default="template.xlsx", required=False, help="Output file")
    p.add_argument("-l", "--lines", type=int, default=-1, help=argparse.SUPPRESS)
    p.add_argument( "--empty", action="store_true", default=True, help=argparse.SUPPRESS)
    p.set_defaults(handler=handler_excel)


#
# handler definition for template command, including paramenters
#
def add_command_dump(subparsers: argparse._SubParsersAction) -> None:
    """Exports the current requests from the database to an Excel file dump.xlsx or given file."""
    doc = inspect.getdoc(add_command_dump)

    p = subparsers.add_parser("dump", help=doc)
    p.add_argument("-o", "--output", type=str, default="dump.xlsx", required=False, help="Output file")
    p.add_argument("-l", "--lines", type=int, default=-1, help="Nunber of lines to export, -1 for all")
    p.add_argument("--empty", action="store_true", default=False, help=argparse.SUPPRESS)
    p.set_defaults(handler=handler_excel)


#
# function to handle the time command calling core function get_time() and printing the result
#
def handler_excel(output: str | None, lines: int | None, empty: bool) -> None:

    # obtain current list to export to excel, if empty is True, it will create an empty list
    query = {
        #"status": "QUEUED",
        "limit": lines,
        }

    current_requests = list_requests(query) if not empty else {"success": True, "data": []}

    if current_requests.get("success") == True:
        requests_data = current_requests.get("data")
        export_to_xlsx(requests_data, output, EXCEL_COLUMNS, sheet_name="LCON Requests", empty=empty)

        print(f"Exported {len(requests_data)} requests to Excel file: {output}")



def export_to_xlsx(data: list[dict[str, Any]], filename: str, columns: list[ColumnSpec], sheet_name: str = "Sheet1", empty: bool=False) -> None:

    wb = Workbook()
    ws: Worksheet = wb.active
    ws.title = sheet_name

    _write_headers(ws, columns, empty)
    if not empty:
        _write_data(ws, data, columns)

    _apply_column_widths(ws, data, columns, empty)

    ws.freeze_panes = "A2"  # Freeze the header row
    ws.auto_filter.ref = ws.dimensions  # Apply auto-filter to the entire data range

    wb.save(filename)


TEMPLATE_COLUMNS_COUNT = 13  # Number of columns in the template, used to skip the last columns when empty is Tru

def _write_headers(ws: Worksheet, columns: list[ColumnSpec], empty: bool) -> None:

    for col_idx, col_spec in enumerate(columns, start=1):

        # I dont like it but still need to figure out how
        if empty and col_idx >= TEMPLATE_COLUMNS_COUNT:
            continue  # Skip the last columns if empty is True

        background_color, font_color = HEADERS_COLORS.get(col_spec.color, HEADERS_COLORS["default"])
        cell = ws.cell(row=1, column=col_idx, value=col_spec.header)
        cell.font = Font(name=FONT_NAME, size=11, bold=True, color=font_color)
        cell.fill = PatternFill(fill_type="solid", start_color=background_color, end_color=background_color)
        cell.alignment = HEADER_ALIGNMENT
        cell.border = CELL_BORDER

    error = ws.cell(row=1, column=TEMPLATE_COLUMNS_COUNT, value="Error Message")
    error.font = copy(ws.cell(row=1, column=1).font)
    error.fill = copy(ws.cell(row=1, column=1).fill)
    error.alignment = copy(ws.cell(row=1, column=1).alignment)
    error.border = copy(ws.cell(row=1, column=1).border)    
    ws.row_dimensions[1].height = 20  # Set header row height



def _write_data(ws: Worksheet, data: list[dict[str, Any]], columns: list[ColumnSpec]) -> None:
    for row_idx, row_data in enumerate(data, start=2):
        for col_idx, col_spec in enumerate(columns, start=1):
        
            value = row_data.get(col_spec.key)

            if col_spec.key == ID_COLUMN:
                value = id_to_string(value)

            if col_spec.key in DATETIME_COLUMNS:
                value = _parse_sqlite_datetime(value)

            cell = ws.cell(row=row_idx, column=col_idx, value=value)

            if col_spec.number_format:
                cell.number_format = col_spec.number_format
            if col_spec.alignment:
                cell.alignment = Alignment(horizontal=col_spec.alignment, vertical="center", wrap_text=col_spec.wrap_text)
            else:
                cell.alignment = Alignment(vertical="center", wrap_text=col_spec.wrap_text)

            cell.font = BODY_FONT
            cell.border = CELL_BORDER



def _apply_column_widths(ws: Worksheet, rows: list[dict[str, Any]], columns: list[ColumnSpec], empty: bool=False) -> None:
    for col_idx, spec in enumerate(columns, start=1):

        if empty and col_idx > TEMPLATE_COLUMNS_COUNT:
            break  # Skip the last columns if empty is True
        letter = get_column_letter(col_idx)
        if spec.width is not None:
            ws.column_dimensions[letter].width = spec.width
            continue
 
        longest = len(str(spec.header))
        for row in rows:
            value = row.get(spec.key)
            if value is not None:
                longest = max(longest, len(str(value)))
        ws.column_dimensions[letter].width = min(max(longest + 2, MIN_COLUMN_WIDTH), MAX_COLUMN_WIDTH)
 

# -------------------------------
#. EXCE:L EXPORT FUNCTION
# -------------------------------

@dataclass
class ColumnSpec:
    key: str
    header: str
    color: Optional[str] = None
    number_format: Optional[str] = None
    width: Optional[float] = None
    alignment: Optional[str] = None
    wrap_text: bool = False

ID_COLUMN = "id"
DATETIME_COLUMNS = {"last_attempt_time", "last_check_time", "response_date", "created_at", "updated_at"}

HEADERS_COLORS = {
    "default": ("E20074", "000000"),  #First is background, second if font
    "main": ("000000", "FFFFFF"),
    "mandatory": ("E20074", "FFFFFF"),  #First is background, second if font
    "optional": ("DBA2BB", "FFFFFF"),
}

EXCEL_COLUMNS = [
    ColumnSpec(key="id",                  header="ID",              color="main",       width=13),
    ColumnSpec(key="own_id",              header="Own ID",          color="optional",   width=15),
    ColumnSpec(key="lcon_name",           header="LCON Name",       color="mandatory",  width=22),
    ColumnSpec(key="phone_number",        header="Phone Number",    color="mandatory",  width=16, alignment="center", number_format="@"),
    ColumnSpec(key="address",             header="Address",         color="mandatory",  width=35, wrap_text=True),
    ColumnSpec(key="template_id",         header="Template ID",     color="mandatory",  width=18),
    ColumnSpec(key="template_vars",       header="Template Vars",   color="mandatory",  width=35, wrap_text=True),
    ColumnSpec(key="message_type",        header="Message Type",    color="mandatory",  alignment="center"),
    ColumnSpec(key="status",              header="Status",          color="optional",   alignment="center"),
    ColumnSpec(key="max_attempts",        header="Max Attempts",    color="optional",   alignment="center"),
    ColumnSpec(key="attempt_count",       header="Attempt Count",   color="optional",   alignment="center"),
    ColumnSpec(key="retry_interval_hours", header="Retry Interval (hrs)", color="optional", alignment="center"),
    ColumnSpec(key="twilio_message_sid",  header="Twilio SID",      color="optional",   width=36, number_format="@"),
    ColumnSpec(key="channel_used",        header="Channel Used",    color="optional",   alignment="center"),
    ColumnSpec(key="last_attempt_time",   header="Last Attempt",    color="optional",   width=18, number_format="yyyy-mm-dd hh:mm:ss", alignment="center"),
    ColumnSpec(key="last_check_time",     header="Last Check",      color="optional",   width=18, number_format="yyyy-mm-dd hh:mm:ss", alignment="center"),
    ColumnSpec(key="response_body",       header="Response Body",   color="optional",   width=35, wrap_text=True),
    ColumnSpec(key="response_date",       header="Response Date",   color="optional",   width=18, number_format="yyyy-mm-dd hh:mm:ss", alignment="center"),
    ColumnSpec(key="error_message",       header="Error Message",   color="optional",   width=35, wrap_text=True),
    ColumnSpec(key="created_at",          header="Created At",      color="optional",   width=18, number_format="yyyy-mm-dd hh:mm:ss", alignment="center"),
    ColumnSpec(key="updated_at",          header="Updated At",      color="optional",   width=18, number_format="yyyy-mm-dd hh:mm:ss", alignment="center"),
]
 
#
# excel formatting constants
#
FONT_NAME = "Arial"
HEADER_FONT = Font(name=FONT_NAME, size=11, bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(fill_type="solid", start_color="E20074", end_color="E20074")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
BODY_FONT = Font(name=FONT_NAME, size=11)
THIN = Side(style="thin", color="D9D9D9")
CELL_BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
MIN_COLUMN_WIDTH = 8
MAX_COLUMN_WIDTH = 60




def _parse_sqlite_datetime(value: Any) -> Any:
    """Parse SQLite's 'YYYY-MM-DD HH:MM:SS' text into a real datetime.
    Falls back to the raw value if it doesn't match (e.g. already NULL,
    or reformatted elsewhere)."""
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return value