#!/usr/bin/env python3
"""Checks the sweep's rules (_build/sweep.py) on small fixtures. No files, no network.

    python3 _build/test_sweep.py
"""

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep as S  # noqa: E402

TODAY = dt.date(2026, 12, 6)


def base(**kw):
    d = {"postures": [], "threads": [], "reflexive": [], "calibration": [], "entities": [], "pipeline": [],
         "sources": []}
    d.update(kw)
    return d


def text(data=None, rows=(), archived=(), locked=(), pr=None, asof="2026-12-05"):
    data = data or base()
    return S.render(S.compute(data, list(rows), list(archived), list(locked), TODAY, pr), TODAY,
                    S.information(data, list(rows), asof))


def main():
    assert "Nothing is due." in text()

    # review dates: passed, near, far, closed, undated draft
    ps = [{"id": "ER-01", "title": "A", "status": "live", "review_by": "2026-12-01"},
          {"id": "ER-02", "title": "B", "status": "live", "review_by": "2026-12-20"},
          {"id": "ER-03", "title": "C", "status": "live", "review_by": "2027-06-01"},
          {"id": "ER-04", "title": "D", "status": "closed", "review_by": "2026-01-01"},
          {"id": "ER-05", "title": "E", "status": "live", "draft": True}]
    t = text(base(postures=ps))
    assert "ER-01 · A: review date 2026-12-01 has passed (5 days)" in t
    assert "ER-02 · B: review date 2026-12-20, in 14 days" in t
    assert "ER-03" not in t.split("### Drafts")[0] and "ER-04" not in t
    assert "1 draft positions have no review date yet (ER-05)" in t
    assert t.index("ER-01") < t.index("ER-02")

    # the Record: unread rows; open actions only after the due list, under For information
    rows = [{"id": "r1", "action": "gov_action1x"},
            {"id": "r2", "action": "gov_action1y", "outcome": "live", "proposed": "2026-11-30", "checked": "2026-12-01"},
            {"id": "r3", "action": "gov_action1z", "outcome": "live", "token": "NO", "checked": None},
            {"id": "r4", "act": "registration"}]
    t = text(base(sources=[{"key": "Y", "title": "Why", "record": ["r2"]}]), rows=rows)
    assert "`r1` (gov_action1x) has not been read" in t
    due, info = t.split(S.INFO)
    assert "Why" not in due and "gov_action1z" not in due          # invariant 10: never among what is due
    assert "- Why (proposed 2026-11-30; no vote on chain)" in info
    assert "vote on chain: NO" in info
    assert "(2026-12-05)" in info and S.CIP1694 in info             # as of when; outside source for "open"
    assert "r4" not in t
    for word in ("gap", "missing", "should vote", "overdue", "due"):
        assert word not in info.split("\n", 2)[2], word
    assert S.INFO not in text()                                     # no section when nothing is open
    assert "Nothing is due." in text(rows=[rows[1]])               # open actions alone are not due
    assert "pull request open: https://x/pr/9" in text(pr="https://x/pr/9")

    # archive locks
    t = text(archived=["a", "b"], locked=["a"])
    assert "`b` is not yet locked" in t and "`a`" not in t

    # drafts, evidence, calibration
    t = text(base(threads=[{"id": "TL-01", "draft": True}, {"id": "TL-02"}],
                  entities=[{"id": "e", "name": "E", "in_scope_because": [{"claim": "c", "evidence": []},
                                                                          {"claim": "d", "evidence": [{"gaid": "g"}]}]}],
                  calibration=[{"id": "CAL-01", "readings": []}, {"id": "CAL-02", "readings": [{"review": "SR"}]}]))
    assert "threads: 1 of 2 in draft" in t
    assert 'E: "c" has no outside evidence' in t and '"d"' not in t
    assert "1 calibration items not yet read (CAL-01). They are read at a seam review; none has a date yet" in t

    # seam reviews
    def sweep_with(ms, cal=True):
        data = base(calibration=[{"id": "CAL-01", "readings": []}] if cal else [])
        return S.render(S.compute(data, [], [], [], TODAY, None, ms), TODAY)
    sr = {"id": "SR-2027-01", "type": "seam-review", "title": "Seam review", "status": "draft"}
    far = sweep_with([dict(sr, date="2027-01-15")])
    assert "SR-2027-01 (Seam review) is dated" not in far                    # 40 days: not yet near
    assert "read at the next seam review (SR-2027-01, 2027-01-15)" in far
    assert "is dated 2026-12-20, in 14 days" in sweep_with([dict(sr, date="2026-12-20")])
    assert "has passed (5 days), and is not published" in sweep_with([dict(sr, date="2026-12-01")])
    done = dict(sr, status="published", date="2026-09-09")
    assert "named by SR-2027-01 for 2026-12-01, has passed (5 days) and none is drafted" in sweep_with(
        [dict(done, next_review="2026-12-01")])
    assert "none is drafted" not in sweep_with([dict(done, next_review="2026-12-01"),
                                                dict(sr, id="SR-2027-02", date="2027-03-01")])
    assert "is in 9 days and none is drafted" in sweep_with([dict(done, next_review="2026-12-15")], cal=False)

    print("sweep rules: OK")


if __name__ == "__main__":
    main()
