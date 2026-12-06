#!/usr/bin/env python3
"""
Only the maintainer takes a log entry out of draft.

    python3 _build/check_draft_authorship.py <base-ref>      # e.g. origin/main

Looks at every non-merge commit between <base-ref> and HEAD. A commit counts as an agent's when its
author is Claude (name "Claude" or the noreply@anthropic.com address) or its message carries a
"Co-Authored-By: Claude" trailer, which every commit an agent makes in this repository carries.
If such a commit removes a `draft: true` line from anything under content/log/, the check fails.

This is a tripwire, not a lock: an agent that hid both markers would pass it. It exists so that
the ordinary path (agents draft, the maintainer reviews) is enforced rather than only described.
"""

import re
import subprocess
import sys

DRAFT_REMOVED = re.compile(r"^-\s*(?:-\s*)?draft:\s*(?:true|yes)\s*$", re.I | re.M)


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def agent_commit(sha):
    name, email, body = git("show", "-s", "--format=%an%x00%ae%x00%B", sha).split("\x00", 2)
    return (name.strip().lower() == "claude" or email.strip().lower() == "noreply@anthropic.com"
            or re.search(r"(?im)^co-authored-by:\s*claude\b", body) is not None)


def problems(base):
    found = []
    for sha in git("rev-list", "--no-merges", f"{base}..HEAD").split():
        if not agent_commit(sha):
            continue
        diff = git("show", "--format=", "--unified=0", sha, "--", "content/log")
        current = None
        for line in diff.splitlines():
            if line.startswith("+++ ") or line.startswith("--- "):
                if line.startswith("--- "):
                    current = line[6:] if line.startswith("--- a/") else current
                continue
            if DRAFT_REMOVED.match(line):
                found.append(f"Commit {sha[:10]} (an agent's) removes `draft: true` from {current}. Only the "
                             f"maintainer takes an entry out of draft.")
    return found


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    found = problems(sys.argv[1])
    for p in found:
        print("error:  ", p)
    print("OK — no agent commit takes a log entry out of draft." if not found else f"{len(found)} problem(s).")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
