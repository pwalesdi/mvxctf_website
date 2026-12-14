# CLAUDE.md

Working rules for this repo. The long detail (columns, checklists, file lists) is in `README.md`; read the relevant section there before changing anything it covers.

## Status

The site is **live at montevistaxc.com** (GitHub Pages, served from `main`). A push to `main` is on the public web in about a minute. There is no staging, so test locally first: `python3 -m http.server` from the repo root, then load the pages you touched and check for 404s and console errors. Never delete or edit `CNAME`.

**Dated cleanups are pending**: README, "Dated cleanups", near the top. Check its dates at the start of each session.

## Git

- **Never `git add` a directory** (`git add .`, `git add assets/img`, `git commit -a`). Stage files by name. Working files pass through `assets/img/` (crops, phone originals) and have been published by accident this way; they stay in git history.
- Commit only what the task asked for. Leave the owner's untracked files alone.

## Structure

- The header and footer are **duplicated across all 26 pages** (15 in the repo root, 6 under `team/`, 4 under `meets/`, and `state-champions/index.html`) and change together, in one commit. They are byte-identical except for the current-page markers (`aria-current`, `is-current`). Check with `grep -c 'class="nav"' *.html team/index.html team/*/index.html meets/*.html state-champions/index.html` (every page reports 1; the eleven redirect stubs report 0).
- Coach pages live at `team/<first>-<last>/index.html` (lowercase, hyphenated; `/team/patrick-wales-dinan/`), and the coaches index at `team/index.html`. The old `coaches.html` and `coach-*.html` in the root are redirect stubs for addresses already shared, and so are `records.html`, `xc.html`, `trackfield.html`, `varsity-letter-winners.html`, `coaches-bios.html` and `coaches-emails.html`, for old Wix addresses (README, "Old addresses"): leave them, keep them out of the sitemap, and don't give them the header and footer.
- A meet page we write (`meets/*.html`, and the Haystack page in the root) is titled for the meet and year, never for the race schedule that was its first contents: "EBAL Cross Country Championships 2026" in the `<title>`, `og:title` and `<h1>`, with the schedule as a "Race schedule" section under it (README, "Results archive"). New ones are named for the meet too, with no "race-schedule": `meets/2026-xc-11-21-ncs-championships.html`. The EBAL and Haystack files keep their names, since those addresses are shared.
- **A meet page's links go right under its heading, above the facts**: results, live results, photos and video, in one `.panel meet-links` holding a `.linklist`, with an `aria-label` and no heading. One row per link, to the thing itself; `.t` says what it is, `.m` where it goes ("PDF", "YouTube", the photographer's name). No panel until there's something from the meet to link, and no lower Results section. The meet's official information page stays at the foot, under "Meet information". Outbound links are plain: same tab, no `target` or `rel`, no external marker (README, "Results archive").
- `assets/css/site.css` is the only stylesheet. No inline `style=""`; add a class there.
- `assets/js/csv.js` is the only CSV parser. Never write a second one. Data pages load it first.

## Paths

- **Site pages use root-absolute paths**: `/assets/css/site.css`, `/schedule.html`, `/team/`, and the scripts' data files (`/assets/data/...`). Pages sit at different depths, and this keeps the header and footer identical at every one. No `pwalesdi.github.io` URLs.
- **Archived documents keep their captured relative paths and are never edited.** Nothing under `archive/` changes.
- Paths inside the data files stay relative (`archive/results/...`, `results-archive.html#...`): they're rendered on root-level pages, and `archive.js` accepts only relative paths.
- Full `https://montevistaxc.com/...` addresses only where the spec requires them: canonical links, Open Graph tags, JSON-LD, `sitemap.xml` and `robots.txt`.

## Data

Athlete names in the data files are intentional as they stand. Do not normalize, reconcile or flag name variations, and never add a note, comment or commit message about them.

## Wording

Woodward Park and CIF State times are "fastest in school history", never "school record". The Records pages are the actual record board, and this rule doesn't apply there.

Divisions take Arabic numerals: "Division 2", never "Division II" (Patrick's preference), in all our own wording: page copy, captions, alt text, descriptions, the README. Where a table abbreviates (the records page's place cells), "D2". A meet page's race table is our transcription of the meet's schedule, not a quotation, so it follows the rule too. Quotations keep their own form: a video's title, another meet's race names (Clovis's "Division 2 (Large) Varsity", Woodbridge's "Div I"), another association's classification (TSSAA's "Division I Class AA"), and everything under `archive/`. Stored data values keep their own form, and the page decides what to show. `ncs-championships.csv`'s `division` stays "Division II" in the file and `ncs.js` renders it "Division 2": the NCS table is our own categorization of the program's history. **The records page's Race column keeps "Division II" on purpose**: it prints each timer's race name exactly as published, beside names like "Varsity- Extra Large Blue", so its State rows are quotations, and converting only those would make the column half-verbatim. On that page "Division 2" and "Division II" sit side by side by design, not by oversight. The `race` column in `source/data/`, which `build_xc_records.py` matches, stays as it is.

