"""Command-line entry point."""
from __future__ import annotations

import argparse

from .validation import validate_project


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="mc-datagen-py-crrc",
        description="Generate and validate Minecraft resource JSON.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser(
        "validate",
        help="Validate JSON and CRRRC behaviour definitions",
    )
    validate.add_argument("project", nargs="?", default=".", help="Project root")
    args = parser.parse_args(argv)
    errors = validate_project(args.project)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        print(f"Validation failed with {len(errors)} error(s).")
        return 1
    print("Validation successful.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
