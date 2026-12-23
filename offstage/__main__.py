"""Run from the repository root with python -m offstage --project PATH --godot EXE."""

import argparse
import os
from pathlib import Path

from .server import build_server
from .session import Session


def main():
    parser = argparse.ArgumentParser(description="Local Godot Offstage MCP server over stdio")
    parser.add_argument("--project", type=Path, default=Path.cwd(), help="Directory containing project.godot")
    parser.add_argument("--godot", type=Path, default=os.getenv("GODOT_BIN"), help="Godot editor executable")
    args = parser.parse_args()
    if args.godot is None:
        parser.error("set GODOT_BIN or pass --godot")
    with Session(args.project, args.godot) as session:
        build_server(session).run(transport="stdio")


if __name__ == "__main__":
    main()
