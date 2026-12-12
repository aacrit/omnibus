"""Builds the full HTML document Chromium typesets for each broadcast
graphic subtype, at 1920x1080, over `design/tokens.css`,
`design/mocks/broadcast/frame.css` and the generator's own
`studio/graphics/graphics.css` (colours stay inside `tokens.css`, per Ink
& Momentum; the mocks' layout grammar stays inside `frame.css`, so a
generated page and a hand-built mock share the same CSS). Every function
returns a plain string; nothing touches a browser, so these are unit-tested
directly in `studio/tests/test_graphics_typeset.py` by asserting on the
markup they produce.

Stylesheet paths are passed in, never baked: `render.py` builds each page
with placeholder paths, hashes that machine-independent template for the
ledger, and only then injects the real ``file:///`` paths.
"""

from __future__ import annotations

import html as _html
import re

from . import geodata
from . import layout
from . import motion
from . import svgparts
from .data import (
    BoardRow,
    BoardSpec,
    BriefStripSpec,
    BumperSpec,
    ClockSpec,
    CountCardSpec,
    CreditsSpec,
    DayBarSpec,
    EndBoardSpec,
    LocatorSpec,
    LowerThirdSpec,
    PageSpec,
    SlateSpec,
    SotSuperSpec,
    TestCardSpec,
    TitleMacroSpec,
)

RUNG_ABBR = {
    "far-left": "FAR LEFT", "left": "LEFT", "center-left": "CENTER LEFT", "center": "CENTER",
    "center-right": "CENTER RIGHT", "right": "RIGHT", "far-right": "FAR RIGHT",
}


def esc(text: object) -> str:
    """Every value interpolated into markup goes through this, text and
    attributes alike: ids, headlines and outlet names are untrusted strings
    read from the record, never typeset raw."""
    return _html.escape(str(text), quote=True)


def _rung(rung: str) -> str:
    """A rung lands in class names and data attributes: only the seven
    ladder ids are accepted."""
    if rung not in layout.RUNGS:
        raise ValueError(f"unknown rung {rung!r}")
    return rung


def _head(title: str, *, tokens_css: str, frame_css: str, graphics_css: str = "", body_class: str = "",
          html_class: str = "") -> str:
    links = f'<link rel="stylesheet" href="{esc(tokens_css)}">\n<link rel="stylesheet" href="{esc(frame_css)}">\n'
    if graphics_css:
        links += f'<link rel="stylesheet" href="{esc(graphics_css)}">\n'
    html_cls = f' class="{esc(html_class)}"' if html_class else ""
    body_cls = f' class="{esc(body_class)}"' if body_class else ""
    return (
        f'<!doctype html>\n<html lang="en" data-theme="dark"{html_cls}>\n<head>\n'
        '<meta charset="utf-8">\n<meta name="viewport" content="width=1920">\n'
        f"<title>{esc(title)}</title>\n" + links
        + f"</head>\n<body{body_cls}>\n"
    )


_TAIL = "</body>\n</html>\n"


# ---- test card (3.3, 3.4) -------------------------------------------------

