# Cross Country Records source data

Four lines in the `<script>` of `cross-country-records.html` hold the page's data: `const DATA = …;`, `const M = …;`, `const T = …;` and `const WP = …;`. They are generated from the CSVs in this folder by `source/build_xc_records.py`. Don't hand-edit those four lines: change the CSVs and regenerate. The rest of the page (the headline numbers, the footnotes, the table code) is ordinary hand-written HTML and JavaScript.

| File | What it holds |
| --- | --- |
| `mv_cif_state_xc_individuals.csv` | Every Monte Vista individual run at CIF State, 1987–2026, with `source`: where each result came from |
| `mv_woodward_park_all_marks.csv` | Every Monte Vista 5K mark at Woodward Park (CIF State, Clovis, Rough Rider, NXR), the State runs included |
| `mv_cif_state_xc_team_places.csv` | Monte Vista's team place at each CIF State meet where it scored as a team (`year, gender, division, place`) |
| `mv_team_times_published.csv` | A timing company's own published team total for a Monte Vista team at Woodward Park, where we hold the results that print it (`year, meet_short, race, gender, total, timer, source`; `source` is the archived results file). The generator uses it in place of the computed total. Five rows since November 29, 2026: Clovis 2022 boys, Clovis 2026 girls and boys, State 2026 girls and boys |
| `mv_woodward_park_timers.csv` | Who timed a Woodward Park meet in a given year, where that's established (`meet_short, year, timer, evidence`). The timer sets how a computed team time rounds (see "Team time" below); a meet and year not listed take the default. Since November 29, 2026: CIF State 2015–2019, 2021 and 2026 (Record Timing), Clovis 2022 and 2024–2026 (Finished Results) |
| `mv_cif_state_xc_qualifiers.csv` | Every Monte Vista CIF State qualifier, one row per athlete per year (`year, gender, name, grade`). The Years at State strip and the multiple-year qualifiers come from this file, not from the results. Through 2025 it is exactly the athletes who ran at State (it was generated from the Woodward Park file's State rows, and the page didn't change); 2026's fourteen, who qualified at NCS, all ran at State too (seven girls, seven boys) |

These are public race results. GitHub Pages serves this folder, so they are publicly downloadable.

## Running the generator

From the repo root, with Python 3 (standard library only; nothing to install):

    python3 source/build_xc_records.py --check   # do the page's four lines match the CSVs?
    python3 source/build_xc_records.py --write   # rewrite the four lines in cross-country-records.html
    python3 source/build_xc_records.py           # print the four lines

`--check` says OK and exits 0 when the page matches, or prints a record-by-record diff and exits 1. `--write` changes only those four lines. After any change to these CSVs, run `--write`, then `--check`, then look at the page locally (see the top of the main README).

A data problem stops the generator with exit status 2 and a message naming the file and line. It never fills in a missing value. It stops when:

- a CIF State run is in one of the first two files but not the other, or the two disagree on its time, grade, division or place;
- a State row's `race` isn't "Division I" to "Division V", or a mark has no place;
- a State team has no row in the team places file, or a team places row matches no team;
- a grade it needs is missing: for a State run under 20:00, or for the last qualifying year of an athlete in the multiple-year list (the "Active" rule below needs it);
- a State run is by someone with no qualifier row for that year (same name and gender), or the two rows give different grades;
- an athlete is in the qualifiers file twice for one year;
- a year that has results disagrees with its qualifiers about a team: five or more qualifiers but no team in the results, or a team in the results with fewer than five qualifiers;
- a published total isn't `h:mm:ss` or `m:ss`, has no `source`, is listed twice, matches no Woodward Park race with five or more Mustangs (year, `meet_short`, `race` and gender must match the Woodward Park file exactly), or is more than a second from the five printed times (a typing error, or a different five runners);
- a published total's meet and year have no row in the timers file, or a row naming a different timer;
- a timers row names a timer the generator has no rounding rule for (add one to `ROUND_UP_FROM` only with evidence of how that timer rounds, as above), has no evidence, or repeats a meet and year.

