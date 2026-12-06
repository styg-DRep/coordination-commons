#!/usr/bin/env python3
"""
Build the Coordination Commons reference space.

Reads site/ and content/ and emits plain static HTML into _site/
(or the directory given with --out). There is no runtime dependency: the emitted
site is HTML + one CSS file + one small JS file, servable by GitHub Pages as-is.
GitHub Actions runs this on every pull request and on every merge to main; the
generated HTML is never committed.

    pip install -r _build/requirements.txt
    python3 _build/build.py            # writes _site/
    python3 _build/validate.py         # checks _site/

Everything about the site's shape lives in site/*.yml and in the `site:` block of each
document's frontmatter under content/.
"""

import html
import json
import os
import re
import shutil
import sys
from pathlib import Path

import markdown
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content  # noqa: E402
import record_sync  # noqa: E402  (load_record and sort_key; nothing here touches the network)

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT   # document paths in MANIFEST are relative to the repository root
OUT = ROOT / "_site"   # replaced by --out

# --------------------------------------------------------------------------
# Site configuration
# --------------------------------------------------------------------------

# Configuration and content are read from site/ and content/ (see _build/content.py).
# Nothing about the site's shape lives in this file any more.
try:
    SITE = content.load_site()
    FUNNELS = content.load_sections()
    MANIFEST = content.load_manifest(FUNNELS)
    REDIRECTS = content.load_redirects()
except content.ContentError as e:
    sys.exit(f"error:   {e}")
FUNNEL_BY_SLUG = {f["slug"]: f for f in FUNNELS}

MANIFEST_BY_SLUG = {}
for n in MANIFEST:
    n["path"] = f"{n['funnel']}/{n['slug']}"
    MANIFEST_BY_SLUG[n["path"]] = n

# Aliases for resolving frontmatter `edges:` targets to real pages.
ALIASES = content.load_aliases(MANIFEST)

SEAM_NOTE_HTML = (
    '<aside class="seam-note">\n'
    '  <h3>The seam</h3>\n'
    '  <p>This page inherits a crossing. Somewhere upstream the argument moves from <em>what this chain '
    'is</em> to <em>what its governance owes</em>, and that move is not a deduction. It is held in exactly '
    'one place, marked, so it can be inspected and attacked rather than distributed invisibly through the '
    'reasoning. If you want to disagree with the conclusions here at their root, '
    '<a href="{seam}">the joint is over here</a>.</p>\n'
    '</aside>\n'
)

# --------------------------------------------------------------------------
# Markdown handling
# --------------------------------------------------------------------------

FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def split_frontmatter(text):
    m = FM_RE.match(text)
    if not m:
        return {}, text
    raw = m.group(1)
    body = text[m.end():]
    fm, key, buf = {}, None, []
    for line in raw.split("\n"):
        if re.match(r"^\s*#", line) or not line.strip():
            continue
        m2 = re.match(r"^(\w[\w\-]*):\s*(.*)$", line)
        if m2:
            if key:
                fm[key] = buf if len(buf) > 1 or (key == "edges") else (buf[0] if buf else fm.get(key, ""))
            key, val, buf = m2.group(1), m2.group(2).strip(), []
            if val and val not in (">", "|", ">-", "|-"):
                fm[key] = val.strip("\"'")
                key = None
            else:
                fm[key] = ""
        elif key:
            item = line.strip()
            if item.startswith("- "):
                buf.append(item[2:].strip())
            elif item:
                buf.append(item)
    if key and buf:
        fm[key] = buf
    return fm, body


def clean_markdown(text, node=None):
    node = node or {}
    # Google-Docs export debris
    text = re.sub(r"!\[[^\]]*\]\[[^\]]*\]", "", text)          # undefined image refs
    text = re.sub(r"^\s*\[image\d+\]:.*\n?", "", text, flags=re.M)
    text = text.replace("\u00a0", " ")

    # The document's own H1 repeats the page title we already print.
    text = re.sub(r"\A\s*#\s+.+?\n", "", text, count=1)
    if node.get("strip_lead_h2"):
        text = re.sub(r"\A\s*##\s+.+?\n", "", text, count=1)
    # ...and the rule that usually follows it
    text = re.sub(r"\A\s*(?:-{3,}|\*{3,})\s*\n", "", text, count=1)

    if node.get("strip_contents"):
        # The exported "# Contents" list duplicates the sidebar we generate.
        text = re.sub(r"^#\s*Contents\s*$.*?(?=^#\s)", "", text, flags=re.M | re.S)

    if node.get("strip_meta_table"):
        # The exported header table duplicates the "The vote" panel.
        text = re.sub(r"^\|.*\n(?:^\|.*\n)*", "", text, count=1, flags=re.M)

    if node.get("demote"):
        # Documents that use H1 for their own sections sit one level below
        # the page title.
        text = re.sub(r"^(#{1,4})(\s+\S)", r"#\1\2", text, flags=re.M)

    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip() + "\n"


def slugify(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).lower()
    s = re.sub(r"[^\w\s\-]", "", s, flags=re.U)
    s = re.sub(r"[\s_]+", "-", s).strip("-")
    return s or "section"


