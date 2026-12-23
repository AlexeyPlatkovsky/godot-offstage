"""Set up a Godot project for Offstage. Written for coding agents: every step is safe to repeat.

python -m offstage.install --project GAME --godot EDITOR --client claude --client codex
python -m offstage.install --project GAME --godot EDITOR --check
"""

import argparse
import filecmp
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import tomllib

from .session import OffstageError, Session, editor_binary

ROOT = Path(__file__).resolve().parents[1]
ADDON = Path("addons/godot_offstage")
SKILL = Path("skills/godot-offstage/SKILL.md")
SERVER = "godot_offstage"
AUTOLOAD = f"*res://{ADDON.as_posix()}/runtime.gd"
PLUGIN = f"res://{ADDON.as_posix()}/plugin.cfg"
ENGINE_FILES = {"logs", "shader_cache", "vulkan", "metal", "objectdb_snapshots"}  # Godot's own part of user://


class InstallError(RuntimeError):
    pass


def copy_addon(project: Path, upgrade: bool) -> bool:
    source, target = ROOT / ADDON, project / ADDON
    names = [file.name for file in source.iterdir() if file.is_file()]
    if target.is_dir():
        _, changed, missing = filecmp.cmpfiles(source, target, names, shallow=False)
        if not changed and not missing:
            return False
        if not upgrade:
            raise InstallError(f"{target} differs from this version: {', '.join(changed + missing)}. "
                               "Look at the differences, then pass --upgrade to replace these files")
    target.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copyfile(source / name, target / name)
    shutil.copyfile(ROOT / "LICENSE", target / "LICENSE")
    return True


def section(text: str, name: str) -> tuple[int, int] | None:
    """Offsets of the body of an INI section."""
    head = re.search(rf"^\[{name}\][^\S\n]*$", text, re.MULTILINE)
    if head is None:
        return None
    tail = re.search(r"^\[[a-z_]+\][^\S\n]*$", text[head.end():], re.MULTILINE)
    return head.end(), head.end() + tail.start() if tail else len(text)


def add_line(text: str, name: str, line: str) -> str:
    span = section(text, name)
    if span is None:
        return f"{text.rstrip()}\n\n[{name}]\n\n{line}\n"
    body = text[span[0]:span[1]].rstrip()
    return f"{text[:span[0]]}{body or chr(10)}\n{line}\n\n{text[span[1]:]}".rstrip() + "\n"


def enable(text: str) -> str:
    """Add the autoload and the enabled plug-in to the text of project.godot."""
    span = section(text, "autoload")
    body = text[span[0]:span[1]] if span else ""
    current = re.search(r'^GodotOffstage="(.*)"', body, re.MULTILINE)
    if current is None:
        text = add_line(text, "autoload", f'GodotOffstage="{AUTOLOAD}"')
    elif current[1] != AUTOLOAD:
        raise InstallError(f"The project already has another GodotOffstage autoload: {current[1]}")
    span = section(text, "editor_plugins")
    body = text[span[0]:span[1]] if span else ""
    if PLUGIN in body:
        return text
    listed = re.search(r"^enabled=PackedStringArray\((.*?)\)", body, re.MULTILINE | re.DOTALL)
    if listed is None:
        return add_line(text, "editor_plugins", f'enabled=PackedStringArray("{PLUGIN}")')
    start, end = span[0] + listed.start(1), span[0] + listed.end(1)
    return text[:start] + ", ".join(filter(None, [listed[1].strip(), f'"{PLUGIN}"'])) + text[end:]


def server_entry(project: Path, godot: Path) -> dict:
    # Desktop clients often lack the terminal's PATH, so name uv by its full path.
    uv = shutil.which("uv") or "uv"
    return {"command": Path(uv).as_posix(), "args": [
        "--directory", ROOT.as_posix(), "run", "--locked", "python", "-m", "offstage",
        "--godot", godot.as_posix(), "--project", project.as_posix()]}


def copy_skill(target: Path, upgrade: bool) -> str:
    if target.is_file():
        if filecmp.cmp(ROOT / SKILL, target, shallow=False):
            return f"{target}: already current"
        if not upgrade:
            raise InstallError(f"{target} differs from this version. Compare it, then pass --upgrade to replace it")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / SKILL, target)
    return f"{target}: copied"


def register(client: str, project: Path, entry: dict) -> str:
    """Add the MCP server to a project-level client configuration. Never touch other entries."""
    if client == "claude":
        file = project / ".mcp.json"
        config = json.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
        servers = config.setdefault("mcpServers", {})
    else:
        file = project / ".codex/config.toml"
        text = file.read_text(encoding="utf-8") if file.is_file() else ""
        servers = tomllib.loads(text).get("mcp_servers", {})
    old = servers.get(SERVER)
    if old is not None:
        if {key: old.get(key) for key in entry} == entry:
            return f"{file}: already set"
        raise InstallError(f"{file} has a different {SERVER} entry. Correct or remove it by hand, then repeat. "
                           f"Expected: {json.dumps(entry)}")
    file.parent.mkdir(exist_ok=True)
    if client == "claude":
        servers[SERVER] = entry
        file.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        # A JSON string or list of strings is also valid TOML.
        lines = [f"[mcp_servers.{SERVER}]"] + [f"{key} = {json.dumps(value)}" for key, value in entry.items()]
        lines += ["startup_timeout_sec = 30", "tool_timeout_sec = 90"]
        file.write_text((text.rstrip() + "\n\n" if text.strip() else "") + "\n".join(lines) + "\n", encoding="utf-8")
    return f"{file}: added {SERVER}"


