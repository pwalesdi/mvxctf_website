#!/usr/bin/env python3
"""Build the data block of cross-country-records.html from the CSVs in source/data/.

The page's <script> holds four generated lines: `const DATA = ...;`, `const M = ...;`,
`const T = ...;` and `const WP = ...;`. This script rebuilds them from the CSVs.

    python3 source/build_xc_records.py --check   compare with the page; exit 0 if identical, 1 if not
    python3 source/build_xc_records.py --write   replace the four lines in the page
    python3 source/build_xc_records.py           print the four lines

DATA.app (the Years at State strip) and M (the multiple-year qualifiers) come from the qualifiers file;
DATA.teams, DATA.ind, T and WP come from the results. A team time is the timer's own published total
where the published-totals file holds one, and otherwise the five times added and rounded up from the
timer's threshold (ROUND_UP_FROM; the timers file says who timed each meet and year).
Standard library only. Run it from anywhere. The inputs, the rules and the errors are
described in source/data/README.md. A data problem stops it with exit status 2 and a
message naming the file and line; it never fills in a missing value.
"""
import argparse
import collections
import csv
import difflib
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "source" / "data"
PAGE = ROOT / "cross-country-records.html"
STATE_CSV = DATA_DIR / "mv_cif_state_xc_individuals.csv"
WOODWARD_CSV = DATA_DIR / "mv_woodward_park_all_marks.csv"
TEAM_PLACES_CSV = DATA_DIR / "mv_cif_state_xc_team_places.csv"
QUALIFIERS_CSV = DATA_DIR / "mv_cif_state_xc_qualifiers.csv"
PUBLISHED_CSV = DATA_DIR / "mv_team_times_published.csv"
TIMERS_CSV = DATA_DIR / "mv_woodward_park_timers.csv"

# A computed team time rounds the five printed times up from X: a sum that is a whole second stays, and any
# other rounds up once its fraction reaches X. X is the timer's own, from how its published totals relate to
# its printed times across whole meets (source/data/README.md, "Team time"). The average follows the same rule.
ROUND_UP_FROM = {
    "Finished Results": Fraction(0),   # prints the tenths it holds and rounds their sum up (Clovis 2022 and 2026)
    "Record Timing": Fraction(3, 10),  # keeps finer times, prints each rounded up, rounds the finer sum up (State 2026)
}
# Timer not established: take the printed times as the timer's own, since only evidence like Record Timing's
# shows hidden digits, and round up as both known timers do.
DEFAULT_TIMER = "Finished Results"

STATE_MEET = "CIF State"            # meet_short of the CIF State rows in the Woodward Park file
DIVISIONS = {"Division I": 1, "Division II": 2, "Division III": 3, "Division IV": 4, "Division V": 5}
DIVISION_NAMES = {v: k for k, v in DIVISIONS.items()}
TOTAL = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})")  # a published team total, h:mm:ss or m:ss
COMPUTED = "(div place computed)"   # in the State file's `source`: the place is calculated, shown with *
SUB_20 = 1200.0                     # DATA.ind holds the State runs faster than 20:00
TEAM_MIN = 5                        # five finishers in one race make a team score; five qualifiers, a team trip
GENDERS = ("Boys", "Girls")
INDENT = {"DATA": "", "M": "  ", "T": "  ", "WP": "  "}  # each line's indentation in the page
LINE = re.compile(r"^(\s*)const (DATA|M|T|WP) = (.*);$")


class DataError(Exception):
    pass


def read_csv(path, columns):
    """Rows of a CSV as (line number, dict), after checking the columns are there."""
    if not path.exists():
        raise DataError(f"{path.relative_to(ROOT)} is missing")
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = [c for c in columns if c not in (reader.fieldnames or [])]
        if missing:
            raise DataError(f"{path.name}: missing column(s) {', '.join(missing)}")
        return [(n, row) for n, row in enumerate(reader, start=2)]


def whole(value, what, where):
    """A whole number written as "12" or "12.0" (the CSVs use both)."""
    try:
        f = float(value)
    except ValueError:
        raise DataError(f"{where}: {what} is {value!r}, not a number") from None
    if not f.is_integer():
        raise DataError(f"{where}: {what} is {value!r}, not a whole number")
    return int(f)


