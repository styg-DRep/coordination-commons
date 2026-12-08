"""One builder per kind of page. Each gathers what its template needs and writes the file.
Markup is in _build/templates/; prose is in site/copy/."""

import json
import re
import sys

import yaml

from . import render as R
from .config import FUNNEL_BY_SLUG, FUNNELS, MANIFEST, REDIRECTS, ROOT, SITE, SRC
from . import moments_pages as MP
from .edges import parse_edges
from .markdown_doc import anchor_headings, clean_markdown, render_markdown, split_frontmatter
from .render import esc, page, rel, render, write

sys.path.insert(0, str(ROOT / "_build"))
import record_sync  # noqa: E402  (load_record and sort_key; nothing here touches the network)


# --------------------------------------------------------------------------
# Corpus pages and section pages
# --------------------------------------------------------------------------

def build_node(node, prev_node, next_node):
    depth = 2
    r = rel(depth)
    fm, body_md = split_frontmatter((SRC / node["src"]).read_text(encoding="utf-8"))
    body_md = clean_markdown(body_md, node)

    title = node.get("title") or fm.get("title") or node["slug"].replace("-", " ").title()
    subtitle = node.get("subtitle") or fm.get("subtitle") or ""
    if isinstance(subtitle, list):
        subtitle = " ".join(subtitle)

    body_html, toc = anchor_headings(render_markdown(body_md))

    meta = dict(node.get("meta") or {})
    for k in ("type", "layer", "status"):
        if k not in meta and fm.get(k):
            v = fm[k]
            meta[k] = v if isinstance(v, str) else ", ".join(v)

    edges = parse_edges(fm, depth, node["path"])
    for relname, label, target in node.get("edges_extra", []):
        edges.append((relname, esc(label), (r + target + "/") if target else None))

    seam_html = ""
    if node.get("seam_note_html"):
        seam_html = node["seam_note_html"].format(seam=f"{r}seam/legibility/")
    elif node.get("seam_note"):
        seam_html = render("copy/seam-note.html", seam=f"{r}seam/legibility/") + "\n"
    tail = render("copy/ends-at-seam.html", r=r) + "\n" if node.get("ends_at_seam") else ""

    desc = node.get("description") or re.sub(r"<[^>]+>", "", node.get("card", subtitle or title))[:180]
    write([node["funnel"], node["slug"], "index.html"], page(
        "node.html", depth=depth, current=node["funnel"], canonical=f"{node['path']}/",
        title=title, description=desc, subtitle=subtitle,
        meta=[(k, v) for k, v in meta.items() if v], section=FUNNEL_BY_SLUG[node["funnel"]], node=node,
        toc=toc, body_html=body_html, seam_html=seam_html, tail=tail, edges=edges,
        discussed=MP.discussed_in(f"corpus/{node['path']}", r),
        url=f"{SITE['base'].rstrip('/')}/{node['path']}/", prev=prev_node, next=next_node))


def build_section(section, nodes):
    write([section["slug"], "index.html"], page(
        "section.html", depth=1, current=section["slug"], canonical=f"{section['slug']}/",
        section=section, nodes=nodes))


# --------------------------------------------------------------------------
# The Record (content/log/record.yml)
# --------------------------------------------------------------------------

ACTION_TYPES = {
    "TreasuryWithdrawals": "Treasury withdrawal", "InfoAction": "Info action",
    "ParameterChange": "Parameter change", "NewConstitution": "New constitution",
    "NewCommittee": "Committee update", "HardForkInitiation": "Hard fork", "NoConfidence": "No confidence",
}
OUTCOMES = {"enacted": "Enacted", "ratified": "Ratified", "expired": "Expired", "dropped": "Dropped",
            "live": "Open for voting"}
ACTS = {"survey": "Survey response", "ekklesia": "Ekklesia vote"}
CREDENTIAL_ACTS = {"registration": "DRep registration", "update": "DRep metadata update",
                   "deregistration": "DRep deregistration"}


