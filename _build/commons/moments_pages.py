"""The Moments section: an index and one page per *published* moment (moments/<id>/). Drafts are
never built (decided 7 December 2026). Data and rules are in _build/moments.py.

Also gathers, for every other builder, which published moments discuss a page ("Discussed in")
and which recall a moment ("Recalled by"), so those lists are generated beside the pages and no
earlier body is ever touched.
"""

import datetime as dt
import re
import sys

import yaml

from .config import MANIFEST_BY_SLUG, ROOT, SITE
from .markdown_doc import anchor_headings, render_markdown
from .render import esc, page, render, write

sys.path.insert(0, str(ROOT / "_build"))
import moments as M  # noqa: E402
import record_sync  # noqa: E402
import trajectory  # noqa: E402

TYPE_LABEL = {"essay": "Essay", "seam-review": "Seam review", "retrospective": "Retrospective", "note": "Note"}


def moment_path(mid):
    return f"moments/{mid.lower()}/"


_INDEX = None


def index():
    """Published moments, and who discusses or recalls what. Computed once per build."""
    global _INDEX
    if _INDEX is None:
        pub = sorted(M.published(ROOT), key=lambda m: (str(m.get("date")), m.get("id")))
        rows = record_sync.load_record()
        by_rationale = {}
        for r in rows:
            if r.get("rationale"):
                by_rationale.setdefault(r["rationale"], r["id"])
        discussed, recalled = {}, {}
        for m in pub:
            card = {"id": m["id"], "title": m.get("title", ""), "date": str(m.get("date")),
                    "type": TYPE_LABEL.get(m.get("type"), m.get("type")), "path": moment_path(m["id"])}
            for a in m.get("about") or []:
                ref = str(a.get("ref"))
                keys = {ref}
                kind, _, rest = ref.partition("/")
                if kind == "archive" and rest in by_rationale:
                    keys.add(f"record/{by_rationale[rest]}")
                for k in keys:
                    lst = discussed.setdefault(k, [])
                    if card not in lst:
                        lst.append(card)
            for rid, _anchor in M.recalls(m):
                lst = recalled.setdefault(rid, [])
                if card not in lst:
                    lst.append(card)
        _INDEX = {"published": pub, "by_id": {m["id"]: m for m in pub}, "discussed": discussed,
                  "recalled": recalled, "rows": rows, "by_rationale": by_rationale}
    return _INDEX


def discussed_in(key, r):
    """[{title, date, type, url}] of published moments whose `about` names `key` (e.g. log/ER-01)."""
    return [dict(c, url=r + c["path"]) for c in index()["discussed"].get(key, [])]


def _first_paragraph(html):
    m = re.search(r"<p>.*?</p>", html, re.S)
    return m.group(0) if m else ""


def render_body(m, r):
    """The body as HTML, each recall directive replaced by a dated quotation of the earlier moment."""
    found = []

    def hold(match):
        found.append((match.group("id"), match.group("anchor")))
        return f"\n\nRECALLHOLD{len(found) - 1}X\n\n"

    text = M.RECALL_RE.sub(hold, m["_body"])
    html, toc = anchor_headings(render_markdown(text))
    by_id = index()["by_id"]
    for i, (rid, anchor) in enumerate(found):
        target = by_id[rid]               # moments.py guarantees a published moment recalls only published ones
        if anchor:
            para = M.sections(target["_body"]).get(anchor, "")
        else:
            para = _first_paragraph(render_markdown(M.RECALL_RE.sub("", target["_body"])))
        block = render("recall.html", r=r, quote=para, id=rid, title=target.get("title", ""),
                       date=str(target.get("date")), url=f"{r}{moment_path(rid)}" + (f"#{anchor}" if anchor else ""),
                       type=TYPE_LABEL.get(target.get("type"), ""))
        html = html.replace(f"<p>RECALLHOLD{i}X</p>", block)
    return html, toc


def _about(m, r):
    """The `about` list as (rel, label, url or None), labels escaped."""
    import commons.log as L   # entry_path; imported here to avoid a cycle at load time
    data = trajectory.load(ROOT) or {}
    entries = {e["id"]: e for k in ("postures", "threads", "calibration", "reflexive") for e in data.get(k) or []}
    rows = {row["id"]: row for row in index()["rows"]}
    all_ids = {x.get("id") for x in M.load(ROOT)}
    out = []
    for a in m.get("about") or []:
        ref = str(a.get("ref"))
        kind, _, rest = ref.partition("/")
        if ref in all_ids:
            t = index()["by_id"].get(ref)
            out.append((a["rel"], esc(f'{ref} · {t.get("title", "")}' if t else ref),
                        f"{r}{moment_path(ref)}" if t else None))
        elif kind == "log":
            e = entries.get(rest, {})
            out.append((a["rel"], esc(f'{rest} · {e.get("title", "")}'), f"{r}{L.entry_path(rest)}"))
        elif kind == "corpus":
            n = MANIFEST_BY_SLUG.get(rest)
            out.append((a["rel"], esc(n.get("title") or rest) if n else esc(rest), f"{r}{rest}/" if n else None))
        elif kind == "record":
            row = rows.get(rest, {})
            out.append((a["rel"], esc(row.get("title") or rest), f"{r}record/#{rest}"))
        elif kind == "archive":
            rid = index()["by_rationale"].get(rest)
            out.append((a["rel"], esc(f"Rationale: {rest}"), f"{r}record/#{rid}" if rid else None))
    return out


