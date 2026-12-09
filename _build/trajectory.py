#!/usr/bin/env python3
"""
The trajectory log (content/log/): loading and the rules that keep it honest.

    postures/ER-NN-*.md     standing positions: one action or arrangement; expire
    threads/TL-NN-*.md      threads: span actions; instances accumulate
    reflexive.md            the reflexive register: belongs to the practice; never closes
    calibration/CAL-NN-*.md calibration items: about the instruments; read at seam reviews
    sources.yml             the source keys entries cite (OZ, GE, …) and their Record rows
    entities.yml            entities in scope for the calibration record (data only for now)
    pipeline.yml            candidates for a future proposal, and their disposition

Rules (PLAN §5.1–5.4). An entry marked `draft: true` was consolidated by an agent and is not yet
the maintainer's; it is checked for shape only. Once the maintainer removes `draft`, the full rules
apply, and the ones that compare against the base branch protect it from then on:

  - postures, reflexive entries and entities may carry `watch`: what could move the entry, in
    either direction (a thread's `next_sensor` and a calibration item's `test` do this for theirs);
  - a posture needs `review_by`; a live posture whose date has passed is suspended (shown, and
    reported here as a warning); moving `review_by` later needs a new `history` entry with a reason;
    any other change to a reviewed posture (its wording, lift and harden, review events, status,
    threads, source, derivation or the text below the frontmatter) needs a new `history` entry;
  - a thread's instances are append-only: an instance may be retracted (with a reason), never
    removed or edited; rewriting the reading adds a `reading_history` entry;
  - a reflexive entry's status is never closed, resolved or discharged; its annotations are
    appended, never edited or removed; a change to its title, status or text adds a line under
    `### History` (a new annotation needs none);
  - a calibration reading, once written, is not edited or removed; a reviewed item states the
    observation that would show it wrong (`test`), and any `sources`, on the item or on a reading,
    are outside urls;
  - a reviewed entity claim cites `evidence` from outside this repository (a GAID or a url);
  - calibration items and entities keep a `history` too: once reviewed, any change to one (a new
    calibration reading aside, which is its own record) needs a new entry, and history is only
    appended to;
  - a reviewed entry is never removed, and never marked draft again. Who may remove `draft` at all
    (the maintainer) is checked from commit authorship by _build/check_draft_authorship.py.

    python3 _build/trajectory.py [--base DIR]    # print problems; DIR is a checkout of the base branch
"""

import datetime as dt
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FM = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?(.*)\Z", re.S)

POSTURE_STATUS = {"live", "lifted", "hardened", "closed"}
THREAD_STATE = {"watching", "accumulating", "candidate", "routed", "dormant", "closed"}
REFLEXIVE_STATUS = {"carried", "open"}
NEVER_CLOSED = re.compile(r"\b(closed|resolved|discharged)\b", re.I)


def _date(v):
    if v is None or isinstance(v, dt.date):
        return v
    try:
        return dt.date.fromisoformat(str(v))
    except ValueError:
        return False


def _yaml(path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ValueError(f"{path} is not valid YAML: {e}") from None


def _entry(path):
    m = FM.match(path.read_text(encoding="utf-8"))
    if not m:
        raise ValueError(f"{path} has no frontmatter (it must start with ---).")
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"The frontmatter of {path} is not valid YAML: {e}") from None
    fm["_body"] = m.group(2).strip()
    fm["_file"] = path.name
    return fm


def load(root=ROOT):
    """Everything in content/log/, as plain data. Raises ValueError on a file that cannot be read."""
    log = Path(root) / "content" / "log"
    if not log.exists():
        return None
    data = {
        "postures": [_entry(p) for p in sorted((log / "postures").glob("*.md"))] if (log / "postures").exists() else [],
        "threads": [_entry(p) for p in sorted((log / "threads").glob("*.md"))] if (log / "threads").exists() else [],
        "calibration": [_entry(p) for p in sorted((log / "calibration").glob("*.md"))] if (log / "calibration").exists() else [],
        "reflexive": load_reflexive(log / "reflexive.md"),
        "sources": (_yaml(log / "sources.yml") if (log / "sources.yml").exists() else None) or [],
        "entities": (_yaml(log / "entities.yml") if (log / "entities.yml").exists() else None) or [],
        "pipeline": (_yaml(log / "pipeline.yml") if (log / "pipeline.yml").exists() else None) or [],
        "record": (_yaml(log / "record.yml") if (log / "record.yml").exists() else None) or [],
    }
    return data