def install(project: Path, godot: Path, clients: list[str], upgrade=False) -> list[str]:
    config = project / "project.godot"
    if not config.is_file():
        raise InstallError(f"No project.godot in {project}")
    if not godot.is_file():
        raise InstallError(f"No Godot editor at {godot}")
    with config.open(encoding="utf-8", newline="") as stream:
        raw = stream.read()
    text = raw.replace("\r\n", "\n")
    enabled = enable(text)  # Fails before the first write.
    done = ["add-on: copied" if copy_addon(project, upgrade) else "add-on: already current"]
    if enabled != text:
        with config.open("w", encoding="utf-8", newline="\r\n" if "\r\n" in raw else "\n") as stream:
            stream.write(enabled)
    done.append("project.godot: " + ("already set" if enabled == text else "added autoload and plug-in"))
    for client in clients:
        skill = project / {"claude": ".claude", "codex": ".agents"}[client] / SKILL
        done += [copy_skill(skill, upgrade), register(client, project, server_entry(project, godot))]
    if not clients:
        done.append("MCP entry: " + json.dumps({SERVER: server_entry(project, godot)}))
    return done


def written_saves(folder: Path, since: float) -> list[str]:
    """Files the game itself changed in its real user:// directory."""
    found = []
    for file in folder.rglob("*") if folder.is_dir() else []:
        name = file.relative_to(folder)
        # Two seconds cover file systems with coarse timestamps.
        if name.parts[0] not in ENGINE_FILES and file.is_file() and file.stat().st_mtime >= since - 2:
            found.append(name.as_posix())
    return sorted(found)


def closing_crash(output: str) -> bool:
    """Tell Godot 4.8 crashing on exit after a finished import from an import that failed.

    A rescan of the files can still run in a thread while the editor closes. It then asks the deleted
    EditorNode for its mode. The editor closes only after the first scan, which includes the import.
    """
    text = re.sub(r"\x1b\[[0-9;]*m", "", output)
    signs = ("[ DONE ] loading_editor_layout", "at: is_cmdline_mode (editor/editor_node.cpp",
             "Program crashed with signal 11")
    return all(sign in text for sign in signs) and "Error importing" not in text


def import_assets(project: Path, godot: Path) -> list[str]:
    """Import and return notes for the report."""
    run = subprocess.run([godot, "--headless", "--path", project, "--import"], cwd=project, timeout=600,
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if run.returncode == 0:
        return []
    output = run.stdout.decode("utf-8", "replace")
    if closing_crash(output):
        return ["note: Godot finished the import and then crashed while closing. The imported files are complete"]
    raise InstallError(f"The import ended with exit code {run.returncode}. Last output:\n"
                       + "\n".join(output.splitlines()[-20:]))


def check(project: Path, godot: Path, output: Path) -> tuple[list[str], list[str]]:
    """Import, then start the game headless and out of sight. This runs the project's own code."""
    since = time.time()
    notes = import_assets(project, godot)
    done, problems = [], []

    def errors(session, mode):
        problems.extend(f"{mode} log: {line}" for line in session.logs(200).splitlines() if "ERROR:" in line)

    with Session(project, godot) as session:
        state = session.start("headless")
        done.append(f"headless: {state['scene']} on Godot {state['engine']}")
        session.command("step", ticks=30, actions=[])
        errors(session, "headless")
        session.stop()
        if sys.platform in ("win32", "darwin"):
            session.start("private", paused=False)
            output.mkdir(parents=True, exist_ok=True)
            picture = output / "offstage-check.png"
            picture.write_bytes(session.capture())
            done.append(f"private: saved {picture}. Open it and make sure it shows the game")
            errors(session, "private")
            session.stop()
        else:
            done.append("private: not available on this system")
    saves = written_saves(Path(state["user_dir"]), since)
    problems += [f"real save changed: {state['user_dir']}/{name}" for name in saves]
    if not saves:
        done.append("saves: nothing written to the real user:// during startup")
    return done + notes, problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", type=Path, required=True, help="Directory containing project.godot")
    parser.add_argument("--godot", type=Path, default=os.getenv("GODOT_BIN"), help="Godot editor or Godot.app")
    parser.add_argument("--client", action="append", choices=["claude", "codex"], default=[],
                        help="Copy the skill and register the MCP server for this client. Repeatable")
    parser.add_argument("--upgrade", action="store_true", help="Replace a different version of the add-on and the skill")
    parser.add_argument("--check", action="store_true", help="Only run the installed project and take a picture")
    args = parser.parse_args()
    if args.godot is None:
        parser.error("set GODOT_BIN or pass --godot")
    project, godot = args.project.resolve(), editor_binary(args.godot)
    try:
        if args.check:
            lines, problems = check(project, godot, ROOT / "artifacts")
        else:
            lines, problems = install(project, godot, args.client, args.upgrade), []
    except (InstallError, OffstageError, OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    for problem in problems:
        print(f"PROBLEM: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
