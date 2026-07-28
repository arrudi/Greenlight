#!/usr/bin/env python3

from __future__ import annotations
import argparse
import inspect
import sys
from commands.dbinfo import add_command_dbinfo
from commands.time import add_command_time
from commands.excel import add_command_template, add_command_dump
from commands.load import add_command_load
from core.requests import get_time
from db.database import init_db


def build_parser() -> argparse.ArgumentParser:
    '''Command line interface for Greenlight
    
        This function builds the command line interface for Greenlight using the argparse 
        module. It defines the available commands and their respective handlers.
    '''

    desc = inspect.getdoc(build_parser)
    parser = argparse.ArgumentParser(prog="greenlight", description=desc, formatter_class=argparse.RawTextHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)

    # insert available commands here
    add_command_dbinfo(subparsers)
    add_command_time(subparsers)
    add_command_template(subparsers)
    add_command_dump(subparsers)
    add_command_load(subparsers)
 
    return parser


def main(argv: list[str] | None = None) -> int:

    init_db()  # Ensure the database is initialized before processing any commands
    parser = build_parser()
    args = parser.parse_args(argv)

    print(repr(args))
    handler = args.handler
    kwargs = vars(args)
    kwargs.pop("command")
    kwargs.pop("handler")
 
    return handler(**kwargs)


if __name__ == "__main__":
    #argv = "dump -o testin.xlsx".split()
    argv = None  # Uncomment this line to use command line arguments instead of the hardcoded argv
    sys.exit(main(argv))