## Adding a season

- **A CIF State run goes in both of the first two files.** In the individuals file, one row with its `source`. In the Woodward Park file, one row with `meet_short` "CIF State" and `race` "Division I", "Division II" and so on. The generator pairs the two rows by gender, year and time (then grade).
- **Qualifiers go in when qualifying is settled, at the NCS meet, a week before State**: one row per athlete in `mv_cif_state_xc_qualifiers.csv`, with the name spelled exactly as the results rows will spell it, and the grade. That alone updates the Years at State strip and the multiple-year qualifiers. The results go in after State, and every State run must match a qualifier row. Someone who qualified but didn't run keeps their row: they qualified.
- **Everything the page shows about a State run comes from the Woodward Park row**: name, grade, time, division (from `race`) and place. The individuals file adds `source`: when it contains "(div place computed)", the place was calculated from finish times rather than published, and the page marks it with an asterisk.
- **A State team needs a row in `mv_cif_state_xc_team_places.csv`.** The team place isn't in the other two files.
- **Clovis, Rough Rider and NXR marks go only in the Woodward Park file.**
- **A team total the timer published goes in `mv_team_times_published.csv`** once the meet's results are archived: one row per Monte Vista team with five or more finishers, the total exactly as the results' team scores print it, and the archived file as `source`. It pins that row's team time; without it the generator computes one (see "Team time" below).
- **A meet's timer goes in `mv_woodward_park_timers.csv`** once it's established, with how we know (the results file names it, or its layout and its totals' rounding are the timer's): one row per meet and year. It decides how that meet's computed team times round. Every published total's meet and year must have a row.
- **Add new rows at the end of the Woodward Park file.** See the next section.

## The row order of mv_woodward_park_all_marks.csv is load-bearing

Don't re-sort this file. The page lists marks fastest first, and marks with the same time (69 rows in 32 ties today) appear in the same order as their rows in this file. The generator sorts by gender and time only and keeps the file's order for ties; no other column reproduces the order the page has now. Re-sorting the file by year, meet or name silently changes the order of tied marks on the page (sorting it by year moves 24 of them) even though no value changes. `--check` reports it if it happens. Add new rows at the end.

Row order in the individuals file would matter the same way only for two runs in the same year by the same gender with identical times. There are none.

## The rules

What the generator does, in full, so that its output matches the page exactly:

