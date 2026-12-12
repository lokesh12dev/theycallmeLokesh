# They Call Me Lokesh

A WebGL portfolio experience: night-city hero, works stage with a dancing
man, a room of memories (guestbook), and a contact finale — smooth scroll,
Cinema-grade motion throughout.

## Run it

Double-click **start.command**, or:

```sh
cd /Users/m.lokesh/messi
python3 serve.py
```

Then open http://localhost:8000/. Do not open `index.html` from disk: the
site is an ES-module/WebGL app and browsers block its module and model
requests on `file://`.

## What is here

- `index.html` — the site's document: loader screen, then the app root.
- `assets/` — the production JS bundle, CSS, 3D models (`scene`, `man`), audio,
  textures and the twelve project screen stills.
- `projects/` — the twelve hover reels shown on the works stage.
- `fonts/`, `basis/`, `favicon/` — fonts, Basis transcoder and icons.
- `serve.py` / `start.command` — small static server with byte-range support
  (needed by the reels and soundtrack) plus the guestbook endpoint:
  `GET /rest/v1/guestbook` reads `guestbook.json` (seed) merged with
  `guestbook.local.json` (entries added locally); `POST` appends a memory.
- `loader.avif` — the blurred loader backdrop.

## Works

Twelve projects, in order: A garden full of clothes, Residency, Web browser
game (Namma Forge), Ticket booking platform (MovieVerse), Open-source music
app (Forge), Forge clip, Forge clone, Youcan — gym platform, Forge fitness,
Shoe forge, Forge Discord, 3D lobby. Each links out to its live site.

## Notes

- Everything visual is local: no fonts, images, videos, sounds or shaders are
  fetched from the network; the only remote requests are the outbound links
  you click (project sites, GitHub, Instagram, portfolio).
- HEAD/GET byte ranges are supported so the project reels and the soundtrack
  can seek and loop normally.
- The guestbook ships empty — memories added through the room's terminal
  form are stored locally in `guestbook.local.json`.

## Deployment

- **Live (Vercel):** https://theycallmelokesh.vercel.app/ — project `theycallmeLokesh`.
  `vercel.json` rewrites the SPA project routes (`/shoe-forge`, `/about`, …) to
  `index.html`; `api/guestbook.js` is the guestbook endpoint on Vercel
  (in-memory store seeded with Lokesh's first memory — entries persist while
  the function instance is warm).
- **Local:** `python3 serve.py` (or double-click `start.command`) serves the
  same site on http://localhost:8000/ with the file-backed guestbook.
- Redeploy after changes: `vercel deploy --prod` from this folder, or push to
  `main` if the GitHub repo is connected to the Vercel project.
- **Bundle naming (important):** `assets/index-lokesh-v<N>.js` (entry) and
  `assets/index-lokesh-sb-v<N>.js` (Supabase chunk) are coupled — the chunk
  statically imports the entry by filename, and the entry dynamically imports
  the chunk. Bump `<N>` on BOTH files together whenever either file's content
  changes, update the references in `index.html` and `vercel.json`, and never
  rename one without the other (immutable caching depends on it).
