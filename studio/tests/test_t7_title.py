# Net-new in omnibus (show bible v2, ticket 7).
"""``studio/news/title.py`` (the recompositor) and ``studio/news/lints.py``'s ``title-lines-from-rundown``.

The pure-function tests below are checked, line for line, against issue 35's real rundown and echo pick
(``episodes/35/rundown.json``, ``echo-pick.json``, PR #43): the recompositor's output equals the issue 35
screenplay's title part exactly, so this is not a made-up expectation. The lint tests reuse the v2 fixture
(``fixture_news/episode_v2.py``), whose title part is itself built by ``title.recompose`` (so the fixture can
never silently drift from this module)."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixture_news"))
import episode_v2 as EP2  # noqa: E402

from studio.news import lints as NL  # noqa: E402
from studio.news import title as TITLE  # noqa: E402

# Issue 35's real rundown and echo pick (PR #43, t9b/screenplay-35), trimmed to what this module reads.
ISSUE_35_RUNDOWN = {
    "schema": "omnibus.rundown/2",
    "edition": {"issue": 35, "cutoff_utc": "2026-11-21T14:17:37Z",
                "archive_commit": "b8dcf8752b2ddbb903c3e9a0ed05f29d3a98d82c",
                "window": {"from": "2026-11-16", "to": "2026-11-21"}},
    "stories": [
        {"rank": 1, "place": "KERCH", "slug": "THE BRIDGE IS STRUCK THREE TIMES", "slot": "lead"},
        {"rank": 2, "place": "BRUSSELS", "slug": "THE UK AND EU SIGN THREE DEALS", "slot": "package_2"},
        {"rank": 3, "place": "THE GULF", "slug": "QESHM IS STRUCK, DRONES AT BASES", "slot": "package_3"},
        {"rank": 4, "place": "SHENZHEN", "slug": "THREE LEADERS SIGN A DECLARATION", "slot": "package_4"},
        {"rank": 5, "place": "THE HAGUE", "slug": "COURT FINDS GENOCIDE IN MYANMAR", "slot": "package_5"},
        {"rank": 6, "place": "RIYADH", "slug": "MISSILES ARE STOPPED OVER RIYADH", "slot": "brief_1"},
    ],
    "echo": {"id": "yalta-conference-1945", "bank_commit": "e635665870796d6a37061be47f850260894f5565"},
}
ISSUE_35_ECHO_PICK = {"year": 1945, "chosen": {"slug": "yalta-conference-1945"}}
ISSUE_35_WANT = {
    "title_lines": [
        "1  KERCH      THE BRIDGE IS STRUCK THREE TIMES",
        "2  BRUSSELS   THE UK AND EU SIGN THREE DEALS",
        "3  THE GULF   QESHM IS STRUCK, DRONES AT BASES",
        "4  SHENZHEN   THREE LEADERS SIGN A DECLARATION",
        "5  THE HAGUE  COURT FINDS GENOCIDE IN MYANMAR",
        "   AROUND THE WORLD",
        "   THE ECHO       1945",
    ],
    "week_line": "ISSUE 35   16 TO 21 NOV 2026   CLOSED SAT 21 NOV 14:17 UTC",
    "signon": "This is void omnibus. The week of sixteen November, on the record.",
}


def test_recompose_matches_issue_35_verbatim():
    assert TITLE.recompose(ISSUE_35_RUNDOWN, ISSUE_35_ECHO_PICK) == ISSUE_35_WANT


def test_rank_line_formula():
    assert TITLE.rank_line(1, "SHENZHEN", "THREE LEADERS SIGN A DECLARATION") == \
        "1  SHENZHEN   THREE LEADERS SIGN A DECLARATION"
    assert TITLE.rank_line(2, "KERCH", "THE BRIDGE IS STRUCK THREE TIMES") == \
        "2  KERCH      THE BRIDGE IS STRUCK THREE TIMES"


def test_rank_line_refuses_an_over_length_slug_or_line():
    with pytest.raises(ValueError, match="32"):
        TITLE.rank_line(1, "SHENZHEN", "X" * 33)
    with pytest.raises(ValueError, match="48"):
        TITLE.rank_line(1, "A VERY LONG PLACE NAME INDEED", "X" * 20)


def test_echo_line_verbatim():
    assert TITLE.echo_line(1945) == "   THE ECHO       1945"
    assert TITLE.echo_line("1962") == "   THE ECHO       1962"


def test_briefs_line_is_fixed():
    assert TITLE.BRIEFS_LINE == "   AROUND THE WORLD"


def test_packages_in_rank_order_excludes_briefs_and_sorts_by_rank():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["stories"].reverse()      # out of order on purpose: the function sorts, never trusts list order
    got = [s["rank"] for s in TITLE.packages_in_rank_order(rundown)]
    assert got == [1, 2, 3, 4, 5]      # brief_1 (rank 6) is never a package line


def test_packages_in_rank_order_raises_on_a_malformed_story():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    del rundown["stories"][0]["slug"]
    with pytest.raises(ValueError, match="slug"):
        TITLE.packages_in_rank_order(rundown)


@pytest.mark.parametrize("n,want", [(1, "one"), (9, "nine"), (10, "ten"), (16, "sixteen"), (19, "nineteen"),
                                     (20, "twenty"), (21, "twenty-one"), (30, "thirty"), (31, "thirty-one")])
def test_spoken_cardinal(n, want):
    assert TITLE.spoken_cardinal(n) == want


@pytest.mark.parametrize("n", [0, 32, -1, 1.5, True])
def test_spoken_cardinal_refuses_out_of_range(n):
    with pytest.raises(ValueError):
        TITLE.spoken_cardinal(n)


def test_week_line_truncates_the_cutoff_to_the_minute_never_rounds():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["edition"]["cutoff_utc"] = "2026-11-21T14:17:59Z"   # 59 seconds past the minute: still prints 14:17
    assert TITLE.week_line(rundown) == ISSUE_35_WANT["week_line"]


def test_week_line_accepts_a_cutoff_with_no_seconds():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["edition"]["cutoff_utc"] = "2026-11-21T14:17Z"
    assert TITLE.week_line(rundown) == ISSUE_35_WANT["week_line"]


def test_week_line_spans_two_months_when_the_window_does():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["edition"]["window"] = {"from": "2026-10-29", "to": "2026-11-02"}
    rundown["edition"]["cutoff_utc"] = "2026-11-02T12:00:00Z"
    assert TITLE.week_line(rundown) == "ISSUE 35   29 OCT TO 2 NOV 2026   CLOSED MON 2 NOV 12:00 UTC"


def test_echo_year_prefers_the_echo_pick_then_the_rundowns_own_then_the_bank_id():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    yalta = {"slug": "yalta-conference-1945"}
    assert TITLE.echo_year(rundown, {"year": 1945, "chosen": yalta}) == "1945"
    assert TITLE.echo_year(rundown, None) == "1945"             # falls back to the id's -YYYY suffix
    assert TITLE.echo_year(rundown, {"year": 1944, "chosen": yalta}) == "1944"   # over the id: the pick's call
    rundown["echo"]["year"] = 1952
    assert TITLE.echo_year(rundown, None) == "1952"
    assert TITLE.echo_year(rundown, {"chosen": yalta}) == "1952"     # a pick stating no year defers to the rundown


def test_echo_year_refuses_a_pick_that_disagrees_with_the_rundown():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["echo"]["year"] = 1952
    with pytest.raises(ValueError, match="states 1962 but rundown.echo.year states 1952"):
        TITLE.echo_year(rundown, {"year": 1962, "chosen": {"slug": "yalta-conference-1945"}})
    rundown["echo"] = {"id": "yalta-conference-1945", "horizon": "1945-03-01"}
    with pytest.raises(ValueError, match="rundown.echo.horizon"):
        TITLE.echo_year(rundown, {"chosen": {"slug": "yalta-conference-1945", "as_of": "1946-01-01T00:00:00Z"}})


def test_echo_year_refuses_a_pick_that_names_no_entry_when_the_rundown_does():
    with pytest.raises(ValueError, match="names no entry"):
        TITLE.echo_year(ISSUE_35_RUNDOWN, {"year": 1945})
    assert TITLE.echo_year({"echo": {}}, {"year": 1945}) == "1945"   # with no rundown id, there is nothing to match


@pytest.mark.parametrize("year", [True, -1274, 45, "c. 1956", 1956.0])
def test_echo_year_refuses_a_year_field_that_is_not_a_plain_ad_year(year):
    with pytest.raises(ValueError, match="four-digit AD year"):
        TITLE.echo_year({"echo": {"year": year}}, None)


@pytest.mark.parametrize("horizon", ["c. 1956", "-1274-01-01", "1956"])
def test_echo_year_refuses_a_horizon_that_is_not_an_iso_date(horizon):
    with pytest.raises(ValueError, match="ISO date"):
        TITLE.echo_year({"echo": {"horizon": horizon}}, None)


def test_echo_year_raises_with_none_of_the_three():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["echo"] = {"id": "cuban-missile-crisis"}      # no -YYYY suffix, no year field
    with pytest.raises(ValueError, match="year"):
        TITLE.echo_year(rundown, None)


def test_echo_year_reads_issue_35s_real_pick_shape():
    """Issue 35's echo-pick.json names its entry in chosen.slug and states year and chosen.as_of."""
    pick = {"year": 1945, "chosen": {"slug": "yalta-conference-1945", "as_of": "1945-03-01T23:59:00-04:00"}}
    assert TITLE.echo_year(ISSUE_35_RUNDOWN, pick) == "1945"
    assert TITLE.echo_year(ISSUE_35_RUNDOWN, {"chosen": pick["chosen"]}) == "1945"     # the horizon's year