def render_markdown(text):
    md = markdown.Markdown(
        extensions=["extra", "sane_lists", "smarty"],
        extension_configs={"smarty": {"smart_dashes": True, "smart_quotes": True}},
    )
    return md.convert(text)


HEAD_RE = re.compile(r"<h([23])(?P<attrs>[^>]*)>(?P<inner>.*?)</h\1>", re.S)


def anchor_headings(body_html):
    """Give every h2/h3 a stable id, an anchor link, and collect a TOC."""
    toc, seen = [], {}

    def repl(m):
        lvl, attrs, inner = m.group(1), m.group("attrs"), m.group("inner")
        idm = re.search(r'id=["\']([^"\']+)["\']', attrs)
        if idm:
            hid = idm.group(1)
            attrs = attrs.replace(idm.group(0), "").strip()
        else:
            hid = slugify(inner)
        base = hid
        n = seen.get(base, 0)
        seen[base] = n + 1
        if n:
            hid = f"{base}-{n+1}"
        label = re.sub(r"<[^>]+>", "", inner).strip()
        toc.append((int(lvl), hid, label))
        sp = (" " + attrs.strip()) if attrs.strip() else ""
        anchor = f'<a class="anchor" href="#{hid}" aria-label="Link to this section">§</a>'
        return f'<h{lvl} id="{hid}"{sp}>{inner}{anchor}</h{lvl}>'

    return HEAD_RE.sub(repl, body_html), toc


# --------------------------------------------------------------------------
# HTML chrome
# --------------------------------------------------------------------------

def esc(s):
    return html.escape(str(s), quote=True)


def rel(depth):
    """Prefix that reaches the site root from a page `depth` levels down.
    depth=None means the page can be served at any address (the 404 page),
    so every link must be absolute."""
    if depth is None:
        return SITE["base"].rstrip("/") + "/"
    return "../" * depth if depth else "./"


def masthead(depth, current=None):
    r = rel(depth)
    items = []
    for f in FUNNELS:
        cls = ' class="is-seam"' if f.get("seam") else ""
        cur = ' aria-current="page"' if current == f["slug"] else ""
        items.append(f'<a href="{r}{f["slug"]}/"{cls}{cur}>{esc(f["name"])}</a>')
    ac = ' aria-current="page"'
    items.append(f'<a href="{r}index-of-work/"{ac if current == "index" else ""}>All work</a>')
    items.append(f'<a href="{r}about/"{ac if current == "about" else ""}>About</a>')
    return (
        '<header class="masthead">\n  <div class="shell">\n'
        f'    <a class="wordmark" href="{r}">The Coordination Commons <span>· a DRep reference</span></a>\n'
        f'    <nav aria-label="Primary">{"".join(items)}</nav>\n'
        "  </div>\n</header>\n"
    )


def footer(depth):
    r = rel(depth)
    fl = "".join(f'<li><a href="{r}{f["slug"]}/">{esc(f["name"])}</a></li>' for f in FUNNELS)
    return f"""<footer class="site-foot">
  <div class="shell">
    <div class="cols">
      <div>
        <h4>The space</h4>
        <p>The public reference behind the voting rationales of <strong>{esc(SITE['author'])}</strong>,
        a Cardano DRep. Everything asserted in a vote of mine is derived somewhere on these pages, and
        every page is permanently addressable so a disagreement can attach to where it actually starts.</p>
      </div>
      <div><h4>Funnels</h4><ul>{fl}</ul></div>
      <div><h4>Elsewhere</h4><ul>
        <li><a href="{r}index-of-work/">Index of all work</a></li>
        <li><a href="{r}about/">About &amp; how to cite</a></li>
        <li><a href="https://x.com/{esc(SITE['handle'])}" rel="me noopener">@{esc(SITE['handle'])}</a></li>
        <li><a href="https://gov.tools" rel="noopener">GovTool</a></li>
      </ul></div>
    </div>
    <p class="fine">These pages re-version. Where a page and the corpus beneath it disagree, the corpus
    governs and the page is out of date. Rights here are argued to be discovered rather than decreed —
    which means the argument is open to being shown wrong, and the four falsification conditions are
    published on <a href="{r}foundations/what-cardano-is/#9-what-would-change-my-mind">the stance page</a>.</p>
  </div>
</footer>
"""


def shell(*, title, description, body, depth, current=None, canonical=""):
    r = rel(depth)
    full_title = title if title == SITE["title"] else f"{title} · {SITE['title']}"
    can = f'\n<link rel="canonical" href="{esc(SITE["base"].rstrip("/"))}/{canonical}">' if canonical is not None else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="author" content="{esc(SITE['author'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(SITE['title'])}">{can}
<link rel="stylesheet" href="{r}assets/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{masthead(depth, current)}
<main id="main">
{body}
</main>
{footer(depth)}
<script src="{r}assets/site.js" defer></script>
</body>
</html>
"""


def cite_block(node_title, url, depth, extra=""):
    return f"""<section class="cite panel" id="cite">
  <h3>Cite this page</h3>
  <p>This URL is stable. Link it directly from a voting rationale, a forum post, or a proposal comment.</p>
  <p class="perma"><span>{esc(url)}</span>
     <button class="copy" type="button" data-copy="{esc(url)}">Copy link</button></p>
  <p style="margin-bottom:0"><small>{esc(SITE['author'])}, “{esc(node_title)},” <em>{esc(SITE['title'])}</em>. {extra}</small></p>
