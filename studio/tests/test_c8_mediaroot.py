# Net-new in omnibus (C8): the engine's media roots by environment, and the CI studio-items plan.
from __future__ import annotations

import json
from pathlib import Path

from studio.engine import mediaroot as MR
from studio.news import studio_items as SI

ROOT = Path(__file__).resolve().parents[2]
ON = {"OMNIBUS_MEDIA_ROOT": "/mnt/omnibus-media"}


def test_unset_defaults_to_c_never_the_laptops_old_d_root():
    # P1 follow-up 8: unset, a run still resolves media to C:/omnibus-media, never D:.
    assert MR.roots({}) == ("D:/omnibus-media", "C:/omnibus-media")
    assert MR.remap("D:/omnibus-media/33/graphics", {}) == "C:/omnibus-media/33/graphics"
    doc = {"a": ["D:/omnibus-media/x.wav", 3]}
    assert MR.remap_tree(doc, {}) == {"a": ["C:/omnibus-media/x.wav", 3]}
    assert doc == {"a": ["D:/omnibus-media/x.wav", 3]}                 # the input is untouched


def test_a_root_that_resolves_to_d_is_refused():
    import pytest
    for to in (
        "D:/omnibus-media", "d:/omnibus-media", "D:\\omnibus-media", "D:omnibus-media", "d:other",
        "\\\\?\\D:\\omnibus-media", "\\\\.\\d:\\omnibus-media", "  D:/omnibus-media",
        "\\\\localhost\\D$", "\\\\localhost\\D$\\omnibus-media", "\\\\SOME-HOST\\d$\\x",
    ):
        with pytest.raises(ValueError, match="D:"):
            MR.roots({"OMNIBUS_MEDIA_ROOT": to})
    with pytest.raises(ValueError, match="2026-12-11-omnibus-media-on-c-only-d-off"):
        MR.remap("x", {"OMNIBUS_MEDIA_ROOT": "D:/omnibus-media"})
    with pytest.raises(ValueError):
        MR.remap_tree({"a": "x"}, {"OMNIBUS_MEDIA_ROOT": "D:/omnibus-media"})
    # a root on another drive, or the default, is fine; so is an admin share or device path for another drive
    assert MR.roots({"OMNIBUS_MEDIA_ROOT": "E:/omnibus-media"}) == ("D:/omnibus-media", "E:/omnibus-media")
    assert MR.roots({"OMNIBUS_MEDIA_ROOT": "\\\\?\\C:\\omnibus-media"}) == ("D:/omnibus-media", "//?/C:/omnibus-media")
    assert MR.roots({"OMNIBUS_MEDIA_ROOT": "\\\\localhost\\C$"}) == ("D:/omnibus-media", "//localhost/C$")
    assert MR.roots({"OMNIBUS_MEDIA_ROOT": "\\\\?\\UNC\\srv\\share\\x"}) == ("D:/omnibus-media", "//?/UNC/srv/share/x")


def test_remaps_under_the_laptop_root_only():
    assert MR.remap("D:/omnibus-media/33/media/33", ON) == "/mnt/omnibus-media/33/media/33"
    assert MR.remap("D:\\omnibus-media\\33\\graphics\\clock.mov", ON) == "/mnt/omnibus-media/33/graphics/clock.mov"
    assert MR.remap("d:/OMNIBUS-MEDIA/33", ON) == "/mnt/omnibus-media/33"
    assert MR.remap("D:/omnibus-media", ON) == "/mnt/omnibus-media"
    assert MR.remap("D:/omnibus-media-old/33", ON) == "D:/omnibus-media-old/33"      # a sibling root never moves
    assert MR.remap("D:/document-media/33", ON) == "D:/document-media/33"
    assert MR.remap("audio/L-CO-1.wav", ON) == "audio/L-CO-1.wav"
    assert MR.remap("CC BY-SA 4.0", ON) == "CC BY-SA 4.0"
    assert MR.remap(12, ON) == 12


