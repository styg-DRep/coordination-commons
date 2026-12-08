#!/usr/bin/env python3
"""
Check the built site against the commitments it makes to people who cite it.

    python3 _build/build.py && python3 _build/validate.py            # checks _site/
    python3 _build/validate.py --site DIR                           # checks another build

Errors (exit 1):
  - a document's site block is missing a required key, names an unknown section,
    has a slug that is not lowercase-and-hyphens, or is not valid YAML
  - SITE["base"] is not the published https address
  - a path in site/urls.lock is not served by the build
  - an internal link points at a page the build does not produce

Warnings (exit 0):
  - a heading id in site/anchors.lock has disappeared (rationales on chain may cite it;
    keep the old id on the renamed heading with {#old-id})
  - the build serves a path that is not yet in site/urls.lock (add it once published)

Draft log pages (an entry with `draft: true`) are not for citation, so they are not expected in
site/urls.lock. Each must carry the draft banner and a noindex tag, or the check fails.

The messages are written to be read by whoever is maintaining the site, person or agent.
"""

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = ROOT / "_site"   # replaced by --site
sys.path.insert(0, str(ROOT / "_build"))
import build  # noqa: E402  (module-level code only defines configuration)

URLS_LOCK = ROOT / "site" / "urls.lock"
ANCHORS_LOCK = ROOT / "site" / "anchors.lock"
SKIP_DIRS = {"assets"}

errors, warnings = [], []


def read_lock(path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def html_pages():
    for p in sorted(SITE_DIR.rglob("*.html")):
        rel = p.relative_to(SITE_DIR)
        if rel.parts and rel.parts[0] in SKIP_DIRS:
            continue
        yield p, rel


def served_paths():
    paths = set()
    for p in SITE_DIR.rglob("index.html"):
        rel = p.relative_to(SITE_DIR)
        if rel.parts and rel.parts[0] in SKIP_DIRS:
            continue
        d = rel.parent.as_posix()
        paths.add("/" if d == "." else d + "/")
    return paths


def check_config():
    base = build.SITE.get("base", "")
    if not base.startswith("https://") or base.endswith(".git") or "github.com/" in base:
        errors.append(f'SITE["base"] is "{base}". It must be the published address '
                      f'(https://styg-DRep.github.io/coordination-commons), or every canonical '
                      f'link and citation block will point somewhere that does not serve the site.')
    # Documents and their site blocks are checked as they load (_build/content.py); a problem
    # there stops this script with a one-line error before it reaches this point.


def check_urls(served, drafts=frozenset()):
    locked = read_lock(URLS_LOCK)
    if not locked:
        errors.append("site/urls.lock is missing or empty.")
    for path in locked:
        if path not in served:
            errors.append(f'"{path}" was published and is cited from elsewhere, but the build no longer '
                          f'serves it. Restore it, or (later phases) add a redirect.')
    for path in sorted(served - set(locked) - set(drafts)):
        warnings.append(f'"{path}" is served but not in site/urls.lock. Add it when it is meant to be permanent.')


def check_links(served):
    base = build.SITE["base"].rstrip("/") + "/"
    for p, rel in html_pages():
        where = rel.as_posix()
        text = p.read_text(encoding="utf-8")
        for href in re.findall(r'(?:href|src)="([^"]+)"', text):
            href = html.unescape(href).split("#", 1)[0]
            if href.startswith(base):                      # absolute link to this site
                target = (SITE_DIR / href[len(base):]).resolve()
            elif re.match(r"^(https?:|mailto:)", href) or not href:
                continue
            elif href.startswith("/"):
                errors.append(f'{where} links to "{href}", which leaves the project path on GitHub Pages. '
                              f'Use a relative link, or the full {base} address.')
                continue
            else:
                target = (p.parent / href).resolve()
            try:
                t = target.relative_to(SITE_DIR).as_posix()
            except ValueError:
                errors.append(f"{where} links outside the site: {href}")
                continue
            if (SITE_DIR / t).is_file():
                continue
            t = "/" if t in (".", "") else t.rstrip("/") + "/"
            if t not in served:
                errors.append(f'{where} links to "{t}", which the build does not produce.')


def page_ids(path):
    page = SITE_DIR / path / "index.html" if path != "/" else SITE_DIR / "index.html"
    return set(re.findall(r'id="([^"]+)"', page.read_text(encoding="utf-8"))) if page.exists() else None


def check_redirects(served):
    redirects = build.REDIRECTS
    for src, dst in redirects.items():
        if src not in served:
            errors.append(f'The redirect from "{src}" was not written by the build.')
        path, _, frag = dst.partition("#")
        path = path or "/"
        if path in redirects:
            errors.append(f'"{src}" redirects to "{dst}", which is itself a redirect. Point it at the final page.')
            continue
        ids = page_ids(path)
        if ids is None:
            errors.append(f'"{src}" redirects to "{dst}", but the build does not produce "{path}".')
        elif frag and frag not in ids:
            errors.append(f'"{src}" redirects to "{dst}", but "{path}" has no "#{frag}". If it is a Record '
                          f'row, check its id in content/log/record.yml.')


def check_anchors():
    redirected = 0
    for entry in read_lock(ANCHORS_LOCK):
        path, _, anchor = entry.partition("#")
        if path in build.REDIRECTS:
            redirected += 1          # section links into a moved page land on its redirect target
            continue
        page = SITE_DIR / path / "index.html" if path != "/" else SITE_DIR / "index.html"
        if not page.exists() or f'id="{anchor}"' not in page.read_text(encoding="utf-8"):
            warnings.append(f'Anchor "{path}#{anchor}" has disappeared. If a heading was renamed, add '
                            f'{{#{anchor}}} to it in the markdown so cited links keep working.')
    return redirected


ARCHIVE_LOCK = ROOT / "site" / "archive.lock"


def archive_digest(path):
    """sha256 of an archived rationale's body: everything after the frontmatter, up to the first
    '## Addendum' heading. Corrections go under such a heading at the end and leave the digest alone."""
    import hashlib
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    text = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.S)
    text = re.split(r"(?m)^#{1,6}\s+Addendum\b", text, maxsplit=1)[0]
    return "sha256:" + hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def check_archive():
    """Archived rationales are frozen: their bodies must match site/archive.lock."""
    locked = dict(line.split(None, 1) for line in read_lock(ARCHIVE_LOCK))
    archive = ROOT / "content" / "archive" / "rationales"
    for d in sorted(p for p in archive.iterdir() if (p / "rationale.md").exists()):
        digest = archive_digest(d / "rationale.md")
        if d.name not in locked:
            warnings.append(f'Archived rationale "{d.name}" is not in site/archive.lock. Once it is final, '
                            f'add this line: {d.name} {digest}')
        elif locked[d.name] != digest:
            errors.append(f'Archived rationale "{d.name}" has changed since it was locked. An archived '
                          f'rationale is kept as written; put a correction under an "## Addendum — <date>" '
                          f'heading at the end instead of editing the text above it.')