def load_reflexive(path):
    """Sections of reflexive.md: '## RX-NN · title', then key: value lines, then text, then
    '### Annotations', '### History' and '### Watch' lists, in any order."""
    if not path.exists():
        return []
    text = FM.match(path.read_text(encoding="utf-8"))
    text = text.group(2) if text else path.read_text(encoding="utf-8")
    entries = []
    for block in re.split(r"(?m)^## ", text)[1:]:
        head, _, rest = block.partition("\n")
        m = re.match(r"(RX-\d+)\s*·\s*(.+)", head.strip())
        entry = {"id": m.group(1) if m else head.strip(), "title": m.group(2) if m else "", "_head": head.strip()}
        lines = rest.split("\n")
        while lines and re.match(r"^(opened|status|draft):", lines[0]):
            k, _, v = lines.pop(0).partition(":")
            entry[k] = v.strip()
        parts = re.split(r"(?m)^### (Annotations|History|Watch)\s*$", "\n".join(lines))
        entry["_body"] = parts[0].strip()
        found = dict(zip(parts[1::2], parts[2::2]))
        entry["annotations"] = [a.strip() for a in re.findall(r"(?m)^- (.+)$", found.get("Annotations", ""))]
        entry["history"] = [h.strip() for h in re.findall(r"(?m)^- (.+)$", found.get("History", ""))]
        entry["watch"] = [w.strip() for w in re.findall(r"(?m)^- (.+)$", found.get("Watch", ""))]
        entry["draft"] = entry.get("draft", "").lower() in ("true", "yes")
        entries.append(entry)
    return entries


def _watch(where, item, errors):
    """`watch`: what could move the entry, in either direction. A list of plain statements."""
    w = item.get("watch")
    if w is None:
        return
    if not isinstance(w, list) or any(not isinstance(x, str) or not x.strip() for x in w):
        errors.append(f"{where}: `watch` must be a list of statements, one per thing to watch.")


def _yaml_history(where, item, old, errors, exempt=()):
    """`history` for an entry kept as YAML (calibration items, entities): each entry has a `date` and a
    `change`; once reviewed, history is only appended to, and any other change to the entry (but the
    fields in `exempt`) needs a new entry. One entry may cover several changes."""
    for h in item.get("history") or []:
        if not isinstance(h, dict) or _date(h.get("date")) in (None, False) or not h.get("change"):
            errors.append(f"{where}: every history entry needs a `date` and a `change`.")
    if not old or old.get("draft"):
        return
    hist, old_hist = item.get("history") or [], old.get("history") or []
    if hist[:len(old_hist)] != old_hist:
        errors.append(f"{where}: history entries were removed or edited. History is appended, never rewritten.")
    skip = {"history", "_file", *exempt}
    changed = sorted(k for k in set(item) | set(old) if k not in skip and item.get(k) != old.get(k))
    if changed and len(hist) <= len(old_hist):
        shown = ", ".join("the text" if k == "_body" else f"`{k}`" for k in changed)
        errors.append(f"{where}: {shown} changed without a new history entry. A reviewed entry changes in the "
                      f"open: add a `history` entry with the `date` and the `change`.")


RX_HISTORY_LINE = re.compile(r"^\*\*(\d{4}-\d{2}-\d{2})\*\*\s*[—–-]\s*\S")


def _by_id(items):
    return {i.get("id"): i for i in items if isinstance(i, dict)}


