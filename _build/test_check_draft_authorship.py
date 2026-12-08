#!/usr/bin/env python3
"""Checks _build/check_draft_authorship.py in scratch git repositories. No network.

    python3 _build/test_check_draft_authorship.py
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "check_draft_authorship.py"
AGENT = ["-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com"]
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"

REVIEWED = "---\nid: TL-01\nkind: thread\ntitle: T\nstate: accumulating\n---\n\nReading.\n"
DRAFTED = "---\nid: TL-01\nkind: thread\ndraft: true\ntitle: T\nstate: accumulating\n---\n\nReading.\n"


def git(repo, *args):
    subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True)


def scenario(start, change, author=(), message="change"):
    """A repo whose base has TL-01 as `start`; one commit applies `change`. Returns the check's code."""
    with tempfile.TemporaryDirectory() as repo:
        git(repo, "init", "-q")
        git(repo, "config", "user.name", "styg")
        git(repo, "config", "user.email", "styg@example")
        threads = Path(repo, "content/log/threads")
        threads.mkdir(parents=True)
        Path(threads, "TL-01-t.md").write_text(start)
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "base")
        git(repo, "branch", "base")
        change(Path(repo))
        git(repo, "add", "-A")
        git(repo, *author, "commit", "-qm", message)
        r = subprocess.run([sys.executable, str(SCRIPT), "base"], cwd=repo, capture_output=True, text=True,
                           env={**os.environ})
        return r.returncode, r.stdout


MOMENT = ("---\nid: M-2027-02-01-a\nkind: moment\ntype: note\ntitle: A\ndate: 2027-02-01\n"
          "status: {status}\n---\n\nThe body.\n")


def with_moment(status):
    """A starting TL-01 (reviewed) plus a moment with the given status, in the base commit."""
    def setup(repo):
        d = repo / "content/moments"
        d.mkdir(parents=True, exist_ok=True)
        (d / "2027-02-01-a.md").write_text(MOMENT.format(status=status))
    return setup


def moment_scenario(start_status, change, author=()):
    with tempfile.TemporaryDirectory() as repo:
        git(repo, "init", "-q")
        git(repo, "config", "user.name", "styg")
        git(repo, "config", "user.email", "styg@example")
        Path(repo, "content/log/threads").mkdir(parents=True)
        Path(repo, "content/log/threads/TL-01-t.md").write_text(REVIEWED)
        if start_status:
            with_moment(start_status)(Path(repo))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "base")
        git(repo, "branch", "base")
        change(Path(repo))
        git(repo, "add", "-A")
        git(repo, *author, "commit", "-qm", "change")
        r = subprocess.run([sys.executable, str(SCRIPT), "base"], cwd=repo, capture_output=True, text=True)
        return r.returncode, r.stdout


def edit_body(repo):
    p = repo / "content/log/threads/TL-01-t.md"
    p.write_text(p.read_text().replace("Reading.", "Reading, edited."))


def undraft(repo):
    (repo / "content/log/threads/TL-01-t.md").write_text(REVIEWED)


def add_entry(repo):
    (repo / "content/log/threads/TL-02-n.md").write_text(DRAFTED.replace("TL-01", "TL-02"))


def remove(repo):
    (repo / "content/log/threads/TL-01-t.md").unlink()


def main():
    # 1. removing draft
    assert scenario(DRAFTED, undraft, AGENT)[0] == 1
    assert scenario(DRAFTED, undraft, message="review" + TRAILER)[0] == 1
    assert scenario(DRAFTED, undraft)[0] == 0                       # the maintainer

    # 2. reviewed entries: an agent may not edit or remove them
    code, out = scenario(REVIEWED, edit_body, AGENT)
    assert code == 1 and "changes the reviewed thread TL-01" in out, out
    assert "removes the reviewed thread TL-01" in scenario(REVIEWED, remove, AGENT)[1]
    assert scenario(REVIEWED, edit_body)[0] == 0                    # the maintainer may

    # drafts and new entries stay open to agents
    assert scenario(DRAFTED, edit_body, AGENT)[0] == 0
    assert scenario(REVIEWED, add_entry, AGENT)[0] == 0
    # 3. moments: an agent may draft one, never publish or change a published one
    publish = with_moment("published")
    assert moment_scenario(None, with_moment("draft"), AGENT)[0] == 0
    code, out = moment_scenario("draft", publish, AGENT)
    assert code == 1 and "publishes the moment M-2027-02-01-a" in out, out
    assert moment_scenario(None, publish, AGENT)[0] == 1           # created already published

    def publish_with_lock(repo):                                    # and with its lock line, in one commit
        publish(repo)
        (repo / "site").mkdir(exist_ok=True)
        (repo / "site/moments.lock").write_text("M-2027-02-01-a sha256:abc\n")
    code, out = moment_scenario(None, publish_with_lock, AGENT)
    assert code == 1 and "publishes the moment M-2027-02-01-a" in out, out
    assert moment_scenario("draft", publish)[0] == 0               # the maintainer publishes

    def addendum(repo):
        p = repo / "content/moments/2027-02-01-a.md"
        p.write_text(p.read_text() + "\n## Addendum — 2027-03-01\n\nA correction.\n")
    code, out = moment_scenario("published", addendum, AGENT)
    assert code == 1 and "changes the published moment" in out, out
    assert moment_scenario("published", addendum)[0] == 0

    def drop(repo):
        (repo / "content/moments/2027-02-01-a.md").unlink()
    assert "removes the published moment" in moment_scenario("published", drop, AGENT)[1]
    print("draft authorship: OK")


if __name__ == "__main__":
    main()
