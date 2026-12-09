"""The Log section (content/log/): an index, one page per posture, thread and calibration item, and
one page for the reflexive register. Entity pages wait for the maintainer's review (PLAN, 3b).

Addresses are built from entry ids (log/er-01/, log/tl-04/, log/cal-08/, log/reflexive/#rx-05), so
a title can be reworded without moving the page. Dates and outcomes come from the Record through
content/log/sources.yml, never from the entries. A draft entry renders with a draft banner, is kept
out of search engines and the sitemap, and is not expected in site/urls.lock until it is reviewed.
"""

import datetime as dt
import re
import sys

from .config import ROOT, SITE
from .markdown_doc import render_markdown
from . import moments_pages as MP
from .render import esc, page, write

sys.path.insert(0, str(ROOT / "_build"))
import record_sync  # noqa: E402
import trajectory  # noqa: E402

from .pages import OUTCOMES  # noqa: E402

ID_RE = re.compile(r"\b(ER|TL|CAL|RX)-(\d{2})\b")
KINDS = (("postures", "posture"), ("threads", "thread"), ("calibration", "calibration"))


def entry_path(eid):
    """Site path of a log entry, from its id."""
    if eid.startswith("RX-"):
        return f"log/reflexive/#{eid.lower()}"
    return f"log/{eid.lower()}/"


def draft_paths(data=None):
    """Every log page that is still in draft. validate.py uses this: drafts carry a banner and
    noindex, and are not expected in site/urls.lock."""
    data = data if data is not None else trajectory.load(ROOT)
    if not data:
        return set()
    out = {entry_path(e["id"]) for kind, _ in KINDS for e in data[kind] if e.get("draft")}
    if any(e.get("draft") for e in data["reflexive"]):
        out.add("log/reflexive/")
    return out


class Links:
    """Turns entry ids in text into links, for the ids that exist."""

    def __init__(self, data, r):
        self.r = r
        self.ids = {e["id"] for kind, _ in KINDS for e in data[kind]} | {e["id"] for e in data["reflexive"]}

    def _sub(self, text):
        def repl(m):
            eid = m.group(0)
            if eid not in self.ids:
                return eid
            return f'<a class="lid" href="{self.r}{entry_path(eid)}">{eid}</a>'
        return ID_RE.sub(repl, text)

    def text(self, s):
        """Plain text: escaped, then ids linked."""
        return self._sub(esc(s)) if s else ""

    def html(self, s):
        """Rendered HTML: ids linked in text, never inside a tag or an existing link."""
        if not s:
            return ""
        out, in_a = [], False
        for part in re.split(r"(<[^>]+>)", s):
            if part.startswith("<"):
                if re.match(r"<a\b", part):
                    in_a = True
                elif part.startswith("</a"):
                    in_a = False
                out.append(part)
            else:
                out.append(part if in_a else self._sub(part))
        return "".join(out)

    def md(self, s):
        return self.html(render_markdown(s)) if s else ""

    def inline(self, s):
        """One line of markdown, without the paragraph around it."""
        h = self.md(s)
        return re.sub(r"\A<p>(.*)</p>\Z", r"\1", h.strip(), flags=re.S)


def source_view(key, entry, sources, rows, r):
    """A cited reading: its title, date and outcome from the Record, and links."""
    s = sources.get(key) or {}
    ids = s.get("record") or []
    row = rows.get(ids[0]) if ids else None
    date = (row or {}).get("date") or s.get("read")
    return {
        "key": key, "entry": entry, "title": s.get("title") or key,
        "date": str(date) if date else None,
        "dated_by": "vote" if (row or {}).get("date") else ("read" if s.get("read") else None),
        "token": (row or {}).get("token"),
        "outcome": OUTCOMES.get((row or {}).get("outcome"), (row or {}).get("outcome")) if row else None,
        "record_url": f"{r}record/#{ids[0]}" if ids else None,
        "no_record": not ids,
    }


def posture_view(p, today):
    rb = trajectory._date(p.get("review_by"))
    status = p.get("status")
    suspended = status == "live" and rb and rb < today
    return {"status": "suspended" if suspended else status, "suspended": bool(suspended),
            "review_by": str(rb) if rb else None}


def _list(v):
    return [x for x in (v or []) if x]