**The head coach's bio is kept current** (`team/patrick-wales-dinan/index.html`). A major accomplishment goes in when it happens, in the bio's existing style, without waiting to be asked or for the season to end. The bar:

- **In**: team titles at league, section or state level; a team qualifying for the state meet; an individual qualifying for a state or national championship; an individual top-ten finish at the CIF State meet; school records, team or individual.
- **Out**: invitational wins and regular-season results; personal bests that aren't school records; anything not yet run.

A school record is a mark on the Records pages. A Woodward Park or CIF State time that's "fastest in school history" (above) isn't one, so it doesn't qualify on its own.

The bar is a floor, not a ceiling: what's In always goes in without being asked, and what's Out doesn't go in on its own. It forbids nothing else, so never strip a line from the bio for falling outside it. The README's "Post-season checklist" is a separate seasonal review that also rechecks the bio's running totals, and the Clovis marks belong in it.

## Schedule

- One file per season, `assets/data/schedule-<id>.csv`, indexed by `assets/data/seasons.csv`. The current season is `CURRENT_SEASON` in `assets/js/schedule.js`; only its file changes, and past seasons are frozen.
- **A meet whose date is in the future never shows a results link.** `schedule.js` enforces this: a Results link renders only for a meet dated today or earlier, whatever the file says. Still leave the cell blank until the meet happens.
- Results links only in past seasons: no Google Docs or Drive links, itineraries, race assignments or tickets. The rule exists to drop third-party and temporary material. **A meet page we write ourselves is the exception** (`meets/*.html`, and the Haystack page in the root): it's permanent and on our domain, so its link stays when the season freezes. Its label follows the meet's date, set by `extraLink()` in `schedule.js`: "Race schedule" until the meet is over, "Meet page" from the next day. Never relabel it by hand. **A race video stays too**: it's a record of the race, like the results, not material for the day (Clovis 2026). Captured meet documents in `archive/meets/` still come off. A meet page goes in `sitemap.xml` once it carries results, not before.
- The "New" flag (`update_note` + `update_date`, current season only) shows for `UPDATE_DAYS` (7) from `update_date`, or until the row's own meet is over if that's later (Pacific date, meet day included, through `end_date` for a multi-day meet; an undated meet gets the 7 days only), then drops off by itself. Set `update_date` to the day the change is posted, never a future date. The home page shows the latest active one among upcoming meets, linking to the row's `extra_url`, through the same `activeUpdate()` in `schedule.js`: one rule, one place.

## Photos

- `assets/img/`: at most 1600px on the long edge, JPEG about quality 82. Home page hero photos (`assets/data/hero.csv`) are the exception: full-bleed, so at least 1920px wide, cut from the full-resolution original as `hero-<in-page name>.jpg` when the in-page copy is smaller, with 4:5 phone crops as `hero-phone-<name>-<width>.jpg` (README, "Home page"). A hero subject's face must sit in the upper half of the frame, clear of the bottom text band. The default hero and a page's link-preview photo show a current athlete, sharp. Another school's athlete may appear in the frame, as in any race photo, but never with equal billing: the test is billing, not presence (README, "Home page"). Coach card portraits go in `assets/img/coaches/`: 4:5, at least 600px wide, **never enlarged**. Photos used inside a bio go in `assets/img/` with dated names.
- **All metadata stripped, losslessly** (no re-encode): no Exif, XMP or IPTC. `sips` alone keeps GPS and adds Exif. Check the rotation flag before stripping, or the photo turns sideways. Never commit HEIC.
- Photographer credits live in `assets/data/photo-credits.csv`; `photos.js` renders them wherever the file appears. Lindsay Baloun's photos must always be credited.

## Archive

- Published results are in `archive/results/<season>/`, indexed by `assets/data/results-archive.csv` and shown on `results-archive.html`. Every path is relative.
- **Before the meet goes in `archive/meets/<season>/`, after the meet goes in `archive/results/<season>/`.** Race schedules and heat sheets are meet documents, never results. Same naming (dated, lowercase, hyphenated); strip metadata naming a person or a local path; keep the untouched original in `~/Developer/mvxctf_archive/meets/<season>/`.
- `~/Developer/mvxctf_archive/` (outside the repo) holds the untouched originals and manifests. Never modify or delete originals there; repo copies are derivatives.
- Don't alter archived documents to tidy them (blank pages, ads and timing-company notes stay). Never publish the alumni-run spreadsheets.

## Working style

- Report judgment calls rather than deciding silently: what you chose, and why.
- If an instruction contradicts what is actually on disk (a folder said to be empty isn't, a file is in a different format, a link that should exist doesn't), stop and say so before acting. That has caught real mistakes here.
- Say plainly when something didn't work or wasn't done.
