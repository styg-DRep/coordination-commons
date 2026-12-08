#!/usr/bin/env python3
"""Builds the site from a scratch copy of the repository in which three moments are published,
and checks the pages, recalls, backlinks and a seam review's counts. Nothing here touches the real
content; no network.

    python3 _build/test_moment_pages.py [--keep]      # --keep leaves the copy and prints its path
"""

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_build"))
import moments as M  # noqa: E402

FIRST = """## Then

What the first piece saw, at the time it saw it.

## Later

A second section.
"""
SECOND = """{{ recall M-2026-11-01-first #then }}

What the second piece makes of it now.
"""


def fm(**kw):
    return "---\n" + yaml.safe_dump(kw, sort_keys=False, allow_unicode=True) + "---\n\n"


def main():
    keep = "--keep" in sys.argv
    tmp = Path(tempfile.mkdtemp(prefix="moments-"))
    copy = tmp / "repo"
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "_site", "__pycache__"))
    moments = copy / "content" / "moments"
    rows = yaml.safe_load((copy / "content/log/record.yml").read_text())
    row = next(r for r in rows if r.get("rationale") and r.get("date"))

    first = fm(id="M-2026-11-01-first", kind="moment", type="essay", title="The first piece",
               date="2026-11-01", status="published",
               about=[{"rel": "touches", "ref": "log/ER-01"},
                      {"rel": "cites", "ref": "corpus/notes/tenets-to-rights"},
                      {"rel": "revisits", "ref": f"archive/{row['rationale']}"}]) + FIRST
    second = fm(id="M-2026-12-01-second", kind="moment", type="note", title="The second piece",
                date="2026-12-01", status="published",
                about=[{"rel": "answers", "ref": "M-2026-11-01-first"}]) + SECOND \
        + "\n## Addendum — 2026-12-05\n\nA correction, dated.\n"
    draft = fm(id="M-2026-12-03-draft", kind="moment", type="note", title="Not yet", date="2026-12-03",
               status="draft") + "Unfinished.\n"
    (moments / "2026-11-01-first.md").write_text(first)
    (moments / "2026-12-01-second.md").write_text(second)
    (moments / "2026-12-03-draft.md").write_text(draft)

    sr_path = moments / "2027-01-15-seam-review.md"
    sr = sr_path.read_text()
    sr = sr.replace("status: draft ", "status: published ").replace("  from: null", "  from: 2026-10-01") \
           .replace("next_review: null", "next_review: 2027-05-15") + "\nThe readings, in the author's words.\n"
    sr_path.write_text(sr)

    cal = next((copy / "content/log/calibration").glob("CAL-08-*.md"))
    text = cal.read_text()
    text = text.replace("readings: []", "readings:\n- review: SR-2027-01\n  date: '2027-01-15'\n  reading: held\n"
                        "  sources:\n  - url: https://cips.cardano.org/cip/CIP-1694\n")
    assert "review: SR-2027-01" in text, "CAL-08 fixture: expected `readings: []`"
    cal.write_text(text)

    lock = copy / "site" / "moments.lock"
    lines = []
    for m in M.load(copy):
        if m.get("status") == "published":
            lines.append(f'{m["id"]} {m["_digest"]}\n')
    lock.write_text(lock.read_text() + "".join(lines))

    out = subprocess.run([sys.executable, "_build/build.py"], cwd=copy, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    val = subprocess.run([sys.executable, "_build/validate.py"], cwd=copy, capture_output=True, text=True)
    assert val.returncode == 0 and "OK —" in val.stdout, val.stdout + val.stderr
    site = copy / "_site"

    def page(p):
        f = site / p / "index.html"
        assert f.exists(), f"{p} was not built"
        return f.read_text()

    idx = page("moments")
    assert idx.index("The second piece") < idx.index("The first piece"), "newest first"
    assert "Not yet" not in idx and not (site / "moments/m-2026-12-03-draft").exists(), "drafts are not built"
    assert 'href="../moments/"' in page("index-of-work") or ">Moments<" in page("index-of-work")
    assert re.search(r'<nav[^>]*>.*?Moments', page("about"), re.S), "Moments is in the navigation"

    second_html = page("moments/m-2026-12-01-second")
    assert 'class="recall"' in second_html and "What the first piece saw, at the time it saw it." in second_html
    assert 'href="../../moments/m-2026-11-01-first/#then"' in second_html
    assert "<time datetime=\"2026-11-01\">2026-11-01</time>" in second_html, "the recall carries its date"
    assert "{{ recall" not in second_html
    assert 'id="addendum-2026-12-05"' in second_html and "A correction, dated." in second_html

    first_html = page("moments/m-2026-11-01-first")
    assert 'id="recalled-by"' in first_html and "The second piece" in first_html
    assert 'id="discussed-in"' in first_html, "a moment named in another's `about` lists it"
    assert ">About<" in first_html and "ER-01" in first_html

    assert 'id="discussed-in"' in page("log/er-01") and "The first piece" in page("log/er-01")
    assert "The first piece" in page("notes/tenets-to-rights").split('id="discussed-in"')[1]
    rec = page("record")
    row_html = rec.split(f'id="{row["id"]}"')[1].split("</li>")[0]
    assert "Discussed in" in row_html and "The first piece" in row_html, "archive refs reach the Record row"

    sr_html = page("moments/sr-2027-01")
    assert 'id="the-period"' in sr_html and "2026-10-01 to 2027-01-15" in sr_html
    assert re.search(r"\d+ votes? on chain \(YES \d+, NO \d+, ABSTAIN \d+\); \d+ anchored a rationale on chain", sr_html)
    assert "with the framework" not in sr_html and not re.search(r"\b0 (with|anchored|of them)", sr_html), \
        "an unset field or a zero is never shown as a count of votes without something (invariant 10)"
    assert re.search(r"CAL-08</a>[^<]*<span class=\"tag-outside\">", sr_html), "CAL-08 rests on an outside source"
    assert "no reading names this review" in sr_html
    assert "Next seam review</b> 2027-05-15" in sr_html

    if keep:
        print(f"kept: {copy}")
    else:
        shutil.rmtree(tmp)
    print("moment pages: OK")


if __name__ == "__main__":
    main()