def testcard_html(spec: TestCardSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    if spec.subtype == "echo":
        return _echo_testcard_html(spec, tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)

    band_x, band_width = 420.0, 600.0
    segs = layout.bar_segments(list(spec.bars), band_x=band_x, band_width=band_width)
    bar_rects = "".join(
        f'<rect class="b-{_rung(s.rung)}" x="{s.x}" y="436" width="{s.width}" height="124"/>' for s in segs
    )
    cols = layout.key_columns()
    counts = dict(zip(layout.RUNGS, spec.bars))
    key_parts = []
    for col in cols:
        count = counts[col.rung]
        label = RUNG_ABBR[col.rung]
        label_lines = label.split(" ", 1)
        if len(label_lines) == 2:
            label_svg = (
                f'<text class="tc-abbr" x="{col.center_x}" y="646" text-anchor="middle" font-size="18">{esc(label_lines[0])}</text>'
                f'<text class="tc-abbr" x="{col.center_x}" y="666" text-anchor="middle" font-size="18">{esc(label_lines[1])}</text>'
            )
        else:
            label_svg = f'<text class="tc-abbr" x="{col.center_x}" y="657" text-anchor="middle" font-size="18">{esc(label)}</text>'
        key_parts.append(
            f'<rect class="b-{col.rung}" x="{col.center_x - 7}" y="610" width="14" height="14"/>'
            + label_svg
            + f'<text class="tc-count" data-rung="{col.rung}" x="{col.center_x}" y="704" '
            f'text-anchor="middle" font-size="30">{esc(count)}</text>'
        )

    svg = (
        '<svg class="tc-svg" viewBox="0 0 1440 1080" role="img" '
        f'aria-label="Test card: {esc(spec.word)}"><g class="tc">'
        '<rect class="tc-field" width="1440" height="1080"/>'
        f'<path class="tc-grid" d="{svgparts.grid_path()}"/>'
        + svgparts.castellation_rects("tc-cast-a", "tc-cast-b")
        + svgparts.frame_rect()
        + svgparts.centre_disc()
        + f'<text class="tc-word" x="720" y="410" text-anchor="middle" font-size="76">{esc(spec.word)}</text>'
        + bar_rects
        + f'<rect class="tc-band-frame" x="{band_x}" y="436" width="{band_width}" height="124"/>'
        + f'<text class="tc-abbr" data-count="caption" x="720" y="594" text-anchor="middle" font-size="20">{esc(spec.caption)}</text>'
        + "".join(key_parts)
        + f'<text class="tc-line" x="720" y="772" text-anchor="middle" font-size="30">{esc(spec.week_line)}</text>'
        + svgparts.staircase_rects()
        + "</g></svg>"
    )
    return (
        _head(f"Test card, {spec.word}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame"><div class="field">{svg}</div></div>\n'
        + _TAIL
    )


def _echo_testcard_html(spec: TestCardSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    # The Echo's six bars are decorative (equal width, stair-6..stair-1),
    # never a measurement - spec 3.4: "the past has no outlet measurement".
    bars = "".join(
        f'<rect class="s{6 - i}" x="{420 + i * 100}" y="448" width="100" height="84"/>' for i in range(6)
    )
    svg = (
        '<svg class="tc-svg" viewBox="0 0 1440 1080" role="img" '
        f'aria-label="Test card: {esc(spec.word)}"><g class="tc tc-echo">'
        '<rect class="tc-field" width="1440" height="1080"/>'
        f'<path class="tc-grid" d="{svgparts.grid_path()}"/>'
        + svgparts.castellation_rects("tc-cast-a", "tc-cast-b")
        + svgparts.frame_rect()
        + svgparts.centre_disc()
        + f'<text class="tc-word" x="720" y="410" text-anchor="middle" font-size="76">{esc(spec.word)}</text>'
        + bars
        + '<rect class="tc-band-frame" x="420" y="448" width="600" height="84"/>'
        + f'<text class="tc-year" x="720" y="690" text-anchor="middle" font-size="150">{esc(spec.year)}</text>'
        + f'<text class="tc-line" x="720" y="772" text-anchor="middle" font-size="30">{esc(spec.week_line)}</text>'
        + svgparts.staircase_rects()
        + "</g></svg>"
    )
    return (
        _head(f"Test card, {spec.word}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame"><div class="field field--echo">{svg}</div></div>\n'
        + _TAIL
    )


# ---- framings board (3.6) -------------------------------------------------

# The mock's own clamp, verbatim in behaviour: an outlet name centres on its
# rung, then is clamped inside title-safe by its measured width.
_CLAMP_SCRIPT = (
    "<script>\n"
    "document.fonts.ready.then(function () {\n"
    "  document.querySelectorAll('.outlet').forEach(function (o) {\n"
    "    var x = parseFloat(o.dataset.x), half = o.offsetWidth / 2;\n"
    "    if (x + half > 1152) { o.classList.add('clamp-r'); o.style.left = '1152px'; }\n"
    "    else if (x - half < 0) { o.classList.add('clamp-l'); o.style.left = '0px'; }\n"
    "  });\n"
    "  document.documentElement.dataset.clamped = '1';\n"
    "});\n"
    "</script>\n"
)


def _outlet_span(rung: str, name: str, extra_class: str = "") -> str:
    x = layout.rung_center_x(layout.RUNGS.index(_rung(rung)))
    return (f'<span class="outlet bc-caps r-{rung}{extra_class}" data-x="{x:g}" '
            f'style="left:{x:g}px">{esc(name)}</span>')


def board_page_html(page: list[BoardRow], *, head_left: str, head_right: str, page_index: int,
                     untitled: dict[str, list[str]], rung_labels: dict[str, str], tokens_css: str,
                     frame_css: str, graphics_css: str = "", rows_hidden: bool = False) -> str:
    """One board page. `rows_hidden` typesets the same page with its rows
    invisible (the head, ladder, rung labels and any untitled rung stay):
    the base the motion pass flaps each row onto. A page with fewer than 4
    rows gets graphics.css's `rows-top` class, scoped to the generator
    (never frame.css, the G2 mock file), so it stacks from the top instead
    of spreading with frame.css's `.rows` space-between."""
    for rung in layout.RUNGS:
        if not rung_labels.get(rung):
            raise ValueError(f"rung_labels lacks {rung!r} (read LEAN_LABEL_TEXT from ladder.mjs)")
    rows_html = []
    for i, row in enumerate(page):
        rung_x = layout.rung_center_x(layout.RUNGS.index(_rung(row.rung)))
        margin = layout.flap_margin(rung_x)
        rows_html.append(
            f'<div class="brow" data-row="{i}"><div class="flap" style="margin-left:{margin:g}px">'
            f'<span class="flap-block bc-board">{esc(row.headline)}</span></div>'
            f'<div class="outlet-line">{_outlet_span(row.rung, row.outlet)}</div></div>'
        )
    ticks = layout.ladder_ticks()
    tick_svg = "".join(f'<line x1="{t:g}" y1="2" x2="{t:g}" y2="14"/>' for t in ticks)
    occupied = {row.rung for row in page} | {_rung(r) for r in untitled}
    mark_svg = "".join(
        f'<rect class="b-{rung}" x="{layout.rung_center_x(i) - 14:g}" y="0" width="28" height="16"/>'
        for i, rung in enumerate(layout.RUNGS) if rung in occupied
    )
    label_svg = "".join(
        f'<span class="bc-caps" style="left:{layout.rung_center_x(i):g}px">{esc(rung_labels[rung])}</span>'
        for i, rung in enumerate(layout.RUNGS)
    )
    untitled_html = ""
    if untitled:
        names = "".join(_outlet_span(rung, name, " untitled") for rung, names_ in untitled.items() for name in names_)
        untitled_html = f'<div class="untitled-line" aria-label="Occupied rung, no headline">{names}</div>'
    return (
        _head(f"Framings board, page {page_index + 1}", tokens_css=tokens_css, frame_css=frame_css,
              graphics_css=graphics_css, body_class="rows-hidden" if rows_hidden else "")
        + '<div class="frame"><div class="field">'
        + f'<div class="board-head"><span class="bc-caps eyebrow-bc">{esc(head_left)}</span>'
        + f'<span class="bc-mono eyebrow-bc">{esc(head_right)}</span></div>'
        + f'<div class="rows{" rows-top" if len(page) < 4 else ""}">{"".join(rows_html)}</div>'
        + f'<svg class="ladder-base" viewBox="0 0 1152 16" aria-hidden="true">{tick_svg}{mark_svg}</svg>'
        + f'<div class="ladder-labels" aria-hidden="true">{label_svg}</div>'
        + untitled_html
        + "</div></div>\n" + _CLAMP_SCRIPT + _TAIL
    )


def board_pages(spec: BoardSpec) -> list[tuple[list[BoardRow], dict[str, list[str]]]]:
    """(rows, untitled) per page. The untitled occupied rungs (a rung the
    claim occupies with no headline) go on the page whose rows sit beside
    them in rung order, the first page for far left."""
    pages = layout.paginate_rows(list(spec.rows))
    out: list[tuple[list[BoardRow], dict[str, list[str]]]] = [(p, {}) for p in pages]
    for rung, names in spec.untitled.items():
        idx = layout.RUNGS.index(_rung(rung))
        target = 0
        for i, page in enumerate(pages):
            if page and layout.RUNGS.index(page[0].rung) <= idx:
                target = i
        out[target][1].setdefault(rung, []).extend(names)
    return out


def board_pages_html(spec: BoardSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "",
                     rows_hidden: bool = False) -> list[str]:
    return [
        board_page_html(rows, head_left=spec.head_left, head_right=spec.head_right, page_index=i,
                         untitled=untitled, rung_labels=spec.rung_labels, tokens_css=tokens_css,
                         frame_css=frame_css, graphics_css=graphics_css, rows_hidden=rows_hidden)
        for i, (rows, untitled) in enumerate(board_pages(spec))
    ]


# ---- lower third (3.5, 3.10) ----------------------------------------------

SEP = '<span class="sep">·</span>'


def lower_third_html(spec: LowerThirdSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "",
                      over_slot: bool = False, compact: bool = False) -> str:
    """Spec 3.5: tier 1 the slate's place (Barlow caps; in the Echo,
    Playfair 600 italic per 3.10) then the speaker's name; tier 2 the
    speaker's role then the date in Mono (``{ROLE} · 14 JUN 1951``), or the
    date alone for a slate with no speaker. An overlay: the frame, field
    and slot are transparent and only the bars, rule, dot and type keep
    pixels. `over_slot` draws the mock's PD-still slot behind it instead,
    for the week-32 regression only. `compact` scales tier 1 and tier 2's
    face down (`graphics.css`'s `.lt--compact`) for a slate whose place
    name alone would otherwise cross the action-safe edge (spec 3.5);
    render.py measures the real box and sets this when it must."""
    if not spec.dot_labels:
        raise ValueError(f"{spec.id}: a lower third needs its provenance dot label")
    t1 = f'<span class="lt-place bc-caps">{esc(spec.place)}</span>'
    if spec.speaker_name:
        t1 += SEP + f'<span class="lt-name">{esc(spec.speaker_name)}</span>'
    date = f'<span class="lt-date bc-mono">{esc(spec.date.upper())}</span>'
    t2 = (f'<span class="lt-role bc-caps">{esc(spec.role)}</span>' + SEP + date) if spec.role else date
    label = " · ".join(spec.dot_labels)
    slot = ('<div class="slot" aria-label="Public-domain still slot"><div class="slot-frame"></div></div>'
            if over_slot else "")
    lt_class = "lt lt--echo" if spec.echo else "lt"
    if compact:
        lt_class += " lt--compact"
    return (
        _head(f"Lower third, {spec.place}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css,
              body_class="" if over_slot else "overlay")
        + '<div class="frame">' + slot
        + f'<div class="{lt_class}" role="img" aria-label="{esc(spec.place)}, {esc(spec.date)}">'
        + '<div class="lt-rule"></div>'
        + f'<div class="lt-t1">{t1}</div>'
        + f'<div class="lt-t2">{t2}</div>'
        + '<span class="lt-dot" style="left:calc(100% + 18px)"></span>'
        + f'<span class="lt-dot-label bc-caps" style="left:calc(100% + 52px); top:-13px">{esc(label)}</span>'
        + "</div></div>\n" + _TAIL
    )


# ---- count card (3.7) -------------------------------------------------------

def count_card_html(spec: CountCardSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    """One hero numeral (count-card.html's own 300/350/600/760 offsets,
    reproduced exactly) for a single-row card; a multi-row card (cw-1's
    three terms, cw-4's two-way comparison: net-new compositions, no G2
    mock covers more than one count at a time) distributes rows evenly in
    a smaller face so rows never overlap. When any row carries a
    ``qualifier`` (cw-4's echo-pick ``what``, naming what was counted), it
    is shown once above the rows rather than per row, since it is shared.
    Every numeral carries ``data-row`` so counts-match reads each one
    back."""
    n = len(spec.rows)
    blocks = []
    date_top = 760
    if n <= 1:
        row = spec.rows[0] if spec.rows else None
        if row:
            if row.qualifier:
                blocks.append(
                    f'<div class="count-block" style="top:300px"><div class="bc-caps eyebrow-bc" '
                    f'style="font-size:30px; color:var(--o-grey-2)">{esc(row.qualifier)}</div></div>'
                )
            blocks.append('<div class="count-block" style="top:350px"><div class="hero-num bc-mono" data-row="0">'
                           f'{esc(row.hero)}</div></div>')
            blocks.append(f'<div class="count-block" style="top:600px"><p class="context" data-row="0">'
                          f'{esc(row.context)}</p></div>')
    else:
        date_top = 900
        available_top, available_bottom = 220.0, 860.0
        shared_qualifier = next((row.qualifier for row in spec.rows if row.qualifier), None)
        if shared_qualifier:
            blocks.append(
                f'<div class="count-block" style="top:168px"><div class="bc-caps eyebrow-bc" '
                f'style="font-size:26px; color:var(--o-grey-2)">{esc(shared_qualifier)}</div></div>'
            )
        row_height = (available_bottom - available_top) / n
        hero_size = max(72, min(132, round(row_height * 0.42)))
        for i, row in enumerate(spec.rows):
            band_top = available_top + i * row_height
            hero_top = band_top + row_height * 0.12
            context_top = hero_top + hero_size * 1.05
            blocks.append(
                f'<div class="count-block" style="top:{hero_top:g}px"><div class="hero-num bc-mono" '
                f'data-row="{i}" style="font-size:{hero_size}px">{esc(row.hero)}</div></div>'
            )
            blocks.append(
                f'<div class="count-block" style="top:{context_top:g}px"><p class="context" data-row="{i}" '
                f'style="font-size:26px">{esc(row.context)}</p></div>'
            )
    date_html = (
        f'<div class="count-block" style="top:{date_top}px"><span class="bc-mono count-date" '
        f'style="font-size:var(--bc-data); color:var(--o-grey-2)">{esc(spec.date_line)}</span></div>'
        if spec.date_line else ""
    )
    field_class = "field field--echo" if spec.echo else "field"
    return (
        _head(f"Count card, {spec.id}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame"><div class="{field_class}">'
        + f'<div class="board-head"><span class="bc-caps eyebrow-bc">{esc(spec.eyebrow)}</span>'
        + f'<span class="bc-mono eyebrow-bc">{esc(spec.week_label)}</span></div>'
        + "".join(blocks) + date_html
        + '<div class="staircase" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i><i></i></div>'
        + "</div></div>\n" + _TAIL
    )


# ---- day lean bars (net-new; no G2 mock, see docs/DECISIONS.md) ------------

def day_bars_html(spec: DayBarSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    band_x, band_width = 420.0, 600.0
    segs = layout.bar_segments(list(spec.bars), band_x=band_x, band_width=band_width)
    bar_rects = "".join(
        f'<rect class="b-{_rung(s.rung)}" x="{s.x}" y="500" width="{s.width}" height="60"/>' for s in segs
    )
    svg = (
        '<svg class="tc-svg" viewBox="0 0 1440 1080" role="img" '
        f'aria-label="Day bars: {esc(spec.day)}"><g>'
        + bar_rects
        + f'<rect class="tc-band-frame" x="{band_x}" y="500" width="{band_width}" height="60"/>'
        + f'<text class="tc-abbr" data-count="caption" x="720" y="580" text-anchor="middle" font-size="18">{esc(spec.caption)}</text>'
        + f'<text class="tc-line" x="720" y="420" text-anchor="middle" font-size="30">{esc(spec.slate)}</text>'
        + "</g></svg>"
    )
    return (
        _head(f"Day bars, {spec.day}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame"><div class="field">{svg}</div></div>\n'
        + _TAIL
    )


# ---- clock (3.9) ------------------------------------------------------------

CLOCK_PIVOT = (960, 456)   # frame pixels: field x 240 + 360 + 360, top 96 + 360
CLOCK_PARTS = frozenset({"base", "hour", "minute", "second"})


def clock_html(spec: ClockSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "",
               parts: frozenset[str] = CLOCK_PARTS, at_zero: bool = False) -> str:
    """The clock. `parts` picks the layers drawn: ``base`` (frame, field,
    dial, ticks, wordmark, date), ``hour``, ``minute``, ``second`` (the
    second hand with the hub over it). Without ``base`` the page is an
    overlay (transparent frame and field). `at_zero` typesets every hand
    drawn at rotate(0), pointing to 12, for the motion pass to rotate."""
    unknown = set(parts) - CLOCK_PARTS
    if unknown:
        raise ValueError(f"unknown clock parts {sorted(unknown)}")
    angles = ({"hour": 0, "minute": 0, "second": 0} if at_zero
              else layout.clock_hand_angles(spec.hour, spec.minute, spec.second))
    svg = ['<svg class="clock" viewBox="-100 -100 200 200" role="img" '
           f'aria-label="Clock at {spec.hour:02d}:{spec.minute:02d}:{spec.second:02d} UTC">']
    if "base" in parts:
        svg.append('<circle class="dial" r="97"/>' + svgparts.clock_ticks_svg())
    if "hour" in parts:
        svg.append(f'<g transform="rotate({angles["hour"]:g})">'
                   '<line class="hand-key" x1="0" y1="10" x2="0" y2="-49.5" stroke-width="10"/>'
                   '<line class="hand" x1="0" y1="10" x2="0" y2="-48" stroke-width="7"/></g>')
    if "minute" in parts:
        svg.append(f'<g transform="rotate({angles["minute"]:g})">'
                   '<line class="hand-key" x1="0" y1="10" x2="0" y2="-79.5" stroke-width="7.5"/>'
                   '<line class="hand" x1="0" y1="10" x2="0" y2="-78" stroke-width="4.5"/></g>')
    if "second" in parts:
        svg.append(f'<g class="sec" transform="rotate({angles["second"]:g})">'
                   '<line class="hand-sec" x1="0" y1="18" x2="0" y2="-86" stroke-width="1.6"/></g>'
                   '<circle class="hub-key" r="6.5" style="fill:var(--o-black)"/>'
                   '<circle class="hub" r="4.5"/>')
    svg.append("</svg>")
    under = ""
    if "base" in parts:
        under = ('<div class="abs wordmark" style="left:0; width:1440px; top:846px; font-size:60px">void omnibus</div>'
                 f'<div class="abs bc-mono clock-date" style="left:0; width:1440px; top:936px; text-align:center; '
                 f'font-size:30px; color:var(--o-grey-2)">{esc(spec.date_line)}</div>')
    return (
        _head(f"Clock, {spec.hour:02d}:{spec.minute:02d}:{spec.second:02d} UTC", tokens_css=tokens_css,
              frame_css=frame_css, graphics_css=graphics_css, body_class="" if "base" in parts else "overlay")
        + '<div class="frame"><div class="field">'
        + f'<div class="abs" style="left:360px; top:96px; width:720px; height:720px">{"".join(svg)}</div>'
        + under
        + "</div></div>\n" + _TAIL
    )


# ---- credits and end board (3.11) ------------------------------------------

def credits_html(spec: CreditsSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    """One tall strip, top down: a screen of empty field, every line in
    Barlow 600 caps 30 px cream, centred, then a screen of empty field so
    the roll starts and ends clear. Its height is measured in Chromium."""
    lines_html = "".join(f'<p class="credit-line">{esc(line)}</p>' for line in spec.lines)
    return (
        _head("Credits roll", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css,
              html_class="tall")
        + f'<div class="frame"><div class="field"><div class="credits">{lines_html}</div></div></div>\n'
        + _TAIL
    )


def _licence_html(licence: str) -> str:
    """``CC BY-SA 4.0``: words in the caps register, the version numeral
    in Mono (spec 1.2: every numeral)."""
    runs: list[tuple[str, list[str]]] = []
    for word in licence.split(" "):
        cls = "bc-mono" if any(ch.isdigit() for ch in word) else "bc-caps"
        if runs and runs[-1][0] == cls:
            runs[-1][1].append(word)
        else:
            runs.append((cls, [word]))
    return " ".join(f'<span class="{cls}">{esc(" ".join(words))}</span>' for cls, words in runs)


def end_board_html(spec: EndBoardSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    return (
        _head(f"End board, week {spec.issue}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + '<div class="frame"><div class="field">'
        + '<div class="abs sigil-bc" style="left:560px; top:170px; width:320px; height:320px">'
        '<svg style="width:320px;height:320px" viewBox="0 0 24 24" aria-hidden="true">'
        '<circle cx="12" cy="12" r="10.40" stroke-width="1.2"/></svg></div>'
        + '<div class="abs wordmark" style="left:0; width:1440px; top:600px; font-size:124px">void omnibus</div>'
        + '<div class="endline" style="top:800px">'
        + f'<span class="bc-caps">Week</span> <span class="bc-mono">{esc(spec.issue)}</span>'
        + f'<span class="sep">·</span><span class="roman">{esc(spec.roman_year)}</span>'
        + f'<span class="sep">·</span>{_licence_html(spec.licence)}'
        + f'<span class="sep">·</span><span class="bc-mono" style="font-size:28px">{esc(spec.domain)}</span>'
        + "</div></div></div>\n" + _TAIL
    )


# ---- title typed-paper macro (3.2) -----------------------------------------

def title_rows(spec: TitleMacroSpec) -> list[str]:
    """The paper's rows: each verbatim line wrapped at the paper's 69
    columns, then the week line."""
    return layout.wrapped_rows(list(spec.lines), spec.columns) + [spec.week_line]


def title_macro_html(spec: TitleMacroSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    """The whole macro, every row struck, Plex Mono caps 43 px on a
    full-frame paper ground. The motion pass reveals it character by
    character from this one typeset frame; each row's text sits in its
    own span so its character advances can be measured."""
    rows_html = "".join(
        f'<div class="macro-row" data-row="{i}"><span>{esc(r)}</span></div>' for i, r in enumerate(title_rows(spec))
    )
    return (
        _head("Title, typed-paper macro", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css,
              body_class="macro")
        + f'<div class="frame"><div class="macro-rows">{rows_html}</div></div>\n'
        + _TAIL
    )


# ===========================================================================
# v2 (show bible v2, ticket 4): bumper, locator, sot_super, brief_strip.
# Everything above this line is V1 ONLY (frozen, issue 33).
# ===========================================================================

# ---- bumper (section i: `testcard` becomes `bumper`, no colour bars) -----

def bumper_html(spec: BumperSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    """The same castellated field, grid, frame, centre disc and foot staircase as the v1 test card
    (`svgparts.py`): the segment's word in the circle, the week line beneath, and, in the Echo, the year in the
    circle. No bars, no key: section i drops both, not just the measurement (`_echo_testcard_html`'s six
    decorative bars were still bar-shaped; this draws none at all, so `clean.assert_no_bias_tokens` always
    passes it, not merely because the bars happen to carry no bias colour)."""
    year_svg = (f'<text class="tc-year" x="720" y="650" text-anchor="middle" font-size="150">{esc(spec.year)}</text>'
                if spec.year else "")
    word_y = 470 if spec.year else 540
    echo_cls = " tc-echo" if spec.segment == "echo" else ""
    svg = (
        '<svg class="tc-svg" viewBox="0 0 1440 1080" role="img" '
        f'aria-label="Bumper: {esc(spec.word)}"><g class="tc{echo_cls}">'
        '<rect class="tc-field" width="1440" height="1080"/>'
        f'<path class="tc-grid" d="{svgparts.grid_path()}"/>'
        + svgparts.castellation_rects("tc-cast-a", "tc-cast-b")
        + svgparts.frame_rect()
        + svgparts.centre_disc()
        + f'<text class="tc-word" x="720" y="{word_y}" text-anchor="middle" font-size="76">{esc(spec.word)}</text>'
        + year_svg
        # xml:space="preserve": the week line's runs of spaces (``ISSUE 37   30 NOV TO 6 DEC 2026``) are its own
        # spacing; SVG collapses them to one without it (spec-info-graphics 7).
        + f'<text class="tc-line" x="720" y="772" text-anchor="middle" font-size="30" xml:space="preserve">'
          f'{esc(spec.week_line)}</text>'
        + svgparts.staircase_rects()
        + "</g></svg>"
    )
    field_cls = "field field--echo" if spec.segment == "echo" else "field"
    return (
        _head(f"Bumper, {spec.word}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame"><div class="{field_cls}">{svg}</div></div>\n'
        + _TAIL
    )


# ===========================================================================
# v2 information graphics (design/spec-info-graphics.md, signed off 2026-12-11; mocks
# design/mocks/broadcast/{lower-third,sot-super,locator,brief-strip}.v2.html): the slate, the SOT super, the
# brief strip and the locator as void news's card on a picture. Each page carries the mock's own class names
# (graphics.css holds the engine's copy of info-v2.css), each line of a card is a `.v2-line` with its index
# (`data-line`, the order compose.card_frames staggers them in), and every numeral sits in a Mono element.
# `v2_texts` states what each graphic must show; render.py reads the drawn page back against it.
# ===========================================================================

def _mono_svg(text: str) -> str:
    """``text`` escaped for an SVG <text>, every run of figures in a Mono <tspan>."""
    out, at = [], 0
    for m in _DIGIT_RUN.finditer(text):
        out.append(esc(text[at:m.start()]) + f'<tspan class="bc-mono">{esc(m.group())}</tspan>')
        at = m.end()
    return "".join(out) + esc(text[at:])


def _card(cls: str, label: str, lines: list[tuple[str, str]], extra: str = "") -> str:
    """A plate holding `lines` ((class, inner html), in order), then `extra` (the dot, its label)."""
    body = "".join(f'<span class="v2-line {c}" data-line="{i}">{inner}</span>' for i, (c, inner) in enumerate(lines))
    return f'<div class="v2-plate {cls}" role="img" aria-label="{esc(label)}">{body}{extra}</div>'


def slate_html(spec: SlateSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "",
               compact: bool = False, label_above: bool = False) -> str:
    """Spec 3, the slate: the place in Playfair 600 (sentence case; italic in the Echo), the date in Plex Mono
    beneath, the chrome dot (umber in the Echo) and its label in Plex Mono lowercase on its own small plate. An
    overlay: only the plate, dot and label keep pixels. `label_above` and `compact` are spec 3's self-heals for a
    long place (render.py measures and asks for them in that order)."""
    if not spec.dot_label.strip():
        raise ValueError("a slate needs its provenance dot label")
    cls = "v2-slate" + (" v2-echo" if spec.echo else "") + (" v2-compact" if compact else "")
    label_cls = "v2-dot-label above" if label_above else "v2-dot-label"
    card = _card(cls, f"{spec.place}, {spec.date}",
                 [("v2-place", mono_digits(spec.place)), ("v2-date", esc(spec.date))],
                 '<span class="v2-dot" aria-hidden="true"></span>'
                 f'<span class="{label_cls}">{esc(spec.dot_label)}</span>')
    return (_head(f"Slate, {spec.place}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css,
                  body_class="overlay")
            + f'<div class="frame">{card}</div>\n' + _TAIL)


def sot_super_html(spec: SotSuperSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    """Spec 4: the speaker's name in Inter 700, the role beneath in Barlow caps, an optional third line (a
    translation) below a hairline that grows the plate. When the record names no one the role stands in line 1
    and line 2 is dropped. The dot carries no label: a SOT is the speaker's own recorded voice."""
    lines = [("v2-name", mono_digits(spec.name if spec.name else spec.role))]
    if spec.name:
        lines.append(("v2-role", mono_digits(spec.role)))
    if spec.third_line:
        lines.append(("v2-third", mono_digits(spec.third_line)))
    label = ", ".join(x for x in (spec.name, spec.role, spec.third_line) if x)
    card = _card("v2-super", label, lines, '<span class="v2-dot" aria-hidden="true"></span>')
    return (_head(f"SOT super, {spec.name or spec.role}", tokens_css=tokens_css, frame_css=frame_css,
                  graphics_css=graphics_css, body_class="overlay")
            + f'<div class="frame">{card}</div>\n' + _TAIL)


def strip_position(position: tuple[int, int] | None) -> str:
    return f"{position[0]} / {position[1]}" if position else ""


def brief_strip_html(spec: BriefStripSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "") -> str:
    """Spec 6: one line, never wrapping: the place in Barlow caps, a hairline, the date in Plex Mono, and, in the
    briefs' run, the brief's position (``8 / 10``). No dot: the strip names no voice."""
    lines = [("v2-strip-place", mono_digits(spec.place)),
             ("", f'<span class="v2-strip-sep" aria-hidden="true"></span><span class="v2-strip-date">'
                  f"{esc(spec.date)}</span>")]
    label = f"{spec.place}, {spec.date}"
    if spec.position:
        lines.append(("v2-strip-pos", esc(strip_position(spec.position))))
        label += f", brief {spec.position[0]} of {spec.position[1]}"
    card = _card("v2-strip", label, lines)
    return (_head(f"Brief strip, {spec.place}", tokens_css=tokens_css, frame_css=frame_css,
                  graphics_css=graphics_css, body_class="overlay")
            + f'<div class="frame">{card}</div>\n' + _TAIL)


# ---- locator (spec 5) -------------------------------------------------------------------------------------------

LEADER_DX, LEADER_DY = 64.0, 34.0    # the mock's leader: 64 px across, 34 px up, from the ring's edge
RING_R, PIN_R = 24.0, 6.5
COUNTRY_LINE_PX = 32.0


def _country(spec: LocatorSpec, c, doc: dict) -> dict:
    nc = (doc.get("countries") or {}).get(c.adm0)
    if nc is None:
        raise ValueError(f"locator: Natural Earth has no country {c.adm0!r} (ADM0_A3)")
    return nc


def country_name(c, nc: dict) -> str:
    """The name a country is shown by: the shot's own, else Natural Earth's NAME. An abbreviated NAME (``Dem. Rep.
    Congo``, ``S. Sudan``) is refused: the shot names the country in full itself, never a guessed expansion."""
    if c.name:
        return c.name
    name = str(nc.get("name") or "")
    if not name or "." in name:
        raise ValueError(f"locator: Natural Earth names {c.adm0} {name!r}; give locator.countries[].name for it")
    return name


def locator_view(spec: LocatorSpec, doc: dict) -> geodata.View:
    """Spec 5's regional plate carree. The shot may fix its centre and span; else the centre falls between the
    hero place and the other things the story names (a second place, the named countries' label points), and
    the span is 3.4 times their spread in longitude, 12 degrees at least."""
    pts = [(p.lon, p.lat) for p in spec.places]
    for c in spec.countries:
        nc = _country(spec, c, doc)
        pts.append(c.at or tuple(nc["label"]))
    lons, lats = [x for x, _ in pts], [y for _, y in pts]
    if spec.centre:
        lon0, lat0 = spec.centre
    else:
        lon0, lat0 = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
    span = spec.span_deg or max(12.0, min(120.0, 3.4 * (max(lons) - min(lons))))
    if abs(lat0) > 75:
        raise ValueError("locator: a plate carree centred past 75 degrees of latitude is refused (no polar maps)")
    if abs(lon0) + span / 2 > 180:
        # The vendored land is not split at 180 degrees; a frame across it would draw the far side's land wrongly.
        raise ValueError(f"locator: a frame centred at {lon0:g} E, {span:g} degrees across, crosses the antimeridian; "
                         "it is refused (set locator.centre and span_deg to keep it within -180..180)")
    return geodata.View(lon0=lon0, lat0=lat0, span_lon=span)


def locator_layout(spec: LocatorSpec, view: geodata.View, doc: dict) -> dict:
    """Where the marks go, in frame pixels: the hero, its leader and label side, the second place, each country
    name's lines. Pure, so the gate tests it."""
    hx, hy = view.xy(spec.hero.lon, spec.hero.lat)
    others = [view.xy(p.lon, p.lat)[0] for p in spec.places[1:]]
    countries = []
    for c in spec.countries:
        nc = _country(spec, c, doc)
        lon, lat = c.at or tuple(nc["label"])
        x, y = view.xy(lon, lat)
        words = country_name(c, nc).upper().split()
        countries.append({"adm0": c.adm0, "focus": c.focus, "x": x, "y": y, "words": words})
        others.append(x)
    if others:
        dx = -1.0 if sum(others) / len(others) > hx else 1.0
    else:
        dx = 1.0 if hx < view.width / 2 else -1.0
    sy = 1.0 if hy < 108 + 200 else -1.0
    start = (hx + dx * (RING_R - 2), hy + sy * 10)
    end = (start[0] + dx * LEADER_DX, start[1] + sy * LEADER_DY)
    second = [dict(zip(("x", "y"), view.xy(p.lon, p.lat)), name=p.name) for p in spec.places[1:]]
    return {"hero": (hx, hy), "leader": (start, end), "side": dx, "second": second, "countries": countries}


def locator_html(spec: LocatorSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "",
                 doc: dict | None = None) -> str:
    """Spec 5, full bleed: sea, Natural Earth 1:10m land with its coastline (the vendored subset,
    `geodata.VENDORED`), the focus country in --color-land-focus, land borders dashed; the hero place a white
    pin in a chrome ring with a leader to its Playfair name on a plate; a second place a plain pin with its name;
    each named country in Barlow caps (cream on the focus country); a scale bar true at the hero's latitude
    and the source line. No graticule, no relief, no globe."""
    doc = doc if doc is not None else geodata.load()
    view = locator_view(spec, doc)
    lay = locator_layout(spec, view, doc)
    land = geodata.polygons_path(doc["land"], view)
    focus = [c for c in spec.countries if c.focus]
    focus_svg = (f'<path class="land-focus" d="{geodata.polygons_path(_country(spec, focus[0], doc)["polys"], view)}"/>'
                 if focus else "")
    borders = geodata.lines_path(geodata.border_lines(doc), view)
    parts = ['<rect class="sea" width="1920" height="1080"/>', f'<path class="land" d="{land}"/>', focus_svg,
             f'<path class="border" d="{borders}"/>' if borders else ""]
    for s in lay["second"]:
        parts.append(f'<circle class="pin" cx="{s["x"]:.1f}" cy="{s["y"]:.1f}" r="{PIN_R}"/>')
    for c in lay["countries"]:
        n = len(c["words"])
        tspans = "".join(
            f'<tspan x="{c["x"]:.1f}" y="{c["y"] + 8 + (k - (n - 1) / 2) * COUNTRY_LINE_PX:.1f}">{_mono_svg(w)}</tspan>'
            for k, w in enumerate(c["words"]))
        cls = "country on-focus" if c["focus"] else "country"
        parts.append(f'<text class="{cls}" data-adm0="{esc(c["adm0"])}" text-anchor="middle">{tspans}</text>')
    hx, hy = lay["hero"]
    (sx, sy), (ex, ey) = lay["leader"]
    parts.append(f'<g class="mark-ring mark"><circle class="ring" cx="{hx:.1f}" cy="{hy:.1f}" r="{RING_R:g}"/>'
                 f'<circle class="pin" cx="{hx:.1f}" cy="{hy:.1f}" r="{PIN_R}"/></g>')
    parts.append(f'<g class="hero mark"><line class="leader" x1="{sx:.1f}" y1="{sy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}"/></g>')
    side = (f"right:{view.width - ex:.1f}px" if lay["side"] < 0 else f"left:{ex:.1f}px")
    hero_html = f'<div class="v2-map-place hero mark" style="{side}; top:{ey:.1f}px">{mono_digits(spec.hero.name)}</div>'
    second_html = "".join(
        f'<div class="v2-map-place second" style="left:{s["x"] + 16:.1f}px; top:{s["y"]:.1f}px">{mono_digits(s["name"])}</div>'
        for s in lay["second"])
    # True on the settled frame: the map is pushed to motion.ROSTRUM_ZOOM before the scale is shown, and the scale
    # itself is laid on after the push (compose.locator_frames), so it is never magnified twice.
    bar_px = spec.scale_km / view.km_per_px(spec.hero.lat) * motion.ROSTRUM_ZOOM
    scale = (f'<div class="v2-scale"><span class="v2-scale-label">{esc(f"{spec.scale_km:g} km")}</span>'
             f'<span class="v2-scale-bar" style="width:{bar_px:.1f}px"></span></div>')
    source = f'<div class="v2-source">{esc(" · ".join(spec.sources))}</div>'
    named = ", ".join(p.name for p in spec.places)
    countries_label = "; ".join(" ".join(c["words"]).title() + (" (the story's country)" if c["focus"] else "")
                                for c in lay["countries"])
    label = f"Locator: {named}" + (f"; {countries_label}" if countries_label else "")
    return (
        _head(f"Locator, {named}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame" role="img" aria-label="{esc(label)}">'
        + f'<svg class="v2-map" viewBox="0 0 1920 1080" aria-hidden="true">{"".join(parts)}</svg>'
        + hero_html + second_html + scale + source + "</div>\n" + _TAIL
    )


# ---- read-back: what each v2 graphic must show ------------------------------------------------------------------

def v2_texts(spec) -> dict[str, str]:
    """Selector -> the exact text (DOM text content, before CSS case) the drawn page must hold for `spec`, as the
    page renderer holds its paragraphs: render.py reads each back from the real page and refuses a mismatch;
    `studio/tests/test_graphics_v2_info.py` holds the typeset markup to it."""
    if isinstance(spec, SlateSpec):
        return {".v2-place": spec.place, ".v2-date": spec.date, ".v2-dot-label": spec.dot_label}
    if isinstance(spec, SotSuperSpec):
        out = {".v2-name": spec.name or spec.role}
        if spec.name:
            out[".v2-role"] = spec.role
        if spec.third_line:
            out[".v2-third"] = spec.third_line
        return out
    if isinstance(spec, BriefStripSpec):
        out = {".v2-strip-place": spec.place, ".v2-strip-date": spec.date}
        if spec.position:
            out[".v2-strip-pos"] = strip_position(spec.position)
        return out
    if isinstance(spec, LocatorSpec):
        doc = geodata.load()
        out = {".v2-map-place.hero": spec.hero.name, ".v2-scale-label": f"{spec.scale_km:g} km",
               ".v2-source": " · ".join(spec.sources)}
        if len(spec.places) > 1:
            out[".v2-map-place.second"] = spec.places[1].name
        for c in spec.countries:
            nc = _country(spec, c, doc)
            out[f'.country[data-adm0="{c.adm0}"]'] = "".join(country_name(c, nc).upper().split())
        return out
    raise TypeError(f"no v2 read-back for {type(spec).__name__}")


V2_TEXT_CLASSES = ("v2-place", "v2-date", "v2-dot-label", "v2-name", "v2-role", "v2-third", "v2-strip-place",
                   "v2-strip-date", "v2-strip-pos", "v2-map-place", "v2-scale-label", "v2-source", "country")
V2_MONO_CLASSES = ("bc-mono", "v2-date", "v2-dot-label", "v2-strip-date", "v2-strip-pos", "v2-scale-label",
                   "v2-source")


# ---- page (T9c): a primary document, typeset verbatim ------------------------

_DIGIT_RUN = re.compile(r"\d(?:[\d,.:/\u2013-]*\d)?")


def mono_digits(text: str) -> str:
    """``text`` escaped, every run of figures in the data face (spec 1.2: every numeral in IBM Plex Mono), the
    words around them as they are."""
    out, at = [], 0
    for m in _DIGIT_RUN.finditer(text):
        out.append(esc(text[at:m.start()]) + f'<span class="bc-mono">{esc(m.group())}</span>')
        at = m.end()
    return "".join(out) + esc(text[at:])


def page_html(spec: PageSpec, *, tokens_css: str, frame_css: str, graphics_css: str = "", body_px: int = 40) -> str:
    """A primary document on the house paper: its own head lines (Barlow caps), the record's words verbatim
    (Playfair), the source line (Inter), every numeral in the data face. No party label is set (T5: not on screen
    until T6's party-label lint). The Echo's pages sit on the umber field. ``body_px`` is the body's size;
    render.py steps it down until the page holds the words, never cutting one."""
    title = "".join(f'<p class="pg-title-line bc-caps">{mono_digits(t)}</p>' for t in spec.title)
    body = "".join(f'<p class="pg-para">{mono_digits(p)}</p>' for p in spec.body)
    field = "field pg-field pg-field--echo" if spec.echo else "field pg-field"
    return (
        _head(f"Page, {spec.source_id}", tokens_css=tokens_css, frame_css=frame_css, graphics_css=graphics_css)
        + f'<div class="frame"><div class="{field}">'
        + f'<div class="pg-sheet" role="img" aria-label="{esc(spec.source_id)}" style="--pg-body:{int(body_px)}px">'
        + f'<div class="pg-title">{title}</div>'
        + f'<div class="pg-body">{body}</div>'
        + f'<div class="pg-source">{mono_digits(spec.source)}</div>'
        + "</div></div></div>\n" + _TAIL
    )
