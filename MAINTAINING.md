# Maintaining the Coordination Commons

How to make changes, written as recipes. The rules behind them are in [`CLAUDE.md`](CLAUDE.md);
the reasons are in [`docs/restructure/PLAN.md`](docs/restructure/PLAN.md).

## How a change gets published

Every change goes through a pull request. Nothing is published until it is merged.

1. Edit markdown on a branch: in GitHub's web editor ("Edit this file" → "Create a new branch"),
   in a local clone, or by asking Claude (below).
2. Open a pull request. Three things run on it:
   - **Validate** builds the site and checks it. A red check means something would break if
     merged; the log of the failed step says what, in plain language.
   - **Claude Content Review** (for corpus and documentation changes) argues against the change
     according to [`REVIEW.md`](REVIEW.md). Read it as an antagonist's case, not a verdict.
   - **Claude Code Review** (for changes to `_build/`, `.github/` or `assets/`).
3. To see the built site before merging: open the Validate run → "Artifacts" → download
   `site-preview`, unzip, open `index.html`.
4. Merge. **Deploy** builds the site again and publishes it, usually within two minutes. If
   validation fails at that point, nothing is published and the live site stays as it was.

You never need to run Python or touch HTML.

## Everyday edits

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
  section: notes                 # foundations | seam | instruments | rationales | notes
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
| `vote` | The verdict block on a rationale (`verdict`, `gaid`, `ga_type`, `submitted`, `expires`) |

**Add a rationale.** Until the Record replaces the Rationales section, a published rationale lives
at `content/archive/rationales/<slug>/rationale.md` with a `site:` block in section `rationales`
and a `vote` block (copy an existing one). A rationale with no `site:` block is archived but not
shown on the site.

## The Record

`content/log/record.yml` lists every act signed on chain with your DRep credentials: votes,
registration and metadata updates, and, added by hand, CIP-179 survey responses and Ekklesia votes.
It is not on the site yet; the Record page arrives in the next part of Phase 2b.

**How it fills.** Every Monday, and whenever you run it (Actions → Record sync → Run workflow), the
sync reads Koios for each credential in `site/site.yml` and opens or updates one pull request,
"Record: sync from chain". It writes only what the chain shows: `act`, `credential`, `action`,
`title`, `action_type`, `date`, `tx`, `token`, `anchor`, `outcome`. If Koios has nothing new, no
pull request appears. The description lists what was added or changed and the validator's result;
to run Validate and the content review on it too, close the pull request and reopen it.

**What is yours.** `framework`, `note`, `rationale`, `postures` and `moments`. New rows arrive with
them empty. Fill them on the sync's branch before merging, or later in any pull request, or leave
them empty: a vote with no note is still a complete row. The sync never changes these fields.

**Add an act Koios does not index** (a survey response, an Ekklesia vote): add a row by hand with
`act: survey` or `act: ekklesia`, an `id` of your choosing (lowercase words and hyphens), and what
you know. The sync leaves such rows alone.

**Link a rationale before its vote is read.** Add a row with an `id`, the `action` (GAID), the
`rationale` slug and `framework: true`, and leave the chain fields empty. The next sync fills them
from your vote on that action and keeps the `id`. If you never voted on it, the row stays as it is.

**Ids are permanent.** Other pages will link to `record/#<id>`. Never change or reuse one. Rows the
sync creates are named from the transaction and the action (`vote-<tx>-<action>`), because one
transaction can carry votes on several actions, and each is its own row.

**The sync checks itself.** Before writing, it refuses a Record in which an id repeats, an act
appears twice, or a row links a rationale written for a different action. Validate runs the same
checks on every pull request.

**Never** delete a line from `site/urls.lock` or `site/anchors.lock`, and never change the `slug`
or `section` of a published page.

## When Validate fails

| Message begins | Meaning | Fix |
| :-- | :-- | :-- |
| `"…/" was published … but the build no longer serves it` | A page that has been public would vanish | Restore the page, or keep its slug. (From Phase 2, a redirect is also possible.) |
| `… the site block is missing …` | A required key (`section`, `slug`, `order`, `kicker`, `card`) is absent | Add it |
| `… section "…" is not in site/sections.yml` | A typo in `section` | Use one of the sections listed in `site/sections.yml` |
| `… slug "…" must be lowercase words joined by hyphens` | A slug would make a bad URL | Change the slug before the page is ever published |
| `… is not valid YAML` | Usually a value with a colon in it | Put the value in double quotes |
| `… both publish to …` / `Alias "…" is claimed by both …` | Two files claim the same URL or name | Change one of them |
| `SITE["base"] is …` | The site's own address is wrong in `site/site.yml` | Set `base` to `https://styg-DRep.github.io/coordination-commons` |
| `… links to "…", which the build does not produce` | A broken internal link | Fix the link, or add the missing name to the target page's `aliases` |
| `… leaves the project path on GitHub Pages` | A link starting with `/` | Use a relative link or the full site address |
| `warning: Anchor "…" has disappeared` | A heading was renamed or removed | Add `{#old-id}` to the renamed heading |
| `Record row "…" links rationale "…", which is about …` | A row and its rationale are about different actions | Put the rationale on the row for the action it was written for; never move a row's `action` |
| `Record id "…" is used twice` / `… are the same act` | A duplicated row | Remove the duplicate you added; ids already published stay |
| `Archived rationale "…" has no Record row` | A rationale was archived without its row | Add a row with its `id`, `action`, `rationale` and `framework: true` |

## Working with Claude

**On GitHub.** Mention `@claude` in an issue or a pull-request comment with what you want done.
It reads `CLAUDE.md` and works on a branch, and changes come back as a pull request.

**In a session** (claude.ai, Claude Code, or a linked desktop): ask it to work in a clone of this
repository. It follows the same `CLAUDE.md`.

Either way, Claude does not write the corpus's arguments or the Moments; it handles structure,
metadata, checks and drafts for your review.

## Settings that live outside the files

| Setting | Where | Value |
| :-- | :-- | :-- |
| Pages source | Settings → Pages → Build and deployment | **GitHub Actions** |
| Claude's credential | Settings → Secrets → Actions | `CLAUDE_CODE_OAUTH_TOKEN` (installed with the Claude GitHub app) |
| Deployment environment | Settings → Environments → `github-pages` | Created by the first deploy; deploys only from `main` |
| Record sync pull requests | Settings → Actions → General → Workflow permissions | Tick **Allow GitHub Actions to create and approve pull requests** |

## What changes in later phases

The restructure plan (`docs/restructure/PLAN.md`, §12) next archives the rationales behind the
Record of every on-chain act, then adds the Log and Moments, each with its own recipes here. This file is updated in the same pull request as each phase.
