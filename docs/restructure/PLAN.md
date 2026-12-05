---
title: Coordination Commons — Restructure Plan
status: proposal for review (nothing in this branch changes the live site)
date: 2026-12-04
scope: repository layout, content model, build and deploy, the trajectory log, moments, the rationale archive, and the agentic maintenance layer
---

# Coordination Commons — Restructure Plan

## 1. What the repository is for, after the change

The site stays what it already is: a public reference space whose pages are cited, section by section, from rationales on chain. The change is in what sits beside the corpus and in how the whole thing is kept up. Three new kinds of content join the corpus. A **trajectory log** makes the practice's standing positions, cross-proposal threads, reflexive obligations and instrument-calibration items visible and current. A **moments** section holds dated, frozen analysis pieces that can be pulled forward into later ones. And the **rationales** stop being rendered as pages: they move into an archive in the repository, with their appendices intact, as the record of how the framework has been used, while the site carries a ledger that points to the on-chain anchor and to the archived file.

The corpus and the moments are deliberately opposite in how they age. Corpus documents re-version: they carry current understanding, and the path to it is not kept on the page. Moments are frozen at publication: they carry the path. The log sits between them, with four different rules for four different kinds of entry. Holding those three disciplines apart is most of what this plan does.

The maintenance goal is that every ordinary update is one file added or edited in markdown, followed by a pull request that an agent can prepare and a human can review as a diff, after which the site rebuilds and publishes itself. Nobody runs Python locally, and nobody edits HTML.

---

## 2. Diagnosis of the current state

The repository has two sources of truth and they have drifted apart. The README offers two ways to edit, by hand in the HTML or in markdown followed by a rebuild, and the committed HTML and the build script no longer describe the same site.

The build does not currently run. `MANIFEST` lists two source files that are not in `_source/` (`Seam_Legibility_Audit_and_Coherence_Plan.md`, `concept_graph_schema.md`), and `main()` exits on missing sources.

If the missing sources are supplied, the build would silently move two cited URLs. Two `MANIFEST` slugs contain spaces and capitals (`"Finishing Verifiable Reflexivity"`, `"Constitutional Rights Audit"`), so a rebuild would delete `instruments/constitutional-rights-audit/` and `instruments/finishing-verifiable-reflexivity/` and write `instruments/Constitutional Rights Audit/` and `instruments/Finishing Verifiable Reflexivity/` in their place. Any rationale that cites the audit by URL would break.

`SITE["base"]` is set to the repository's `.git` URL. The live pages carry the correct canonical base (`https://styg-DRep.github.io/coordination-commons/`), so the committed HTML was built with a different value; a rebuild today would write the `.git` URL into every canonical link, citation block and sitemap entry.

Three link targets are broken on the live site now. `instruments/field-fitness-audit/` is linked from five pages (the alias for "finishing verifiable reflexivity" still points there), `seam/audit/` from two, and `notes/concept-graph-schema/` from two.

Everything about a document other than its body lives in code. Card copy, kickers, reading order, typed edges, vote blocks and funnel ledes are entries in a 1,161-line `build.py`, so adding a document means editing Python. `_source/` also holds three rationales that are not published (Scalus 2026, the NCL increase, PRIME), and `.nojekyll` is written by the build but not present in the repository.

None of this is a maintenance failing in the person. It is the predictable result of a system with two edit paths, configuration inside code, and no check that runs before something is published. The restructure removes those three conditions.

---

## 3. Principles

**One source of truth.** Markdown with structured frontmatter is the only thing anyone edits. HTML is generated in CI and never committed to the main branch.

**Metadata lives with the document.** Everything the build needs to know about a page sits in that page's frontmatter. Site-wide configuration (funnel names, ledes, navigation order) lives in one small YAML file. The build script contains code only.

**Nothing published disappears.** Every URL that has ever been published is recorded in a lock file. The build fails if a locked URL is neither produced nor redirected. Cited section anchors are locked the same way, as warnings rather than failures.

**Each kind of content has its own rule, and the rule is enforced.** Posture review dates are required. Thread instances are append-only. Reflexive entries cannot be closed. Published moments cannot have their bodies edited, only addenda appended. A validator checks all of this on every pull request and reports in plain language.

**Agent-operable by design.** The repository carries its own instructions (`CLAUDE.md`) and a repo-local skill, so an agent working in it knows the content kinds, the invariants and the commands without being told each time. Every change arrives as a pull request.

**The existing commitments stand.** Static HTML, one stylesheet, one small script, no framework, no analytics, no cookies, no storage, stable citation anchors.

---

## 4. Target layout

