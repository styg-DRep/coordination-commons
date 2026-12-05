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
instances:                  # append-only: CI fails if an existing item is removed or edited
  - { date: 2026-10-08, source: 2026-10-08-openzeppelin-stack, entry: T-3, note: "fee computed on the buffered ada base" }
  - { date: 2026-11-22, source: 2026-11-22-cardano-global-events-2027, entry: "§2.6", note: "priced at US$0.20; market ≈ 0.15" }
  - { date: 2026-12-01, source: 2026-12-01-mithril-q1-2027, entry: T-7, note: "second November instance at US$0.20" }
  - { date: 2026-12-02, source: 2026-12-02-republic-integration, entry: T-2, note: "mirror case at US$0.10; over-withdrawal" }
  - { date: 2026-12-02, source: 2026-12-02-republic-integration, entry: T-3, note: "second instance of the buffered-base fee" }
  # A mistaken instance is never deleted; it is marked:
  # - { …, retracted: true, retracted_reason: "…" }
reading_history:
  - { date: 2026-12-03, change: "consolidated from A.6 sections" }
---

In one month, requests priced above and below the market reached the same ballot with no
convention for either, and administrator revenue scales with the vendor's conversion buffer.
Both are cheap to standardise. The rate problem is the stronger candidate for a proposal; the
fee problem is better raised directly with the administrator.