def test_echo_year_horizon_then_date_display_then_the_id():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["echo"] = {"id": "x-1940", "date_display": "February 4 to 11, 1945", "horizon": "1944-12-31"}
    assert TITLE.echo_year(rundown, None) == "1944"
    del rundown["echo"]["horizon"]
    assert TITLE.echo_year(rundown, None) == "1945"
    del rundown["echo"]["date_display"]
    assert TITLE.echo_year(rundown, None) == "1940"


@pytest.mark.parametrize("display", [
    "June 24, 1948 - May 12, 1949",       # two years
    "802-1431",                           # void news's angkor-khmer-empire at bb438244: a span, not 1431
    "Winter 1814-15",                     # a span across a new year, not 1814
    "c. 1956",                            # approximate
    "circa 1956",
    "1274 BCE",                           # an era: never printed as AD
    "44 BC",
    "15th century",
    "1950s",                              # a decade
    "1956?",
    "300",                                # not four digits
])
def test_display_year_refuses_anything_but_one_plain_year(display):
    with pytest.raises(ValueError):
        TITLE.display_year(display)
    rundown = {"echo": {"id": "an-entry", "date_display": display}}
    with pytest.raises(ValueError):
        TITLE.echo_year(rundown, None)


@pytest.mark.parametrize("display,year", [
    ("July 26 - November 7, 1956", "1956"),       # issue 37's Suez, at void news bb438244
    ("February 4 to 11, 1945", "1945"),           # a day range in one month
    ("4 February 1945", "1945"),
    ("1962", "1962"),
    ("October 1962", "1962"),
])
def test_display_year_reads_one_plain_year(display, year):
    assert TITLE.display_year(display) == year


