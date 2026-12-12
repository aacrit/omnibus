"""Extraction: turn `data/week-<n>.json`, `episodes/<n>/rundown.json`,
`episodes/<n>/echo-pick.json` and `episodes/<n>/rights-ledger.json` into
the small, typed specs `typeset.py` draws from. Every function here is
pure (given the already-loaded JSON dicts) and names the field it read
in a comment or a `field` attribute, the same provenance habit the
rundown itself uses, so a reviewer can trace any number on screen back
to the record. No network, no filesystem beyond what the caller already
loaded.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
WEEKDAYS = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")


def as_of_line(iso: str) -> str:
    """Spec 3.7's date line, ``AS OF 26 OCT 2026``, from an ISO time."""
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"AS OF {d.day:02d} {MONTHS[d.month - 1]} {d.year}"


# ---- shared -------------------------------------------------------------

def _part(rundown: dict, part_id: str) -> dict:
    for p in rundown["parts"]:
        if p.get("id") == part_id:
            return p
    raise KeyError(f"rundown has no part {part_id!r}")


def _find_testcard(part: dict) -> dict:
    if "testcard" in part:
        return part["testcard"]
    for beat in part.get("beats", []):
        if "testcard" in beat:
            return beat["testcard"]
    raise KeyError(f"part {part.get('id')!r} has no testcard")


# ---- test cards (3.3, 3.4) ----------------------------------------------

@dataclass(frozen=True)
class TestCardSpec:
    subtype: str          # "week" | "weight" | "echo" | "margins"
    word: str
    week_line: str
    hold_s: float = 1.8
    bars: tuple[int, ...] | None = None     # None for the echo card (decorative, not measured)
    placed: int | None = None
    caption: str | None = None
    year: str | None = None                  # echo only


def testcard_spec(rundown: dict, subtype: str, *, issue: int) -> TestCardSpec:
    part_id = {"week": "the-week", "weight": "the-weight", "echo": "the-echo", "margins": "the-margins"}[subtype]
    tc = _find_testcard(_part(rundown, part_id))
    if subtype == "echo":
        return TestCardSpec(
            subtype=subtype,
            word=tc["word"],
            week_line=tc["line"],
            year=tc["year"],
        )
    return TestCardSpec(
        subtype=subtype,
        word=tc["word"],
        week_line=tc.get("week_line") or f"WEEK {issue}",
        bars=tuple(tc["bars"]),
        placed=tc.get("placed"),
        caption=tc["caption"],
    )


def all_testcards(rundown: dict, *, issue: int) -> list[TestCardSpec]:
    return [testcard_spec(rundown, s, issue=issue) for s in ("week", "weight", "echo", "margins")]


# ---- day lean bars (the-week's per-day device) --------------------------

@dataclass(frozen=True)
class DayBarSpec:
    day: str
    slate: str
    bars: tuple[int, ...]
    placed: int
    unplaced: int
    caption: str
    bars_field: str = ""   # the week record's field the bars were read from (counts-match reads it back)


def day_bars(rundown: dict) -> list[DayBarSpec]:
    part = _part(rundown, "the-week")
    out = []
    for beat in part.get("beats", []):
        dev = beat.get("device", {})
        if dev.get("kind") != "day-bars":
            continue
        out.append(DayBarSpec(
            day=beat["day"],
            slate=beat["slate"],
            bars=tuple(dev["bars"]),
            placed=dev["placed"],
            unplaced=dev["unplaced"],
            caption=dev["caption"],
            bars_field=dev.get("bars_field", ""),
        ))
    return out


# ---- framings board (3.6) -----------------------------------------------

@dataclass(frozen=True)
class BoardRow:
    rung: str
    outlet: str
    headline: str
    headline_sha256: str


@dataclass(frozen=True)
class BoardSpec:
    head_left: str
    head_right: str
    rows: tuple[BoardRow, ...]
    untitled: dict[str, list[str]] = field(default_factory=dict)   # rung -> outlet names, no headline
    rung_labels: dict[str, str] = field(default_factory=dict)      # LEAN_LABEL_TEXT, read from ladder.mjs


def board_spec(rundown: dict, week: dict, *, issue: int, rung_labels: dict[str, str]) -> BoardSpec:
    part = _part(rundown, "the-weight")
    rows_raw = None
    for beat in part.get("beats", []):
        if beat.get("id") == "weight-board":
            rows_raw = beat["rows"]
            break
    if rows_raw is None:
        raise KeyError("the-weight has no weight-board beat")
    rows = tuple(
        BoardRow(rung=r["rung"], outlet=r["outlet"], headline=r["headline"], headline_sha256=r["headline_sha256"])
        for r in rows_raw
    )
    untitled = week.get("lead", {}).get("board_untitled_outlets", {}) or {}
    return BoardSpec(head_left="THE WEIGHT", head_right=f"WEEK {issue}", rows=rows, untitled=untitled,
                     rung_labels=dict(rung_labels))


# ---- count cards (3.7) ---------------------------------------------------

@dataclass(frozen=True)
class CountRow:
    hero: str
    context: str
    qualifier: str | None = None


def _words(text: str | None) -> int:
    return len(text.split()) if text else 0


@dataclass(frozen=True)
class CountCardSpec:
    id: str
    eyebrow: str
    week_label: str
    rows: tuple[CountRow, ...]
    date_line: str | None = None
    echo: bool = False

    @property
    def words(self) -> int:
        """Every word the viewer reads below the card's head: each row's
        qualifier, numeral and context line, and the date line."""
        return (sum(_words(r.qualifier) + _words(r.hero) + _words(r.context) for r in self.rows)
                + _words(self.date_line))

    @property
    def hold_s(self) -> float:
        """Spec 3.7: hold words / 3 + 1.5 s."""
        return self.words / 3 + 1.5


# Country names stay capitalised on screen; every other reason word is
# shown sentence-case lower (CoS ruling, docs/DECISIONS.md: "the consensus
# card shows 'migration 1' in lower case, as ruled"). The record's term
# stays however the normaliser's --claim-terms input cased it (whole-word,
# case-sensitive matching), so "Migration" keeps its capital M in
# `lead.claim.terms` while its on-screen label is lower-cased here.
_PROPER_NOUN_TERMS = {"Iran", "Israel"}


