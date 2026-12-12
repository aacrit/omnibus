#!/usr/bin/env python
"""Orchestrator CLI: the one script that opens a browser and shells out
to ffmpeg. Not part of the fast test gate (the pure-Python coverage is in
`studio/tests/test_graphics_*.py`); it needs `studio/requirements-graphics.txt`
and `playwright install chromium`. Run it directly:

    python -m studio.graphics.render week33 --out D:/omnibus-media/33/graphics \\
        --release 2026-11-16T21:00:00Z --release-nominal
    python -m studio.graphics.render week900 --out D:/omnibus-media/900/graphics --fixture
    python -m studio.graphics.render week<N> --out <dir>    # a v2 episode: episodes/<n>/screenplay.json
    python -m studio.graphics.render regression32 --out D:/omnibus-media/33/graphics/regression-32
    python -m studio.graphics.render framesheet --out <reports dir> [--issue <n>]
    python -m studio.graphics.render infosheet --out <reports dir>    # issue 37's v2 info graphics as stills

`week33` renders the production set from `episodes/33/rundown.json`,
reading every number it checks back from `data/week-33.json`, and writes
`episodes/33/graphics-ledger.json`. `--release` (the airtime the clock
sweeps to) is required; `--release-nominal` marks a pre-release pass whose
clock is not yet clock-true, and the ledger records it so.

`week<N>`, N other than 33 (show bible v2, ticket 4): reads
`episodes/<n>/screenplay.json` as a v2 episode (`render_episode`) and
writes `episodes/<n>/graphics-ledger.json`. `--fixture` renders
`fixtures.EPISODE_V2_FIXTURE` instead (the ticket-4 graphics fixture,
committed at `episodes/900/screenplay.json` for exactly this: a v2
episode to dispatch episode-draft.yml against before issue 35's own
screenplay exists). `render_week33` stays the v1 entry point by name
(not literally removed, so the frozen regression path is never put at
risk by a rename); `render_episode` is the new, generic one every v2
issue - and, eventually, the real one - renders through.

`regression32` shoots the week-32 fixture against the committed G2 mocks
and fails any layer over its pixel-diff threshold. `framesheet` decodes
the first, middle and last frame of every ledgered .mov (of `--issue`,
default 33) and sheets them over a checker.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MOCKS_DIR = ROOT / "design" / "mocks" / "broadcast"
STYLESHEETS = {
    "tokens_css": ROOT / "design" / "tokens.css",
    "frame_css": MOCKS_DIR / "frame.css",
    "graphics_css": Path(__file__).resolve().parent / "graphics.css",
}
# Pages are built with these placeholders, hashed for the ledger, and only
# then given this machine's paths: the template hash is machine-independent.
PLACEHOLDERS = {k: f"@@{k.upper()}@@" for k in STYLESHEETS}

sys.path.insert(0, str(ROOT))

from studio.graphics import (  # noqa: E402
    clean, compose, contrast, countsmatch, data, encode, expected, fixtures, framesheet, geodata, layout, ledger, motion,
    shoot, typeset,
)
from studio.news import graphic as G  # noqa: E402
from studio.news import title as TITLE  # noqa: E402

FPS = motion.FPS
ACTION_SAFE_RIGHT = 1920 - 96   # 16:9 action-safe (5%): a lower third sits over full-bleed picture
LEDGER_PATH = ROOT / "episodes" / "33" / "graphics-ledger.json"

# Week-32 regression: mean absolute per-channel difference (0..255) each
# layer may show against its G2 mock (docs/DECISIONS.md, E6 review fixes).
# 0.05 is about one channel step on 2% of the frame: font hinting noise,
# never a moved, missing or recoloured element.
REGRESSION_THRESHOLDS = {
    "testcard-week": 0.05,
    "testcard-echo": 0.05,
    "flap-board": 0.05,
    "lower-third": 0.05,
    "count-card": 0.05,
    "clock": 0.05,
    "end-board": 0.05,
}
# Review-only copy in a mock that no broadcast layer carries, measured from
# the mock's own DOM and left out of the comparison (the lower third's
# "PD still slot" caption: a real lower third sits over a picture).
REGRESSION_EXCLUDE = {"lower-third": [".slot-label"]}


def inject(template: str) -> str:
    html = template
    for key, placeholder in PLACEHOLDERS.items():
        html = html.replace(placeholder, STYLESHEETS[key].resolve().as_uri())
    return html


def frames_for(seconds: float) -> int:
    return max(1, round(seconds * FPS))


class Run:
    def __init__(self, browser, out_dir: Path):
        self.browser = browser
        self.out_dir = out_dir
        self.entries: list[ledger.LedgerEntry] = []

    def session(self, template: str, *, where: str, transparent: bool = False, check_bias: bool = False, **kw):
        clean.assert_clean(template, where=where)
        clean.assert_no_internal_ids(template, where=where)
        if check_bias:
            # bumper-no-bars (show bible v2, section o): every v2 layer passes this; v1's test card and board
            # legitimately draw the lean spectrum, so this is opt-in, never the shared default.
            clean.assert_no_bias_tokens(template, where=where)
        return shoot.session_html(self.browser, inject(template), transparent=transparent, **kw)

    def emit(self, gid: str, subtype: str, data_ref: str, template: str, frames, *, extra: dict | None = None):
        out_path = self.out_dir / f"{gid}.mov"
        n = encode.encode_prores(frames, out_path)
        self.entries.append(ledger.build_entry(id=gid, subtype=subtype, data_ref=data_ref, template_html=template,
                                               output_path=out_path, frames=n, extra=extra))
        print(f"  {gid:18s} {subtype:12s} {n:5d} frames", flush=True)


def _check(expected_values: list, shown: list, *, where: str) -> None:
    exp = {f"{where}[{i}]": v for i, v in enumerate(expected_values)}
    got = {f"{where}[{i}]": v for i, v in enumerate(shown)}
    if len(shown) != len(expected_values):
        raise countsmatch.CountsMismatch([f"{where}: record has {len(expected_values)} numerals, page shows {len(shown)}"])
    countsmatch.assert_counts_match(exp, got)


def render_week33(out_dir: Path, *, release: str, release_nominal: bool) -> list[ledger.LedgerEntry]:
    load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))  # noqa: E731
    week = load("data/week-33.json")
    rundown = load("episodes/33/rundown.json")
    echo_pick = load("episodes/33/echo-pick.json")
    rights = load("episodes/33/rights-ledger.json")
    issue = week["issue"]
    clock = data.clock_spec_for_release(data.parse_release(release), nominal=release_nominal)
    rung_labels = layout.load_lean_label_text()
    out_dir.mkdir(parents=True, exist_ok=True)
    PH = PLACEHOLDERS

    with shoot.chromium() as browser:
        run = Run(browser, out_dir)

        # ---- test cards --------------------------------------------------
        for tc in data.all_testcards(rundown, issue=issue):
            t = typeset.testcard_html(tc, **PH)
            with run.session(t, where=f"testcard-{tc.subtype}") as shot:
                if tc.bars:
                    shown = [shot.text(f'.tc-count[data-rung="{r}"]') for r in layout.RUNGS]
                    _check(expected.testcard_bars(week, tc.subtype), shown, where=f"testcard-{tc.subtype} bars")
                    cap = expected.testcard_caption_counts(week, tc.subtype)
                    _check(list(cap.values()), expected.numerals_in(shot.text('[data-count="caption"]')),
                           where=f"testcard-{tc.subtype} caption")
                png = shot.screenshot()
            run.emit(f"testcard-{tc.subtype}", "testcard", f"rundown:{tc.subtype} testcard; week:bars", t,
                     compose.step_frames(compose.load_rgba(png), frames_for(tc.hold_s)))

        # ---- framings board ----------------------------------------------
        board = data.board_spec(rundown, week, issue=issue, rung_labels=rung_labels)
        shown_rows: list[tuple[str, str]] = []
        for i, (rows, untitled) in enumerate(typeset.board_pages(board)):
            kw = dict(head_left=board.head_left, head_right=board.head_right, page_index=i, untitled=untitled,
                      rung_labels=rung_labels, **PH)
            t = typeset.board_page_html(rows, **kw)
            t_base = typeset.board_page_html(rows, rows_hidden=True, **kw)
            with run.session(t, where=f"board-{i + 1}") as shot:
                n_rows = shot.count(".brow")
                boxes = [(shot.box(f'.brow[data-row="{j}"] .flap-block'), shot.box(f'.brow[data-row="{j}"] .outlet'))
                         for j in range(n_rows)]
                for j, row in enumerate(rows):
                    shown_rows.append((row.rung, shot.text(f'.brow[data-row="{j}"] .outlet')))
                for rung, names in untitled.items():
                    got = shot.texts(".untitled-line .outlet")
                    if got != names:
                        raise countsmatch.CountsMismatch([f"board-{i + 1}: untitled {rung} shows {got}, record {names}"])
                    ubox = shot.box(".untitled-line .outlet")
                    mark_x = 240 + 144 + layout.rung_center_x(layout.RUNGS.index(rung))
                    if abs(ubox[0] + ubox[2] / 2 - mark_x) > 1.5:
                        raise ValueError(f"board-{i + 1}: {names} is not centred under its {rung} rung mark")
                for card, outlet in boxes:
                    if card[0] < 240 + 144 or card[0] + card[2] > 240 + 1296 or card[1] + card[3] > 868:
                        raise ValueError(f"board-{i + 1}: row card {card} leaves the title-safe rows area")
                full = compose.load_rgba(shot.screenshot())
            with run.session(t_base, where=f"board-{i + 1}-base") as shot:
                base = compose.load_rgba(shot.screenshot())
            hold = frames_for(3.0 * len(rows))
            run.emit(f"board-page-{i + 1}", "board", "rundown:the-weight.beats[weight-board]; week:lead.board", t,
                     compose.flap_frames(base, full, boxes, hold_frames=hold),
                     extra={"rows": len(rows), "untitled": untitled, "hold_s": hold / FPS})
        want_rows = expected.board_rows(week)
        if shown_rows != want_rows:
            raise countsmatch.CountsMismatch([f"board rows {shown_rows} != week lead.board {want_rows}"])

        # ---- lower thirds --------------------------------------------------
        for lt in data.lower_thirds(rundown, echo_pick):
            # Two self-heal passes, each measured for real: move the dot
            # label above the rule first (cheapest, least visible change);
            # if a long place name alone still crosses action-safe (spec
            # 3.5), redraw tier 1/2 at the compact face
            # (typeset.lower_third_html(..., compact=True)) and remeasure.
            # Only raise once both have been tried.
            for compact in (False, True):
                t = typeset.lower_third_html(lt, compact=compact, **PH)
                with run.session(t, where=lt.id, transparent=True) as shot:
                    box = shot.union_box(".lt")
                    if box[0] + box[2] > ACTION_SAFE_RIGHT:
                        shot.evaluate("document.querySelector('.lt-dot-label').classList.add('above')")
                        shoot._settle(shot.page)
                        box = shot.union_box(".lt")
                    fits = box[0] + box[2] <= ACTION_SAFE_RIGHT
                    if fits or compact:
                        if not fits:
                            raise ValueError(f"{lt.id}: lower third ends at x {box[0] + box[2]}, "
                                              f"past action-safe {ACTION_SAFE_RIGHT}")
                        label = shot.text(".lt-dot-label")
                        if label != " · ".join(lt.dot_labels):
                            raise ValueError(f"{lt.id}: dot label {label!r}")
                        styles = shot.evaluate("""() => { const cs = getComputedStyle(document.querySelector('.lt-dot-label'));
                            return [cs.color, cs.backgroundColor]; }""")
                        dot_contrast = contrast.label_contrast(*styles)
                        if not dot_contrast["ok"]:
                            raise ValueError(f"{lt.id}: dot label contrast {dot_contrast['by_plate']} is under "
                                             f"{contrast.AA}:1 over the bright or the dark plate")
                        static = compose.load_rgba(shot.screenshot())
                        break
            frames = (f for seq in (compose.wipe_frames(static, box), compose.step_frames(static, frames_for(3.5)))
                      for f in seq)
            run.emit(lt.id, "lower-third", f"rundown:the-echo.beats[{lt.id[3:]}]; echo-pick", t, frames,
                     extra={"dot_labels": list(lt.dot_labels), "wipe_box": list(box), "compact": compact,
                            "dot_label_contrast": dot_contrast["by_plate"]})

        # ---- count cards ---------------------------------------------------
        weight_date = data.as_of_line(week["as_of"])
        for cc in data.all_count_cards(rundown, week, echo_pick, issue=issue):
            t = typeset.count_card_html(cc, **PH)
            with run.session(t, where=cc.id) as shot:
                heroes, contexts = shot.texts(".hero-num"), shot.texts(".context")
                shown = [n for h, c in zip(heroes, contexts) for n in expected.numerals_in(h) + expected.numerals_in(c)]
                _check(expected.count_card_numbers(week, echo_pick, cc.id), shown, where=cc.id)
                date_shown = shot.text(".count-date")
                if cc.id != "cw-4" and date_shown != weight_date:
                    raise ValueError(f"{cc.id}: date line {date_shown!r} != {weight_date!r}")
                png = shot.screenshot()
            hold = frames_for(cc.hold_s)
            run.emit(cc.id, "count-card", "week:lead.claim" if cc.id != "cw-4" else "echo-pick:counts_on_screen", t,
                     compose.step_frames(compose.load_rgba(png), hold),
                     extra={"words": cc.words, "hold_s": round(hold / FPS, 3)})

        # ---- day lean bars ---------------------------------------------------
        for i, db in enumerate(data.day_bars(rundown), start=1):
            if list(db.bars) != list(expected.resolve(week, db.bars_field)):
                raise countsmatch.CountsMismatch([f"day-bars-{i}: rundown bars {db.bars} != week {db.bars_field}"])
            t = typeset.day_bars_html(db, **PH)
            with run.session(t, where=f"day-bars-{i}") as shot:
                _check([expected.day_bar_placed(week, db.bars_field)],
                       expected.numerals_in(shot.text('[data-count="caption"]')), where=f"day-bars-{i} caption")
                png = shot.screenshot()
            run.emit(f"day-bars-{i}", "day-bars", f"week:{db.bars_field}", t,
                     compose.step_frames(compose.load_rgba(png), frames_for(2.0)))

        # ---- clock: dial layer and a separate second-hand layer ------------
        angles = layout.sweep_hand_angles(clock.hour, clock.minute, clock.second)
        seconds = layout.sweep_second_angles(clock.second)
        if [a["second"] for a in angles] != [round(s, 4) for s in seconds] or seconds[180] != 0:
            raise ValueError("the second hand's sweep does not end at 12 on frame 180")
        layers = {}
        for name, parts in (("base", {"base"}), ("hour", {"hour"}), ("minute", {"minute"}), ("second", {"second"})):
            t = typeset.clock_html(clock, parts=frozenset(parts), at_zero=True, **PH)
            with run.session(t, where=f"clock-{name}", transparent=(name != "base")) as shot:
                if name == "base" and shot.text(".clock-date") != clock.date_line:
                    raise ValueError(f"clock date line {shot.text('.clock-date')!r} != {clock.date_line!r}")
                layers[name] = (t, compose.load_rgba(shot.screenshot()))
        extra = {"release": clock.release, "release_nominal": clock.release_nominal, "airtime_frame": 180}
        run.emit("clock-dial", "clock", "release", layers["base"][0],
                 compose.clock_dial_frames(layers["base"][1], layers["hour"][1], layers["minute"][1], angles,
                                           typeset.CLOCK_PIVOT), extra=extra)
        run.emit("clock-second-hand", "clock", "release", layers["second"][0],
                 compose.second_hand_frames(layers["second"][1], seconds, typeset.CLOCK_PIVOT), extra=extra)

        # ---- credits: one tall strip, measured, rolled 3 px a frame --------
        credits = data.credits_spec(rundown, rights, week)
        t = typeset.credits_html(credits, **PH)
        with run.session(t, where="credits") as shot:
            if shot.texts(".credit-line") != list(credits.lines):
                raise ValueError("credits: the strip's lines differ from the spec's")
            height = math.ceil(shot.evaluate("document.querySelector('.frame').getBoundingClientRect().height"))
            if height > 16000:
                raise ValueError(f"credits strip {height} px is too tall to shoot in one piece")
            shot.page.set_viewport_size({"width": 1920, "height": height})
            shoot._settle(shot.page)
            strip = compose.load_rgba(shot.screenshot())
        if strip.height != height:
            raise ValueError(f"credits strip shot {strip.height} px, measured {height} px")
        run.emit("credits", "credits",
                 "rights-ledger:items[].credit, items[].disclosure; rundown:voices, credits.disclosures", t,
                 compose.credits_roll_frames(strip, 1080), extra={"strip_px": height, "lines": len(credits.lines)})

        # ---- end board -------------------------------------------------------
        eb = data.end_board_spec(week)
        t = typeset.end_board_html(eb, **PH)
        with run.session(t, where="end-board") as shot:
            line = shot.text(".endline")
            if "CC BY-SA 4.0" not in line or str(week["issue"]) not in line:
                raise ValueError(f"end board line {line!r}")
            png = shot.screenshot()
        run.emit("end-board", "end-board", "week:issue, week_start", t,
                 compose.step_frames(compose.load_rgba(png), frames_for(4.0)))

        # ---- title typed-paper macro ----------------------------------------
        tm = data.title_macro_spec(rundown)
        rows = typeset.title_rows(tm)
        t = typeset.title_macro_html(tm, **PH)
        with run.session(t, where="title-macro") as shot:
            if not shot.evaluate("document.fonts.check('43px \"IBM Plex Mono\"')"):
                raise RuntimeError("IBM Plex Mono did not load for the title macro")
            cap = shot.evaluate("""() => { const el = document.querySelector('.macro-row span');
                const cs = getComputedStyle(el); const c = document.createElement('canvas').getContext('2d');
                c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
                return c.measureText('H').actualBoundingBoxAscent; }""")
            if cap < 28:
                raise ValueError(f"title macro cap height {cap:.1f} px is under 28 px at 1080p")
            shown = [shot.text(f'.macro-row[data-row="{i}"] span') for i in range(len(rows))]
            if shown != rows:
                raise ValueError("title macro rows are not verbatim")
            _check(expected.title_source_counts(week),
                   [m for r in shown for m in re.findall(r"^\w{3} \d\d \w{3}\s+(\d+) SRC", r)],
                   where="title SRC")
            boxes, advances = [], []
            for i in range(len(rows)):
                rx, ry, rw, rh = shot.box(f'.macro-row[data-row="{i}"]')
                sx, _, sw, _ = shot.box(f'.macro-row[data-row="{i}"] span')
                boxes.append((sx, ry, sw, rh))
                advances.append(shot.char_right_edges(f'.macro-row[data-row="{i}"] span'))
            full = compose.load_rgba(shot.screenshot())
        run.emit("title-macro", "title-macro", "rundown:title.title_lines, strike", t,
                 compose.typed_paper_frames(full, rows, boxes, advances, tm.rate_cps, total_s=tm.print_window_s),
                 extra={"rate_cps": tm.rate_cps, "platen_ms": 60, "cap_height_px": round(cap, 1),
                        "print_window_s": tm.print_window_s})

    return run.entries


# ===========================================================================
# v2 (show bible v2, ticket 4): a generic graphics driver.
# render_week33 above is V1 ONLY (frozen, issue 33) and unchanged.
# ===========================================================================

def graphics_shots(rundown: dict) -> list[dict]:
    """Every v2 graphic a screenplay's (or any screenplay-shaped dict's) parts carry, in document order: a
    part's `shots` (full-frame, `graphic.OVERLAY_SUBTYPES` excluded) and its `text` elements (the overlay
    subtypes), each tagged with its part id and segment, and whether it is the part's first shot (a bumper is
    the first shot of the segment it opens; schema.graphic_problems checks the same thing on the screenplay
    side). Pure: no browser, no filesystem; `render_episode` is the only caller that needs either."""
    out = []
    for part in rundown.get("parts") or []:
        if not isinstance(part, dict):
            continue
        part_id, segment = part.get("id"), part.get("segment")
        for i, shot in enumerate(part.get("shots") or []):
            if G.is_graphic(shot):
                out.append({"shot": shot, "part_id": part_id, "segment": segment, "overlay": False, "first": i == 0})
        for text_el in part.get("text") or []:
            if G.is_graphic(text_el):
                out.append({"shot": text_el, "part_id": part_id, "segment": segment, "overlay": True, "first": False})
    return out


#: Subtypes this ticket draws for v2. Every other v2 subtype (clock, count, lower_third's speaker/slate
#: variants, page, credits, end_board) is "kept" per bible i, but wiring it into `render_episode` is a later
#: ticket's job (it needs the rundown/2 normaliser's own data shapes, ticket 2); `render_episode` raises rather
#: than silently skipping one, so a screenplay that names one is never quietly left un-rendered.
V2_SUBTYPES_DRAWN = ("bumper", "locator", "sot_super", "brief_strip", "clock", "lower_third", "credits", "end_board", "page")  # T9c: the last five


def _render_bumper(run: "Run", g: dict, PH: dict) -> None:
    shot, gid = g["shot"], g["shot"]["id"]
    spec = data.bumper_spec(shot, segment=g["segment"])
    t = typeset.bumper_html(spec, **PH)
    hold_s = float(shot.get("dur_s") or 1.8)
    with run.session(t, where=gid, check_bias=True) as page:
        check_week_line(page, spec.week_line, where=gid)
        png = page.screenshot()
    run.emit(gid, "bumper", f"shows.lines[{g['segment']}]", t,
             compose.step_frames(compose.load_rgba(png), frames_for(hold_s)),
             extra={"segment": spec.segment, "word": spec.word})


def check_week_line(page, week_line: str, *, where: str) -> None:
    """The bumper's week line keeps its own spacing (``ISSUE 37   30 NOV TO 6 DEC 2026``): SVG collapses a run of
    spaces unless the <text> preserves it, so the drawn line is measured, not just its DOM text."""
    n = page.evaluate("document.querySelector('.tc-line').getNumberOfChars()")
    if n != len(week_line):
        raise ValueError(f"{where}: the bumper's week line draws {n} characters, not {len(week_line)} "
                         f"({week_line!r}): its spacing collapsed")


# ---- v2 information graphics (design/spec-info-graphics.md) ------------------------------------------------------

TITLE_SAFE = (192, 108, 1728, 972)      # 16:9 title-safe (10%): x0, y0, x1, y1
PLATE_LEFT, PLATE_BOTTOM = 192, 972


V2_FACES = ('600 56px "Playfair Display"', 'italic 600 56px "Playfair Display"', '700 44px "Inter"',
            '600 24px "Barlow Condensed"', '400 24px "IBM Plex Mono"')


def read_back(page, spec, *, where: str) -> None:
    """Each v2 graphic's drawn text equals its spec (`typeset.v2_texts`), read from the real page, the way the
    page renderer holds its paragraphs: a graphic that does not show the record's words is refused."""
    # The four faces, loaded, or the frame is refused: a fallback face is not the house type (a first sheet of
    # these frames drew Barlow's caps in a system sans before this check).
    loaded = page.evaluate("""(faces) => Promise.all(faces.map(f => document.fonts.load(f)))
        .then(() => faces.filter(f => !document.fonts.check(f)))""", list(V2_FACES))
    if loaded:
        raise RuntimeError(f"{where}: faces not loaded: {loaded}")
    bad = []
    for sel, want in typeset.v2_texts(spec).items():
        got = page.text(sel)
        if got != want:
            bad.append(f"{sel} shows {got!r}, not {want!r}")
    if bad:
        raise ValueError(f"{where}: " + "; ".join(bad))