def test_display_year_is_none_with_no_number():
    assert TITLE.display_year("undated") is None and TITLE.display_year(None) is None


def test_a_span_id_has_no_year_suffix():
    assert TITLE.ECHO_YEAR_RE.search("angkor-khmer-empire-802-1431") is None
    with pytest.raises(ValueError, match="year"):
        TITLE.echo_year({"echo": {"id": "angkor-khmer-empire-802-1431"}}, None)


@pytest.mark.parametrize("rank", ["1", True, 1.0])
def test_a_rank_that_is_not_an_integer_is_refused(rank):
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["stories"][0]["rank"] = rank
    with pytest.raises(ValueError, match="not an integer"):
        TITLE.packages_in_rank_order(rundown)


def test_week_line_across_a_new_year_names_both_years():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    rundown["edition"]["window"] = {"from": "2026-12-29", "to": "2027-01-04"}
    rundown["edition"]["cutoff_utc"] = "2027-01-04T09:30:00Z"
    assert TITLE.week_line(rundown) == "ISSUE 35   29 DEC 2026 TO 4 JAN 2027   CLOSED MON 4 JAN 09:30 UTC"


def test_packages_with_a_rank_gap_are_refused():
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    del rundown["stories"][2]                               # rank 3 dropped, the rest not renumbered
    with pytest.raises(ValueError, match="renormalise"):
        TITLE.packages_in_rank_order(rundown)


# --------------------------------------------------------------------------
# Issue 37 (episodes/37/rundown.json, #49): a late Echo from void's history bank, picked in rundown-edit.json
# (docs/decisions/2026-12-11-issue-37-echo-is-suez-picked-late.md), and stories whose slug and place the
# screenplay ticket has not written yet.
# --------------------------------------------------------------------------

ISSUE_37 = Path(__file__).resolve().parents[2] / "episodes" / "37"