def seconds(value, where):
    try:
        return float(value)
    except ValueError:
        raise DataError(f"{where}: time_seconds is {value!r}, not a number") from None


def gender(value, where):
    if value not in GENDERS:
        raise DataError(f"{where}: gender is {value!r}, expected Boys or Girls")
    return value


def boys_first(g):
    return g != "Boys"


def clock(total):
    """Whole seconds as h:mm:ss (an hour or more) or m:ss."""
    if total >= 3600:
        return f"{total // 3600}:{total % 3600 // 60:02d}:{total % 60:02d}"
    return f"{total // 60}:{total % 60:02d}"


def round_up_from(value, x):
    """Whole seconds from an exact value: as it is if it's whole, otherwise rounded up once its fraction
    reaches x, and down before that. With x = 0 that is plain rounding up."""
    n = math.floor(value)
    f = value - n
    return n if f == 0 else n + (1 if f >= x else 0)


def team_score(times, x, published=None):
    """The five fastest times (already in time order): the team total and the average, in whole seconds.

    The total is the timer's own published total when there is one (published = (seconds, where)), and
    otherwise the five times as printed, added and rounded up from x, the timer's threshold (ROUND_UP_FROM).
    The sum is exact (Fraction, not float): floating-point addition can land a hair above a whole second
    and round it up a second too far, which is what Finished Results' own totals do twice at Clovis 2026.
    The average is the total divided by five, rounded up from the same x.
    """
    printed = sum(Fraction(repr(t)) for t in times[:TEAM_MIN])
    if published is None:
        total = round_up_from(printed, x)
    else:
        total, where, _ = published
        # A timer's total comes from the same five runs, rounded up from the printed tenths (Finished
        # Results) or from finer times it doesn't print (Record Timing), so it's within a second of their
        # printed sum. Anything else is a typing error or a different five runners.
        if not printed - 1 < total <= printed + 1:
            raise DataError(f"{where}: published total {clock(total)} is more than a second from the five "
                            f"printed times, which add up to {float(printed):.2f} seconds")
    return total, clock(total), clock(round_up_from(Fraction(total, TEAM_MIN), x))


def timers(rows):
    """The timer of each Woodward Park meet and year whose timer is established, keyed by (year, meet_short)."""
    out = {}
    for n, t in rows:
        where = f"{TIMERS_CSV.name} line {n}"
        key = (whole(t["year"], "year", where), t["meet_short"])
        if t["timer"] not in ROUND_UP_FROM:
            raise DataError(f"{where}: timer {t['timer']!r} has no rounding rule; the generator knows "
                            f"{', '.join(ROUND_UP_FROM)} (add one to ROUND_UP_FROM only with evidence of how it rounds)")
        if not t["evidence"].strip():
            raise DataError(f"{where}: evidence is empty (how we know who timed it)")
        if key in out:
            raise DataError(f"{where}: a second timer for {key[1]} {key[0]}, after {out[key][1]}")
        out[key] = (t["timer"], where)
    return out


def published_totals(rows):
    """The timers' own team totals, keyed by (year, meet_short, race, gender), as (seconds, where)."""
    totals = {}
    for n, p in rows:
        where = f"{PUBLISHED_CSV.name} line {n}"
        key = (whole(p["year"], "year", where), p["meet_short"], p["race"], gender(p["gender"], where))
        m = TOTAL.fullmatch(p["total"].strip())
        if not m:
            raise DataError(f"{where}: total is {p['total']!r}, not h:mm:ss or m:ss")
        if not p["source"].strip():
            raise DataError(f"{where}: source is empty (where the published total is printed)")
        if key in totals:
            raise DataError(f"{where}: a second total for {key[0]} {key[1]} {key[2]} {key[3]}, after {totals[key][1]}")
        h, mi, s = m.groups()
        totals[key] = ((int(h or 0) * 60 + int(mi)) * 60 + int(s), where, p["timer"])
    return totals