def _claim_term_label(term: str) -> str:
    return term if term in _PROPER_NOUN_TERMS else term[:1].lower() + term[1:]


def claim_term_card(week: dict, *, issue: int, date_line: str) -> CountCardSpec:
    """cw-1: the consensus card's reason words (Iran, Israel, inflation,
    migration for week 33), `lead.claim.terms` - each term's
    titled-headline count, of the claim's total titled headlines."""
    claim = week["lead"]["claim"]
    total_titled = claim["titled"]
    rows = tuple(
        CountRow(hero=str(t["titled"]), context=f"{_claim_term_label(t['term'])}, of {total_titled} titled headlines")
        for t in claim["terms"]
    )
    return CountCardSpec(id="cw-1", eyebrow="THE WEIGHT", week_label=f"WEEK {issue}", rows=rows, date_line=date_line)


def weight_known_count_cards(rundown: dict, *, issue: int, date_line: str) -> list[CountCardSpec]:
    """cw-2, cw-3: the rundown's own count cards. The context line is the
    rundown's sentence as written; its `of` field is a number that
    sentence already carries ("titled headlines of 89 articles"), so it is
    checked against the context and never appended a second time."""
    part = _part(rundown, "the-weight")
    cards = []
    for beat in part.get("beats", []):
        if beat.get("id") != "weight-known":
            continue
        for i, cc in enumerate(beat.get("count_cards", []), start=2):
            context = cc["context"]
            if "of" in cc and f"of {cc['of']}" not in context:
                raise ValueError(f"cw-{i}: context {context!r} does not carry its 'of {cc['of']}'")
            rows = (CountRow(hero=str(cc["hero"]), context=context),)
            cards.append(CountCardSpec(id=f"cw-{i}", eyebrow="THE WEIGHT", week_label=f"WEEK {issue}",
                                        rows=rows, date_line=date_line))
    return cards


def echo_comparison_card(rundown: dict, echo_pick: dict, *, issue: int) -> CountCardSpec | None:
    """cw-4, the Echo's New Hampshire count (echo-x5). Numerals and basis
    come from echo-pick's `counts_on_screen` (src-nh-manual-1953: the New
    Hampshire primary of 11 Mar 1952, the State canvass printed in 1953).
    The rundown's count card must name the same source and values, and its
    date line must be the one echo-pick's basis quotes; any disagreement
    raises. The first row carries echo-pick's own `what` as its qualifier
    (typeset.py shows a multi-row card's qualifier once, above the rows,
    since it is shared), so the card names these as New Hampshire
    Democratic primary votes rather than bare candidate names; it is not
    repeated on every row, which would double its word count and over-hold
    the card."""
    part = _part(rundown, "the-echo")
    for beat in part.get("beats", []):
        for cc in beat.get("count_cards", []) or []:
            src = cc.get("source")
            picks = [c for c in echo_pick.get("counts_on_screen", []) if c.get("source") == src]
            if not picks:
                raise ValueError(f"{beat['id']}: count card source {src!r} is not in echo-pick counts_on_screen")
            pick = picks[0]
            if cc.get("values") != pick["values"]:
                raise ValueError(f"{beat['id']}: rundown values {cc.get('values')} differ from echo-pick {pick['values']}")
            date_line = cc.get("date_line")
            if not date_line or f"'{date_line}'" not in pick.get("basis", ""):
                raise ValueError(f"{beat['id']}: date line {date_line!r} is not the one echo-pick's basis quotes")
            qualifier = pick.get("what")
            rows = tuple(
                CountRow(hero=f"{v:,}", context=name, qualifier=qualifier if i == 0 else None)
                for i, (name, v) in enumerate(pick["values"].items())
            )
            return CountCardSpec(id="cw-4", eyebrow="THE ECHO", week_label=f"WEEK {issue}", rows=rows,
                                  date_line=date_line, echo=True)
    return None


def all_count_cards(rundown: dict, week: dict, echo_pick: dict, *, issue: int) -> list[CountCardSpec]:
    date_line = as_of_line(week["as_of"])
    out = [claim_term_card(week, issue=issue, date_line=date_line)]
    out.extend(weight_known_count_cards(rundown, issue=issue, date_line=date_line))
    echo_card = echo_comparison_card(rundown, echo_pick, issue=issue)
    if echo_card:
        out.append(echo_card)
    return out


# ---- lower thirds (3.5, 3.10) ---------------------------------------------

@dataclass(frozen=True)
class LowerThirdSpec:
    id: str
    place: str
    date: str
    speaker_name: str
    role: str
    dot_labels: tuple[str, ...]
    echo: bool = False


COMPUTER_VOICE = "COMPUTER VOICE"
SYNTHESISED_VOICE = "SYNTHESISED VOICE"
TRANSCRIBED_PAGE = "TRANSCRIBED PAGE"


def voice_dot_label(voice: dict) -> str:
    """Spec 3.5's dot label for a voice. A stock engine voice (Kokoro) is
    COMPUTER VOICE; the founder's own voice, synthesised with consent
    (`founder: true` on the voice), is SYNTHESISED VOICE. Anything else is
    refused: a voice is never labelled by guess, and never RECONSTRUCTED."""
    if voice.get("founder"):
        return SYNTHESISED_VOICE
    if voice.get("engine") == "kokoro":
        return COMPUTER_VOICE
    raise ValueError(f"no dot label for voice {voice!r}")


_PAREN = re.compile(r"\s*\(([^)]*)\)")


def normalise_source_id(raw: str) -> tuple[str, str]:
    """``"src-eisenhower-19521024 (transcribed from the scan)"`` becomes
    ``("src-eisenhower-19521024", "transcribed from the scan")``: the id
    without its parentheticals, and the notes they carried."""
    notes = "; ".join(m.group(1).strip() for m in _PAREN.finditer(raw))
    return _PAREN.sub("", raw).strip(), notes


def _split_slate(slate: str) -> tuple[str, str]:
    place, _, date = slate.partition(" · ")
    return place.strip(), date.strip()


def _split_who(who: str) -> tuple[str, str]:
    name, _, role = who.partition(",")
    return name.strip(), role.strip()


