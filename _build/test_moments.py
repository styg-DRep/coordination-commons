#!/usr/bin/env python3
"""Checks the rules for moments (_build/moments.py) on small fixtures. No network.

    python3 _build/test_moments.py
"""

import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import moments as M  # noqa: E402

BODY = "## Then\n\nWhat it looked like at the time.\n\n## Later\n\nMore.\n"


def moment(mid="M-2026-01-10-a", body=BODY, addenda=(), **kw):
    fm = {"id": mid, "kind": "moment", "type": "essay", "title": "A", "date": "2026-01-10", "status": "draft"}
    fm.update(kw)
    text = "---\n" + yaml.safe_dump(fm, sort_keys=False) + "---\n\n" + body
    for date, t in addenda:
        text += f"\n## Addendum — {date}\n\n{t}\n"
    return mid, text


def write(root, *items, lock=None, cals=()):
    root = Path(root)
    d = root / "content" / "moments"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.md"):
        f.unlink()
    for i, (mid, text) in enumerate(items):
        (d / f"{i:02d}-{mid.lower()}.md").write_text(text)
    log = root / "content" / "log"
    (log / "calibration").mkdir(parents=True, exist_ok=True)
    for f in (log / "calibration").glob("*.md"):
        f.unlink()
    (log / "postures").mkdir(exist_ok=True)
    (log / "postures" / "ER-01-x.md").write_text("---\nid: ER-01\nkind: posture\ndraft: true\n---\n")
    for cid, readings in cals:
        (log / "calibration" / f"{cid}-x.md").write_text(
            "---\n" + yaml.safe_dump({"id": cid, "kind": "calibration", "draft": True, "title": "C",
                                      "opened": "2026-12-01", "readings": readings}) + "---\n")
    (log / "record.yml").write_text(yaml.safe_dump([{"id": "row-1"}]))
    (root / "content" / "archive" / "rationales" / "some-rationale").mkdir(parents=True, exist_ok=True)
    (root / "content" / "corpus" / "notes").mkdir(parents=True, exist_ok=True)
    (root / "content" / "corpus" / "notes" / "a-note.md").write_text("# A\n")
    (root / "site").mkdir(exist_ok=True)
    (root / "site" / "moments.lock").write_text("".join(f"{k} {v}\n" for k, v in (lock or {}).items()))
    return root


def lock_of(*items):
    out = {}
    for mid, text in items:
        _, body, _ = M.split(text)
        out[mid] = M.digest(body)
    return out


def run(*items, lock=None, cals=(), base=None):
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        write(a, *items, lock=lock, cals=cals)
        if base is not None:
            write(b, *base["items"], lock=base.get("lock"), cals=cals)
        return M.problems(a, b if base is not None else None)


def fires(result, text):
    errors, warnings = result
    return any(text in x for x in errors + warnings)


def ok(result):
    return not result[0]


