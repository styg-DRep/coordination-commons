---
# content/log/calibration/CAL-02-spine-3-usage.md  — worked example
id: CAL-02
kind: calibration
title: "Spine 3 usage rate"
instrument: abstention-spines
question: >
  Spine 3 (burden contested at the margin) has not been used in any run. Is it well guarded,
  or unreachable?
opened: 2026-12-03
readings:                  # one per seam review; written by the author during the review
  - review: SR-2027-01     # the seam-review moment that read it
    date: null
    reading: null
    counts: { runs_since_last_review: 8, uses: 0, nearest: [openzeppelin, aurora, republic] }
---

F4 in the pipeline coherence pass makes the usage rate a seam-review reading. Zero uses in eight
runs fits both explanations. A useful test is to look at the three nearest approaches together
and ask whether any of them would have warranted the spine under a different reading of the
anti-tuning guard.
