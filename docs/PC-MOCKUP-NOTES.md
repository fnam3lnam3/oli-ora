# claude/pc-mockup handoff notes

Branched from `fee87ee` (claude/juliananeelbauer-website-luby4q). It uses the same file layout, so `git diff fee87ee claude/pc-mockup` shows every change. The entry file is `index.html`, and the world pages are in `worlds/`.

## What changed from the hilltop design

The home page now has a maze-circle portrait hero with a gold halo (`assets/photos/about/portrait.jpg`). Below it is a star-map hill: an accurate early-September pre-dawn sky with Orion (`assets/images/hilltop-sky.svg`) over a crowd photo (`assets/images/hilltop-crowd.png`). Menu plaques float at percentage positions over the photo, and the Quarry doorway carries an inline-SVG golden key. Section names drop "The".

- **Library**: atrium background with three bookshelves (`assets/library/atrium.jpg`, `css/library-atrium.css`).
- **Workshop**: wood bench (`css/workshop-bench.css`, `assets/workshop/*`) and new patent and Instinct-series copy.
- **Boards**: Startup Shell, Dare to Dream and PIVOT, with the tagline "Service is good work."
- **Night Shift** (`radio.html`): new SVG radio scene with a Technician-band dial.
- **Floor** (`music.html`): festival laser lighting (`js/floor-lights.js`), headline "Life OST".
- **Green Room**: gold medallion charms (inline SVG) and a mirror of curled old-print frames, with the user's costumed portrait behind them (`assets/photos/theater/me-in-mirror.jpg`).
- **Forest**: a still trail-running photo (`assets/photos/trails/trail-run.jpg`).

There are no font files. The typefaces are system stacks in `css/base.css` (Didot/Bodoni display, Iowan/Palatino serif). Every referenced asset is committed.

## Merge with care

1. This branch's `quarry.html`, `trails.html`, `theater.html` and `api/profile.json` replace the ones on fee87ee. These pages do not reference the dressing-table portraits or `trail-run.mp4`, although both are still in the tree. Re-add the video block on `trails.html`, and decide with the user how the dressing-table photos fit the new mirror. Keep this branch's Quarry content: the Paleoflora paper link (PALAIOS 17(6), 2002), the user's role as undergraduate research fellow for Hermann W. Pfefferkorn, and the note that "Lepidodendron viroyensis" was a field name, renamed for publication.
2. Mobile overflow: on a 375 px emulated phone, the home, Green Room and Forest pages have no sideways scroll (scrollWidth equals innerWidth). Headless Chrome screenshots at 430 px clip because headless enforces a minimum window width. Confirm on a real device.
3. Rights for `hilltop-crowd.png` (a screenshot with labels that the plaques cover) and `atrium.jpg` are not cleared for publication yet.
4. Placeholders remain: Library story and essay PDFs, theater show photos, and the "The code" card on Night Shift (a GitHub search link). The Instinct series links need sign-in until the user makes them public.
5. Untouched: CNAME, docs/DOMAINS.md, robots.txt, sitemap.xml, .well-known.