def check_drafts(drafts):
    """A draft log page says so on the page and keeps out of search engines."""
    for path in sorted(drafts):
        page = SITE_DIR / path / "index.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        if 'class="log-draft"' not in text:
            errors.append(f'"{path}" is a draft log entry but its page has no draft banner '
                          f'(site/copy/log-draft.html). A draft must say so where it is read.')
        if '<meta name="robots" content="noindex">' not in text:
            errors.append(f'"{path}" is a draft log entry but its page is not marked noindex.')


def check_log(base):
    """The trajectory log's rules (_build/trajectory.py), compared with the base branch when given."""
    import trajectory
    errs, warns = trajectory.problems(ROOT, base)
    errors.extend(errs)
    warnings.extend(warns)


def check_moments(base):
    """Moments (_build/moments.py): references, recalls, freezing on publish, seam reviews."""
    import moments
    errs, warns = moments.problems(ROOT, base)
    errors.extend(errs)
    warnings.extend(warns)


def check_record():
    """The Record's own consistency: ids, duplicates, and rationale links that match their action."""
    import record_sync
    path = ROOT / "content" / "log" / "record.yml"
    if not path.exists():
        return
    try:
        rows = record_sync.load_record()
    except Exception as e:  # noqa: BLE001 — report any parse failure in plain language
        errors.append(f"content/log/record.yml could not be read: {e}")
        return
    errors.extend(record_sync.record_problems(rows))


def main():
    global SITE_DIR
    if "--site" in sys.argv:
        SITE_DIR = Path(sys.argv[sys.argv.index("--site") + 1]).resolve()
    if not (SITE_DIR / "index.html").exists():
        print(f"error:   No built site at {SITE_DIR}. Run python3 _build/build.py first.")
        sys.exit(1)
    check_config()
    served = served_paths()
    from commons import log as log_pages
    drafts = log_pages.draft_paths() & served
    check_urls(served, drafts)
    check_drafts(drafts)
    check_links(served)
    check_redirects(served)
    redirected = check_anchors()
    check_record()
    check_archive()
    base = Path(sys.argv[sys.argv.index("--base") + 1]).resolve() if "--base" in sys.argv else None
    check_log(base)
    check_moments(base)
    if base is None:
        print("note:    no --base given, so the log's append-only and deferral rules were not compared "
              "with the base branch.")
    for w in sorted(set(warnings)):
        print("warning:", w)
    for e in sorted(set(errors)):
        print("error:  ", e)
    if errors:
        print(f"\n{len(set(errors))} error(s). Nothing should be published until these are fixed.")
        sys.exit(1)
    moved = f" ({len(build.REDIRECTS)} by redirect; {redirected} locked anchors land on a redirect target)" \
        if build.REDIRECTS else ""
    unlocked = f", {len(drafts)} draft log pages (not for citation, not locked)" if drafts else ""
    print(f"OK — {len(served)} pages served{moved}{unlocked}, every locked URL present, no broken internal "
          f"links, Record consistent, log consistent, moments consistent.")


if __name__ == "__main__":
    main()
