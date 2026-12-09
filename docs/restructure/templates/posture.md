---
# content/log/postures/ER-04-mithril-q1-2027.md  — worked example
id: ER-04
kind: posture
title: "Mithril Q1 2027"
posture: "Fund Mithril's continuity; write the boundary down."
source: { key: MITH, entry: T-9 }   # key from content/log/sources.yml; the outcome comes from its Record row
derivation: >
  The request continues a live contract (CTW-26-0013) whose maintenance and hosting
  milestones are defined in the same words over windows that may overlap, and the
  action gives no boundary a reviewer could check. Priced at US$0.20 against a market
  near US$0.15, under a rule that lets scope fall without saying what falls.
lift:
  - Boundary statement against CTW-26-0013, with reviewer confirmation at acceptance
  - Current-rate pricing, or a published order in which milestones would be dropped
  - Cost basis per line, and acceptance criteria for hosting
harden:
  - A longer-term plan that repeats unreconciled continuation
watch:                         # what could move it either way: sensors, not conditions
  - whether the predecessor's second milestone set unlocks on time
review_by: 2027-01-08          # required once reviewed — Validate refuses a reviewed posture without it
review_events:
  - resubmission
  - PSSC funding, if enacted
  - predecessor second milestone set unlocks (2027-01-30)
  - longer-term plan (expected April 2027)
status: live                   # live | lifted | hardened | closed  (suspended is derived when review_by passes)
threads: [TL-02, TL-03]
history:
  - { date: 2026-12-01, change: "opened" }
  # Deferring review_by requires an entry here, e.g.
  # - { date: 2027-01-08, change: "review deferred to 2027-02-05", reason: "awaiting PSSC schedule" }
---

Mithril is one of the clearest commons goods the treasury funds, and the record on the
predecessor grant is good. This position supports its continuity and contests only the
missing boundary between consecutive grants. It lifts when the boundary is written down.
