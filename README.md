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
