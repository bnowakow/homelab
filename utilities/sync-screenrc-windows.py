#!/usr/bin/env python3
"""Save the current GNU Screen windows as .screenrc startup windows."""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


BEGIN = "# BEGIN sync-dotfiles windows"
END = "# END sync-dotfiles windows"
WINDOW = re.compile(r"(?:^|\s)(\d+)(?:[$*!@&Z-]+|\s+)")
STARTUP_COMMAND = re.compile(r"^\s*(?:chdir|screen\s+-t|stuff|select)\b")


def query(session, *args):
    result = subprocess.run(
        ["screen", "-S", session, *args], capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def process_windows(session):
    """Find each window's original process and its current working directory."""
    session_pid = int(session.split(".", 1)[0])
    matches = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            raw = (entry / "environ").read_bytes().split(b"\0")
            env = dict(item.split(b"=", 1) for item in raw if b"=" in item)
            if env.get(b"STY") != session.encode() or b"WINDOW" not in env:
                continue
            number = int(env[b"WINDOW"])
            stat = (entry / "stat").read_text()
            ppid = int(stat.rsplit(") ", 1)[1].split()[1])
            if ppid != session_pid:
                continue
            cwd = os.readlink(entry / "cwd")
        except (OSError, ValueError, IndexError):
            continue
        # The Screen child is the window's shell, even while a foreground job runs.
        rank = int(entry.name)
        if number not in matches or rank < matches[number][0]:
            matches[number] = (rank, cwd)
    return {number: item[1] for number, item in matches.items()}


def quote(value):
    if any(char in value for char in "\r\n\0"):
        raise ValueError("window title or directory contains a newline or NUL")
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def replace_windows(contents, block):
    if BEGIN in contents or END in contents:
        if contents.count(BEGIN) != 1 or contents.count(END) != 1:
            raise ValueError("invalid sync-dotfiles window markers in .screenrc")
        start = contents.index(BEGIN)
        end = contents.index(END, start) + len(END)
        return contents[:start] + block + contents[end:]

    lines = contents.splitlines(keepends=True)
    # On first use, replace the existing startup window commands as one region.
    layout = next((i for i, line in enumerate(lines) if line.startswith("# SESSION LAYOUT")), None)
    if layout is not None:
        start = layout
        while start > 0 and lines[start - 1].startswith("# ---"):
            start -= 1
        commands = [i for i in range(layout, len(lines)) if STARTUP_COMMAND.match(lines[i])]
    else:
        startup = next((i for i, line in enumerate(lines) if line.startswith("# STARTUP SCREENS")), 0)
        commands = [i for i in range(startup, len(lines)) if STARTUP_COMMAND.match(lines[i])]
        start = commands[0] if commands else len(lines)
    if commands:
        end = commands[-1] + 1
        return "".join(lines[:start]).rstrip("\n") + "\n\n" + block + "\n" + "".join(lines[end:]).lstrip("\n")
    return contents.rstrip("\n") + "\n\n" + block + "\n"


def main(path, session):
    listed = query(session, "-Q", "windows", "%w")
    numbers = sorted({int(item) for item in WINDOW.findall(listed)})
    if not numbers:
        raise ValueError("could not read any windows from the current Screen session")
    current = int(os.environ["WINDOW"])
    directories = process_windows(session)
    if set(numbers) != directories.keys():
        raise ValueError("window list and running window processes do not match")

    lines = [BEGIN, "# Captured from the current GNU Screen session by make sync-dotfiles."]
    for number in numbers:
        title = query(session, "-p", str(number), "-Q", "title")
        if not title:
            raise ValueError(f"could not read title for window {number}")
        lines += [f"chdir {quote(directories[number])}", f"screen -t {quote(title)} {number}"]
    if current in numbers:
        lines.append(f"select {current}")
    lines.append(END)
    block = "\n".join(lines)

    original = path.read_text()
    updated = replace_windows(original, block)
    if updated != original:
        with tempfile.NamedTemporaryFile(
            mode="w", dir=path.parent, prefix=path.name + ".sync-", delete=False
        ) as output:
            temporary = Path(output.name)
        try:
            temporary.write_text(updated)
            temporary.chmod(path.stat().st_mode & 0o777)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"Updated {path} with {len(numbers)} Screen windows.")


if __name__ == "__main__":
    try:
        main(Path(sys.argv[1]), sys.argv[2])
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"Cannot capture Screen windows: {error}", file=sys.stderr)
        sys.exit(1)