```
content/
  corpus/
    foundations/        what-cardano-is.md, money-ontology.md, …   (re-versioned)
    seam/
    instruments/
    notes/
  log/
    postures/           ER-04-mithril-q1-2027.md, …                 (one file each; dated review)
    threads/            TL-01-ceiling-counts-withdrawals.md, …      (one file each; append-only instances)
    reflexive.md        RX-01 … RX-nn                               (one living file; never closed)
    calibration/        CAL-01-unasked-questions.md, …              (read at seam reviews)
    votes.yml           every vote cast, framework-run or not       (the ledger)
  moments/
    2026-12-xx-constitution-v1-revisited.md, …                      (dated; frozen on publish)
  archive/
    rationales/
      2025-01-30-constitution-v1/rationale.md
      2026-12-02-republic-integration/rationale.md
      …                                                             (as anchored; not rendered)
site/
  site.yml              title, base URL, DRep ID, handle
  sections.yml          funnel/section names, ledes, order
  urls.lock             every published path, with redirects
  anchors.lock          cited heading ids
_build/
  commons/              load.py, validate.py, render.py, log.py, moments.py, redirects.py
  templates/            page shell and partials as plain HTML strings
  __main__.py           python -m _build {validate|build|new|sweep}
assets/                 site.css, site.js (unchanged)
.github/workflows/
  pr.yml                validate + build preview on every pull request
  deploy.yml            build + publish to Pages on merge to main
  sweep.yml             weekly: postures due, seam review due → one tracking issue
.claude/skills/commons-maintainer/SKILL.md
CLAUDE.md
README.md
```

The public site's sections become: Foundations, The Seam, Instruments, Notes (unchanged, from `content/corpus/`), **Log** (new), **Moments** (new), and **Record** (the vote ledger, replacing the Rationales section). The existing URLs under `rationales/` become redirect stubs (§8).

---

## 5. The trajectory log: four kinds, four methods

The consolidated draft (`claude/Trajectory_Log_Consolidated_Draft.md` in project knowledge) seeds every file below. Entry IDs carry over unchanged so that the draft and the repository agree.

### 5.1 Standing positions (`content/log/postures/`)

A standing position belongs to one action or arrangement and expires. It is the kind of entry most in need of mechanical support, because the spines' requirement that a review cadence be "a date, not a feeling" is exactly what the current A.6 sections fail to meet.

One file per position. Frontmatter carries the derivation, the lift condition, what would harden it, the action, a **required** `review_by` date, optional review events, a status, and an outcome block filled in after the action closes. The body is a short prose statement of the position. See `templates/posture.md`.

The rules the validator enforces: a position without `review_by` fails validation. A position whose `review_by` has passed while its status is `live` is rendered on the site as **suspended**, with the date it lapsed, and appears in the weekly sweep issue. Moving `review_by` later requires a new entry in `history` with a one-line reason, and the site shows how many times a review has been deferred. That last rule is there so the sweep does not become its own disclosure-and-continuation ritual: deferral is allowed, and it is visible.

### 5.2 Threads (`content/log/threads/`)

A thread spans actions and accumulates. It ends by being routed (to a proposal, to the fiscal CIS, to corpus work) or by going dormant.

One file per thread. Frontmatter carries a state, where it routes, the next sensor, and an `instances` list; the body is the current reading. See `templates/thread.md`.

The rules: instances are append-only. CI compares the instance list against the main branch and fails if an existing instance has been removed or edited, unless it has been marked `retracted: true` with a reason, in which case it is shown struck through. The reading in the body may be rewritten freely, but each rewrite adds a line to `reading_history`. The site renders the instance list as a dated timeline, so a reader can see when a thread gained weight.

### 5.3 Reflexive register (`content/log/reflexive.md`)

Reflexive items belong to the practice. They cannot be discharged by any per-action check, and the register is where that stays visible.

A single living file, one section per entry, each with an `opened` date and dated annotations appended below it. See `templates/reflexive.md`.

The rule: no entry may carry a closed, resolved or discharged status. The validator rejects those words in an entry's status line. An entry can be marked `carried` and annotated as often as needed; the standing obligation with no lift condition is shown as exactly that.

### 5.4 Calibration (`content/log/calibration/`)

Calibration items concern the instruments, and they are read at seam reviews rather than per action.

One file per item, with a `readings` list, each reading tied to a seam review by ID. See `templates/calibration.md`.

The seam review itself is a moment of type `seam-review` (§6). It reads every open calibration item, records a reading against each, and must name the date of the next seam review. The validator fails if the latest published seam review has no `next_review` date, and the sweep flags it when that date passes. This is what finally gives "the next seam review," cited by nine standing positions, a date.

### 5.5 The vote ledger (`content/log/votes.yml`)

Every vote cast, one row each: action ID, title, date, token, whether the framework was run, an optional one-line note, and links to the archived rationale and any moment that discusses it. A vote cast without the framework, without a rationale, or for reasons that are nobody's business is a row with `framework: false` and an empty note. The ledger is what makes the calibration readings honest, because it is the denominator.

