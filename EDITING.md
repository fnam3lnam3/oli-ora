# Editing guide

> **v1.0: launch now, add as you go.** Nothing on the site waits on a photo or a file. Anything that is not there yet is simply not shown: no grey boxes, no dead links. Add a file or a link and that piece appears on its own, with no code change. See the sections below.

Everything is plain text. Edit any `.html` file directly; there is no build step.

## 1. Photos

Every image on the site is a *slot*. Until a file exists, the slot is hidden, along with anything that only makes sense with it (a caption, a photo reel, a whole band such as *At the launch pad*, a painting in the Gallery). Once the file is there, it appears on the next page load. To fill one, save a JPG at `assets/photos/<path>` exactly as listed below. Recommended: long edge 1600 to 2400 px, under 500 KB (export at quality 75 to 80).

| File to add | Appears in |
|---|---|
| `assets/photos/about/portrait.jpg` | `worlds/about.html` |
| `assets/photos/energy/re-plus-2025-flip.jpg` | `worlds/energy.html` |
| `assets/photos/' + w.slot + '` | `worlds/gallery.html` |
| `assets/photos/art/pastel-1.jpg` | `worlds/gallery.html` |
| `assets/photos/art/pastel-2.jpg` | `worlds/gallery.html` |
| `assets/photos/art/pastel-3.jpg` | `worlds/gallery.html` |
| `assets/photos/art/pastel-4.jpg` | `worlds/gallery.html` |
| `assets/photos/art/pastel-5.jpg` | `worlds/gallery.html` |
| `assets/photos/art/pastel-6.jpg` | `worlds/gallery.html` |
| `assets/photos/music/dj-dance-floor.jpg` | `worlds/music.html` |
| `assets/photos/music/imogen-heap.jpg` | `worlds/music.html` |
| `assets/photos/music/mushroom-costume.jpg` | `worlds/music.html` |
| `assets/photos/space/space-finance-dc.jpg` | `worlds/space.html` |
| `assets/photos/space/umd-space-law-society.jpg` | `worlds/space.html` |
| `assets/photos/bitcamp/ama-1.jpg` | `worlds/systems.html` |
| `assets/photos/bitcamp/ama-2.jpg` | `worlds/systems.html` |
| `assets/photos/bitcamp/attendance-1.jpg` | `worlds/systems.html` |
| `assets/photos/bitcamp/award-1.jpg` | `worlds/systems.html` |
| `assets/photos/bitcamp/award-2.jpg` | `worlds/systems.html` |
| `assets/photos/shell/' + id + '-' + k + '.jpg` | `worlds/systems.html` |
| `assets/photos/shell/' + id + '.jpg` | `worlds/systems.html` |
| `assets/photos/systems/launch-1.jpg` | `worlds/systems.html` |
| `assets/photos/systems/launch-2.jpg` | `worlds/systems.html` |
| `assets/photos/systems/launch-3.jpg` | `worlds/systems.html` |
| `assets/photos/systems/launch-4.jpg` | `worlds/systems.html` |
| `assets/photos/systems/launch-5.jpg` | `worlds/systems.html` |
| `assets/photos/technica/year-01.jpg` | `worlds/systems.html` |
| `assets/photos/technica/year-02.jpg` | `worlds/systems.html` |
| `assets/photos/technica/year-03.jpg` | `worlds/systems.html` |
| `assets/photos/technica/year-04.jpg` | `worlds/systems.html` |
| `assets/photos/technica/year-05.jpg` | `worlds/systems.html` |
| `assets/photos/technica/year-06.jpg` | `worlds/systems.html` |
| `assets/photos/theater/' + s[0] + '` | `worlds/theater.html` |
| `assets/photos/theater/date-1.jpg` | `worlds/theater.html` |
| `assets/photos/theater/date-2.jpg` | `worlds/theater.html` |
| `assets/photos/theater/date-3.jpg` | `worlds/theater.html` |
| `assets/photos/theater/date-4.jpg` | `worlds/theater.html` |
| `assets/photos/' + m.open.slot + '` | `worlds/trails.html` |
| `assets/photos/art/painting-1.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/art/painting-2.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/art/painting-3.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/art/painting-4.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/art/painting-5.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/art/painting-6.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/art/painting-7.jpg` | `worlds/gallery.html` (titles, years, media: edit the `works` list near the bottom of the file) |
| `assets/photos/theater/pinocchio.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/high-school-actress.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/penn-arts-house.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/utv13.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/social-matchbox.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/shell-copyright-kanye.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/whiteboard-ladder.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/georgetown-negotiations.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/ga-thespian-conclave.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/theater/friend-show-1.jpg` | `worlds/theater.html` (captions: edit the `snaps` list) |
| `assets/photos/shell/01.jpg` through `18.jpg` | `worlds/systems.html` headshot wall. Extra photos per person: `01-a.jpg` to `01-d.jpg`. Names: edit the `people` list. |
| `assets/photos/trails/run-the-atl-finish.jpg`, `dc-landmark-celebration.jpg`, `golden-gate.jpg` | `worlds/trails.html` (open when a map is clicked) |

