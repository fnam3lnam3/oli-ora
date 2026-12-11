# juliananeelbauer.com

A hilltop with twelve paths and one way down. Each opens a different world.

Plain HTML, CSS, and JavaScript. No framework, no build step, no cookies, no ad trackers, no external fonts, no third-party scripts. One small first-party visitor counter (js/visit.js) reports to a private dashboard; see privacy.html. Every file is owned outright and runs on any static host.

## Map of the site

| Path | World | File |
|---|---|---|
| Home | The hill (sanctuary, twelve paths) | `index.html` |
| I | The Ledger: career | `worlds/career.html` |
| II | The Workshop: agents, IP, Technica, Bitcamp, Startup Shell | `worlds/systems.html` |
| III | The Studio: podcasts, talks, press | `worlds/voices.html` |
| IV | The Grid: energy, Kardashev SPV | `worlds/energy.html` |
| V | The Orbit: space law and finance | `worlds/space.html` |
| VI | The Library: writing, Seasons | `worlds/writing.html` |
| VII | The Gallery: paintings, art garden | `worlds/gallery.html` |
| VIII | The Floor: music | `worlds/music.html` |
| IX | The Green Room: theater | `worlds/theater.html` |
| X | The Forest: running, city maps, clubs | `worlds/trails.html` |
| XI | The Night Shift: KB3TAG, mesh networks | `worlds/radio.html` |
| XII | The Table: boards | `worlds/boards.html` |
| XIII | The Quarry: science, the way down | `worlds/quarry.html` |
| | About, Collaborate, Backstage (hidden), 404 | `worlds/about.html`, `worlds/contact.html`, `worlds/backstage.html`, `404.html` |

Machine-readable layer: `llms.txt`, `api/profile.json`, `sitemap.xml`, `robots.txt`, `humans.txt`, `.well-known/security.txt`, and schema.org JSON-LD on the home page.

Adding photos, links, and documents: see [EDITING.md](EDITING.md).

## Preview locally

```
python3 -m http.server 8000
# open http://localhost:8000
```

## Deploy (recommended: GitHub Pages + Namecheap DNS)

Cost: $0 beyond the domain. Free TLS. The site remains plain files you can move anywhere in minutes.

1. Merge this branch into `main`.
   - Note: this repository is private. GitHub Pages on a private repository requires a paid GitHub plan (Pro, Team, or Enterprise). Either upgrade, make the repository public (it contains no personal contact data), or use Cloudflare Pages, which deploys private repositories free.
2. GitHub repository > Settings > Pages > Source: "Deploy from a branch", Branch: `main`, folder `/ (root)`. The `CNAME` file already declares `juliananeelbauer.com`.
3. Namecheap > Domain List > juliananeelbauer.com > Manage > Advanced DNS. Delete the default parking records, then add:

   | Type | Host | Value |
   |---|---|---|
   | A Record | @ | 185.199.108.153 |
   | A Record | @ | 185.199.109.153 |
   | A Record | @ | 185.199.110.153 |
   | A Record | @ | 185.199.111.153 |
   | CNAME Record | www | `<your-github-username>.github.io.` |

4. Wait for DNS (usually under an hour), then in GitHub Pages settings tick "Enforce HTTPS".
5. Email: Namecheap > Domain > Redirect Email, add a forwarder `hello@juliananeelbauer.com` to your personal inbox. The site only ever shows the `hello@` address.

Redirecting juliananeelbauer.net and .org to the .com, plus the full domain portfolio: see [docs/DOMAINS.md](docs/DOMAINS.md).

Other hosts work identically (Cloudflare Pages, Netlify, Vercel, or any VPS running nginx): upload the folder as-is. Nothing needs compiling.

## Sovereignty, concretely

- No requests leave the visitor's browser except iframes you deliberately embed (Technica, Bitcamp) and links they click.
- Analytics: only the private visitor count described in privacy.html. Its Worker and dashboard live outside this repo.
- Content is copyright Juliana Neelbauer, all rights reserved (see `NOTICE`); code is MIT (see `LICENSE`).

## Lean launch (current `main`)

`main` is the lean version: **About** (the homepage), **Quarry** and **Collaborate**. The complete site (the Hill, every world, the Library canon, the campfire, the playlists and the rest) is stored, not served, on the branch `full-site` and the tag `v1.0-full`. Work on the full site there; bring pages back to `main` as they are ready.