</section>
"""


def lineage_block(edges):
    if not edges:
        return ""
    rows = []
    for relname, label, target in edges:
        lab = label if target is None else f'<a href="{target}">{label}</a>'
        rows.append(f'<li><span class="rel">{esc(relname)}</span><span>{lab}</span></li>')
    return (
        '<section class="panel" id="lineage">\n  <h3>Derivation lineage</h3>\n'
        f'  <ul class="lineage">{"".join(rows)}</ul>\n</section>\n'
    )


# --------------------------------------------------------------------------
# Edge parsing
# --------------------------------------------------------------------------

EDGE_RE = re.compile(r"^\s*(\w+)\s*(?:→|->|:)\s*(.+?)\s*$")


def parse_edges(fm, depth, own_path):
    out = []
    raw = fm.get("edges") or []
    if isinstance(raw, str):
        raw = [raw]
    for item in raw:
        item = re.sub(r"\s*#.*$", "", str(item)).strip()
        m = EDGE_RE.match(item)
        if not m:
            continue
        relname, label = m.group(1), m.group(2).strip()
        key = re.sub(r"\s*\(.*?\)\s*$", "", label).strip()
        key = re.sub(r"\.md$", "", key).strip().lower()
        key = re.sub(r"\s*§.*$", "", key).strip()
        target = ALIASES.get(key)
        if target and target != own_path:
            target = rel(depth) + target + "/"
        else:
            target = None
        out.append((relname, esc(label), target))
    return out


# --------------------------------------------------------------------------
# Page builders
# --------------------------------------------------------------------------

def write(path_parts, content):
    out = OUT.joinpath(*path_parts)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return out


def build_node(node, prev_node, next_node):
    depth = 2
    r = rel(depth)
    src_text = (SRC / node["src"]).read_text(encoding="utf-8")
    fm, body_md = split_frontmatter(src_text)
    body_md = clean_markdown(body_md, node)

    title = node.get("title") or fm.get("title") or node["slug"].replace("-", " ").title()
    subtitle = node.get("subtitle") or fm.get("subtitle") or ""
    if isinstance(subtitle, list):
        subtitle = " ".join(subtitle)

    body_html = render_markdown(body_md)
    body_html, toc = anchor_headings(body_html)

    funnel = FUNNEL_BY_SLUG[node["funnel"]]

    # ---- meta strip
    meta = dict(node.get("meta") or {})
    for k in ("type", "layer", "status"):
        if k not in meta and fm.get(k):
            v = fm[k]
            meta[k] = v if isinstance(v, str) else ", ".join(v)
    meta_items = "".join(f"<li><b>{esc(k)}</b> {esc(v)}</li>" for k, v in meta.items() if v)

    meta_html = f'<ul class="metastrip">{meta_items}</ul>' if meta_items else ""

    # ---- rail
    toc_items = []
    for lvl, hid, label in toc:
        cls = ' class="lvl3"' if lvl == 3 else ""
        toc_items.append(f'<li{cls}><a href="#{hid}">{esc(label)}</a></li>')
    rail = ""
    if len(toc_items) > 2:
        rail = (
            '<aside class="rail">\n  <h2>On this page</h2>\n'
            f'  <nav aria-label="On this page"><ol>{"".join(toc_items)}</ol></nav>\n'
            f'  <h2>In {esc(funnel["name"])}</h2>\n'
            f'  <nav><ol><li><a href="{r}{funnel["slug"]}/">← All {esc(funnel["name"].lower())}</a></li></ol></nav>\n'
            "</aside>\n"
        )
    else:
        rail = f'<aside class="rail"><h2>In {esc(funnel["name"])}</h2><nav><ol><li><a href="{r}{funnel["slug"]}/">← All {esc(funnel["name"].lower())}</a></li></ol></nav></aside>\n'

    # ---- lineage
    edges = parse_edges(fm, depth, node["path"])
    for relname, label, target in node.get("edges_extra", []):
        t = (rel(depth) + target + "/") if target else None
        edges.append((relname, esc(label), t))
    lineage = lineage_block(edges)

    # ---- seam note
    seam_html = ""
    if node.get("seam_note_html"):
        seam_html = node["seam_note_html"].format(seam=f"{r}seam/legibility/")
    elif node.get("seam_note"):
        seam_html = SEAM_NOTE_HTML.format(seam=f"{r}seam/legibility/")

    # ---- ends-at-seam push
    tail = ""
    if node.get("ends_at_seam"):
        tail = (
            '<aside class="seam-note">\n  <h3>Where this ends</h3>\n'
            '  <p>These six are not a philosophy wing. They are the specification of what a '
            'governance-layer sensor would have to read — and nothing has yet been built to read them. '
            f'That gap is the subject of <a href="{r}instruments/finishing-verifiable-reflexivity/">the diagnostic</a>, '
            f'and the reason it exists is set out in <a href="{r}seam/verification-gap/">The Verification Gap</a>.</p>\n'
            "</aside>\n"
        )

    url = f"{SITE['base'].rstrip('/')}/{node['path']}/"
    cite = cite_block(title, url, depth)

    # ---- prev / next
    nav_parts = []
    if prev_node:
        nav_parts.append(
            f'<a class="prev" href="{r}{prev_node["path"]}/"><span class="lbl">Previous in {esc(funnel["name"])}</span>'
            f'<span class="ttl">{esc(prev_node.get("title") or prev_node["slug"].replace("-", " ").title())}</span></a>'
        )
    if next_node:
        nav_parts.append(
            f'<a class="next" href="{r}{next_node["path"]}/"><span class="lbl">Next in {esc(funnel["name"])}</span>'
            f'<span class="ttl">{esc(next_node.get("title") or next_node["slug"].replace("-", " ").title())}</span></a>'
        )
    updown = ""
    if nav_parts:
        cls = "updown pair" if len(nav_parts) == 2 else "updown"
        updown = f'<div class="{cls}">{"".join(nav_parts)}</div>'

    crumb = (
        f'<p class="eyebrow"><a href="{r}">Space</a><span class="sep">›</span>'
        f'<a href="{r}{funnel["slug"]}/">{esc(funnel["name"])}</a>'
        + (f'<span class="sep">›</span>{esc(node.get("kicker", ""))}' if node.get("kicker") else "")
        + "</p>"
    )

    body = f"""<div class="shell">
  <div class="page-head">
    <div class="headwrap">
      {crumb}
      <h1>{esc(title)}</h1>
      {f'<p class="standfirst">{esc(subtitle)}</p>' if subtitle else ''}
      {meta_html}
    </div>
  </div>
  <div class="doc">
    {rail}
    <article class="body">
      {seam_html}
      {body_html}
      {tail}
      {lineage}
      {cite}
      {updown}
    </article>
  </div>