def build_log(section):
    """Write every Log page. Returns the set of paths written."""
    data = trajectory.load(ROOT)
    if not data:
        return set()
    today = dt.date.today()
    rows = {row["id"]: row for row in record_sync.load_record()}
    sources = {s["key"]: s for s in data["sources"]}
    built = set()

    def common(depth):
        r = "../" * depth
        return r, Links(data, r)

    # ---- entry pages
    for kind, label in KINDS:
        for e in data[kind]:
            r, L = common(2)
            v = {"id": e["id"], "label": label, "title": e.get("title", ""), "draft": bool(e.get("draft")),
                 "body": L.md(e.get("_body")), "history": [],
                 "discussed": MP.discussed_in(f'log/{e["id"]}', r),
                 "read_with": [{"id": x, "url": f"{r}{entry_path(x)}"} for x in _list(e.get("read_with"))]}
            if kind == "postures":
                src = e.get("source") or {}
                v.update(posture_view(e, today))
                v.update(posture=L.text(e.get("posture")),
                         source=source_view(src.get("key"), src.get("entry"), sources, rows, r),
                         lift=[L.inline(x) for x in _list(e.get("lift"))],
                         harden=[L.inline(x) for x in _list(e.get("harden"))],
                         watch=[L.inline(x) for x in _list(e.get("watch"))],
                         review_events=[L.inline(x) for x in _list(e.get("review_events"))],
                         threads=[{"id": x, "url": f"{r}{entry_path(x)}"} for x in _list(e.get("threads"))],
                         history=[{"date": str(h.get("date")), "change": L.inline(h.get("change")),
                                   "reason": L.inline(h.get("reason"))} for h in _list(e.get("history"))])
            elif kind == "threads":
                inst = []
                for i in _list(e.get("instances")):
                    sv = source_view(i.get("source"), i.get("entry"), sources, rows, r)
                    inst.append(dict(sv, note=L.text(i.get("note")), retracted=bool(i.get("retracted")),
                                     retracted_reason=L.text(i.get("retracted_reason"))))
                inst.sort(key=lambda x: (x["date"] is None, x["date"] or ""))
                v.update(state=e.get("state"), state_note=L.text(e.get("state_note")),
                         routes_to=[L.inline(x) for x in _list(e.get("routes_to"))],
                         next_sensor=L.text(e.get("next_sensor")), instances=inst,
                         history=[{"date": str(h.get("date")), "change": L.inline(h.get("change")),
                                   "reason": L.inline(h.get("reason"))} for h in _list(e.get("reading_history"))])
            else:
                cases = _list(e.get("cases"))
                cols = list(dict.fromkeys(k for c in cases for k in c)) if cases else []
                v.update(instrument=e.get("instrument"), opened=str(e.get("opened") or ""),
                         question=L.text(e.get("question")), test=L.text(e.get("test")),
                         sources=[{"url": s.get("url"), "note": L.text(s.get("note"))} for s in _list(e.get("sources"))],
                         cols=cols, cases=[[L.text(c.get(k, "")) for k in cols] for c in cases],
                         readings=[{"review": esc(x.get("review", "")), "date": str(x.get("date", "")),
                                    "reading": L.inline(x.get("reading"))} for x in _list(e.get("readings"))],
                         history=[{"date": str(h.get("date")), "change": L.inline(h.get("change")),
                                   "reason": L.inline(h.get("reason"))} for h in _list(e.get("history"))])
            path = entry_path(e["id"])
            write(path.strip("/").split("/") + ["index.html"], page(
                "log-entry.html", depth=2, current=section["slug"], canonical=path, section=section,
                e=v, noindex=v["draft"],
                description=f'{e["id"]} · {e.get("title", "")}'))
            built.add(path)

    # ---- the reflexive register
    r, L = common(2)
    rx = [{"id": x["id"], "anchor": x["id"].lower(), "title": x.get("title", ""), "opened": x.get("opened"),
           "status": x.get("status"), "draft": x.get("draft"), "body": L.md(x.get("_body")),
           "annotations": [L.inline(a) for a in x.get("annotations", [])],
           "history": [L.inline(h) for h in x.get("history", [])],
           "watch": [L.inline(w) for w in x.get("watch", [])],
           "discussed": MP.discussed_in(f'log/{x["id"]}', r)} for x in data["reflexive"]]
    write(["log", "reflexive", "index.html"], page(
        "log-reflexive.html", depth=2, current=section["slug"], canonical="log/reflexive/", section=section,
        entries=rx, noindex=any(x["draft"] for x in rx)))
    built.add("log/reflexive/")

    # ---- the index
    r, L = common(1)
    postures = [dict(id=p["id"], title=p.get("title", ""), url=f"{r}{entry_path(p['id'])}", draft=p.get("draft"),
                     posture=L.text(p.get("posture")), **posture_view(p, today)) for p in data["postures"]]
    threads = []
    for t in data["threads"]:
        dates = [source_view(i.get("source"), None, sources, rows, r)["date"] for i in _list(t.get("instances"))]
        dates = sorted(d for d in dates if d)
        threads.append({"id": t["id"], "title": t.get("title", ""), "url": f"{r}{entry_path(t['id'])}",
                        "draft": t.get("draft"), "state": t.get("state"),
                        "count": len(_list(t.get("instances"))), "latest": dates[-1] if dates else None})
    calib = [{"id": c["id"], "title": c.get("title", ""), "url": f"{r}{entry_path(c['id'])}", "draft": c.get("draft"),
              "instrument": c.get("instrument"), "readings": len(_list(c.get("readings")))} for c in data["calibration"]]
    reflexive = [{"id": x["id"], "title": x.get("title", ""), "url": f"{r}{entry_path(x['id'])}",
                  "draft": x.get("draft")} for x in data["reflexive"]]
    drafts = sum(1 for group in (postures, threads, calib, reflexive) for x in group if x["draft"])
    write([section["slug"], "index.html"], page(
        "log.html", depth=1, current=section["slug"], canonical=f"{section['slug']}/", section=section,
        postures=postures, threads=threads, calib=calib, reflexive=reflexive, drafts=drafts,
        total=len(postures) + len(threads) + len(calib) + len(reflexive)))
    built.add(f"{section['slug']}/")
    return built
