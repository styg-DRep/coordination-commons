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
  - the Record: rows not yet read from the chain, and an open Record-sync pull request;
  - the archive: archived rationales not yet locked in site/archive.lock;
  - drafts awaiting review, by kind;
  - entity claims without outside evidence;
  - seam reviews: a draft review whose date is near or has passed, and the next review named by
    the latest published one, once it is near or has passed;
  - calibration items not yet read, and the seam review that will read them.

Then, after the due list and apart from it, **for information**: the actions in the Record that
were still open at its last change. They are not due: a vote is the maintainer's to cast or not
(CLAUDE.md invariant 10), so they never sit among what is due, and the weekly comparison in
sweep.yml ignores them, so a new action does not raise a "what is due changed" notification.
"Open" means only that the last Record sync found the action neither ratified, enacted, expired
nor dropped; the list says as of when, and links CIP-1694 for the lifecycle.
"""

import datetime as dt
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_build"))
import moments as moments_mod  # noqa: E402
import record_sync  # noqa: E402
import trajectory  # noqa: E402

NEAR = 21   # days ahead that a review date counts as near
INFO = "### For information (not due)"   # sweep.yml compares only what comes before this heading
CIP1694 = "https://cips.cardano.org/cip/CIP-1694"


def _d(v):
    d = trajectory._date(v)
    return d if isinstance(d, dt.date) else None


def seam(moments, today):
    """(lines, next) for seam reviews: what is due, and the review the calibration items wait for."""
    srs = [m for m in moments or [] if m.get("type") == "seam-review"]
    lines, upcoming = [], None
    drafts = sorted((m for m in srs if m.get("status") != "published" and _d(m.get("date"))),
                    key=lambda m: _d(m["date"]))
    for m in drafts:
        d = _d(m["date"])
        upcoming = upcoming or (m["id"], d)
        if d < today:
            lines.append(f'{m["id"]} ({m.get("title", "")}) is dated {d}, which has passed ({(today - d).days} days), '
                         f"and is not published.")
        elif (d - today).days <= NEAR:
            lines.append(f'{m["id"]} ({m.get("title", "")}) is dated {d}, in {(d - today).days} days. Its '
                         f"calibration items and counts are ready to read; the body is yours.")
    pub = sorted((m for m in srs if m.get("status") == "published" and _d(m.get("date"))), key=lambda m: _d(m["date"]))
    if pub:
        last, nr = pub[-1], _d(pub[-1].get("next_review"))
        if nr and not any(_d(m["date"]) and _d(m["date"]) > _d(last["date"]) for m in srs if m is not last):
            if nr < today:
                lines.append(f'The next seam review, named by {last["id"]} for {nr}, has passed ({(today - nr).days} '
                             f"days) and none is drafted.")
            elif (nr - today).days <= NEAR:
                lines.append(f'The next seam review, named by {last["id"]} for {nr}, is in {(nr - today).days} days '
                             f"and none is drafted.")
            upcoming = upcoming or (None, nr)
    return lines, upcoming


def compute(data, rows, archived, locked, today, record_sync_pr=None, moments=()):
    """Return [(heading, [lines])] for the due sections that have something in them, in a fixed order."""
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
            lines.append(f"{label}: review date {rb} has passed ({(today - rb).days} days); the Log marks it "
                         f"suspended (the site's rule for a passed date). Review it, or defer the date with a "
                         f"reason in `history`.")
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
    if record_sync_pr:
        lines.append(f"The Record sync has a pull request open: {record_sync_pr}")
    for slug in sorted(set(archived) - set(locked)):
        lines.append(f"Archived rationale `{slug}` is not yet locked in `site/archive.lock`. Lock it once it is "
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

    # ---- seam reviews and calibration
    lines, upcoming = seam(moments, today)
    unread = [c["id"] for c in data.get("calibration") or [] if not (c.get("readings") or [])]
    if unread:
        when = (f"the next seam review ({upcoming[0] + ', ' if upcoming[0] else ''}{upcoming[1]})" if upcoming
                else "a seam review; none has a date yet")
        lines.append(f"{len(unread)} calibration items not yet read ({', '.join(unread)}). They are read at {when}.")
    if lines:
        out.append(("Seam review and calibration", lines))
    return out


def information(data, rows, record_asof):
    """Actions open at the Record's last change: listed for information, never as due."""
    named = {rid: src.get("title") for src in (data or {}).get("sources") or [] for rid in src.get("record") or []}
    open_rows = sorted((r for r in rows if r.get("outcome") == "live"), key=lambda r: str(r.get("proposed") or ""))
    if not open_rows:
        return []
    when = f"at the Record's last change ({record_asof})" if record_asof else "at the Record's last change"
    lines = [f"Actions still open {when}: the sync had found each one not yet ratified, enacted, expired or "
             f"dropped ([lifecycle: CIP-1694]({CIP1694})). A sync that finds nothing new leaves no change, so "
             f"the Record may be more current than that date; the chain may also have moved since."]
    for r in open_rows:
        title = r.get("title") or named.get(r["id"]) or r.get("action") or "untitled"
        vote = f'vote on chain: {r["token"]}' if r.get("token") else "no vote on chain"
        lines.append(f'{title} (proposed {r.get("proposed") or "?"}; {vote})')
    return lines


def render(sections, today, info=()):
    head = (f"**Sweep for {today}.** Worked out by `_build/sweep.py` from the repository's files: every line "
            f"comes from a rule in that script, not from an agent's judgement.")
    body = ("\n\n".join(f"### {h}\n\n" + "\n".join(f"- {x}" for x in lines) for h, lines in sections)
            if sections else "Nothing is due.")
    tail = ""
    if info:
        tail = f"\n\n{INFO}\n\n{info[0]}\n\n" + "\n".join(f"- {x}" for x in info[1:])
    return f"{head}\n\n{body}{tail}\n"


def main():
    today = dt.date.today()
    if "--today" in sys.argv:
        today = dt.date.fromisoformat(sys.argv[sys.argv.index("--today") + 1])
    pr = sys.argv[sys.argv.index("--record-sync-pr") + 1] if "--record-sync-pr" in sys.argv else None
    try:
        asof = subprocess.run(["git", "log", "-1", "--format=%cs", "--", "content/log/record.yml"], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        asof = None
    data = trajectory.load(ROOT)
    rows = record_sync.load_record()
    archive = ROOT / "content" / "archive" / "rationales"
    archived = [p.name for p in archive.iterdir() if (p / "rationale.md").exists()] if archive.exists() else []
    lock = ROOT / "site" / "archive.lock"
    locked = [ln.split()[0] for ln in lock.read_text(encoding="utf-8").splitlines()
              if ln.strip() and not ln.startswith("#")] if lock.exists() else []
    ms = moments_mod.load(ROOT)
    print(render(compute(data, rows, archived, locked, today, pr or None, ms), today, information(data, rows, asof)),
          end="")


if __name__ == "__main__":
    main()
