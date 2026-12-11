# Net-new in omnibus (T9c, #45; made fixture-only when lifted to main without issue 35's content).
"""studio/graphics/render.py, T9c: the v1 subtypes a v2 screenplay names (clock, slates, credits, end board), the
title macro and the page are drawn from v2 inputs; issue 33's frozen render_week33 is byte for byte the code it was;
a subtype still not drawn (count) raises before any browser opens. Pure: no Chromium, and no issue's own files
beyond the frozen issue 33."""

from __future__ import annotations

import hashlib
import inspect
import json
from pathlib import Path

import pytest

from studio.graphics import render

ROOT = Path(__file__).resolve().parents[2]
# sha256 of inspect.getsource(render.render_week33) as T4 (#44) merged it: the frozen v1 path, unchanged.
WEEK33_SOURCE_SHA256 = "59e332b79050ac0467c19d523a194758fb7d027a605d2b2d9b72bcfb85f8e27e"

STORIES = [
    {"slot": "lead", "rank": 1, "place": "KERCH", "slug": "THE BRIDGE IS STRUCK THREE TIMES"},
    {"slot": "package_2", "rank": 2, "place": "SHENZHEN", "slug": "THREE LEADERS MEET"},
    {"slot": "brief_1", "rank": 3, "place": "OSLO", "slug": "A BRIEF IS NOT ON THE TITLE"},
]
RUNDOWN2 = {"schema": "omnibus.rundown/2",
            "edition": {"issue": 900, "cutoff_utc": "2026-11-21T14:17:37Z",
                        "window": {"from": "2026-11-16", "to": "2026-11-21"}},
            "stories": STORIES, "echo": {"id": "yalta-conference-1945"}}
# Ticket 7 (bible d S2, o): the packages in rank order, then the two segment lines; the week line is its own field.
TITLE_LINES = ["1  KERCH      THE BRIDGE IS STRUCK THREE TIMES", "2  SHENZHEN   THREE LEADERS MEET",
               "   AROUND THE WORLD", "   THE ECHO       1945"]
WEEK_LINE = "ISSUE 900   16 TO 21 NOV 2026   CLOSED SAT 21 NOV 14:17 UTC"


def _play(title_lines=None, week_line=WEEK_LINE):
    """A v2 screenplay naming every subtype render_episode draws, plus the title's drawn macro."""
    return {
        "issue": 900, "as_of": "2026-11-21T14:17:37Z",
        "news": {"edition": {"cutoff_utc": "2026-11-21T14:17:37Z"}},
        "parts": [
            {"id": "p-clock", "segment": "clock", "shots": [
                {"id": "G-CLOCK", "kind": "graphic", "subtype": "clock", "asset": "g-clock", "start_s": 0}]},
            {"id": "p-title", "segment": "title", "shots": [
                {"id": "T-MACRO", "kind": "archive_video", "start_s": 6, "dur_s": 8,
                 "shows": {"title_lines": list(title_lines or TITLE_LINES),
                           "week_line": week_line}}]},
            {"id": "p-lead", "segment": "lead", "shots": [
                {"id": "S-SLATE", "kind": "graphic", "subtype": "lower_third", "variant": "slate", "start_s": 14,
                 "end_s": 18, "shows": {"lines": ["KERCH · TUE 17 NOV"]}},
                {"id": "S-PAGE", "kind": "graphic", "subtype": "page", "asset": "g-page", "start_s": 18, "dur_s": 4.0},
                {"id": "S-PAGE-AGAIN", "kind": "graphic", "subtype": "page", "asset": "g-page", "start_s": 30,
                 "dur_s": 12.0},
                {"id": "G-BUMP", "kind": "graphic", "subtype": "bumper", "start_s": 40},
                {"id": "G-LOC", "kind": "graphic", "subtype": "locator", "start_s": 42},
                {"id": "G-BS", "kind": "graphic", "subtype": "brief_strip", "start_s": 46},
                {"id": "G-SOT", "kind": "graphic", "subtype": "sot_super", "start_s": 50}]},
            {"id": "p-credits", "segment": "credits", "shots": [
                {"id": "G-CREDITS", "kind": "graphic", "subtype": "credits", "start_s": 60},
                {"id": "G-END", "kind": "graphic", "subtype": "end_board", "start_s": 70}]},
        ],
    }


def test_render_week33_is_byte_for_byte_the_frozen_v1_code():
    assert hashlib.sha256(inspect.getsource(render.render_week33).encode()).hexdigest() == WEEK33_SOURCE_SHA256