def _issue_37(name="rundown.json"):
    return json.loads((ISSUE_37 / name).read_text(encoding="utf-8"))


def test_issue_37_week_line_and_signon():
    rundown = _issue_37()
    assert TITLE.week_line(rundown) == "ISSUE 37   30 NOV TO 6 DEC 2026   CLOSED SUN 6 DEC 09:06 UTC"
    assert TITLE.signon_line(rundown) == "This is void omnibus. The week of thirty November, on the record."


def test_issue_37_echo_is_suez_1956_from_the_late_pick():
    rundown, edit = _issue_37(), _issue_37("rundown-edit.json")
    assert rundown["echo"] == edit["echo"]                 # the normaliser carried rundown-edit's late pick as written
    assert rundown["echo"]["id"] == "suez-crisis" and rundown["echo"]["advance_pick"] is False
    assert "year" not in rundown["echo"] and rundown["echo"]["horizon"] is None
    assert TITLE.echo_year(rundown, None) == "1956"        # no echo pick yet: the history record's span states 1956
    assert TITLE.echo_line(TITLE.echo_year(rundown)) == "   THE ECHO       1956"
    # When the screenplay ticket writes echo-pick.json for Suez, its year and horizon lead; a pick still naming
    # another entry (written before the late pick replaced it) is stale and refused, never printed.
    assert TITLE.echo_year(rundown, {"chosen": {"slug": "suez-crisis", "as_of": "1956-11-06T23:59:00Z"}}) == "1956"
    with pytest.raises(ValueError, match="stale"):
        TITLE.echo_year(rundown, {"year": 1945, "chosen": {"slug": "yalta-conference-1945"}})


def test_issue_37_title_waits_for_slug_and_place():
    """No story in the committed rundown has its slug or place yet: the title never prints invented text, so it
    cannot be recomposited until rundown-edit.json writes them, and says which field is missing."""
    rundown = _issue_37()
    assert all(s.get("slug") is None and s.get("place") is None for s in rundown["stories"])
    with pytest.raises(ValueError, match="slot 'lead' has no (slug|place)"):
        TITLE.recompose(rundown)


def test_issue_37_title_once_slugs_are_written(tmp_path):
    """With a slug and place on each package (written here, in memory only, as rundown-edit.json's stories will
    write them), issue 37's title is its four packages in rank order, the briefs line, and Suez's 1956; the
    renderer draws exactly that, and the CLI rebuilds a stale screenplay from it."""
    from studio.graphics import render
    rundown = _issue_37()
    for s in rundown["stories"]:
        s["place"], s["slug"] = f"PLACE {s['rank']}", f"SLUG OF RANK {s['rank']}"
    want = TITLE.recompose(rundown)
    assert want["title_lines"] == [
        "1  PLACE 1    SLUG OF RANK 1",
        "2  PLACE 2    SLUG OF RANK 2",
        "3  PLACE 3    SLUG OF RANK 3",
        "4  PLACE 4    SLUG OF RANK 4",
        "   AROUND THE WORLD",
        "   THE ECHO       1956",
    ]
    play = {"news": {"rundown": "rundown.json"}, "parts": [{"id": "p-title", "segment": "title", "shots": [
        {"id": "T-MACRO", "kind": "drawn", "dur_s": 15.4,
         "shows": {"title_lines": want["title_lines"][:4], "week_line": want["week_line"]}}],
        "lines": [{"id": "L1", "kind": "signon", "text": "stale"}]}]}
    with pytest.raises(ValueError, match="title_lines"):
        render.title_spec(play, rundown)
    (tmp_path / "rundown.json").write_text(json.dumps(rundown), encoding="utf-8")
    (tmp_path / "screenplay.json").write_text(json.dumps(play), encoding="utf-8")
    assert TITLE.main([str(tmp_path), "--check"]) == 1
    assert TITLE.main([str(tmp_path), "--write"]) == 0
    assert TITLE.main([str(tmp_path), "--check"]) == 0
    fixed = json.loads((tmp_path / "screenplay.json").read_text(encoding="utf-8"))
    _, tm = render.title_spec(fixed, rundown)
    assert list(tm.lines) == want["title_lines"] and tm.week_line == want["week_line"]