- **State runs under 20:00** (`DATA.ind`): every State run faster than 1200 seconds, boys first, then year, then time.
- **Team or individuals only**: five or more Mustangs in the same division race at one State meet are a team. A runner in a different division's race that year counts as an individual (2015: seven boys in Division I and one in Division III).
- **Team runners** (`DATA.teams`): `top` is the five scorers and `more` every other Mustang in that division race, both in finish order. The page lists them all under "Runners": the five scorers in ink, then a dot and the rest. In 2026, 23 of the 27 State team rows list seven; four list six (girls 2017, 2018, 2023 and 2025), because our results data has six for those years and nothing here confirms that a seventh started: the qualifiers file can't, since through 2025 it was generated from these same results. **Leave those four at six.** Don't add a seventh runner to any of them unless a results file names her; a guess would put a name on the page that our data doesn't have.
- **Team time**: the timer's own total where `mv_team_times_published.csv` holds one. Otherwise the five fastest times as printed, added exactly (as fractions, not floating point), then **rounded up from the timer's threshold X**: a sum that is a whole second stays, and any other rounds up once its fraction reaches X and down before that. X is .0 for Finished Results (plain rounding up) and .3 for Record Timing (`ROUND_UP_FROM` in the generator). Who timed each meet and year is in `mv_woodward_park_timers.csv`; a meet and year not in it take Finished Results' .0 (see "Timer not established" below). The average is the total divided by five, rounded up from the same X. Since November 29, 2026; before that the total and the average were rounded to the nearest second, a half going to the even number. Never adjust a runner's time to make a total come out.
  - **Each timer's X comes from its own totals**, checked against every team at two whole meets (November 2026):
    - **Finished Results** (Clovis), X = .0: it adds the printed tenths and rounds up. That gives 397 of its 399 totals at Clovis 2026 exactly (both merge files, every race and every team, complete or not) and 31 of 31 at Clovis 2022. The other two 2026 totals are a second higher still, where the printed sum is a whole second (St Francis girls, 5870.0; Bellarmine boys, 4875.0): its floating-point addition lands a hair over the second. The generator adds exactly, so it doesn't copy that. Its averages round up from .0 too (399 of 399, from its total over its runners), as do its 5-man gaps (352 of 352). It holds nothing finer than the tenth.
    - **Record Timing** (CIF State), X = .3: it keeps finer times than it prints, prints each one rounded up to the tenth, and rounds the finer sum up. Only that fits all 244 teams at State 2026, and its Gap and pace columns show the finer times. So its total can sit up to half a second below what the printed sum gives: at State 2026 a sum ending .0 or .1 never went up, .2 about one time in four, .3 three in four, .4 and over always. Rounding up from .3 matches 231 of the 244; plain rounding up matches 183, and the old rule 177. Its app view rounds the printed sum up instead, which is why it showed the girls 1:32:31 (and an 18:31 average) where its results page, the official one, has 1:32:30.
    - **Timer not established** (State to 2014 and 2022 to 2025, Clovis before 2022 and in 2023, Rough Rider, NXR): Finished Results' .0. Only evidence like Record Timing's (a gap column a second short at carried tenths, paces that need finer times, totals that turn over at about a quarter second) shows a timer holding digits it doesn't print; without it, the printed times are taken as the timer's own and rounded up, as both known timers round. If such a timer did keep finer times, a row is at most a second high, and only where its sum or average ends .1 or .2: of the 36 team races on the default, that's two totals (Clovis 2017 girls, Rough Rider 2021 boys) and eight averages.
  - **The old rule matched neither timer**: 218 of 399 Finished Results totals and 177 of 244 Record Timing totals. It agreed with both State 2026 figures only because both printed sums ended .1 (girls 1:32:30.1, boys 1:22:52.1), where Record Timing almost never rounds up; Clovis 2026 girls, 1:32:12.1, is 1:32:13 by Finished Results' rule. Those figures are pinned now, as is every other total we hold.
- **Record Timing State rows, 2015–2021** (the page names Record Timing as its source for those years) aren't pinned, so each can still be a second off where its printed sum ends .2 or .3: **a second low at .2**, if Record Timing rounded that one up (about one time in four), and **a second high at .3**, if it rounded that one down (about one in four). That's girls 2015 (.2), 2018 (.3) and 2021 (.2), and boys 2021 (.2); at State 2026, 13 of the 244 teams fell that way. The boys' 2015, 2016 and 2019 totals (sums ending .4) went up a second on November 29, 2026, as Record Timing's own almost always do. Adding the timer's published total fixes a row for good, one at a time.
- **Years at State** (`DATA.app`), **from the qualifiers file**: every year from the first to the last qualifying year in the data. A gender's year is a team when it has five or more qualifiers, individuals only with one to four, and empty with none. In the data so far, individuals-only years have had at most two qualifiers and team years at least six. The page's strip takes its columns from these years, so a new season needs no edit to the page. A team cell is drawn gold, with a star, when that team's `place` in `mv_cif_state_xc_team_places.csv` is 1 (the page's script reads it from `DATA.teams`; the generator doesn't change).
- **Multiple-year qualifiers** (`M`), **from the qualifiers file**: athletes who qualified in two or more seasons, ordered by number of seasons, then first season, then name. **Active** means still in school next season: in grade 12 or below in the season after the latest qualifying year in the data.
- **Everything else comes from the results**: the team table and individual times (`DATA.teams`, `DATA.ind`), the Woodward Park team times (`T`) and marks (`WP`). So in the week between NCS and State the strip and the multiple-year list already include the new season, and the results tables don't yet. One exception: the numbers in the strip's individuals-only cells (see "Known limitation").
- **Woodward Park team times** (`T`): every Woodward Park race (year, meet, race and gender) with five or more Mustangs, State included, fastest first; equal times in year order. Its `top` is the five scorers only, **by decision**: that table's figure is the five-runner sum, so a sixth and seventh name would contradict the number beside them. The State team results list everyone (`more`, above) because that row is the team, with the scorers marked.
- **Woodward Park marks** (`WP`): every row of the Woodward Park file, boys first, then time, ties in file order. The page shows the fastest 100, and any tied with the 100th (see "Cut lists and ties").