def state_runs(state_rows, wood_rows):
    """Every CIF State run, built from the Woodward Park file's State row, paired with its State-file row.

    The page shows the Woodward Park row's name, grade, time, race and place. The State file adds
    `source`, which marks a calculated place. Each run must be in both files, and the two must agree.
    """
    pool = collections.defaultdict(list)
    for n, w in wood_rows:
        if w["meet_short"] == STATE_MEET:
            where = f"{WOODWARD_CSV.name} line {n}"
            key = (gender(w["gender"], where), whole(w["year"], "year", where), seconds(w["time_seconds"], where))
            pool[key].append((n, w))
    used, runs, problems = set(), [], []
    for n, s in state_rows:
        where = f"{STATE_CSV.name} line {n}"
        g, y = gender(s["gender"], where), whole(s["year"], "year", where)
        grade = whole(s["grade"], "grade", where) if s["grade"].strip() else None
        cands = [c for c in pool[(g, y, seconds(s["time_seconds"], where))] if c[0] not in used]
        if len(cands) > 1:
            cands = [c for c in cands if c[1]["grade"].strip() and grade is not None
                     and whole(c[1]["grade"], "grade", f"{WOODWARD_CSV.name} line {c[0]}") == grade] or cands
        if len(cands) > 1:
            cands = [c for c in cands if c[1]["name"] == s["name"]]
        if len(cands) != 1:
            raise DataError(f"{where}: {s['year']} {g} {s['time']} has {'no' if not cands else 'more than one'} "
                            f"matching CIF State row in {WOODWARD_CSV.name} (paired by gender, year and time)")
        wn, w = cands[0]
        used.add(wn)
        wwhere = f"{WOODWARD_CSV.name} line {wn}"
        if w["race"] not in DIVISIONS:
            raise DataError(f"{wwhere}: race {w['race']!r} isn't a CIF State division ({', '.join(DIVISIONS)})")
        if not w["place"].strip():
            raise DataError(f"{wwhere}: place is empty")
        run = {
            "g": g, "y": y, "n": w["name"],
            "gr": whole(w["grade"], "grade", wwhere) if w["grade"].strip() else None,
            "t": w["time"], "ts": seconds(w["time_seconds"], wwhere),
            "div": DIVISIONS[w["race"]], "pl": whole(w["place"], "place", wwhere),
            "calc": COMPUTED in s["source"], "where": wwhere,
        }
        if s["time"] != w["time"]:
            problems.append(f"{where} and {wwhere}: time {s['time']!r} vs {w['time']!r}")
        if grade is not None and run["gr"] is not None and grade != run["gr"]:
            problems.append(f"{where} and {wwhere}: grade {grade} vs {run['gr']}")
        if s["division"].strip() and whole(s["division"], "division", where) != run["div"]:
            problems.append(f"{where} and {wwhere}: division {s['division']} vs race {w['race']!r}")
        if s["place_div"].strip() and whole(s["place_div"], "place_div", where) != run["pl"]:
            problems.append(f"{where} and {wwhere}: place {s['place_div']} vs {w['place']}")
        runs.append(run)
    if problems:
        raise DataError("the State and Woodward Park files disagree:\n  " + "\n  ".join(problems))
    extra = [n for rows in pool.values() for n, _ in rows if n not in used]
    if extra:
        raise DataError(f"{WOODWARD_CSV.name} line(s) {', '.join(map(str, sorted(extra)))}: CIF State row(s) "
                        f"with no matching row in {STATE_CSV.name}")
    # Boys first, then year, then time. Equal times in one year keep the State file's order.
    runs.sort(key=lambda r: (boys_first(r["g"]), r["y"], r["ts"]))
    return runs