def test_the_v2_release_is_the_monday_21_utc_after_the_cutoff_and_nominal():
    assert render.v2_release({"news": {"edition": {"cutoff_utc": "2026-11-21T14:17:37Z"}}}) == ("2026-11-23T21:00:00Z", True)
    assert render.v2_release({"news": {"edition": {"cutoff_utc": "2026-11-23T21:00:00Z"}}}) == ("2026-11-30T21:00:00Z", True)


def test_the_title_prints_the_rundowns_own_slugs():
    shot, tm = render.title_spec(_play(), RUNDOWN2)
    assert shot["id"] == "T-MACRO" and list(tm.lines) == TITLE_LINES     # packages in rank order, then the segments
    assert tm.week_line == WEEK_LINE and tm.print_window_s == 8.0


def test_a_title_line_the_rundown_does_not_print_is_refused():
    rundown = dict(RUNDOWN2, stories=[dict(STORIES[0], slug="SOMETHING ELSE"), *STORIES[1:]])
    with pytest.raises(ValueError, match="not the rundown's"):
        render.title_spec(_play(), rundown)


def test_a_week_line_the_rundown_does_not_print_is_refused():
    with pytest.raises(ValueError, match="week_line"):
        render.title_spec(_play(week_line="ISSUE 900   16 TO 21 NOV 2026"), RUNDOWN2)


def test_the_title_draws_the_echo_picks_year_and_refuses_a_stale_pick():
    rundown = dict(RUNDOWN2, echo={"id": "suez-crisis", "date_display": "July 26 - November 7, 1956"})
    lines = TITLE_LINES[:3] + ["   THE ECHO       1956"]
    _, tm = render.title_spec(_play(lines), rundown, {"chosen": {"slug": "suez-crisis"}})
    assert tm.lines[-1] == "   THE ECHO       1956"
    with pytest.raises(ValueError, match="stale"):
        render.title_spec(_play(lines), rundown, {"year": 1945, "chosen": {"slug": "yalta-conference-1945"}})


def test_no_title_shot_draws_no_title():
    play = _play()
    play["parts"] = [p for p in play["parts"] if p["segment"] != "title"]
    assert render.title_spec(play, RUNDOWN2) is None


@pytest.mark.parametrize("subtype", ["count"])
def test_a_subtype_still_not_drawn_raises_before_any_browser(subtype, tmp_path, monkeypatch):
    monkeypatch.setattr(render.shoot, "chromium", lambda: (_ for _ in ()).throw(AssertionError("a browser opened")))
    play = {"parts": [{"id": "p1", "segment": "lead",
                       "shots": [{"id": "G1", "kind": "graphic", "subtype": subtype, "mark": "DRAWN", "start_s": 0}]}]}
    with pytest.raises(NotImplementedError, match=subtype):
        render.render_episode(play, tmp_path)


def test_every_subtype_a_v2_screenplay_names_is_drawn():
    subtypes = {g["shot"]["subtype"] for g in render.graphics_shots(_play())}
    assert subtypes == set(render.V2_RENDERERS)


def test_a_graphic_two_shots_share_is_drawn_once_for_its_longest_use(tmp_path, monkeypatch):
    drawn = []

    class _Browser:
        def __enter__(self):
            return object()

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(render.shoot, "chromium", lambda: _Browser())
    fakes = {k: (lambda run, g, PH, ctx=None: drawn.append((g["shot"]["id"], g["shot"].get("dur_s"))))
             for k in render.V2_RENDERERS}
    monkeypatch.setattr(render, "V2_RENDERERS", fakes)
    render.render_episode(_play(), tmp_path)
    ids = [d[0] for d in drawn]
    assert ids.count("g-page") == 1 and "S-PAGE" not in ids and "g-clock" in ids
    assert ("g-page", 12.0) in drawn                     # S-PAGE-AGAIN (12 s) is longer than S-PAGE (4 s)
    drawn.clear()
    render.render_episode(_play(), tmp_path, until_s=20)                   # a check slice: first used before 20 s
    assert [d[0] for d in drawn] == ["g-clock", "S-SLATE", "g-page"]


KREMLIN = "We will never accept the annexation of our territory by anyone."
WORDS = "The three heads of state reaffirmed that a nuclear war cannot be won and must never be fought."


def _page_shot(body, source_id="e900-declaration", **kw):
    return {"id": "g-p", "subtype": "page", "dot_label": "RELEASED BY THE WHITE HOUSE", **kw,
            "page": {"source_id": source_id, "title": ["JOINT DECLARATION"], "body": body,
                     "source": "The White House, 19 Nov 2026"}}


