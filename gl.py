#!/usr/bin/env python3

from __future__ import annotations
import argparse
import inspect
import sys
from handlers.time import add_command_time
from handlers.excel import add_command_template, add_command_dump
from core.requests import get_time


def build_parser() -> argparse.ArgumentParser:
    '''Command line interface for Greenlight
    
        This function builds the command line interface for Greenlight using the argparse 
        module. It defines the available commands and their respective handlers.
    '''

    desc = inspect.getdoc(build_parser)
    parser = argparse.ArgumentParser(prog="greenlight", description=desc, formatter_class=argparse.RawTextHelpFormatter)
    subparsers = parser.add_subparsers(dest="command", required=True)

    # insert available commands here
    add_command_time(subparsers)
    add_command_template(subparsers)
    add_command_dump(subparsers)
 
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
 
    handler = args.handler
    kwargs = vars(args)
    kwargs.pop("command")
    kwargs.pop("handler")
 
    return handler(**kwargs)


if __name__ == "__main__":
    sys.exit(main())