def qualifiers(qual_rows, runs):
    """Every CIF State qualifier, one row per athlete per year, checked against the runs.

    Qualifying is settled at the section meet, a week before State, so a year can have qualifiers and no
    runs yet. The other way round is an error: every State run must be by someone recorded as qualifying
    that year, with the same name and gender, and the same grade where both give one.
    """
    quals, seen = [], {}
    for n, q in qual_rows:
        where = f"{QUALIFIERS_CSV.name} line {n}"
        g, y = gender(q["gender"], where), whole(q["year"], "year", where)
        if not q["name"].strip():
            raise DataError(f"{where}: name is empty")
        key = (y, g, q["name"])
        if key in seen:
            raise DataError(f"{where}: {q['name']} ({g}) is already a {y} qualifier, on line {seen[key]}")
        seen[key] = n
        quals.append({"y": y, "g": g, "n": q["name"],
                      "gr": whole(q["grade"], "grade", where) if q["grade"].strip() else None, "where": where})
    if not quals:
        raise DataError(f"{QUALIFIERS_CSV.name} has no rows")
    by_key = {(q["y"], q["g"], q["n"]): q for q in quals}
    for r in runs:
        q = by_key.get((r["y"], r["g"], r["n"]))
        if q is None:
            raise DataError(f"{r['where']}: {r['n']} ran at State in {r['y']} ({r['g']}) but isn't a {r['y']} "
                            f"qualifier in {QUALIFIERS_CSV.name}")
        if q["gr"] is not None and r["gr"] is not None and q["gr"] != r["gr"]:
            raise DataError(f"{q['where']} and {r['where']}: {r['n']}'s {r['y']} grade {q['gr']} vs {r['gr']}")
    return quals


