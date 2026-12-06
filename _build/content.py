"""
Load the site's configuration and content from the repository.

    site/site.yml        site-wide settings (title, author, base address, DRep ID)
    site/sections.yml    the sections, in navigation order
    site/redirects.yml   old addresses and where they now lead
    content/**/*.md      every document; a document is published when its frontmatter
                         carries a `site:` block

The author's own frontmatter is left as written and read by build.py's lenient parser.
Only the `site:` block is read here, as YAML. Errors are raised with messages written for
whoever is maintaining the site.
"""

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
FM_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED = ("section", "slug", "order", "kicker", "card")


class ContentError(Exception):
    pass


def _yaml(path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ContentError(f"{path.relative_to(ROOT)} is not valid YAML: {e}") from None


def load_site():
    return _yaml(ROOT / "site" / "site.yml")


def load_sections():
    return _yaml(ROOT / "site" / "sections.yml")


REDIRECT_RE = re.compile(r"^(?:[a-z0-9]+(?:-[a-z0-9]+)*/)+$")
TARGET_RE = re.compile(r"^(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*(?:#[A-Za-z0-9][\w.\-]*)?$")


def load_redirects():
    """Old path -> new target, from site/redirects.yml. Paths end in '/', targets may carry '#id'."""
    path = ROOT / "site" / "redirects.yml"
    if not path.exists():
        return {}
    data = _yaml(path) or {}
    if not isinstance(data, dict):
        raise ContentError("site/redirects.yml must map each old path to its new target.")
    out = {}
    for src, dst in data.items():
        src, dst = str(src), str(dst)
        if not REDIRECT_RE.match(src):
            raise ContentError(f'Redirect "{src}" must be a site path such as rationales/old-page/ '
                               f"(lowercase words and hyphens, ending in /).")
        if not dst or not TARGET_RE.match(dst):
            raise ContentError(f'Redirect "{src}" points at "{dst}", which is not a site path such as '
                               f"record/ or record/#row-id.")
        out[src] = dst
    return out


def site_block(path):
    """Return the `site:` block of a document's frontmatter, or None if it has none."""
    m = FM_RE.match(path.read_text(encoding="utf-8"))
    if not m:
        return None
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        raise ContentError(
            f"The frontmatter of {path.relative_to(ROOT)} is not valid YAML, so its site metadata "
            f"cannot be read. Usually a value containing a colon needs quotes. ({e})") from None
    return fm.get("site") if isinstance(fm, dict) else None


def load_manifest(sections):
    """Every published document, ordered by section and then by `order`."""
    section_index = {s["slug"]: i for i, s in enumerate(sections)}
    nodes, seen = [], {}
    for path in sorted(CONTENT.rglob("*.md")):
        block = site_block(path)
        if not block:
            continue
        rel = path.relative_to(ROOT).as_posix()
        missing = [k for k in REQUIRED if k not in block]
        if missing:
            raise ContentError(f"{rel}: the site block is missing {', '.join(missing)}.")
        if block["section"] not in section_index:
            raise ContentError(f'{rel}: section "{block["section"]}" is not in site/sections.yml.')
        if not SLUG_RE.match(str(block["slug"])):
            raise ContentError(f'{rel}: slug "{block["slug"]}" must be lowercase words joined by hyphens.')
        node = {k: v for k, v in block.items() if k not in ("section", "order", "aliases")}
        if "edges_extra" in node:
            node["edges_extra"] = [(e["rel"], e["label"], e.get("target")) for e in node["edges_extra"]]
        node["funnel"] = block["section"]
        node["src"] = rel
        node["path"] = f'{block["section"]}/{block["slug"]}'
        node["_order"] = (section_index[block["section"]], block["order"])
        node["_aliases"] = list(block.get("aliases") or [])
        if node["path"] in seen:
            raise ContentError(f'{rel} and {seen[node["path"]]} both publish to {node["path"]}/.')
        seen[node["path"]] = rel
        nodes.append(node)
    nodes.sort(key=lambda n: n["_order"])
    return nodes


def load_aliases(nodes):
    """The names other documents use for each published document, from its `aliases` list."""
    aliases = {}
    for n in nodes:
        for a in n["_aliases"]:
            key = str(a).strip().lower()
            if key in aliases and aliases[key] != n["path"]:
                raise ContentError(f'Alias "{a}" is claimed by both {aliases[key]} and {n["path"]}.')
            aliases[key] = n["path"]
    return aliases
