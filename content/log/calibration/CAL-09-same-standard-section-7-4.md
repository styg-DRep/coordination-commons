---
id: CAL-09
kind: calibration
draft: true
title: The same standard on §7.4, across administrators
instrument: constitutional-rights-audit (procedural check)
opened: '2026-12-06'
read_with:
- RX-04
sources:
- url: https://cardano.org/constitution/
  note: 'Article II, Section 7.4: an allocation for independent audits and oversight metrics'
test: Shown wrong if, set side by side, the cases cannot be told apart by the stated distinction (an allocation
  folded into overhead versus none at all), or if a case with the same structure was read differently
  for a different administrator.
cases:
- source: OZ
  administrator: Intersect
  allocation: folded into overhead; third party referenced, not named or allocated
  treatment: soft spot
- source: MITH
  administrator: Intersect
  allocation: folded into overhead
  treatment: soft spot
- source: REP
  administrator: Intersect
  allocation: '''included within the overhead''; reviewer unnamed and unpriced'
  treatment: soft spot
- source: MESH
  administrator: the recipients' own multisig (signers are payees)
  allocation: none; 'no separate audit budget'
  treatment: carrying finding
- source: PFMS
  administrator: Cardano Foundation
  allocation: present (₳480k PM and audit; ₳200k administration); assurer procured after tranche 1
  treatment: present
- source: GE
  administrator: Cardano Foundation (self-administered)
  allocation: financial audit by the recipient's auditor; no outcome audit; no oversight body
  treatment: present (financial only)
- source: AUR
  administrator: five named individuals (3-of-5)
  allocation: present (≈₳20k for interim and final Treasury-use audits)
  treatment: present
- source: CU
  administrator: the recipient itself
  allocation: present (₳660k oversight ceiling; audits); providers unengaged
  treatment: present; §7.5 independence failed separately
readings: []
---

RX-04 records that §7.4 was read as a soft spot where the audit allocation was folded into overhead (OZ, MITH, REP, all Intersect-administered) and as a carrying finding where there was no allocation at all (MESH, a small team), and calls the distinction principled and testable. This item is where the test is run. The cases below are every framework reading's §7.4 treatment, taken from each rationale's procedural check; the seam review reads them together and records whether one standard was applied.
