/* Monte Vista schedule, season by season.
   schedule.html: a Season selector over assets/data/seasons.csv; each season's
   meets come from assets/data/schedule-<season id>.csv. The page URL carries the
   season (schedule.html?season=2024-xc), so Back works and a season can be
   shared; no parameter means the current season.
   index.html: the "Next" row (#next-meet), from the current season, and under
   it the latest "New" update among upcoming meets (#next-update), if any.
   Needs assets/js/csv.js loaded first. */
(function () {
  "use strict";

  /* ===================================================================
     CURRENT SEASON — the one line to change each season.
     Its file is the only schedule that changes; past seasons are frozen.
     Also mark it "yes" in the current column of assets/data/seasons.csv.
     =================================================================== */
  var CURRENT_SEASON = "2027-track";

  /* The season the home page shows (hero photos and headline), shared with the
     hero as window.MVSeason = { id, sport: "xc" | "track", year, fromDate }.
     Normally it's CURRENT_SEASON's own sport and year, so the front page follows
     the schedule's switch. Backstop for a constant nobody updated: once today is
     more than STALE_AFTER_DAYS past the end of the season it names (November 30
     for cross country, July 31 for track), the front page goes by the date
     instead: August to November is cross country, December to July is track
     (named for the year it ends in), and the console says so. The schedule page
     itself always uses CURRENT_SEASON, since its file is the data that exists. */
  var STALE_AFTER_DAYS = 30; // a month's grace after a season ends, for the rollover
  window.MVSeason = frontPageSeason(CURRENT_SEASON, new Date());

  function frontPageSeason(id, now) {
    var mo = now.getMonth() + 1, y = now.getFullYear();
    var byDate = { id: id, sport: mo >= 8 && mo <= 11 ? "xc" : "track", year: mo === 12 ? y + 1 : y, fromDate: true };
    var m = /^(\d{4})-(xc|track)(-|$)/.exec(id); // "2026-xc", "2027-track", "2021-xc-spring"
    if (!m) return byDate;
    var year = +m[1], sport = m[2];
    // Stale from the first day more than STALE_AFTER_DAYS after the season's last day
    // (with 30: from December 31 for cross country, from August 31 for track).
    var staleFrom = sport === "xc" ? new Date(year, 11, 1 + STALE_AFTER_DAYS) : new Date(year, 7, 1 + STALE_AFTER_DAYS);
    if (now >= staleFrom) {
      console.warn("CURRENT_SEASON \"" + id + "\" ended more than " + STALE_AFTER_DAYS + " days ago, so the home page follows the date (" +
        byDate.year + " " + (byDate.sport === "xc" ? "cross country" : "track") + ") until it's updated.");
      return byDate;
    }
    return { id: id, sport: sport, year: year, fromDate: false };
  }

  /* "Just updated" flag: a current-season row with both update_note and
     update_date shows a red "New" pill and the note for this many days,
     counting update_date as day 1, or until the row's own meet is over if
     that's later, then drops off by itself. */
  var UPDATE_DAYS = 7;

  // Optional: the current season from a published Google Sheet CSV instead of
  // its file (File → Share → Publish to web → the tab → CSV). Empty = the file.
  var CURRENT_SHEET_URL = "";

  function seasonUrl(id) {
    return id === CURRENT_SEASON && CURRENT_SHEET_URL ? CURRENT_SHEET_URL : "/assets/data/schedule-" + id + ".csv";
  }
  var SEASONS_URL = "/assets/data/seasons.csv";

  // Athletic.net team pages, used only as the fallback when a file can't load.
  // When nothing loads at all, the link is the current season's sport.
  var ATHLETIC = {
    XC: "https://www.athletic.net/team/1027/cross-country/2026",
    TF: "https://www.athletic.net/team/1027/track-and-field-outdoor/2026"
  };
  var ATHLETIC_NOW = /-xc(-|$)/.test(CURRENT_SEASON) ? ATHLETIC.XC : ATHLETIC.TF;

  var app0 = document.getElementById("schedule-app"), next0 = document.getElementById("next-meet");
  if (!window.MVCSV) {
    if (app0) app0.innerHTML = '<p class="sched-status">The schedule couldn’t load. See the full schedule on <a href="' + ATHLETIC_NOW + '">Athletic.net</a>.</p>';
    if (next0) next0.parentNode.removeChild(next0);
    return;
  }
  var esc = window.MVCSV.esc;

  /* ---------- values ---------- */

  // Only http(s) links from the files are rendered (relative paths resolve
  // against the page, so archived copies work at any base path).
  function safeUrl(u) {
    if (!u) return null;
    try {
      var url = new URL(u, window.location.href);
      return url.protocol === "http:" || url.protocol === "https:" ? url.href : null;
    } catch (e) { return null; }
  }

  function link(href, text) {
    var u = safeUrl(href);
    return u ? '<a href="' + esc(u) + '">' + esc(text) + "</a>" : esc(text);
  }

  // Accepts YYYY-MM-DD and M/D/YYYY (Sheets sometimes reformats dates).
  // Returns a sortable "YYYY-MM-DD" key, or "" if missing/unreadable.
  function dateKey(s) {
    var m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s), y, mo, d;
    if (m) { y = m[1]; mo = m[2]; d = m[3]; }
    else if ((m = /^(\d{1,2})\/(\d{1,2})\/(\d{4})$/.exec(s))) { y = m[3]; mo = m[1]; d = m[2]; }
    else return "";
    return y + "-" + ("0" + mo).slice(-2) + "-" + ("0" + d).slice(-2);
  }

  // Today as a "YYYY-MM-DD" key, in Pacific time whatever the device is set to:
  // meet dates are Pacific dates, so a meet is today's until midnight Pacific.
  // Every date rule here goes through this (the home page's Next/Today line,
  // Upcoming/Completed, the Results link, a meet page link's label, the "New"
  // flag). The device's own date only if the browser can't do time zones.
  var PACIFIC = (function () {
    try {
      return new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", year: "numeric", month: "2-digit", day: "2-digit" });
    } catch (e) { return null; }
  })();

  function todayKey() {
    var t = new Date(), p = {};
    if (PACIFIC && PACIFIC.formatToParts) {
      PACIFIC.formatToParts(t).forEach(function (x) { p[x.type] = x.value; });
      if (p.year && p.month && p.day) return p.year + "-" + p.month + "-" + p.day;
    }
    return t.getFullYear() + "-" + ("0" + (t.getMonth() + 1)).slice(-2) + "-" + ("0" + t.getDate()).slice(-2);
  }

  // Whole days from a "YYYY-MM-DD" key to today: 0 = today, negative = future.
  function daysAgo(key) {
    var a = key.split("-"), b = todayKey().split("-");
    return Math.round((Date.UTC(+b[0], +b[1] - 1, +b[2]) - Date.UTC(+a[0], +a[1] - 1, +a[2])) / 864e5);
  }

  // The one rule for the "New" flag, used by the schedule page and the home
  // page alike: a current-season row's update counts while update_note is set
  // and either update_date is 0 to UPDATE_DAYS - 1 days ago, or the row's own
  // meet hasn't happened yet (its date is today or later, Pacific), so an
  // update about a meet stays up until the meet is over. An undated meet gets
  // the UPDATE_DAYS only. Returns its date key, or "" if it doesn't count. A
  // future or unreadable update_date is a data error: never shown, and
  // reported in the browser console.
  function activeUpdate(r) {
    if (!r.update_date) return "";
    var key = dateKey(r.update_date), age = key ? daysAgo(key) : NaN;
    if (!(age >= 0)) {
      console.warn("schedule-" + CURRENT_SEASON + ".csv: update_date \"" + r.update_date + "\" for \"" + r.meet + "\" is " +
        (key ? "in the future" : "not a date") + ", so its update isn't shown.");
      return "";
    }
    var meet = endKey(r, dateKey(r.date)), upcoming = meet !== "" && meet >= todayKey();
    return r.update_note && (age < UPDATE_DAYS || upcoming) ? key : "";
  }

  var NEW_PILL = '<span class="pill new">New</span>';

  // The flag on a schedule-page row, or "".
  function updateHTML(r) {
    return activeUpdate(r) ? '<span class="sched-new">' + NEW_PILL + " " + esc(r.update_note) + "</span>" : "";
  }

  // Meet pages we write ourselves (README, "Results archive"): everything in
  // meets/, plus the first one, which stayed in the repo root.
  var MEET_PAGE = /^\/(?:meets\/[a-z0-9-]+|2026-xc-10-24-haystack-tune-up-race-schedule)\.html$/;

  // A row's extra link as [href, label], or null. A link to one of our meet
  // pages is labelled by the meet's date, whatever extra_label says: "Race
  // schedule" until the meet is over (its own day included, while it's under
  // Upcoming), "Meet page" from the next day, when it moves to Completed and
  // the page holds the results. Past seasons get "Meet page" the same way, so
  // freezing a season needs no relabelling. Any other link keeps its label.
  function extraLink(m) {
    var href = safeUrl(m.r.extra_url), u = href && new URL(href);
    if (!href) return null;
    if (u.origin === window.location.origin && MEET_PAGE.test(u.pathname)) {
      return [href, m.key && m.end < todayKey() ? "Meet page" : "Race schedule"];
    }
    return m.r.extra_label ? [href, m.r.extra_label] : null;
  }

  // A meet's last day (README, "Columns": end_date), so every "is it over" rule
  // keeps a multi-day meet current through its last day. A one-day meet, an
  // undated one, or an end_date that isn't a date on or after the start ends on
  // its own date (warn: say so in the console, once, from prepare()).
  function endKey(r, key, warn) {
    if (!r.end_date || !key) return key;
    var end = dateKey(r.end_date);
    if (end && end >= key) return end;
    if (warn) console.warn("end_date \"" + r.end_date + "\" for \"" + r.meet + "\" isn't a date on or after its date, so it's ignored.");
    return key;
  }

  // A meet's date in pieces that mustn't break inside: ["Fri, Apr 9"]; a multi-day
  // meet ["Fri–Sat,", "Apr 9–10"], or across a month ["Fri, Apr 30 –", "Sat, May 1"].
  function spanParts(key, end) {
    if (!key || !end || end === key) return [formatDate(key)];
    var a = dayParts(key), b = dayParts(end);
    return a.mon === b.mon ? [a.wd + "–" + b.wd + ",", a.mon + " " + a.d + "–" + b.d] : [formatDate(key) + " –", formatDate(end)];
  }
  function formatSpan(key, end) { return spanParts(key, end).join(" "); }
  // The Date cell: a multi-day date in its pieces, each kept whole (.nowrap);
  // short drops the commas (phones). A one-day date is plain text. The whole
  // cell is one line at every width (site.css, .sched td.day), so it never
  // breaks between the pieces either.
  function spanHTML(key, end, short) {
    var parts = spanParts(key, end), clean = function (p) { return esc(short ? p.replace(/,/g, "") : p); };
    if (parts.length === 1) return clean(parts[0]);
    return parts.map(function (p) { return '<span class="nowrap">' + clean(p) + "</span>"; }).join(" ");
  }
  // The Time cell: each time kept whole (.nowrap), so a narrow column breaks only
  // between two times, after the comma or semicolon that separates them:
  // "Boys 7:40 AM," / "Girls 10:00 AM". Never inside one ("Doors open 3:30 PM").
  // One outer span: on phones the cell is a label/value grid, and each child
  // element would be a grid item of its own.
  function timeHTML(t) {
    if (!t) return "";
    return "<span>" + t.replace(/([,;])\s+/g, "$1\u0000").split("\u0000").map(function (p) {
      return '<span class="nowrap">' + esc(p) + "</span>";
    }).join(" ") + "</span>";
  }
  function dayParts(key) {
    var p = key.split("-"), dt = new Date(+p[0], +p[1] - 1, +p[2]);
    return { wd: dt.toLocaleDateString("en-US", { weekday: "short" }), mon: dt.toLocaleDateString("en-US", { month: "short" }), d: +p[2] };
  }

  function formatDate(key) {
    if (!key) return "TBD";
    var p = key.split("-");
    return new Date(+p[0], +p[1] - 1, +p[2])
      .toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
  }

  // Sorted ascending by date; undated rows go last.
  function prepare(records) {
    var meets = records.filter(function (r) { return r.meet; }).map(function (r) {
      var key = dateKey(r.date);
      return { r: r, key: key, end: endKey(r, key, true) };
    });
    meets.sort(function (a, b) {
      if (a.key === b.key) return 0;
      if (!a.key) return 1;
      if (!b.key) return -1;
      return a.key < b.key ? -1 : 1;
    });
    return meets;
  }

  function loadMeets(id) {
    return window.MVCSV.load(seasonUrl(id), ["date", "meet"]).then(prepare);
  }

  /* ---------- schedule.html ---------- */

  // full = "current" (the current season: all its columns and the "New" flag) or
  // "next" (a season listed above it in seasons.csv, built ahead: all its columns,
  // no flag); false for a past season, which drops Level and Time and never shows
  // the flag, whatever its file says.
  // A Results link shows only once the meet has happened (today counts), whatever
  // the file says, so a stale link can't pass off last year's results as this
  // year's. Undated meets haven't happened either.
  function rowHTML(m, full) {
    var r = m.r, links = [], flag = full === "current" ? updateHTML(r) : "", extra = extraLink(m);
    if (m.key && m.key <= todayKey() && safeUrl(r.results_url)) links.push(link(r.results_url, "Results"));
    if (extra) links.push(link(extra[0], extra[1]));
    return (flag ? '<tr class="is-new">' : "<tr>") +
      // data-label feeds the stacked phone layout; the date has a long
      // (desktop) and short (phone) form, toggled in CSS.
      '<td class="day" data-label="Date"><span class="d-long">' + spanHTML(m.key, m.end) +
        '</span><span class="d-short">' + spanHTML(m.key, m.end, true) + "</span></td>" +
      '<td class="event" data-label="Meet">' + esc(r.meet) + flag + (r.notes ? '<span class="note">' + esc(r.notes) + "</span>" : "") + "</td>" +
      '<td data-label="Location">' + (r.location ? link(r.map_url, r.location) : "") + "</td>" +
      (full ? '<td data-label="Level">' + esc(r.level) + "</td>" +
        '<td class="time" data-label="Time">' + timeHTML(r.time) + "</td>" : "") +
      '<td class="links" data-label="Links">' + (links.length ? "<span>" + links.join("") + "</span>" : "") + "</td>" +
      "</tr>";
  }

  function blockHTML(title, list, empty, full) {
    var body = list.length
      ? '<div class="panel sched-panel"><div class="table-scroll"><table class="sched">' +
        '<thead><tr><th scope="col">Date</th><th scope="col">Meet</th><th scope="col">Location</th>' +
        (full ? '<th scope="col">Level</th><th scope="col">Time</th>' : "") + '<th scope="col">Links</th></tr></thead>' +
        "<tbody>" + list.map(function (m) { return rowHTML(m, full); }).join("") + "</tbody></table></div></div>"
      : '<p class="sched-status">' + esc(empty) + "</p>";
    return '<div class="sched-block">' + (title ? "<h2>" + esc(title) + "</h2>" : "") + body + "</div>";
  }

  function seasonParam() {
    try { return new URL(window.location.href).searchParams.get("season") || ""; } catch (e) { return ""; }
  }

  function startSchedule(app) {
    window.MVCSV.load(SEASONS_URL, ["id", "label"]).then(function (seasons) {
      seasons.sort(function (a, b) { return (+a.sort || 0) - (+b.sort || 0); });
      var byId = {};
      seasons.forEach(function (s) { byId[s.id] = s; });
      if (!byId[CURRENT_SEASON]) throw new Error("current season missing from seasons.csv");

      app.innerHTML =
        '<div class="season-pick"><label for="season-select">Season</label>' +
        '<select id="season-select">' + seasons.map(function (s) {
          return '<option value="' + esc(s.id) + '">' + esc(s.label) + "</option>";
        }).join("") + "</select></div>" +
        '<p class="season-note" id="season-note" hidden></p><div id="season-body"></div>';
      var select = document.getElementById("season-select");
      var note = document.getElementById("season-note");
      var body = document.getElementById("season-body");
      var eyebrow = document.querySelector(".sec-head .eyebrow");
      var shown = null;
      // A season listed above the current one (a lower sort) is the next season,
      // built ahead of the switch: shown like the current one, labelled "Next season".
      var cur = byId[CURRENT_SEASON], nextSeason = null;
      seasons.forEach(function (s) { if ((+s.sort || 0) < (+cur.sort || 0)) nextSeason = s; });
      function mode(id) { return id === CURRENT_SEASON ? "current" : nextSeason && id === nextSeason.id ? "next" : false; }

      function wanted() { var p = seasonParam(); return byId[p] ? p : CURRENT_SEASON; }

      function show(id) {
        shown = id;
        var s = byId[id];
        select.value = id;
        if (eyebrow) eyebrow.textContent = mode(id) === "current" ? "This season" : mode(id) ? "Next season" : "Past season";
        // The tab title names the season shown, for people. The canonical link is
        // left as the HTML has it, schedule.html, for every season: ?season= is a
        // filter on one page, not a page of its own (README, "The schedule").
        document.title = (id === CURRENT_SEASON ? "Meet Schedule and Results" : s.label + " Schedule and Results") +
          " | Monte Vista Cross Country and Track & Field";
        note.textContent = s.note || "";
        note.hidden = !s.note;
        body.innerHTML = '<p class="sched-status">Loading schedule…</p>';
        loadMeets(id).then(function (meets) {
          if (shown !== id) return; // a later choice won the race
          var md = mode(id);
          if (md) {
            var today = todayKey();
            // A multi-day meet stays under Upcoming through its last day.
            var upcoming = meets.filter(function (m) { return m.key && m.end >= today; });
            var completed = meets.filter(function (m) { return m.key && m.end < today; });
            var undated = meets.filter(function (m) { return !m.key; });
            // Nothing left this season but the next one is posted: say so, with a link,
            // so its dates are one tap away while the site still leads with this season.
            var upcomingHTML = md === "current" && !upcoming.length && nextSeason
              ? '<div class="sched-block"><h2>Upcoming</h2><p class="sched-status">No upcoming meets this season. The <a href="?season=' +
                esc(nextSeason.id) + '">' + esc(nextSeason.label) + " schedule</a> is posted.</p></div>"
              : blockHTML("Upcoming", upcoming, "No upcoming meets.", md);
            body.innerHTML = upcomingHTML +
              blockHTML("Completed", completed, "No completed meets yet.", md) +
              (undated.length ? blockHTML("Date to be announced", undated, "", md) : "");
          } else {
            // A past season is complete: one list, no Upcoming/Completed split.
            // Date, meet, location and links only.
            body.innerHTML = blockHTML("", meets, "No meets listed for this season.", false);
          }
        }).catch(function () {
          if (shown !== id) return;
          body.innerHTML = '<p class="sched-status">This season couldn’t load. See the <a href="/results-archive.html">results archive</a> or <a href="' +
            esc(ATHLETIC[s.sport] || ATHLETIC_NOW) + '">Athletic.net</a>.</p>';
        });
      }

      select.addEventListener("change", function () {
        var id = select.value;
        var url = new URL(window.location.href);
        if (id === CURRENT_SEASON) url.searchParams.delete("season"); else url.searchParams.set("season", id);
        history.pushState({ season: id }, "", url.pathname + url.search + url.hash);
        show(id);
      });
      window.addEventListener("popstate", function () { show(wanted()); });
      show(wanted());
    }).catch(function () {
      app.innerHTML = '<p class="sched-status">The schedule couldn’t load. See the full schedule on <a href="' + ATHLETIC_NOW + '">Athletic.net</a>.</p>';
    });
  }

  /* ---------- index.html ---------- */

  // The next meet, today's included: on its own date (any of a multi-day meet's
  // days) it reads "Today:" instead of "Next:", and it rolls over to the
  // following meet at midnight Pacific after its last day.
  function renderNextMeet(li, meets) {
    var today = todayKey();
    var next = meets.filter(function (m) { return m.key && m.end >= today; })[0];
    if (!next) { li.parentNode.removeChild(li); return; }
    li.querySelector(".t").innerHTML = '<span class="next-label">' + (next.key <= today ? "Today:" : "Next:") + "</span> " + esc(next.r.meet);
    li.querySelector(".m").innerHTML = esc(formatSpan(next.key, next.end));
  }

  // The home page's "New" row, inserted right under the next-meet line: the
  // single most recent active update among upcoming meets (a tie goes to the
  // sooner meet), linking straight to what changed: the row's extra link, or
  // the season page if it has none. Nothing at all when there's no update.
  function renderUpdate(li, meets) {
    var today = todayKey(), best = null, bestKey = "";
    meets.forEach(function (m) {
      if (!m.key || m.end < today) return;
      var key = activeUpdate(m.r);
      if (key && key > bestKey) { best = m; bestKey = key; }
    });
    if (!best) return;
    var extra = extraLink(best), href = extra ? extra[0] : null;
    var kind = !href ? "Season page" : /\.pdf($|[?#])/i.test(href) ? "PDF" : extra[1];
    var row = document.createElement("li");
    row.id = "next-update";
    row.className = "is-new";
    row.innerHTML = '<a href="' + esc(href || "/schedule.html") + '"><span class="t">' + NEW_PILL + " " +
      esc(best.r.meet) + ": " + esc(best.r.update_note) + '</span><span class="m">' + esc(kind) + "</span></a>";
    li.parentNode.insertBefore(row, li.nextSibling);
  }

  /* ---------- boot ---------- */

  if (app0) startSchedule(app0);
  if (next0) {
    loadMeets(CURRENT_SEASON).then(function (meets) { renderUpdate(next0, meets); renderNextMeet(next0, meets); })
      .catch(function () { if (next0.parentNode) next0.parentNode.removeChild(next0); });
  }
})();