def _records():
    from studio.graphics import data
    h = data._sha256_text(WORDS)
    rights = {"items": [{"id": "e900-declaration"}, {"id": "e900-presser"}],
              "transcripts": [{"id": "t-presser", "item_id": "e900-presser", "text": "We met today.  We spoke for 3 hours. We agreed on it."}]}
    rundown = {"stories": [{"id": "e900-declaration", "extracts": [{"quote": WORDS, "quote_sha256": h}]},
                           {"id": "story-kremlin", "extracts": [{"quote": KREMLIN, "quote_sha256": data._sha256_text(KREMLIN)},
                                                                {"quote": "a forged line", "quote_sha256": h}]}]}
    return data.page_records(rights, rundown)


def test_a_page_is_held_to_its_record_and_a_paraphrase_is_refused():
    from studio.graphics import data
    recs = _records()
    assert data.page_record_problems(data.page_spec(_page_shot([WORDS])), recs) == []          # an extract's hash
    cut = "We met today. […] We agreed on it."
    assert data.page_record_problems(data.page_spec(_page_shot([cut], "e900-presser")), recs) == []   # runs in a text
    assert data.page_record_problems(data.page_spec(_page_shot([cut], "t-presser")), recs) == []
    paraphrase = "The three leaders agreed a nuclear war can never be won."
    probs = data.page_record_problems(data.page_spec(_page_shot([WORDS, paraphrase])), recs)
    assert len(probs) == 1 and "paragraph 2 is not the record's words" in probs[0]
    assert data.page_record_problems(data.page_spec(_page_shot(["We met today. […] We left it."], "e900-presser")), recs)
    assert "names no rights-ledger item" in data.page_record_problems(
        data.page_spec(_page_shot([WORDS], "nowhere")), recs)[0]
    assert data.page_record_problems(data.page_spec(_page_shot([WORDS])), None)


def test_render_refuses_a_paraphrased_page_before_any_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(render.shoot, "chromium", lambda: (_ for _ in ()).throw(AssertionError("a browser opened")))
    g = {"part_id": "p", "shot": _page_shot(["A nuclear war, the leaders said, cannot be won."])}
    with pytest.raises(ValueError, match="refused: .*not the record's words"):
        render._render_page(None, g, {}, {"records": _records()})


def test_a_page_sets_no_party_label_and_every_numeral_in_mono():
    from studio.graphics import data, typeset
    spec = data.page_spec(_page_shot(["On 19 November, 3 heads of state met; 1,200 people watched."]))
    html = typeset.page_html(spec, tokens_css="t", frame_css="f")
    assert "RELEASED BY" not in html and "pg-party" not in html            # T5: off screen until T6's lint
    assert _unwrapped_digits(html) == []
    assert '<span class="bc-mono">1,200</span>' in html and '<span class="bc-mono">19</span>' in html


def _unwrapped_digits(html):
    """Digits in the page's text that sit outside a bc-mono span (attributes and <title> are not page text)."""
    from html.parser import HTMLParser

    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stack, self.bad, self.sheet = [], [], 0

        def handle_starttag(self, tag, attrs):
            cls = dict(attrs).get("class") or ""
            self.stack.append(cls)
            self.sheet += "pg-sheet" in cls

        def handle_endtag(self, tag):
            cls = self.stack.pop() if self.stack else ""
            self.sheet -= "pg-sheet" in cls

        def handle_data(self, d):
            if self.sheet and any(c.isdigit() for c in d) and "bc-mono" not in (self.stack[-1] if self.stack else ""):
                self.bad.append(d)
    p = P()
    p.feed(html)
    return p.bad


def test_no_page_rule_on_paper_uses_chrome_only_chrome_deep():
    css = (ROOT / "studio" / "graphics" / "graphics.css").read_text(encoding="utf-8")
    import re
    rules = re.findall(r"(\.pg-[^{]*)\{([^}]*)\}", css)
    assert rules and not [sel for sel, body in rules if re.search(r"var\(--o-chrome\)", body)]
    assert "--o-chrome-deep" in dict((s.strip(), b) for s, b in rules)[".pg-source"]