</div>
"""
    desc = node.get("description") or re.sub(r"<[^>]+>", "", node.get("card", subtitle or title))[:180]
    write([node["funnel"], node["slug"], "index.html"],
          shell(title=title, description=desc, body=body, depth=depth,
                current=node["funnel"], canonical=f"{node['path']}/"))
    return {"title": title, "subtitle": subtitle, "desc": desc}


def build_funnel(funnel, nodes):
    depth = 1
    r = rel(depth)
    cards = []
    for n in nodes:
        t = n.get("title") or n["slug"].replace("-", " ").title()
        cls = "card is-seam" if funnel.get("seam") else "card"
        cards.append(f"""<a class="{cls}" href="{r}{n['path']}/">
  <span class="kicker">{esc(n.get('index_kicker') or n.get('kicker',''))}</span>
  <h3>{esc(t)}</h3>
  <p>{n.get('card','')}</p>
</a>""")
    listing = f'<div class="cards">{"".join(cards)}</div>'

    body = f"""<div class="shell">
  <div class="page-head">
    <div class="headwrap">
      <p class="eyebrow"><a href="{r}">Space</a><span class="sep">›</span>{esc(funnel['kicker'])}</p>
      <h1>{esc(funnel['name'])}</h1>
      <p class="standfirst">{funnel['lede']}</p>
    </div>
  </div>
  {listing}
  <p style="max-width:var(--measure);color:var(--muted);font-size:.94rem">
    Every page in this funnel is permanently addressable and carries its own citation block, so a
    rationale can point at the exact argument it relies on rather than at the site in general.
    <a href="{r}index-of-work/">See the full index of work →</a>
  </p>