def _layer(page, body_cls: str, *, on: str | None = None):
    """One layer of the settled page: `body_cls` (graphics.css's layer rules) set on <body>, `on` (a selector)
    marked as the one element of its kind shown; every other pixel transparent."""
    page.evaluate("""([cls, on]) => {
        document.body.className = 'overlay ' + cls;
        document.querySelectorAll('.on').forEach(e => e.classList.remove('on'));
        if (on) document.querySelector(on).classList.add('on'); }""", [body_cls, on])
    shoot._settle(page.page)
    return compose.load_rgba(page.screenshot())


def _card_hold_s(shot: dict, gid: str) -> float:
    hold_s = float(shot["end_s"]) - float(shot["start_s"])
    if hold_s <= 0:
        raise ValueError(f"{gid}: end_s must be after start_s")
    return hold_s


def shoot_card(run: "Run", t: str, spec, *, gid: str, labelled: bool) -> dict:
    """Typesets a card, reads its text back, holds its plate to 16:9 title-safe (x 192, bottom on y 972) and its
    marks inside action-safe, and shoots its layers: the whole card (`static`), the plate with its dot, each
    line, the label. Returns them with the label's box and the card's union box."""
    with run.session(t, where=gid, transparent=True, check_bias=True) as page:
        read_back(page, spec, where=gid)
        px, py, pw, ph = page.box(".v2-plate")
        if px != PLATE_LEFT or py + ph != PLATE_BOTTOM:
            raise ValueError(f"{gid}: the plate sits at x {px}, bottom {py + ph}; spec 2.1 puts it at x "
                             f"{PLATE_LEFT}, bottom {PLATE_BOTTOM}")
        box = page.union_box(".v2-plate")
        if box[0] + box[2] > ACTION_SAFE_RIGHT:
            raise ValueError(f"{gid}: the card ends at x {box[0] + box[2]}, past action-safe {ACTION_SAFE_RIGHT}")
        static = compose.load_rgba(page.screenshot())
        n = page.count(".v2-line")
        label_box = page.box(".v2-dot-label") if labelled else None
        layers = {"plate": _layer(page, "layer-plate"),
                  "lines": [_layer(page, "layer-line", on=f'.v2-line[data-line="{i}"]') for i in range(n)],
                  "label": _layer(page, "layer-label") if labelled else None}
    return dict(layers, static=static, box=box, label_box=label_box)


