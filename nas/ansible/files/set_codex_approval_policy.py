#!/usr/bin/env python3
"""Set Codex permissions while preserving unrelated configuration."""

import argparse
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import tomllib


POLICY_LINE = 'approval_policy = "never"\n'
POLICY_KEY = re.compile(r"^\s*(?:approval_policy|\"approval_policy\"|'approval_policy')\s*=")
TABLE_HEADER = re.compile(r"^\s*\[")


def updated_approval_config(original: str) -> str:
    parsed = tomllib.loads(original)
    if parsed.get("approval_policy") == "never":
        return original

    lines = original.splitlines(keepends=True)
    top_level_end = next(
        (index for index, line in enumerate(lines) if TABLE_HEADER.match(line)),
        len(lines),
    )
    matches = [
        index for index in range(top_level_end) if POLICY_KEY.match(lines[index])
    ]
    if "approval_policy" in parsed and len(matches) != 1:
        raise ValueError("Could not safely locate the existing top-level approval_policy")

    if matches:
        lines[matches[0]] = POLICY_LINE
    else:
        lines.insert(0, POLICY_LINE)

    updated = "".join(lines)
    if tomllib.loads(updated).get("approval_policy") != "never":
        raise ValueError("The updated Codex config did not set approval_policy")
    return updated


def updated_config(original: str, writable_roots: list[Path]) -> str:
    original = updated_approval_config(original)
    expected = tomllib.loads(original)
    lines = original.splitlines(keepends=True)

    if expected.get("sandbox_mode") != "workspace-write":
        mode = 'sandbox_mode = "workspace-write"\n'
        if "sandbox_mode" not in expected:
            lines.insert(0, mode)
        else:
            matches = []
            for index, line in enumerate(lines):
                if TABLE_HEADER.match(line):
                    break
                if re.match(r"""^\s*(?:sandbox_mode|"sandbox_mode"|'sandbox_mode')\s*=""", line):
                    matches.append(index)
            if len(matches) != 1:
                raise ValueError("Could not safely locate the top-level sandbox_mode")
            lines[matches[0]] = mode
        expected["sandbox_mode"] = "workspace-write"

    settings = expected.setdefault("sandbox_workspace_write", {})
    roots = settings.setdefault("writable_roots", [])
    missing_roots = [str(root) for root in writable_roots if str(root) not in roots]
    if missing_roots:
        roots.extend(missing_roots)
        assignment = f"writable_roots = {json.dumps(roots, ensure_ascii=False)}\n"
        header = re.compile(r"""^\s*\[\s*(?:sandbox_workspace_write|"sandbox_workspace_write"|'sandbox_workspace_write')\s*\]\s*(?:#.*)?$""")
        start = next((i for i, line in enumerate(lines) if header.match(line)), None)
        if start is None:
            lines.extend(["\n\n[sandbox_workspace_write]\n", assignment])
        else:
            key = re.compile(r"""^\s*(?:writable_roots|"writable_roots"|'writable_roots')\s*=""")
            for i in range(start + 1, len(lines)):
                if key.match(lines[i]):
                    for end in range(i + 1, len(lines) + 1):
                        try:
                            tomllib.loads("".join(lines[i:end]))
                        except tomllib.TOMLDecodeError:
                            continue
                        lines[i:end] = [assignment]
                        break
                    else:
                        raise ValueError("Could not safely locate the writable_roots array")
                    break
                if TABLE_HEADER.match(lines[i]):
                    lines.insert(i, assignment)
                    break
            else:
                lines.extend(["\n", assignment])

    # Keep workspace filesystem restrictions while allowing infrastructure tools
    # (kubectl, Helm, SSH) to reach host and remote services without escalation.
    if settings.get("network_access") is not True:
        header = re.compile(r"""^\s*\[\s*(?:sandbox_workspace_write|"sandbox_workspace_write"|'sandbox_workspace_write')\s*\]\s*(?:#.*)?$""")
        start = next((i for i, line in enumerate(lines) if header.match(line)), None)
        assignment = "network_access = true\n"
        if start is None:
            lines.extend(["\n\n[sandbox_workspace_write]\n", assignment])
        else:
            end = next(
                (i for i in range(start + 1, len(lines)) if TABLE_HEADER.match(lines[i])),
                len(lines),
            )
            key = re.compile(r"""^\s*(?:network_access|"network_access"|'network_access')\s*=""")
            matches = [i for i in range(start + 1, end) if key.match(lines[i])]
            if matches:
                lines[matches[0]] = assignment
            else:
                # The table header may be the final line without a newline.
                if not lines[start].endswith("\n"):
                    lines[start] += "\n"
                lines.insert(start + 1, assignment)
        settings["network_access"] = True

    updated = "".join(lines)
    if tomllib.loads(updated) != expected:
        raise ValueError("Could not update Codex permissions without changing unrelated settings")
    return updated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("home", type=Path)
    parser.add_argument("--writable-root", type=Path, action="append", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    config_path = (args.home / ".codex" / "config.toml").resolve()
    original = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
    updated = updated_config(original, args.writable_root)
    if updated == original:
        print("unchanged")
        return
    if args.check:
        print("would-change")
        return

    existing_mode = stat.S_IMODE(config_path.stat().st_mode) if config_path.exists() else 0o600
    descriptor, temporary_path = tempfile.mkstemp(prefix=".config.toml.", dir=config_path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(updated)
        os.chmod(temporary_path, existing_mode)
        os.replace(temporary_path, config_path)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)
    print("changed")


if __name__ == "__main__":
    main()
