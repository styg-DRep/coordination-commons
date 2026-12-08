"""Site configuration and content, read once from site/ and content/ (see _build/content.py)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import content  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT   # document paths in MANIFEST are relative to the repository root

try:
    SITE = content.load_site()
    FUNNELS = content.load_sections()
    MANIFEST = content.load_manifest(FUNNELS)
    REDIRECTS = content.load_redirects()
except content.ContentError as e:
    sys.exit(f"error:   {e}")
# The Moments section appears once a moment is published; drafts are never built.
sys.path.insert(0, str(ROOT / "_build"))
import moments as _moments  # noqa: E402
if not _moments.published(ROOT):
    FUNNELS = [f for f in FUNNELS if f.get("kind") != "moments"]
FUNNEL_BY_SLUG = {f["slug"]: f for f in FUNNELS}

MANIFEST_BY_SLUG = {}
for n in MANIFEST:
    n["path"] = f"{n['funnel']}/{n['slug']}"
    MANIFEST_BY_SLUG[n["path"]] = n

# Aliases for resolving frontmatter `edges:` targets to real pages.
ALIASES = content.load_aliases(MANIFEST)