def main():
    a = moment()
    assert ok(run(a)), run(a)

    # required fields, type, status
    assert fires(run(moment(title="")), "has no `title`")
    assert fires(run(moment(type="column")), 'type "column" is not one of')
    assert fires(run(moment(status="final")), 'status "final"')
    assert fires(run(moment(), moment()), "Two moments have the id")

    # about refs
    good = [{"rel": "touches", "ref": "log/ER-01"}, {"rel": "revisits", "ref": "archive/some-rationale"},
            {"rel": "cites", "ref": "corpus/notes/a-note"}, {"rel": "on", "ref": "record/row-1"}]
    assert ok(run(moment(about=good)))
    assert fires(run(moment(about=[{"rel": "touches", "ref": "log/ER-99"}])), 'names "log/ER-99"')
    assert fires(run(moment(about=[{"ref": "log/ER-01"}])), "needs a `rel` and a `ref`")
    b = moment("M-2026-02-01-b", date="2026-02-01", about=[{"rel": "answers", "ref": "M-2026-01-10-a"}])
    assert ok(run(a, b))

    # recall
    rb = moment("M-2026-02-01-b", body="{{ recall M-2026-01-10-a #then }}\n\nNow.\n", date="2026-02-01")
    assert ok(run(a, rb)), run(a, rb)
    assert fires(run(rb), "recalls M-2026-01-10-a, which is not a moment")
    bad_anchor = moment("M-2026-02-01-b", body="{{ recall M-2026-01-10-a #nowhere }}\n", date="2026-02-01")
    assert fires(run(a, bad_anchor), "has no section with that anchor")
    pub_rb = moment("M-2026-02-01-b", body="{{ recall M-2026-01-10-a }}\n", date="2026-02-01", status="published")
    assert fires(run(a, pub_rb, lock=lock_of(pub_rb)), "recalls M-2026-01-10-a, which is still a draft")
    assert fires(run(moment(body="{{ recall M-2026-01-10-a }}\n")), "recalls itself")
    assert M.sections(BODY)["then"] == "<p>What it looked like at the time.</p>"

    # frozen on publish
    p = moment(status="published")
    assert fires(run(p), "not in site/moments.lock. Publishing freezes the body: add this line: M-2026-01-10-a sha256:")
    assert ok(run(p, lock=lock_of(p)))
    edited = moment(status="published", body=BODY.replace("the time", "the time, edited"))
    assert fires(run(edited, lock=lock_of(p)), "has changed since it was published")
    with_add = moment(status="published", addenda=[("2026-03-01", "A correction.")])
    assert ok(run(with_add, lock=lock_of(p))), "an addendum leaves the digest alone"
    assert fires(run(moment(addenda=[("March", "x")])), "must read")
    assert fires(run(moment(addenda=[("2026-03-01", "x"), ("2026-02-01", "y")])), "date order")

    # compared with the base branch
    base = {"items": [p], "lock": lock_of(p)}
    assert fires(run(lock=lock_of(p), base=base), "has been removed")
    assert fires(run(moment(), lock=lock_of(p), base=base), "returned to draft")
    base_add = {"items": [with_add], "lock": lock_of(p)}
    changed_add = moment(status="published", addenda=[("2026-03-01", "A different correction.")])
    assert fires(run(changed_add, lock=lock_of(p), base=base_add), "addendum was edited or removed")
    more = moment(status="published", addenda=[("2026-03-01", "A correction."), ("2026-04-01", "Another.")])
    assert ok(run(more, lock=lock_of(p), base=base_add))
    assert ok(run(moment(), base={"items": [moment()]})), "drafts change freely"

    # a published moment's frontmatter changes only with a new addendum
    sr_pub = dict(type="seam-review", date="2027-01-15", calibration_read=["CAL-01"], next_review="2027-06-15",
                  period={"from": "2026-07-26", "to": "2027-01-15"})
    s0 = moment("SR-2027-01", status="published", **sr_pub)
    sb = {"items": [s0], "lock": lock_of(s0)}
    cal = [("CAL-01", [])]
    moved = moment("SR-2027-01", status="published", **dict(sr_pub, next_review="2027-09-15"))
    assert fires(run(moved, lock=lock_of(s0), base=sb, cals=cal), "its `next_review` changed with no new addendum")
    widened = moment("SR-2027-01", status="published", **dict(sr_pub, period={"from": None, "to": "2027-01-15"}))
    assert fires(run(widened, lock=lock_of(s0), base=sb, cals=cal), "its `period` changed")
    explained = moment("SR-2027-01", status="published", addenda=[("2027-03-01", "Moved the next review.")],
                       **dict(sr_pub, next_review="2027-09-15"))
    assert ok(run(explained, lock=lock_of(s0), base=sb, cals=cal)), "a change with an addendum is fine"
    retyped = moment("SR-2027-01", status="published", addenda=[("2027-03-01", "x")], **dict(sr_pub, type="essay"))
    assert fires(run(retyped, lock=lock_of(s0), base=sb, cals=cal), "its `type` does not change")
    commented = ("SR-2027-01", s0[1].replace("status: published", "status: published   # frozen"))
    assert ok(run(commented, lock=lock_of(s0), base=sb, cals=cal)), "a comment is not a change"
    s_add = moment("SR-2027-01", status="published", addenda=[("2027-03-01", "One.")], **sr_pub)
    s_add_moved = moment("SR-2027-01", status="published", addenda=[("2027-03-01", "One.")],
                         **dict(sr_pub, next_review="2027-09-15"))
    assert fires(run(s_add_moved, lock=lock_of(s0), base={"items": [s_add], "lock": lock_of(s0)}, cals=cal),
                 "with no new addendum"), "an earlier addendum does not cover a new change"
    assert ok(run(moment("SR-2027-01", **dict(sr_pub, next_review="2027-09-15")),
                  base={"items": [moment("SR-2027-01", **sr_pub)]}, cals=cal)), "a draft's frontmatter changes freely"

    # the lock itself is append-only: re-hashing an edited body in the same commit fails
    assert fires(run(edited, lock=lock_of(edited), base=base), "the line for M-2026-01-10-a was changed")
    assert fires(run(p, lock={}, base=base), "the line for M-2026-01-10-a was removed")
    q = moment("M-2026-02-01-q", date="2026-02-01", status="published")
    assert ok(run(p, q, lock={**lock_of(p), **lock_of(q)}, base=base)), "adding a line is fine"

    # seam reviews
    sr = dict(type="seam-review", date="2027-01-15", calibration_read=["CAL-01"])
    assert ok(run(moment("SR-2027-01", **sr), cals=[("CAL-01", [])]))
    s_pub = moment("SR-2027-01", status="published", **sr)
    assert fires(run(s_pub, lock=lock_of(s_pub), cals=[("CAL-01", [])]), "no `next_review`")
    s_early = moment("SR-2027-01", status="published", next_review="2027-01-01", **sr)
    assert fires(run(s_early, lock=lock_of(s_early), cals=[("CAL-01", [])]), "must come after")
    s_good = moment("SR-2027-01", status="published", next_review="2027-05-15", **sr)
    assert ok(run(s_good, lock=lock_of(s_good), cals=[("CAL-01", [])]))
    assert fires(run(moment("SR-2027-01", **dict(sr, calibration_read=["CAL-07"])), cals=[("CAL-01", [])]),
                 "names CAL-07, which is not a calibration item")
    reading = [("CAL-01", [{"review": "SR-2026-09", "date": "2026-09-09", "reading": "r"}])]
    assert fires(run(moment("SR-2027-01", **sr), cals=reading), "names the seam review SR-2026-09")
    assert ok(run(moment("SR-2027-01", **sr), cals=[("CAL-01", [{"review": "SR-2027-01", "reading": "r"}])]))

    # the real repository
    errors, _ = M.problems()
    assert not errors, errors
    print("moment rules: OK")


if __name__ == "__main__":
    main()