def _period_counts(m):
    """For a seam review: what the Record and the log show for its period."""
    p = m.get("period") or {}
    start, end = M._date(p.get("from")), M._date(p.get("to")) or M._date(m.get("date"))

    def inside(d):
        d = M._date(d)
        return bool(d) and (start is None or d >= start) and (end is None or d <= end)

    rows = [r for r in index()["rows"] if inside(r.get("date"))]
    votes = [r for r in rows if r.get("token")]
    tokens = {t: sum(1 for r in votes if r["token"] == t) for t in ("YES", "NO", "ABSTAIN")}
    data = trajectory.load(ROOT) or {}
    lapsed = [p_ for p_ in data.get("postures") or []
              if p_.get("status") == "live" and inside(p_.get("review_by"))]
    sources = {s["key"]: s for s in data.get("sources") or []}
    row_by = {r["id"]: r for r in index()["rows"]}

    def src_date(key):
        s = sources.get(key) or {}
        ids = s.get("record") or []
        return (row_by.get(ids[0]) or {}).get("date") if ids else s.get("read")

    changed = []
    for t in data.get("threads") or []:
        n = sum(1 for i in t.get("instances") or [] if inside(src_date(i.get("source"))))
        if n:
            changed.append({"id": t["id"], "title": t.get("title", ""), "n": n})
    cals = {c["id"]: c for c in data.get("calibration") or []}
    read = []
    for cid in m.get("calibration_read") or []:
        c = cals.get(cid, {})
        rd = next((x for x in c.get("readings") or [] if isinstance(x, dict) and x.get("review") == m["id"]), None)
        read.append({"id": cid, "title": c.get("title", ""), "read": bool(rd),
                     "outside": bool(rd and rd.get("sources"))})
    return {"from": str(start) if start else None, "to": str(end) if end else None,
            "votes": len(votes), "tokens": tokens,
            "anchored": sum(1 for r in votes if r.get("anchor")),       # a chain fact, filled by the sync
            "archived": sum(1 for r in votes if r.get("rationale")),
            # `framework` is the maintainer's field and is often unset: counted only where it was marked,
            # so an unmarked vote never reads as a vote without the framework (invariant 10)
            "marked": sum(1 for r in votes if r.get("framework") in (True, False)),
            "framework": sum(1 for r in votes if r.get("framework") is True),
            "rows": len(rows), "lapsed": [{"id": x["id"], "title": x.get("title", ""),
                                           "review_by": str(x.get("review_by"))} for x in lapsed],
            "changed": changed, "read": read}


def build_moments(section):
    """Write the index and a page per published moment. Returns the set of paths written."""
    import commons.log as L
    built = set()
    idx = index()
    for m in idx["published"]:
        r = "../../"
        body_html, toc = render_body(m, r)
        addenda = []
        for a in m["_addenda"]:
            date = a["heading"].strip(" —–-")
            addenda.append({"date": date, "id": f"addendum-{date}", "html": anchor_headings(render_markdown(a["text"]))[0]})
        seam = _period_counts(m) if m.get("type") == "seam-review" else None
        if seam:
            for x in seam["lapsed"] + seam["changed"] + seam["read"]:
                x["url"] = f"{r}{L.entry_path(x['id'])}"
        path = moment_path(m["id"])
        write(path.strip("/").split("/") + ["index.html"], page(
            "moment.html", depth=2, current=section["slug"], canonical=path, section=section,
            m={"id": m["id"], "title": m.get("title", ""), "date": str(m.get("date")),
               "type": TYPE_LABEL.get(m.get("type"), m.get("type")), "next_review": m.get("next_review")},
            toc=toc, body_html=body_html, addenda=addenda, edges=_about(m, r), seam=seam,
            discussed=discussed_in(m["id"], r),
            recalled_by=[dict(c, url=r + c["path"]) for c in idx["recalled"].get(m["id"], [])],
            description=f'{m.get("title", "")} ({m.get("date")})'))
        built.add(path)
    write([section["slug"], "index.html"], page(
        "moments.html", depth=1, current=section["slug"], canonical=f"{section['slug']}/", section=section,
        moments=[{"id": m["id"], "title": m.get("title", ""), "date": str(m.get("date")),
                  "type": TYPE_LABEL.get(m.get("type"), m.get("type")), "url": f"../{moment_path(m['id'])}"}
                 for m in reversed(idx["published"])]))
    built.add(f"{section['slug']}/")
    return built
