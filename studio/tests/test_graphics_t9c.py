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
    {"slot": "lead", "place": "KERCH", "slug": "THE BRIDGE IS STRUCK THREE TIMES"},
    {"slot": "package_2", "place": "SHENZHEN", "slug": "THREE LEADERS MEET"},
    {"slot": "brief_3", "place": "OSLO", "slug": "A BRIEF IS NOT ON THE TITLE"},
]
TITLE_LINES = ["1  KERCH      THE BRIDGE IS STRUCK THREE TIMES", "2  SHENZHEN   THREE LEADERS MEET"]


def _play(title_lines=None):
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
                           "week_line": "ISSUE 900   16 TO 21 NOV 2026"}}]},
            {"id": "p-lead", "segment": "lead", "shots": [
                {"id": "S-SLATE", "kind": "graphic", "subtype": "lower_third", "variant": "slate", "start_s": 14,
                 "end_s": 18, "shows": {"lines": ["KERCH · TUE 17 NOV"]}},
                {"id": "S-PAGE", "kind": "graphic", "subtype": "page", "asset": "g-page", "start_s": 18},
                {"id": "S-PAGE-AGAIN", "kind": "graphic", "subtype": "page", "asset": "g-page", "start_s": 30},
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
    shot, tm = render.title_spec(_play(), {"stories": STORIES})
    assert shot["id"] == "T-MACRO" and list(tm.lines) == TITLE_LINES     # the lead and packages only, in slot order
    assert tm.week_line.startswith("ISSUE 900") and tm.print_window_s == 8.0


def test_a_title_line_the_rundown_does_not_print_is_refused():
    stories = [dict(STORIES[0], slug="SOMETHING ELSE"), *STORIES[1:]]
    with pytest.raises(ValueError, match="not the rundown's"):
        render.title_spec(_play(), {"stories": stories})


def test_no_title_shot_draws_no_title():
    play = _play()
    play["parts"] = [p for p in play["parts"] if p["segment"] != "title"]
    assert render.title_spec(play, {"stories": STORIES}) is None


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


def test_a_graphic_two_shots_share_is_drawn_once_under_its_plan_id(tmp_path, monkeypatch):
    drawn = []

    class _Browser:
        def __enter__(self):
            return object()

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(render.shoot, "chromium", lambda: _Browser())
    fakes = {k: (lambda run, g, PH, ctx=None: drawn.append(g["shot"]["id"])) for k in render.V2_RENDERERS}
    monkeypatch.setattr(render, "V2_RENDERERS", fakes)
    render.render_episode(_play(), tmp_path)
    assert drawn.count("g-page") == 1 and "S-PAGE" not in drawn and "g-clock" in drawn
    drawn.clear()
    render.render_episode(_play(), tmp_path, until_s=20)                   # a check slice: what starts before 20 s
    assert drawn == ["g-clock", "S-SLATE", "g-page"]


def test_a_page_with_its_verbatim_words_source_id_and_source_line():
    from studio.graphics import data, typeset
    shot = {"id": "g-p", "subtype": "page", "dot_label": "RELEASED BY THE WHITE HOUSE",
            "page": {"source_id": "e900-declaration", "title": ["JOINT DECLARATION"],
                     "body": ["The three heads of state reaffirmed that a nuclear war cannot be won."],
                     "source": "The White House, 19 Nov 2026"}}
    spec = data.page_spec(shot)
    assert spec.party_label == "RELEASED BY THE WHITE HOUSE" and not spec.echo
    html = typeset.page_html(spec, tokens_css="t", frame_css="f")
    assert "a nuclear war cannot be won." in html and "RELEASED BY THE WHITE HOUSE" in html


def test_a_page_escapes_every_value_it_sets():
    from studio.graphics import data, typeset
    evil = '"><img src=x onerror=alert(1)>'

    def page(v):
        return typeset.page_html(data.page_spec({"id": "g-p", "dot_label": "RELEASED BY " + v,
                                                 "page": {"source_id": v, "title": [v], "body": [v], "source": v}}),
                                 tokens_css="t", frame_css="f")
    # the evil page is the plain page with each value set as inert text: <title>, aria-label, party, head, body, source
    assert page(evil) == page("PLAIN").replace("PLAIN", "&quot;&gt;&lt;img src=x onerror=alert(1)&gt;")
    assert page("PLAIN").count("PLAIN") == 6


@pytest.mark.parametrize("drop,why", [("body", "verbatim"), ("source_id", "source_id"), ("source", "source line")])
def test_a_page_without_its_words_or_its_source_is_refused(drop, why):
    from studio.graphics import data
    pg = {"source_id": "x", "body": ["words"], "source": "a line"}
    pg.pop(drop)
    with pytest.raises(ValueError, match=why):
        data.page_spec({"id": "g-p", "page": pg})
    with pytest.raises(ValueError, match="names its document"):
        data.page_spec({"id": "g-p"})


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
