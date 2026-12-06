---
id: CAL-08
kind: calibration
draft: true
title: Failure by non-participation
instrument: the ballot
opened: '2026-12-04'
sources:
- url: https://cips.cardano.org/cip/CIP-1694
  note: registered DRep stake that does not vote counts as No; Abstain is excluded from the active voting
    stake; an action not ratified by its deadline expires
test: Shown wrong if, across actions that expire in the watch period, the stake against them is carried
  mostly by explicit No votes rather than by registered stake that did not vote. Countable per action
  from Koios proposal_voting_summary; no count has been made yet.
readings: []
---

A stated trend: actions failing because they do not reach participation thresholds, rather than through explicit NOs, even where NOs lead the count (Ikigai TWD; the expected holiday lull, roughly 18 Dec – 7 Jan, with no submissions anticipated for that reason). If it holds, the ballot's effective outcome is increasingly set by inertness rather than by votes cast, which bears directly on the spines' directional-effect reasoning about abstention. Watch, not yet a thread.
