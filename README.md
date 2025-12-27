# TheWordSmithBird (LYRIC_MASTER)

This folder is a **static HTML lyric archive** (meant to be browsed locally or hosted with GitHub Pages).

## Open It (local)

- Open `index.html` in a browser, or run a quick local server:
  - `python3 -m http.server 8000`
  - then visit `http://localhost:8000`

## Host It (GitHub Pages)

- Keep the root `.nojekyll` file (it prevents GitHub Pages from hiding folders like `_resources/`).
- Set Pages to deploy from the repo root (or `main` branch root, depending on your Pages config).

## Entry Points / Navigation

- Root entry: `index.html` (redirects into the notebook)
- Notebook entry: `01_Rap_Notebook/Main_Arsenal_Index.html`
- Other “hub” pages:
  - `01_Rap_Notebook/README.html` (ARS-00 overview)
  - `01_Rap_Notebook/01_singles/Singles_Arsenal.html`
  - `01_Rap_Notebook/02_mixtape_sessions/MixtapeSessions_Arsenal.html`
  - `01_Rap_Notebook/03_phase2/Phase2_Arsenal.html`

To edit the link navigation, update the hub pages above (they contain the tables/lists that drive browsing).

## Resources / Attachments

- Shared attachments live in `_resources/` at repo root.
- Current human-readable files:
  - `_resources/ARS-00.csv`
  - `_resources/arsenal_catalog.csv`
  - `_resources/MEDIA.csv`

If a page shows broken images, check that the referenced filenames exist in `_resources/`.

## Audio (do not store binaries here)

Golden rule: **this repo references audio, it never stores audio**.

- ✅ Keep here: `.html`, `.md`, `.csv`, scripts, notebooks
- ❌ Do not put here: `.mp3`, `.wav`, `.m4a`, etc.

Instead:
- Put audio in an external bucket (Cloudflare R2 / S3-compatible) and serve it via HTTPS (CDN/custom domain).
- Use `_resources/MEDIA.csv` as the **source of truth** for audio URLs/keys.

Recommended R2-style layout (example):

`audio/HAWK-ARS-01/will_you_listen.mp3`

`audio/HAWK-ARS-02/swordfish.mp3`

### Embed audio in a lyric page

Use an absolute URL so the HTML stays portable:

```html
<audio controls preload="none">
  <source src="https://assets.omniversalmedia.shop/audio/HAWK-ARS-02/swordfish.mp3" type="audio/mpeg">
  Your browser does not support the audio element.
</audio>
```

## “Finish Filling It Out” Checklist

- Add missing exports:
  - Create/Export the missing sections (e.g. `01_Rap_Notebook/04_reckoning/`) and link them from `01_Rap_Notebook/Main_Arsenal_Index.html`.
- Add missing media:
  - Place images/audio into `_resources/` and update `src=` / `href=` in the relevant HTML pages.
- Re-run the audit script and fix any missing local links.

## Audit (broken links / missing media)

Run:

- `python3 scripts/audit_assets.py`

It reports:
- Broken local `href=` / `src=` links in HTML (excluding `http(s)://`)
- Missing referenced images/audio
- What media files exist in the repo

To validate external audio links in `_resources/MEDIA.csv`:

- `python3 scripts/audit_assets.py --check-media`