def test_a_page_escapes_every_value_it_sets():
    from html.parser import HTMLParser
    from studio.graphics import data, typeset
    evil = '"><img src=x onerror=alert(1)>'
    html = typeset.page_html(data.page_spec({"id": "g-p", "dot_label": "RELEASED BY " + evil,
                                             "page": {"source_id": evil, "title": [evil], "body": [evil], "source": evil}}),
                             tokens_css="t", frame_css="f")

    class P(HTMLParser):
        tags, aria, text = [], [], []

        def handle_starttag(self, tag, attrs):
            self.tags.append(tag)
            self.aria += [v for k, v in attrs if k == "aria-label"]

        def handle_data(self, d):
            self.text.append(d)
    p = P()
    p.feed(html)
    assert "img" not in p.tags and p.aria == [evil]                         # the attribute holds the value, inert
    assert "".join(p.text).count(evil) == 4                                # <title>, head line, body, source as text


@pytest.mark.parametrize("drop,why", [("body", "verbatim"), ("source_id", "source_id"), ("source", "source line")])
def test_a_page_without_its_words_or_its_source_is_refused(drop, why):
    from studio.graphics import data
    pg = {"source_id": "x", "body": ["words"], "source": "a line"}
    pg.pop(drop)
    with pytest.raises(ValueError, match=why):
        data.page_spec({"id": "g-p", "page": pg})
    with pytest.raises(ValueError, match="names its document"):
        data.page_spec({"id": "g-p"})


@pytest.mark.parametrize("lines", [
    TITLE_LINES + [WEEK_LINE],                                     # typeset.title_rows prints it: it would print twice
    TITLE_LINES[:2] + ["3  OSLO       A BRIEF IS NOT ON THE TITLE"] + TITLE_LINES[2:],   # a brief is never a line
    TITLE_LINES[:2],                                               # bible d: the two segment lines are printed too
    TITLE_LINES[:2] + [WEEK_LINE],                                 # #50's accepted shape, refused since ticket 7
])
def test_a_title_with_any_line_but_the_recompositors_is_refused(lines):
    with pytest.raises(ValueError, match="title_lines"):
        render.title_spec(_play(lines), RUNDOWN2)


def test_credits_carry_only_the_disclosures_of_items_the_screenplay_cites():
    rights = {"items": [{"id": "e900-dvids-1", "disclosure": "DoW does not endorse."},
                        {"id": "e900-dvids-10", "disclosure": "Never cited."}]}
    play = {"parts": [{"shots": [{"id": "S-1", "asset": "e900-dvids-1"}]}]}
    assert render.cited_ids(play, rights) == {"e900-dvids-1"}             # a whole token, never a prefix


def _plan_episode(tmp_path, items):
    ep = tmp_path / "ep"
    ep.mkdir()
    (ep / "graphics-plan.json").write_text(json.dumps({"schema": "omnibus.graphics-plan/1", "items": items}),
                                           encoding="utf-8")
    return ep, {"ledgers": {"graphics": {"path": "graphics-plan.json", "media": "D:/omnibus-media/900/graphics"}}}


def test_a_graphic_is_ledgered_by_its_plan_item_and_dated_from_the_plan(tmp_path):
    from studio.graphics import ledger
    ep, play = _plan_episode(tmp_path, [{"id": "g-clock", "content_date": "2026-11-21", "content_basis": "the cutoff"}])
    e = ledger.LedgerEntry(id="g-clock", subtype="clock", data_ref="release", source_template_sha256="0" * 64,
                           output_path="x.mov", output_sha256="0" * 64, frames=180, extra={})
    stray = ledger.LedgerEntry(id="g-unplanned", subtype="page", data_ref="x", source_template_sha256="0" * 64,
                               output_path="y.mov", output_sha256="0" * 64, frames=10, extra={})
    render.plan_fields([e, stray], ep, play)
    assert e.extra == {"content_date": "2026-11-21", "content_basis": "the cutoff"}
    assert stray.extra == {}                                                # never guessed: A0 refuses it


def test_use_drawn_points_a_plan_screenplay_at_the_drawn_ledger_only():
    from studio.news import graphics_ledger as GL
    play = {"ledgers": {"graphics": {"path": "graphics-plan.json", "media": "D:/m/900/graphics"}, "rights": "r.json"}}
    out = GL.use_drawn(play, {"schema": GL.PLAN_SCHEMA, "items": []})
    assert out["ledgers"]["graphics"] == {"path": "graphics-ledger.json", "media": "D:/m/900/graphics", "format": GL.FORMAT}
    assert out["ledgers"]["rights"] == "r.json" and play["ledgers"]["graphics"]["path"] == "graphics-plan.json"
    assert GL.use_drawn(play, [{"id": "a drawn ledger"}]) is play


