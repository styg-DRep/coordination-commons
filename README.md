# The Coordination Commons

The public reference space behind the Cardano DRep voting rationales of @styg50. Static HTML, no framework, no build step required to serve.


## Editing

Edit the markdown in `_source/` (or the configuration in `_build/build.py`), then rebuild and
validate. Do not edit the generated HTML: the next build overwrites it, and hand edits are how the
site and its sources drifted apart before December 2026. Requires Python and one dependency:

```
pip install markdown
python3 _build/build.py
python3 _build/validate.py
```

The build wipes and regenerates the five funnel directories only. It never touches `assets/`,
so hand edits to CSS and JS are safe.

`validate.py` fails if a published URL (listed in `site/urls.lock`) is no longer served, if a slug
is not a clean URL, if the base address is wrong, or if any internal link is broken. It warns if a
heading anchor listed in `site/anchors.lock` has disappeared. Never delete lines from either lock.

Everything about the site's shape, which documents are published, which funnel they sit in,
reading order, card copy, typed edges, and which pages carry the seam marker, lives in the
`MANIFEST` and `FUNNELS` lists at the top of `_build/build.py`. Adding a document is one entry in
`MANIFEST` plus a file in `_source/`.

## Structure

```
/                        the Space — five doors, all converging on the seam
/foundations/            the derivation: ontology → primer → rights → consent
/seam/                   the marked joint, and the engineering crossing
/instruments/            intake and sort, the diagnostic, abstention spines
/rationales/             the voting record, one addressable page per vote
/notes/                  working diagnostics, evidence anchors, trajectory maps
/index-of-work/          every page, by funnel
/about/                  how to cite, how it re-versions, the falsification terms
```

## Citation design

This is the point of the site, so it should be clear. Every page carries a permanent URL
in a citation block, and every `h2`/`h3` gets a stable `id` plus a `§` anchor that copies a deep
link to that section alone. Rationales should cite the section, not the site:

```
https://<base>/foundations/rights/#the-right-to-settlement-access
```

Because the anchors are derived from heading text, **renaming a heading breaks inbound links from
rationales already on chain.** If a heading has been cited, keep its old `id` (add
`{#old-id}` to the heading in the markdown source — `attr_list` is enabled) rather than letting
the slug drift.

## Adding a rationale

Add the markdown to `_source/`, then add a `MANIFEST` entry in the `rationales` funnel with a
`vote` block:

```python
{
    "slug": "some-action", "funnel": "rationales", "src": "some-action.md",
    "title": "…", "subtitle": "…",
    "kicker": "Voting rationale · Treasury Withdrawal",
    "strip_contents": True, "strip_meta_table": True, "demote": True,
    "vote": {"verdict": "ABSTAIN", "gaid": "gov_action1…",
             "ga_type": "Treasury Withdrawal",
             "submitted": "…", "expires": "…"},
    "card": "One or two sentences for the ledger and the index.",
},
```

The three cleanup flags are for documents exported from Google Docs. Markdown authored natively
needs none of them.

## Notes

- No analytics, no cookies, no trackers, no browser storage. Nothing about a visit is recorded.


