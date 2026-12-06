#!/usr/bin/env python3
"""
What is due, worked out from the files. No network and no judgement.

    python3 _build/sweep.py [--today YYYY-MM-DD]     # prints the sweep as markdown

Run weekly by .github/workflows/sweep.yml, which keeps one tracking issue up to date, and on
demand with `@claude sweep`. Every line comes from a rule written here, so that what counts as
due is decided in code a reader can check, never by an agent at sweep time.

What it reports:
  - review dates: live standing positions whose date has passed (suspended) or falls within
    NEAR days; draft positions with no date yet are counted, not listed;
  - the Record: rows not yet read from the chain; actions still open for voting (listed
    neutrally: a vote is the maintainer's to cast or not, CLAUDE.md invariant 10);
  - the archive: archived rationales not yet locked in site/archive.lock;
  - drafts awaiting review, by kind;
  - entity claims without outside evidence;
  - calibration items not yet read.
"""

import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_build"))
import record_sync  # noqa: E402
import trajectory  # noqa: E402

NEAR = 21   # days ahead that a review date counts as near


def _d(v):
    d = trajectory._date(v)
    return d if isinstance(d, dt.date) else None


def compute(data, rows, archived, locked, today):
    """Return [(heading, [lines])] for the sections that have something in them, in a fixed order."""
    out = []
    data = data or {k: [] for k in ("postures", "threads", "reflexive", "calibration", "entities", "pipeline",
                                    "sources")}

    # ---- review dates
    lines = []
    for p in sorted(data["postures"], key=lambda p: (_d(p.get("review_by")) or dt.date.max, p.get("id", ""))):
        rb = _d(p.get("review_by"))
        if p.get("status") != "live" or not rb:
            continue
        label = f'{p["id"]} · {p.get("title", "")}'
        if rb < today:
            lines.append(f"{label}: review date {rb} has passed ({(today - rb).days} days); shown as suspended. "
                         f"Review it, or defer the date with a reason in `history`.")
        elif (rb - today).days <= NEAR:
            lines.append(f"{label}: review date {rb}, in {(rb - today).days} days.")
    undated = [p["id"] for p in data["postures"] if p.get("draft") and not _d(p.get("review_by"))]
    if undated:
        lines.append(f"{len(undated)} draft positions have no review date yet ({', '.join(undated)}); "
                     f"each needs one when you review it.")
    if lines:
        out.append(("Review dates", lines))

    # ---- the Record
    lines = []
    named = {rid: src.get("title") for src in data.get("sources") or [] for rid in src.get("record") or []}

    def name(r):
        return r.get("title") or named.get(r["id"]) or r.get("action") or "untitled"

    for r in rows:
        if not r.get("act") and not r.get("token") and not r.get("checked"):
            lines.append(f'`{r["id"]}` ({name(r)}) has not been read from '
                         f"the chain yet. The next Record sync reads it.")
    open_rows = [r for r in rows if r.get("outcome") == "live"]
    for r in sorted(open_rows, key=lambda r: str(r.get("proposed") or "")):
        cast = f'vote recorded: {r["token"]}' if r.get("token") else "no vote recorded"
        lines.append(f'Open for voting: {name(r)} (proposed {r.get("proposed") or "?"}; '
                     f"{cast}).")
    for name in sorted(set(archived) - set(locked)):
        lines.append(f"Archived rationale `{name}` is not yet locked in `site/archive.lock`. Lock it once it is "
                     f"final (the validator prints the line to add).")
    if lines:
        out.append(("The Record and the archive", lines))

    # ---- drafts awaiting review
    kinds = (("postures", "standing positions"), ("threads", "threads"), ("reflexive", "reflexive entries"),
             ("calibration", "calibration items"), ("entities", "entities"), ("pipeline", "pipeline candidates"))
    lines = []
    for key, label in kinds:
        items = [x for x in data.get(key) or [] if isinstance(x, dict)]
        drafts = [x for x in items if x.get("draft")]
        if drafts:
            lines.append(f"{label}: {len(drafts)} of {len(items)} in draft")
    if lines:
        out.append(("Drafts awaiting your review", lines))

    # ---- evidence
    lines = []
    for e in data.get("entities") or []:
        for why in e.get("in_scope_because") or []:
            if not why.get("evidence"):
                lines.append(f'{e.get("name", e.get("id"))}: "{why.get("claim")}" has no outside evidence yet; it '
                             f"cannot leave draft without one.")
    if lines:
        out.append(("Entity claims without evidence", lines))

    # ---- calibration
    unread = [c["id"] for c in data.get("calibration") or [] if not (c.get("readings") or [])]
    if unread:
        out.append(("Calibration", [f"{len(unread)} items not yet read ({', '.join(unread)}). They are read at a "
                                    f"seam review; none is scheduled yet (seam reviews arrive with Moments)."]))
    return out


def render(sections, today):
    head = (f"**Sweep for {today}.** Worked out by `_build/sweep.py` from the repository's files: every line "
            f"comes from a rule in that script, not from an agent's judgement.")
    if not sections:
        return head + "\n\nNothing is due.\n"
    body = "\n\n".join(f"### {h}\n\n" + "\n".join(f"- {x}" for x in lines) for h, lines in sections)
    return f"{head}\n\n{body}\n"


def main():
    today = dt.date.today()
    if "--today" in sys.argv:
        today = dt.date.fromisoformat(sys.argv[sys.argv.index("--today") + 1])
    data = trajectory.load(ROOT)
    rows = record_sync.load_record()
    archive = ROOT / "content" / "archive" / "rationales"
    archived = [p.name for p in archive.iterdir() if (p / "rationale.md").exists()] if archive.exists() else []
    lock = ROOT / "site" / "archive.lock"
    locked = [ln.split()[0] for ln in lock.read_text(encoding="utf-8").splitlines()
              if ln.strip() and not ln.startswith("#")] if lock.exists() else []
    print(render(compute(data, rows, archived, locked, today), today), end="")


if __name__ == "__main__":
    main()