def test_the_runner_lays_rights_media_where_each_screenplay_names_them(tmp_path):
    from studio.engine import mediaroot as MR
    env = {"OMNIBUS_MEDIA_ROOT": "/home/runner/omnibus-media"}
    ep = tmp_path / "900"
    ep.mkdir()
    (ep / "screenplay.json").write_text(json.dumps(
        {"ledgers": {"rights": {"path": "rights-ledger.json", "media": "D:/omnibus-media/900"}}}), encoding="utf-8")
    assert MR.rights_dir(ep, env) == "/home/runner/omnibus-media/900"
    assert MR.rights_dir(ROOT / "episodes" / "33", env) == "/home/runner/omnibus-media/33/media/33"
    (ep / "screenplay.json").write_text(json.dumps({"ledgers": {"rights": "ledgers/rights.json"}}), encoding="utf-8")
    assert MR.rights_dir(ep, env) == (ep / "ledgers").as_posix()


def test_a_quote_recorded_under_another_record_is_refused():
    """A White House page whose words are an extract recorded under the Kremlin's story is refused."""
    from studio.graphics import data
    recs = _records()
    wh = data.page_spec(_page_shot([KREMLIN], "e900-declaration"))
    assert "paragraph 1 is not the record's words" in data.page_record_problems(wh, recs)[0]
    assert data.page_record_problems(data.page_spec(_page_shot([KREMLIN], "story-kremlin")), recs) == []
    assert WORDS not in recs.extract_texts["story-kremlin"]                     # a quote that does not hash is not kept


def test_cut_runs_must_be_in_order_and_long_enough():
    from studio.graphics import data
    recs = data.page_records({"items": [{"id": "k"}], "transcripts": [
        {"id": "t-k", "item_id": "k", "text": KREMLIN}]})
    ok = "We will never accept [\u2026] of our territory by anyone."
    assert data.page_record_problems(data.page_spec(_page_shot([ok], "k")), recs) == []
    reordered = "the annexation of our territory [\u2026] We will never accept"
    assert "not the record's words" in data.page_record_problems(data.page_spec(_page_shot([reordered], "k")), recs)[0]
    short = "annexation. [\u2026] We will never"
    assert "under 3 words" in data.page_record_problems(data.page_spec(_page_shot([short], "k")), recs)[0]
    overlap = "We will never accept the [\u2026] accept the annexation of"
    assert data.page_record_problems(data.page_spec(_page_shot([overlap], "k")), recs)


DEAL = "The deal is unacceptable to the three parties and remains nonbinding for all of them. Talks resume in March."


def test_runs_stand_as_whole_words_and_an_uncut_paragraph_is_whole():
    from studio.graphics import data
    recs = data.page_records({"items": [{"id": "d"}], "transcripts": [{"id": "t-d", "item_id": "d", "text": DEAL}]})

    def probs(para):
        return data.page_record_problems(data.page_spec(_page_shot([para], "d")), recs)
    assert probs("acceptable to the three parties [\u2026] binding for all of them. [\u2026]")   # inside words
    assert probs("The deal is unacceptable to the three parties and remains nonbinding for all of th")
    assert probs("The deal is unacceptable to the three parties and remains nonbinding for all of them.")  # a part, uncut
    assert probs("The deal is unacceptable [\u2026] nonbinding for all of them.")   # drops the end with no cut there
    assert probs("The deal is unacceptable [\u2026] nonbinding for all of them. [\u2026]") == []   # word-bounded cuts
    assert probs(DEAL) == []                                                               # the whole text


NAVY = "It is not true that the U.S. Navy struck the ship. The review continues."


def test_a_part_without_a_visible_cut_or_a_cut_that_drops_a_negation_is_refused():
    from studio.graphics import data
    recs = data.page_records({"items": [{"id": "n"}], "transcripts": [{"id": "t-n", "item_id": "n", "text": NAVY}]})

    def probs(para):
        return data.page_record_problems(data.page_spec(_page_shot([para], "n")), recs)
    assert probs("Navy struck the ship.")
    assert probs("Navy struck the ship. The review continues.")
    assert "negation" in probs("[\u2026] the U.S. Navy struck the ship. [\u2026]")[0]
    assert probs("[\u2026] the U.S. Navy struck the ship.")              # cut before it, the rest dropped unmarked
    assert probs("It is not true that the U.S. Navy struck the ship. [\u2026]") == []
    assert probs(NAVY) == []