## Cut lists and ties (the page's script, not the generator)

The generator emits every run; the page's script decides how many to show. Two lists are cut **by count**: **Top state finishes** (the 10 best division places) and the **Woodward Park top 100** (in every gender, meet and view combination). Both go through one helper, `cutAt(rows, n, same)` in the page's script, and the rule is the same for each:

- **A list cut by count never ends inside a tie.** If the last entry that fits is level with the next one (the same place for top finishes, the same time for the top 100), the list keeps going until the tie ends, so it can run past 10 or 100. In 2026 three athletes share 15th, the tenth-best place (Tristan Miller 2016, Kelli Wilson 2017, Alexandra Powell 2023), so Top state finishes lists 11. Until then the list was cut with `slice`, which showed two of the three and dropped Powell on the year tie-break.
- **Tied entries share a rank number** in every ranked table: individual times, Woodward Park marks and Woodward Park team times. A highlight by rank (the top 10 in the first two, the top 5 in team times) therefore can't split a tie either. Team times used to number ties one after the other, which put the boys' 2016 Clovis and 2021 State, both 1:21:54, at 5 and 6 and highlighted only one; they shared 5th from November 28, 2026. Since the timer rounding of November 29 they aren't level: 2021 State stays 1:21:54 (Record Timing, sum ending .2) and 2016 Clovis is 1:21:55 (sum ending .5, which the old rule sent to the even second), so 2021 State is 5th and 2016 Clovis 6th.

**The individual times are cut by time, not count**, for both genders, so their captions are true by construction and a tie can't straddle the cut: girls show every State run under 20:00, boys every run under 17:00 (`IND_UNDER` in the page's script; 73 girls' and 56 boys' runs in 2026). Until November 2026 the boys' list was the 50 fastest, under the same "Every performance under 17 minutes." caption: that hid one sub-17 run (Matthew Kim's 16:59.9 from 2016) from the day the cap went in, and six once the 2026 boys were in. Any new list the page cuts by count goes through `cutAt`.

## Known limitation: the individuals-only counts come from the results

The Years at State strip's cells come from the qualifiers file, but the number inside an individuals-only cell (how many qualified) doesn't. The page's own script counts it from the results: a block inside the Woodward Park ledger script in `cross-country-records.html` (the comment starts "Year strip: number of individual State qualifiers") counts the CIF State rows of `WP` for each gender and year and writes the number into each `#strip .cell.ind`. So in a year when only individuals qualify, the cell shows as individuals-only from NCS on, but its number appears only once the State results are in. It makes no difference in 2026, when both cells are teams, and none for past years, where the qualifiers are exactly the runners: the 21 individuals-only cells from 1987 to 2025 show the same numbers either way.

**What fixing it would involve:**

- In the generator, carry the count for each individuals-only cell in the generated data, from the qualifiers file: either a separate map (`DATA.n`, like `{"Boys2025": 2}`) or a count in `DATA.app`'s value. Either changes the shape of `DATA`.
- On the page, have the strip script write the number when it draws the cells (with the same "2025 Boys: 2 individuals" title and label), and delete the counting block from the ledger script. The generator change and the page change go in one commit.
- `--check` will then report `DATA` as different once, by design. Before writing, confirm that the 21 historical individuals-only cells show the same numbers as now, in the browser, and that team cells still show none.
