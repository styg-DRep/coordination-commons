# Maintaining the Coordination Commons

How to make changes, written as recipes. The rules behind them are in [`CLAUDE.md`](CLAUDE.md);
the reasons are in [`docs/restructure/PLAN.md`](docs/restructure/PLAN.md).

**At a glance**

| To | See |
| :-- | :-- |
| Fix a typo, revise a page, add a page | [Everyday edits](#everyday-edits) |
| Archive a rationale, add a note to a vote | [Everyday edits](#everyday-edits), [The Record](#the-record), or `@claude archive` / `@claude note` ([Working with Claude](#working-with-claude)) |
| Review a log entry and take it out of draft | [The log](#the-log) |
| Defer a review date | [The log](#the-log), under Postures |
| Write, publish or correct a moment; run a seam review | [Moments](#moments) |
| Make an address permanent | Add it to `site/urls.lock` (see [Moving a page](#moving-a-page) for the rules) |
| See what is due | The issue labelled `sweep`, or `@claude sweep` |
| Understand a red check | [When Validate fails](#when-validate-fails) |

## How a change gets published

Every change goes through a pull request. Nothing is published until it is merged.

1. Edit markdown on a branch: in GitHub's web editor ("Edit this file" → "Create a new branch"),
   in a local clone, or by asking Claude (below).
2. Open a pull request. Up to three checks run on it:
   - **Validate** builds the site and checks it. A red check means something would break if
     merged; the log of the failed step says what, in plain language.
   - **Claude Content Review** (when the change touches `content/`, `site/`, `docs/`, README,
     MAINTAINING or CLAUDE.md) argues against the change according to [`REVIEW.md`](REVIEW.md).
     Read it as an antagonist's case, not a verdict.
   - **Claude Code Review** (when the change touches `_build/`, `.github/` or `assets/`).
3. To see what changed on the site: open the Validate run. Its summary lists every page the change
   adds, removes or alters, and two downloads sit under "Artifacts": `site-diff` (the changes) and
   `site-preview` (the whole built site: unzip it and open `index.html`).
4. Merge. `main` accepts a merge only through a pull request whose required checks have passed
   (see [Settings](#settings-that-live-outside-the-files)). **Deploy** then builds the site again
   and publishes it, usually within two minutes. If validation fails at that point, nothing is
   published and the live site stays as it was.

You never need to run Python. The only HTML you edit is the site's own text in `site/copy/`.

## Everyday edits

**Edit the home page, About, the footer or other site text.** Each is a file in `site/copy/`:
`home.html`, `about.html`, `footer.html`, `404.html`, `cite.html` (the citation block),
`seam-note.html`, `ends-at-seam.html`, `section-note.html` (under the cards on a section page),
`record-key.html` (the Record's reading panel), `log-key.html` (the Log's reading panel) and
`log-draft.html` (the banner on a draft log entry). Edit the text as HTML. Leave `{{ … }}` and `{% … %}`
as they are: they fill in links, names and lists. `{# … #}` is a comment and is not published. A
page's title and search description are the `{% set title = … %}` and `{% set description = … %}`
lines at the top. If an edit breaks the template, Validate fails and names the file and line.

Wording an agent drafted for these pages is marked on the page as "Draft wording, pending the
author's revision": by `provisional: true` on a section in `site/sections.yml`, or by a span with
class `provisional` in the file (as on the footer's licence line). Remove the marker once the wording
is yours.

Page structure (the shell, the masthead, the page layouts) is in `_build/templates/`; change it there
only when the layout itself should change.

**Correct or revise a page.** Edit its file in `content/corpus/<section>/<slug>.md`. The path
matches the page's URL: `foundations/rights/` is `content/corpus/foundations/rights.md`.

**Rename a heading.** Section anchors come from heading text, and rationales on chain may cite them.
Keep the old anchor by adding it in braces to the end of the renamed heading:

```
## The layer we already trust {#the-layer-you-already-trust}
```

`site/anchors.lock` lists every anchor ever published; Validate warns if one disappears.

**Add a page.** Create `content/corpus/<section>/<slug>.md`. Write your own frontmatter as you
always have, and end it with a `site:` block:

```yaml
---
title: The Good Is Not Its Measure
type: note
# … your own fields …
# Site metadata: how this document is published. The prose above and below is the author's.
site:
  section: notes                 # foundations | seam | instruments | notes
  slug: the-good-is-not-its-measure   # the permanent URL; lowercase words and hyphens
  order: 25                      # reading order within the section; existing pages use 10, 20, 30…
  kicker: Note · Measure         # the small label above the title
  card: One or two sentences for the section page and the index of work.
  aliases:                       # names other documents use for this one in their edges
  - the good is not its measure
---
```

Once merged, add the new path to `site/urls.lock`; Validate's warning will name it.

Optional `site:` keys, for when a page needs them:

| Key | Does |
| :-- | :-- |
| `title`, `subtitle` | Override the title and subtitle from your frontmatter |
| `description` | The search and link-preview summary, when the card is too short or too long |
| `meta` | The metadata strip under the title (`type`, `version`, `status`, …) |
| `index_kicker` | A different kicker on the section page |
| `seam_note: true` | The standard marker that the page inherits the seam; `seam_note_html` for a custom one |
| `ends_at_seam: true` | Close the page with a pointer to the seam |
| `edges_extra` | Lineage links not in your `edges`: a list of `rel`, `label`, `target` (a page path, or empty) |
| `strip_contents`, `strip_meta_table`, `demote`, `strip_lead_h2` | Cleanup for documents exported from Google Docs |

**Add a rationale.** Rationales are archived in the repository, not rendered on the site; the
Record links to them. Put the document, appendices included, at
`content/archive/rationales/<slug>/rationale.md`, starting with an `archive:` block:

```yaml
---
archive:
  record: <slug>                 # the Record row's id, usually the same as the folder name
  action: gov_action1…           # the GAID the rationale is about
---
```

Add `verdict: YES|NO|ABSTAIN` to the block if you want the Record to show what a rationale
concludes when no vote was cast (it is never shown beside a vote). Then add its Record row (see
"Link a rationale before its vote is read" below). Validate checks that the two agree.

A rationale is archived the same way whether or not you voted: one for an action you did not vote
on appears on the Record as "No vote cast", with what it concludes if you gave a `verdict`.

**Archived rationales are frozen.** Once a rationale is final, add the line Validate's warning gives
you to `site/archive.lock`. After that its text cannot change: a correction goes at the end, under
an `## Addendum — <date>` heading. The text anchored on chain stays the authoritative version; the
lock only keeps the repository copy from drifting silently.

## The Record

`content/log/record.yml` lists every act signed on chain with your DRep credentials: votes,
registration and metadata updates, and, added by hand, CIP-179 survey responses and Ekklesia votes.
The site renders it at `record/`, newest first; each row's address is `record/#<id>`.

**How it fills.** Every Monday, and whenever you run it (Actions → Record sync → Run workflow), the
sync reads Koios for each credential in `site/site.yml` and opens or updates one pull request,
"Record: sync from chain". It writes only what the chain shows: `act`, `credential`, `action`,
`title`, `action_type`, `proposed`, `date`, `tx`, `token`, `anchor`, `outcome`, and `checked` (the day
it first read the chain for an action you did not vote on and found no vote; until then the page
says "Not yet read from the chain", not "No vote cast"). If Koios has nothing new, no
pull request appears. The description lists what was added or changed and the validator's result.
GitHub does not run checks on a pull request a workflow opened, and `main` requires them, so
**close the pull request and reopen it** before merging: that runs Validate and the content review.

**What is yours.** `framework`, `note`, `rationale`, `postures` and `moments`. New rows arrive with
them empty. Fill them on the sync's branch before merging, or later in any pull request, or leave
them empty: a vote with no note is still a complete row. The sync never changes these fields.

**Add an act Koios does not index** (a survey response, an Ekklesia vote): add a row by hand with
`act: survey` or `act: ekklesia`, an `id` of your choosing (lowercase words and hyphens), and what
you know. The sync leaves such rows alone.

**Link a rationale before its vote is read.** Add a row with an `id`, the `action` (GAID), the
`rationale` slug and `framework: true`, and leave the chain fields empty. The next sync fills them
from your vote on that action and keeps the `id`. If you never voted on it, the row stays as it is.

**The sync locks new row ids.** It appends each new id to `site/anchors.lock` in the same pull
request, so a cited row that later disappears raises a warning. Check new ids before merging: once
merged, a lock line is permanent.

**Ids are permanent.** Other pages will link to `record/#<id>`. Never change or reuse one. Rows the
sync creates are named from the transaction and the action (`vote-<tx>-<action>`), because one
transaction can carry votes on several actions, and each is its own row.

**The sync checks itself.** Before writing, it refuses a Record in which an id repeats, an act
appears twice, or a row links a rationale written for a different action. Validate runs the same
checks on every pull request.

## The log

The trajectory log lives in `content/log/`: standing positions (`postures/ER-*.md`), threads
(`threads/TL-*.md`), the reflexive register (`reflexive.md`), calibration items
(`calibration/CAL-*.md`), the candidate pipeline (`pipeline.yml`), entities (`entities.yml`) and the
source keys entries cite (`sources.yml`: OZ, GE, …, each mapped to its Record row).

**On the site**, the Log section (`log/`) lists every entry, and each has a page at an address
built from its id: `log/er-01/`, `log/tl-04/`, `log/cal-08/`, and `log/reflexive/#rx-05` for the
register. A title can change without moving the page. A thread's instances are shown as a
timeline, each dated by the vote in the Record (or by `read` in `sources.yml` where there was no
vote), with the action's outcome beside it. The pipeline and entities are not shown yet.

A draft entry's page carries a draft banner saying it is not for citation, and is kept out of
search engines and the sitemap. Its address is not in `site/urls.lock`, so it could still change.
**When you review an entry and want it citable**, add its address to `site/urls.lock` in the same
pull request (for a reflexive entry, `log/reflexive/` once the last draft in the register is
reviewed, and `log/reflexive/#rx-NN` to `site/anchors.lock`). Add `log/` itself whenever you are
happy with that address. The Log's own wording (its blurb, lede, the "Reading the Log" panel and
the draft banner, in `site/sections.yml` and `site/copy/log-*.html`) is draft wording;
`provisional: true` marks it. The section has `home: false`, so it has no door on the home page;
remove that line when you want one, and the home page's "Five ways in" will need your words.

**Drafts.** The entries were seeded from the consolidated draft with `draft: true`, which means
Claude consolidated the wording from your rationales and you have not yet reviewed it. A draft is
checked for shape only; the sweep counts how many remain. **To review an entry**, edit it as you like, give a posture its
`review_by` date (and its `derivation` if you want one), and delete the `draft: true` line. From
then on the rules below protect it, checked against `main` on every pull request.

**Postures.** `review_by` is required once reviewed: a date, not a feeling. When it passes, the
posture is shown as suspended and Validate warns, until you review it or defer it. To defer, move
`review_by` and add a `history` entry with a `reason`:

```yaml
- { date: 2027-01-15, change: "review deferred to 2027-02-12", reason: "awaiting the resubmission" }
```

**What to watch.** `lift` and `harden` say what would move a position one way or the other.
`watch` lists the sensors: things to keep an eye on that could move it either way, and that do not
yet point in a direction (`watch: [T-12 alignment cited as a reason for NO, the fate of Open
Contribution]`). The page shows them under "What to watch". A reflexive entry keeps its own under
`### Watch`, beside `### Annotations` and `### History`; an entity may carry `watch` too. A thread's
`next_sensor` and a calibration item's `test` already do this for theirs. Once an entry is
reviewed, a change to its watch list needs a history entry like any other change.

Deferral is allowed and is always visible. Never type `suspended` as a status: it is derived. A
posture's outcome is not typed either; it comes from the Record row of its source.

Any other change to a reviewed posture (its wording, `lift` and `harden`, review events, status,
threads, source, derivation, or the text below the frontmatter) also needs a new `history` entry,
or Validate fails. One entry per decision, not per line: several changes made for one reason share
an entry; changes made for different reasons get one each, so each reason stays readable later.
Deferring a review date is the exception that always needs its own `reason`.

```yaml
- { date: 2027-01-20, change: "posture narrowed to the withdrawal ceiling; harden list updated", reason: "re-read after the second revision" }
```

**Threads.** Add an instance by appending to `instances` (`source`, `entry`, `note`; the date comes
from the source's Record row). Instances are never removed or edited; mark a mistaken one
`retracted: true` with a `retracted_reason`. Rewrite the reading below the frontmatter as often as
you like, adding a line to `reading_history` each time.

**Reflexive register.** Entries are never closed, resolved or discharged; their status is
`carried`. Add an annotation by appending a line under `### Annotations`; never edit or remove one.
An annotation needs no further record. A change to the entry itself (its title, status or text)
adds a line under `### History`, opening with its date in bold:

```
### History
- **2027-01-20** — text rewritten to name the second sensor, after the seam review
```

**Calibration.** Readings are written at seam reviews, one per review, and are not edited after.
A reviewed item states `test`: the observation that would show the reading wrong. Claims about the
chain or a standard cite `sources` with outside urls. A new reading is its own record; any other
change to a reviewed item (its `test`, question, sources, title or text) needs a new `history`
entry, written as for postures.

**Reading entries together.** `read_with: [RX-01]` on a posture, thread or calibration item puts
another entry beside it, for a reader who meets one without the other.

**Entities** are data only for now: their pages appear after you have reviewed the entries that
would populate them. Each claim about an entity cites `evidence` from outside this repository, a
GAID or a url; a reviewed claim without it fails Validate. Once an entity is reviewed, any change
to it needs a new entry in its own `history`, written as for postures, and it is never removed.

Every kind of entry, then, keeps its changes in the open the same way: one history entry per
decision, appended, never rewritten. The log pages show each entry's history.

**Only you take an entry out of draft, and only you change a reviewed one.** Validate fails if a
commit by an agent (author Claude, or a `Co-Authored-By: Claude` trailer) removes a `draft: true`
line, or changes or removes an entry you have reviewed; an agent proposes such a change in the pull
request description instead. Whoever commits, a reviewed entry can never be marked draft again or
removed.

To check the log by itself: `python3 _build/trajectory.py` (add `--base <checkout of main>` to apply
the comparison rules locally).

## Moments

A moment is a dated piece written for its time and frozen once published: one file in
`content/moments/`, named `<date>-<slug>.md`, with the frontmatter of
`docs/restructure/templates/moment.md` (or `seam-review.md`) and your prose as the body. Agents
can seed the frontmatter; the body is always yours, and only you publish.

**Writing one.** Keep `status: draft` while you write. A draft is never on the site, but Validate
still checks it:
- `about` names what it is about, each with a `rel` (your word: revisits, cites, answers…) and a
  `ref`: `log/ER-01`, `archive/<slug>`, `corpus/<section>/<slug>`, `record/<row id>`, or another
  moment's id;
- `{{ recall M-2026-01-30-constitution-v1 #rights-protection }}` on its own line pulls an earlier
  moment's section forward: the moment and the section must exist. The page will show that
  section's first paragraph, dated and linked, and the earlier moment will list this one under
  "Recalled by".

**Publishing.** Set `status: published`. Validate then fails with a line beginning `Moment … is
published but not in site/moments.lock`, ending with the exact line to add: add it to
`site/moments.lock` in the same pull request. From then on the body is frozen.

**On the site.** A published moment's page is `moments/<id in lower case>/`, for example
`moments/sr-2027-01/`. The Moments section, its index and its place in the navigation appear with
the first published moment. Each page shows the body, any addenda, an **About** panel from
`about`, and two lists generated beside it rather than written into anyone's text:
**Recalled by** (later moments that recall it) and **Discussed in** (moments whose `about` names
it). "Discussed in" also appears on log entries, corpus pages and Record rows a moment names; an
`archive/<slug>` reference reaches the Record row that links that rationale. Like any page, add
the address to `site/urls.lock` when it should be permanent; Validate warns until you do.

**Correcting a published moment.** Never edit the body. Add at the end:

```
## Addendum — 2027-03-01

What changed, and why.
```

Addenda are dated, in order, and only ever added to. A line in `site/moments.lock` is never
changed or removed, so a published body cannot be re-hashed after an edit, by anyone.

The frontmatter is held the same way. On a published moment, a change to any field (`period`,
`next_review`, `about`, `title`, `date` and the rest) fails Validate unless the same pull request
adds an addendum saying what changed and why; an earlier addendum does not cover a new change. A
moment's `type` never changes once published. Comments in the frontmatter are not compared.

Agents do not edit a published moment at all, addenda included, even to fix a typo: the
authorship check fails such a commit. Ask for a correction and it is drafted in the pull request
description, for you to commit.

**Seam reviews** are moments with `type: seam-review`. SR-2027-01 is seeded for 15 January 2027
with the nine calibration items to read. Its `period.from` is empty: no seam review has been held
yet (the pipeline coherence pass of 2026-09-09 said it was not one), so the start of the period is
yours to set. Before publishing, set `next_review`: Validate fails a published seam review without
one. Each calibration item you read gets a reading in its own file
(`readings`, with `review: SR-2027-01`, the date and the reading); Validate checks the review
exists. A reading may carry `sources` (outside urls); the review's page marks each item read as
resting on an outside source or on the Record and the framework only. The sweep shows the review
when its date is near, and the next one once the date it names approaches.

A published seam review's page opens with **the period**, worked out at build time from the
Record and the log for `period.from` to `period.to`: votes on chain by token, how many anchored a
rationale (and how many of those are archived here), threads that gained instances, review dates
that fell in the period, and the calibration items read. `framework` is counted only where you
have marked it. These figures are computed from the files, not frozen with the body: if the
Record later gains a row for the period, they change.

## Sections

`site/sections.yml` lists the sections in order. A section whose wording is still a draft carries
`provisional: true`, and its page says so; remove the line once the wording is yours. A section
with `home: false` is in the navigation but has no door on the home page. Three sections are built
from data rather than documents: the Log (`kind: log`), Moments (`kind: moments`, hidden until a
moment is published) and the Record (`kind: record`). A retired section's copy is kept verbatim in
`site/retired-sections.yml`.

## Moving a page

GitHub Pages cannot redirect on the server, so the build writes a small page at each old address
that sends readers on. To move a page, add a line to `site/redirects.yml`
(`old/path/: new/path/` or `new/path/#row-or-heading`) in the same pull request. Keep the old path in
`site/urls.lock`; never remove a redirect. Section links into the old page land on the target.

**Never** delete a line from `site/urls.lock` or `site/anchors.lock`, and never change the `slug`
or `section` of a published page.

## When Validate fails

| Message begins | Meaning | Fix |
| :-- | :-- | :-- |
| `"…/" was published … but the build no longer serves it` | A page that has been public would vanish | Restore the page, keep its slug, or add a redirect in `site/redirects.yml` |
| `… the site block is missing …` | A required key (`section`, `slug`, `order`, `kicker`, `card`) is absent | Add it |
| `… section "…" is not in site/sections.yml` | A typo in `section` | Use one of the sections listed in `site/sections.yml` |
| `… slug "…" must be lowercase words joined by hyphens` | A slug would make a bad URL | Change the slug before the page is ever published |
| `… is not valid YAML` | Usually a value with a colon in it | Put the value in double quotes |
| `… both publish to …` / `Alias "…" is claimed by both …` | Two files claim the same URL or name | Change one of them |
| `SITE["base"] is …` | The site's own address is wrong in `site/site.yml` | Set `base` to `https://styg-DRep.github.io/coordination-commons` |
| `… links to "…", which the build does not produce` | A broken internal link | Fix the link, or add the missing name to the target page's `aliases` |
| `… leaves the project path on GitHub Pages` | A link starting with `/` | Use a relative link or the full site address |
| `warning: Anchor "…" has disappeared` | A heading was renamed or removed, or a Record row id changed | Add `{#old-id}` to the renamed heading; restore the row id |
| `"…" redirects to "…", but …` | A redirect points at a page or row that does not exist, or at another redirect | Point it at the final page, and check the row id |
| `Record row "…" links rationale "…", which is about …` | A row and its rationale are about different actions | Put the rationale on the row for the action it was written for; never move a row's `action` |
| `Record id "…" is used twice` / `… are the same act` | A duplicated row | Remove the duplicate you added; ids already published stay |
| `Archived rationale "…" has no Record row` | A rationale was archived without its row | Add a row with its `id`, `action`, `rationale` and `framework: true` |
| `Moment … is published but not in site/moments.lock` | You published a moment | Add the line the message ends with to `site/moments.lock` |
| `Moment … is published and its … changed with no new addendum` | You changed a published moment's frontmatter | Add an addendum at the end saying what changed and why, in the same pull request |
| `Moment … has changed since it was published` | A published body was edited | Undo the edit; put the correction under `## Addendum — YYYY-MM-DD` at the end |
| `Moment … recalls …` | A recall names a moment or section that does not exist, or a published moment recalls a draft | Fix the id or `#anchor` (the heading's address), or publish the earlier moment first |
| `Moment … is a published seam review with no next_review` | The next review has no date | Set `next_review` |
| `Posture … has no review_by` | A reviewed position has no review date | Give it one |
| `… review_by moved from … to … without a new history entry` | A review date was deferred without a reason | Add a `history` entry with `date`, `change` and `reason` |
| `warning: Posture … is suspended` | Its review date has passed | Review it, or defer the date with a reason |
| `… was removed` / `… was edited or removed` / `… has been marked draft again` | A reviewed entry, instance, annotation or reading was changed in a way the log only grows by | Undo it; retract an instance or add an annotation instead |
| `Commit … (an agent's) …` | An agent's commit took an entry out of draft, changed a reviewed entry or a published moment, or published one | Make that change yourself, from the proposal in the pull request description |
| `Every file has a licence (REUSE)` step fails | A new file matches no rule in `REUSE.toml` | Add or extend an annotation (see [Licensing](#licensing)) |

## Working with Claude

**On GitHub.** Mention `@claude` in an issue or a pull-request comment with what you want done.
It reads `CLAUDE.md` and works on a branch, and changes come back as a pull request.

**Verbs.** Three requests have a fixed recipe (`.claude/skills/commons-maintainer/SKILL.md`):

| Write | What happens |
| :-- | :-- |
| `@claude archive <GAID>`, with the rationale attached as a `.md` file or pasted | It checks the GAID in the text matches, archives the text as you gave it, links the Record row (or adds a waiting row if no vote has been synced), adds a source key, and drafts what the rationale's A.6 adds to the log: new entries with `draft: true`; for an entry you have already reviewed, proposals in the pull request description only. It does not lock the archive or set review dates. |
| `@claude note <row id or GAID> — <your note>` | Your words, exactly as written, go on the Record row's `note`. If the row already has a note, it asks first; write `replace` to overwrite, and the old note is quoted in the pull request. |
| `@claude sweep` | A reply with what is due, from the same script as the weekly sweep. |

Only you can start it: the workflow runs for the repository's owner and no one else. It can
commit and push the branch it works on, open a pull request and comment; it cannot merge or push
another branch. An agent's commit that takes an entry out of draft, changes an entry you have
reviewed, or publishes or changes a moment fails Validate: it proposes such changes in the pull
request description, and you make them. Replies can take a few minutes to appear when Actions is
busy.

**The sweep.** Every Monday, after the Record sync, the Sweep workflow runs `_build/sweep.py` and
updates one issue labelled `sweep`: passed and nearing review dates, rows not yet read from the
chain, an open Record-sync pull request, archived rationales not yet locked, drafts outstanding,
entity claims without evidence, a seam review whose date is near or past, and calibration items
not yet read (with the review that will read them). A script decides what is due, not
an agent; to change what counts, change the script. The issue gets a comment only when the due
list has changed. Below it, **for information** and never as due, are the actions still open at
the Record's last change, with your vote if one is on chain; a new action there sends no
notification.

**In a session** (claude.ai, Claude Code, or a linked desktop): ask it to work in a clone of this
repository. It follows the same `CLAUDE.md`, and the same verbs.

Either way, Claude does not write the corpus's arguments or the Moments; it handles structure,
metadata, checks and drafts for your review.

## Licensing

Every file's licence is set by path in `REUSE.toml` (see `LICENSE.md`): writing CC BY-SA 4.0,
code MIT, the Record and the lock files CC0, the fonts OFL. A new file is covered automatically
by the rule for its place: a new corpus page, rationale or moment is CC BY-SA, a new file under
`_build/` is MIT. If you add a file somewhere the rules do not fit (new code outside `_build/`, a
data file meant to be CC0, anything by someone else), add or extend an annotation in
`REUSE.toml`; the last matching annotation wins. Validate runs `reuse lint` and fails if any file
is uncovered.

Quoting someone else's work inside your writing needs nothing here: the quotation keeps its own
terms, and `LICENSE.md` says so. A whole file of someone else's (a copy of a CIP, say) needs its own
annotation with its author and licence.

## Settings that live outside the files

| Setting | Where | Value |
| :-- | :-- | :-- |
| Pages source | Settings → Pages → Build and deployment | **GitHub Actions** |
| Claude's credential | Settings → Secrets → Actions | `CLAUDE_CODE_OAUTH_TOKEN` (installed with the Claude GitHub app) |
| Deployment environment | Settings → Environments → `github-pages` | Created by the first deploy; deploys only from `main` |
| Record sync pull requests | Settings → Actions → General → Workflow permissions | Tick **Allow GitHub Actions to create and approve pull requests** |
| Sweep issue | Created by the first Sweep run, with the `sweep` label | Close it to stop the comments; the next run opens a new one |
| Protect `main` | Settings → Rules → Rulesets → "main Protection" | Target: the **default branch** only (a ruleset on all branches blocks every branch push, the Claude action's included). Rules: **Require a pull request**, **Require status checks**: `build-and-validate` and `content-review`, **Block force pushes**, **Restrict deletions**; no bypass. This is what actually stops a push to `main`; the rest is instruction and narrowed tools. |

## What comes next

Phases 0 to 4 of the restructure plan (`docs/restructure/PLAN.md`, §12) are done: the content
model, the Record, the Log, the sweep and verbs, and Moments. Phase 5, intake reading the log
before a new rationale is written, waits until enough entries are reviewed and the first seam
review is published, so that drafts do not become priors. This file is updated in the same pull
request as any change it describes.