def test_the_replaced_root_is_configurable():
    env = {"OMNIBUS_MEDIA_ROOT": "/w/m/", "OMNIBUS_MEDIA_ROOT_FROM": "E:\\media"}
    assert MR.remap("E:/media/33/x.png", env) == "/w/m/33/x.png"
    assert MR.remap("D:/omnibus-media/33/x.png", env) == "D:/omnibus-media/33/x.png"


def test_tree_remaps_values_not_keys_and_leaves_the_input():
    doc = {"D:/omnibus-media/k": "D:/omnibus-media/v", "n": [{"wav": "D:/omnibus-media/33/score/theme.wav"}]}
    out = MR.remap_tree(doc, ON)
    assert out == {"D:/omnibus-media/k": "/mnt/omnibus-media/v", "n": [{"wav": "/mnt/omnibus-media/33/score/theme.wav"}]}
    assert doc["n"][0]["wav"] == "D:/omnibus-media/33/score/theme.wav"


def test_week_33_screenplay_reads_every_media_root_under_the_runner_root():
    play = json.loads((ROOT / "episodes/33/screenplay.json").read_text(encoding="utf-8"))
    out = json.dumps(MR.remap_tree(play, ON))
    assert "omnibus-media" in json.dumps(play) and "D:/omnibus-media" not in out
    assert MR.remap_tree(play, ON)["ledgers"]["graphics"]["media"] == "/mnt/omnibus-media/33/graphics"


def test_week_33_studio_items_each_have_a_recipe_or_a_stated_reason():
    plan = SI.plan(ROOT / "episodes/33", env=ON)
    by = {p["id"]: p for p in plan}
    assert by["e33-echo-pg-truman-19510614"]["recipe"] == "pages"
    assert by["e33-echo-fr-p16"]["recipe"] == "pdf-page"
    assert by["e33-echo-fr-p16"]["page"] == 16 and by["e33-echo-fr-p16"]["dpi"] == 300
    assert by["e33-echo-fr-p16"]["source"].endswith("/mnt/omnibus-media/33/media/33/e33-echo-req-13.pdf")
    assert by["board-all"]["recipe"] == "concat"
    assert [Path(s).name for s in by["board-all"]["sources"]] == ["board-page-1.mov", "board-page-2.mov"]
    assert by["title-macro-f0"]["recipe"] == "first-frame"
    # the Echo bed's spans are cut from the finished score (own-score release), at each cue's bed_in_s, for its length
    for i, (start, dur) in zip((1, 2, 3), ((0.0, 12.35), (53.5, 66.15), (123.4, 26.6))):
        row = by[f"echo-bed-150.{i}"]
        assert row["recipe"] == "score-cut" and row["source"] == "/mnt/omnibus-media/33/score/echo-bed-150.wav"
        assert row["start_s"] == start and abs(row["dur_s"] - dur) < 1e-6
    assert all(p["out"].startswith("/mnt/omnibus-media/33/studio/") for p in plan)


def test_graphics_verify_reads_the_release_and_blocks_content_drift_only():
    from studio.graphics import verify as GV
    committed = json.loads((ROOT / "episodes/33/graphics-ledger.json").read_text(encoding="utf-8"))
    assert GV.release_args(committed) == ["--release", "2026-11-16T21:00:00Z", "--release-nominal"]
    same = GV.compare(committed, committed)
    assert same["all_match"] and same["ok"]

    def edit(gid, **kw):
        return [dict(r, **kw) if r["id"] == gid else r for r in committed]

    bytes_only = GV.compare(committed, edit("clock-dial", output_sha256="0" * 64))
    assert bytes_only["ok"] and not bytes_only["all_match"]
    lt = next(r for r in committed if r["id"] == "lt-echo-x6")
    near = GV.compare(committed, edit("lt-echo-x6", wipe_box=[lt["wipe_box"][0], lt["wipe_box"][1], lt["wipe_box"][2] - 6, lt["wipe_box"][3]]))
    row = next(r for r in near["rows"] if r["id"] == "lt-echo-x6")
    assert near["ok"] and row["geometry"]["wipe_box"]["max_delta_px"] == 6 and near["tolerance_px"] == GV.GEOMETRY_TOLERANCE_PX
    far = GV.compare(committed, edit("lt-echo-x6", wipe_box=[lt["wipe_box"][0], lt["wipe_box"][1], lt["wipe_box"][2] - 40, lt["wipe_box"][3]]))
    assert not far["ok"]
    for kw in ({"frames": 1}, {"source_template_sha256": "1" * 64}):
        assert not GV.compare(committed, edit("credits", **kw))["ok"]
    assert not GV.compare(committed, committed[1:])["ok"]                     # only-committed
    assert not GV.compare(committed[1:], committed)["ok"]                     # only-fresh
    assert GV.main(["compare", str(ROOT / "episodes/33/graphics-ledger.json"), str(ROOT / "episodes/33/graphics-ledger.json")]) == 0


