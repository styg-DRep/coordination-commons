"""The template environment, escaping, links and file output.

Templates are Jinja. Structure lives in _build/templates/; prose lives in site/copy/ and is
included as "copy/<name>.html". Autoescaping is off: values are escaped explicitly with the
`esc` filter, the same html.escape the build has always used, so output does not change.
Undefined variables are errors, so a typo in a template fails the build instead of printing
nothing. A template's final newline is dropped; the template that includes it decides spacing.
"""

import html
import traceback
from pathlib import Path

import jinja2

from .config import FUNNELS, ROOT, SITE

OUT = ROOT / "_site"   # replaced by build.py --out


def esc(s):
    return html.escape(str(s), quote=True)


def rel(depth):
    """Prefix that reaches the site root from a page `depth` levels down.
    depth=None means the page can be served at any address (the 404 page),
    so every link must be absolute."""
    if depth is None:
        return SITE["base"].rstrip("/") + "/"
    return "../" * depth if depth else "./"


ENV = jinja2.Environment(
    loader=jinja2.FileSystemLoader([ROOT / "_build" / "templates", ROOT / "site"]),
    autoescape=False,
    undefined=jinja2.StrictUndefined,
)
ENV.filters["esc"] = esc
ENV.globals.update(site=SITE, sections=FUNNELS)


def render(template, **context):
    """Render a template to a string (without a final newline)."""
    try:
        return ENV.get_template(template).render(**context)
    except jinja2.TemplateError as e:
        # Name the file the mistake is in (often an included copy file), not the page that included it.
        frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename.endswith(".html")]
        if getattr(e, "lineno", None) and getattr(e, "filename", None):
            where = f"{_short(e.filename)}, line {e.lineno}"
        elif frames:
            where = f"{_short(frames[-1].filename)}, line {frames[-1].lineno}"
        else:
            where = template
        raise SystemExit(f"error:   {where}: {e.message}") from None


def _short(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def page(template, *, depth, current=None, canonical="", **context):
    """Render a full page: the template extends base.html, which supplies the shell."""
    return render(template, r=rel(depth), depth=depth, current=current, canonical=canonical,
                  **context) + "\n"


def write(path_parts, content):
    out = Path(OUT).joinpath(*path_parts)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    return out