def problems(root=ROOT, base_root=None, today=None):
    """Return (errors, warnings) for the log at `root`, compared with `base_root` when given."""
    today = today or dt.date.today()
    errors, warnings = [], []
    try:
        data = load(root)
        base = load(base_root) if base_root else None
    except ValueError as e:
        return [str(e)], []
    if data is None:
        return [], []

    record_ids = {r.get("id") for r in data["record"]}
    keys = {}
    for s in data["sources"]:
        k = s.get("key")
        if k in keys:
            errors.append(f'Source key "{k}" is listed twice in content/log/sources.yml.')
        keys[k] = s
        for rid in s.get("record") or []:
            if rid not in record_ids:
                errors.append(f'Source "{k}" points at Record row "{rid}", which is not in content/log/record.yml.')

    def check_ids(items, prefix, where):
        seen = set()
        for i in items:
            iid = i.get("id")
            if not iid or not re.match(rf"^{prefix}-\d+$", str(iid)):
                errors.append(f'{where}/{i.get("_file", "?")}: id "{iid}" should look like {prefix}-01.')
            elif iid in seen:
                errors.append(f'{where}: id "{iid}" is used twice.')
            elif i.get("_file") and not i["_file"].startswith(f"{iid}-") and i["_file"] != f"{iid}.md":
                errors.append(f'{where}/{i["_file"]}: the file name should start with its id, {iid}.')
            seen.add(iid)
        return seen

    thread_ids = check_ids(data["threads"], "TL", "threads")
    check_ids(data["postures"], "ER", "postures")
    check_ids(data["calibration"], "CAL", "calibration")
    check_ids(data["reflexive"], "RX", "reflexive.md")

    # ---- reviewed entries stay reviewed, and stay
    if base:
        for kind, label in (("postures", "Posture"), ("threads", "Thread"), ("calibration", "Calibration item"),
                            ("reflexive", "Reflexive entry")):
            now = _by_id(data[kind])
            for iid, old in _by_id(base[kind]).items():
                if old.get("draft"):
                    continue
                if iid not in now:
                    if kind != "reflexive":   # the register reports its own removals below
                        errors.append(f"{label} {iid} was removed. A reviewed entry is never removed; mark it "
                                      f"closed, retracted or dormant instead, as its kind allows.")
                elif now[iid].get("draft"):
                    errors.append(f"{label} {iid} was reviewed and has been marked draft again. Only the "
                                  f"maintainer takes an entry out of draft, and a reviewed entry does not go back.")

    # ---- postures
    base_p = _by_id(base["postures"]) if base else {}
    for p in data["postures"]:
        pid, where = p.get("id"), f'Posture {p.get("id")}'
        for k in ("title", "posture", "source", "status", "history"):
            if p.get(k) in (None, "", []):
                errors.append(f"{where} has no `{k}`.")
        if p.get("status") == "suspended":
            errors.append(f"{where}: `suspended` is not set by hand. Leave the status `live`; the site shows "
                          f"it as suspended once `review_by` has passed.")
        elif p.get("status") and p["status"] not in POSTURE_STATUS:
            errors.append(f'{where}: status "{p["status"]}" should be one of {", ".join(sorted(POSTURE_STATUS))}.')
        src = p.get("source") or {}
        if isinstance(src, dict) and src.get("key") not in keys:
            errors.append(f'{where} cites source "{src.get("key")}", which is not in content/log/sources.yml.')
        for t in (p.get("threads") or []):
            if t not in thread_ids:
                errors.append(f"{where} names thread {t}, which does not exist.")
        rb = _date(p.get("review_by"))
        if rb is False:
            errors.append(f'{where}: review_by "{p.get("review_by")}" is not a date (YYYY-MM-DD).')
        elif rb is None and not p.get("draft"):
            errors.append(f"{where} has no `review_by`. A standing position needs a review date, not a feeling.")
        elif rb and rb < today and p.get("status") == "live":
            warnings.append(f"{where} is suspended: its review date {rb} has passed. Review it, or defer the date "
                            f"with a reason in `history`.")
        if not p.get("draft") and not p.get("derivation"):
            warnings.append(f"{where} has no `derivation`.")
        _watch(where, p, errors)
        for h in p.get("history") or []:
            if not isinstance(h, dict) or _date(h.get("date")) in (None, False) or not h.get("change"):
                errors.append(f"{where}: every history entry needs a `date` and a `change`.")
        old = base_p.get(pid)
        if old and not old.get("draft"):
            ob, nb = _date(old.get("review_by")), rb
            if ob and nb and nb > ob:
                new_hist = [h for h in p.get("history") or [] if h not in (old.get("history") or [])]
                if not any(isinstance(h, dict) and h.get("reason") for h in new_hist):
                    errors.append(f"{where}: review_by moved from {ob} to {nb} without a new history entry giving "
                                  f"a `reason`. Deferral is allowed, and it is recorded.")
            if old.get("review_by") and not p.get("review_by"):
                errors.append(f"{where}: review_by was removed.")
            # Any other change to a reviewed position (its wording, lift and harden, review events,
            # status, threads, source, derivation, the text below the frontmatter) is recorded too.
            changed = sorted(k for k in set(p) | set(old)
                             if k != "history" and not k.startswith("_file") and p.get(k) != old.get(k))
            if changed and not [h for h in p.get("history") or [] if h not in (old.get("history") or [])]:
                shown = ", ".join("the text" if k == "_body" else f"`{k}`" for k in changed)
                errors.append(f"{where}: {shown} changed without a new history entry. A reviewed position "
                              f"changes in the open: add a `history` entry with the `date` and the `change`.")
            missing = [h for h in old.get("history") or [] if h not in (p.get("history") or [])]
            if missing:
                errors.append(f"{where}: history entries were removed or edited. History is appended, never rewritten.")

    # ---- threads
    base_t = _by_id(base["threads"]) if base else {}
    for t in data["threads"]:
        tid, where = t.get("id"), f'Thread {t.get("id")}'
        for k in ("title", "state", "instances", "reading_history"):
            if t.get(k) in (None, "", []):
                errors.append(f"{where} has no `{k}`.")
        if t.get("state") and t["state"] not in THREAD_STATE:
            errors.append(f'{where}: state "{t["state"]}" should be one of {", ".join(sorted(THREAD_STATE))}.')
        for n, i in enumerate(t.get("instances") or [], 1):
            if not isinstance(i, dict) or i.get("source") not in keys:
                errors.append(f'{where}, instance {n}: source "{(i or {}).get("source")}" is not in content/log/sources.yml.')
            elif i.get("retracted") and not i.get("retracted_reason"):
                errors.append(f"{where}, instance {n} is retracted without a `retracted_reason`.")
        old = base_t.get(tid)
        if old and not old.get("draft"):
            current = t.get("instances") or []
            for oi in old.get("instances") or []:
                plain = {k: v for k, v in oi.items() if k not in ("retracted", "retracted_reason")}
                match = [c for c in current
                         if {k: v for k, v in c.items() if k not in ("retracted", "retracted_reason")} == plain]
                if not match:
                    errors.append(f"{where}: an instance ({oi.get('source')} {oi.get('entry') or ''}) was removed or "
                                  f"edited. Instances are append-only; mark a mistaken one `retracted: true` with a "
                                  f"`retracted_reason`.")
                elif oi.get("retracted") and not match[0].get("retracted"):
                    errors.append(f"{where}: a retraction ({oi.get('source')} {oi.get('entry') or ''}) was undone.")
            if t.get("_body") != old.get("_body") and len(t.get("reading_history") or []) <= len(old.get("reading_history") or []):
                errors.append(f"{where}: the reading changed without a new `reading_history` entry.")
            if (t.get("reading_history") or [])[:len(old.get("reading_history") or [])] != (old.get("reading_history") or []):
                errors.append(f"{where}: reading_history entries were removed or edited.")

    rx_ids = {r.get("id") for r in data["reflexive"]}
    for item in data["postures"] + data["threads"] + data["calibration"]:
        for ref in item.get("read_with") or []:
            if ref not in rx_ids | thread_ids | {p.get("id") for p in data["postures"]} | {c.get("id") for c in data["calibration"]}:
                errors.append(f'{item.get("id")}: read_with names {ref}, which does not exist.')

    # ---- reflexive register
    base_r = _by_id(base["reflexive"]) if base else {}
    for r in data["reflexive"]:
        where = f'Reflexive entry {r.get("id")}'
        if _date(r.get("opened")) in (None, False):
            errors.append(f"{where} needs an `opened:` date (YYYY-MM-DD).")
        status = r.get("status", "")
        if NEVER_CLOSED.search(status):
            errors.append(f'{where}: status "{status}". A reflexive entry is never closed, resolved or discharged; '
                          f"it is carried and annotated.")
        elif status not in REFLEXIVE_STATUS:
            errors.append(f'{where}: status "{status}" should be one of {", ".join(sorted(REFLEXIVE_STATUS))}.')
        for line in r.get("history") or []:
            if not RX_HISTORY_LINE.match(line):
                errors.append(f'{where}: a history line must open with its date in bold, as '
                              f'"- **2027-01-20** — what changed, and why" (found "{line[:40]}").')
        old = base_r.get(r.get("id"))
        if old and not old.get("draft"):
            if r.get("annotations", [])[:len(old["annotations"])] != old["annotations"]:
                errors.append(f"{where}: annotations were removed or edited. They are appended, never rewritten.")
            hist, old_hist = r.get("history") or [], old.get("history") or []
            if hist[:len(old_hist)] != old_hist:
                errors.append(f"{where}: history lines were removed or edited. History is appended, never rewritten.")
            changed = [label for k, label in (("title", "the title"), ("status", "the status"), ("_body", "the text"),
                                              ("watch", "the watch list")) if (r.get(k) or None) != (old.get(k) or None)]
            if changed and len(hist) <= len(old_hist):
                errors.append(f"{where}: {', '.join(changed)} changed without a new line under `### History`. "
                              f"A new annotation needs none; a change to the entry itself does.")
    if base:
        gone = set(base_r) - {r.get("id") for r in data["reflexive"]}
        for rid in sorted(gone):
            if not base_r[rid].get("draft"):
                errors.append(f"Reflexive entry {rid} was removed. The register only grows.")

    # ---- calibration
    base_c = _by_id(base["calibration"]) if base else {}
    for c in data["calibration"]:
        where = f'Calibration item {c.get("id")}'
        for k in ("title", "opened"):
            if not c.get(k):
                errors.append(f"{where} has no `{k}`.")
        if not c.get("draft") and not c.get("test"):
            errors.append(f"{where} has no `test`: say what observation would show the reading wrong. A "
                          f"calibration item that nothing could contradict calibrates nothing.")
        for src in c.get("sources") or []:
            if not isinstance(src, dict) or not str(src.get("url", "")).startswith("http"):
                errors.append(f"{where}: each entry in `sources` needs a `url` (an outside primary source).")
        for x in c.get("readings") or []:
            for src in (x.get("sources") or []) if isinstance(x, dict) else []:
                if not isinstance(src, dict) or not str(src.get("url", "")).startswith("http"):
                    errors.append(f"{where}: a reading's `sources` need a `url` each (an outside source); the "
                                  f"seam review shows which readings rest on one.")
        old = base_c.get(c.get("id"))
        _yaml_history(where, c, old, errors, exempt=("readings",))   # a new reading is its own record
        if old and not old.get("draft"):
            done = [x for x in old.get("readings") or [] if isinstance(x, dict) and x.get("reading")]
            for x in done:
                if x not in (c.get("readings") or []):
                    errors.append(f"{where}: the reading for {x.get('review')} was edited or removed.")

    # ---- entities and pipeline
    base_e = _by_id(base["entities"]) if base else {}
    seen = set()
    for e in data["entities"]:
        if e.get("id") in seen:
            errors.append(f'Entity "{e.get("id")}" is listed twice.')
        seen.add(e.get("id"))
        _yaml_history(f'Entity "{e.get("id")}"', e, base_e.get(e.get("id")), errors)
        _watch(f'Entity "{e.get("id")}"', e, errors)
        for why in e.get("in_scope_because") or []:
            ev = why.get("evidence") or []
            if not e.get("draft") and not ev:
                errors.append(f'Entity "{e.get("id")}": the claim "{why.get("claim")}" has no `evidence`. A '
                              f"reviewed claim about an entity cites a source outside this repository: a GAID, "
                              f"or a url.")
            for x in ev:
                if not isinstance(x, dict) or not (x.get("gaid") or str(x.get("url", "")).startswith("http")):
                    errors.append(f'Entity "{e.get("id")}": each `evidence` item needs a `gaid` or a `url`.')
            for k in why.get("read_in") or []:
                if k not in keys and k != "reflexive-register":
                    errors.append(f'Entity "{e.get("id")}" is read in "{k}", which is not a source key.')
    for eid, old in base_e.items():
        if not old.get("draft") and eid not in seen:
            errors.append(f'Entity "{eid}" was removed. A reviewed entry is never removed.')
    for c in data["pipeline"]:
        if c.get("thread") and c["thread"] not in thread_ids:
            errors.append(f'Pipeline candidate "{c.get("candidate")}" names thread {c["thread"]}, which does not exist.')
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