def test_the_committed_credits_row_is_the_browser_free_template_build():
    from studio.graphics import data as GD, ledger as GL, typeset as TY
    from studio.graphics.render import PLACEHOLDERS
    ep = ROOT / "episodes/33"
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    spec = GD.credits_spec(load(ep / "rundown.json"), load(ep / "rights-ledger.json"), load(ROOT / "data/week-33.json"))
    row = next(r for r in load(ep / "graphics-ledger.json") if r["id"] == "credits")
    assert row["lines"] == len(spec.lines)
    assert row["source_template_sha256"] == GL.sha256_text(TY.credits_html(spec, **PLACEHOLDERS))


def test_graphics_verify_main_exits_1_on_a_drifted_ledger(tmp_path):
    from studio.graphics import verify as GV
    committed = json.loads((ROOT / "episodes/33/graphics-ledger.json").read_text(encoding="utf-8"))
    drifted = [dict(r, frames=r["frames"] + 1) if r["id"] == "credits" else r for r in committed]
    a, b = tmp_path / "committed.json", tmp_path / "fresh.json"
    a.write_text(json.dumps(committed), encoding="utf-8")
    b.write_text(json.dumps(drifted), encoding="utf-8")
    report = tmp_path / "report.json"
    assert GV.main(["compare", str(a), str(b), "--report", str(report)]) == 1
    assert not json.loads(report.read_text(encoding="utf-8"))["ok"]
    assert GV.main(["compare", str(a), str(a)]) == 0


def test_no_internal_id_reaches_on_screen_graphic_text():
    from studio.graphics import clean as CL, data as GD, typeset as TY
    from studio.graphics.render import PLACEHOLDERS
    bad = "<style>.x{color:var(--o-ink)}</style><p>the claim's counts include 2ec1fcb8's members (ledger [23] The National)</p>"
    found = CL.find_internal_ids(bad)
    assert "hex id: 2ec1fcb8" in found and "ledger index: ledger [23]" in found
    assert CL.find_internal_ids('<p data-k="2ec1fcb8">20261104 · ARMORY · DEADBEEF</p>') == []   # attrs, dates, words
    ep = ROOT / "episodes/33"
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    spec = GD.credits_spec(load(ep / "rundown.json"), load(ep / "rights-ledger.json"), load(ROOT / "data/week-33.json"))
    CL.assert_no_internal_ids(TY.credits_html(spec, **PLACEHOLDERS), where="credits")
    for lt in GD.lower_thirds(load(ep / "rundown.json"), load(ep / "echo-pick.json")):
        CL.assert_no_internal_ids(TY.lower_third_html(lt, **PLACEHOLDERS), where=lt.id)


