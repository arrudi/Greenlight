import argparse
from core.requests import create_request, get_request
from openpyxl import load_workbook

#
# handler definition for load command, including paramenters
#
def add_command_load(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser("load", help=handler_load.__doc__)
    p.add_argument("-i", "--input", type=str, required=True, help="Input Excel file")
    p.add_argument("-o", "--output", type=str, required=True, help="Output Excelfile")
    p.set_defaults(handler=handler_load)

#
# function to handle the time command calling core function get_time() and printing the result
#
def handler_load(input: str, output: str) -> None:
    """Add entries to the database from an Excel file."""

    records = _excel_to_dict(input)
    print(f"Read {len(records)} records from {input}")

    for record in records:
        created = create_request(record)
        print("create_request() -> ", created)

    # Optionally, you could write the processed records to an output Excel file
    # using a function similar to the one used in the dump command.
    


def _excel_to_dict(input: str) -> list[dict]:
    """Read an Excel file and return a list of dictionaries representing the rows."""
    wb = load_workbook(input, data_only=True, read_only=True)
    ws = wb.active          
    # ws = wb[wb.sheetnames[0]] 

    rows = ws.iter_rows(values_only=True)

    # We don't want the headers used in the excel for the dictiorary but the ones used in the database, so we will use the EXCEL_COLUMNS list to get the headers
    from commands.excel import EXCEL_COLUMNS, TEMPLATE_COLUMNS_COUNT
    headers = [col.key for col in EXCEL_COLUMNS[1:TEMPLATE_COLUMNS_COUNT]]    # remove the first element which is the ID column, as it is not used in the database

    records = []
    for row_number, row in enumerate(rows, start=2):  # row 1 was headers
        if all(cell is None for cell in row):
            continue  # skip trailing/blank rows some spreadsheets leave behind

        record = { header: value for header, value in zip(headers, row) if value not in (None, "") }
        records.append(record)

    return records