</div>
"""
    write([funnel["slug"], "index.html"],
          shell(title=funnel["name"], description=funnel["blurb"], body=body,
                depth=depth, current=funnel["slug"], canonical=f"{funnel['slug']}/"))


# --------------------------------------------------------------------------
# The Record (content/log/record.yml) and redirects (site/redirects.yml)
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


def record_act(row):
    token = row.get("token")
    if token:
        vc = {"YES": "v-yes", "NO": "v-no", "ABSTAIN": "v-abstain"}.get(token, "v-abstain")
        return f'<span class="verdict {vc}">{esc(token)}</span>'
    act = row.get("act")
    if not act:
        # Say "no vote" only once the sync has read the chain for this action and found none.
        if not row.get("checked"):
            return '<span class="rec-novote">Not yet read from the chain</span>'
        label = "No vote yet" if row.get("outcome") == "live" else "No vote cast"
        return (f'<span class="rec-novote">{label}</span>'
                f'<span class="rec-checked">per Koios, read {esc(row["checked"])}</span>')
    if act in CREDENTIAL_ACTS:
        return ""
    return f'<span class="rec-kind">{esc(ACTS.get(act, act.capitalize()))}</span>'


def archive_verdict(slug):
    """What an archived rationale concludes, as its own metadata states it: archive.verdict, or the
    verdict its page carried while it was published. Shown only on rows with no act."""
    if not slug:
        return None
    path = ROOT / "content" / "archive" / "rationales" / slug / "rationale.md"
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n", path.read_text(encoding="utf-8"), re.S) if path.exists() else None
    block = (yaml.safe_load(m.group(1)) or {}).get("archive", {}) if m else {}
    return block.get("verdict") or ((block.get("published") or {}).get("vote") or {}).get("verdict")


def record_row(row, credentials):
    rid = row["id"]
    act = row.get("act")
    title = row.get("title") or ("Untitled action" if row.get("action")
                                 else CREDENTIAL_ACTS.get(act) or ACTS.get(act) or "Act")
    meta = [ACTION_TYPES.get(row.get("action_type"), row.get("action_type"))]
    if row.get("outcome"):
        meta.append(f"action {OUTCOMES.get(row['outcome'], row['outcome']).lower()}")
    if row.get("proposed"):
        meta.append(f"proposed {row['proposed']}")
    meta_html = " · ".join(esc(m) for m in meta if m)
    tags = '<span class="rec-tag">Framework</span>' if row.get("framework") is True else ""

    links = []
    if row.get("rationale"):
        url = f"{SITE['repo'].rstrip('/')}/blob/main/content/archive/rationales/{row['rationale']}/rationale.md"
        links.append(f'<a href="{esc(url)}">Rationale, repository copy</a>')
    anchor = row.get("anchor")
    if anchor and re.match(r"^https?://", anchor):
        links.append(f'<a href="{esc(anchor)}">As anchored on chain</a>')
    elif anchor:
        links.append(f'As anchored on chain <code>{esc(anchor)}</code>')
    if row.get("tx"):
        links.append(f'<a href="{esc(SITE["explorer"].rstrip("/"))}/transaction/{esc(row["tx"])}">Transaction</a>')
    links.append(f'<a href="#{esc(rid)}" class="rec-self">#{esc(rid)}</a>')

    when = f'<time datetime="{esc(row["date"])}">{esc(row["date"])}</time>' if row.get("date") else ""
    cred = credentials.get(row.get("credential"))
    note = f'<p class="rec-note">{esc(row["note"])}</p>' if row.get("note") else ""
    concludes = archive_verdict(row.get("rationale")) if not row.get("act") else None
    if concludes:
        note = (f'<p class="rec-note">The rationale concludes <b>{esc(concludes)}</b>; no vote was cast '
                f'on chain to anchor it.</p>') + note
    gaid = f'<p class="gaid">{esc(row["action"])}</p>' if row.get("action") else ""
    return f"""<li class="rec" id="{esc(rid)}">
  <div class="rec-when">{when}{f'<span class="cred">{esc(cred)}</span>' if cred else ""}</div>
  <div class="rec-act">{record_act(row)}</div>
  <div class="rec-what">
    <h3>{esc(title)}</h3>
    {f'<p class="rec-meta">{meta_html}{tags}</p>' if meta_html or tags else ""}
    {gaid}{note}
    <p class="rec-links">{" · ".join(links)}</p>
  </div>
</li>"""


def build_record(funnel):
    depth = 1
    r = rel(depth)
    rows = record_sync.load_record()
    rows.sort(key=record_sync.sort_key, reverse=True)
    credentials = {c["id"]: c.get("label", "") for c in SITE.get("credentials", [])}
    items = "\n".join(record_row(row, credentials) for row in rows)
    body = f"""<div class="shell">
  <div class="page-head">
    <div class="headwrap">
      <p class="eyebrow"><a href="{r}">Space</a><span class="sep">›</span>{esc(funnel['kicker'])}</p>
      <h1>{esc(funnel['name'])}</h1>
      <p class="standfirst">{funnel['lede']}</p>
      {'<p class="provisional">Draft wording, pending the author’s revision.</p>' if funnel.get('provisional') else ''}
    </div>
  </div>
  <section class="panel rec-key">
    <h3>Reading the Record</h3>
    <p>{len(rows)} rows, newest first. Each row's address (<code>record/#row-id</code>) is permanent and
    can be cited. The token, date and transaction are this DRep's act. The outcome is the
    <em>action's</em> state on chain, whatever this DRep did: <b>enacted</b> or <b>ratified</b>;
    <b>expired</b>, not ratified before its deadline (Info actions cannot be ratified or enacted, so
    they always end this way, whatever their tally; <a href="https://cips.cardano.org/cip/CIP-1694">CIP-1694</a>);
    <b>dropped</b>, removed from the ledger state without being enacted or expiring itself, for
    example because an action it depended on expired
    (<a href="https://github.com/IntersectMBO/cardano-db-sync/blob/master/doc/schema.md">db-sync schema</a>,
    <code>gov_action_proposal.dropped_epoch</code>); or <b>open for voting</b>. Chain data is read from
    <a href="https://koios.rest">Koios</a>, an index of the chain. <i>No vote cast</i> means Koios
    returned no vote on that action from any of this DRep's credentials, in a read that completed
    for all of them on the date shown; it is only as complete as that index. Where a rationale has
    been archived, its repository copy is linked; the text as anchored on chain, linked beside it
    where there is one, is the authoritative version.</p>
  </section>
  <ol class="record">
{items}
  </ol>
