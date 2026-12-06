"""Lineage edges: `edges:` in a document's frontmatter, resolved to pages through aliases."""

import re

from .config import ALIASES
from .render import esc, rel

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
