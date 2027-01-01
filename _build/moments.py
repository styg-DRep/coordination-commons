#!/usr/bin/env python3
"""
Moments (content/moments/): dated pieces, frozen once published. Data and rules; the pages are
built by commons/ (Phase 4b).

    python3 _build/moments.py                  # check the moments; prints errors and warnings
    python3 _build/moments.py --base <dir>     # also compare with the base branch's checkout

A moment is one markdown file, `content/moments/<date>-<slug>.md`, whose frontmatter says what it
is (docs/restructure/templates/moment.md and seam-review.md). Its body is the maintainer's prose,
never an agent's (CLAUDE.md invariant 7). The rules (PLAN §5.4, §6):

  - every moment has an `id`, a `type` (essay, seam-review, retrospective, note), a `title`, a
    `date` and a `status` (draft or published); ids are unique;
  - `about` entries name what the moment is about, each with a `rel` and a `ref` that resolves:
    `log/<ID>`, `archive/<slug>`, `corpus/<section>/<slug>`, `record/<row id>`, or a moment id;
  - `{{ recall <moment id> #<section> }}` pulls an earlier moment's section forward: the moment and
    the section must exist, and a published moment recalls only published moments;
  - **frozen on publish**: a published moment's body (everything before its first
    `## Addendum — YYYY-MM-DD` heading) must match its line in site/moments.lock; addenda come
    after the body, dated, in order; compared with the base branch, a lock line is never changed or
    removed (so a body cannot be edited by re-hashing it in the same commit, whoever commits), a
    published moment is never removed or returned to draft, and its addenda are only ever added to;
  - a published moment's frontmatter (its period, next review, `about` and the rest) changes only
    in a change that also adds an addendum saying what changed and why, and its `type` never
    changes; comments in the frontmatter are not compared;
  - a published seam review names `next_review`, a date after its own, and the calibration items
    it read exist; a calibration reading's `review` names an existing seam review.
"""

import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_build"))
from commons.markdown_doc import anchor_headings, render_markdown  # noqa: E402

TYPES = ("essay", "seam-review", "retrospective", "note")
STATUS = ("draft", "published")
RECALL_RE = re.compile(r"\{\{\s*recall\s+(?P<id>[A-Z]{1,3}-[\w-]+)\s*(?:#(?P<anchor>[\w-]+))?\s*\}\}")
ADDENDUM_RE = re.compile(r"(?m)^##\s+Addendum\b(?P<rest>.*)$")
ADDENDUM_HEAD = re.compile(r"^\s*[—–-]\s*(\d{4}-\d{2}-\d{2})\s*$")
FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.S)
LOCK = "site/moments.lock"


def _date(v):
    if isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v))
    except (TypeError, ValueError):
        return None


def split(text):
    """(frontmatter dict, body, [addenda]) — body is everything before the first Addendum heading."""
    text = text.replace("\r\n", "\n")
    m = FM_RE.match(text)
    fm = (yaml.safe_load(m.group(1)) or {}) if m else {}
    rest = text[m.end():] if m else text
    parts = ADDENDUM_RE.split(rest)          # [body, heading-rest, text, heading-rest, text, ...]
    addenda = [{"heading": h, "text": t.strip()} for h, t in zip(parts[1::2], parts[2::2])]
    return fm, parts[0], addenda


def digest(body):
    return "sha256:" + hashlib.sha256(body.strip().encode("utf-8")).hexdigest()


def load(root=ROOT):
    d = Path(root) / "content" / "moments"
    out = []
    if not d.exists():
        return out
    for p in sorted(d.glob("*.md")):
        fm, body, addenda = split(p.read_text(encoding="utf-8"))
        fm = dict(fm or {})
        fm.update(_file=p.name, _body=body, _addenda=addenda, _digest=digest(body))
        out.append(fm)
    return out


def frontmatter(m):
    """A moment's frontmatter as written, without the fields load() adds."""
    return {k: v for k, v in m.items() if not k.startswith("_")}


def published(root=ROOT):
    return [m for m in load(root) if m.get("status") == "published"]


