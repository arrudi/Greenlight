import argparse
from core.requests import get_time

#
# handler definition for time command, including paramenters
#
def add_command_time(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser("time", help=handler_time.__doc__)
    p.set_defaults(handler=handler_time)

#
# function to handle the time command calling core function get_time() and printing the result
#
def handler_time() -> None:
    """Shows the current time from the database."""
    current_time = get_time()

    if current_time.get("success") == True:
        print("Current time from the database:", current_time.get("data"))
    else:
        print("Failed to retrieve the current time from the database. Error:", current_time.get("error"))    

