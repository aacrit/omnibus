"""The v2 information graphics (design/spec-info-graphics.md, signed off 2026-12-11): the slate, the SOT super, the
brief strip and the locator, pure (no browser). Read-back, numerals in Mono, chrome only on the dot and the ring,
hostile strings, the brief strip's date from its printed row (issue 37's Reko Diq), the bumper's week-line spacing,
the rise and settle-out, the 12-frame cut rule, and the vendored Natural Earth subset."""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from PIL import Image

from studio.graphics import compose, data, geodata, motion, render, typeset
from studio.news import schema

ROOT = Path(__file__).resolve().parents[2]
CSS = {"tokens_css": "@@TOKENS_CSS@@", "frame_css": "@@FRAME_CSS@@", "graphics_css": "@@GRAPHICS_CSS@@"}
GRAPHICS_CSS = (ROOT / "studio" / "graphics" / "graphics.css").read_text(encoding="utf-8")
XSS = '"><img src=x onerror=alert(1)>'
DESK37 = json.loads((ROOT / "episodes" / "37" / "desk.json").read_text(encoding="utf-8"))
RUNDOWN37 = json.loads((ROOT / "episodes" / "37" / "rundown.json").read_text(encoding="utf-8"))
REKO_HEADLINE = "Militants Attack Reko Diq Mining Camp in Balochistan Leaving Eight Dead"

BEIJING = data.LocatorSpec(
    places=(data.LocatorPlace(name="Beijing", lat=39.9075, lon=116.39723, geonameid=1816670),), scale_km=200.0,
    countries=(data.LocatorCountry(adm0="PRK", name="", focus=True),
               data.LocatorCountry(adm0="CHN", name="", at=(112.0, 36.2))),
    centre=(121.0, 39.5), span_deg=36.0)


def specs():
    return {
        "slate": (typeset.slate_html, data.SlateSpec(place="Gaza", date="THU 03 DEC 2026", dot_label="founder's voice")),
        "slate-echo": (typeset.slate_html, data.SlateSpec(place="Suez", date="{HORIZON DATE}",
                                                          dot_label="picture from 6 Nov 1956", echo=True)),
        "sot-role": (typeset.sot_super_html, data.SotSuperSpec(name=None, role="US general")),
        "sot-named": (typeset.sot_super_html, data.SotSuperSpec(name="Gadi Eisenkot", role="Israeli opposition leader")),
        "sot-third": (typeset.sot_super_html, data.SotSuperSpec(name="Gadi Eisenkot", role="Leader of 12 parties",
                                                                third_line="TRANSLATION · KAN 11")),
        "strip": (typeset.brief_strip_html, data.BriefStripSpec(place="Reko Diq, Balochistan", date="SUN 06 DEC 2026",
                                                                position=(8, 10))),
        "locator": (typeset.locator_html, BEIJING),
    }


class _Tree(HTMLParser):
    """Text per element class (text content, as the DOM gives it) and every text run with its ancestors' classes."""

    VOID = {"meta", "link", "br", "img", "rect", "path", "circle", "line"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, set, str]] = []
        self.runs: list[tuple[str, set]] = []
        self.texts: dict[str, list[str]] = {}
        self.open: list[list] = []
        self.elements: list[tuple[set, str]] = []

    def select(self, sel: str) -> list[str]:
        """Texts of the elements a simple class selector (``.a.b``) or ``.country[data-adm0="X"]`` matches."""
        m = re.search(r'\[data-adm0="(\w+)"\]', sel)
        if m:
            return self.texts.get(f"adm0:{m.group(1)}", [])
        want = set(sel.strip(".").split("."))
        return [t for classes, t in self.elements if want <= classes]

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.VOID:
            return
        classes = set((a.get("class") or "").split())
        self.stack.append((tag, classes, a.get("data-adm0") or ""))
        self.open.append([tag, classes, a.get("data-adm0") or "", []])

    def handle_startendtag(self, tag, attrs):
        pass

    def handle_endtag(self, tag):
        if tag in self.VOID or not self.stack:
            return
        self.stack.pop()
        t, classes, adm0, buf = self.open.pop()
        text = "".join(buf)
        self.elements.append((classes, text))
        for c in classes:
            self.texts.setdefault(c, []).append(text)
        if adm0:
            self.texts.setdefault(f"adm0:{adm0}", []).append(text)
        if self.open:
            self.open[-1][3].append(text)

    def handle_data(self, d):
        if self.open and self.stack and self.stack[0][0] not in ("title",):
            self.open[-1][3].append(d)
            self.runs.append((d, set().union(*(c for _, c, _ in self.stack))))


