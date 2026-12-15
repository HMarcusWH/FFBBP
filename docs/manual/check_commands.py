"""Compare the manual with the installed command parser without executing a command."""
import argparse
from pathlib import Path
from unittest.mock import patch

from ffbbp import cli


class Captured(Exception):
    pass


def capture(parser, *args, **kwargs):
    raise Captured(parser)


def render(action):
    value = action.option_strings[0]
    if action.default is not None and action.nargs != 0:
        value += "=" + str(action.default)
    if action.choices:
        value += " (" + ", ".join(map(str, action.choices)) + ")"
    return value


def main():
    manual = Path(__file__).resolve().parents[2] / "USER_MANUAL.md"
    table = manual.read_text(encoding="utf-8").split("\n## Command reference\n")[1]
    rows = {}
    for line in table.splitlines():
        if line.startswith("| `"):
            _, name, required, optional, destination, end = map(str.strip, line.split("|"))
            name = name.strip("`")
            if end or not destination or name in rows:
                raise ValueError(f"Bad command row for {name}")
            rows[name] = (required, optional)
    try:
        with patch.object(argparse.ArgumentParser, "parse_args", capture):
            cli.main([])
    except Captured as exc:
        root, = exc.args
    else:
        raise ValueError("No CLI parser found")
    sub, = (a for a in root._actions if isinstance(a, argparse._SubParsersAction))
    if rows.keys() != sub.choices.keys() or len(rows) != 49:
        raise ValueError(f"Command list mismatch {rows.keys() ^ sub.choices.keys()}")
    for name, parser in sub.choices.items():
        parser.format_help()
        actions = [a for a in parser._actions if a.dest != "help"]
        columns = tuple(", ".join(render(a) for a in actions if a.required == required) or "—"
                        for required in (True, False))
        if columns != rows[name]:
            raise ValueError(f"{name} expected {columns}, found {rows[name]}")
    print(f"Verified arguments, choices and defaults for {len(rows)} commands.")


if __name__ == "__main__":
    main()