def lower_thirds(rundown: dict, echo_pick: dict) -> list[LowerThirdSpec]:
    """One lower third for every Echo beat whose words the reader speaks:
    the slate's place and date; the speaker from echo-pick's
    `period_perspectives` (joined on the normalised source id) or, for a
    period document the reader voices (`period_documents`), no speaker.
    The dot labels the voice from `voices.reader`, plus TRANSCRIBED PAGE
    when the source's own record says its text is a transcription. A
    reader beat that cannot be joined raises: no voice goes unlabelled."""
    voice_label = voice_dot_label(rundown["voices"]["reader"])
    people: dict[str, tuple[dict, str]] = {}
    for pp in echo_pick.get("period_perspectives", []):
        if pp.get("source"):
            sid, notes = normalise_source_id(pp["source"])
            people[sid] = (pp, notes)
    documents = {normalise_source_id(d["id"])[0] for d in echo_pick.get("period_documents", []) if d.get("id")}
    part = _part(rundown, "the-echo")
    out: list[LowerThirdSpec] = []
    reader_beats: list[str] = []
    for beat in part.get("beats", []):
        readers = beat.get("reader")
        if not readers:
            continue
        reader_beats.append(beat["id"])
        slate = beat.get("slate")
        if not slate:
            raise ValueError(f"{beat['id']}: the reader speaks but the beat has no slate for its lower third")
        sources = {normalise_source_id(r.get("source", ""))[0] for r in readers}
        if len(sources) != 1:
            raise ValueError(f"{beat['id']}: reader lines come from {sorted(sources)}; one lower third needs one source")
        (sid,) = sources
        place, date = _split_slate(slate)
        labels = [voice_label]
        if sid in people:
            pp, notes = people[sid]
            name, role = _split_who(pp["who"])
        elif sid in documents:
            name, role, notes = "", "", ""
        else:
            raise ValueError(f"{beat['id']}: reader source {sid!r} is in neither period_perspectives "
                             "nor period_documents")
        if "transcribed" in notes.lower():
            labels.append(TRANSCRIBED_PAGE)
        out.append(LowerThirdSpec(id=f"lt-{beat['id']}", place=place, date=date, speaker_name=name, role=role,
                                  dot_labels=tuple(labels), echo=True))
    made = [lt.id[3:] for lt in out]
    if made != reader_beats:
        raise ValueError(f"reader beats {reader_beats} but lower thirds for {made}")
    return out


# ---- clock (3.9) ----------------------------------------------------------

@dataclass(frozen=True)
class ClockSpec:
    hour: int
    minute: int
    second: int
    date_line: str
    release: str | None = None        # the airtime the sweep ends on, ISO UTC
    release_nominal: bool = False     # a pre-release pass: not yet clock-true


def parse_release(text: str) -> datetime:
    """``--release``: an ISO time with a UTC offset, on a whole second."""
    d = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if d.tzinfo is None:
        raise ValueError(f"--release {text!r} needs a UTC offset (e.g. 2026-11-16T21:00:00Z)")
    d = d.astimezone(timezone.utc)
    if d.microsecond:
        raise ValueError(f"--release {text!r} must fall on a whole second")
    return d


def clock_spec_for_release(release: datetime, *, nominal: bool, sweep_s: int = 6) -> ClockSpec:
    """Spec 3.9: the second hand sweeps the last six seconds to the
    airtime; the date line is the airtime's own date
    (``MON 02 NOV 2026 · UTC``)."""
    start = release - timedelta(seconds=sweep_s)
    date_line = f"{WEEKDAYS[release.weekday()]} {release.day:02d} {MONTHS[release.month - 1]} {release.year} · UTC"
    return ClockSpec(hour=start.hour, minute=start.minute, second=start.second, date_line=date_line,
                     release=release.strftime("%Y-%m-%dT%H:%M:%SZ"), release_nominal=nominal)


def clock_spec(*, hour: int = 20, minute: int = 59, second: int = 54, date_line: str) -> ClockSpec:
    return ClockSpec(hour=hour, minute=minute, second=second, date_line=date_line)


# ---- credits and end board (3.11) ----------------------------------------

@dataclass(frozen=True)
class CreditsSpec:
    lines: tuple[str, ...]


ENGINE_NAMES = {"kokoro": "Kokoro"}


def voice_credit_line(voices: dict) -> str:
    """Spec 3.11's voice disclosure: the founder's line once their voice
    lands (`founder: true`), the stand-in line (the rundown's credits
    plan) until then. An unknown engine raises."""
    narrator, reader = voices["narrator"], voices["reader"]
    if reader.get("engine") not in ENGINE_NAMES:
        raise ValueError(f"no credit line for reader engine {reader.get('engine')!r}")
    reader_part = f"quotations read by {ENGINE_NAMES[reader['engine']]} {reader['voice']}"
    if narrator.get("founder"):
        return f"Narrated in the founder's voice, synthesised with their consent; {reader_part}"
    if narrator.get("engine") not in ENGINE_NAMES:
        raise ValueError(f"no credit line for narrator engine {narrator.get('engine')!r}")
    return f"Narrated by a computer voice, {ENGINE_NAMES[narrator['engine']]} {narrator['voice']}; {reader_part}"


_REASON_WORDS_PREFIX = "the reason words counted on the consensus card"


def _claim_terms_disclosure(week: dict) -> str:
    """The 'reason words' disclosure (spec 3.11), built from the record
    (`lead.claim.terms`) rather than hand-kept in the rundown, so a new
    term is never a hand-edit away from going stale (it already did once:
    the rundown's own copy still read "(Iran, Israel, inflation)" after
    migration became the claim's fourth term). The parenthetical lists
    each term the way the consensus card shows it (country names
    capitalised, other reason words lower-case, `_claim_term_label`); a
    trailing clause then names any term whose on-screen label differs
    from the record's own casing, so the card's lower-case "migration"
    is never mistaken for the record's term, which stays "Migration"."""
    terms = [t["term"] for t in week["lead"]["claim"]["terms"]]
    shown = ", ".join(_claim_term_label(t) for t in terms)
    line = (f"{_REASON_WORDS_PREFIX} ({shown}) are an editorial input to the normaliser (--claim-terms), "
            "taken from the claim's own headlines and, once captured, the Vice President's post; each "
            "count is read from the record (lead.claim.terms)")
    for t in terms:
        label = _claim_term_label(t)
        if label != t:
            line += f"; the card lower-cases {label} while the record keeps {t!r}"
    return line