def sections(body):
    """{anchor: first paragraph html} for the h2/h3 sections of a body, recall directives removed."""
    html, toc = anchor_headings(render_markdown(RECALL_RE.sub("", body)))
    out = {}
    for _, hid, _label in toc:
        m = re.search(rf'<h[23] id="{re.escape(hid)}"[^>]*>.*?</h[23]>\s*(<p>.*?</p>)?', html, re.S)
        out[hid] = m.group(1) if m and m.group(1) else ""
    return out


def recalls(m):
    return [(x.group("id"), x.group("anchor")) for x in RECALL_RE.finditer(m.get("_body", ""))]


def read_lock(root):
    p = Path(root) / LOCK
    if not p.exists():
        return {}
    return dict(ln.split(None, 1) for ln in p.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.startswith("#"))


def _refs_exist(root):
    """What an `about` ref may point at, by prefix."""
    root = Path(root)
    import trajectory
    log = trajectory.load(root) or {}
    ids = {e.get("id") for k in ("postures", "threads", "calibration", "reflexive") for e in log.get(k) or []}
    rec = root / "content" / "log" / "record.yml"
    rows = {r["id"] for r in (yaml.safe_load(rec.read_text(encoding="utf-8")) or []) if isinstance(r, dict)} \
        if rec.exists() else set()
    archive = {p.name for p in (root / "content" / "archive" / "rationales").glob("*") if p.is_dir()}
    corpus = {f"{p.parent.name}/{p.stem}" for p in (root / "content" / "corpus").glob("*/*.md")}
    return {"log": ids, "record": rows, "archive": archive, "corpus": corpus}, log