</div>
"""
    write([funnel["slug"], "index.html"],
          shell(title=funnel["name"], description=funnel["blurb"], body=body,
                depth=depth, current=funnel["slug"], canonical=f"{funnel['slug']}/"))


def build_redirects(built):
    base = SITE["base"].rstrip("/")
    for src, dst in REDIRECTS.items():
        if src in built:
            sys.exit(f"error:   {src} is both a page and a redirect in site/redirects.yml. Remove one.")
        depth = src.count("/")
        target = "../" * depth + dst
        page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Moved — {esc(SITE['title'])}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{base}/{esc(dst)}">
<meta http-equiv="refresh" content="0; url={esc(target)}">
<script>location.replace({json.dumps(target)});</script>
</head>
<body>
<p>This page has moved to <a href="{esc(target)}">{base}/{esc(dst)}</a>.</p>
</body>
</html>
"""
        write(src.strip("/").split("/") + ["index.html"], page)



def converge_svg():
    """The five funnels drawn so the seam sits beneath and between them."""
    cols = [
        ("Foundations", "foundations/", 90),
        ("Instruments", "instruments/", 300),
        ("Record", "record/", 510),
        ("Notes", "notes/", 720),
    ]
    lines, labels = [], []
    for name, href, x in cols:
        lines.append(f'<path class="cx-line to-seam" d="M {x} 46 C {x} 110, 405 110, 405 148"/>')
        labels.append(
            f'<a href="{href}"><rect class="cx-node" x="{x-78}" y="14" width="156" height="32" rx="16"/>'
            f'<text class="cx-label" x="{x}" y="35" text-anchor="middle">{name}</text></a>'
        )
    return f"""<div class="converge" aria-hidden="false">
<svg viewBox="0 0 810 205" role="img" aria-label="Diagram: the four funnels all converge on the seam">
  {''.join(lines)}
  {''.join(labels)}
  <a href="seam/">
    <rect class="cx-node" x="309" y="148" width="192" height="38" rx="19" style="stroke:var(--seam);stroke-width:1.5"/>
    <text class="cx-seam" x="405" y="172" text-anchor="middle">THE SEAM</text>
  </a>
</svg>
</div>"""


def build_index():
    depth = 0
    doors = []
    for i, f in enumerate(FUNNELS, 1):
        cls = "door is-seam wide" if f.get("seam") else "door"
        doors.append(f"""<a class="{cls}" href="{f['slug']}/">
  <span class="num">{i:02d}</span>
  <h3>{esc(f['name'])}</h3>
  <p>{f['blurb']}</p>
  <span class="enters">{esc(f['kicker'])}</span>
</a>""")
    body = f"""<div class="shell">
  <section class="hero">
    <h1>The Coordination Commons</h1>
    <p class="lede">The public reference behind my votes as a Cardano DRep. Everything I assert in a
    rationale is derived somewhere on these pages, so if you disagree with a vote of mine, you can go
    to the place the disagreement actually starts, and argue with that instead.</p>
    <p class="sig">{esc(SITE['author'])} · <a href="https://x.com/{esc(SITE['handle'])}" rel="me noopener">@{esc(SITE['handle'])}</a>{f" · DRep <code>{esc(SITE['drep_id'])}</code>" if SITE['drep_id'] else ""}</p>
  </section>

  <section class="claim">
    <p>Cardano is an open-source, peer-to-peer, decentralized blockchain built to enable
    self-determination through participatory constitution of a coordination commons.</p>
    <p class="attrib">The claim everything here unpacks, stated in full, with what would falsify it, on
    <a href="foundations/what-cardano-is/">What Cardano Is</a>.</p>
  </section>

  <div class="narrow" style="margin-inline:0">
    <h2 style="margin-top:0">Why this site exists</h2>
    <p>A vote is a compression. On-chain, a rationale gets a few thousand characters to carry reasoning
    that took months to build, and the parts that do the real work (what money is for, what a holder
    actually is, which rights follow and how) get squeezed into assertions that read like preferences.</p>
    <p>So the reasoning lives here instead, at full length, at stable addresses. A rationale can then do
    the thing a rationale should do: state a verdict, show the working specific to <em>this</em> action,
    and link out to the derivation rather than smuggling it in.</p>
    <p>Two commitments govern everything below. First, the rights argued for here are treated as
    <em>discovered</em> rather than decreed, which means the whole structure is exposed to being shown
    wrong, and the conditions that would show it are published rather than implied. Second, the single
    place where this argument crosses from description to prescription is marked and held in one page,
    not distributed invisibly through the rest (The Seam).</p>
  </div>

  <h2>Five ways in</h2>
  <p style="max-width:var(--measure);color:var(--muted)">Enter by the kind of attention you brought.
  Whichever you take, the paths run through the same crossing.</p>
  <div class="doors">
    {''.join(doors)}
  </div>

  {converge_svg()}

  <div class="narrow" style="margin-inline:0;margin-bottom:4rem">
    <h2>If you are here from a rationale</h2>
    <p>The link that brought you here points at a specific argument, not at this page. Its citation
    block carries the permanent URL, and its lineage panel shows what it derives from and what derives
    from it. To see the shape of the whole thing at once, use
    <a href="index-of-work/">the index of all work</a>; to see how it is meant to be cited and how it
    re-versions, see <a href="about/">About</a>.</p>
  </div>
</div>
"""
    write(["index.html"], shell(
        title=SITE["title"],
        description="The public reference corpus behind the Cardano DRep votes of Styg — "
                    "money ontology, rights derivation, the marked seam, and the voting instruments.",
        body=body, depth=depth, canonical=""))