def _emit_card(run: "Run", gid: str, subtype: str, t: str, card: dict, hold_s: float, *, extra: dict) -> None:
    labelled = card["label"] is not None
    frames = compose.card_frames(card["plate"], card["lines"], n_frames=frames_for(hold_s), label=card["label"],
                                 label_box=card["label_box"], label_at_s=motion.LABEL_OPEN_S if labelled else None)
    run.emit(gid, subtype, "shows.lines", t, frames,
             extra=dict(extra, motion="rise, settle-out" + (", ink-reveal" if labelled else ""), box=list(card["box"])))


def _render_lower_third(run: "Run", g: dict, PH: dict, ctx: dict) -> None:
    """A v2 slate (``variant: slate`` or ``echo-slate``, spec 3): the place in Playfair sentence case and the date
    from the shot's one ``shows.lines`` entry (``PLACE · DATE``), the dot labelled by the shot's ``dot_label``
    (else ``drawn``). Spec 3's self-heals, each measured for real: the label grows above the dot, then the place
    steps to 44 px; past that the shot is refused. A speaker lower third is not drawn here: it raises."""
    shot, gid = g["shot"], g["shot"]["id"]
    if shot.get("variant") not in ("slate", "echo-slate"):
        raise NotImplementedError(f"{gid}: lower_third variant {shot.get('variant')!r} (only the slates are drawn)")
    spec = data.slate_spec(shot)
    hold_s = _card_hold_s(shot, gid)
    last = None
    for compact, above in ((False, False), (False, True), (True, True)):
        t = typeset.slate_html(spec, compact=compact, label_above=above, **PH)
        try:
            card = shoot_card(run, t, spec, gid=gid, labelled=True)
        except ValueError as e:
            if "past action-safe" not in str(e):
                raise
            last = e
            continue
        _emit_card(run, gid, "lower_third", t, card, hold_s,
                   extra={"compact": compact, "label_above": above, "dot_label": spec.dot_label})
        return
    raise ValueError(f"{last}; even at 44 px with the label above the dot. Shorten the place to the record's own "
                     "shorter form (spec 3)")