def credits_spec(rundown: dict, rights_ledger: dict, week: dict, *, max_credits: int = 40) -> CreditsSpec:
    """Spec 3.11: every asset's credit (each item's `credit`, in ledger
    order; a credit several assets share is listed once), then the voice
    disclosure, then every rights-ledger item's own `disclosure` (the DoW
    non-endorsement line whenever a DVIDS item airs - read from the
    ledger itself, in ledger order, deduplicated, never from a hand-kept
    copy that could fall out of date), then the rundown's own
    disclosures - except the reason-words one, which is rebuilt from
    `week` (`_claim_terms_disclosure`) rather than used verbatim, so it
    always names every current claim term. More distinct credits than
    the roll holds raises: nothing is silently cut."""
    credits: list[str] = []
    for item in rights_ledger.get("items", []):
        credit = item.get("credit")
        if not credit:
            raise ValueError(f"rights ledger item {item.get('id')!r} has no credit")
        if credit not in credits:
            credits.append(credit)
    if len(credits) > max_credits:
        raise ValueError(f"{len(credits)} distinct credits exceed the roll's {max_credits}")
    lines = credits + [voice_credit_line(rundown["voices"])]
    for item in rights_ledger.get("items", []):
        disclosure = item.get("disclosure")
        if disclosure and disclosure not in lines:
            lines.append(disclosure)
    claim_line = _claim_terms_disclosure(week)
    for disclosure in _part(rundown, "credits").get("disclosures", []):
        if disclosure.startswith(_REASON_WORDS_PREFIX):
            disclosure = claim_line
        if disclosure not in lines:
            lines.append(disclosure)
    return CreditsSpec(lines=tuple(lines))


