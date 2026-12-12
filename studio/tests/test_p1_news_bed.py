# Net-new in omnibus (P1, the news bed in the engine).
"""The news bed placed by the engine (studio/news/newsbed.py), on synthetic narration and a synthetic library:
the bed at -39 +-2 under the voice, lifted toward -32 in a gap and never over it, digital zero under every quote,
closed beat or brief and clip with its own sound, -60 dBFS before the title and the Echo bumper, the ending fit
rule, W2 fix (a), and issue 37's briefs (closures at 4, 8, 9 and 10; the run ends under 5 to 7). Pure and fast:
no WAV is read or written; the bodies are seeded noise levelled to the delivered -32 LUFS."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from studio.engine import score as SCORE
from studio.news import newsbed as NB

RATE = NB.RATE


# --------------------------------------------------------------------------- a synthetic library

def _noise(seconds: float, seed: int) -> np.ndarray:
    """Seeded noise in the music band (200 Hz to 2 kHz), levelled to the delivered gap level, -32 LUFS."""
    rng = np.random.default_rng(seed)
    n = int(seconds * RATE)
    X = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / RATE)
    X[(f < 200) | (f > 2000)] = 0
    x = np.fft.irfft(X, n)
    return x * 10 ** ((NB.GAP_LUFS - SCORE.integrated_lufs(x.astype(np.float32))) / 20)


def _ending(sustain_s: float, seed: int, decay_db_s: float = 8.0) -> np.ndarray:
    """A written ending: the body's sonority held, then a performed decay (8 dB a second) to well under -60 dBFS."""
    x = _noise(sustain_s + 12.0, seed)
    t = np.arange(len(x)) / RATE
    return x * 10 ** (-decay_db_s * np.clip(t - sustain_s, 0, None) / 20)


def _niente(x: np.ndarray) -> float:
    return NB.ring_out(x)["t_minus60_s"]


@pytest.fixture(scope="module")
def library():
    """Three beds as the take record shapes them: exits about 12 s apart, endings with their measured -60 dBFS."""
    audio = {"record": _noise(160, 1), "ledger": _noise(130, 2), "open": _noise(56, 3),
             "record-end-1": _ending(11.0, 4), "record-end-2": _ending(11.0, 5),
             "ledger-end-1": _ending(8.0, 6), "ledger-end-2": _ending(8.0, 7), "open-end": _ending(4.0, 8)}
    exits = {"record": [13.75, 26.25, 41.25, 53.75, 67.5, 82.5, 95.0, 110.0, 125.0, 138.75],
             "ledger": [22.222, 34.444, 45.556, 57.778, 68.889, 81.111, 94.444, 106.667, 120.0],
             "open": [10.0, 18.75, 37.5, 50.0]}
    ends = {"record": ["record-end-1", "record-end-2"], "ledger": ["ledger-end-1", "ledger-end-2"], "open": ["open-end"]}
    lib = {"path": "synthetic", "media_dir": None, "files": {},
           "beds": {b: {"body": b, "exits_s": exits[b], "endings": [{"cue": e, "niente_s": _niente(audio[e]),
                                                                     "ring_s": NB.ring_out(audio[e])["ring_s"]}
                                                                    for e in ends[b]]} for b in exits}}
    return lib, audio


def _vo(lid, a, b, **kw):
    return dict({"id": lid, "kind": "vo", "start_s": float(a), "dur_s": float(b - a), "text": "words"}, **kw)


def _read(lid, a, b):
    return {"id": lid, "kind": "read", "start_s": float(a), "dur_s": float(b - a), "text": "a quotation"}


def _still(sid, a, b):
    return {"id": sid, "kind": "archive_still", "start_s": float(a), "dur_s": float(b - a)}


def _clip(sid, a, b, role="nat"):
    return {"id": sid, "kind": "archive_video", "start_s": float(a), "dur_s": float(b - a),
            "sound": {"role": role, "translation": "none"}}


def _play(*parts):
    """A minimal v2 spine around the parts under test (clock first, credits last)."""
    return {"show": "omnibus", "issue": 99, "parts": list(parts)}


def _place(play, library):
    lib, audio = library
    segs = [p.get("segment") for p in play["parts"]]
    sh = NB.sheet(play, None, lib, segs)
    out = []
    for sp in sh["spans"]:
        if sp["dropped"]:
            out.append((sp, None))
            continue
        i0, y, _ = NB.render_span(sp, audio[sp["bed"]], audio[sp["ending"]])
        out.append((sp, y))
    return sh, out


def _lufs(y: np.ndarray, a: float, b: float, t0: float) -> float:
    s = y[int((a - t0) * RATE):int((b - t0) * RATE)].astype(np.float64)
    k = SCORE.k_weight(s.astype(np.float32)).astype(np.float64)
    return -0.691 + 10 * math.log10(max(float(np.mean(k * k)), 1e-30))


def _rules(checks):
    return {c["rule"]: c for c in checks}


# --------------------------------------------------------------------------- a package