def _render_sot_super(run: "Run", g: dict, PH: dict) -> None:
    shot, gid = g["shot"], g["shot"]["id"]
    spec = data.sot_super_spec(shot)
    t = typeset.sot_super_html(spec, **PH)
    card = shoot_card(run, t, spec, gid=gid, labelled=False)
    _emit_card(run, gid, "sot_super", t, card, _card_hold_s(shot, gid), extra={"role_only": spec.name is None})


def _render_brief_strip(run: "Run", g: dict, PH: dict) -> None:
    shot, gid = g["shot"], g["shot"]["id"]
    spec = data.brief_strip_spec(shot, position=g.get("position"))
    t = typeset.brief_strip_html(spec, **PH)
    card = shoot_card(run, t, spec, gid=gid, labelled=False)
    _emit_card(run, gid, "brief_strip", t, card, _card_hold_s(shot, gid),
               extra={"position": list(spec.position) if spec.position else None})


def brief_positions(graphics: list[dict], rundown2: dict | None, desk: dict | None) -> dict:
    """Each brief strip's position in the briefs' run (spec 6: ``8 / 10``), by shot id; a strip in the tease has
    none. With the episode's rundown/2, a strip's brief is the one whose desk headline names the strip's place
    (refused when no single brief does), its position that brief's place in ``briefs_order``; and with the desk,
    the strip's date must be the printed row's that names the place and carries that headline, never the
    thread's first day (`data.brief_strip_date`). Without a rundown/2 the strips are counted in order."""
    strips = [g for g in graphics if g["shot"].get("subtype") == "brief_strip" and g.get("segment") == "briefs"]
    out = {}
    for k, g in enumerate(strips):
        spec = data.brief_strip_spec(g["shot"])
        gid = g["shot"].get("asset") or g["shot"].get("id")
        if rundown2 is None:
            out[gid] = (k + 1, len(strips))
            continue
        hit = data.brief_story(rundown2, spec.place)
        if hit is None:
            raise ValueError(f"{gid}: the strip's place {spec.place!r} names no single brief in the rundown's "
                             "briefs_order; a strip is placed and dated by its brief, never by guess")
        story, position = hit
        out[gid] = position
        if desk is None:
            raise ValueError(f"{gid}: the strip's date can only be held to its printed row with the episode's "
                             "desk.json, and there is none: a strip is never dated unchecked")
        want = data.brief_strip_date(data.desk_rows(desk, story), headline=story.get("desk_title") or "",
                                     place=spec.place)
        if " ".join(spec.date.upper().split()) != want:
            raise ValueError(f"{gid}: the strip is dated {spec.date!r}; the printed row that names "
                             f"{spec.place!r} and carries the brief's headline is {want}")
    return out


LOCATOR_LAYERS = ("layer-map-ring", "layer-map-hero", "layer-map-countries", "layer-map-fixed")


def pushed_box(box: tuple, *, zoom: float = motion.ROSTRUM_ZOOM, w: int = 1920, h: int = 1080) -> tuple:
    """Where `box` lands once the rostrum has pushed to `zoom` about the frame's centre."""
    x, y, bw, bh = box
    return (round(w / 2 + (x - w / 2) * zoom), round(h / 2 + (y - h / 2) * zoom), round(bw * zoom), round(bh * zoom))


