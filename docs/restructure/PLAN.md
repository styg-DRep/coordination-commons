---
title: Coordination Commons — Restructure Plan
status: proposal for review (nothing in this branch changes the live site)
date: 2026-12-04
revised: 2026-12-04 — §11 decisions resolved; Claude GitHub workflows folded into §10
scope: repository layout, content model, build and deploy, the trajectory log, moments, the rationale archive, and the agentic maintenance layer
---

# Coordination Commons — Restructure Plan

## 1. What the repository is for, after the change

The site stays what it already is: a public reference space whose pages are cited, section by section, from rationales on chain. The change is in what sits beside the corpus and in how the whole thing is kept up. Three new kinds of content join the corpus. A **trajectory log** makes the practice's standing positions, cross-proposal threads, reflexive obligations and instrument-calibration items visible and current. A **Moments** section holds dated, frozen analysis pieces that can be pulled forward into later ones. And the **rationales** stop being rendered as pages: they move into an archive in the repository, with their appendices intact, as the record of how the framework has been used, while the site carries a Record of every on-chain act that points to the anchor and to the archived file.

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
    record.yml          every on-chain act under the DRep credential (the Record)
    entities.yml        every entity the log names, and why it is in scope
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
  claude.yml            (exists) @claude in issues and PR comments
  claude-code-review.yml (exists) automatic review on every PR — reconfigured in §10
  pr.yml                validate + build preview on every pull request
  deploy.yml            build + publish to Pages on merge to main
  sweep.yml             weekly: runs _build/sweep.py and updates one tracking issue (no agent)