Whether the ledger rows for votes cast outside the framework appear on the public site is a decision for the maintainer (§11, decision 1). The file records them either way.

A later, optional step can fill the ledger's token and date fields from chain data (Koios `drep_votes` for the DRep ID) in CI, so the record of what was voted is derived rather than typed. The maintainer adds only what the chain cannot know.

---

## 6. Moments

A moment is a dated piece of analysis written for the time it was made, which stays useful as a reference to that time. It can hold oddly shaped contributions: a retrospective on the Constitution 1.0 review, a reflection on a CAP session, a seam review, a note on why a particular vote was cast without the framework.

**Frozen on publish.** Once a moment's status is `published`, its body is locked. CI stores a hash of the body at publication in `site/moments.lock` and fails if the body changes later, except for text appended under an `## Addendum — <date>` heading. Corrections are addenda. This is the opposite of the corpus's re-versioning, and on purpose.

**Recall.** A later moment can pull an earlier one into the present with a directive in the markdown:

```
{{ recall M-2025-01-30-constitution-v1 #rights-protection }}
```

The build renders that as a quoted block carrying the earlier moment's date, title and a link to the exact section, styled so it reads unmistakably as then rather than now. The earlier moment's page gains a generated "Recalled by" list. The earlier body is never edited; the backlinks are generated alongside it. Followed over time, the recall graph is the trajectory made legible.

**References by ID.** A moment's frontmatter lists what it is about: archived rationales, log entries, corpus pages, other moments. The build turns those into a typed lineage block, the same mechanism the corpus already uses for edges, and adds the moment to each referenced page's "Discussed in" list.

**Types.** `essay`, `seam-review`, `retrospective` and `note` to start; the type controls only a label and, for seam reviews, the validation in §5.4.

See `templates/moment.md` and `templates/seam-review.md`.

---

## 7. The rationale archive

Rationales are reproduced across governance tooling from their on-chain anchors, so the site does not need to re-render them. The repository still needs them, with their appendices, as the record of how the instruments were applied.

Each archived rationale is one directory under `content/archive/rationales/`, named by date and slug, holding the document as anchored. Frontmatter records the action ID, token, voting epoch, anchor URL and hash, and the instrument versions used. See `templates/archived-rationale.md`.

The archive is not rendered as pages. The ledger links each row to the archived file on GitHub and to the anchor. The validator checks that every archived rationale has a ledger row and that every ledger row with `framework: true` has an archive entry.

Migration brings in the three currently published rationales, the three unpublished ones in `_source/` (Scalus 2026, NCL increase, PRIME), and the framework-era rationales now held only in project knowledge.

---

## 8. URL permanence and redirects

`site/urls.lock` is seeded from the 33 paths the live site serves today (`docs/restructure/urls-baseline.txt` in this branch). Each line is either a path the build produces or a path with a redirect target.

GitHub Pages has no server-side redirects, so redirects are stub pages: a minimal HTML file with a canonical link, a meta refresh and a plain link, so that readers without JavaScript and crawlers both resolve correctly.

The three current rationale pages redirect to their ledger rows on the Record page (or, once one is written, to the moment that discusses them). The three broken targets on the live site are resolved during stabilisation: `instruments/field-fitness-audit/` redirects to `instruments/finishing-verifiable-reflexivity/`, and `seam/audit/` and `notes/concept-graph-schema/` are either published or have their links removed (§11, decision 6).

`site/anchors.lock` is seeded with every heading `id` on the current corpus pages. If a locked anchor disappears, the build warns and names the page. The fix is the one the README already describes: keep the old id on the renamed heading.

---

## 9. Build and deploy

The build stays in Python with the `markdown` package, and adds `PyYAML` for structured frontmatter (the hand-written frontmatter parser cannot carry nested fields such as instance lists). `build.py` is split into a small package so that loading, validating and rendering can be read and changed separately. Page templates move out of Python f-strings into plain HTML partials.

GitHub Actions take over building and publishing. On every pull request, `pr.yml` runs validation and a full build and uploads the built site as a downloadable preview. On merge to `main`, `deploy.yml` builds and publishes with the standard Pages actions. Weekly, `sweep.yml` lists positions past `review_by`, the seam review if overdue, and archived rationales whose actions have closed without an outcome recorded, and keeps them in one tracking issue that it opens, updates and closes.

One manual step: the repository's Pages source setting must be switched from "Deploy from a branch" to "GitHub Actions." After that, the generated HTML is removed from `main`.

The command surface is small and the same for a person or an agent:

```
python -m _build validate      # plain-language errors, no output written
python -m _build build         # writes _site/
python -m _build new moment "title"     # scaffolds a moment with today's date
python -m _build new posture ER-15 --action gov_action1…
python -m _build sweep         # what the weekly workflow reports, locally
```