def _boxes_problems(boxes: dict, *, where: str) -> list[str]:
    """Every label inside 16:9 title-safe, and no two overlapping."""
    out = []
    for name, (x, y, w, h) in boxes.items():
        if x < TITLE_SAFE[0] or y < TITLE_SAFE[1] or x + w > TITLE_SAFE[2] or y + h > TITLE_SAFE[3]:
            out.append(f"{where}: the {name} label {(x, y, w, h)} leaves 16:9 title-safe {TITLE_SAFE}")
    names = list(boxes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            (ax, ay, aw, ah), (bx, by, bw, bh) = boxes[a], boxes[b]
            if ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah:
                out.append(f"{where}: the {a} and {b} labels overlap; place a country's name with "
                           "locator.countries[].at")
    return out


def _render_locator(run: "Run", g: dict, PH: dict) -> None:
    """Spec 5: the map with Natural Earth land, typeset whole and read back; its marks (ring, hero, country
    names) shot apart from the base so `mark` can bring them in after the rostrum's push. Every label inside
    title-safe, and no two overlap."""
    shot, gid = g["shot"], g["shot"]["id"]
    spec = data.locator_spec(shot)
    t = typeset.locator_html(spec, **PH)
    hold_s = float(shot.get("dur_s") or 4.0)
    push_start, push_end = spec.push_s
    if push_end + motion.MARK_S > hold_s:
        raise ValueError(f"{gid}: the push ends at {push_end} s and the mark takes {motion.MARK_S:.2f} s, past the "
                         f"shot's {hold_s} s hold")
    with run.session(t, where=gid, check_bias=True) as page:
        read_back(page, spec, where=gid)
        boxes = {"hero": page.box(".v2-map-place.hero"), "scale": page.union_box(".v2-scale"),
                 "source": page.box(".v2-source")}
        for i, el in enumerate(page.page.query_selector_all(".country")):
            b = el.bounding_box()
            boxes[f"country {i}"] = (round(b["x"]), round(b["y"]), round(b["width"]), round(b["height"]))
        if len(spec.places) > 1:
            boxes["second"] = page.box(".v2-map-place.second")
        # Every label but the scale and source rides the push: hold it where it lands on the settled frame.
        boxes = {k: (v if k in ("scale", "source") else pushed_box(v)) for k, v in boxes.items()}
        problems = _boxes_problems(boxes, where=gid)
        if problems:
            raise ValueError("; ".join(problems))
        ring = page.box(".mark-ring .ring")
        base = _layer(page, "layer-map-base")
        page.transparent = True
        marks = [_layer(page, cls) for cls in LOCATOR_LAYERS]
        page.transparent = False
    centre = (ring[0] + ring[2] / 2, ring[1] + ring[3] / 2)
    run.emit(gid, "locator", "shot.locator; Natural Earth (geodata.VENDORED)", t,
             compose.locator_frames(base, *marks, ring_centre=centre, hold_s=hold_s, push_start_s=push_start,
                                    push_end_s=push_end),
             extra={"places": [p.name for p in spec.places], "countries": [c.adm0 for c in spec.countries],
                    "scale_km": spec.scale_km, "push_s": list(spec.push_s), "sources": list(spec.sources),
                    "geodata": geodata.load()["provenance"]["commit"], **data.locator_attribution(spec)})


# ---------------------------------------------------------------------------
# T9c: the v1 subtypes a v2 screenplay still names (clock, lower_third, credits, end_board) and the title macro,
# drawn by the v1 typesetters and motion presets unchanged; only their inputs are read from the v2 screenplay (the
# shot's own `shows`, its `roll`, the screenplay's issue, the rundown/2's slugs, the rights ledger). render_week33
# above is untouched: issue 33's frozen path never runs this code.
# ---------------------------------------------------------------------------

def v2_release(play: dict) -> tuple[str, bool]:
    """The airtime the v2 clock sweeps to, and whether it is nominal: the Monday 21:00 UTC after the edition's
    cutoff (bible b: the programme airs Monday 21:00 UTC), always nominal here; clock-true is the release's lint."""
    from datetime import datetime, timedelta, timezone
    edition = (play.get("news") or {}).get("edition") or {}
    cut = datetime.fromisoformat(str(edition.get("cutoff_utc") or play["as_of"]).replace("Z", "+00:00"))
    cut = cut.astimezone(timezone.utc)
    d = (cut + timedelta(days=(0 - cut.weekday()) % 7)).replace(hour=21, minute=0, second=0, microsecond=0)
    if d <= cut:
        d += timedelta(days=7)
    return d.strftime("%Y-%m-%dT%H:%M:%SZ"), True


def _render_clock(run: "Run", g: dict, PH: dict, ctx: dict) -> None:
    """The v1 clock (3.9), its dial and second hand composited into one layer (a v2 screenplay plays one)."""
    gid = g["shot"]["id"]
    release, nominal = ctx["release"]
    clock = data.clock_spec_for_release(data.parse_release(release), nominal=nominal)
    angles = layout.sweep_hand_angles(clock.hour, clock.minute, clock.second)
    seconds = layout.sweep_second_angles(clock.second)
    if [a["second"] for a in angles] != [round(x, 4) for x in seconds] or seconds[180] != 0:
        raise ValueError(f"{gid}: the second hand's sweep does not end at 12 on frame 180")
    layers = {}
    for name in ("base", "hour", "minute", "second"):
        t = typeset.clock_html(clock, parts=frozenset({name}), at_zero=True, **PH)
        with run.session(t, where=f"{gid}-{name}", transparent=(name != "base"), check_bias=True) as shot:
            if name == "base" and shot.text(".clock-date") != clock.date_line:
                raise ValueError(f"{gid}: clock date line {shot.text('.clock-date')!r} != {clock.date_line!r}")
            layers[name] = (t, compose.load_rgba(shot.screenshot()))
    dial = compose.clock_dial_frames(layers["base"][1], layers["hour"][1], layers["minute"][1], angles,
                                     typeset.CLOCK_PIVOT)
    hand = compose.second_hand_frames(layers["second"][1], seconds, typeset.CLOCK_PIVOT)

    def frames():
        for d, h in zip(dial, hand):
            d.alpha_composite(h)
            yield d
    run.emit(gid, "clock", "release", layers["base"][0], frames(),
             extra={"release": clock.release, "release_nominal": clock.release_nominal, "airtime_frame": 180})


def _render_credits(run: "Run", g: dict, PH: dict, ctx: dict) -> None:
    """The v1 credits roll (3.11): the shot's own ``roll``, then the ``disclosure`` of every rights-ledger item the
    screenplay cites (the DoW non-endorsement line whenever a DVIDS item airs) that the roll does not already carry.
    An item in the ledger that no shot, line or cue cites is not credited."""
    shot, gid = g["shot"], g["shot"]["id"]
    lines = list(shot.get("roll") or [])
    if not lines:
        raise ValueError(f"{gid}: a v2 credits graphic states its roll")
    cited = ctx.get("cited") or set()
    for item in (ctx.get("rights") or {}).get("items") or []:
        if item.get("disclosure") and item.get("id") in cited and item["disclosure"] not in lines:
            lines.append(item["disclosure"])
    spec = data.CreditsSpec(lines=tuple(lines))
    t = typeset.credits_html(spec, **PH)
    with run.session(t, where=gid, check_bias=True) as page:
        shown = page.texts(".credit-line")
        if [x.upper() for x in shown] != [x.upper() for x in lines]:
            raise ValueError(f"{gid}: the strip's lines differ from the roll")
        height = math.ceil(page.evaluate("document.querySelector('.frame').getBoundingClientRect().height"))
        if height > 16000:
            raise ValueError(f"{gid}: credits strip {height} px is too tall to shoot in one piece")
        page.page.set_viewport_size({"width": 1920, "height": height})
        shoot._settle(page.page)
        strip = compose.load_rgba(page.screenshot())
    run.emit(gid, "credits", "roll; rights-ledger:items[].disclosure", t, compose.credits_roll_frames(strip, 1080),
             extra={"strip_px": height, "lines": len(lines)})


def _render_end_board(run: "Run", g: dict, PH: dict, ctx: dict) -> None:
    """The v1 end board (3.12): the screenplay's issue and year."""
    shot, gid = g["shot"], g["shot"]["id"]
    eb = data.end_board_spec({"issue": ctx["issue"], "week_start": ctx["as_of"][:10]})
    t = typeset.end_board_html(eb, **PH)
    with run.session(t, where=gid, check_bias=True) as page:
        line = page.text(".endline")
        if "CC BY-SA 4.0" not in line or str(ctx["issue"]) not in line:
            raise ValueError(f"{gid}: end board line {line!r}")
        png = page.screenshot()
    run.emit(gid, "end_board", "issue, as_of", t,
             compose.step_frames(compose.load_rgba(png), frames_for(float(shot.get("dur_s") or 4.0))))


PAGE_BODY_PX = (40, 36, 32, 29, 26)      # the body steps down until the sheet holds every word; never cut


def _render_page(run: "Run", g: dict, PH: dict, ctx: dict) -> None:
    """A primary document typeset verbatim (``data.page_spec``): the body stepped down through PAGE_BODY_PX until
    the sheet holds it, refused when it never does (a word is never cut); every paragraph read back from the page
    and held to the screenplay's words, which ``data.page_record_problems`` first holds to the record itself (an
    extract's hash, or a text recorded under the source id); a page whose words are not the record's is refused
    before any browser work. Held for the shot's length: the engine's tour moves over it."""
    shot, gid = g["shot"], g["shot"]["id"]
    spec = data.page_spec(shot)
    problems = data.page_record_problems(spec, ctx.get("records"))
    if problems:
        raise ValueError(f"{gid}: refused: " + "; ".join(problems))
    png = t = None
    for px in PAGE_BODY_PX:
        t = typeset.page_html(spec, body_px=px, **PH)
        with run.session(t, where=gid, check_bias=True) as page:
            if page.texts(".pg-para") != list(spec.body):
                raise ValueError(f"{gid}: the page's paragraphs are not the record's words verbatim")
            over = page.evaluate("() => { const b = document.querySelector('.pg-body'); "
                                 "return b.scrollHeight - b.clientHeight; }")
            if over <= 1:
                png = page.screenshot()
                break
    if png is None:
        raise ValueError(f"{gid}: {spec.source_id}'s words do not fit the sheet at {PAGE_BODY_PX[-1]} px: cut the "
                         "passage with a marked cut ([…]) in the screenplay, never on the page")
    run.emit(gid, "page", f"page.source_id:{spec.source_id}", t,
             compose.step_frames(compose.load_rgba(png), frames_for(float(shot.get("dur_s") or 4.0))),
             extra={"source_id": spec.source_id, "body_px": px})


V2_RENDERERS = {"bumper": _render_bumper, "locator": _render_locator, "sot_super": _render_sot_super,
                "brief_strip": _render_brief_strip, "clock": _render_clock, "lower_third": _render_lower_third,
                "credits": _render_credits, "end_board": _render_end_board, "page": _render_page}
V2_NEEDS_CONTEXT = ("clock", "lower_third", "credits", "end_board", "page")
TITLE_STRIKE_CPS = 74.3          # the v1 macro's strike rate (E6 review, 3.2)


def title_spec(play: dict, rundown2: dict | None, echo: dict | None = None):
    """(shot, TitleMacroSpec) for the title part's drawn macro, or None when the screenplay has none. Ticket 7:
    the lines drawn are the recompositor's own (``studio.news.title.recompose(rundown2, echo)``: the packages in
    rank order, the two segment lines, and the week line), the one source of title text. The screenplay's shot must
    state exactly the same ``title_lines`` and ``week_line`` (``title.drawn_mismatches``, the comparison the
    ``title-lines-from-rundown`` lint blocks on), so a stale screenplay is refused here as well as by the lint;
    a rundown the title cannot be built from (a story with no slug or place yet) raises too."""
    shot = TITLE.title_shot(TITLE.title_part(play))
    if shot is None:
        return None
    want = TITLE.recompose(rundown2 or {}, echo)
    bad = TITLE.drawn_mismatches(shot, want)
    if bad:
        raise ValueError(f"{shot.get('id')}: the title is not the rundown's: "
                         + "; ".join(f"{field} is {got!r}, the recompositor's is {w!r}" for field, w, got in bad)
                         + " (python -m studio.news.title <episode> --write rebuilds it)")
    return shot, data.TitleMacroSpec(lines=tuple(want["title_lines"]), week_line=want["week_line"],
                                     rate_cps=layout.check_strike_rate(TITLE_STRIKE_CPS),
                                     print_window_s=float(shot.get("dur_s") or 0) or None)


def _render_title(run: "Run", shot: dict, tm, PH: dict) -> None:
    """The v1 typed-paper macro (3.2) from ``tm``: the same typesetting, measures and motion as week 33's."""
    gid = shot.get("asset") or shot["id"]
    rows = typeset.title_rows(tm)
    # The DOM check below compares the page to these rows, so the rows themselves must be the title's lines: when
    # no line needs wrapping, every row but the week line is a line, character for character (the segment lines'
    # three-column indent included).
    if all(len(ln) <= tm.columns for ln in tm.lines) and rows[:-1] != list(tm.lines):
        raise ValueError(f"{gid}: title macro rows {rows[:-1]} are not the title's lines {list(tm.lines)}")
    t = typeset.title_macro_html(tm, **PH)
    with run.session(t, where=gid, check_bias=True) as page:
        if not page.evaluate("document.fonts.check('43px \"IBM Plex Mono\"')"):
            raise RuntimeError("IBM Plex Mono did not load for the title macro")
        if [page.text(f'.macro-row[data-row="{i}"] span') for i in range(len(rows))] != rows:
            raise ValueError(f"{gid}: title macro rows are not verbatim")
        boxes, advances = [], []
        for i in range(len(rows)):
            _, ry, _, rh = page.box(f'.macro-row[data-row="{i}"]')
            sx, _, sw, _ = page.box(f'.macro-row[data-row="{i}"] span')
            boxes.append((sx, ry, sw, rh))
            advances.append(page.char_right_edges(f'.macro-row[data-row="{i}"] span'))
        full = compose.load_rgba(page.screenshot())
    run.emit(gid, "title_macro", "rundown:stories[].slug, place; title week_line", t,
             compose.typed_paper_frames(full, rows, boxes, advances, tm.rate_cps, total_s=tm.print_window_s),
             extra={"rate_cps": tm.rate_cps, "print_window_s": tm.print_window_s})


def _shot_len(shot: dict) -> float:
    """A shot's length: its ``dur_s``, else ``end_s`` minus ``start_s``, else 0."""
    if shot.get("dur_s") is not None:
        return float(shot["dur_s"])
    if shot.get("end_s") is not None:
        return float(shot["end_s"]) - float(shot.get("start_s") or 0.0)
    return 0.0


def cited_ids(play: dict, rights: dict | None) -> set:
    """The rights-ledger item ids the screenplay cites: an id that appears as a whole token in any of its strings
    (the rule scripts/lib/draft-outputs.mjs citedIn applies)."""
    ids = {str(i["id"]) for i in (rights or {}).get("items") or [] if isinstance(i, dict) and i.get("id")}
    if not ids:
        return set()
    strings = []

    def walk(x):
        if isinstance(x, str):
            strings.append(x)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, dict):
            for k, v in x.items():
                strings.append(str(k))
                walk(v)
    walk(play)
    return {i for i in ids if any(re.search(rf"(?<![\w-]){re.escape(i)}(?![\w-])", t) for t in strings)}


