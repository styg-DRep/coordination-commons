"""
The site generator, split by concern. _build/build.py is the entry point.

    config.py         site/*.yml and content/: SITE, FUNNELS (the sections), MANIFEST, ALIASES, REDIRECTS
    markdown_doc.py   frontmatter, cleanup, markdown rendering, heading anchors
    edges.py          lineage edges from frontmatter
    render.py         the template environment, escaping, links, writing files
    pages.py          one builder per kind of page
    log.py            the Log section (content/log/)

Page structure lives in _build/templates/; every piece of prose lives in site/copy/.
"""