---

## 10. The agentic layer

`CLAUDE.md` at the root states what the repository is, the content kinds and their rules, the invariants (never edit a published moment's body; never remove a thread instance; never drop a locked URL; rationales are archived, not rendered), and the commands above.

`.claude/skills/commons-maintainer/SKILL.md` gives an agent working in the repository a set of verbs, each of which ends in a pull request:

**Archive a rationale.** Add the anchored document to the archive with its frontmatter, add the ledger row, then read its A.6 section and propose log changes: new instances on existing threads, a new posture file, new reflexive annotations. The proposals go into the same pull request for review, never straight to `main`.

**Record a vote outside the framework.** A ledger row and, if the maintainer wants one, a one-line note.

**Record an outcome.** Fill the outcome block of a position after its action closes, and update its status.

**Draft a moment.** Scaffold the file, gather the references and recall candidates, and leave the writing to the author. The agent does not write moments.

**Run a sweep.** Report what is due and draft the review edits for each position.

**Prepare a seam review.** Collect the calibration items, the ledger counts since the last review, and the threads that changed, into a draft seam-review moment for the author to write.

The project knowledge on claude.ai remains the drafting workspace for rationales and instruments. The repository is the published record and, once the log lives there, the canonical home of the log. For the intake to read the log (phase 5), the build also emits a compact `log-digest.md` (threads with their current reading and instance counts, live positions with dates) that can be placed into project knowledge or fetched directly.

---

## 11. Decisions for the maintainer

1. **Votes outside the framework on the public Record.** All votes shown, with an optional note; or framework-run votes only, with the others kept in the file.
2. **The name of the moments section.** "Moments" is a working name. It needs to stay distinct from Notes, which holds candidate findings and re-versions.
3. **How the log presents threads that name institutions.** Linking every instance back to the reading it came from is the minimum. A short standing note on the Log page about what the log is and is not (a calibration record, not a scorecard) would go further.
4. **Where the log is canonical.** This plan proposes the repository, with a digest flowing back to project knowledge.
5. **Where old rationale URLs redirect.** To the ledger row, or to a moment where one exists.
6. **The two missing corpus documents.** Publish `Seam_Legibility_Audit_and_Coherence_Plan.md` (it is in project knowledge) and decide whether `concept_graph_schema.md` belongs on the public site; or remove both from navigation.
7. **The first seam review date.** The trimester rhythm (about 25 epochs) suggests early in the new year, after the holiday lull and the strategic NCL submission.

---

## 12. Migration in phases

Each phase is one pull request and leaves the site working.

| Phase | What changes | What it gives | Rough size |
| :-- | :-- | :-- | :-- |
| **0 · Stabilise** | Fix the two slugs, the base URL and the broken aliases; resolve the missing sources; add `.nojekyll`; add `urls.lock` and a validator that checks it | A build that reproduces the live site and cannot move a cited URL | Small |
| **1 · One source of truth** | Actions build and deploy; Pages switched to Actions; generated HTML removed from `main`; `CLAUDE.md` added | No more local builds or HTML edits | Small |
| **2 · Content model** | Metadata into frontmatter; `site.yml` and `sections.yml`; `build.py` split; corpus moved to `content/corpus/`; rationales archived; Record page; redirect stubs | Adding a document is one file | Medium |
| **3 · The log** | Positions, threads, reflexive register and calibration seeded from the consolidated draft; Log pages; append-only and date checks; weekly sweep | A visible, current log | Medium |
| **4 · Moments** | Moment pages, recall directive and backlinks, freezing; seam-review type | The dated analysis stream | Medium |
| **5 · Intake** | Log digest; proposed change to the rationale skill so intake reads threads and positions | Each new reading tags into existing threads | Small, and separate |

Phases 0 and 1 are worth doing even if nothing else is.

---

## 13. Tensions this plan holds rather than resolves

**Frozen and re-versioned.** The corpus is rewritten to show current understanding without its path; moments preserve the path and cannot be rewritten. The plan does not reconcile these. It gives each its own section and its own rule, and the recall mechanism is the only bridge.

**Automation and the date that is not a feeling.** A weekly sweep makes review dates hard to miss. It also makes it easy to defer them by habit, which would turn the practice's own register into the disclosure-and-continuation pattern the relational limb reads in others. Visible deferral counts are the only guard proposed here, and that may not be enough.

**Visibility and interpretive weight.** A public log is part of the outside the practice currently lacks: the place where outcomes can show whether the readings were right. It also gives the practice's readings more standing. Publishing the instruments and keeping exchanges in the open remain the cure the spines name.

**Convenience and a single source.** Removing direct HTML edits closes a quick path for fixing typos. Editing the markdown in GitHub's web editor triggers the same rebuild, so the cost is small, but it is a cost.