def build_index_of_work(rendered):
    depth = 1
    r = rel(depth)
    groups = []
    for f in FUNNELS:
        items = []
        if f.get("kind") == "record":
            items.append(
                f'<li><a href="{r}{f["slug"]}/"><span class="k">{esc(f["name"])}</span>'
                f'<span class="t">The Record</span><span class="d">{f["blurb"]}</span></a></li>')
        for n in MANIFEST:
            if n["funnel"] != f["slug"]:
                continue
            info = rendered[n["path"]]
            items.append(
                f'<li><a href="{r}{n["path"]}/"><span class="k">{esc(f["name"])}</span>'
                f'<span class="t">{esc(info["title"])}</span>'
                f'<span class="d">{n.get("card","")}</span></a></li>'
            )
        groups.append(
            f'<section class="index-group"><h2>{esc(f["name"])}</h2>'
            f'<ul class="index-list">{"".join(items)}</ul></section>'
        )
    body = f"""<div class="shell">
  <div class="page-head"><div class="headwrap">
    <p class="eyebrow"><a href="{r}">Space</a><span class="sep">›</span>Index</p>
    <h1>Index of all work</h1>
    <p class="standfirst">Every published page, in reading order within its funnel. {len(MANIFEST)} documents.</p>
  </div></div>
  {''.join(groups)}
</div>
"""
    write(["index-of-work", "index.html"], shell(
        title="Index of all work", description="Every published page in the corpus, by funnel.",
        body=body, depth=depth, current="index", canonical="index-of-work/"))


def build_about():
    depth = 1
    r = rel(depth)
    body = f"""<div class="shell">
  <div class="page-head"><div class="headwrap">
    <p class="eyebrow"><a href="{r}">Space</a><span class="sep">›</span>About</p>
    <h1>About this space</h1>
    <p class="standfirst">What it is for, who wrote it, how to cite it, and the terms on which it
    expects to be wrong.</p>
  </div></div>
  <div class="doc">
    <aside class="rail">
      <h2>On this page</h2>
      <nav><ol>
        <li><a href="#what-this-is">What this is</a></li>
        <li><a href="#how-to-cite">How to cite</a></li>
        <li><a href="#versioning">Versioning</a></li>
        <li><a href="#the-seam">The seam</a></li>
        <li><a href="#disagreeing">Disagreeing well</a></li>
        <li><a href="#colophon">Colophon</a></li>
      </ol></nav>
    </aside>
    <article class="body">
      <h2 id="what-this-is">What this is<a class="anchor" href="#what-this-is">§</a></h2>
      <p>I am a Cardano DRep. This site is the reference corpus my voting rationales point into: a money
      ontology, a blockchain primer, a rights derivation, the instruments I sort and judge proposals
      with, and the record of the votes themselves.</p>
      <p>It exists because on-chain rationales are short and the reasoning behind them is not. Rather
      than re-assert a foundation in every vote, or worse, leave it implicit, I publish it once and link
      to it. That has a second effect I want: it makes the foundation attackable. A reader who thinks a
      vote of mine was wrong can find the exact page the disagreement starts on.</p>

      <h2 id="how-to-cite">How to cite<a class="anchor" href="#how-to-cite">§</a></h2>
      <p>Every page carries a citation block with its permanent URL, and every section heading is
      independently addressable — hover a heading and click the <span style="color:var(--faint)">§</span>
      to copy a deep link to that section alone. Cite the section, not the site, wherever you can.</p>
      <pre><code>Fifty, S. “&lt;Page title&gt;.” The Coordination Commons.
{esc(SITE['base'])}/&lt;funnel&gt;/&lt;page&gt;/#&lt;section&gt;</code></pre>
      <p>The corpus is public and forkable. Quote it, fork it, or argue with it in print; I would rather
      be contested accurately than agreed with vaguely.</p>

      <h2 id="versioning">Versioning<a class="anchor" href="#versioning">§</a></h2>
      <p>These documents re-version. Some of them will change substantially, and I expect parts of the
      money ontology in particular to fall away as real governance usage clarifies what actually
      mattered. Theory here is not rewritten in advance of evidence; lived usage is the mechanism by
      which the corpus updates.</p>
      <p>That creates a tension I would rather name than manage quietly: the more my votes depend on
      this corpus for their legitimacy, the more expensive it becomes to revise, which cuts directly
      against the commitment that none of it is exempt from change. The structural response is the seam,
      below.</p>

      <h2 id="the-seam">The seam<a class="anchor" href="#the-seam">§</a></h2>
      <aside class="seam-note">
        <h3>The one marked joint</h3>
        <p>This argument crosses once, from <em>what this chain is</em> to <em>what its governance owes</em>.
        I do not claim that crossing is a deduction. I claim it is a single, visible, auditable seam,
        stated openly so it can be inspected and contested rather than distributed invisibly through the
        argument where it cannot be found. A framework with one marked joint has not confused itself with
        universality. It is a framework you can audit.</p>
        <p>Pages that inherit the crossing say so, and point here:
        <a href="{r}seam/legibility/">The Legibility of the Seam</a>.</p>
      </aside>

      <h2 id="disagreeing">Disagreeing well<a class="anchor" href="#disagreeing">§</a></h2>
      <p>Four things would move me off the position, and I would rather be shown them early than late.
      They are stated in full on <a href="{r}foundations/what-cardano-is/#9-what-would-change-my-mind">the
      stance page</a>: that the productive capacity is not what the commons is for; that a condition I
      have named is politics wearing a right's clothes; that the coordination-index reading of the unit
      explains less than the store-of-value reading; or that lived autonomy is improving under a rival
      reading while my framework describes a decline.</p>
      <p>The last of those is the one I am least confident I would notice in time, and finding a sensor
      for it is an open problem I am working on in the open.</p>

      <h2 id="colophon">Colophon<a class="anchor" href="#colophon">§</a></h2>
      <p>Static HTML, one stylesheet, no framework, no analytics, no cookies, no trackers, and no
      browser storage. Nothing about your visit is recorded by this site. Set in
      <a href="https://fonts.google.com/specimen/Ysabeau+Office" rel="noopener">Ysabeau Office</a> by
      Christian Thalmann. Source documents are authored as markdown with typed frontmatter, and the site is generated
      from them once and committed as plain files.</p>
      <p>Contact: <a href="https://x.com/{esc(SITE['handle'])}" rel="me noopener">@{esc(SITE['handle'])}</a>.</p>
      {cite_block("About this space", f"{SITE['base'].rstrip('/')}/about/", depth)}
    </article>
  </div>
</div>
"""
    write(["about", "index.html"], shell(
        title="About", description="What this reference space is for, how to cite it, and the terms on "
                                   "which it expects to be wrong.",
        body=body, depth=depth, current="about", canonical="about/"))


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------


