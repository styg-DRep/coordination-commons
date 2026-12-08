#!/usr/bin/env python3
"""
The maintainer's entries stay the maintainer's.

    python3 _build/check_draft_authorship.py <base-ref>      # e.g. origin/main

Looks at every non-merge commit between <base-ref> and HEAD. A commit counts as an agent's when its
author is Claude (name "Claude" or the noreply@anthropic.com address) or its message carries a
"Co-Authored-By: Claude" trailer, which every commit an agent makes in this repository carries.
Such a commit fails the check if it:

  1. removes a `draft: true` line anywhere under content/log/ (only the maintainer takes an entry
     out of draft); or
  2. changes a reviewed entry at all: a posture, thread, calibration item, reflexive entry or
     entity that had no `draft: true` before the commit is not edited, re-drafted or removed by an
     agent. An agent proposes such a change in the pull request description instead; the
     maintainer makes it; or
  3. publishes a moment (sets `status: published` under content/moments/), or changes a published
     moment in any way, addenda included. Moments are the maintainer's prose (invariant 7).

This is a tripwire, not a lock: an agent that hid both markers would pass it. It exists so that
the ordinary path (agents draft, the maintainer reviews) is enforced rather than only described.
When the maintainer wants an agent's edit to a reviewed entry, the maintainer commits it.
"""

import re
import subprocess
import sys
import tarfile
import tempfile
from io import BytesIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import moments  # noqa: E402
import trajectory  # noqa: E402

DRAFT_REMOVED = re.compile(r"^-\s*(?:-\s*)?draft:\s*(?:true|yes)\s*$", re.I | re.M)
KINDS = (("postures", "Posture"), ("threads", "Thread"), ("calibration", "Calibration item"),
         ("reflexive", "Reflexive entry"), ("entities", "Entity"))


def git(*args, binary=False):
    out = subprocess.run(["git", *args], check=True, capture_output=True, text=not binary).stdout
    return out


def agent_commit(sha):
    name, email, body = git("show", "-s", "--format=%an%x00%ae%x00%B", sha).split("\x00", 2)
    return (name.strip().lower() == "claude" or email.strip().lower() == "noreply@anthropic.com"
            or re.search(r"(?im)^co-authored-by:\s*claude\b", body) is not None)


def log_at(rev, into):
    """content/log/ and content/moments/ as they stood at `rev`, loaded with their own readers."""
    have = [p for p in ("content/log", "content/moments")
            if subprocess.run(["git", "cat-file", "-e", f"{rev}:{p}"], capture_output=True).returncode == 0]
    if not have:
        return None
    data = git("archive", "--format=tar", rev, "--", *have, binary=True)
    with tarfile.open(fileobj=BytesIO(data)) as tar:
        tar.extractall(into, filter="data")
    out = trajectory.load(into) or {}
    out["moments"] = moments.load(into)
    return out


def reviewed_changes(before, after, sha):
    found = []
    if not before:
        before = {}
    for kind, label in KINDS:
        now = {e.get("id"): e for e in (after or {}).get(kind) or [] if isinstance(e, dict)}
        for e in before.get(kind) or []:
            if not isinstance(e, dict) or e.get("draft"):
                continue
            eid = e.get("id")
            if eid not in now:
                found.append(f"Commit {sha[:10]} (an agent's) removes the reviewed {label.lower()} {eid}.")
            elif now[eid] != e:
                found.append(f"Commit {sha[:10]} (an agent's) changes the reviewed {label.lower()} {eid}. "
                             f"Propose the change in the pull request description; the maintainer makes it.")
    old = {m.get("id"): m for m in before.get("moments") or []}
    for m in (after or {}).get("moments") or []:
        mid, prev = m.get("id"), old.get(m.get("id"))
        if m.get("status") == "published" and (prev is None or prev.get("status") != "published"):
            found.append(f"Commit {sha[:10]} (an agent's) publishes the moment {mid}. Only the maintainer "
                         f"publishes a moment.")
        elif prev is not None and prev.get("status") == "published" and m != prev:
            found.append(f"Commit {sha[:10]} (an agent's) changes the published moment {mid}.")
    now_ids = {m.get("id") for m in (after or {}).get("moments") or []}
    for mid, prev in old.items():
        if prev.get("status") == "published" and mid not in now_ids:
            found.append(f"Commit {sha[:10]} (an agent's) removes the published moment {mid}.")
    return found


def problems(base):
    found = []
    for sha in git("rev-list", "--no-merges", f"{base}..HEAD").split():
        if not agent_commit(sha):
            continue
        diff = git("show", "--format=", "--unified=0", sha, "--", "content/log", "content/moments")
        if not diff.strip():
            continue
        current = None
        for line in diff.splitlines():
            if line.startswith("--- "):
                current = line[6:] if line.startswith("--- a/") else current
                continue
            if line.startswith("+++ "):
                continue
            if DRAFT_REMOVED.match(line):
                found.append(f"Commit {sha[:10]} (an agent's) removes `draft: true` from {current}. Only the "
                             f"maintainer takes an entry out of draft.")
        parent = git("rev-parse", f"{sha}^").strip()
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            found += reviewed_changes(log_at(parent, a), log_at(sha, b), sha)
    return found


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    found = problems(sys.argv[1])
    for p in found:
        print("error:  ", p)
    print("OK — no agent commit takes a log entry out of draft, changes a reviewed one, or publishes or "
          "changes a moment." if not found
          else f"{len(found)} problem(s).")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