def test_the_dot_label_is_readable_over_both_plates():
    from studio.graphics import contrast as C
    assert C.parse("rgb(184, 176, 165)") == (184.0, 176.0, 165.0, 1.0)
    assert C.parse("rgba(28, 26, 23, 0.92)")[3] == 0.92
    r, g, b, a = C.parse("oklab(0.2 0.003 0.01 / 0.92)")
    assert a == 0.92 and 15 < r < 35
    assert round(C.ratio((255, 255, 255), (0, 0, 0)), 1) == 21.0
    # the old label: pale grey text on no plate fails over a bright picture
    assert not C.label_contrast("rgb(184, 176, 165)", "rgba(0, 0, 0, 0)")["ok"]
    # on its own bar plate (graphics.css: var(--color-bar), walnut at 0.92) it clears AA over both
    ok = C.label_contrast("rgb(184, 176, 165)", "rgba(28, 26, 23, 0.92)")
    assert ok["ok"] and ok["worst"] >= C.AA and set(ok["by_plate"]) == {"bright", "dark"}
    css = (ROOT / "studio/graphics/graphics.css").read_text(encoding="utf-8")
    assert ".lt-dot-label { background: var(--color-bar)" in css


def test_the_frame_sheet_shows_each_frame_over_both_plates():
    from PIL import Image
    from studio.graphics import contrast as C, framesheet as FS
    frame = Image.new("RGBA", (64, 36), (0, 0, 0, 0))
    out = FS.sheet([("lt", [("first", frame)])], thumb=(64, 36), plates=C.PLATES)
    assert out.getpixel((8 + 10, 8 + 22 + 10)) == C.PLATES["bright"]
    assert out.getpixel((8 + 64 + 8 + 10, 8 + 22 + 10)) == C.PLATES["dark"]


def test_score_check_refuses_a_missing_or_changed_take_and_a_missing_cue(tmp_path):
    from studio.news import score_check as SC
    film = tmp_path / "ep"
    (film / "score").mkdir(parents=True)
    media = tmp_path / "media"
    (media / "33/score").mkdir(parents=True)
    take = {"media_dir": "D:/omnibus-media/33/score", "outputs": {"theme.wav": {"sha256": "1" * 64, "decoded_sha256": "a" * 64},
                                                                 "credits.wav": {"sha256": "2" * 64, "decoded_sha256": "b" * 64}}}
    nodec = None
    (film / "score/score.take.json").write_text(json.dumps(take), encoding="utf-8")
    play = {"parts": [{"cues": [{"id": "M1", "kind": "music", "wav": "D:/omnibus-media/33/score/theme.wav"},
                                {"id": "M2", "kind": "music", "wav": "D:/omnibus-media/33/studio/score/bed.1.wav"}]}]}
    (film / "screenplay.json").write_text(json.dumps(play), encoding="utf-8")
    env = {"OMNIBUS_MEDIA_ROOT": media.as_posix()}
    (media / "33/score/theme.wav").write_bytes(b"t")
    fake = {"theme.wav": "1" * 64, "credits.wav": "9" * 64}
    res = SC.check(film, env=env, sha=lambda p: fake[p.name], decoded=nodec)
    assert not res["ok"]
    assert any("credits.wav: missing" in p for p in res["problems"])
    assert any("music cue M2" in p for p in res["problems"])
    (media / "33/score/credits.wav").write_bytes(b"c")
    res = SC.check(film, env=env, sha=lambda p: fake[p.name], decoded=nodec)
    assert any("credits.wav: sha256 999999999999 is not the take's 222222222222" in p for p in res["problems"])
    fake["credits.wav"] = "2" * 64
    (media / "33/studio/score").mkdir(parents=True)
    (media / "33/studio/score/bed.1.wav").write_bytes(b"b")
    assert SC.check(film, env=env, sha=lambda p: fake[p.name], decoded=nodec)["ok"]


def test_week_33_score_take_records_a_sha256_for_every_output():
    take = json.loads((ROOT / "episodes/33/score/score.take.json").read_text(encoding="utf-8"))
    names = set(take["outputs"])
    assert {"theme.wav", "credits.wav", "echo-bed-150.wav", "echo-bed-150.mix.wav", "sting.wav"} <= names
    assert all(len(r["sha256"]) == 64 and len(r["decoded_sha256"]) == 64 for r in take["outputs"].values())
    assert take["outputs"]["theme.wav"]["sha256"].startswith("0d3e2fc3")


