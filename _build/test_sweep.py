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


def text(data=None, rows=(), archived=(), locked=()):
    return S.render(S.compute(data or base(), list(rows), list(archived), list(locked), TODAY), TODAY)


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

    # the Record: unread rows, open actions named neutrally, titles from sources.yml
    rows = [{"id": "r1", "action": "gov_action1x"},
            {"id": "r2", "action": "gov_action1y", "outcome": "live", "proposed": "2026-11-30"},
            {"id": "r3", "action": "gov_action1z", "outcome": "live", "token": "NO", "checked": None},
            {"id": "r4", "act": "registration"}]
    t = text(base(sources=[{"key": "Y", "title": "Why", "record": ["r2"]}]), rows=rows)
    assert "`r1` (gov_action1x) has not been read" in t
    assert "Open for voting: Why (proposed 2026-11-30; no vote recorded)" in t
    assert "vote recorded: NO" in t
    assert "r4" not in t
    for word in ("gap", "missing", "should vote", "overdue"):
        assert word not in t.split("### The Record")[1].split("###")[0], word   # invariant 10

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
    assert "1 items not yet read (CAL-01)" in t

    print("sweep rules: OK")


if __name__ == "__main__":
    main()