Also add `assets/og.png` (1200 x 630) as the preview image when the site is shared on social media.

## 2. Documents

Links marked `data-doc` stay hidden until their PDF exists, and a Library shelf appears once its first book does. Save PDFs in `assets/docs/`: `cv.pdf`, `story-1.pdf` to `story-3.pdf` (then rename the story titles in `worlds/writing.html`), `speech-high-school-graduation.pdf`, `speech-graduation-at-40.pdf`, `college-personal-statement.pdf`, `space-water-law.pdf` (or replace that link with the journal URL).

## 3. Links that need your confirmation

Each is marked in the HTML with a `data-todo` attribute, and in v1.0 anything marked `data-todo` is hidden. To publish one, put in the real address and delete `data-todo="…"`. Search the code for the name to find it.

| Marker | What to supply |
|---|---|
| `add-pdf-or-journal-url` | in worlds/space.html  |
| `amateur-radio-club-url` | in worlds/radio.html  |
| `atlanta-trailrunners-ig` | in worlds/trails.html  |
| `currents-profile` | in worlds/music.html  |
| `dare-to-dream-url` | in worlds/boards.html  |
| `discord-invite` | in worlds/systems.html  |
| `maryland-mesh-github` | in worlds/radio.html  |
| `maryland-mesh-url` | in worlds/radio.html  |
| `pivot-url` | in worlds/boards.html  |
| `pranav-shikarpur-flute-ig` | in worlds/trails.html  |
| `replace-with-article-urls` | in worlds/voices.html  |
| `replace-with-episode-url` | in worlds/voices.html  |
| `replace-with-ig-posts` | in worlds/voices.html  |
| `replace-with-show-url` | in worlds/voices.html  |
| `replace-with-video-urls` | in worlds/voices.html  |
| `snack-club-url` | in worlds/trails.html  |
| `soundcloud-profile` | in worlds/music.html  |
| `spotify-profile` | in worlds/music.html  |
| `tiktok-artists-list` | in worlds/music.html  |
| `umbc-meshnet-url` | in worlds/radio.html  |
| `youtube-playlists` | in worlds/music.html  |

Playlists: edit the `playlists` list in `worlds/music.html` (name, note, color, URL).

## 4. Copy to review

Descriptions were drafted from the brief and should be checked for accuracy before launch, especially: EAM (deliberately left as "brief forthcoming"), Nationbuilder.pro, Mosaic Zipper and ROLM, Proof Analysis and Market Economics series, the role titles on `worlds/career.html`, the Georgetown entry, the Kanye copyright lecture, PIVoT and Dare to Dream, and the reading list on `worlds/about.html`.

## 5. Status labels

Use `<span class="status established">`, `active`, `experiment`, or `forthcoming`. Moving a project between them is the single most important maintenance task: it keeps the site honest.

## 6. The trail run video (The Forest)

`assets/video/trail-run.mp4` (576 x 1024, about 3 MB, 10 seconds, with a crossfaded seamless loop and normalized audio) and its poster `trail-run-poster.jpg` play behind the content on `worlds/trails.html`. The picture and sound fade in as the visitor scrolls into the section; sound starts off and is enabled by the "Sound on" button, because browsers block unmuted autoplay. To swap the footage, re-encode with H.264/AAC, keep the same filenames, and keep it under about 5 MB. Visitors with reduced-motion settings get a still frame.

## 7. Playlists, songs, photo galleries and the star (added after launch)

- **Booth playlists** live in `assets/data/playlists.json`. Add, remove or reword any entry (id, name, tagline). Each day every face of the geodesic moves one playlist ahead through that list.
- **Playlist medicine** draws from `assets/data/tracks.json`, a list of `[title, artist, youtubeId]`. Add a song by adding a line. The page picks 15 at random each time.
- **Photo galleries** (Startup Shell now; Technica and Bitcamp next): put the photo in the gallery's folder and add `{"f": "name.jpg", "alt": "what is in it"}` to its `manifest.json`.
- **The gold star**: `JN.star("page.html", "What it opens")` at the bottom of a page's script block puts the star on that page.
