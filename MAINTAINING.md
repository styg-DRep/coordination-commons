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

**Correct or revise a page.** Edit its markdown in `_source/`. Find the file from the page's
citation block or from the `MANIFEST` list in `_build/build.py`.

**Rename a heading.** Section anchors come from heading text, and rationales on chain may cite them.
Keep the old anchor by adding it in braces to the end of the renamed heading:

```
## The layer we already trust {#the-layer-you-already-trust}
```

`site/anchors.lock` lists every anchor ever published; Validate warns if one disappears.

**Add a page.** Put the markdown in `_source/` and add one entry to `MANIFEST` in
`_build/build.py` (funnel, slug, card text, and any typed edges). The slug becomes the permanent
URL, so it must be lowercase words joined by hyphens. Once merged, add the new path to
`site/urls.lock`; Validate's warning will name it.

**Add a rationale.** For now, as before: markdown in `_source/` plus a `MANIFEST` entry in the
`rationales` funnel with a `vote` block (see existing entries). The three cleanup flags
(`strip_contents`, `strip_meta_table`, `demote`) are for documents exported from Google Docs.
Phase 2 replaces this: rationales will be archived in the repository with their appendices and
not rendered as pages, and the site will carry the Record of every on-chain act instead.

**Never** delete a line from `site/urls.lock` or `site/anchors.lock`, and never change the slug of
a published page.

## When Validate fails

| Message begins | Meaning | Fix |
| :-- | :-- | :-- |
| `"…/" was published … but the build no longer serves it` | A page that has been public would vanish | Restore the page, or keep its slug. (From Phase 2, a redirect is also possible.) |
| `MANIFEST lists "…" but it is not in _source/` | A listed file is missing | Add the file, or remove the entry |
| `Slug "…" must be lowercase words joined by hyphens` | A slug would make a bad URL | Change the slug before the page is ever published |
| `SITE["base"] is …` | The site's own address is wrong in `_build/build.py` | Set it to `https://styg-DRep.github.io/coordination-commons` |
| `… links to "…", which the build does not produce` | A broken internal link | Fix the link or the edge alias |
| `… leaves the project path on GitHub Pages` | A link starting with `/` | Use a relative link or the full site address |
| `warning: Anchor "…" has disappeared` | A heading was renamed or removed | Add `{#old-id}` to the renamed heading |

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

## What changes in later phases

The restructure plan (`docs/restructure/PLAN.md`, §12) moves the corpus to `content/`, moves page
metadata out of `build.py` into each file, and adds the Log, the Record and Moments, each with
its own recipes here. This file is updated in the same pull request as each phase.
