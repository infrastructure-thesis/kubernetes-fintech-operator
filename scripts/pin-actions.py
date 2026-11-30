#!/usr/bin/env python3
"""Pin GitHub Action references to commit SHAs, keeping the tag as a comment.

Usage:
  python3 scripts/pin-actions.py          # dry run: show what would change
  python3 scripts/pin-actions.py --write  # rewrite the workflow files
"""
import re
import subprocess
import sys
from pathlib import Path

WORKFLOWS = Path(".github/workflows")
USES = re.compile(r"^(\s*(?:- )?uses:\s*)([^@\s]+)@([^\s#]+)(.*)$")
FULL_SHA =re.compile(r"^[0-9a-f]{40}$")


def resolve(action, ref):
    """Return the commit SHA that a tag points to on GitHub."""
    owner_repo = "/".join(action.split("/")[:2])
    url = f"https://github.com/{owner_repo}"
    out = subprocess.run(
        ["git", "ls-remote", url, f"refs/tags/{ref}", f"refs/tags/{ref}^{{}}"],
        capture_output=True, text=True, check=True,
    ).stdout
    direct = peeled = None
    for line in out.splitlines():
        sha, name = line.split("\t")
        if name.endswith("^{}"):
            peeled = sha  # annotated tag: this is the commit
        else:
            direct = sha
    sha = peeled or direct
    if not sha:
        sys.exit(f"error: could not resolve {owner_repo}@{ref}")
    return sha


def main():
    write = "--write" in sys.argv
    cache = {}
    changed = 0
    for path in sorted(WORKFLOWS.glob("*.yml")):
        lines = path.read_text().splitlines(keepends=True)
        new_lines = []
        for line in lines:
            m = USES.match(line.rstrip("\n"))
            if not m or m.group(2).startswith("."):
                new_lines.append(line)
                continue
            prefix, action, ref, _ = m.groups()
            if FULL_SHA.match(ref):
                new_lines.append(line)  # already pinned
                continue
            key = (action, ref)
            if key not in cache:
                cache[key] = resolve(action, ref)
            sha = cache[key]
            new = f"{prefix}{action}@{sha}  # {ref}\n"
            print(f"{path.name}: {action}@{ref} -> {sha}")
            new_lines.append(new)
            changed += 1
        if write:
            path.write_text("".join(new_lines))
    mode = "written" if write else "dry run, nothing written"
    print(f"{changed} reference(s) to pin ({mode})")
    
    
if __name__ == "__main__":
    main()
