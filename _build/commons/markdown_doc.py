"""Reading documents: the lenient frontmatter parser, export cleanup, markdown, heading anchors."""

import html
import re

import markdown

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
