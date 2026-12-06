# Fonts

**Ysabeau Office**, by Christian Thalmann (Catharsis Fonts), licensed under the SIL Open Font
License 1.1. The full license is in [`OFL.txt`](OFL.txt) and must stay alongside the font files.

The files are served from this site, so a visit makes no request to a font service. They come from
the npm package `@fontsource-variable/ysabeau-office` version 5.3.0 (variable weight, normal and
italic), which repackages the font as published on Google Fonts.

Only the subsets the site's text uses are included: `latin`, `latin-ext` (for ₳), `greek`,
`math` (arrows) and `symbols`. A browser downloads a subset only when a page uses one of its
characters. If text in another script appears (Cyrillic or Vietnamese, say), it falls back to the
next font in the stack until that subset is added.

To add a subset or upgrade the font: take the `.woff2` files and the matching `@font-face` blocks
from the package's `wght.css` and `wght-italic.css`, put the files here, and change the blocks so
the family is `'Ysabeau Office'` and the URLs read `fonts/<file>`. Validate's comparison with the
base branch will show the change.