def _package(**kw):
    """A document package, 44 s: two narrator lines and a gap of 1.6 s, a page read aloud, two more lines."""
    return dict({"id": "p-pkg", "segment": "package", "violence": False,
                 "shots": [_still("S1", 0, 44)],
                 "lines": [_vo("L1", 2.0, 9.0), _vo("L2", 10.6, 17.0), _read("R1", 18.0, 22.0),
                           _vo("L3", 23.0, 31.0), _vo("L4", 31.6, 40.0)],
                 "cues": [{"id": "NB", "kind": "music", "role": "news_bed", "bed": "record", "ending": 1}]}, **kw)


def test_the_bed_sits_at_39_under_the_voice_and_lifts_toward_32_in_a_gap(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    assert sp["dropped"] is None and sp["exit_s"] in library[0]["beds"]["record"]["exits_s"]
    under = _lufs(y, 4.0, 8.8, sp["t0"])                       # inside L1, the door in done
    assert abs(under - NB.UNDER_VOICE_LUFS) <= NB.LEVEL_TOL_DB, under
    k = SCORE.k_weight(y[int(9.0 * RATE):int(10.6 * RATE)]).astype(np.float64)
    _, mom = NB.window_lufs(k * k, 0.4, 0.1)
    assert NB.UNDER_VOICE_LUFS + 3.0 < mom.max() <= NB.GAP_LUFS + NB.LEVEL_TOL_DB, mom.max()   # lifted, never over
    got = _rules(NB.measure(sp, y))
    assert got["news-bed-under-voice"]["ok"], got["news-bed-under-voice"]
    assert got["news-bed-under-voice"]["evidence"]["windows"] > 0
    assert got["news-bed-gap"]["ok"], got["news-bed-gap"]
    assert got["news-bed-gap"]["evidence"]["gain_max_db"] <= 0.0
    assert got["news-bed-doors"]["ok"], got["news-bed-doors"]


def test_digital_zero_under_a_quote_and_the_doors_around_it(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    # the quote closes from 0.25 s before its first word to 0.5 s after its last
    assert not np.any(y[int(17.75 * RATE):int(22.5 * RATE)])
    c = [c for c in sp["closures"] if "quote" in c["reasons"]]
    assert len(c) == 1 and c[0]["from_s"] == pytest.approx(17.75) and c[0]["to_s"] == pytest.approx(22.5)
    # a door out over the 1.5 s before it, a door in over the 1.5 s after it
    g = NB.gate_curve(sp)
    assert g[int(16.0 * RATE)] == 1.0 and 0 < g[int(17.0 * RATE)] < 1 and g[int(17.75 * RATE) - 1] < 0.01
    assert 0 < g[int(23.0 * RATE)] < 1 and g[int(24.1 * RATE)] == 1.0
    got = _rules(NB.measure(sp, y))
    assert got["no-music-under-quote"]["ok"] and got["no-music-under-quote"]["evidence"]["closures"]


def test_the_ending_reaches_60_by_two_seconds_after_the_last_word_and_rings_out(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    assert sp["niente_by_s"] == pytest.approx(42.0)            # L4 ends at 40.0
    t, e = NB.env_dbfs(y)
    last = float(t[np.flatnonzero(e > -60)[-1]]) + sp["t0"]
    assert last <= 42.0 + NB.NIENTE_TOL_S
    got = _rules(NB.measure(sp, y))
    assert got["news-bed-ending"]["ok"], got["news-bed-ending"]
    assert got["news-bed-ending"]["evidence"]["ring_out"]["ring_s"] >= NB.RING_MIN_S


def test_w2_a_the_duck_releases_to_the_gap_level_after_the_last_word_never_above(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    d = NB.duck_curve(sp)
    t0 = sp["t0"]
    db = 20 * np.log10(d)
    assert db[int((39.0 - t0) * RATE)] == pytest.approx(-NB.DUCK_DB)     # under the last line
    assert db[int((40.0 + NB.LIFT_S + 0.01 - t0) * RATE)] == pytest.approx(0.0, abs=1e-9)   # released, 1.5 s on
    assert db.max() <= 1e-12                                            # never over the gap level
    # held, as the reference did, the ending would reach -60 dBFS 7 dB of decay sooner: the release is heard
    held = y.copy()
    rel = d.copy()
    i = int((40.0 - t0) * RATE)
    rel_held = rel.copy()
    rel_held[i:] = 10 ** (-NB.DUCK_DB / 20)
    held[i:] = y[i:] / rel[i:] * rel_held[i:]
    assert NB.ring_out(held)["t_minus60_s"] < NB.ring_out(y)["t_minus60_s"] - 0.5


def test_nat_sound_up_closes_the_bed_cut_to_cut(library):
    pkg = _package(shots=[_clip("V1", 0, 12), _still("S1", 12, 44)])
    sh, [(sp, y)] = _place(_play(pkg), library)
    assert not np.any(y[:int(12.0 * RATE)])                   # nat under VO included: digital zero over the clip
    assert any("archival sound" in c["reasons"] for c in sp["closures"])
    assert _rules(NB.measure(sp, y))["no-music-under-archival"]["ok"]


def test_a_package_that_is_an_account_of_violence_has_no_bed(library):
    sh, [(sp, y)] = _place(_play(_package(violence=True)), library)
    assert sp["dropped"].startswith("the package is an account of violence") and y is None


def test_a_line_declared_violence_closes_like_a_quote(library):
    pkg = _package()
    pkg["lines"][3]["violence"] = True                         # L3 recounts a strike
    sh, [(sp, y)] = _place(_play(pkg), library)
    assert not np.any(y[int((22.75 - sp["t0"]) * RATE):int((31.5 - sp["t0"]) * RATE)])
    assert _rules(NB.measure(sp, y))["news-bed-violence"]["ok"]


# --------------------------------------------------------------------------- the fit rule

def test_the_ending_lands_in_the_last_stretch_that_fits_and_the_bed_stays_out_after_it(library):
    """The last open stretch (L5, between two quotes and the end) is too short for the ending: it lands in the
    stretch before, reaching -60 dBFS by the cut into the closure, and the bed never comes back."""
    pkg = _package(lines=[_vo("L1", 2.0, 12.0), _vo("L2", 12.6, 22.0), _read("R1", 23.0, 27.0),
                          _vo("L5", 28.0, 34.0), _read("R2", 41.0, 43.0)], shots=[_still("S1", 0, 46)])
    sh, [(sp, y)] = _place(_play(pkg), library)
    assert sp["dropped"] is None and sp["ending_stretch"] == 0
    assert sp["niente_by_s"] == pytest.approx(22.75)          # the cut into R1's closure, before L2 + 2.0
    assert len(sp["stretches"]) == 1
    assert not np.any(y[int(22.75 * RATE):])
    t, e = NB.env_dbfs(y)
    assert float(t[np.flatnonzero(e > -60)[-1]]) <= 22.75 + NB.NIENTE_TOL_S
    fit = [c for c in NB.checks(_play(pkg), None, library[0], ["package"]) if c["rule"] == "news-bed-ending-fit"]
    assert fit and all(c["ok"] for c in fit) and fit[0]["evidence"]["last_stretch"] is True


def test_an_ending_is_never_paused_and_needs_its_time_plus_one_door(library):
    lib = library[0]
    need = lib["beds"]["record"]["endings"][0]["niente_s"] + NB.DOOR_S
    # one open stretch 0.3 s too short (from the door in at 0.5 s to 2.0 s after the last word): no bed (W5's case)
    pkg = _package(lines=[_vo("L1", 2.0, 0.5 + need - 0.3 - NB.NIENTE_AFTER_LAST_WORD_S)], shots=[_still("S1", 0, 30)])
    sh, [(sp, y)] = _place(_play(pkg), library)
    assert sp["dropped"].startswith("no open stretch fits") and y is None
    pkg["lines"][0]["dur_s"] += 0.31                          # 0.01 s over: it fits, whole
    assert NB.sheet(_play(pkg), None, lib, ["package"])["spans"][0]["dropped"] is None
    pkg["lines"][0]["dur_s"] -= 0.31
    warn = [c for c in NB.checks(_play(pkg), None, lib, ["package"]) if c["rule"] == "news-bed-ending-fit"]
    assert warn[0]["severity"] == "warn" and not warn[0]["ok"]


def test_a_pinned_ending_that_would_be_paused_is_refused(library):
    pkg = _package()
    pkg["cues"][0]["ending_at_s"] = 10.0                       # its niente would fall inside R1's closure
    fit = [c for c in NB.checks(_play(pkg), None, library[0], ["package"]) if c["rule"] == "news-bed-ending-fit"]
    assert [c["ok"] for c in fit] == [False] and "deadline" in fit[0]["evidence"]["why"]


# --------------------------------------------------------------------------- the tease

def _tease(beat3_violence=False):
    """Issue 37's tease shape: beat 1 the Fort Hood execution (violence), beats 2 to 4 open unless beat 3 recounts
    the strikes; the title's first frame at 34.0."""
    beats = [(0.0, 8.0), (8.0, 16.5), (16.5, 25.0), (25.0, 34.0)]
    return {"id": "p-tease", "segment": "tease",
            "shots": [_still(f"S{k}", a, b) for k, (a, b) in enumerate(beats)],
            "beats": [{"id": f"B{k + 1}", "start_s": a, "end_s": b,
                       "violence": k == 0 or (k == 2 and beat3_violence)} for k, (a, b) in enumerate(beats)],
            "lines": [_vo(f"T{k + 1}", a + 0.6, b - 0.9) for k, (a, b) in enumerate(beats)],
            "cues": [{"id": "NB-T", "kind": "music", "role": "news_bed", "bed": "open", "ending": 1}]}


def _title():
    return {"id": "p-title", "segment": "title", "shots": [_still("TT", 34.0, 48.0)]}


def test_the_tease_bed_closes_on_a_violent_beat_and_reaches_60_by_the_titles_first_frame(library):
    play = _play({"id": "p-clock", "segment": "clock", "shots": [_still("C", -6.0, 0.0)]}, _tease(), _title())
    sh, [(sp, y)] = _place(play, library)
    assert sp["bed"] == "open" and sp["dropped"] is None
    assert not np.any(y[:int(8.0 * RATE)])                    # beat 1: room tone only
    assert sp["stretches"][0]["from_s"] == pytest.approx(8.0)  # the door in starts on the cut into beat 2
    assert sp["niente_by_s"] <= 34.0
    t, e = NB.env_dbfs(y)
    assert float(t[np.flatnonzero(e > -60)[-1]]) <= 34.0 + NB.NIENTE_TOL_S   # -60 dBFS before the title
    got = _rules(NB.measure(sp, y))
    assert all(got[r]["ok"] for r in ("news-bed-ending", "news-bed-violence", "news-bed-doors")), got
    tease = [c for c in NB.checks(play, None, library[0], [p["segment"] for p in play["parts"]])
             if c["rule"] == "news-bed-tease"]
    assert tease and all(c["ok"] for c in tease), tease


def test_a_tease_of_single_open_beats_has_no_bed_until_a_short_ending_exists(library):
    lib, audio = library
    long_open = {**lib, "beds": {**lib["beds"], "open": {**lib["beds"]["open"], "endings": [
        {"cue": "open-end", "niente_s": 11.68}]}}}                    # the take's open-end: 11.68 s to -60 dBFS
    play = _play(_tease(beat3_violence=True), _title())
    sh = NB.sheet(play, None, long_open, ["tease", "title"])
    assert sh["spans"][0]["dropped"].startswith("no open stretch fits")
    play = _play(_tease(beat3_violence=False), _title())          # beats 2 to 4 open: one stretch of 26 s fits
    assert NB.sheet(play, None, long_open, ["tease", "title"])["spans"][0]["dropped"] is None


def test_the_tease_takes_the_open_bed():
    t = _tease()
    t["cues"][0]["bed"] = "record"
    got = [c for c in NB.checks(_play(t, _title()), None, NB.library(), ["tease", "title"]) if c["rule"] == "news-bed-tease"]
    assert [c["ok"] for c in got] == [False]


# --------------------------------------------------------------------------- issue 37's briefs

# The run's ten briefs in briefs_order (episodes/37/rundown.json), 10 s each after a 2 s bumper; 4, 8, 9 and 10
# are accounts of violence (the founder's ruling of 2026-12-11 on brief 10, Sarov).
BRIEFS_37 = ["AR-15 cases", "delimitation bills", "John Wayne", "settlers attack churches", "Ebola in the DRC",
             "Bolton sentenced", "permitting act", "Reko Diq attack", "Houthi drones", "Sarov explosion"]
VIOLENT_37 = {4, 8, 9, 10}


def _briefs(lengths=None, violent=VIOLENT_37, word_at=0.4):
    lengths = lengths or [10.0] * 10
    shots, briefs, lines, t = [_still("BUMP", 0.0, 2.0)], [], [], 2.0
    for k, n in enumerate(lengths, 1):
        shots.append(_still(f"S-B{k}", t, t + n))
        briefs.append({"id": f"B{k}", "start_s": t, "end_s": t + n, "violence": k in violent})
        lines.append(_vo(f"L-B{k}", t + word_at, t + n - 0.8))
        t += n
    return {"id": "p-briefs", "segment": "briefs", "shots": shots, "briefs": briefs, "lines": lines,
            "cues": [{"id": "NB-R", "kind": "music", "role": "news_bed", "bed": "record", "ending": 1}]}, t


def _echo(at):
    return {"id": "p-echo", "segment": "echo", "shots": [_still("ECHO-BUMP", at, at + 2.0), _still("E", at + 2, at + 40)]}


def test_issue_37s_briefs_close_at_4_8_9_and_10_and_the_run_ends_under_5_to_7(library):
    run, end = _briefs()
    play = _play(run, _echo(end))
    sh, [(sp, y)] = _place(play, library)
    assert sp["dropped"] is None and sp["open_share"] == pytest.approx(0.6)
    closed = {u["id"] for u in sp["units"] if u["closed"]}
    assert closed == {"B4", "B8", "B9", "B10"}
    cut = {u["id"]: (u["from_s"], u["to_s"]) for u in sp["units"]}
    # brief 4: the door out over the last 1.5 s of brief 3, ending on the cut; the door in over brief 5's first 1.5 s
    a4, b4 = cut["B4"]
    g = NB.gate_curve(sp)
    assert g[int((a4 - 1.6) * RATE)] == 1.0 and 0 < g[int((a4 - 0.5) * RATE)] < 1
    assert not np.any(y[int(a4 * RATE):int(b4 * RATE)])
    assert 0 < g[int((b4 + 0.5) * RATE)] < 1 and g[int((b4 + 1.6) * RATE)] == 1.0
    # the ending lands under briefs 5 to 7 and reaches -60 dBFS by the cut into brief 8; nothing after it
    a8 = cut["B8"][0]
    assert sp["stretches"][-1]["from_s"] == pytest.approx(b4) and sp["niente_by_s"] <= a8
    assert sp["ending_at_s"] > b4 + NB.DOOR_S
    t, e = NB.env_dbfs(y)
    assert float(t[np.flatnonzero(e > -60)[-1]]) <= a8 + NB.NIENTE_TOL_S
    assert not np.any(y[int(a8 * RATE):])                     # briefs 8 to 10: room tone; the bumper over it
    got = _rules(NB.measure(sp, y))
    assert all(got[r]["ok"] for r in ("news-bed-ending", "news-bed-violence", "news-bed-doors",
                                      "news-bed-under-voice")), got
    br = [c for c in NB.checks(play, None, library[0], ["briefs", "echo"]) if c["rule"] == "news-bed-briefs"]
    assert br and all(c["ok"] for c in br), br


def test_the_run_has_no_bed_when_its_open_briefs_hold_under_half_its_narrator_time(library):
    lengths = [8.0 if k not in VIOLENT_37 else 15.0 for k in range(1, 11)]  # the bible's extremes: 44%
    run, end = _briefs(lengths)
    sp = NB.sheet(_play(run, _echo(end)), None, library[0], ["briefs", "echo"])["spans"][0]
    assert sp["open_share"] < 0.5 and "under half" in sp["dropped"]


def test_a_closed_briefs_door_out_ends_a_quarter_second_before_its_first_word(library):
    run, end = _briefs(word_at=0.1)                            # each brief's line within 0.25 s of its cut
    sp = NB.sheet(_play(run, _echo(end)), None, library[0], ["briefs", "echo"])["spans"][0]
    b4 = next(u for u in sp["units"] if u["id"] == "B4")
    c = next(c for c in sp["closures"] if "B4" in c["what"])
    assert c["from_s"] == pytest.approx(b4["from_s"] + 0.1 - NB.QUOTE_LEAD_S)


def test_a_brief_with_its_own_sound_up_closes(library):
    run, end = _briefs(violent=set())
    run["shots"][2] = _clip("V-B2", run["shots"][2]["start_s"], run["shots"][2]["start_s"] + 10.0)
    sp = NB.sheet(_play(run, _echo(end)), None, library[0], ["briefs", "echo"])["spans"][0]
    assert next(u for u in sp["units"] if u["id"] == "B2")["reasons"] == ["archival sound"]


# --------------------------------------------------------------------------- the programme clock

def test_a_bed_used_twice_continues_its_clock_and_takes_the_other_ending(library):
    p2, p4 = _package(id="p2"), _package(id="p4")
    p4["cues"][0]["ending"] = 2
    sh = NB.sheet(_play(p2, p4), None, library[0], ["package", "package"])
    a, b = sh["spans"]
    assert b["body_from_s"] >= a["exit_s"] and b["unused_from_s"] == a["exit_s"]
    p4["cues"][0]["ending"] = 1
    rep = [c for c in NB.checks(_play(p2, p4), None, library[0], ["package", "package"])
           if c["rule"] == "news-bed-no-replay" and c["severity"] == "block"]
    assert any(not c["ok"] for c in rep)


def test_the_record_never_joins_at_its_waived_last_exit():
    lib = NB.library()
    assert 150.0 not in lib["beds"]["record"]["exits_s"]
    assert lib["beds"]["record"]["endings"][0]["niente_s"] == pytest.approx(14.78)
    assert lib["beds"]["open"]["endings"][0]["niente_s"] == pytest.approx(11.68)


def test_the_doors_check_catches_flutter():
    sp = {"cue": "x", "t0": 0.0, "t1": 20.0, "lines": [], "narrator": [], "closures": [], "dropped": None,
          "stretches": [{"from_s": 1.0, "to_s": 5.0, "door_out": True},
                        {"from_s": 6.0, "to_s": 19.0, "door_out": False, "ends_bed": True}],
          "ending_at_s": 10.0, "niente_by_s": 19.0}
    y = np.zeros(int(20 * RATE), np.float32)
    got = _rules(NB.measure(sp, y))
    probs = got["news-bed-doors"]["evidence"]["problems"]
    assert not got["news-bed-doors"]["ok"] and {"why": "flutter: open under the floor"}.items() <= probs[0].items() or \
        any("flutter" in str(p) for p in probs)


# --------------------------------------------------------------------------- escaping: ids are data

def test_hostile_ids_pass_through_as_data():
    bad = '"><img src=x onerror=alert(1)>'
    pkg = _package(id=bad)
    pkg["cues"][0]["id"] = bad
    sh = NB.sheet(_play(pkg), None, NB.library(), ["package"])
    assert sh["spans"][0]["cue"] == bad and sh["spans"][0]["part"] == bad


# --------------------------------------------------------------------------- issue 33, frozen (v1)

# Every news check of episodes/33 as (rule, ok, unit, severity), sorted, hashed: taken on origin/main before this
# ticket (169 checks) and unchanged by it. no-music-under-news stays V1 ONLY there; no news-bed rule binds.
# #55 then added one v1 row (v2-card-clear-of-cuts, a pass): 170 with it; the 169 without it are the pre-ticket hash.
ISSUE_33_CHECKS = (170, "916474afc99873da9b816886702794e210ce9aa6e690873b2c23d0e492a788d4")
ISSUE_33_BEFORE = (169, "e49b023abd80a61738cc9d3d65cae234fc803441d4539f07d04e956361bbc5e7", "v2-card-clear-of-cuts")


def test_issue_33_is_unchanged_by_the_news_bed():
    import hashlib
    from studio.engine.render import load_ledgers
    from studio.news import lints as NL
    film = NB.REPO / "episodes" / "33"
    play = json.loads((film / "screenplay.json").read_text(encoding="utf-8"))
    res = NL.checks(play, load_ledgers(film, play), film=film)
    rows = sorted(json.dumps([c["rule"], c["ok"], c["unit"], c["severity"]]) for c in res)
    assert (len(rows), hashlib.sha256("\n".join(rows).encode()).hexdigest()) == ISSUE_33_CHECKS
    before = sorted(json.dumps([c["rule"], c["ok"], c["unit"], c["severity"]]) for c in res
                    if c["rule"] != ISSUE_33_BEFORE[2])
    assert (len(before), hashlib.sha256("\n".join(before).encode()).hexdigest()) == ISSUE_33_BEFORE[:2]
    assert {c["rule"] for c in res if c["rule"] in ("no-music-under-news", "no-music-under-quote")} == {
        "no-music-under-news", "no-music-under-quote"}
    assert not {c["rule"] for c in res} & set(NB.RULES)
    assert not [c for p in play["parts"] for c in p.get("cues") or [] if NB.is_bed_cue(c)]   # its mix places no bed


# --------------------------------------------------------------------------- the engine's mix

class _Journal:
    def __init__(self):
        self.lints, self.decisions = [], []

    def lint(self, rule, ok, **kw):
        self.lints.append(dict(kw, rule=rule, ok=ok))

    def decision(self, *a, **kw):
        self.decisions.append(a)


def test_the_engine_mixes_the_bed_from_its_takes_and_journals_the_mix_lints(library, tmp_path, monkeypatch):
    import soundfile as sf
    from studio.engine import render as R
    from studio.news import lints as NL
    lib, audio = library
    files = {}
    for cue in ("record", "record-end-1"):
        x = audio[cue][: int(60 * RATE)] if cue == "record" else audio[cue]
        sf.write(str(tmp_path / NB.delivered(cue)), np.stack([x, x], axis=1).astype(np.float32), RATE, subtype="FLOAT")
        files[NB.delivered(cue)] = {"played": -32.0, "mid": -32.0}
    monkeypatch.setattr(NL, "bed_library", lambda inputs: dict(lib, media_dir=str(tmp_path), files=files))
    lib2 = dict(lib, beds={**lib["beds"], "record": {**lib["beds"]["record"], "exits_s": [13.75, 26.25, 41.25, 53.75]}})
    sp = NB.sheet(_play(_package()), None, lib2, ["package"])["spans"][0]
    plan = {"news_beds": [sp]}
    placed = {"lines": [{"speech_from_s": x["from_s"], "speech_to_s": x["to_s"],
                         "kind": "narration" if x["kind"] == "vo" else "reading"} for x in sp["lines"]]}
    j, stems = _Journal(), {}
    bed = R.news_bed_bus(plan, tmp_path, j, int(50 * RATE), placed, stems=stems)
    assert bed is not None and np.any(bed) and not np.any(bed[int(17.75 * RATE):int(22.5 * RATE)])
    stems["news_bed"] = bed
    assert R.news_bed_lints(j, plan, stems) == [], [x for x in j.lints if not x["ok"]]
    assert {x["rule"] for x in j.lints} == set(NB.MIX_RULES)
    assert R.news_bed_bus({"news_beds": []}, tmp_path, j, 10, placed) is None     # no bed: the mix is as before


# --------------------------------------------------------------------------- review of PR #58

def _nat_seg(t_in, t_out, seed=11):
    """A36's segment of a nat clip whose reel is quiet (no speech) either side of its cut: its edge would carry."""
    x = _noise(t_out - t_in + 2 * R_PAD, seed).astype(np.float32) * np.float32(0.05)
    return {"id": "V1", "kind": "own", "asset": "v-1", "src_in": R_PAD, "src_out": R_PAD + t_out - t_in,
            "t_in": t_in, "t_out": t_out, "x": x, "x0": 0.0, "runs": [], "x_end": len(x) / RATE,
            "head": None, "tail": None}


R_PAD = 1.6


def test_a_nat_clips_edge_stops_at_the_beds_door(library, tmp_path):
    from studio.engine import render as R
    pkg = _package(shots=[_clip("V1", 0, 8), _still("S1", 8, 44)])
    sp = NB.sheet(_play(pkg), None, library[0], ["package"])["spans"][0]
    assert sp["stretches"][0]["from_s"] == pytest.approx(8.0)           # the bed's door in starts on the clip's cut
    alone = [_nat_seg(0.0, 8.0)]
    R.plan_edges(alone, {"lines": [], "cues": []}, tmp_path)
    assert alone[0]["tail"]["ext"] == pytest.approx(R.EDGE_LONG_S)        # quiet: the reel would carry 1.5 s on
    seg = [_nat_seg(0.0, 8.0)]
    R.plan_edges(seg, {"lines": [], "cues": [], "news_beds": [sp]}, tmp_path)
    assert seg[0]["tail"]["ext"] == 0.0 and seg[0]["tail"]["limited_by"] == "another sound is placed"
    # placed as the mix places it: the clip's own sound and the bed never sound in the same sample
    def placed(g):                                  # as build_mix places it: from t_in less its head's carry
        y_g, h, _ = R.segment_audio(g)
        bus = np.zeros(int(44 * RATE), np.float32)
        y_g = y_g[h:]                               # its head carries before 0 s, off the programme
        bus[:len(y_g)] = y_g
        return bus

    own = placed(seg[0])
    lib, audio = library
    i0, y, _ = NB.render_span(sp, audio["record"], audio["record-end-1"])
    assert not np.any((own[i0:i0 + len(y)] != 0) & (y != 0))
    got = _rules(NB.measure(sp, y, own=own[i0:i0 + len(y)]))
    assert got["no-music-under-archival"]["ok"]
    # the old edge, carried 1.5 s past the cut, is caught on the bus wherever both sound
    old = placed(alone[0])
    bad = _rules(NB.measure(sp, y, own=old[i0:i0 + len(y)]))["no-music-under-archival"]
    assert not bad["ok"] and any(r["what"] == ["clips+sot bus"] for r in bad["evidence"]["closures"])


def test_a_line_violence_that_is_not_a_boolean_is_refused():
    pkg = _package()
    pkg["lines"][0]["violence"] = "true"
    got = NB.violence_problems(_play(pkg), ["package"])
    assert [g["unit"] for g in got] == ["L1"]


def test_a_violent_briefs_line_running_past_its_cut_keeps_the_bed_out(library):
    run, end = _briefs(violent={2})
    b2 = next(u for u in run["briefs"] if u["id"] == "B2")
    b2.update(start_s=15.0, end_s=27.0)
    run["briefs"] = [u for u in run["briefs"] if u["id"] in ("B1", "B2")] + [
        u for u in run["briefs"] if u["id"] not in ("B1", "B2") and u["start_s"] >= 27.0]
    run["lines"] = [ln for ln in run["lines"] if ln["id"] != "L-B2"] + [_vo("L-B2", 15.3, 29.5)]
    sp = NB.sheet(_play(run, _echo(end)), None, library[0], ["briefs", "echo"])["spans"][0]
    c = next(c for c in sp["closures"] if "B2" in c["what"])
    assert c["to_s"] >= 29.5 + NB.QUOTE_TAIL_S - 1e-9
    assert not NB.sounds(sp, 27.0, 30.0)


def test_the_run_opens_after_its_bumper(library):
    run, end = _briefs(word_at=0.4)
    run["shots"][0] = {"id": "BUMP", "kind": "graphic", "subtype": "bumper", "start_s": 0.0, "dur_s": 2.0}
    run["lines"][0] = _vo("L-B1", 2.4, 11.2)                       # the first word 0.4 s after the bumper
    sp = NB.sheet(_play(run, _echo(end)), None, library[0], ["briefs", "echo"])["spans"][0]
    assert sp["stretches"][0]["from_s"] >= 2.0


def test_an_ending_the_bed_lacks_fails_the_fit():
    t = _tease()
    t["cues"][0]["ending"] = 2                                     # the open has one ending
    got = [c for c in NB.checks(_play(t, _title()), None, NB.library(), ["tease", "title"])
           if c["rule"] == "news-bed-ending-fit"]
    assert [(c["ok"], c["severity"]) for c in got] == [(False, "block")]


def test_an_ending_still_sounding_at_the_windows_end_fails(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    loud = y.copy()
    loud[-int(0.05 * RATE):] = 0.1
    assert not _rules(NB.measure(sp, loud))["news-bed-ending"]["ok"]


def test_no_window_to_judge_under_the_voice_warns(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    c = _rules(NB.measure(sp, y, narrator=[]))["news-bed-under-voice"]
    assert (c["ok"], c["severity"]) == (False, "warn")


def test_a_conflict_story_said_not_violent_warns():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent / "fixture_news"))
    import episode_v2 as EP2
    from studio.news import lints as NL
    play, assets, inputs = EP2.episode()
    next(s for s in inputs["rundown"]["stories"] if s["slot"] == "package_3")["category"] = "conflict"
    res = NL.checks(play, assets, inputs=inputs)
    w = [c for c in res if c["rule"] == "news-bed-violence" and c["severity"] == "warn"]
    assert [c["unit"] for c in w] == ["part p-pkg-3"] and not w[0]["ok"]
    assert not [c for c in res if not c["ok"] and c["severity"] == "block"]


# --------------------------------------------------------------------------- founder rulings of 2026-12-11

@pytest.mark.parametrize("bed,cue", [("ledger", "ledger-end-1"), ("record", "record-end-1")])
def test_the_ring_out_is_the_endings_own_unducked_with_the_last_word_2s_before_the_deadline(bed, cue):
    """Ruled: ring-out is measured from the ending's own unducked closing level (the duck is a level change). The
    reviewer's sweep had these two at 0.90 s and 1.30 s on the ducked bus; read from the take record they pass."""
    real = NB.library()
    e = next(x for x in real["beds"][bed]["endings"] if x["cue"] == cue)
    sustain = e["niente_s"] - 4.5
    ending = _ending(sustain, 21)
    while _niente(ending) > e["niente_s"]:                     # the synthetic ending never outlasts the real one's time
        sustain -= 0.1
        ending = _ending(sustain, 21)
    lib = {**real, "beds": {bed: {**real["beds"][bed], "endings": [e]}}}
    pkg = _package()
    pkg["cues"][0].update(bed=bed, ending=1)
    sp = NB.sheet(_play(pkg), None, lib, ["package"])["spans"][0]
    assert sp["niente_by_s"] == pytest.approx(42.0)            # the last word at 40.0: 2.0 s before the deadline
    i0, y, _ = NB.render_span(sp, _noise(130, 22), ending)
    c = _rules(NB.measure(sp, y))["news-bed-ending"]
    assert c["ok"], c
    ro = c["evidence"]["ring_out"]
    assert ro["ring_s"] == pytest.approx(e["ring_s"]) and ro["ring_s"] >= NB.RING_MIN_S
    assert ro["measured_on"].startswith("the ending unducked")


def test_an_ending_with_no_recorded_ring_out_fails(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    assert not _rules(NB.measure(dict(sp, ending_ring_s=None), y))["news-bed-ending"]["ok"]


def test_the_ledgers_exit_at_68_9_is_never_used():
    lib = NB.library()
    assert 68.889 not in lib["beds"]["ledger"]["exits_s"] and 150.0 not in lib["beds"]["record"]["exits_s"]
    assert 57.778 in lib["beds"]["ledger"]["exits_s"] and 81.111 in lib["beds"]["ledger"]["exits_s"]
    # a span whose clock would first fit at 68.889 joins at the next exit
    lib = {**lib, "beds": {**lib["beds"], "ledger": {**lib["beds"]["ledger"], "endings": [
        {"cue": "ledger-end-1", "niente_s": 3.0, "ring_s": 2.0}]}}}
    p1, p2 = _package(id="a"), _package(id="b")
    for p in (p1, p2):
        p["cues"][0].update(bed="ledger")
    p2["cues"][0]["ending"] = 2
    lib["beds"]["ledger"]["endings"].append({"cue": "ledger-end-2", "niente_s": 3.0, "ring_s": 2.0})
    a, b = NB.sheet(_play(p1, p2), None, lib, ["package", "package"])["spans"]
    assert b["unused_from_s"] == a["exit_s"] and b["exit_s"] != 68.889


def test_the_ending_stretchs_gate_shuts_at_its_deadline(library):
    sh, [(sp, y)] = _place(_play(_package()), library)
    assert sp["stretches"][-1]["to_s"] == pytest.approx(44.0) and sp["niente_by_s"] == pytest.approx(42.0)
    g = NB.gate_curve(sp)
    assert g[int(41.9 * RATE)] == 1.0 and not np.any(g[int(42.0 * RATE):])
    assert not np.any(y[int(42.0 * RATE):])                   # nothing can reach a clip's lead-in after it


# --------------------------------------------------------------------------- the library's takes, and the journal

def test_the_bed_library_is_checked_by_sha256_and_decoded_sha256(tmp_path):
    from studio.news import score_check as SCK
    take = {"media_dir": "C:/omnibus-media/score/news-bed", "outputs": {
        "record.mix.wav": {"sha256": "a" * 64, "decoded_sha256": "b" * 64}}}
    tp = tmp_path / "news-bed.take.json"
    tp.write_text(json.dumps(take), encoding="utf-8")
    media = tmp_path / "media"
    (media / "score" / "news-bed").mkdir(parents=True)
    (media / "score" / "news-bed" / "record.mix.wav").write_bytes(b"x")
    env = {"OMNIBUS_MEDIA_ROOT": str(media), "OMNIBUS_MEDIA_ROOT_FROM": "C:/omnibus-media"}
    ok = SCK.bed_check(env, sha=lambda p: "a" * 64, decoded=lambda p: "b" * 64, take_path=tp)
    assert ok["ok"], ok
    bad = SCK.bed_check(env, sha=lambda p: "a" * 64, decoded=lambda p: "c" * 64, take_path=tp)
    assert not bad["ok"] and "decoded samples" in bad["problems"][0]
    gone = SCK.bed_check({"OMNIBUS_MEDIA_ROOT": str(tmp_path / "none"), "OMNIBUS_MEDIA_ROOT_FROM": "C:/omnibus-media"},
                         sha=lambda p: "a" * 64, decoded=None, take_path=tp)
    assert not gone["ok"] and "missing" in gone["problems"][0]


def test_the_journal_check_holds_v2_to_the_news_beds_closures_and_v1_to_its_old_rule():
    from studio.news import score_check as SCK
    q = {"kind": "lint", "rule": "no-music-under-quote", "status": "pass", "severity": "block"}
    v2 = [q, dict(q, rule="no-music-under-archival"), dict(q, rule="news-bed-violence"),
          dict(q, rule="news-bed-ending-fit", status="fail", severity="warn")]          # a span with no bed: advisory
    assert SCK.journal_check(v2)["ok"], SCK.journal_check(v2)
    assert not SCK.journal_check(v2[:1])["ok"]                                     # the closures never checked
    assert not SCK.journal_check(v2 + [dict(q, rule="news-bed-gap", status="fail")])["ok"]
    v1 = [q, dict(q, rule="no-music-under-news")]
    assert SCK.journal_check(v1)["ok"]
    assert not SCK.journal_check([q, dict(q, rule="no-music-under-news", status="fail")])["ok"]
