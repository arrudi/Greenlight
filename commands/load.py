import argparse
import inspect
from pathlib import Path
from core.requests import create_request, get_request
from openpyxl import load_workbook
from commands.excel import EXCEL_COLUMNS, TEMPLATE_COLUMNS_COUNT
from pprint import pprint
from core.utils import id_to_string


#
# handler definition for load command, including paramenters
#
def add_command_load(subparsers: argparse._SubParsersAction) -> None:
    '''Load data into database for its processing. 
       Data is stored in an excel file, based on a template produced by 'template' command.
    '''

    desc = inspect.getdoc(add_command_load)
    p = subparsers.add_parser("load", help=handler_load.__doc__, description=desc, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("input", type=str, help="Input Excel file")
    p.add_argument("-o", "--output", type=str, required=True, help="Output Excelfile")
    p.set_defaults(handler=handler_load)

#
# function to handle the time command calling core function get_time() and printing the result
#
def handler_load(input: str, output: str) -> None:
    """Add entries to the database from an Excel file."""

    input_path = Path(input)
    if not input_path.exists():
        print(f"Input file '{input}' does not exist.")
        return

    output_path = input_path.parent / output
    if output_path.exists():
        print(f"Output file '{output}' already exists. It will be overwritten.")
        output_path.unlink()  # Remove the existing file

    wb = load_workbook(input_path)
    ws = wb[wb.sheetnames[0]] 
    
    rows = ws.iter_rows(values_only=True)
    next(rows,None)  # Skip the header row

    # We don't want the headers used in the excel for the dictiorary but the ones used in the database, so we will use the EXCEL_COLUMNS list to get the headers
    headers = [col.key for col in EXCEL_COLUMNS[:TEMPLATE_COLUMNS_COUNT]]    # remove the first element which is the ID column, as it is not used in the database

    count_success = 0
    count_failure = 0

    for row_number, row in enumerate(rows, start=2):  # row 1 was headers

        # skip trailing/blank rows some spreadsheets leave behind
        if all(cell is None for cell in row):
            continue  

        # generate a dictionary for the row, skipping any empty values
        record = { header: value for header, value in zip(headers, row) if value not in (None, "") }

        # Now we can create the request in the database
        created = create_request(record)

        if created.get("success"):
            count_success += 1
            #print(f"Row {row_number}: create_request() -> Success, ID: {id_to_string(created.get('data').get('id'))} {created.get('data').get('id')}")
            ws.cell(row=row_number, column=1, value=id_to_string(created.get('data').get('id')))  # Write the ID back to the Excel file in the first column

        else:
            count_failure += 1
            #print(f"Row {row_number}: create_request() -> Failed, Error: {created.get('error')}")
            # Optionally, you could write the error to the output Excel file in a new column for error messages
            ws.cell(row=row_number, column=TEMPLATE_COLUMNS_COUNT, value=created.get("error"))

    print(f"Saving file {output_path} with success {count_success} and failure {count_failure}")
    wb.save(output_path)        