def test_the_journal_check_requires_the_silence_rules_to_have_run_and_passed():
    from studio.news import score_check as SC
    ok = [{"kind": "lint", "rule": "no-music-under-quote", "status": "pass", "severity": "block"},
          {"kind": "lint", "rule": "no-music-under-news", "status": "pass", "severity": "block"},
          {"kind": "lint", "rule": "duck-slope", "status": "fail", "severity": "warn"}]
    assert SC.journal_check(ok)["ok"]
    assert not SC.journal_check(ok[1:])["ok"]                                          # never ran
    bad = [dict(ok[0], status="fail")] + ok[1:]
    assert any(p.startswith("no-music-under-quote is 'fail'") for p in SC.journal_check(bad)["problems"])
    assert not SC.journal_check(ok + [{"kind": "lint", "rule": "silence-rests", "status": "fail", "severity": "block"}])["ok"]


def test_the_journal_check_takes_only_pass_inconclusive_and_review_are_problems():
    from studio.news import score_check as SC
    base = [{"kind": "lint", "rule": "no-music-under-quote", "status": "pass", "severity": "block"},
            {"kind": "lint", "rule": "no-music-under-news", "status": "pass", "severity": "block"}]
    assert SC.journal_check(base)["ok"]
    for status in ("inconclusive", "review", "PASS", None):
        res = SC.journal_check([dict(base[0], status=status)] + base[1:])
        assert not res["ok"] and any("no-music-under-quote is" in p for p in res["problems"])
    two = base + [dict(base[0], status="inconclusive", unit="L-X1")]          # every event, not just one, must pass
    assert not SC.journal_check(two)["ok"]


def _wav(path, samples, rate=48000):
    import numpy as np
    import soundfile as sf
    sf.write(str(path), np.asarray(samples, dtype=np.int32) << 8, rate, subtype="PCM_24")


def test_a_score_cut_is_the_source_samples_exactly(tmp_path):
    import numpy as np
    import soundfile as sf
    from studio.news import studio_items as SI
    rng = np.random.default_rng(7)
    src = tmp_path / "bed.wav"
    _wav(src, rng.integers(-(1 << 23), 1 << 23, 48000 * 3), rate=48000)
    out = tmp_path / "cut.wav"
    r = SI.score_cut(src, out, 1.25, 0.5)
    assert r["samples"] == 24000 and r["start_sample"] == 60000 and r["decoded_sha256"] == r["expected_decoded_sha256"]
    a, _ = sf.read(str(src), dtype="int32")
    b, _ = sf.read(str(out), dtype="int32")
    assert (a[60000:84000] == b).all()
    import pytest
    with pytest.raises(ValueError):
        SI.score_cut(src, tmp_path / "x.wav", 2.9, 0.5)                       # past the end: refused, never padded


def test_a_score_cut_without_bed_in_s_is_refused(tmp_path):
    import shutil
    from studio.news import studio_items as SI
    film = tmp_path / "33"
    shutil.copytree(ROOT / "episodes/33", film, ignore=shutil.ignore_patterns("score"))
    play = json.loads((film / "screenplay.json").read_text(encoding="utf-8"))

    def strip(x):
        if isinstance(x, dict):
            if x.get("ledger_item") == "echo-bed-150.2":
                x.pop("bed_in_s", None)
            for v in x.values():
                strip(v)
        elif isinstance(x, list):
            for v in x:
                strip(v)
    strip(play)
    (film / "screenplay.json").write_text(json.dumps(play), encoding="utf-8")
    rows = {r["id"]: r for r in SI.run(film, dry_run=True)}
    assert rows["echo-bed-150.2"]["outcome"] == "failed" and "bed_in_s" in rows["echo-bed-150.2"]["why"]
    assert rows["echo-bed-150.1"]["outcome"] == "planned"


