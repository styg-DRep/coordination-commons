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

Where things live:
    site/*.yml, and the `site:` block of each document under content/   the site's shape
    site/copy/            every piece of prose that is not a document (home, About, footer, notes)
    _build/templates/     page structure (Jinja)
    _build/commons/       the generator: config, markdown, edges, render, pages
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commons import log, moments_pages, pages, render  # noqa: E402
from commons.config import (ALIASES, FUNNELS, MANIFEST, REDIRECTS, ROOT, SITE, SRC,  # noqa: E402,F401
                            FUNNEL_BY_SLUG, MANIFEST_BY_SLUG)
from commons.markdown_doc import split_frontmatter  # noqa: E402

OUT = ROOT / "_site"


def main():
    missing = [n["src"] for n in MANIFEST if not (SRC / n["src"]).exists()]
    if missing:
        sys.exit("Missing source files:\n  " + "\n  ".join(missing))

    out = OUT
    if "--out" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--out") + 1]).resolve()
    render.OUT = out
    # The output directory is generated in full on every build.
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    shutil.copytree(ROOT / "assets", out / "assets")

    # Resolve every title up front, so cross-references (prev/next, cards,
    # the index) never fall back to a slug.
    for n in MANIFEST:
        if not n.get("title"):
            fm, _ = split_frontmatter((SRC / n["src"]).read_text(encoding="utf-8"))
            t = fm.get("title")
            if isinstance(t, list):
                t = t[0]
            n["title"] = (t or n["slug"].replace("-", " ").title()).strip("\"'")

    log_built = set()
    for f in FUNNELS:
        if f.get("kind") == "record":
            pages.build_record(f)
            continue
        if f.get("kind") == "log":
            log_built |= log.build_log(f)
            continue
        if f.get("kind") == "moments":
            log_built |= moments_pages.build_moments(f)
            continue
        nodes = [n for n in MANIFEST if n["funnel"] == f["slug"]]
        for i, n in enumerate(nodes):
            pages.build_node(n, nodes[i - 1] if i else None, nodes[i + 1] if i + 1 < len(nodes) else None)
        pages.build_section(f, nodes)

    pages.build_home()
    pages.build_index_of_work()
    pages.build_about()
    pages.build_extras()
    built = {f"{n['path']}/" for n in MANIFEST} | {f"{f['slug']}/" for f in FUNNELS} | {"index-of-work/", "about/"} | log_built
    pages.build_redirects(built)
    (out / ".nojekyll").write_text("", encoding="utf-8")

    print(f"Built {len(MANIFEST)} node pages, {len(FUNNELS)} sections, {len(log_built)} log pages, "
          f"3 top-level pages and {len(REDIRECTS)} redirects into {out}.")


if __name__ == "__main__":
    main()