def _tree(html: str) -> _Tree:
    body = html[html.index("<body"):]
    t = _Tree()
    t.feed(body)
    return t


@pytest.mark.parametrize("name", list(specs()))
def test_each_graphics_drawn_text_equals_its_spec(name):
    fn, spec = specs()[name]
    t = _tree(fn(spec, **CSS))
    for sel, want in typeset.v2_texts(spec).items():
        assert t.select(sel) == [want], (sel, t.select(sel))


@pytest.mark.parametrize("name", list(specs()))
def test_every_digit_sits_in_a_mono_element(name):
    fn, spec = specs()[name]
    for text, classes in _tree(fn(spec, **CSS)).runs:
        if any(ch.isdigit() for ch in text):
            assert classes & set(typeset.V2_MONO_CLASSES), (text, classes)


def test_a_digit_in_a_role_or_place_is_set_in_mono():
    html = typeset.sot_super_html(data.SotSuperSpec(name="G7 envoy", role="Leader of 12 parties"), **CSS)
    assert '<span class="bc-mono">7</span>' in html and '<span class="bc-mono">12</span>' in html


@pytest.mark.parametrize("name", list(specs()))
def test_no_chrome_and_no_paper_in_the_typeset_pages(name):
    fn, spec = specs()[name]
    html = fn(spec, **CSS)
    for token in ("--o-chrome", "--o-paper", "--o-chrome-deep", "--bias-", "--spectrum-", "--rung-ink-"):
        assert token not in html


def _v2_rules() -> list[tuple[str, str]]:
    block = GRAPHICS_CSS[GRAPHICS_CSS.index(".v2-plate {"):GRAPHICS_CSS.index("/* page (T9c)")]
    block = re.sub(r"/\*.*?\*/", "", block, flags=re.S)
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"([^{}]+)\{([^}]*)\}", block)]