def _to_roman(n: int) -> str:
    vals = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
            (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    out = []
    for v, sym in vals:
        count, n = divmod(n, v)
        out.append(sym * count)
    return "".join(out)


@dataclass(frozen=True)
class EndBoardSpec:
    issue: int
    roman_year: str
    licence: str
    domain: str


def end_board_spec(week: dict, *, licence: str = "CC BY-SA 4.0", domain: str = "omnibus.voidvision.org") -> EndBoardSpec:
    year = int(week["week_start"][:4])
    return EndBoardSpec(issue=week["issue"], roman_year=_to_roman(year), licence=licence, domain=domain)


# ---- title typed-paper macro (3.2) ---------------------------------------

@dataclass(frozen=True)
class TitleMacroSpec:
    lines: tuple[str, ...]
    week_line: str
    rate_cps: float
    columns: int = 69
    print_window_s: float | None = None   # the whole macro: strikes, platen steps, week line, bell and tear


def title_macro_spec(rundown: dict) -> TitleMacroSpec:
    from .layout import check_strike_rate
    part = _part(rundown, "title")
    lines = tuple(part["title_lines"])
    strike = part["strike"]
    chars = sum(len(x) for x in lines)
    if strike.get("characters") is not None and strike["characters"] != chars:
        raise ValueError(f"strike.characters {strike['characters']} != {chars} characters in title_lines")
    return TitleMacroSpec(
        lines=lines,
        week_line=part["week_line"],
        rate_cps=check_strike_rate(strike["rate_cps"]),
        print_window_s=strike.get("print_window_s"),
    )


# ===========================================================================
# v2 graphics (show bible v2, ticket 4): bumper, locator, sot_super,
# brief_strip. Everything above this line is V1 ONLY (frozen, issue 33);
# nothing below reads week.json or rundown.json - each extraction function
# here is pure over one graphic shot dict (studio/news/schema.py's shape:
# `kind: "graphic"`, `subtype`, `shows: {lines: [...]}`), the same v2 shot a
# screenplay's `render_episode` walks (studio/graphics/render.py). A
# screenplay author is the only source of this data; nothing here reaches
# into void's archive or the normaliser's rundown.
# ===========================================================================

from studio.news import graphic as G  # noqa: E402


def _shows_lines(shot: dict) -> list:
    shows = shot.get("shows")
    lines = (shows or {}).get("lines") if isinstance(shows, dict) else None
    return list(lines) if isinstance(lines, list) else []


# ---- bumper (section i: `testcard` becomes `bumper`, no colour bars) -----

@dataclass(frozen=True)
class BumperSpec:
    segment: str             # "briefs" | "echo" (graphic.BUMPER_WORDS)
    word: str                 # the segment's own word, shown in the circle
    week_line: str
    year: str | None = None   # the Echo's bumper only: the year in the circle


def bumper_spec(shot: dict, *, segment: str) -> BumperSpec:
    """A bumper's `shows.lines` is `[word, week_line]`, plus a third line (the year) for the Echo's bumper only
    (schema.graphic_problems checks lines[0] against the segment's word; the week line and year are this
    ticket's own convention for the rest of the segment's one text element, recorded in
    docs/decisions/2026-11-21-t4-bumper-shows-lines.md)."""
    word = G.BUMPER_WORDS.get(segment)
    if word is None:
        raise ValueError(f"bumper: segment must be one of {sorted(G.BUMPER_WORDS)}, not {segment!r}")
    lines = _shows_lines(shot)
    if len(lines) < 2 or lines[0] != word or not str(lines[1]).strip():
        raise ValueError(f"bumper ({segment}): shows.lines must be [{word!r}, week_line] (and, in the Echo, a "
                         "third line, the year)")
    year = str(lines[2]) if len(lines) > 2 else None
    if segment == "echo" and not year:
        raise ValueError("bumper (echo): shows.lines carries the year as its third line")
    if segment != "echo" and year:
        raise ValueError(f"bumper ({segment}): only the Echo's bumper carries a year")
    return BumperSpec(segment=segment, word=word, week_line=str(lines[1]), year=year)


# ---- locator (design/spec-info-graphics.md section 5) ----------------------

@dataclass(frozen=True)
class LocatorPlace:
    name: str
    lat: float
    lon: float
    geonameid: int | None = None     # set when the place's position is GeoNames' (CC BY 4.0: credited on the frame)


@dataclass(frozen=True)
class LocatorCountry:
    adm0: str                        # Natural Earth ADM0_A3
    name: str                        # as shown (Natural Earth's NAME, upper case, unless the shot names it)
    focus: bool = False              # the country the story names: --color-land-focus, its name in cream
    at: tuple[float, float] | None = None   # (lon, lat) for the name; else Natural Earth's LABEL_X / LABEL_Y


@dataclass(frozen=True)
class LocatorSpec:
    places: tuple[LocatorPlace, ...]            # exactly one: the hero place (spec 9, one marker)
    scale_km: float
    push_s: tuple[float, float] = (1.0, 2.5)     # the rostrum push window, seconds into the shot (section i)
    countries: tuple[LocatorCountry, ...] = ()  # countries the story names (spec 5: shown as a country, not a pin)
    centre: tuple[float, float] | None = None   # (lon, lat) of the frame's centre; else between the named things
    span_deg: float | None = None               # degrees of longitude across the frame; else from their spread

    @property
    def hero(self) -> LocatorPlace:
        return self.places[0]

    @property
    def sources(self) -> tuple[str, ...]:
        """The frame's source line, in order: Natural Earth (the land, always), GeoNames when a position is its."""
        return ("Natural Earth",) + (("GeoNames",) if any(p.geonameid for p in self.places) else ())


NATURAL_EARTH_SOURCE = {"id": "Natural Earth", "url": "https://www.naturalearthdata.com/", "licence": "public domain"}
GEONAMES_SOURCE = {"id": "GeoNames", "url": "https://www.geonames.org/", "licence": "CC BY 4.0",
                   "licence_url": "https://creativecommons.org/licenses/by/4.0/"}


def locator_attribution(spec: LocatorSpec) -> dict:
    """The ledger's attribution for a locator, as studio/engine/maps.py's `ledger_fields` writes a drawn map's: the
    data it was drawn from (`data_sources`, so the description's `obligated` fires and its sources line names
    each with its url and licence) and the licence note. GeoNames is CC BY 4.0: a frame whose positions are its
    carries it on the source line and in the credits."""
    sources = [dict(NATURAL_EARTH_SOURCE)]
    note = "Natural Earth public domain"
    if "GeoNames" in spec.sources:
        sources.append(dict(GEONAMES_SOURCE))
        note = "contains GeoNames data (CC BY 4.0); " + note
    return {"data_sources": sources, "licence_note": note, "source_line": "Data: " + " · ".join(spec.sources)}


ADM0 = re.compile(r"^[A-Z0-9]{3}$")


def _lonlat(v, where: str) -> tuple[float, float]:
    try:
        lon, lat = float(v[0]), float(v[1])
    except (TypeError, ValueError, IndexError, KeyError) as e:
        raise ValueError(f"locator: {where} is [lon, lat]") from e
    if not (-180 <= lon <= 180 and -85 <= lat <= 85) or len(v) != 2:
        raise ValueError(f"locator: {where} is [lon, lat] inside -180..180, -85..85")
    return lon, lat


def locator_spec(shot: dict) -> LocatorSpec:
    """A locator names its places directly on the shot (`shot["locator"]`, docs/decisions/2026-11-21-t4-locator-
    shot-fields.md): `{places: [{name, lat, lon, geonameid?}, ...], scale_km, push_s, countries?, centre?,
    span_deg?}`. `countries` names the countries the story names, by Natural Earth ADM0_A3 (`{adm0, focus?,
    name?, at?}`): spec 5 shows a place the record names only as a country as that country, never as a guessed
    city. `shows.lines` names each place in the same order, so the subtitle track and the screen agree without
    a second, hand-kept copy."""
    loc = shot.get("locator")
    if not isinstance(loc, dict):
        raise ValueError("locator: the shot names its places (shot.locator: {places, scale_km})")
    raw_places = loc.get("places")
    if not isinstance(raw_places, list) or not raw_places:
        raise ValueError("locator: the shot names its place (locator.places: one place)")
    if len(raw_places) > 1:
        raise ValueError(
            f"locator: {len(raw_places)} places named, but the locator draws one marker (design/spec-info-graphics.md "
            "5, 9): a story with two places uses two locator shots, or names the second as a highlighted country "
            "(locator.countries: {adm0, focus: true})")
    places = []
    for p in raw_places:
        if not isinstance(p, dict) or not str(p.get("name") or "").strip():
            raise ValueError("locator: each place names itself (locator.places[].name)")
        try:
            lat, lon = float(p["lat"]), float(p["lon"])
        except (KeyError, TypeError, ValueError) as e:
            raise ValueError(f"locator: place {p.get('name')!r} needs numeric lat and lon") from e
        gid = p.get("geonameid")
        if gid is not None and (not isinstance(gid, int) or isinstance(gid, bool) or gid <= 0):
            raise ValueError(f"locator: place {p.get('name')!r} geonameid is a positive integer")
        places.append(LocatorPlace(name=str(p["name"]), lat=lat, lon=lon, geonameid=gid))
    scale_km = loc.get("scale_km")
    if not isinstance(scale_km, (int, float)) or isinstance(scale_km, bool) or scale_km <= 0:
        raise ValueError("locator: scale_km must be a positive number")
    push = tuple(loc.get("push_s") or (1.0, 2.5))
    if len(push) != 2 or not 0.0 <= push[0] < push[1] <= 2.5 + 1e-9:
        raise ValueError("locator: push_s is [start, end] within 0.0 to 2.5 s (section i's rostrum push)")
    countries = []
    for c in loc.get("countries") or []:
        if not isinstance(c, dict) or not ADM0.match(str(c.get("adm0") or "")):
            raise ValueError("locator: each country is {adm0: a Natural Earth ADM0_A3 code, focus?, name?, at?}")
        name = str(c.get("name") or "").strip()
        countries.append(LocatorCountry(adm0=str(c["adm0"]), name=name, focus=bool(c.get("focus")),
                                        at=_lonlat(c["at"], f"countries[{c['adm0']}].at") if c.get("at") else None))
    if sum(c.focus for c in countries) > 1:
        raise ValueError("locator: one focus country at most")
    centre = _lonlat(loc["centre"], "centre") if loc.get("centre") is not None else None
    span = loc.get("span_deg")
    if span is not None and (not isinstance(span, (int, float)) or isinstance(span, bool) or not 2 <= span <= 120):
        raise ValueError("locator: span_deg is 2 to 120 degrees of longitude")
    lines = _shows_lines(shot)
    want = [p.name for p in places]
    if lines != want:
        raise ValueError(f"locator: shows.lines must name each place in order {want}, not {lines}")
    return LocatorSpec(places=tuple(places), scale_km=float(scale_km), push_s=(float(push[0]), float(push[1])),
                       countries=tuple(countries), centre=centre, span_deg=float(span) if span is not None else None)


# ---- sot_super (design/spec-info-graphics.md section 4) ---------------------

@dataclass(frozen=True)
class SotSuperSpec:
    name: str | None                # None: the record names no one, and the role stands in line 1 (spec 4)
    role: str
    third_line: str | None = None   # a translation or transcript credit (graphic.SOT_SUPER_LABELS), never a party


SOT_THIRD_ON_SCREEN = G.SOT_THIRD_ON_SCREEN   # spec 2.5 and 4: no RELEASED BY until T6 (the schema's own list)


def sot_super_spec(shot: dict) -> SotSuperSpec:
    """`shows.lines` is `[name, role]`, `[name, role, third]`, or `[role]` alone when the record names no one
    (spec 4, "role only": the slot is never filled with a guess). A third line is a translation or a transcript
    credit; a `RELEASED BY` party label is refused on screen until T6's party-label lint holds it (spec 2.5)."""
    lines = _shows_lines(shot)
    if not 1 <= len(lines) <= 3 or not all(isinstance(v, str) and v.strip() for v in lines):
        raise ValueError("sot_super: shows.lines is [name, role], [name, role, third line], or [role] alone")
    if len(lines) == 1:
        return SotSuperSpec(name=None, role=lines[0])
    third = lines[2] if len(lines) == 3 else None
    if third and not third.startswith(G.SOT_SUPER_LABELS):
        raise ValueError(f"sot_super: the third line must start with one of {G.SOT_SUPER_LABELS}, not {third!r}")
    if third and not third.startswith(SOT_THIRD_ON_SCREEN):
        raise ValueError(f"sot_super: {third!r} is a party label; none is set on screen until T6's party-label lint "
                         "holds it to the rundown's parties (design/spec-info-graphics.md 2.5)")
    return SotSuperSpec(name=lines[0], role=lines[1], third_line=third)


# ---- brief_strip (design/spec-info-graphics.md section 6) --------------------

@dataclass(frozen=True)
class BriefStripSpec:
    place: str
    date: str
    position: tuple[int, int] | None = None   # (n, of m) in the briefs' run; None in the tease (spec 8's note)


def brief_strip_spec(shot: dict, *, position: tuple[int, int] | None = None) -> BriefStripSpec:
    lines = _shows_lines(shot)
    if len(lines) != 1 or not isinstance(lines[0], str) or "·" not in lines[0]:
        raise ValueError("brief_strip: shows.lines is one line, 'PLACE · DATE' (the middle dot, section i)")
    place, _, date = lines[0].partition("·")
    if not place.strip() or not date.strip():
        raise ValueError(f"brief_strip: {lines[0]!r} needs a place and a date either side of the middle dot")
    if position is not None and not (isinstance(position, tuple) and len(position) == 2
                                     and 1 <= position[0] <= position[1]):
        raise ValueError(f"brief_strip: position {position!r} is (n, m) with 1 <= n <= m")
    return BriefStripSpec(place=place.strip(), date=date.strip(), position=position)


def day_line(iso_date: str) -> str:
    """``2026-12-06`` as the strip and slate print it: ``SUN 06 DEC 2026``."""
    d = datetime.strptime(iso_date[:10], "%Y-%m-%d")
    return f"{WEEKDAYS[d.weekday()]} {d.day:02d} {MONTHS[d.month - 1]} {d.year}"


def _fold(text: str) -> str:
    return " ".join(str(text).casefold().split())


_COMPASS = ("south", "north", "east", "west", "new")


def names_place(text: str, place: str) -> bool:
    """`text` names the strip's place (its first comma part) as a whole name: on word boundaries (Mali is not
    Somalia, Niger is not Nigeria), and not as the tail of a longer name (Sudan is not South Sudan)."""
    key = _place_key(place)
    if not key:
        return False
    folded = _fold(text)
    for m in re.finditer(rf"(?<![\w'-]){re.escape(key)}(?![\w'-])", folded):
        before = folded[:m.start()].split()
        if before and before[-1] in _COMPASS and not key.startswith(before[-1] + " "):
            continue
        return True
    return False


def _place_key(place: str) -> str:
    """The part of a strip's place a printed headline must name: its first comma part (``Reko Diq`` of ``Reko
    Diq, Balochistan``), the place itself rather than its region."""
    return _fold(place.split(",")[0])


def brief_strip_date(rows: list[dict], *, headline: str, place: str) -> str:
    """Spec 6: a brief strip is dated from the printed row that names the strip's place and carries the headline
    the brief reads, never from the thread's first day (a thread can open on another event: issue 37's Reko Diq
    thread opens on 2 Dec with an ambush elsewhere in Balochistan). `rows` are the desk thread's printed rows
    (`printed_on`, `title`); the earliest row whose title is the headline, verbatim, and names the place. Refused
    when no row does: the strip is never dated by guess."""
    key = _place_key(place)
    hits = sorted(str(r["printed_on"])[:10] for r in rows
                  if isinstance(r, dict) and r.get("printed_on") and str(r.get("title") or "") == headline
                  and names_place(r.get("title") or "", place))
    if not key or not hits:
        raise ValueError(f"brief_strip: no printed row carries {headline!r} and names {place!r}; the strip's date "
                         "is that row's, never the thread's first day")
    return day_line(hits[0])


def brief_story(rundown2: dict | None, place: str) -> tuple[dict, tuple[int, int]] | None:
    """The rundown/2 brief (a story in `briefs_order`) whose desk headline names the strip's place, with its
    position in the run (n, of m), or None when none or more than one does (never picked by guess)."""
    if not rundown2:
        return None
    key = _place_key(place)
    order = list(rundown2.get("briefs_order") or [])
    stories = {s.get("key"): s for s in rundown2.get("stories") or [] if isinstance(s, dict)}
    hits = [k for k in order if key and names_place((stories.get(k) or {}).get("desk_title") or "", place)]
    return (stories[hits[0]], (order.index(hits[0]) + 1, len(order))) if len(hits) == 1 else None


def desk_rows(desk: dict | None, story: dict | str) -> list[dict]:
    """Every printed row the desk holds for a rundown story: the desk thread with the story's key, and every desk
    thread sharing one of its `thread_ids` (a merged story, such as issue 37's drc-ebola, carries a key of its own
    that is no desk thread's)."""
    if isinstance(story, str):
        story = {"key": story}
    ids = set(story.get("thread_ids") or [])
    out: list[dict] = []
    for t in (desk or {}).get("threads") or []:
        if not isinstance(t, dict):
            continue
        if t.get("key") == story.get("key") or ids & set(t.get("thread_ids") or []):
            out.extend(r for r in t.get("rows") or [] if r not in out)
    return out


# ---- slate (design/spec-info-graphics.md section 3): the v2 lower third -------

@dataclass(frozen=True)
class SlateSpec:
    place: str          # as set: sentence case (spec 3: a place keeps its own capitals)
    date: str           # THU 03 DEC 2026, or the Echo's horizon slot
    dot_label: str      # the provenance dot's label (spec 2.5), set lowercase
    echo: bool = False


_KEEP_LOWER = {"of", "the", "and", "on", "in", "upon", "de", "del", "la", "le", "du", "des", "da"}
KEEP_CAPS = {"US", "UK", "UN", "EU", "DC"}   # the only short words kept in capitals (never EL, AL, HO, ST)


def place_case(place: str) -> str:
    """Spec 3: the slate's place in sentence case, as the screenplay's PLACE field is written. A place with any
    lower-case letter already keeps its own capitals. An all-caps shot line (``GAZA``, ``REKO DIQ,
    BALOCHISTAN``) is title-cased word by word; a joining word (of, the, de...) stays lower inside the name, and
    only an allowlisted abbreviation (KEEP_CAPS: ``US``, ``DC``...) keeps its capitals."""
    s = str(place).strip()
    if any(ch.islower() for ch in s):
        return s
    out = []
    for i, word in enumerate(s.split(" ")):
        bare = word.strip(",.;:()")
        if i and bare.lower() in _KEEP_LOWER:
            out.append(word.lower())
        elif bare in KEEP_CAPS:
            out.append(word)
        else:
            out.append("-".join(p[:1].upper() + p[1:].lower() for p in word.split("-")))
    return " ".join(out)


def slate_spec(shot: dict) -> SlateSpec:
    """A v2 slate (``variant: slate`` or ``echo-slate``): one ``shows.lines`` entry, ``PLACE · DATE``; the dot
    names what the frame is (the shot's ``dot_label``, else ``drawn``)."""
    lines = _shows_lines(shot)
    if len(lines) != 1 or not isinstance(lines[0], str) or " · " not in lines[0]:
        raise ValueError(f"{shot.get('id')}: a slate shows one line, PLACE · DATE, not {lines!r}")
    place, date = _split_slate(lines[0])
    if not place or not date:
        raise ValueError(f"{shot.get('id')}: {lines[0]!r} needs a place and a date either side of the middle dot")
    return SlateSpec(place=place_case(place), date=date, dot_label=str(shot.get("dot_label") or "drawn"),
                     echo=shot.get("variant") == "echo-slate")


# ---- page (T9c): a primary document, typeset verbatim ------------------------

PAGE_CUT = "[\u2026]"                # a marked cut inside a paragraph: "[…]"


@dataclass(frozen=True)
class PageSpec:
    source_id: str                  # the record the words are set from (a rights-ledger, transcript or extract id)
    title: tuple[str, ...]          # the document's own head lines, as it heads itself
    body: tuple[str, ...]           # the record's words, verbatim, one paragraph each ("[…]" marks a cut)
    source: str                     # the source line: whose record, where it is set from
    echo: bool = False              # the Echo's umber register
    # No party label (RELEASED BY ...) is set on a page: T5's decision keeps that label off screen until T6's
    # screenplay lint `party-label` holds it to the rundown's parties (2026-11-21-t5-party-label-...).


def page_spec(shot: dict) -> PageSpec:
    """A v2 page names its document on the shot (``shot["page"]``, this ticket's convention):
    ``{source_id, title: [line, ...], body: [paragraph, ...], source}``. The body must be there, and so must the id
    of the record and its source line; ``page_record_problems`` then holds the body to that record. Nothing is
    typeset from the narrator's words or from a guess."""
    pg = shot.get("page")
    sid = shot.get("id")
    if not isinstance(pg, dict):
        raise ValueError(f"page {sid}: the shot names its document (shot.page: {{source_id, title, body, source}})")
    body = pg.get("body")
    if not (isinstance(body, list) and body and all(isinstance(p, str) and p.strip() for p in body)):
        raise ValueError(f"page {sid}: page.body holds the record's verbatim words (one paragraph a string)")
    source_id = str(pg.get("source_id") or "").strip()
    if not source_id:
        raise ValueError(f"page {sid}: page.source_id names the record the words are set from")
    source = str(pg.get("source") or "").strip()
    if not source:
        raise ValueError(f"page {sid}: page.source is the source line (whose record, where it is set from)")
    title = pg.get("title") or []
    if not (isinstance(title, list) and all(isinstance(t, str) and t.strip() for t in title)):
        raise ValueError(f"page {sid}: page.title is a list of the document's own head lines")
    return PageSpec(source_id=source_id, title=tuple(title), body=tuple(body), source=source,
                    echo=shot.get("register") == "umber")


@dataclass(frozen=True)
class PageRecords:
    """What a page's words may be held to (``page_records``): the record ids that exist, the texts recorded under
    each id, and the extracts recorded under each id (their sha256 and their verbatim text, each only when the text
    hashes to it)."""
    ids: frozenset = frozenset()
    texts: dict = field(default_factory=dict)           # id -> [recorded text, ...]
    extract_hashes: dict = field(default_factory=dict)  # id -> {sha256 of an extract recorded under that id}
    extract_texts: dict = field(default_factory=dict)   # id -> [an extract's verbatim text, ...]


def _sha256_text(s: str) -> str:
    import hashlib
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def page_records(rights: dict | None, *docs) -> PageRecords:
    """The records a page can be set from (pure): the rights ledger's items and transcripts (a transcript's text is
    recorded under its own id and its item's), and every dict with an ``id`` in ``docs`` (the rundown, the echo
    pick). An extract (``quote_sha256`` with the ``quote`` or ``text`` that hashes to it) is recorded under its
    nearest enclosing id only, never under another record's; one whose text does not hash to it is not recorded."""
    ids, texts, hashes, ext = set(), {}, {}, {}
    for item in (rights or {}).get("items") or []:
        if isinstance(item, dict) and item.get("id"):
            ids.add(str(item["id"]))
    for t in (rights or {}).get("transcripts") or []:
        if isinstance(t, dict) and isinstance(t.get("text"), str):
            for k in (t.get("id"), t.get("item_id")):
                if k:
                    ids.add(str(k))
                    texts.setdefault(str(k), []).append(t["text"])

    def walk(x, owner):
        if isinstance(x, list):
            for v in x:
                walk(v, owner)
            return
        if not isinstance(x, dict):
            return
        if x.get("id"):
            owner = str(x["id"])
            ids.add(owner)
        q = x.get("quote") if isinstance(x.get("quote"), str) else x.get("text")
        if owner and isinstance(q, str) and x.get("quote_sha256") == _sha256_text(q):
            hashes.setdefault(owner, set()).add(x["quote_sha256"])
            ext.setdefault(owner, []).append(q)
        for v in x.values():
            walk(v, owner)
    for doc in docs:
        walk(doc, None)
    return PageRecords(frozenset(ids), texts, {k: frozenset(v) for k, v in hashes.items()}, ext)


def _ws(s: str) -> str:
    return " ".join(s.split())


PAGE_RUN_MIN_WORDS = 3          # a run between cuts is at least this many words, so cuts cannot build a new sentence


def page_fragments(paragraph: str) -> list[str]:
    """A paragraph's verbatim runs: the text either side of each marked cut ("[…]"), whitespace kept to one space."""
    return [_ws(f) for f in paragraph.split(PAGE_CUT) if _ws(f)]


def _bounded_find(text: str, run: str, start: int) -> int:
    """Where ``run`` stands in ``text`` at or after ``start`` as whole words: the character before and after it is
    the text's start or end, whitespace or punctuation, never a letter or digit. -1 when it stands nowhere."""
    i = text.find(run, start)
    while i >= 0:
        before = text[i - 1] if i > 0 else " "
        after = text[i + len(run)] if i + len(run) < len(text) else " "
        if not before.isalnum() and not after.isalnum():
            return i
        i = text.find(run, i + 1)
    return -1


# a cut may never remove a negation: what it drops could flip what the page says
_NEGATION = re.compile(r"\b(?:not|no|never|nor|neither|none|deny|denies|denied|false|untrue)\b|n[\'\u2019]t\b",
                       re.IGNORECASE)


def _paragraphs(text: str) -> list[str]:
    """A recorded text's paragraphs (split at line breaks), whitespace kept to one space."""
    return [_ws(x) for x in re.split(r"\n", text) if _ws(x)]


def _cut_problem(para: str, text_paras: list[str]) -> str | None:
    """None when ``para``'s runs stand in one paragraph of the text as whole words, in order and without overlap,
    each starting after the previous one ends; an edge with no marked cut is the paragraph's own edge; and nothing a
    cut removes holds a negation. Otherwise why not."""
    lead, trail = para.lstrip().startswith(PAGE_CUT), para.rstrip().endswith(PAGE_CUT)
    frags = page_fragments(para)
    why = "its runs between cuts do not stand as whole words, in order, in one paragraph recorded under the id"
    for tp in text_paras:
        at, spans, ok = 0, [], True
        for f in frags:
            i = _bounded_find(tp, f, at)
            if i < 0:
                ok = False
                break
            spans.append((i, i + len(f)))
            at = i + len(f)
        if not ok:
            continue
        if (not lead and spans[0][0] != 0) or (not trail and spans[-1][1] != len(tp)):
            why = "it leaves out words at an edge with no marked cut there"
            continue
        removed = [tp[:spans[0][0]]] + [tp[a[1]:b[0]] for a, b in zip(spans, spans[1:])] + [tp[spans[-1][1]:]]
        neg = next((m.group() for r in removed for m in [_NEGATION.search(r)] if m), None)
        if neg:
            why = f"a cut removes {neg!r}, a negation"
            continue
        return None
    return why


def page_record_problems(spec: PageSpec, records: PageRecords | None) -> list[str]:
    """Why ``spec``'s words are not its record's, or []: the source id must name a record, and each paragraph must
    be held to it. Uncut, the paragraph is an extract recorded under that same id (its hash, as a reader line's
    quote_sha256 must be), or a whole text recorded under the id, or a whole paragraph of one; anything shorter
    carries a visible cut. Cut, its runs stand in one paragraph of such a text as whole words, in order, without
    overlap, each at least PAGE_RUN_MIN_WORDS words; an edge with no marked cut is the paragraph's own edge; and no
    cut removes a negation."""
    if records is None:
        return [f"{spec.source_id}: no records were given to hold the page to"]
    if spec.source_id not in records.ids:
        return [f"{spec.source_id}: names no rights-ledger item, transcript or recorded extract"]
    own_hashes = records.extract_hashes.get(spec.source_id, frozenset())
    raw = records.texts.get(spec.source_id, []) + records.extract_texts.get(spec.source_id, [])
    whole = {_ws(t) for t in raw} | {p for t in raw for p in _paragraphs(t)}
    paras = [p for t in raw for p in _paragraphs(t)]
    out = []
    for k, para in enumerate(spec.body):
        if PAGE_CUT not in para:
            if _sha256_text(para) in own_hashes or _ws(para) in whole:
                continue
            out.append(f"{spec.source_id}: paragraph {k + 1} is not the record's words (uncut, it must be an extract "
                       "recorded under the id, or a whole text or paragraph recorded under it; a part carries [\u2026])")
            continue
        if any(len(f.split()) < PAGE_RUN_MIN_WORDS for f in page_fragments(para)):
            out.append(f"{spec.source_id}: paragraph {k + 1} has a run between cuts under {PAGE_RUN_MIN_WORDS} words")
            continue
        why = _cut_problem(para, paras) if page_fragments(para) else "it holds no words"
        if why:
            out.append(f"{spec.source_id}: paragraph {k + 1} is not the record's words ({why})")
    return out
