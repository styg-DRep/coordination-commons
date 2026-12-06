---
# content/log/threads/TL-02-planning-rate-and-buffered-fees.md  — worked example
id: TL-02
kind: thread
title: "Planning-rate convention and fees on the buffered base"
state: candidate            # watching | accumulating | candidate | routed | dormant | closed
routes_to:
  - { kind: proposal, name: "Reference-rate convention", destination: undecided }
  - { kind: process, name: "Administration fee on contract value", destination: "raise with administrator" }
next_sensor: "the next administered withdrawal"
instances:                  # append-only once reviewed; source is a key in sources.yml; the date comes from its Record row
  - { source: OZ, entry: T-3, note: "fee computed on the buffered ada base" }
  - { source: GE, entry: "§2.6", note: "priced at US$0.20; market ≈ 0.15" }
  - { source: MITH, entry: T-7, note: "second November instance at US$0.20" }
  - { source: REP, entry: T-2, note: "mirror case at US$0.10; over-withdrawal" }
  - { source: REP, entry: T-3, note: "second instance of the buffered-base fee" }
  # A mistaken instance is never deleted; it is marked:
  # - { …, retracted: true, retracted_reason: "…" }
reading_history:
  - { date: 2026-12-03, change: "consolidated from A.6 sections" }
---

In one month, requests priced above and below the market reached the same ballot with no
convention for either, and administrator revenue scales with the vendor's conversion buffer.
Both are cheap to standardise. The rate problem is the stronger candidate for a proposal; the
fee problem is better raised directly with the administrator.