def archive_verdict(slug):
    """What an archived rationale concludes, as its own metadata states it: archive.verdict, or the
    verdict its page carried while it was published. Shown only on rows with no act."""
    if not slug:
        return None
    path = ROOT / "content" / "archive" / "rationales" / slug / "rationale.md"
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n", path.read_text(encoding="utf-8"), re.S) if path.exists() else None
    block = (yaml.safe_load(m.group(1)) or {}).get("archive", {}) if m else {}
    return block.get("verdict") or ((block.get("published") or {}).get("vote") or {}).get("verdict")


def record_view(row, credentials):
    """What record-row.html needs for one row."""
    act = row.get("act")
    meta = [ACTION_TYPES.get(row.get("action_type"), row.get("action_type"))]
    if row.get("outcome"):
        meta.append(f"action {OUTCOMES.get(row['outcome'], row['outcome']).lower()}")
    if row.get("proposed"):
        meta.append(f"proposed {row['proposed']}")
    anchor = row.get("anchor")
    return {
        "id": row["id"], "date": row.get("date"), "cred": credentials.get(row.get("credential")),
        "token": row.get("token"),
        "vclass": {"YES": "v-yes", "NO": "v-no", "ABSTAIN": "v-abstain"}.get(row.get("token"), "v-abstain"),
        "act": act, "act_label": None if act in CREDENTIAL_ACTS or not act else ACTS.get(act, act.capitalize()),
        "checked": row.get("checked"), "outcome": row.get("outcome"),
        "title": row.get("title") or ("Untitled action" if row.get("action")
                                      else CREDENTIAL_ACTS.get(act) or ACTS.get(act) or "Act"),
        "meta": [m for m in meta if m], "framework": row.get("framework") is True,
        "action": row.get("action"),
        "concludes": archive_verdict(row.get("rationale")) if not act else None,
        "note": row.get("note"),
        "rationale_url": (f"{SITE['repo'].rstrip('/')}/blob/main/content/archive/rationales/"
                          f"{row['rationale']}/rationale.md") if row.get("rationale") else None,
        "anchor": anchor, "anchor_url": anchor if anchor and re.match(r"^https?://", anchor) else None,
        "tx": row.get("tx"),
        "moments": MP.discussed_in(f"record/{row['id']}", "../"),
    }


def build_record(section):
    rows = record_sync.load_record()
    rows.sort(key=record_sync.sort_key, reverse=True)
    credentials = {c["id"]: c.get("label", "") for c in SITE.get("credentials", [])}
    write([section["slug"], "index.html"], page(
        "record.html", depth=1, current=section["slug"], canonical=f"{section['slug']}/",
        section=section, rows=[record_view(row, credentials) for row in rows]))


# --------------------------------------------------------------------------
# Top-level pages, extras and redirects
# --------------------------------------------------------------------------

def build_home():
    write(["index.html"], page("copy/home.html", depth=0))


def build_index_of_work():
    write(["index-of-work", "index.html"], page(
        "index-of-work.html", depth=1, current="index", canonical="index-of-work/", documents=MANIFEST))


def build_about():
    write(["about", "index.html"], page("copy/about.html", depth=1, current="about", canonical="about/"))


def build_extras():
    write(["404.html"], page("copy/404.html", depth=None, canonical=None))

    base = SITE["base"].rstrip("/")
    urls = [""] + [f"{f['slug']}/" for f in FUNNELS] + [f"{n['path']}/" for n in MANIFEST] \
        + ["index-of-work/", "about/"]
    entries = "".join(f"  <url><loc>{base}/{u}</loc></url>\n" for u in urls)
    write(["sitemap.xml"],
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + entries + "</urlset>\n")
    write(["robots.txt"], f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")


def build_redirects(built):
    base = SITE["base"].rstrip("/")
    for src, dst in REDIRECTS.items():
        if src in built:
            sys.exit(f"error:   {src} is both a page and a redirect in site/redirects.yml. Remove one.")
        target = "../" * src.count("/") + dst
        write(src.strip("/").split("/") + ["index.html"],
              render("redirect.html", base=base, dst=dst, target=target, target_json=json.dumps(target)) + "\n")
