# Mugdha Gupta – portfolio site source

This folder is the tool that builds the portfolio at https://mugdhagupta97.github.io.
The live site is plain HTML/CSS/JS generated from these files.

## What's here

| Path | What it is |
|---|---|
| `build2.py` | The generator. Reads the content and writes the finished site to `../dist/` |
| `pages.json` | All page content (text, images, layout positions) exported from UXfolio |
| `urlmap.json` | Maps each UXfolio image URL to its local file in `img/` |
| `img/` | All case-study images |
| `thumbs/` | Project thumbnails (Graffix, Favio, Sprout) with the redrawn phone/tablet frames |
| `v2/styles.css` | All styling (UXfolio-matched layout, fonts, mockups, sliders) |
| `v2/site.js` | Interactions: menu, sliders, dot grid, scroll fade, card tilt |
| `v2/fonts/` | Self-hosted fonts (Lexend, Roboto, Inter, Source Sans 3, Barlow Condensed, Outfit, PT Serif) |
| `v2/favicon.svg` | Browser-tab icon |
| `thumbfix/` | HTML used to redraw the device frames on the thumbnails |
| `resume/` | Resume source (`resume-v2.html`), its fonts, and the final PDF |

## Rebuild the site

Needs Python 3 with Pillow (`pip install pillow`).

```bash
# the contact email shown in the footer and used by the About contact form
export CONTACT_EMAIL="your-email@example.com"
python3 build2.py
```

The finished site appears in `../dist/`. Copy its contents to the root of the
`mugdhagupta97.github.io` repository (main branch) and push. GitHub Pages publishes it
within a minute or two.

## Common edits

- **Text in a case study:** edit the matching block in `pages.json` (search for the sentence), then rebuild.
- **Per-section settings** (gallery type, card colours, backgrounds, captions): the `SEC` and `CAPS`
  dictionaries near the top of `build2.py`, keyed by the last 6 characters of each section id.
- **Colours, spacing, fonts:** `v2/styles.css`.
- **Resume:** edit `resume/resume-v2.html`, print to PDF (Chrome headless `--print-to-pdf`), replace the PDF.