def test_title_rows_keep_the_segment_lines_indent():
    """PR #52 review: the paper's rows are the recompositor's lines verbatim, three-column indent included, then the
    week line; the typeset HTML carries each row unchanged (.macro-rows prints with white-space: pre)."""
    import re
    from studio.graphics import data, render, typeset
    want = TITLE.recompose(ISSUE_35_RUNDOWN, ISSUE_35_ECHO_PICK)
    tm = data.TitleMacroSpec(lines=tuple(want["title_lines"]), week_line=want["week_line"], rate_cps=74.3)
    rows = typeset.title_rows(tm)
    assert rows == want["title_lines"] + [want["week_line"]]
    assert "   AROUND THE WORLD" in rows and "   THE ECHO       1945" in rows
    html = typeset.title_macro_html(tm, **{k: "" for k in render.PLACEHOLDERS})
    assert re.findall(r'<div class="macro-row" data-row="\d+"><span>([^<]*)</span></div>', html) == rows


def test_the_cli_says_why_issue_37_cannot_be_recomposited_yet(tmp_path, capsys):
    """The CLI reads only what a screenplay names (news.rundown, news.echo_pick, through lints._resolve_path):
    here the committed issue 37 rundown, by its repo path; it says which field the title still waits for."""
    (tmp_path / "screenplay.json").write_text(json.dumps(
        {"news": {"rundown": "episodes/37/rundown.json"}, "parts": []}), encoding="utf-8")
    assert TITLE.main([str(tmp_path)]) == 2
    err = capsys.readouterr().err
    assert "cannot be recomposited yet" in err and "slot 'lead' has no place" in err


def test_the_cli_reads_nothing_a_screenplay_does_not_name(tmp_path, capsys):
    assert TITLE.main([str(ISSUE_37)]) == 2                      # issue 37 has a rundown.json but no screenplay
    assert "no screenplay.json" in capsys.readouterr().err
    (tmp_path / "rundown.json").write_text(json.dumps(ISSUE_35_RUNDOWN), encoding="utf-8")
    (tmp_path / "echo-pick.json").write_text(json.dumps({"chosen": {"slug": "another-entry"}}), encoding="utf-8")
    (tmp_path / "screenplay.json").write_text(json.dumps({"news": {"rundown": "rundown.json"}, "parts": []}),
                                              encoding="utf-8")
    assert TITLE.main([str(tmp_path)]) == 0                      # echo-pick.json is not named, so it is not read
    assert "   THE ECHO       1945" in capsys.readouterr().out
    (tmp_path / "screenplay.json").write_text(json.dumps({"parts": []}), encoding="utf-8")
    assert TITLE.main([str(tmp_path)]) == 2
    assert "names no rundown" in capsys.readouterr().err


def _echo_bumper(play):
    return next(s for p in play["parts"] if p["segment"] == "echo" for s in p["shots"] if s.get("subtype") == "bumper")


def test_the_echo_bumpers_year_is_the_titles():
    play, _, inputs = EP2.episode()
    play = copy.deepcopy(play)
    assert TITLE.echo_year(inputs["rundown"], inputs["echo"]) == "1952"
    _echo_bumper(play)["shows"]["lines"] = ["THE ECHO", "ISSUE 99   2 TO 8 MAR 2026", "1952"]
    res = NL.title_lines_checks(play, inputs)
    assert any(c["unit"] == "part p-echo.G-BUMP-2.year" and c["ok"] for c in res)
    _echo_bumper(play)["shows"]["lines"][2] = "1953"
    bad = [c for c in NL.title_lines_checks(play, inputs) if not c["ok"]]
    assert [(c["unit"], c["evidence"]) for c in bad] == [("part p-echo.G-BUMP-2.year", {"want": "1952", "got": "1953"})]


def test_render_episode_refuses_an_echo_bumper_with_another_year(tmp_path, monkeypatch):
    from studio.graphics import render
    monkeypatch.setattr(render.shoot, "chromium", lambda: (_ for _ in ()).throw(AssertionError("a browser opened")))
    play, _, inputs = EP2.episode()
    play = copy.deepcopy(play)
    _echo_bumper(play)["shows"]["lines"] = ["THE ECHO", "ISSUE 99   2 TO 8 MAR 2026", "1953"]
    with pytest.raises(ValueError, match="Echo bumper draws"):
        render.render_episode(play, tmp_path, rundown2=inputs["rundown"], echo=inputs["echo"])


