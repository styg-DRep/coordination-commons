# The Coordination Commons

The public reference space behind the Cardano DRep voting rationales of @styg50.

A rationale published on chain states a verdict and shows the working specific to one governance
action. The derivation it leans on (what Cardano is, what follows from that for the people who use
it, and how a proposal is read against it) lives here, where every page and every section has a
permanent address that a rationale can cite.

**Site:** <https://styg-DRep.github.io/coordination-commons/>

## What is on the site

```
/                  the Space: five ways in, all converging on the seam
/foundations/      the derivation: ontology → primer → rights → consent
/seam/             the single place where description becomes prescription, marked and held open
/instruments/      intake and sort, the constitutional rights audit, the diagnostic, abstention spines,
                   the sensor coverage map
/log/              the trajectory log: standing positions with review dates, threads across actions,
                   the reflexive register, calibration items (entries still in draft are marked so,
                   and are not for citation)
/moments/          dated pieces, frozen when published, that later ones can recall (the section
                   appears with the first published moment)
/record/           every act signed on chain with this DRep's credentials, with notes and links
                   (the old /rationales/ addresses lead here)
/notes/            working diagnostics, evidence anchors, trajectory maps
/index-of-work/    every page, by section
/about/            how to cite, how the corpus re-versions, the terms on which it could be shown wrong
```

How these were designed, and why, is in [`docs/restructure/PLAN.md`](docs/restructure/PLAN.md).

## Citing

Cite the section, not the site. Every page carries a permanent URL in a citation block, and every
`h2`/`h3` has a stable `id` with a `§` anchor that copies a deep link to that section alone:

```
https://styg-DRep.github.io/coordination-commons/foundations/rights/#the-right-to-settlement-access
```

Published URLs and section anchors do not change. The repository enforces this: a change that would
stop serving a published page cannot be published, and a vanished anchor is flagged.

## Licensing

The writing is [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt): credit it to *Styg (DRep @styg50), The
Coordination Commons*, with the page's address. The build code is [MIT](LICENSES/MIT.txt), the
Record's chain data [CC0](LICENSES/CC0-1.0.txt), and the fonts keep their own
[OFL](LICENSES/OFL-1.1.txt). Quotations from other works keep their own terms. Every file's licence
is set by path in [`REUSE.toml`](REUSE.toml); [`LICENSE.md`](LICENSE.md) has the details.

## How the repository works

The pages are written in markdown and the site is generated from them by GitHub Actions on every
merge to `main`. No generated HTML is stored in the repository, and nobody builds the site by hand.

```
content/corpus/              the corpus, one markdown file per page, by section
content/archive/rationales/  the rationales, as written, with their appendices (kept here, not rendered)
content/log/record.yml       the Record, filled from the chain by a weekly sync
content/log/                 the trajectory log: postures, threads, reflexive register, calibration,
                             and the data they draw on (sources, entities, pipeline)
content/moments/             moments, one markdown file each, frozen once published
_build/                      the generator and its checks: build.py (generates the site), validate.py
                             (checks it), content.py (reads content/), commons/ and templates/ (page
                             code and structure), the rules for the log, the Record and moments, the
                             weekly sweep, and a test for each
assets/                      the stylesheet, the one small script, and the fonts (served from the site)
site/copy/                   the site's own prose: home, About, footer, notes and panels
site/                        site.yml and sections.yml (site-wide settings), redirects.yml (old
                             addresses and where they lead), urls.lock and anchors.lock (every
                             address the site has published), archive.lock and moments.lock (the
                             fingerprints that keep archived rationales and published moments unchanged)
docs/                        design records, including the restructure plan
.github/                     the workflows that validate, review, publish, sync the Record and sweep
.claude/                     the recipes for the maintainer's @claude verbs
REUSE.toml, LICENSES/        every file's licence, by path, and the licence texts
```

Each document says how it is published in a `site:` block at the end of its frontmatter: its
section, its slug (the permanent URL), its place in the reading order, and its card text. The rest
of the frontmatter and all of the prose are the author's.

| File | For |
| :-- | :-- |
| [`MAINTAINING.md`](MAINTAINING.md) | How to make changes: everyday edits, the Record, the log, moments, what to do when a check fails |
| [`CLAUDE.md`](CLAUDE.md) | The rules an agent working in this repository follows |
| [`REVIEW.md`](REVIEW.md) | The brief for the adversarial review run on every content change |
| [`LICENSE.md`](LICENSE.md) | What each licence covers, and how to credit the work |
| [`docs/restructure/PLAN.md`](docs/restructure/PLAN.md) | The design of the site and the repository, and the reasons for it |

## Commitments

Static HTML, one stylesheet, one small script, no framework. No analytics, no cookies, no trackers,
no browser storage: nothing about a visit is recorded.