def test_score_check_refuses_changed_samples_and_an_unhashed_cue_in_the_score_folder(tmp_path):
    from studio.news import score_check as SC
    film = tmp_path / "ep"
    (film / "score").mkdir(parents=True)
    media = tmp_path / "media"
    (media / "33/score").mkdir(parents=True)
    take = {"media_dir": "D:/omnibus-media/33/score", "outputs": {"theme.wav": {"sha256": "1" * 64, "decoded_sha256": "a" * 64}}}
    (film / "score/score.take.json").write_text(json.dumps(take), encoding="utf-8")
    play = {"parts": [{"cues": [{"id": "M1", "kind": "music", "wav": "D:/omnibus-media/33/score/theme.wav"},
                                {"id": "M9", "kind": "music", "wav": "D:/omnibus-media/33/score/extra.wav"}]}]}
    (film / "screenplay.json").write_text(json.dumps(play), encoding="utf-8")
    for n in ("theme.wav", "extra.wav"):
        (media / "33/score" / n).write_bytes(b"x")
    env = {"OMNIBUS_MEDIA_ROOT": media.as_posix()}
    res = SC.check(film, env=env, sha=lambda p: "1" * 64, decoded=lambda p: "b" * 64)
    assert any("theme.wav: decoded samples" in p for p in res["problems"])
    assert any("M9: extra.wav is in the score folder but is not an output" in p for p in res["problems"])
    only = SC.check(film, env=env, sha=lambda p: "1" * 64, decoded=lambda p: "a" * 64, takes_only=True)
    assert only["ok"] and only["cues"] == []
    del take["outputs"]["theme.wav"]["decoded_sha256"]
    (film / "score/score.take.json").write_text(json.dumps(take), encoding="utf-8")
    bare = SC.check(film, env=env, sha=lambda p: "1" * 64, decoded=lambda p: "a" * 64, takes_only=True)
    assert "theme.wav: score.take.json records no decoded_sha256" in bare["problems"]


def test_internal_ids_are_7_or_more_hex_with_a_letter_and_numbers_never_match():
    from studio.graphics import clean as CL
    hits = lambda t: CL.find_internal_ids(f"<p>{t}</p>")  # noqa: E731
    assert hits("commit 31f9a8a") == ["hex id: 31f9a8a"]
    assert hits("a" * 7 + "1") and hits("e862bb0542fdc89e7d380f3a4d976cf2c56d246f")
    assert hits("2ec1fcb8's members") == ["hex id: 2ec1fcb8"]
    for ok in ("342-AF-86335AC", "111-ADC-8634", "20261104", "1234567", "76 outlets", "MMXXVI", "DEFACED", "ACCEDED", "1951-01-30"):
        assert hits(ok) == [], ok


def test_hyphens_and_underscores_do_not_shield_a_hash():
    # C8 review: the hyphen exemption let these through. Only named catalogue forms (NARA's) are masked.
    from studio.graphics import clean as CL
    hits = lambda t: CL.find_internal_ids(f"<p>{t}</p>")  # noqa: E731
    sha256 = "9f2c4e1b" * 8
    cases = {
        "cluster-2ec1fcb8": ["hex id: 2ec1fcb8"],
        "2ec1fcb8-01": ["hex id: 2ec1fcb8"],
        "cluster_2ec1fcb8": ["hex id: 2ec1fcb8"],
        "r-20261114-014102-1631002a": ["hex id: 1631002a"],
        "123e4567-e89b-12d3-a456-426614174000": ["hex id: 123e4567"],
        sha256: [f"hex id: {sha256}"],
        "e862bb0542fdc89e7d380f3a4d976cf2c56d246f0": ["hex id: e862bb0542fdc89e7d380f3a4d976cf2c56d246f0"],
    }
    for text, want in cases.items():
        assert hits(text) == want, text
    assert hits("NARA 342-AF-86335AC, frame 2ec1fcb8") == ["hex id: 2ec1fcb8"]  # the mask covers the catalogue form only
