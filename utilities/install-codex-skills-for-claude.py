#!/usr/bin/env python3
"""Link local Codex skill packages into Claude Code's personal skill directory."""

import argparse
import os
from pathlib import Path
import sys


def skill_dirs(base):
    if not base.is_dir():
        return []
    return sorted(path.parent for path in base.rglob("SKILL.md") if path.is_file())


def sources(codex_home, repo_root):
    found = {}
    for path in skill_dirs(codex_home / "skills"):
        found[f"codex-{path.name}"] = path

    # Each cached plugin may have several versions; use the newest cached version.
    cache = codex_home / "plugins" / "cache"
    if cache.is_dir():
        for publisher in sorted(cache.iterdir()):
            if not publisher.is_dir():
                continue
            for plugin in sorted(publisher.iterdir()):
                if not plugin.is_dir():
                    continue
                versions = sorted((p for p in plugin.iterdir() if p.is_dir()), key=lambda p: p.stat().st_mtime)
                if not versions:
                    continue
                for path in skill_dirs(versions[-1] / "skills"):
                    found[f"codex-{plugin.name}-{path.name}"] = path

    for base in (repo_root / ".agents" / "skills", repo_root / ".codex" / "skills", repo_root / "nas" / "ansible" / "skills"):
        for path in skill_dirs(base):
            found[f"codex-repo-{path.name}"] = path
    return found


def install(name, source, destination, codex_home, repo_root):
    link = destination / name
    source = source.resolve()
    if link.is_symlink():
        old = link.resolve(strict=False)
        if old == source:
            return "unchanged"
        # Refresh only links previously managed by this installer.
        if not name.startswith("codex-") or not (old.is_relative_to(codex_home) or old.is_relative_to(repo_root)):
            print(f"Conflict: {link} already links to {old}", file=sys.stderr)
            return "conflict"
        link.unlink()
    elif link.exists():
        print(f"Conflict: {link} already exists", file=sys.stderr)
        return "conflict"
    link.symlink_to(source, target_is_directory=True)
    return "linked"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-home", type=Path, default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")))
    parser.add_argument("--claude-config-dir", type=Path, default=Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")))
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    codex_home = args.codex_home.resolve()
    repo_root = args.repo_root.resolve()
    selected = sources(codex_home, repo_root)
    if not selected:
        raise SystemExit("No Codex skills found")
    destination = args.claude_config_dir / "skills"
    destination.mkdir(parents=True, exist_ok=True)
    counts = {"linked": 0, "unchanged": 0, "conflict": 0}
    for name, source in sorted(selected.items()):
        result = install(name, source, destination, codex_home, repo_root)
        counts[result] += 1
        if result == "linked":
            print(f"Linked {name} -> {source}")
    print(f"Claude skills: {counts['linked']} linked, {counts['unchanged']} unchanged, {counts['conflict']} conflicts")
    if counts["conflict"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