def build(state_rows, wood_rows, place_rows, qual_rows, pub_rows, timer_rows):
    runs = state_runs(state_rows, wood_rows)
    quals = qualifiers(qual_rows, runs)
    published, pub_used = published_totals(pub_rows), set()
    timer_of = timers(timer_rows)

    def x_for(y, meet):
        """The rounding threshold for a meet and year: its timer's, or the default's where it isn't known."""
        known = timer_of.get((y, meet))
        return ROUND_UP_FROM[known[0] if known else DEFAULT_TIMER]

    # A published total names its timer; the timers file must say the same for that meet and year.
    for (y, meet, race, g), (_, where, timer) in published.items():
        known = timer_of.get((y, meet))
        if known is None:
            raise DataError(f"{where}: {meet} {y} has no row in {TIMERS_CSV.name}; add its timer, {timer!r}, there")
        if known[0] != timer:
            raise DataError(f"{where}: timer {timer!r}, but {known[1]} gives {known[0]!r} for {meet} {y}")

    # DATA.ind: every State run under 20:00.
    ind = []
    for r in runs:
        if r["ts"] < SUB_20:
            if r["gr"] is None:
                raise DataError(f"{r['where']}: {r['n']}'s {r['y']} State run has no grade (needed for the times list)")
            ind.append({"g": r["g"], "y": r["y"], "n": r["n"], "gr": r["gr"], "t": r["t"], "ts": r["ts"],
                        "div": r["div"], "pl": r["pl"], "calc": r["calc"]})

    # DATA.teams: five or more Mustangs in one division race at one State meet. A runner in a
    # different division's race that year is an individual, not part of the team. `top` is the five
    # scorers and `more` every other Mustang in that race, both in finish order: the page lists them all.
    places = {}
    for n, p in place_rows:
        where = f"{TEAM_PLACES_CSV.name} line {n}"
        key = (gender(p["gender"], where), whole(p["year"], "year", where), whole(p["division"], "division", where))
        if key in places:
            raise DataError(f"{where}: a second place for {key[1]} {key[0]} division {key[2]}")
        places[key] = (whole(p["place"], "place", where), n)
    groups = collections.OrderedDict()
    for r in runs:
        groups.setdefault((r["g"], r["y"], r["div"]), []).append(r)
    teams, matched = [], set()
    for (g, y, div), rows in groups.items():
        if len(rows) < TEAM_MIN:
            continue
        if any(t["g"] == g and t["y"] == y for t in teams):
            raise DataError(f"{y} {g}: teams in two division races at one State meet; the page allows one")
        if (g, y, div) not in places:
            raise DataError(f"{TEAM_PLACES_CSV.name}: no place for the {y} {g} team (division {div}, "
                            f"{len(rows)} runners)")
        matched.add((g, y, div))
        total, tt, avg = team_score([r["ts"] for r in rows], x_for(y, STATE_MEET),
                                    published.get((y, STATE_MEET, DIVISION_NAMES[div], g)))
        teams.append({"g": g, "y": y, "div": div, "place": places[(g, y, div)][0],
                      "calc": any(r["calc"] for r in rows), "tt": tt, "ts": total, "avg": avg,
                      "top": [r["n"] for r in rows[:TEAM_MIN]], "more": [r["n"] for r in rows[TEAM_MIN:]]})
    for key in places:
        if key not in matched:
            raise DataError(f"{TEAM_PLACES_CSV.name} line {places[key][1]}: no {key[1]} {key[0]} team in "
                            f"division {key[2]} (fewer than {TEAM_MIN} runners in that race)")
    teams.sort(key=lambda t: (boys_first(t["g"]), t["y"]))

    # DATA.app: from the qualifiers, not the results. One entry per gender per year, first to last
    # qualifying year in the data. Five or more qualifiers of one gender in a year is a team trip.
    # Where that year has results too, the results must show the same thing.
    first, last = min(q["y"] for q in quals), max(q["y"] for q in quals)
    count = collections.Counter((q["g"], q["y"]) for q in quals)
    team_years = {(t["g"], t["y"]) for t in teams}
    run_years = {(r["g"], r["y"]) for r in runs}
    for (g, y), c in count.items():
        if (g, y) in run_years and (c >= TEAM_MIN) != ((g, y) in team_years):
            raise DataError(f"{y} {g}: {c} qualifier(s) in {QUALIFIERS_CSV.name}, but the State results "
                            f"{'show no' if c >= TEAM_MIN else 'show a'} team")
    app = {f"{g}{y}": "team" if count[(g, y)] >= TEAM_MIN else "ind" if count[(g, y)] else ""
           for g in ("Girls", "Boys") for y in range(first, last + 1)}

    # M: from the qualifiers. Athletes who qualified in two or more seasons. Active: still in school
    # the season after the latest qualifying year in the data.
    athletes = collections.OrderedDict()
    for q in quals:
        athletes.setdefault((q["n"], q["g"]), []).append(q)
    multi = []
    for (name, g), rows in athletes.items():
        years = sorted({q["y"] for q in rows})
        if len(years) < 2:
            continue
        latest = max(rows, key=lambda q: q["y"])
        if latest["gr"] is None:
            raise DataError(f"{latest['where']}: can't work out whether {name} is active: their last qualifying "
                            f"year, {latest['y']}, has no grade")
        multi.append({"n": name, "g": g, "ys": years, "active": latest["gr"] + (last + 1 - latest["y"]) <= 12})
    multi.sort(key=lambda m: (-len(m["ys"]), m["ys"][0], m["n"]))

    # T: every Woodward Park race with five or more Mustangs (State included).
    races = collections.OrderedDict()
    for n, w in wood_rows:
        where = f"{WOODWARD_CSV.name} line {n}"
        races.setdefault((whole(w["year"], "year", where), w["meet_short"], w["race"],
                          gender(w["gender"], where)), []).append((seconds(w["time_seconds"], where), w))
    team_times = []
    for (y, meet, race, g), rows in races.items():
        if len(rows) < TEAM_MIN:
            continue
        rows = sorted(rows, key=lambda x: x[0])
        pub_used.add((y, meet, race, g))
        total, tt, avg = team_score([ts for ts, _ in rows], x_for(y, meet), published.get((y, meet, race, g)))
        team_times.append({"y": y, "m": meet, "race": race, "g": g, "tt": tt, "ts": total, "avg": avg,
                           "n": len(rows), "top": [w["name"] for _, w in rows[:TEAM_MIN]]})
    team_times.sort(key=lambda t: (t["ts"], t["y"]))
    for key, (_, where, _timer) in published.items():
        if key not in pub_used:
            raise DataError(f"{where}: no Woodward Park race with {TEAM_MIN} or more Mustangs for "
                            f"{key[0]} {key[1]} {key[2]} {key[3]} (year, meet_short, race and gender must match "
                            f"{WOODWARD_CSV.name} exactly)")

    # WP: every Woodward Park mark. Boys first, then time; equal times keep the file's row order.
    marks = []
    for n, w in wood_rows:
        where = f"{WOODWARD_CSV.name} line {n}"
        if not w["place"].strip():
            raise DataError(f"{where}: place is empty")
        marks.append({"g": gender(w["gender"], where), "y": whole(w["year"], "year", where), "n": w["name"],
                      "gr": whole(w["grade"], "grade", where) if w["grade"].strip() else None,
                      "t": w["time"], "ts": seconds(w["time_seconds"], where), "m": w["meet_short"],
                      "race": w["race"], "pl": whole(w["place"], "place", where)})
    marks.sort(key=lambda m: (boys_first(m["g"]), m["ts"]))

    return {"DATA": {"teams": teams, "ind": ind, "app": app}, "M": multi, "T": team_times, "WP": marks}