def test_render_episode_passes_the_echo_pick_to_the_title(tmp_path, monkeypatch):
    """render_episode refuses a stale echo pick for the title before any browser opens."""
    from studio.graphics import render
    monkeypatch.setattr(render.shoot, "chromium", lambda: (_ for _ in ()).throw(AssertionError("a browser opened")))
    rundown = copy.deepcopy(ISSUE_35_RUNDOWN)
    want = TITLE.recompose(rundown, ISSUE_35_ECHO_PICK)
    play = {"parts": [{"id": "p-title", "segment": "title", "shots": [
        {"id": "T-MACRO", "kind": "drawn", "shows": {"title_lines": want["title_lines"], "week_line": want["week_line"]}}]}]}
    with pytest.raises(ValueError, match="stale"):
        render.render_episode(play, tmp_path, rundown2=rundown, echo={"chosen": {"slug": "suez-crisis"}})


def test_signon_line_is_a_cardinal_day_and_month_ending_on_the_tagline():
    assert TITLE.signon_line(ISSUE_35_RUNDOWN) == ISSUE_35_WANT["signon"]
    assert TITLE.signon_line(ISSUE_35_RUNDOWN).endswith(TITLE.TAGLINE_CLAUSE)


def test_the_taglines_clause_is_derived_not_duplicated():
    assert TITLE.TAGLINE == "The week, on the record."
    assert TITLE.TAGLINE_CLAUSE == "on the record."
    assert TITLE.SIGNON_TEMPLATE.endswith(TITLE.TAGLINE_CLAUSE)


def test_recompose_has_no_em_dash_and_no_literal_hex():
    want = TITLE.recompose(ISSUE_35_RUNDOWN, ISSUE_35_ECHO_PICK)
    text = " ".join(want["title_lines"]) + want["week_line"] + want["signon"]
    assert "—" not in text and "--" not in text


# --------------------------------------------------------------------------
# The lint, over the v2 fixture (fixture_news/episode_v2.py): a smaller, targeted check that the lint is wired
# into checks() and reads the right part and lines; the fixture's own FAIL cases (ticket 7's three) are already
# exercised by test_news_lints.py's generic fail-fixture machinery.
# --------------------------------------------------------------------------


def test_the_rule_is_registered_and_never_in_the_die_list():
    assert "title-lines-from-rundown" in NL.RULES
    assert "title-lines-from-rundown" not in NL.DIED
    assert "title-lines-verbatim" in NL.DIED and "title-lines-verbatim" not in NL.RULES


def test_title_lines_checks_passes_the_v2_fixture():
    play, _, inputs = EP2.episode()
    res = NL.title_lines_checks(play, inputs)
    assert res and all(c["ok"] and c["rule"] == "title-lines-from-rundown" and c["severity"] == "block" for c in res)


def test_title_lines_checks_is_a_noop_without_a_rundown_2():
    play, _, inputs = EP2.episode()
    assert NL.title_lines_checks(play, {**inputs, "rundown": {"schema": "omnibus.rundown/1"}}) == []
    assert NL.title_lines_checks(play, {**inputs, "rundown": None}) == []


def test_title_lines_checks_is_a_noop_with_no_title_part():
    play, _, inputs = EP2.episode()
    play = copy.deepcopy(play)
    play["parts"] = [p for p in play["parts"] if p["segment"] != "title"]
    assert NL.title_lines_checks(play, inputs) == []


def test_title_lines_checks_names_a_missing_shot_or_signon():
    play, _, inputs = EP2.episode()
    play = copy.deepcopy(play)
    title_part = next(p for p in play["parts"] if p["segment"] == "title")
    title_part["shots"] = [s for s in title_part["shots"] if s["id"] != "T-MACRO"]
    title_part["lines"] = []
    res = NL.title_lines_checks(play, inputs)
    assert {c["unit"] for c in res if not c["ok"]} == {"part p-title", "part p-title.signon"}


def test_title_lines_checks_catches_a_tampered_line_through_checks():
    """End to end through ``checks()`` (not just the one function), confirming the rule reaches the public API
    the render pipeline and ``python -m studio.news.lints`` both call."""
    play, assets, inputs = EP2.episode()
    play, assets, inputs = copy.deepcopy(play), copy.deepcopy(assets), copy.deepcopy(inputs)
    for p in play["parts"]:
        if p["segment"] == "title":
            for s in p["shots"]:
                if s.get("shows", {}).get("week_line"):
                    s["shows"]["week_line"] = "WRONG"
    res = NL.checks(play, assets, inputs=inputs)
    bad = {c["rule"] for c in res if not c["ok"] and c["severity"] == "block"}
    assert "title-lines-from-rundown" in bad