def test_chrome_marks_only_the_dot_and_the_ring_and_no_v2_rule_reads_paper():
    chrome = [sel for sel, body in _v2_rules() if "--o-chrome" in body]
    assert chrome == [".v2-dot", ".v2-map .ring"]
    literal = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(\s*[-\d.]", re.I)
    for sel, body in _v2_rules():
        for token in ("--o-paper", "--o-chrome-deep", "--o-ink", "--bias-", "--spectrum-", "--rung-ink-"):
            assert token not in body, (sel, token)
        assert not literal.search(body), (sel, literal.search(body).group(0))


def test_the_colour_literal_check_catches_each_form():
    literal = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(\s*[-\d.]", re.I)
    for bad in ("#fff", "#1c1a17", "rgb(1, 2, 3)", "rgba(0,0,0,.5)", "hsl(20 30% 40%)", "oklch(0.5 0.1 20)"):
        assert literal.search(f"color: {bad};"), bad
    assert not literal.search("color: oklab(from var(--o-white) l a b / 0.2);")


def test_no_v2_rule_sets_grey_3_type():
    # spec 2.2: --o-grey-3 on a plate over white is 4.33:1
    assert all("--o-grey-3" not in body for _, body in _v2_rules())


@pytest.mark.parametrize("name", list(specs()))
def test_a_hostile_string_through_each_renderer_stays_inert(name):
    fn, spec = specs()[name]
    if isinstance(spec, data.SlateSpec):
        spec = data.SlateSpec(place=XSS, date=XSS, dot_label=XSS)
    elif isinstance(spec, data.SotSuperSpec):
        spec = data.SotSuperSpec(name=XSS, role=XSS, third_line="TRANSLATION · " + XSS)
    elif isinstance(spec, data.BriefStripSpec):
        spec = data.BriefStripSpec(place=XSS, date=XSS, position=(1, 2))
    else:
        spec = data.LocatorSpec(places=(data.LocatorPlace(name=XSS, lat=39.9, lon=116.4),
                                        data.LocatorPlace(name=XSS, lat=39.0, lon=125.7)), scale_km=200.0,
                                countries=(data.LocatorCountry(adm0="PRK", name=XSS, focus=True),))
    html = fn(spec, **CSS)
    assert "<img" not in html and "onerror=alert(1)>" not in html.replace("&gt;", "")


def test_a_hostile_adm0_code_is_refused_before_it_reaches_markup():
    with pytest.raises(ValueError):
        data.locator_spec({"locator": {"places": [{"name": "A", "lat": 0, "lon": 0}], "scale_km": 1,
                                       "countries": [{"adm0": XSS}]}, "shows": {"lines": ["A"]}})


# ---- the slate ------------------------------------------------------------------------------------------------

def test_slate_sets_the_place_in_sentence_case_from_an_all_caps_shot_line():
    spec = data.slate_spec({"id": "S", "variant": "slate", "shows": {"lines": ["GAZA · THU 03 DEC 2026"]},
                            "dot_label": "founder's voice"})
    assert (spec.place, spec.date, spec.dot_label, spec.echo) == ("Gaza", "THU 03 DEC 2026", "founder's voice", False)
    assert data.place_case("REKO DIQ, BALOCHISTAN") == "Reko Diq, Balochistan"
    assert data.place_case("GULF OF ADEN") == "Gulf of Aden"
    assert data.place_case("WASHINGTON, DC") == "Washington, DC"
    assert data.place_case("AL-FASHIR") == "Al-Fashir"
    assert data.place_case("EL FASHER") == "El Fasher"
    assert data.place_case("ST. PETERSBURG") == "St. Petersburg"
    assert data.place_case("LA PAZ") == "La Paz"
    assert data.place_case("HO CHI MINH CITY") == "Ho Chi Minh City"
    assert data.place_case("AL QUSAYR") == "Al Qusayr"
    assert data.place_case("UN HEADQUARTERS, NEW YORK") == "UN Headquarters, New York"
    assert data.place_case("Kherson") == "Kherson"          # a place with its own capitals keeps them


def test_slate_echo_is_italic_and_umber_by_class_and_the_label_is_lowercase_mono():
    html = typeset.slate_html(data.SlateSpec(place="Suez", date="{HORIZON DATE}", dot_label="founder's voice",
                                             echo=True), **CSS)
    assert 'class="v2-plate v2-slate v2-echo"' in html
    assert ".v2-echo .v2-place { font-style: italic; }" in GRAPHICS_CSS
    assert ".v2-echo .v2-dot { background: var(--o-echo-accent); }" in GRAPHICS_CSS
    label_rule = dict(_v2_rules())[".v2-dot-label"]
    assert "var(--font-data)" in label_rule and "text-transform: lowercase" in label_rule


def test_slate_self_heals_are_classes_render_can_ask_for():
    html = typeset.slate_html(data.SlateSpec(place="A", date="B", dot_label="drawn"), compact=True, label_above=True,
                              **CSS)
    assert "v2-compact" in html and 'class="v2-dot-label above"' in html


def test_a_slate_with_no_label_is_refused():
    with pytest.raises(ValueError):
        typeset.slate_html(data.SlateSpec(place="A", date="B", dot_label=" "), **CSS)


def test_the_plate_sits_on_16_9_title_safe():
    rule = dict(_v2_rules())[".v2-plate"]
    assert "left: 192px" in rule and "bottom: 108px" in rule     # x 192, bottom edge on y 972


# ---- the SOT super (schema) -----------------------------------------------------------------------------------

def test_schema_accepts_a_role_only_sot_super():
    shot = {"id": "T", "kind": "graphic", "subtype": "sot_super", "start_s": 1.0, "end_s": 3.0,
            "shows": {"lines": ["US general"]}}
    probs = schema.graphic_problems(shot, None, overlay=True, segment="package_1")
    assert not [p for p in probs if "SOT super" in p]
    two_blank = dict(shot, shows={"lines": ["", ""]})
    assert [p for p in schema.graphic_problems(two_blank, None, overlay=True, segment="package_1") if "SOT super" in p]


# ---- the brief strip: dated by its printed row (spec 6) ----------------------------------------------------------

def test_reko_diq_is_dated_from_the_row_that_carries_its_headline_not_the_threads_first_day():
    story, position = data.brief_story(RUNDOWN37, "Reko Diq, Balochistan")
    rows = data.desk_rows(DESK37, story["key"])
    assert min(r["printed_on"] for r in rows) == "2026-12-02"            # the thread opens on another event
    assert story["desk_title"] == REKO_HEADLINE
    assert data.brief_strip_date(rows, headline=story["desk_title"], place="Reko Diq, Balochistan") == "SUN 06 DEC 2026"
    assert position == (8, 10)


def test_a_strip_whose_headline_no_row_carries_is_refused():
    rows = data.desk_rows(DESK37, "thread-132b2d3e")
    with pytest.raises(ValueError, match="never the thread's first day"):
        data.brief_strip_date(rows, headline="Pakistani Security Forces Kill 16 Militants Following Ambush in "
                                             "Balochistan District", place="Reko Diq, Balochistan")


def _strip(date: str) -> list[dict]:
    shot = {"id": "BS", "kind": "graphic", "subtype": "brief_strip", "start_s": 1, "end_s": 5,
            "shows": {"lines": [f"Reko Diq, Balochistan · {date}"]}}
    return [{"shot": shot, "segment": "briefs"}]


def test_brief_positions_places_and_dates_the_strip_by_its_brief():
    assert render.brief_positions(_strip("SUN 06 DEC 2026"), RUNDOWN37, DESK37) == {"BS": (8, 10)}
    with pytest.raises(ValueError, match="SUN 06 DEC 2026"):
        render.brief_positions(_strip("WED 02 DEC 2026"), RUNDOWN37, DESK37)


@pytest.mark.parametrize("text,place,named", [
    ("Clashes in Somalia", "Mali", False), ("Mali Votes", "Mali", True), ("Floods in Nigeria", "Niger", False),
    ("Talks in South Sudan", "Sudan", False), ("Sudan Army Advances", "Sudan", True),
    ("Talks in South Sudan", "South Sudan", True), ("Strike in Reko Diq", "Reko Diq, Balochistan", True)])
def test_a_place_is_matched_as_a_whole_name(text, place, named):
    assert data.names_place(text, place) is named


def test_a_merged_storys_strip_is_dated_from_its_threads_rows():
    # drc-ebola is a merged story: its key is no desk thread's, its thread_ids are two desk threads'
    story, position = data.brief_story(RUNDOWN37, "Democratic Republic of Congo")
    assert story["key"] == "drc-ebola" and position == (5, 10)
    rows = data.desk_rows(DESK37, story)
    assert data.brief_strip_date(rows, headline=story["desk_title"], place="Democratic Republic of Congo") \
        == "MON 30 NOV 2026"
    shot = {"id": "BS", "subtype": "brief_strip", "shows": {"lines": ["Democratic Republic of Congo · MON 30 NOV 2026"]}}
    assert render.brief_positions([{"shot": shot, "segment": "briefs"}], RUNDOWN37, DESK37) == {"BS": (5, 10)}


def test_a_strip_with_a_rundown_but_no_desk_is_refused():
    with pytest.raises(ValueError, match="desk.json"):
        render.brief_positions(_strip("SUN 06 DEC 2026"), RUNDOWN37, None)


def test_brief_positions_without_a_rundown_counts_the_briefs_strips_and_skips_the_tease():
    g = [{"shot": {"id": f"B{i}", "subtype": "brief_strip", "shows": {"lines": ["X · Y"]}}, "segment": seg}
         for i, seg in enumerate(("tease", "briefs", "briefs"))]
    assert render.brief_positions(g, None, None) == {"B1": (1, 2), "B2": (2, 2)}


def test_issue37_sheet_content_is_read_from_the_record():
    gs = {g["shot"]["id"]: g for g in render.issue37_info_graphics()}
    assert gs["strip-reko-diq"]["shot"]["shows"]["lines"] == ["Reko Diq, Balochistan · SUN 06 DEC 2026"]
    assert gs["strip-reko-diq"]["position"] == (8, 10)
    assert gs["slate-gaza"]["shot"]["shows"]["lines"] == ["GAZA · THU 03 DEC 2026"]
    assert gs["bumper-briefs"]["shot"]["shows"]["lines"][1] == "ISSUE 37   30 NOV TO 6 DEC 2026"


# ---- the bumper's week line keeps its spacing ---------------------------------------------------------------------

def test_bumper_week_line_preserves_its_runs_of_spaces():
    spec = data.BumperSpec(segment="briefs", word="AROUND THE WORLD", week_line="ISSUE 37   30 NOV TO 6 DEC 2026")
    html = typeset.bumper_html(spec, **CSS)
    m = re.search(r'<text class="tc-line"[^>]*>([^<]*)</text>', html)
    assert 'xml:space="preserve"' in m.group(0)
    assert m.group(1) == "ISSUE 37   30 NOV TO 6 DEC 2026"


def test_read_back_refuses_a_frame_whose_faces_did_not_load():
    class Page:
        def evaluate(self, js, arg=None):
            return ['600 24px "Barlow Condensed"']      # e.g. node_modules/@fontsource not installed
    with pytest.raises(RuntimeError, match="Barlow Condensed"):
        render.read_back(Page(), data.SotSuperSpec(name=None, role="US general"), where="s")


def test_render_refuses_a_collapsed_week_line():
    class Page:
        def evaluate(self, js):
            return len("ISSUE 37 30 NOV TO 6 DEC 2026")
    with pytest.raises(ValueError, match="collapsed"):
        render.check_week_line(Page(), "ISSUE 37   30 NOV TO 6 DEC 2026", where="b")


# ---- motion: rise, settle-out, ink reveal, mark, the 12-frame rule ----------------------------------------------

def test_card_rises_in_holds_and_is_gone_on_its_last_frame():
    n = 120
    first, rest, last = (motion.card_state(f, n, 2) for f in (0, 30, n - 1))
    assert first.plate_alpha == 0 and first.plate_dy == motion.RISE_PX
    assert rest.plate_alpha == 1 and rest.plate_dy == 0 and rest.lines == ((1.0, 0.0), (1.0, 0.0))
    assert last.plate_alpha == 0 and all(a == 0 for a, _ in last.lines)


def test_lines_follow_the_plate_60_ms_apart_and_settle_inside_480_ms():
    st = motion.card_state(3, 120, 3)
    assert st.lines[0][0] > st.lines[1][0] > st.lines[2][0]
    assert all(a == 1 and dy == 0 for a, dy in motion.card_state(15, 120, 3).lines)   # 0.5 s


def test_the_label_opens_once_the_plate_rests_holds_2_s_and_folds():
    at = motion.LABEL_OPEN_S
    assert round(at * 30) == 11                                  # spec 7: frame 77, 11 frames after the rise
    assert motion.card_state(10, 200, 2, label_at_s=at).label_open == 0
    assert motion.card_state(30, 200, 2, label_at_s=at).label_open == 1
    assert motion.card_state(round((at + 0.24 + 2.0 + 0.75) * 30) + 1, 200, 2, label_at_s=at).label_open == 0


def test_mark_rings_then_rises_the_name_then_the_countries():
    m0 = motion.mark_state(2.5, mark_at_s=2.5)
    assert m0.ring_alpha == 1 and m0.ring_scale == pytest.approx(0.6) and m0.label_alpha == 0
    m1 = motion.mark_state(2.5 + 0.3, mark_at_s=2.5)
    assert m1.ring_scale == pytest.approx(1.0, abs=0.05) and m1.label_alpha > 0 and m1.countries_alpha == 0
    assert motion.mark_state(2.5 + motion.MARK_S, mark_at_s=2.5).countries_alpha == pytest.approx(1)
    assert motion.mark_state(2.4, mark_at_s=2.5).ring_alpha == 0


def _play(shots, text):
    return {"parts": [{"id": "p", "shots": shots, "text": text}]}


SHOTS = [{"id": "a", "start_s": 10.0, "dur_s": 5.0}, {"id": "b", "start_s": 15.0, "dur_s": 1.5},
         {"id": "c", "start_s": 16.5, "dur_s": 6.0}]


def _card(sub, s, e, **kw):
    return dict({"id": f"{sub}-{s}", "kind": "graphic", "subtype": sub, "start_s": s, "end_s": e}, **kw)


def test_a_card_waits_12_frames_after_the_cut_and_leaves_12_before_the_next():
    assert motion.overlay_timing_problems(_play(SHOTS, [_card("lower_third", 10.4, 14.56)])) == []
    probs = motion.overlay_timing_problems(_play(SHOTS, [_card("lower_third", 10.2, 14.8)]))
    assert any("starts 0.20 s from the cut at 10" in p for p in probs)
    assert any("ends 0.20 s from the cut at 15" in p for p in probs)


def test_a_strip_starting_just_before_a_cut_or_ending_just_after_one_is_refused():
    # the strip may cross its brief's cuts, but not begin or end within 12 frames of one, either side
    probs = motion.overlay_timing_problems(_play(SHOTS, [_card("brief_strip", 14.9, 20.0)]))
    assert any("starts 0.10 s from the cut at 15" in p for p in probs)
    probs = motion.overlay_timing_problems(_play(SHOTS, [_card("brief_strip", 10.5, 16.6)]))
    assert any("ends 0.10 s from the cut at 16.5" in p for p in probs)


def test_a_slate_or_super_stays_in_one_shot_of_2_4_s_and_a_slate_holds_4_s():
    probs = motion.overlay_timing_problems(_play(SHOTS, [_card("sot_super", 10.4, 21.0)]))
    assert any("runs across the cut" in p for p in probs)
    probs = motion.overlay_timing_problems(_play(SHOTS, [_card("lower_third", 15.0, 15.1)]))
    assert any("under 2.4 s" in p for p in probs)
    probs = motion.overlay_timing_problems(_play(SHOTS, [_card("lower_third", 16.9, 21.9)]))
    assert any("at most 4.0 s" in p for p in probs)


def test_a_brief_strip_may_cross_its_briefs_cuts():
    assert motion.overlay_timing_problems(_play(SHOTS, [_card("brief_strip", 10.4, 22.1)])) == []


def test_untimed_shots_are_not_judged():
    assert motion.overlay_timing_problems(_play([{"id": "a", "dur_s": 3}], [_card("lower_third", 0.0, 1.0)])) == []


def test_render_episode_refuses_a_card_on_a_cut(tmp_path):
    with pytest.raises(ValueError, match="too close to a cut"):
        render.render_episode(_play(SHOTS, [_card("lower_third", 10.0, 14.0, variant="slate")]), tmp_path)


# ---- compose: the card and the locator from layers ----------------------------------------------------------------

def _layer(box, color=(200, 200, 200, 255), size=(64, 40)):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    im.paste(Image.new("RGBA", (box[2], box[3]), color), (box[0], box[1]))
    return im


def test_card_frames_rise_hold_and_end_clear():
    plate, line = _layer((4, 20, 40, 14)), _layer((8, 22, 20, 6), (250, 250, 250, 255))
    label = _layer((48, 20, 12, 8), (180, 180, 180, 255))
    frames = list(compose.card_frames(plate, [line], n_frames=60, label=label, label_box=(48, 20, 12, 8),
                                      label_at_s=motion.LABEL_OPEN_S))
    assert len(frames) == 60
    assert frames[0].getchannel("A").getextrema()[1] == 0
    assert frames[30].getpixel((10, 24))[3] == 255 and frames[30].getpixel((54, 24))[3] == 255
    assert frames[-1].getchannel("A").getextrema()[1] == 0


def test_locator_frames_mark_after_the_push_and_lay_the_scale_on_unpushed():
    base = Image.new("RGBA", (64, 40), (30, 30, 30, 255))
    ring = _layer((30, 18, 4, 4))
    hero, countries = _layer((2, 2, 8, 4)), _layer((40, 30, 8, 4))
    fixed = _layer((0, 36, 10, 2), (190, 190, 190, 255))
    frames = list(compose.locator_frames(base, ring, hero, countries, fixed, ring_centre=(32, 20), hold_s=4.0,
                                         push_start_s=1.0, push_end_s=2.5))
    assert frames[60].getpixel((1, 37))[:3] == (30, 30, 30)          # no scale while the map pushes
    assert frames[-1].getpixel((1, 37))[:3] == (190, 190, 190)       # laid on after the crop, where it was typeset


# ---- the locator: real land, the view, the labels ---------------------------------------------------------------

def test_vendored_geodata_is_natural_earth_at_the_pinned_commit_and_inside_lint_size():
    doc = geodata.load()
    prov = doc["provenance"]
    assert prov["commit"] == "ca96624a56bd078437bca8184e78163e5039ad19" and "public domain" in prov["licence"]
    assert prov["urls"]["ne_10m_land.geojson"] == ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
                                                  "ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_10m_land.geojson")
    assert set(prov["files"]) == {"ne_10m_land.geojson", "ne_10m_admin_0_countries.geojson",
                                  "ne_10m_admin_0_boundary_lines_land.geojson"}
    assert geodata.VENDORED.stat().st_size < 5 * 1024 * 1024
    assert len(doc["land"]) > 1000 and "PRK" in doc["countries"] and len(doc["borders"]) > 100


def test_encode_decode_round_trip_and_simplify_keeps_the_ends():
    pts = [(116.407, 39.904), (116.5, 39.95), (117.0, 40.0)]
    assert geodata.decode(geodata.encode(pts)) == pts
    line = [(0.0, 0.0), (1.0, 0.0001), (2.0, 0.0)]
    assert geodata.simplify(line, 0.01) == [(0.0, 0.0), (2.0, 0.0)]


def test_clip_ring_cuts_a_polygon_to_the_box():
    square = [(-10.0, -10.0), (10.0, -10.0), (10.0, 10.0), (-10.0, 10.0)]
    out = geodata._clip_ring(square, (0.0, 0.0, 5.0, 5.0))
    assert sorted(set(out)) == [(0.0, 0.0), (0.0, 5.0), (5.0, 0.0), (5.0, 5.0)]


def test_the_kim_view_puts_beijing_where_the_signed_off_mock_does():
    doc = geodata.load()
    view = typeset.locator_view(BEIJING, doc)
    x, y = view.xy(116.39723, 39.9075)
    assert abs(x - 715.0) < 2 and abs(y - 512.7) < 2                 # locator.v2.html: cx 715.0, cy 512.7
    lay = typeset.locator_layout(BEIJING, view, doc)
    assert lay["side"] == -1                                          # the name goes away from North Korea
    assert [c["words"] for c in lay["countries"]] == [["NORTH", "KOREA"], ["CHINA"]]
    km = 200.0 / view.km_per_px(39.9075)
    assert abs(km - 124.9) < 1.5                                      # the mock's bar, before the push


def test_the_source_line_names_geonames_only_when_a_position_is_its():
    assert BEIJING.sources == ("Natural Earth", "GeoNames")
    plain = data.LocatorSpec(places=(data.LocatorPlace(name="A", lat=0, lon=0),), scale_km=1.0)
    assert plain.sources == ("Natural Earth",)


def test_a_geonames_locator_owes_cc_by_attribution_in_the_description():
    from studio.engine import description as D
    from studio.news import graphics_ledger as GL
    row = {"id": "locator-beijing", "subtype": "locator", "data_ref": "shot.locator", "class": "DRAWN",
           "source_template_sha256": "0" * 64, "output_path": "x/locator-beijing.mov", "output_sha256": "1" * 64,
           "frames": 120, "content_date": "2026-12-01", "content_basis": "x", **data.locator_attribution(BEIJING)}
    items, problems = GL.adapt([row], {})
    assert problems == [] and len(items) == 1
    item = items[0]
    assert item["licence_note"] == "contains GeoNames data (CC BY 4.0); Natural Earth public domain"
    assert D.obligated(item)
    line = D.map_attribution(item)
    assert "GeoNames, https://www.geonames.org/, CC BY 4.0, https://creativecommons.org/licenses/by/4.0/" in line
    assert line.startswith("Data: Natural Earth, https://www.naturalearthdata.com/, public domain")


def test_a_locator_without_geonames_positions_credits_natural_earth_only():
    plain = data.LocatorSpec(places=(data.LocatorPlace(name="A", lat=0, lon=0),), scale_km=1.0)
    att = data.locator_attribution(plain)
    assert [d["id"] for d in att["data_sources"]] == ["Natural Earth"]
    assert att["licence_note"] == "Natural Earth public domain"


def test_a_frame_across_the_antimeridian_is_refused():
    fiji = data.LocatorSpec(places=(data.LocatorPlace(name="Suva", lat=-18.14, lon=178.44),), scale_km=100.0,
                            span_deg=12.0)
    with pytest.raises(ValueError, match="antimeridian"):
        typeset.locator_html(fiji, **CSS)
    inside = data.LocatorSpec(places=(data.LocatorPlace(name="Suva", lat=-18.14, lon=178.44),), scale_km=100.0,
                              centre=(173.0, -18.0), span_deg=12.0)
    assert "Suva" in typeset.locator_html(inside, **CSS)


def test_an_abbreviated_natural_earth_name_is_refused_unless_the_shot_names_the_country():
    cod = data.LocatorSpec(places=(data.LocatorPlace(name="Goma", lat=-1.68, lon=29.22),), scale_km=100.0,
                           countries=(data.LocatorCountry(adm0="COD", name="", focus=True),))
    with pytest.raises(ValueError, match="Dem. Rep. Congo"):
        typeset.locator_html(cod, **CSS)
    named = data.LocatorSpec(places=cod.places, scale_km=100.0,
                             countries=(data.LocatorCountry(adm0="COD", name="DR Congo", focus=True),))
    assert "CONGO" in typeset.locator_html(named, **CSS)


def test_only_international_boundaries_are_drawn_as_borders():
    doc = geodata.load()
    classes = {b["cls"] for b in doc["borders"]}
    assert {"Disputed (please verify)", "Line of control (please verify)"} <= classes   # held, with their class
    assert len(geodata.border_lines(doc)) == sum(b["cls"] == geodata.DRAWN_BORDER for b in doc["borders"])
    kashmir = data.LocatorSpec(places=(data.LocatorPlace(name="Srinagar", lat=34.08, lon=74.80),), scale_km=100.0,
                               span_deg=8.0)
    view = typeset.locator_view(kashmir, doc)
    loc = [b["line"] for b in doc["borders"] if b["cls"].startswith("Line of control")]
    assert geodata.lines_path(loc, view)                                      # the line of control is in frame
    drawn = re.search(r'<path class="border" d="([^"]*)"', typeset.locator_html(kashmir, **CSS)).group(1)
    assert geodata.lines_path(loc, view)[:40] not in drawn                    # and it is not drawn as a border


def test_an_unknown_country_is_refused():
    spec = data.LocatorSpec(places=(data.LocatorPlace(name="A", lat=0, lon=0),), scale_km=1.0,
                            countries=(data.LocatorCountry(adm0="ZZZ", name=""),))
    with pytest.raises(ValueError, match="ZZZ"):
        typeset.locator_html(spec, **CSS)


def test_pushed_labels_are_held_to_title_safe_where_they_land():
    assert render.pushed_box((960, 540, 10, 10)) == (960, 540, 11, 11)
    near_edge = render.pushed_box((200, 120, 100, 40))
    assert render._boxes_problems({"hero": near_edge}, where="L")        # 200 px lands at 139: off title-safe
    assert render._boxes_problems({"a": (300, 300, 50, 50), "b": (320, 320, 50, 50)}, where="L")