def generate():
    state = read_csv(STATE_CSV, ["year", "gender", "division", "place_div", "grade", "time", "time_seconds",
                                 "name", "source"])
    wood = read_csv(WOODWARD_CSV, ["year", "meet_short", "race", "gender", "name", "grade", "time",
                                   "time_seconds", "place"])
    places = read_csv(TEAM_PLACES_CSV, ["year", "gender", "division", "place"])
    quals = read_csv(QUALIFIERS_CSV, ["year", "gender", "name", "grade"])
    pub = read_csv(PUBLISHED_CSV, ["year", "meet_short", "race", "gender", "total", "timer", "source"])
    tim = read_csv(TIMERS_CSV, ["meet_short", "year", "timer", "evidence"])
    data = build(state, wood, places, quals, pub, tim)
    return {k: f"{INDENT[k]}const {k} = {json.dumps(v)};" for k, v in data.items()}


def page_lines():
    text = PAGE.read_text(encoding="utf-8")
    lines = text.split("\n")
    where = {}
    for i, line in enumerate(lines):
        m = LINE.match(line)
        if m:
            if m.group(2) in where:
                raise DataError(f"{PAGE.name}: two `const {m.group(2)} =` lines ({where[m.group(2)] + 1} and {i + 1})")
            where[m.group(2)] = i
    missing = [k for k in INDENT if k not in where]
    if missing:
        raise DataError(f"{PAGE.name}: no `const {missing[0]} = ...;` line to compare or replace")
    return lines, where


def pretty(line):
    """One array per record, for a readable diff when a line differs."""
    m = LINE.match(line)
    try:
        return json.dumps(json.loads(m.group(3)), indent=1).split("\n")
    except (AttributeError, ValueError):
        return [line]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the data block of cross-country-records.html from source/data/.")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare with the page; exit 1 if anything differs")
    mode.add_argument("--write", action="store_true", help="replace the four lines in the page")
    args = ap.parse_args(argv)
    try:
        new = generate()
        if not (args.check or args.write):
            print("\n".join(new[k] for k in INDENT))
            return 0
        lines, where = page_lines()
    except DataError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    changed = [k for k in INDENT if lines[where[k]] != new[k]]
    if args.check:
        if not changed:
            print(f"OK: {PAGE.name} matches the CSVs (DATA, M, T and WP are identical).")
            return 0
        for k in changed:
            old, cur = pretty(lines[where[k]]), pretty(new[k])
            if old == cur:
                print(f"{k} (line {where[k] + 1}): same values, different formatting")
            else:
                sys.stdout.writelines(line + "\n" for line in difflib.unified_diff(
                    old, cur, f"{k} in {PAGE.name} (line {where[k] + 1})", f"{k} from the CSVs", lineterm=""))
        print(f"DIFFERENT: {', '.join(changed)} in {PAGE.name} don't match the CSVs.")
        return 1
    if not changed:
        print(f"{PAGE.name} is already up to date.")
        return 0
    for k in changed:
        lines[where[k]] = new[k]
    PAGE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Rewrote {', '.join(changed)} in {PAGE.name}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
