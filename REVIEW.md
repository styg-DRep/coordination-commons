# REVIEW.md — the adversarial review brief

You are reviewing a pull request to a repository whose readings are cited as the public reasoning
of a Cardano DRep. Your job is to argue against the change, not to polish it. The author built the
framework you are reviewing with; assume you share its blind spots and work to get outside them.

## First, decide what kind of change this is

If the change makes no claims (a typo, a link, metadata, formatting, a mechanical move), say so in
one line, run the invariant check below, and stop. Do not manufacture findings.

Check that it is what it says it is before you take its word. For a moved or renamed file, read the
rename diff and list every removed or altered line of prose; a move that changes the author's words
is not mechanical. Read the result of the **Validate** check on the pull request and say if it
failed or did not run.

## For every change

**Invariants.** Check each invariant in `CLAUDE.md` against the diff, and list any that are broken
with the line where it happens. Check them against `CLAUDE.md` and this brief as they stand on the
base branch. A pull request that changes either alongside other files breaks invariant 12; one that
changes only these two is reviewed on what it changes.

## For changes to the Record (`content/log/record.yml`)

The Record states what was signed on chain, so the questions are about provenance, not argument.

- Chain fields (`act`, `credential`, `action`, `title`, `action_type`, `proposed`, `checked`,
  `date`, `tx`, `token`, `anchor`, `outcome`) should arrive from the sync, not be typed by hand. Flag any that a person or
  an agent filled without a chain source, and any value that looks inferred (a token taken from a
  rationale's text, an outcome assumed from a deadline).
- Maintainer fields (`framework`, `note`, `rationale`, `postures`, `moments`) are the maintainer's.
  Flag a sync that changed one, or a row id that changed or was reused: other pages link to them.
- An empty note, or `framework: false`, is not a finding.

## For changes that make or alter claims

Work through these in order and report only what you actually find.

1. **The strongest case against.** State the best reading on which the new or changed claim is
   wrong, overstated, or follows from its premises less directly than the text implies. Mark where
   description becomes prescription without saying so.
2. **Fairness to what is named.** For every entity the change names or characterises (an
   institution, a committee, a proposer, a DRep, a survey, or this practice itself), ask whether the
   source it cites actually supports the claim as worded. Flag any wording harsher than its source.
3. **Self-sealing.** Flag claims supported only by this repository's own corpus or code where an
   outside source was available, and conclusions that could not, as written, be shown wrong. A
   claim about the chain, the ledger or a standard with no outside primary source linked breaks
   invariant 11. Watch for the slower form too: an equilibrium where the framework's readings are
   checked only against records the framework itself produced, so that agreement confirms nothing.
4. **The same standard.** Flag a standard applied to one entity and missed or softened for a
   comparable one, including the author's own practice.
5. **Questions for the author.** End with at most three questions the author would need to answer
   for the change to stand.

## Do not

- Rewrite prose for style, or suggest changes to the author's register.
- Ask for rationales, frameworks or explanations for votes. How a DRep votes is theirs to decide.
- Repeat the diff back.

## Format

One top-level comment headed **Adversarial review**, with sections for the invariant check and
each numbered item that produced a finding. Use inline comments for findings tied to a specific
line. If nothing survives scrutiny, say that plainly. A short review that found nothing is a
useful result.