def render_episode(rundown: dict, out_dir: Path, *, until_s: float | None = None, rights: dict | None = None,
                   release: tuple[str, bool] | None = None, rundown2: dict | None = None, echo: dict | None = None,
                   records: "data.PageRecords | None" = None, desk: dict | None = None) -> list[ledger.LedgerEntry]:
    """Show bible v2, ticket 4: the generic driver, in place of a per-week function. Drives its graphics list
    straight from `rundown` (a v2 screenplay - episodes/<n>/screenplay.json - or anything shaped like one:
    `graphics_shots` just walks `parts`), typesets and shoots each with Chromium, applies its motion preset, and
    returns one ledger entry per graphic. A subtype not in `V2_RENDERERS` raises `NotImplementedError`, naming it,
    rather than being silently skipped.

    T9c: a graphic's ledger id is its shot's ``asset`` (the graphics plan's item, which the screenplay cites), else
    its shot id; a graphic two shots share is drawn once, for the longest of them (so its frames cover every use).
    ``until_s`` (a check slice) draws only the graphics whose first use starts before it. The title's drawn macro is drawn when ``rundown2`` (the episode's rundown/2) is given.

    The v2 cards (design/spec-info-graphics.md): a screenplay whose cards sit within 12 frames of a cut is refused
    before any browser work (`motion.overlay_timing_problems`), and each brief strip is placed (and, with the
    desk, dated) by its brief (`brief_positions`)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    PH = PLACEHOLDERS
    ctx = {"rights": rights, "issue": rundown.get("issue"), "as_of": rundown.get("as_of") or "",
           "release": release or (v2_release(rundown) if rundown.get("news") else None),
           "records": records if records is not None else data.page_records(rights, rundown2, echo),
           "cited": cited_ids(rundown, rights)}
    title = title_spec(rundown, rundown2, echo) if rundown2 is not None else None
    if rundown2 is not None and TITLE.echo_bumpers(rundown):
        # The Echo bumper's year is the title's (studio.news.title.echo_year), refused before any browser opens.
        year = TITLE.echo_year(rundown2, echo)
        bad = TITLE.echo_bumper_mismatches(rundown, year)
        if bad:
            raise ValueError(f"the Echo bumper draws {bad}, but the title's Echo year is {year}")
    groups: dict = {}
    every = graphics_shots(rundown)
    positions = brief_positions(every, rundown2, desk)
    for g in every:
        subtype = g["shot"].get("subtype")
        if subtype not in V2_RENDERERS:
            raise NotImplementedError(
                f"render_episode does not yet draw subtype {subtype!r} (drawn: {', '.join(V2_RENDERERS)}; "
                "the rest are kept per bible i but wait on their own ticket)")
        if not g["shot"].get("id"):
            raise ValueError(f"a {subtype} graphic in part {g['part_id']!r} has no id")
        groups.setdefault(g["shot"].get("asset") or g["shot"]["id"], []).append(g)
    todo = []
    for gid, uses in groups.items():
        if until_s is not None and min(float(u["shot"].get("start_s") or 0.0) for u in uses) >= until_s:
            continue
        g = max(uses, key=lambda u: _shot_len(u["shot"]))       # the first of the longest, when they tie
        todo.append(dict(g, shot=dict(g["shot"], id=gid), position=positions.get(gid)))
    problems = motion.overlay_timing_problems(rundown)
    if problems:
        raise ValueError("v2 graphics too close to a cut (spec 1): " + "; ".join(problems))
    with shoot.chromium() as browser:
        run = Run(browser, out_dir)
        for g in todo:
            subtype = g["shot"]["subtype"]
            if subtype in V2_NEEDS_CONTEXT:
                V2_RENDERERS[subtype](run, g, PH, ctx)
            else:
                V2_RENDERERS[subtype](run, g, PH)
        if title is not None and (until_s is None or float(title[0].get("start_s") or 0.0) < until_s):
            _render_title(run, title[0], title[1], PH)
    return run.entries


def render_regression32(out_dir: Path) -> dict:
    """Shoots each generator layer and its committed G2 mock at the hold
    frame (reduced motion = the final state, spec 1.3), reports the mean
    absolute channel difference (0..255) and raises if any layer is over
    its threshold."""
    out_dir.mkdir(parents=True, exist_ok=True)
    PH = PLACEHOLDERS
    jobs = [
        ("testcard-week", typeset.testcard_html(fixtures.TESTCARD_WEEK, **PH), "testcard-week.html"),
        ("testcard-echo", typeset.testcard_html(fixtures.TESTCARD_ECHO, **PH), "testcard-echo.html"),
        ("flap-board", typeset.board_pages_html(fixtures.BOARD, **PH)[0], "flap-board.html"),
        ("lower-third", typeset.lower_third_html(fixtures.LOWER_THIRD, over_slot=True, **PH), "lower-third.html"),
        ("count-card", typeset.count_card_html(fixtures.COUNT_CARD, **PH), "count-card.html"),
        ("clock", typeset.clock_html(fixtures.CLOCK, **PH), "clock.html"),
        ("end-board", typeset.end_board_html(fixtures.END_BOARD, **PH), "end-board.html"),
    ]
    results, over = {}, []
    with shoot.chromium() as browser:
        for name, template, mock in jobs:
            clean.assert_clean(template, where=name)
            gen_png = shoot.shoot_html(browser, inject(template), transparent=False)
            with shoot.session_path(browser, MOCKS_DIR / mock, transparent=False) as shot:
                exclude = [shot.box(sel) for sel in REGRESSION_EXCLUDE.get(name, [])]
                mock_png = shot.screenshot()
            (out_dir / f"{name}-generated.png").write_bytes(gen_png)
            (out_dir / f"{name}-mock.png").write_bytes(mock_png)
            a, b = compose.load_rgba(gen_png), compose.load_rgba(mock_png)
            raw = round(compose.mean_abs_diff(a, b), 4)
            diff = round(compose.mean_abs_diff(a, b, exclude=exclude), 4)
            results[name] = {"diff": diff, "threshold": REGRESSION_THRESHOLDS[name], "raw_diff": raw,
                             "excluded": [list(e) for e in exclude]}
            if diff > REGRESSION_THRESHOLDS[name]:
                over.append(f"{name} {diff} > {REGRESSION_THRESHOLDS[name]}")
    (out_dir / "pixel-diff.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    if over:
        raise SystemExit("week-32 regression over threshold: " + "; ".join(over))
    return results


def render_framesheet(ledger_path: Path, out_dir: Path, *, per_page: int = 3) -> list[Path]:
    import tempfile
    from PIL import Image
    entries = ledger.read_ledger(ledger_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix="omnibus-sheet-") as tmp:
        for e in entries:
            n = e["frames"]
            frames = []
            for caption, idx in (("first", 0), ("middle", n // 2), ("last", n - 1)):
                png = Path(tmp) / f"{e['id']}-{idx}.png"
                encode.extract_frame(e["output_path"], idx, png)
                with Image.open(png) as im:
                    frames.append((f"{caption} (frame {idx} of {n})", im.convert("RGBA")))
            rows.append((f"{e['id']}  {e['subtype']}  {n} frames", frames))
    pages = []
    for p in range(0, len(rows), per_page):
        path = out_dir / f"frame-sheet-{p // per_page + 1:02d}.png"
        framesheet.sheet(rows[p:p + per_page], plates=contrast.PLATES).save(path)
        pages.append(path)
    return pages


# ---- the v2 information graphics' frame sheet: issue 37's own words, through the real renderers ----------------

def _desk_row(desk: dict, title: str) -> dict:
    for t in desk.get("threads") or []:
        for r in t.get("rows") or []:
            if r.get("title") == title:
                return r
    raise KeyError(f"desk.json prints no row {title!r}")


def issue37_info_graphics() -> list[dict]:
    """Issue 37's v2 graphics, as `design/spec-info-graphics.md` sets them, every word and date read from
    `episodes/37/desk.json` and `episodes/37/rundown.json` (graphics_shots-shaped, for the real renderers)."""
    ep = ROOT / "episodes" / "37"
    desk = json.loads((ep / "desk.json").read_text(encoding="utf-8"))
    rundown2 = json.loads((ep / "rundown.json").read_text(encoding="utf-8"))
    week = json.loads((ROOT / "data" / "week-37.json").read_text(encoding="utf-8"))
    gaza = data.day_line(_desk_row(desk, "Winter Storm Floods Thousands of Tents Housing Displaced Palestinians in "
                                          "Gaza")["printed_on"])
    ws, we = week["week_start"], week["week_end"]
    week_line = (f"ISSUE {week['issue']}   {int(ws[8:10])} {data.MONTHS[int(ws[5:7]) - 1]} TO "
                 f"{int(we[8:10])} {data.MONTHS[int(we[5:7]) - 1]} {we[:4]}")
    story, _ = data.brief_story(rundown2, "Reko Diq, Balochistan")
    reko = data.brief_strip_date(data.desk_rows(desk, story), headline=story["desk_title"],
                                 place="Reko Diq, Balochistan")
    drc_story, _ = data.brief_story(rundown2, "Democratic Republic of Congo")    # a merged story (drc-ebola)
    drc = data.brief_strip_date(data.desk_rows(desk, drc_story), headline=drc_story["desk_title"],
                                place="Democratic Republic of Congo")
    card = {"kind": "graphic", "start_s": 0.0, "end_s": 4.16}
    shots = [
        ("briefs", {"id": "bumper-briefs", "kind": "graphic", "subtype": "bumper", "dur_s": 1.8,
                    "shows": {"lines": ["AROUND THE WORLD", week_line]}}),
        ("package", dict(card, id="slate-gaza", subtype="lower_third", variant="slate",
                         shows={"lines": [f"GAZA · {gaza}"]}, dot_label="founder's voice")),
        ("echo", dict(card, id="slate-echo-suez", subtype="lower_third", variant="echo-slate",
                      shows={"lines": ["SUEZ · {HORIZON DATE}"]}, dot_label="founder's voice")),
        ("package", dict(card, id="sot-role-only", subtype="sot_super", shows={"lines": ["US general"]})),
        ("package", dict(card, id="sot-named", subtype="sot_super",
                         shows={"lines": ["Gadi Eisenkot", "Israeli opposition leader"]})),
        ("package", dict(card, id="sot-third", subtype="sot_super",
                         shows={"lines": ["Gadi Eisenkot", "Israeli opposition leader", "TRANSLATION · {SOURCE}"]})),
        ("package", {"id": "locator-beijing", "kind": "graphic", "subtype": "locator", "dur_s": 4.0,
                     "locator": {"places": [{"name": "Beijing", "lat": 39.9075, "lon": 116.39723,
                                             "geonameid": 1816670}],
                                 "countries": [{"adm0": "PRK", "focus": True}, {"adm0": "CHN", "at": [112.0, 36.2]}],
                                 "centre": [121.0, 39.5], "span_deg": 36, "scale_km": 200, "push_s": [1.0, 2.5]},
                     "shows": {"lines": ["Beijing"]}}),
        ("briefs", dict(card, id="strip-reko-diq", subtype="brief_strip",
                        shows={"lines": [f"Reko Diq, Balochistan · {reko}"]})),
        ("briefs", dict(card, id="strip-drc", subtype="brief_strip",
                        shows={"lines": [f"Democratic Republic of Congo · {drc}"]})),
    ]
    graphics = [{"shot": s, "part_id": f"p-{seg}", "segment": seg, "overlay": s["subtype"] != "bumper"
                 and s["subtype"] != "locator", "first": s["subtype"] == "bumper"} for seg, s in shots]
    positions = brief_positions(graphics, rundown2, desk)
    for g in graphics:
        g["position"] = positions.get(g["shot"]["id"])
    return graphics


class SheetRun(Run):
    """A Run that keeps stills instead of encoding: the hold frame of each graphic (and, for a card, a frame mid
    rise and one mid settle-out; for the locator, the frame before its mark), over the picture slot when it is an
    overlay. For looking at, never for an episode."""

    def __init__(self, browser, out_dir: Path, slot):
        super().__init__(browser, out_dir)
        self.slot = slot
        self.saved: list[Path] = []

    def emit(self, gid, subtype, data_ref, template, frames, *, extra=None):
        frames = list(frames)
        n = len(frames)
        if subtype == "locator":
            push_end = (extra or {}).get("push_s", [0, 2.5])[1]
            picks = {"before-mark": max(0, frames_for(push_end) - 1), "hold": n - 1}
        elif subtype == "bumper":
            picks = {"hold": 0}
        else:
            picks = {"rising": 5, "hold": min(n - 1, 45), "settling": n - 3}
        for name, i in picks.items():
            img = frames[i]
            if subtype in ("lower_third", "sot_super", "brief_strip"):
                bg = self.slot.copy()
                bg.alpha_composite(img)
                img = bg
            path = self.out_dir / (f"{gid}.png" if name == "hold" else f"{gid}-{name}-f{i:03d}.png")
            img.convert("RGB").save(path)
            self.saved.append(path)
        print(f"  {gid:18s} {subtype:12s} {n:5d} frames -> {len(picks)} stills", flush=True)


SLOT_PAGE = ('<div class="frame"><div class="slot" aria-label="Footage slot"><div class="slot-frame"></div></div>'
             '</div>\n')


def render_info_sheet(out_dir: Path) -> list[Path]:
    """Issue 37's v2 information graphics drawn by the engine's own renderers (typeset, read back, layered and
    moved exactly as an episode's are) and kept as 1920x1080 stills in `out_dir`, to set beside the signed-off
    mocks."""
    out_dir.mkdir(parents=True, exist_ok=True)
    PH = PLACEHOLDERS
    graphics = issue37_info_graphics()
    with shoot.chromium() as browser:
        slot_html = typeset._head("Footage slot", **PH) + SLOT_PAGE + typeset._TAIL
        slot = compose.load_rgba(shoot.shoot_html(browser, inject(slot_html), transparent=False))
        run = SheetRun(browser, out_dir, slot)
        ctx = {"release": None}
        for g in graphics:
            subtype = g["shot"]["subtype"]
            if subtype in V2_NEEDS_CONTEXT:
                V2_RENDERERS[subtype](run, g, PH, ctx)
            else:
                V2_RENDERERS[subtype](run, g, PH)
    return run.saved


WEEK_RE = re.compile(r"^week(\d+)$")
PLAN_FIELDS = ("content_date", "content_basis")


def v2_inputs(ep: Path, play: dict) -> dict:
    """What a v2 episode's graphics read beside the screenplay: its rights ledger (the credits' disclosures) and its
    rundown/2 (the title's slugs and the pages' extracts) and its echo pick (the Echo pages' extracts), each only
    when the screenplay names it."""
    out = {}
    rights = (play.get("ledgers") or {}).get("rights")
    if rights:
        out["rights"] = json.loads((ep / (rights if isinstance(rights, str) else rights["path"])).read_text(encoding="utf-8"))
    rd = (play.get("news") or {}).get("rundown")
    if rd and (ep / rd).is_file():
        out["rundown2"] = json.loads((ep / rd).read_text(encoding="utf-8"))
    ec = (play.get("news") or {}).get("echo_pick")
    if ec and (ep / ec).is_file():
        out["echo"] = json.loads((ep / ec).read_text(encoding="utf-8"))
    dk = (play.get("news") or {}).get("desk") or "desk.json"
    if (ep / dk).is_file():
        out["desk"] = json.loads((ep / dk).read_text(encoding="utf-8"))
    return out


def plan_fields(entries: list, ep: Path, play: dict) -> None:
    """T9c: each drawn graphic carries its graphics-plan item's horizon (``content_date``, ``content_basis``), which
    the screenplay's A0 reads; a graphic the plan does not hold is left undated, so A0 refuses it (never guessed)."""
    ref = (play.get("ledgers") or {}).get("graphics")
    path = ep / (ref if isinstance(ref, str) else (ref or {}).get("path", ""))
    if not ref or not path.is_file():
        return
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not (isinstance(doc, dict) and doc.get("schema") == "omnibus.graphics-plan/1"):
        return
    items = {i["id"]: i for i in doc.get("items") or []}
    for e in entries:
        it = items.get(e.id)
        if it:
            e.extra.update({k: it[k] for k in PLAN_FIELDS if it.get(k) is not None})


def _ledger_path_for(issue: int) -> Path:
    return ROOT / "episodes" / str(issue) / "graphics-ledger.json"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", help="'week<N>' (33: the frozen v1 set; any other N: a v2 episode), 'regression32' "
                                 "or 'framesheet'")
    ap.add_argument("--out", required=True)
    ap.add_argument("--release", help="the airtime the clock sweeps to, ISO UTC (required for week33 only)")
    ap.add_argument("--release-nominal", action="store_true",
                    help="a pre-release pass: the release time is nominal, not yet clock-true")
    ap.add_argument("--fixture", action="store_true",
                    help="with 'week<N>' (N != 33): render fixtures.EPISODE_V2_FIXTURE instead of "
                        "episodes/<n>/screenplay.json")
    ap.add_argument("--issue", type=int, default=33, help="with 'framesheet': which episode's ledger to sheet")
    ap.add_argument("--until", type=float, default=None,
                    help="with 'week<N>' (N != 33): draw only the graphics that start before this many seconds")
    args = ap.parse_args()
    out_dir = Path(args.out)

    m = WEEK_RE.match(args.mode)
    if m:
        issue = int(m.group(1))
        if issue == 33:
            if not args.release:
                ap.error("week33 needs --release (the clock is drawn to the true release time, spec 3.9)")
            entries = render_week33(out_dir, release=args.release, release_nominal=args.release_nominal)
            path = LEDGER_PATH
        else:
            if args.fixture:
                rundown = fixtures.EPISODE_V2_FIXTURE
            else:
                sp = ROOT / "episodes" / str(issue) / "screenplay.json"
                if not sp.is_file():
                    ap.error(f"no v2 screenplay at {sp}; pass --fixture to render the ticket-4 graphics fixture")
                rundown = json.loads(sp.read_text(encoding="utf-8"))
            ep = ROOT / "episodes" / str(issue)
            rel = (args.release, bool(args.release_nominal)) if args.release else None
            entries = render_episode(rundown, out_dir, until_s=args.until, release=rel, **v2_inputs(ep, rundown))
            plan_fields(entries, ep, rundown)
            path = _ledger_path_for(issue)
        ledger.write_ledger(entries, path)
        print(f"wrote {len(entries)} entries to {path}")
    elif args.mode == "regression32":
        print(json.dumps(render_regression32(out_dir), indent=2))
    elif args.mode == "framesheet":
        for p in render_framesheet(_ledger_path_for(args.issue), out_dir):
            print(p)
    elif args.mode == "infosheet":
        for p in render_info_sheet(out_dir):
            print(p)
    else:
        ap.error(f"unknown mode {args.mode!r} (week<N>, regression32, framesheet, infosheet)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