.claude/skills/commons-maintainer/SKILL.md   the verbs, shared by local sessions and the Actions
REVIEW.md               the adversarial review brief
CLAUDE.md
README.md
```

The public site's sections become: Foundations, The Seam, Instruments, Notes (unchanged, from `content/corpus/`), **Log** (new), **Moments** (new), and **Record** (every on-chain act under the DRep credential, replacing the Rationales section). The existing URLs under `rationales/` become redirect stubs (§8).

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

### 5.5 The Record (`content/log/record.yml`)

Everything signed on chain with the DRep credential is recorded, with a note: votes on governance actions, CIP-179 survey responses, Ekklesia votes where the key is required, and registration or metadata updates. One row per act, with an `act` type, the action or survey ID, date, token or response, whether the framework was run, the note, and links to the archived rationale, any standing position, and any moment that discusses it. Every row is shown on the public Record page. A vote cast without the framework carries `framework: false` and its note says as much as the maintainer wants it to say. The Record is the base number for every calibration reading.

Chain fields are filled from Koios in CI (`drep_votes` and `drep_updates` for each credential, `proposal_list` for titles and outcomes), so what was signed is derived rather than typed: `_build/record_sync.py`, run weekly by `record-sync.yml`, proposes new acts and refreshed outcomes as one pull request. The maintainer adds the note and the links, which the chain cannot know; the sync never touches them. A row written by hand with a GAID and no transaction waits for the sync to match it to the vote, keeping its id. Survey and Ekklesia acts are added by hand until their metadata labels are confirmed.

### 5.6 Entities: one rule for naming

The log names entities, and it names them the same way whatever their size. An entity is in scope when it carries, or tries to carry, macro-level validity for the ecosystem: a foundation administering withdrawals, a committee drafting objectives, a survey whose results will be cited as what DReps think, a DRep whose readings are cited as the reading, and this practice itself once its log is public. Size, sector and reputation are not the test. The claim to speak for the whole is.

`content/log/entities.yml` holds one entry per named entity: its name, the macro-level claim that brought it into scope (with the source where that claim was read), and the entries that reference it. Each entity gets a generated page listing every instance across threads, positions and calibration items, in date order, each linked to the reading it came from. There is no aggregate, no score and no colour coding; the page is a calibration record, not a scorecard, and says so at the top. The practice's own entry is in the same file and renders on the same template. See `templates/entities.yml`.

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

Each archived rationale is one directory under `content/archive/rationales/`, named by slug, holding the document as anchored. Its frontmatter carries an `archive:` block naming its Record row and the GAID it is about. Everything the chain can show (token, date, transaction, anchor, outcome) lives on the Record row, filled by the sync, so it is never typed twice. Instrument versions, when recorded, go in the same block. See `templates/archived-rationale.md`.

The archive is not rendered as pages. The Record links each row to the archived file on GitHub and to the anchor. The validator checks that every archived rationale has a Record row and that every Record row with `framework: true` has an archive entry.

Migration brings in the three currently published rationales, the three unpublished ones in `_source/` (Scalus 2026, NCL increase, PRIME), and the framework-era rationales now held only in project knowledge.

---

## 8. URL permanence and redirects

`site/urls.lock` is seeded from the 33 paths the live site serves today (`docs/restructure/urls-baseline.txt` in this branch). Each line is either a path the build produces or a path with a redirect target.

GitHub Pages has no server-side redirects, so redirects are stub pages: a minimal HTML file with a canonical link, a meta refresh and a plain link, so that readers without JavaScript and crawlers both resolve correctly.

The three current rationale pages redirect to their rows on the Record page. Where a moment discusses a rationale, the Record row links to it as well; the row stays the primary pointer. The three broken targets on the live site are resolved during stabilisation: `instruments/field-fitness-audit/` redirects to `instruments/finishing-verifiable-reflexivity/` (the build still treats that document as "the diagnostic"), and the seam audit and the concept graph schema are removed from the site, together with the links to them from the About page, the legibility page and the reciprocity note. Neither path was ever served, so neither enters `urls.lock`.

`site/anchors.lock` is seeded with every heading `id` on the current corpus pages. If a locked anchor disappears, the build warns and names the page. The fix is the one the README already describes: keep the old id on the renamed heading.

---

## 9. Build and deploy

The build stays in Python with the `markdown` package, and adds `PyYAML` for structured frontmatter (the hand-written frontmatter parser cannot carry nested fields such as instance lists). `build.py` is split into a small package so that loading, validating and rendering can be read and changed separately. Page templates move out of Python f-strings into Jinja templates, and the site's own prose into `site/copy/`. Jinja runs without autoescaping (values are escaped explicitly, as before) and with undefined variables as errors, so a typo in a copy file fails the build and names the file and line. The command surface below is still the plan; for now `_build/build.py` remains the entry point.

GitHub Actions take over building and publishing. On every pull request, `pr.yml` runs validation and a full build and uploads the built site as a downloadable preview. On merge to `main`, `deploy.yml` builds and publishes with the standard Pages actions. Weekly, `sweep.yml` runs `_build/sweep.py` (§10; decided 6 December 2026: a tested script, not the Claude action, so that what counts as due is never an agent's judgement): positions past or near `review_by`, rows not yet read from the chain, actions still open, unlocked archives, drafts, entity claims without evidence and unread calibration items, kept in one tracking issue. Outcomes are recorded by the Record sync.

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

The repository already has two Claude workflows: `claude.yml`, which answers `@claude` in issues and pull-request comments, and `claude-code-review.yml`, which reviews every pull request automatically. The plan's maintainer skill and these workflows overlap, so they share one set of instructions instead of two. `CLAUDE.md` states what the repository is, the content kinds and their rules, the invariants (never edit a published moment's body; never remove a thread instance; never drop a locked URL; never defer a review date without a reason from the maintainer; rationales are archived, not rendered), and the commands. `.claude/skills/commons-maintainer/SKILL.md` defines the verbs. The Action reads both, and so does any local or claude.ai session working in a clone, so behaviour is the same wherever the work starts.

### 10.1 Which surface does what

| Verb | Started from | Ends in |
| :-- | :-- | :-- |
| **Archive a rationale** — fetch the anchor by GAID, add it to the archive with frontmatter, add the Record row, read A.6 and propose new thread instances, positions and reflexive annotations | An issue: `@claude archive <GAID>`; or a local session | A pull request |
| **Record an act** — a vote outside the framework, a survey response, an Ekklesia vote | An issue: `@claude record <GAID or survey> <token> — <note>` | A pull request |
| **Record an outcome** — after a voting window closes | The weekly sweep, or an issue | Draft edits in the sweep issue, then a pull request |
| **Sweep** — what is due | `sweep.yml` on a schedule | One tracking issue |
| **Prepare a seam review** — counts, changed threads, lapsed positions, calibration items to read | An issue, or the sweep when the date nears | A draft seam-review moment; the readings are left to the author |
| **Scaffold a moment** — file, references, recall candidates | An issue or a local session | A draft moment; the agent does not write the body |
| **Build changes, refactors, phases** | Local sessions | Pull requests |
| **Adversarial review** | Every pull request, automatically | Review comments (§10.2) |

Two technical notes. An issue opened by a workflow using the default `GITHUB_TOKEN` does not trigger other workflows, so the sweep cannot hand off to `@claude` by opening an issue. `sweep.yml` therefore runs the Claude action directly with the sweep verb as its prompt. (Superseded 6 December 2026: the sweep is a script with no hand-off; `@claude sweep` runs the same script on request.) And both existing workflows grant only read permissions to the workflow token; whether the Claude app's own token covers pushing branches and commenting is checked in Phase 1 before any verb depends on it.

### 10.2 Adversarial review

With the repository as canon, the review workflow becomes the practice's standing antagonist. The generic code-review plugin stays for changes under `_build/` and `.github/`. Changes under `content/` are reviewed against `REVIEW.md`, a brief that asks the reviewer to argue against the change, not to polish it:

- Check every invariant in `CLAUDE.md`.
- For each new thread instance or position, state the strongest reading on which the entry is wrong or unfair to the entity it names, and say whether the source reading actually supports the entry as worded.
- Flag any entry that reads an entity more harshly than the rationale it came from.
- Flag entries whose only support is this practice's own corpus, where an outside source was available.
- Flag the same standard applied unevenly: a finding made against one entity and missed or softened for a comparable one, including this practice's own entity.
- For a seam review, ask whether any calibration reading was written to fit the framework rather than the record.

The reviewer is the same kind of agent working from the same framework, so the diversity is of role, not of mind. A different model for the reviewer (set through `claude_args`) is a cheap way to widen it, and is worth trying once there is a body of reviews to compare.

---

## 11. Decisions (resolved 4 December 2026)

1. **What the Record shows.** Everything signed on chain with the DRep credential, shown publicly, each with a note: votes, CIP-179 survey responses, Ekklesia votes where the key is required (§5.5).
2. **Section name.** Moments.
3. **Naming institutions.** The calibration record, applied consistently. Any entity that carries or tries to carry macro-level validity for the ecosystem is treated the same way, this practice included (§5.6).
4. **Canonical home of the log.** The repository. One benefit is that it can be reviewed adversarially, even by the same agent and framework that develop it (§10.2).
5. **Old rationale URLs.** Redirect to the Record row; moments are linked from the row in addition (§8).
6. **The two missing corpus documents.** The seam audit and the concept graph schema are removed from the site, with their inbound links (§8, Phase 0).
7. **First seam review.** After the holiday lull and soon enough not to drift: proposed for the week of 11 January 2027, with **15 January 2027** as the date the first seam-review moment carries until it is written.

---

## 12. Migration in phases

Each phase is one pull request and leaves the site working.

| Phase | What changes | What it gives | Rough size |
| :-- | :-- | :-- | :-- |
| **0 · Stabilise** | Fix the two slugs, the base URL and the field-fitness alias; remove the seam audit and the concept graph schema and their inbound links; add `.nojekyll`; add `urls.lock` and a validator that checks it | A build that reproduces the live site and cannot move a cited URL. Done 5 December 2026 | Small |
| **1 · One source of truth** | Actions build and deploy; Pages switched to Actions; generated HTML removed from `main`; `CLAUDE.md` and `REVIEW.md` added; review workflow split by path; Claude app write access confirmed | No more local builds or HTML edits. Done 5 December 2026 | Small |
| **2a · Content model** | Metadata into each file's `site:` block; `site.yml` and `sections.yml`; corpus moved to `content/corpus/`; all rationales into `content/archive/`; build output byte-identical | Adding a document is one file | Medium |
| **2b-i · Record data** | `content/log/record.yml` seeded with a waiting row per archived rationale; `record_sync.py` and a weekly `record-sync.yml` that read Koios in Actions and propose chain fields as a pull request; a test of the merge rules in Validate | The Record exists as data, derived from the chain, before anything is shown. Done 5 December 2026 | Small |
| **2b-ii · Record page** | Archived rationales stop rendering; Record page of every on-chain act; redirect stubs for the old rationale URLs; action facts for rationales without a vote | The site carries the Record. Done 5 December 2026 | Medium |
| **2c · Build split** | `build.py` split into a package (`_build/commons/`); page structure in Jinja templates (`_build/templates/`); every piece of site prose in `site/copy/`; output byte-identical | Templates and copy editable without touching code. Done 6 December 2026 | Medium |
| **3a · Log data and checks** | Positions, threads, reflexive register, calibration, pipeline and entities seeded from the consolidated draft, every entry `draft: true`; sources mapped to Record rows (outcomes derived, not typed); the rules of §5.1–5.4 in `_build/trajectory.py`, compared with the base branch in Validate | The log exists as data the rules protect | Medium |
| **3b · Log pages** | Log section; posture and thread pages; instance timelines; drafts marked on the page (decided 6 December: render, marked draft). Entity pages wait for the maintainer's review of the entries that populate them. Done 6 December 2026: pages addressed by id (`log/er-01/`), drafts noindexed and unlocked, the pipeline not yet shown | A visible log | Medium |
| **3c · Sweep and verbs** | Weekly sweep through the Claude action; `@claude` verbs live. Done 6 December 2026, changed: the sweep is a tested script (`_build/sweep.py`) in its own workflow, not an agent, so what counts as due is decided in code; verbs live: archive, note, sweep | A current log | Small |
| **4 · Moments** | Moment pages, recall directive and backlinks, freezing; seam-review type. 4a done 7 December 2026: data and rules (`_build/moments.py`), freezing in `site/moments.lock`, the authorship check refuses an agent's publish, SR-2027-01 seeded, the sweep watches seam reviews (decided 7 December: drafts not rendered; a recall shows the section's first paragraph). 4b done 7 December 2026: pages for published moments (`moments/<id>/`), recall rendered as a dated first paragraph, "Recalled by" and "Discussed in" (log, corpus, Record), the seam review's period counts, readings' outside sources marked | The dated analysis stream | Medium |
| **5 · Intake** | Log digest; proposed change to the rationale skill so intake reads threads and positions | Each new reading tags into existing threads | Small, and separate |

Phases 0 and 1 are worth doing even if nothing else is.

---

## 13. Tensions this plan holds rather than resolves

**Frozen and re-versioned.** The corpus is rewritten to show current understanding without its path; moments preserve the path and cannot be rewritten. The plan does not reconcile these. It gives each its own section and its own rule, and the recall mechanism is the only bridge.

**Automation and the date that is not a feeling.** A weekly sweep makes review dates hard to miss. It also makes it easy to defer them by habit, which would turn the practice's own register into the disclosure-and-continuation pattern the relational limb reads in others. Visible deferral counts are the only guard proposed here, and that may not be enough.

**Visibility and interpretive weight.** A public log is part of the outside the practice currently lacks: the place where outcomes can show whether the readings were right. It also gives the practice's readings more standing. Publishing the instruments and keeping exchanges in the open remain the cure the spines name.

**Adversarial review by the same mind.** A reviewer working from the framework that produced the entry will share its blind spots. Role separation and an occasional different model help; they do not substitute for readers outside the practice, whom a public log at least makes possible.

**Convenience and a single source.** Removing direct HTML edits closes a quick path for fixing typos. Editing the markdown in GitHub's web editor triggers the same rebuild, so the cost is small, but it is a cost.