def problems(root=ROOT, base_root=None):
    errors, warnings = [], []
    ms = load(root)
    by_id = {}
    for m in ms:
        where = f'Moment {m.get("id") or m["_file"]}'
        for k in ("id", "type", "title", "date", "status"):
            if not m.get(k):
                errors.append(f"{where} has no `{k}`.")
        if m.get("kind", "moment") != "moment":
            errors.append(f"{where}: `kind` must be moment.")
        if m.get("type") and m["type"] not in TYPES:
            errors.append(f'{where}: type "{m["type"]}" is not one of {", ".join(TYPES)}.')
        if m.get("status") and m["status"] not in STATUS:
            errors.append(f'{where}: status "{m["status"]}" is not draft or published.')
        if m.get("date") and not _date(m["date"]):
            errors.append(f'{where}: date "{m["date"]}" is not a date (YYYY-MM-DD).')
        if m.get("id") in by_id:
            errors.append(f'Two moments have the id {m["id"]} ({by_id[m["id"]]["_file"]} and {m["_file"]}).')
        by_id.setdefault(m.get("id"), m)

    known, log = _refs_exist(root)
    for m in ms:
        where = f'Moment {m.get("id")}'
        for a in m.get("about") or []:
            if not isinstance(a, dict) or not a.get("rel") or not a.get("ref"):
                errors.append(f"{where}: each `about` entry needs a `rel` and a `ref`.")
                continue
            ref = str(a["ref"])
            kind, _, rest = ref.partition("/")
            if ref in by_id:
                continue
            if kind in known and rest in known[kind]:
                continue
            errors.append(f'{where}: `about` names "{ref}", which does not exist. Use log/<ID>, '
                          f"archive/<slug>, corpus/<section>/<slug>, record/<row id>, or a moment id.")

        for rid, anchor in recalls(m):
            target = by_id.get(rid)
            if not target:
                errors.append(f"{where} recalls {rid}, which is not a moment.")
                continue
            if rid == m.get("id"):
                errors.append(f"{where} recalls itself.")
                continue
            if m.get("status") == "published" and target.get("status") != "published":
                errors.append(f"{where} is published but recalls {rid}, which is still a draft. A published "
                              f"moment recalls only published moments.")
            if anchor and anchor not in sections(target["_body"]):
                errors.append(f"{where} recalls {rid} #{anchor}, but {rid} has no section with that anchor.")
            if _date(target.get("date")) and _date(m.get("date")) and _date(target["date"]) > _date(m["date"]):
                warnings.append(f"{where} recalls {rid}, which is dated after it.")

        heads = [a["heading"] for a in m["_addenda"]]
        dates = []
        for h in heads:
            hm = ADDENDUM_HEAD.match(h)
            if not hm or not _date(hm.group(1)):
                errors.append(f'{where}: an addendum heading must read "## Addendum — YYYY-MM-DD" (found '
                              f'"## Addendum{h}").')
            else:
                dates.append(_date(hm.group(1)))
        if dates != sorted(dates):
            errors.append(f"{where}: addenda must be in date order.")

        if m.get("type") == "seam-review":
            nr = _date(m.get("next_review"))
            if m.get("status") == "published":
                if not nr:
                    errors.append(f"{where} is a published seam review with no `next_review`. A seam review "
                                  f"names the date of the next one.")
                elif _date(m.get("date")) and nr <= _date(m["date"]):
                    errors.append(f"{where}: `next_review` ({nr}) must come after the review's own date.")
            for cid in m.get("calibration_read") or []:
                if cid not in known["log"] or not str(cid).startswith("CAL-"):
                    errors.append(f"{where}: `calibration_read` names {cid}, which is not a calibration item.")

    seam_ids = {m.get("id") for m in ms if m.get("type") == "seam-review"}
    for c in log.get("calibration") or []:
        for r in c.get("readings") or []:
            if isinstance(r, dict) and r.get("review") and r["review"] not in seam_ids:
                errors.append(f'{c.get("id")}: a reading names the seam review {r["review"]}, which is not a '
                              f"seam-review moment.")

    # frozen on publish
    lock = read_lock(root)
    for m in ms:
        if m.get("status") != "published":
            continue
        mid = m.get("id")
        if mid not in lock:
            errors.append(f"Moment {mid} is published but not in {LOCK}. Publishing freezes the body: add "
                          f"this line: {mid} {m['_digest']}")
        elif lock[mid].strip() != m["_digest"]:
            errors.append(f"Moment {mid} has changed since it was published. A published moment is not "
                          f'edited: put a correction under a "## Addendum — YYYY-MM-DD" heading at the end.')

    if base_root:
        base_lock = read_lock(base_root)
        for mid, line in base_lock.items():
            if mid not in lock:
                errors.append(f"{LOCK}: the line for {mid} was removed. Lines in the lock are never removed.")
            elif lock[mid].strip() != line.strip():
                errors.append(f"{LOCK}: the line for {mid} was changed. A published moment's hash is set once, "
                              f"so its body cannot be edited by changing the lock in the same commit.")
        base = {m.get("id"): m for m in load(base_root)}
        now = {m.get("id"): m for m in ms}
        for mid, old in base.items():
            if old.get("status") != "published":
                continue
            if mid not in now:
                errors.append(f"Moment {mid} was published and has been removed. A published moment stays.")
                continue
            new = now[mid]
            if new.get("status") != "published":
                errors.append(f"Moment {mid} was published and has been returned to draft.")
            old_a = [(a["heading"], a["text"]) for a in old["_addenda"]]
            new_a = [(a["heading"], a["text"]) for a in new["_addenda"]]
            if new_a[:len(old_a)] != old_a:
                errors.append(f"Moment {mid}: an addendum was edited or removed. Addenda are only added to.")
            old_fm, new_fm = frontmatter(old), frontmatter(new)
            if old_fm.get("type") != new_fm.get("type"):
                errors.append(f"Moment {mid} was published as a {old_fm.get('type')}; its `type` does not change.")
            changed = sorted(k for k in set(old_fm) | set(new_fm)
                             if k not in ("type", "status") and old_fm.get(k) != new_fm.get(k))
            if changed and len(new_a) <= len(old_a):
                names = ", ".join(f"`{k}`" for k in changed)
                errors.append(f"Moment {mid} is published and its {names} changed with no new addendum. A "
                              f'published moment\'s frontmatter changes only with an addendum, under a "## '
                              f'Addendum — YYYY-MM-DD" heading at the end, saying what changed and why.')
    return errors, warnings


def main():
    base = Path(sys.argv[sys.argv.index("--base") + 1]) if "--base" in sys.argv else None
    errors, warnings = problems(ROOT, base)
    for w in warnings:
        print("warning:", w)
    for e in errors:
        print("error:  ", e)
    print(f"{len(errors)} error(s), {len(warnings)} warning(s).")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
