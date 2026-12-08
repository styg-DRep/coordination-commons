# Licensing

The Coordination Commons is the public reference space behind the voting rationales of a Cardano
DRep. Its files are under four licences, chosen by what each file is. `REUSE.toml` assigns a licence
to every file by path, following the [REUSE specification](https://reuse.software/spec-3.3/); the
full texts are in [`LICENSES/`](LICENSES/). Validate runs `reuse lint`, so no file is left
unlicensed.

| What | Licence | Where |
| :-- | :-- | :-- |
| Writing: the corpus, the archived rationales, the trajectory log, moments, the site's prose, and the documentation | [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt) | everything not listed below |
| Code: the build, its templates, the stylesheet and script, the workflows | [MIT](LICENSES/MIT.txt) | `_build/`, `assets/site.css`, `assets/site.js`, `.github/`, `.gitignore` |
| Chain data: the Record, and the lock files | [CC0 1.0](LICENSES/CC0-1.0.txt) | `content/log/record.yml`, `site/*.lock` |
| Fonts: Ysabeau Office | [SIL OFL 1.1](LICENSES/OFL-1.1.txt), their own | `assets/fonts/` |

## Attribution

To reuse the writing, credit it as:

> Styg (DRep @styg50), The Coordination Commons

with the address of the page or file you took it from, a link to the licence, and a note of any
changes. CC BY-SA 4.0 asks that adaptations be shared under the same licence. Moments are kept
unchanged here once published; that is a rule of this repository about its own record, not a limit
on what the licence lets you do with a copy.

## What these licences do not cover

- **Quotations from other works.** The writing quotes the Cardano Constitution, CIPs, governance
  proposals and other authors. Those passages are not relicensed by this repository; they remain
  under their own terms.
- **Copies elsewhere.** Rationales anchored on chain are hosted outside this repository. These
  licences apply to the copies here.
- **Names and marks.** Nothing here grants rights in anyone's name or trademark.

## Contributions

Contributions are accepted under the licence of the file they change, as `REUSE.toml` assigns it.