def build_extras():
    base = SITE["base"].rstrip("/")
    body = f"""<div class="shell">
  <div class="page-head"><div class="headwrap">
    <p class="eyebrow">404</p>
    <h1>No page at this address</h1>
    <p class="standfirst">Pages here are meant to be permanent, so this is more likely my mistake than
    yours. The full index of work will have what you were pointed at.</p>
    <p><a href="{base}/index-of-work/">Index of all work</a> &nbsp;·&nbsp; <a href="{base}/">Return to the space</a></p>
  </div></div>
</div>
"""
    write(["404.html"], shell(title="Not found", description="No page at this address.",
                              body=body, depth=None, canonical=None))

    base = SITE["base"].rstrip("/")
    urls = [""] + [f"{f['slug']}/" for f in FUNNELS] + [f"{n['path']}/" for n in MANIFEST] \
           + ["index-of-work/", "about/"]
    entries = "".join(f"  <url><loc>{base}/{u}</loc></url>\n" for u in urls)
    write(["sitemap.xml"],
          '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
          + entries + "</urlset>\n")

    write(["robots.txt"], f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")


def main():
    missing = [n["src"] for n in MANIFEST if not (SRC / n["src"]).exists()]
    if missing:
        sys.exit("Missing source files:\n  " + "\n  ".join(missing))

    global OUT
    if "--out" in sys.argv:
        OUT = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
    # The output directory is generated in full on every build.
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")

    # Resolve every title up front, so cross-references (prev/next, cards,
    # the index) never fall back to a slug.
    for n in MANIFEST:
        if not n.get("title"):
            fm, _ = split_frontmatter((SRC / n["src"]).read_text(encoding="utf-8"))
            t = fm.get("title")
            if isinstance(t, list):
                t = t[0]
            n["title"] = (t or n["slug"].replace("-", " ").title()).strip("\"'")

    rendered = {}
    for f in FUNNELS:
        if f.get("kind") == "record":
            build_record(f)
            continue
        nodes = [n for n in MANIFEST if n["funnel"] == f["slug"]]
        for i, n in enumerate(nodes):
            info = build_node(n, nodes[i - 1] if i else None,
                              nodes[i + 1] if i + 1 < len(nodes) else None)
            rendered[n["path"]] = info
        build_funnel(f, nodes)

    build_index()
    build_index_of_work(rendered)
    build_about()
    build_extras()
    built = {f"{n['path']}/" for n in MANIFEST} | {f"{f['slug']}/" for f in FUNNELS} | {"index-of-work/", "about/"}
    build_redirects(built)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    print(f"Built {len(MANIFEST)} node pages, {len(FUNNELS)} sections, 3 top-level pages and "
          f"{len(REDIRECTS)} redirects into {OUT}.")


if __name__ == "__main__":
    main()
