# Net-new in omnibus (show bible v2, ticket 7).
"""The title's printed and spoken lines, built from the rundown (bible d, o).

The teleprinter title is kept whole (the master, its homographies, the strikes, the bell, the tear, the
lockup): only the words change, and the words are never authored twice. This module is the one place that
turns an ``omnibus.rundown/2`` dict (studio/news/rundown_shape.py's schema) into the title's text:

- ``title_lines``: one line per package in rank order (``f"{rank}  {place:<10} {slug}"``, bible o's own
  formula), then the two fixed segment lines (``AROUND THE WORLD``, ``THE ECHO`` with its year);
- ``week_line``: ``ISSUE {n}   {d1} TO {d2} {MON} {year}   CLOSED {DOW} {d2} {MON} {HH:MM} UTC``, the window
  from the rundown's ``edition`` and the pinned cutoff, printed to the minute (bible d S3: "whatever it
  was"; truncated, never rounded, so a :37 cutoff prints as :17, not :18);
- ``signon``: the sign-on spoken over the lockup (bible d S5), ending on the house tagline's own clause
  (``TAGLINE``, section a), so the tagline is never typed out a second time, word for word, where it could
  drift from the founder's pick.

``recompose(rundown, echo_pick=None)`` is the recompositor (bible d: "If a story is dropped after the title
is composited, the title is recomposited"): the one function a writer or a CI step calls to rebuild a
screenplay's title content after the rundown changes, in well under the two minutes of CPU the bible allows
(it is pure Python; no browser, no ffmpeg). ``studio/news/lints.py``'s ``title-lines-from-rundown`` calls it
to check a screenplay's title part against it; this CLI calls it to show or apply the rebuild:

    python -m studio.news.title episodes/35               # prints the recomposited lines
    python -m studio.news.title episodes/35 --check        # exit 1 if the screenplay's title part disagrees
    python -m studio.news.title episodes/35 --write         # rewrites the screenplay's title part in place

Pure: every function here takes dicts already read from disk and returns text; nothing opens a file except
the CLI's own ``main``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

RUNDOWN_V2 = "omnibus.rundown/2"
GRAMMAR = "show bible d, o"

PLACE_COL = 10                                  # bible o: f"{rank}  {place:<10} {slug}"
MAX_SLUG_CHARS = 32                              # bible d: at most 32 characters after the place column
MAX_LINE_CHARS = 48                              # bible d: at most 48 characters, whole line
PACKAGE_SLOT_RE = re.compile(r"^package_[1-9]\d*$")
CUTOFF_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?Z$")
# A bank id's trailing year: letters, then -YYYY (``yalta-conference-1945``). A span id (``...-802-1431``) does not
# match: the character before the year's hyphen must be a letter.
ECHO_YEAR_RE = re.compile(r"[a-z]-(\d{4})$")
ISO_DATE_RE = re.compile(r"^(\d{4})-\d{2}-\d{2}")
NUMBER_RE = re.compile(r"(?<!\d)\d{1,4}(?!\d)")
_MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?"
          r"|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?")
# A day of the month written beside its month (``July 26``, ``7 November``, a range ``February 4 to 11``): a day,
# not a candidate year.
_DAY_RANGE = r"(?:\s*(?:-|–|to|and)\s*\d{1,2}(?!\d))?"
DAY_OF_MONTH_RE = re.compile(rf"(?i)(?<![A-Za-z]){_MONTH}\s+\d{{1,2}}(?!\d){_DAY_RANGE}"
                             rf"|(?<!\d)\d{{1,2}}{_DAY_RANGE}\s+{_MONTH}(?![A-Za-z])")
# Era and approximation markers: a year beside one is not a plain AD year to print.
ERA_MARKER_RE = re.compile(r"(?i)(?<![A-Za-z])(?:B\.?C\.?E?\.?|C\.?E\.?|A\.?D\.?|c\.|ca\.|circa|century|centuries)"
                           r"(?![A-Za-z])|(?<!\d)\d{2,4}s(?![A-Za-z])|\?")

BRIEFS_WORD = "AROUND THE WORLD"                 # graphic.BUMPER_WORDS["briefs"]; the segment line carries no rank
ECHO_WORD = "THE ECHO"                           # graphic.BUMPER_WORDS["echo"]
BRIEFS_LINE = f"   {BRIEFS_WORD}"                # bible d: "   AROUND THE WORLD" (confirmed verbatim, issue 35)
TAGLINE = "The week, on the record."             # bible a: the founder's pick, 2026-11-21
# The clause the sign-on (bible d S5) and the sign-off (bible h) both end on, derived once from TAGLINE so
# neither ever carries its own, separately-typed copy of the founder's words.
TAGLINE_CLAUSE = TAGLINE.split(", ", 1)[1]
SIGNON_TEMPLATE = "This is void omnibus. The week of {date}, " + TAGLINE_CLAUSE

_ONES = ("", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
_TEENS = ("ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen")
_TENS = ("", "", "twenty", "thirty")


def spoken_cardinal(n: int) -> str:
    """A day of the month as the sign-on speaks it (bible d: "sixteen November", a cardinal, never an ordinal
    or a leading zero, military-radio grammar): 1 to 31."""
    if not isinstance(n, int) or isinstance(n, bool) or not (1 <= n <= 31):
        raise ValueError(f"spoken_cardinal: {n!r} is not a day of the month (1 to 31)")
    if n < 10:
        return _ONES[n]
    if n < 20:
        return _TEENS[n - 10]
    tens, ones = divmod(n, 10)
    return _TENS[tens] + ("-" + _ONES[ones] if ones else "")


def rank_line(rank: int, place: str, slug: str) -> str:
    """One package's title line (bible o): rank, two spaces, the place left-justified in ``PLACE_COL``, one
    space, the slug. Raises if the result would break the teleprinter's own budget (bible d): the slug over
    ``MAX_SLUG_CHARS`` after the place column, or the whole line over ``MAX_LINE_CHARS``."""
    place, slug = str(place), str(slug)
    if len(slug) > MAX_SLUG_CHARS:
        raise ValueError(f"rank {rank} ({place!r}): slug {slug!r} is {len(slug)} characters, over the {MAX_SLUG_CHARS} cap")
    line = f"{rank}  {place:<{PLACE_COL}} {slug}"
    if len(line) > MAX_LINE_CHARS:
        raise ValueError(f"rank {rank} ({place!r}): the printed line is {len(line)} characters, over the {MAX_LINE_CHARS} cap")
    return line


def echo_line(year) -> str:
    """The Echo's segment line (bible d): confirmed verbatim against issue 35's screenplay, "   THE ECHO       1945"."""
    return f"   {ECHO_WORD}       {year}"


def packages_in_rank_order(rundown: dict) -> list[dict]:
    """The rundown's ``stories`` with a package slot (``lead`` or ``package_<n>``; briefs are never printed
    individually, bible d), sorted by rank. A story missing ``rank``, ``place`` or ``slug`` is a malformed
    rundown, raised rather than silently skipped (``_guarded`` in lints.py turns that into one failing check,
    not a crash that hides every other lint)."""
    stories = rundown.get("stories")
    if not isinstance(stories, list):
        raise ValueError("rundown.stories is missing or not a list")
    out = []
    for s in stories:
        if not isinstance(s, dict):
            continue
        slot = str(s.get("slot") or "")
        if slot == "lead" or PACKAGE_SLOT_RE.match(slot):
            for key in ("rank", "place", "slug"):
                if s.get(key) in (None, ""):
                    raise ValueError(f"story in slot {slot!r} has no {key}")
            if not isinstance(s["rank"], int) or isinstance(s["rank"], bool):
                raise ValueError(f"story in slot {slot!r}: rank {s['rank']!r} is not an integer")
            out.append(s)
    out.sort(key=lambda s: s["rank"])
    ranks = [s["rank"] for s in out]
    if ranks != list(range(1, len(out) + 1)):
        # The printed rank is the story's rank field and its place in the title at once: a gap (a story dropped
        # without the rundown being renormalised) or a repeat would print a number the order does not hold.
        raise ValueError(f"the packages' ranks are {ranks}, not 1 to {len(out)}: renormalise the rundown before "
                         "the title is recomposited")
    return out


def _plain_year(value, what: str) -> str | None:
    """A ``year`` field: an integer (or a string of four digits) from 1000 to 9999; None when absent. Anything
    else (a bool, a negative year for BCE, a two-digit year) raises: it is not a year this title can print."""
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, (int, str)) or not re.fullmatch(r"\d{4}", str(value)):
        raise ValueError(f"{what} {value!r} is not a four-digit AD year")
    return str(value)


def _iso_year(value, what: str) -> str | None:
    """The year of an ISO date or time (a horizon: ``1945-03-01T23:59:00-04:00``); None when absent. A value that
    is not ``YYYY-MM-DD...`` (``c. 1956``, ``-1274-01-01``) raises."""
    if value is None or value == "":
        return None
    m = ISO_DATE_RE.match(str(value))
    if not m:
        raise ValueError(f"{what} {value!r} is not an ISO date (YYYY-MM-DD)")
    return m.group(1)


def display_year(value, what: str = "the date") -> str | None:
    """The one year a display date states (void history's ``date_display``: ``July 26 - November 7, 1956``), or
    None when it states no number at all. A day of the month written beside its month is a day, not a year; after
    those, exactly one number may remain, of four digits, with no era or approximation marker (BCE, BC, CE, AD,
    c., circa, century, a decade's -s, a question mark). Anything else raises rather than guess: ``802-1431``,
    ``Winter 1814-15``, ``c. 1956`` and ``1274 BCE`` each state no single plain year to print."""
    if value is None or value == "":
        return None
    text = str(value)
    marker = ERA_MARKER_RE.search(text)
    if marker:
        raise ValueError(f"{what} {text!r} carries {marker.group(0)!r}: not a plain AD year; the echo pick states one")
    numbers = NUMBER_RE.findall(DAY_OF_MONTH_RE.sub(" ", text))
    if not numbers:
        return None
    if len(numbers) != 1 or len(numbers[0]) != 4:
        raise ValueError(f"{what} {text!r} states {', '.join(numbers)}, not one four-digit year; the echo pick "
                         "states the year")
    return numbers[0]


def _pick_id(echo_pick: dict) -> str | None:
    """The bank or history id an echo pick is for: ``chosen.slug`` (echo-pick.json, issues 33 and 35), else a
    top-level ``id``."""
    chosen = echo_pick.get("chosen") if isinstance(echo_pick.get("chosen"), dict) else {}
    return chosen.get("slug") or echo_pick.get("id") or None


def echo_year(rundown: dict, echo_pick: dict | None = None) -> str:
    """The Echo's year, as printed (bible d). The rundown's ``echo`` is the pick of record: the normaliser copies
    it from ``rundown-edit.json``, where a late pick (issue 35's Yalta, issue 37's Suez) is written. In order:

    1. the echo pick (echo-pick.json, named by the screenplay's ``news.echo_pick``): its ``year``, else the year
       of its ``chosen.as_of`` horizon. It counts only when it is for the rundown's echo: when ``rundown.echo.id``
       is set, the pick must name an id (``chosen.slug`` or ``id``) and it must be that one; a pick for another
       entry is stale (written before a later pick in rundown-edit replaced it) and raises. Its year must also
       agree with the rundown's own ``echo.year`` and ``echo.horizon`` where those state one;
    2. the rundown's own ``echo.year``;
    3. the year of the rundown's ``echo.horizon``, once the screenplay ticket sets it;
    4. the one year the history record's ``echo.date_display`` states (``display_year``: a late pick from void's
       history bank, ``July 26 - November 7, 1956``); a span, an era or an approximate date raises;
    5. the bank id's trailing ``-YYYY`` after a word (``yalta-conference-1945``).

    Raises when none states a year: a title with a wrong year is worse than a lint that names the gap."""
    echo = rundown.get("echo") if isinstance(rundown.get("echo"), dict) else {}
    stated = [(_plain_year(echo.get("year"), "rundown.echo.year"), "rundown.echo.year"),
              (_iso_year(echo.get("horizon"), "rundown.echo.horizon"), "rundown.echo.horizon")]
    if isinstance(echo_pick, dict):
        pick_id, rundown_id = _pick_id(echo_pick), echo.get("id")
        if rundown_id and not pick_id:
            raise ValueError(f"the rundown's echo is {rundown_id!r} but the echo pick names no entry (chosen.slug): "
                             "a pick that does not say what it is for cannot set the Echo's year")
        if pick_id and rundown_id and pick_id != rundown_id:
            raise ValueError(f"the echo pick is for {pick_id!r} but the rundown's echo is {rundown_id!r}: the pick "
                             "is stale; rewrite echo-pick.json for the rundown's echo")
        chosen = echo_pick.get("chosen") if isinstance(echo_pick.get("chosen"), dict) else {}
        year = (_plain_year(echo_pick.get("year"), "the echo pick's year")
                or _iso_year(chosen.get("as_of"), "the echo pick's chosen.as_of"))
        if year:
            for other, what in stated:
                if other and other != year:
                    raise ValueError(f"the echo pick states {year} but {what} states {other}: one of them is wrong")
            return year
    for year, _ in stated:
        if year:
            return year
    year = display_year(echo.get("date_display"), "rundown.echo.date_display")
    if year:
        return year
    m = ECHO_YEAR_RE.search(str(echo.get("id") or ""))
    if m:
        return m.group(1)
    raise ValueError("the Echo's year is not in the echo pick, the rundown's echo (year, horizon, date_display), "
                     "or its bank id's -YYYY suffix")


def title_lines(rundown: dict, echo_pick: dict | None = None) -> list[str]:
    """Every line the teleprinter prints in rank order (bible d S2): one per package, then the two segment
    lines, in the fixed order the bible gives (briefs before the Echo, every week)."""
    lines = [rank_line(s["rank"], s["place"], s["slug"]) for s in packages_in_rank_order(rundown)]
    lines.append(BRIEFS_LINE)
    lines.append(echo_line(echo_year(rundown, echo_pick)))
    return lines


def _parse_date(s: str) -> dt.date:
    try:
        return dt.datetime.strptime(str(s), "%Y-%m-%d").date()
    except (ValueError, TypeError) as e:
        raise ValueError(f"not an ISO date (YYYY-MM-DD): {s!r}") from e


def _parse_cutoff(s: str) -> dt.datetime:
    m = CUTOFF_RE.match(str(s or ""))
    if not m:
        raise ValueError(f"edition.cutoff_utc {s!r} is not news-fields' CUTOFF_RE shape (YYYY-MM-DDTHH:MMZ or ...:SSZ)")
    y, mo, d, h, mi = (int(g) for g in m.groups()[:5])
    return dt.datetime(y, mo, d, h, mi, tzinfo=dt.timezone.utc)   # seconds dropped: the minute prints, never rounded


def _mon(d: dt.date) -> str:
    return d.strftime("%b").upper()


def week_line(rundown: dict) -> str:
    """The week line (bible d S3): ``ISSUE {n}   {d1} TO {d2} {MON} {year}   CLOSED {DOW} {d2} {MON} {HH:MM}
    UTC``. The CLOSED clause is the pinned archive commit's own timestamp, "whatever it was" (bible d): the
    cutoff truncated to the minute, never rounded, so a :37 second cutoff prints as :17, confirmed verbatim
    against issue 35. When the window crosses a month, each day carries its month (``29 OCT TO 2 NOV 2026``);
    when it crosses a year, each carries its year too (``29 DEC 2026 TO 4 JAN 2027``). The bible's one example
    crosses neither, so both are this ticket's own extension, recorded in
    docs/decisions/2026-12-11-p1-t7-title-spec-draws-the-recompositors-lines.md."""
    edition = rundown.get("edition")
    if not isinstance(edition, dict):
        raise ValueError("rundown.edition is missing or not a dict")
    issue = edition.get("issue")
    if issue is None:
        raise ValueError("rundown.edition.issue is missing")
    window = edition.get("window")
    if not isinstance(window, dict) or not window.get("from") or not window.get("to"):
        raise ValueError("rundown.edition.window.from/to is missing")
    d_from, d_to = _parse_date(window["from"]), _parse_date(window["to"])
    cutoff = _parse_cutoff(edition.get("cutoff_utc"))
    if d_from.year != d_to.year:      # a window across the new year names both: 29 DEC 2026 TO 4 JAN 2027
        span = f"{d_from.day} {_mon(d_from)} {d_from.year} TO {d_to.day} {_mon(d_to)} {d_to.year}"
    elif d_from.month != d_to.month:
        span = f"{d_from.day} {_mon(d_from)} TO {d_to.day} {_mon(d_to)} {d_to.year}"
    else:
        span = f"{d_from.day} TO {d_to.day} {_mon(d_to)} {d_to.year}"
    closed = f"CLOSED {cutoff.strftime('%a').upper()} {cutoff.day} {_mon(cutoff)} {cutoff.strftime('%H:%M')} UTC"
    return f"ISSUE {issue}   {span}   {closed}"


def signon_line(rundown: dict) -> str:
    """The sign-on (bible d S5), spoken over the lockup: the week's first day, spoken, ending on the house
    tagline's own clause. Confirmed verbatim against issue 35: "This is void omnibus. The week of sixteen
    November, on the record."."""
    edition = rundown.get("edition") if isinstance(rundown.get("edition"), dict) else {}
    window = edition.get("window") if isinstance(edition.get("window"), dict) else {}
    if not window.get("from"):
        raise ValueError("rundown.edition.window.from is missing")
    d_from = _parse_date(window["from"])
    return SIGNON_TEMPLATE.format(date=f"{spoken_cardinal(d_from.day)} {d_from.strftime('%B')}")


def recompose(rundown: dict, echo_pick: dict | None = None) -> dict:
    """The recompositor: the title's whole content, derived from the rundown alone (bible d, o). The one
    source of truth ``title-lines-from-rundown`` checks a screenplay's title part against, and the one a
    writer or a CI step calls to rebuild it after the rundown changes."""
    return {
        "title_lines": title_lines(rundown, echo_pick),
        "week_line": week_line(rundown),
        "signon": signon_line(rundown),
    }


# --------------------------------------------------------------------------
# The screenplay's title part, as the lint (studio/news/lints.py), the renderer (studio/graphics/render.py) and
# the CLI below all read it: one reading, so the three never disagree about which shot or line is the title.
# --------------------------------------------------------------------------


def title_part(play: dict) -> dict | None:
    """The screenplay's title part (``segment: "title"``), or None."""
    for p in play.get("parts") or []:
        if isinstance(p, dict) and p.get("segment") == "title":
            return p
    return None


def title_shot(part: dict | None) -> dict | None:
    """The title part's drawn shot: the first whose ``shows`` states ``title_lines``, or None."""
    for s in (part or {}).get("shots") or []:
        if isinstance(s, dict) and isinstance(s.get("shows"), dict) and s["shows"].get("title_lines") is not None:
            return s
    return None


def signon_line_obj(part: dict | None) -> dict | None:
    """The title part's ``signon`` line, or None."""
    for ln in (part or {}).get("lines") or []:
        if isinstance(ln, dict) and ln.get("kind") == "signon":
            return ln
    return None


def drawn_mismatches(shot: dict, want: dict) -> list[tuple[str, object, object]]:
    """(field, want, got) for each of the drawn shot's two printed fields that is not ``want``'s, character for
    character. ``title_lines`` holds the package lines and the two segment lines only: the week line is its own
    field (``typeset.title_rows`` prints it after the lines), so a week line inside ``title_lines`` would print
    twice and is a mismatch like any other extra line."""
    shows = shot.get("shows") or {}
    got_lines = shows.get("title_lines")
    out = []
    if not isinstance(got_lines, list) or got_lines != want["title_lines"]:
        out.append(("title_lines", want["title_lines"], got_lines))
    if shows.get("week_line") != want["week_line"]:
        out.append(("week_line", want["week_line"], shows.get("week_line")))
    return out


def echo_bumpers(play: dict) -> list[tuple[str, dict, object]]:
    """(part id, shot, drawn year) for each Echo bumper: a ``bumper`` graphic in the ``echo`` segment, whose
    ``shows.lines`` is ``[word, week_line, year]`` (data.bumper_spec). The year is None when the bumper states
    none (the renderer refuses that one on its own). Its year and the title's ``THE ECHO`` line come from the
    same ``echo_year``, so the two can never print different years."""
    out = []
    for p in play.get("parts") or []:
        if not isinstance(p, dict) or p.get("segment") != "echo":
            continue
        for s in p.get("shots") or []:
            if isinstance(s, dict) and s.get("kind") == "graphic" and s.get("subtype") == "bumper":
                lines = (s.get("shows") or {}).get("lines") or []
                out.append((p.get("id"), s, lines[2] if len(lines) > 2 else None))
    return out


def echo_bumper_mismatches(play: dict, year: str) -> list[tuple[str, object]]:
    """(shot id, drawn year) for each Echo bumper whose stated year is not ``year``, as text."""
    return [(s.get("id"), got) for _, s, got in echo_bumpers(play) if got is not None and str(got) != str(year)]


# --------------------------------------------------------------------------
# CLI: read an episode's rundown (and, where named, its echo pick) and a screenplay's title part; show, check
# or write the recomposited content. No other function in this module touches a file.
# --------------------------------------------------------------------------


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m studio.news.title",
                                description="the recompositor: rebuild the title's lines from the rundown")
    ap.add_argument("episode", type=Path, help="the episode folder (its screenplay.json, which names the rest)")
    ap.add_argument("--check", action="store_true", help="exit 1 if the screenplay's title part disagrees")
    ap.add_argument("--write", action="store_true", help="rewrite the screenplay's title part in place")
    a = ap.parse_args(argv)

    # Only the files the screenplay names (news.rundown, news.echo_pick), resolved as the lint resolves them
    # (lints._resolve_path), so the CLI, the lint and the renderer read the same rundown and the same pick.
    from studio.news.lints import _resolve_path     # lints imports this module: imported here, never at load
    screenplay_path = a.episode / "screenplay.json"
    if not screenplay_path.is_file():
        print(f"{a.episode}: no screenplay.json; the title is recomposited for a screenplay", file=sys.stderr)
        return 2
    play = _load(screenplay_path)
    news = play.get("news") if isinstance(play.get("news"), dict) else {}
    if not news.get("rundown"):
        print(f"{a.episode}: the screenplay names no rundown (news.rundown)", file=sys.stderr)
        return 2
    rundown = _load(_resolve_path(news["rundown"], a.episode))
    if rundown.get("schema") != RUNDOWN_V2:
        print(f"{a.episode}: the rundown is not {RUNDOWN_V2}; nothing to recompose", file=sys.stderr)
        return 2
    echo_pick = _load(_resolve_path(news["echo_pick"], a.episode)) if news.get("echo_pick") else None
    try:
        want = recompose(rundown, echo_pick)
    except ValueError as e:
        print(f"{a.episode}: the title cannot be recomposited yet: {e}", file=sys.stderr)
        return 2

    part = title_part(play)
    if part is None:
        print(json.dumps({"want": want}, indent=2, ensure_ascii=False))
        print(f"{a.episode}: no screenplay title part to check or write", file=sys.stderr)
        return 2 if (a.check or a.write) else 0
    shot, signon = title_shot(part), signon_line_obj(part)

    if a.write:
        if shot is None or signon is None:
            print(f"{a.episode}: nothing to rewrite (no title shot with shows.title_lines, or no signon line)",
                  file=sys.stderr)
            return 2
        shot["shows"]["title_lines"] = want["title_lines"]
        shot["shows"]["week_line"] = want["week_line"]
        signon["text"] = want["signon"]
        screenplay_path.write_text(json.dumps(play, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{a.episode}: screenplay.json's title part recomposited from the rundown")
        return 0

    got = {
        "title_lines": (shot or {}).get("shows", {}).get("title_lines"),
        "week_line": (shot or {}).get("shows", {}).get("week_line"),
        "signon": (signon or {}).get("text"),
    }
    agree = got == want
    print(json.dumps({"want": want, "got": got, "agree": agree}, indent=2, ensure_ascii=False))
    if a.check:
        return 0 if agree else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
