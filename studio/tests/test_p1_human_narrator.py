# Net-new in omnibus (P1); the RH-11 engine cases are lifted from document@e56b0e4:studio/tests/test_rh11_human_narrator.py
# (tweak: no timing manifest, no humanfit; see docs/TRANSPLANT-document-engine.md G1).
"""P1: the founder's read on omnibus.

- Three-state disclosure (human, clone, computer) in voice-disclosed, both directions: a human credit is the
  ruling's line and never says synthesised or clone; a clone or Kokoro credit always says it is a machine voice.
- voice-scope: the founder's voice never reads a quote.
- A human narrator accepted by A57 (narrator_problems), and its recorded takes by the voicing manifest
  (omnibus-voicing/1): custody under C:/void-takes only, never D: or a git working copy; a take read against
  another text goes to pickups; an unrecorded line refuses (issue 37: it waits for the next sitting, nothing fills).
- The RH-11 human chain lifted from void document: spectral subtraction plus the word-bounded pause gate, judged
  at -72 dBFS, no profile, no narrator EQ; a human take read from its main channel and its placed span; the
  founder's per-line voice-clean waiver.
"""

from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent / "fixture_news"))

import episode_v2 as EP2  # noqa: E402

from studio.engine import description as DSC  # noqa: E402
from studio.engine import narrator as NR  # noqa: E402
from studio.engine import render as R  # noqa: E402
from studio.news import lints as NL  # noqa: E402
from studio.news import voicing_manifest as NVO  # noqa: E402

HUMAN = dict(NR.HUMAN_NARRATOR)
SHA = "a" * 64
XSS = '"><img src=x onerror=alert(1)>'


def _takes(*parts):
    return "/".join(["C:", "void" + "-takes", *parts])


def _failing(res):
    return {c["rule"] for c in res if not c["ok"] and c["severity"] == "block"}


# --------------------------------------------------------------------------
# voice-disclosed, three-state, and voice-scope (studio/news/lints.py)
# --------------------------------------------------------------------------

def test_a_founder_read_episode_passes_every_rule():
    play, assets, inputs = EP2.episode()
    EP2.founder_read(play)
    res = NL.checks(play, assets, inputs=inputs)
    assert _failing(res) == set(), [c for c in res if not c["ok"] and c["severity"] == "block"]
    narrator = [c for c in res if c["rule"] == "voice-disclosed" and c["unit"] == "v-narrator"]
    assert narrator and narrator[0]["ok"] and narrator[0]["evidence"]["role"] == "narrator"
    assert any(c["rule"] == "voice-scope" and c["ok"] for c in res)


def test_the_human_credit_and_dot_label_are_the_rulings():
    assert NR.HUMAN_CREDIT == "Narrated by void's founder. Quoted words are read by a computer voice."
    assert NL.DOT_LABELS["human"] == "founder's voice" == NR.HUMAN_DOT_LABEL
    assert NL.narrator_disclosure_problems(HUMAN) == []


@pytest.mark.parametrize("credit", [
    "Narrated by a synthesised voice, Kokoro af_aoede",                                   # a machine credit
    "Narrated by void's founder, synthesised. Quoted words are read by a computer voice.",   # says synthesised
    "Narrated by void's founder. Quoted words are read by a computer voice. A clone.",       # says clone
    "Narrated by void's founder.",                                                           # drops the readings
    "",
])
def test_a_human_credit_never_says_synthesised_or_clone_and_is_the_rulings_line(credit):
    assert NL.narrator_disclosure_problems(dict(HUMAN, credit=credit)) != []


def test_a_human_narrator_with_the_synthesised_dot_label_is_refused():
    assert NL.narrator_disclosure_problems(dict(HUMAN, dot_label="synthesised voice"))


@pytest.mark.parametrize("voice", [
    {"engine": "kokoro", "voice": "af_aoede", "credit": NR.HUMAN_CREDIT, "dot_label": "synthesised voice"},
    {"engine": "kokoro", "voice": "af_aoede", "credit": "Narrated by a synthesised voice", "dot_label": "founder's voice"},
    {"engine": "kokoro", "voice": "af_aoede", "credit": "Narrated by Aoede", "dot_label": "synthesised voice"},
    {"engine": "kokoro", "voice": "af_aoede", "credit": "Read by void's founder, a synthesised voice",
     "dot_label": "synthesised voice"},
    {"engine": "kokoro", "voice": "af_aoede", "class": "human", "credit": NR.HUMAN_CREDIT,
     "dot_label": "founder's voice"},                                     # a synthetic take credited as a real read
    {"engine": "kokoro", "voice": "af_aoede", "class": "clone", "credit": "Narrated by a computer voice",
     "dot_label": "synthesised voice"},                                   # a clone that does not say so
])
def test_a_clone_or_kokoro_credit_always_says_so_and_never_claims_the_founders_read(voice):
    assert NL.narrator_disclosure_problems(voice) != []


def test_the_kokoro_and_clone_credits_in_use_still_pass():
    issue33 = "Narrated by a computer voice, Kokoro af_aoede, standing in for the founder's synthesised voice"
    for v in ({"engine": "kokoro", "voice": "af_aoede", "credit": issue33, "dot_label": "synthesised voice"},
              {"engine": "kokoro", "voice": "af_aoede", "credit": "Narrated by a synthesised voice, Kokoro af_aoede",
               "dot_label": "synthesised voice"},
              {"engine": "kokoro", "voice": "af_aoede", "class": "clone", "credit": NR.CLONE_CREDIT,
               "dot_label": "synthesised voice"}):
        assert NL.narrator_disclosure_problems(v) == [], v


EPISODES = Path(__file__).resolve().parents[2] / "episodes"


def test_issue_33_still_passes_voice_disclosed_scope_and_one_narrator():
    """Only issue 33 has a screenplay on main; issue 35 has none yet (the next test says so, and fails once it lands,
    so this coverage is extended to it rather than implied)."""
    play = json.loads((EPISODES / "33" / "screenplay.json").read_text(encoding="utf-8"))
    res = NL.disclosure_checks(play) + NL.scope_checks(play) + NL.one_narrator_checks(play)
    assert all(c["ok"] for c in res), [c for c in res if not c["ok"]]


def test_issue_35_has_no_screenplay_yet_so_it_is_not_covered_here():
    assert not (EPISODES / "35" / "screenplay.json").exists(), (
        "issue 35 now has a screenplay: add it to test_issue_33_still_passes_voice_disclosed_scope_and_one_narrator")


def test_voice_scope_refuses_a_quote_cast_to_the_founder():
    play, _, _ = EP2.episode()
    EP2.founder_read(play)
    EP2.line(play, "R1").update(read_by="v-narrator")
    res = NL.scope_checks(play)
    assert [c["unit"] for c in res if not c["ok"]] == ["R1"]
    # a quotation is never read by a narrator's voice, a Kokoro narrator's included (PR #51 review)
    play2, _, _ = EP2.episode()
    EP2.line(play2, "R1").update(read_by="v-narrator")
    assert [c["unit"] for c in NL.scope_checks(play2) if not c["ok"]] == ["R1"]


def test_a_human_reader_voice_is_refused_by_voice_disclosed():
    play, _, _ = EP2.episode()
    play["cast"]["voices"][1].update(engine="human", voice="founder")
    res = [c for c in NL.disclosure_checks(play) if c["unit"] == "v-reader"]
    assert res and not res[0]["ok"] and any("never reads a quote" in p for p in res[0]["evidence"]["problems"])
    assert not all(c["ok"] for c in NL.scope_checks(play))


# --------------------------------------------------------------------------
# A57: the human narrator (studio/engine/narrator.py, lifted RH-11)
# --------------------------------------------------------------------------

def test_the_three_classes_and_their_credits():
    assert NR.voice_class(HUMAN) == "human"
    assert NR.voice_class(NR.HOUSE_NARRATOR) == "computer"
    assert NR.voice_class({"engine": "kokoro", "class": "clone", "credit": NR.CLONE_CREDIT}) == "clone"
    for cls, credit in NR.CREDITS.items():
        voice = {"engine": "human" if cls == "human" else "kokoro", "class": cls, "credit": credit}
        assert NR.disclosure_problems(voice) == [], cls


def test_a_synthetic_voice_is_never_credited_as_a_real_read():
    assert NR.disclosure_problems(dict(NR.HOUSE_NARRATOR, credit=NR.HUMAN_CREDIT)) != []
    assert NR.disclosure_problems({"engine": "kokoro", "voice": "af_aoede", "class": "human",
                                   "credit": NR.HUMAN_CREDIT}) != []
    assert NR.disclosure_problems({"engine": "human", "class": "computer", "credit": NR.CREDIT}) != []
    assert NR.disclosure_problems({"engine": "kokoro", "class": "clone", "credit": "Narrated by Void's voice"}) != []
    assert NR.disclosure_problems({"engine": "kokoro", "class": "clone", "credit": NR.CREDIT}) != []


def test_a_human_narrator_is_accepted_and_takes_no_synthesis_setting_and_no_narrator_eq():
    assert "human" in NR.ENGINES and set(NVO.JUDGED) == set(NR.ENGINES)
    assert NR.narrator_problems(HUMAN) == []
    assert NR.narrator_problems(dict(HUMAN, speed=0.88)) != []
    assert NR.narrator_problems(dict(HUMAN, pitch_shift_st=-2)) != []
    eq, how, probs = R.narrator_eq_resolve({}, HUMAN)
    assert eq is None and how.startswith("off") and probs == []
    assert R.narrator_eq_resolve({"narrator_eq": {"warmth": {"db": 1}}}, HUMAN)[2] != []


def test_description_notes_say_the_class():
    assert DSC.notes({"narrator": {"credit": NR.HUMAN_CREDIT, "engine": "human", "voice": "founder",
                                   "class": "human"}})["narrator"] == DSC.HUMAN_NOTE
    assert "computer" not in DSC.HUMAN_NOTE and "synthes" not in DSC.HUMAN_NOTE
    computer = DSC.notes({"narrator": {"credit": NR.CREDIT, "engine": "kokoro", "voice": "af_aoede"}})["narrator"]
    assert computer.startswith("Narration: a computer voice") and "founder" not in computer


# --------------------------------------------------------------------------
# The recorded takes (studio/news/voicing_manifest.py, omnibus-voicing/1)
# --------------------------------------------------------------------------

def _play(issue=99, extra_narration=()):
    """A founder-read screenplay: two narration lines and one Kokoro reader line."""
    lines = [{"id": "N1", "kind": "vo", "text": "On Tuesday the council met.", "start_s": 0.0},
             {"id": "N2", "kind": "vo", "text": "It voted at noon.", "start_s": 4.0},
             {"id": "R1", "kind": "read", "text": "We agree.", "start_s": 8.0, "read_by": "v-reader"}]
    lines += [{"id": lid, "kind": "vo", "text": f"Line {lid}.", "start_s": 10.0 + i} for i, lid in enumerate(extra_narration)]
    return {"show": "omnibus", "issue": issue,
            "cast": {"voices": [dict(HUMAN), {"id": "v-reader", "engine": "kokoro", "voice": "am_michael", "speed": 0.86,
                                              "credit": "Read by a computer voice", "dot_label": "computer voice"}]},
            "parts": [{"id": "p1", "lines": lines}]}


def _rec(text, wav, voice="v-narrator", **kw):
    return dict({"voice": voice, "wav": wav, "sha256": SHA, "text_sha256": NR.sha256_text(text), "dur_s": 3.0,
                 "words": [{"w": "On", "start_s": 0.2, "end_s": 0.4}]}, **kw)


def _man(play, *, media=_takes("37"), drop=(), **over):
    lines = {}
    for ln in play["parts"][0]["lines"]:
        if ln["id"] in drop:
            continue
        if ln["kind"] == "vo":
            lines[ln["id"]] = _rec(ln["text"], f"{ln['id']}.wav")
        else:
            lines[ln["id"]] = _rec(ln["text"], f"audio/{ln['id']}.wav", voice="v-reader")
    man = {"schema": NVO.SCHEMA, "voices": {"v-narrator": {"engine": "human", "voice": "founder"},
                                           "v-reader": {"engine": "kokoro", "voice": "am_michael", "speed": 0.86,
                                                        "pitch_shift_st": 0.0}},
           "session": {"id": "s1", "room_tone_dbfs": -74.0}, "lines": lines}
    if media is not None:
        man["media"] = media
    man.update(over)
    return man


OK = dict(exists=lambda p: True, read_sha=lambda p: SHA, text_sha=NR.sha256_text, in_git=lambda p: False)


def test_a_recorded_take_manifest_is_accepted():
    play = _play()
    man = _man(play)
    assert NVO.human_problems(man, play, **OK) == []
    assert NVO.problems(man, play, **OK) == []
    placed = NVO.apply(play, man)
    n1 = placed["parts"][0]["lines"][0]
    assert n1["wav"] == _takes("37", "N1.wav") and n1["words"] == [{"w": "On", "t": 0.2}]
    t = NVO.human_timing(man, play)
    assert set(t["lines"]) == {"N1", "N2"} and t["session"]["room_tone_dbfs"] == -74.0


def test_a_full_takes_path_with_no_media_is_accepted_and_extent_and_rescued_are_known_keys():
    play = _play()
    man = _man(play, media=None)
    for lid in ("N1", "N2"):
        man["lines"][lid]["wav"] = _takes("37", f"{lid}.wav")
    man["lines"]["N1"].update(extent={"start_s": 0.3, "end_s": 2.5}, rescued=False)
    assert NVO.human_problems(man, play, **OK) == []
    assert NR.placed_span(man["lines"]["N1"]) == pytest.approx((0.25, 2.62))
    assert NR.placed_span(man["lines"]["N2"]) == (0.0, 3.0)            # no extent: the take placed whole


def test_a_take_read_against_another_text_goes_to_pickups():
    play = _play()
    man = _man(play)
    play["parts"][0]["lines"][1]["text"] = "It voted at one."
    probs = NVO.human_problems(man, play, **OK)
    assert probs == ["N2: the take was read against another text: refused, the line goes to pickups"]
    assert NVO.problems(man, play, **OK) == probs                       # the voicing-manifest lint refuses it too


def test_issue_37_an_unrecorded_line_waits_and_nothing_fills_it():
    play = _play(issue=37)
    probs = NVO.human_problems(_man(play, drop={"N2"}), play, **OK)
    assert len(probs) == 1 and probs[0].startswith("N2: not recorded. Issue 37 waits for the next sitting")
    assert "nothing fills it, no Kokoro line and no clone" in probs[0]
    # a Kokoro take put in its place is a fill: refused, never credited as the founder
    man = _man(play)
    man["lines"]["N2"]["voice"] = "v-reader"
    assert any("not the founder's read" in p for p in NVO.human_problems(man, play, **OK))
    # and so is casting the line to another narrator voice
    fill = _play(issue=37)
    fill["cast"]["voices"].append(dict(NR.HOUSE_NARRATOR, id="v-kokoro"))
    fill["parts"][0]["lines"][1]["read_by"] = "v-kokoro"
    assert any("one narrator per episode" in p for p in NVO.human_problems(_man(fill), fill, **OK))


def test_another_week_an_unrecorded_line_refuses_and_past_three_falls_back_as_a_whole_show():
    play = _play(issue=38)
    p = NVO.human_problems(_man(play, drop={"N2"}), play, **OK)
    assert p == ["N2: not recorded: record it at the next sitting; a founder-read episode is never filled with "
                 "another voice"]
    many = _play(issue=38, extra_narration=("N3", "N4", "N5"))
    p = NVO.human_problems(_man(many, drop={"N2", "N3", "N4", "N5"}), many, **OK)
    assert len(p) == 4 and all("past 3: the whole show falls back to Kokoro, labelled" in x for x in p)


@pytest.mark.parametrize("media,wav,why", [
    ("D:/void-takes/37", "N1.wav", "on D:"),
    ("D:/omnibus-media/37/voice", "N1.wav", "on D:"),
    (None, "N1.wav", "not under C:/void-takes"),                       # a bare name alone lands in the film folder
    (None, "D:/void-takes/37/N1.wav", "bare file name or a path under C:/void-takes"),
    (None, "C:/Users/aacri/claudeprojects/omnibus/episodes/37/N1.wav", "bare file name or a path under C:/void-takes"),
    (None, "C:/void-takes/../omnibus/N1.wav", "bare file name or a path under C:/void-takes"),
    (None, "audio/N1.wav", "bare file name or a path under C:/void-takes"),
])
def test_custody_refuses_a_take_off_c_void_takes(media, wav, why):
    play = _play()
    man = _man(play, media=None)
    if media is not None:
        man["media"] = media
    man["lines"]["N1"]["wav"] = wav
    probs = NVO.human_problems(man, play, **OK)
    assert any(why in p for p in probs), probs


def test_custody_refuses_a_take_inside_a_git_working_copy(tmp_path):
    play = _play()
    man = _man(play)
    probs = NVO.human_problems(man, play, **dict(OK, in_git=lambda p: True))
    assert probs and all("inside a git working copy" in p for p in probs)
    # the real check render passes
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    assert R.in_git_working_copy(repo / "takes" / "N1.wav")
    assert not R.in_git_working_copy(tmp_path / "elsewhere" / "N1.wav")
    assert R.in_git_working_copy(Path(__file__))                       # this repo is one


def test_custody_messages_and_the_take_path_are_untrusted_text():
    """A take path from the manifest is data: a hostile one is refused and echoed only as text."""
    play = _play()
    man = _man(play, media=None)
    man["lines"]["N1"]["wav"] = XSS
    probs = NVO.human_problems(man, play, **OK)
    assert any("bare file name or a path under C:/void-takes" in p for p in probs)


def test_a_manifest_whose_narrator_voice_is_not_human_is_refused():
    play = _play()
    man = _man(play)
    man["voices"]["v-narrator"] = {"engine": "kokoro", "voice": "af_aoede", "speed": 0.88, "pitch_shift_st": 0.0}
    probs = NVO.human_problems(man, play, **OK)
    assert len(probs) == 1 and "is not a human read" in probs[0]
    assert NVO.human_timing(man, play) == {"session": {"id": "s1", "room_tone_dbfs": -74.0}, "lines": {}}


def test_a_missing_or_altered_take_file_is_refused():
    play = _play()
    man = _man(play)
    assert any("is missing" in p for p in NVO.human_problems(man, play, **dict(OK, exists=lambda p: False)))
    assert any("is not the founder's take" in p
               for p in NVO.human_problems(man, play, **dict(OK, read_sha=lambda p: "b" * 64)))


def test_no_manifest_refuses_a_founder_read():
    play = _play()
    assert NVO.human_problems(None, play) and NVO.problems(None, play)
    assert NVO.human_problems(None, EP2.episode()[0]) == []          # a Kokoro narrator is not this check's


def test_render_places_a_founder_read_from_the_manifest_without_audio(tmp_path):
    film = tmp_path / "film"
    (film / "audio").mkdir(parents=True)
    play = _play()
    man = _man(play)
    man["lines"]["N1"]["extent"] = {"start_s": 0.5, "end_s": 2.0}
    (film / NVO.PATH).write_text(json.dumps(man), encoding="utf-8")
    eng = copy.deepcopy(play)
    for ln in eng["parts"][0]["lines"]:
        ln["kind"] = {"vo": "narration", "read": "testimony"}[ln["kind"]]
        ln.setdefault("read_by", "v-narrator")
    t = R.human_timing(eng, film)
    assert set(t["lines"]) == {"N1", "N2"}
    vl = {v["id"]: v for v in R.voice_lines(eng, film, {"R1": 1.0})}
    assert vl["N1"]["dur"] == pytest.approx(1.5 + 0.05 + 0.12) and vl["N2"]["dur"] == 3.0
    assert not list(film.rglob("*.wav"))


# --------------------------------------------------------------------------
# The human chain (lifted RH-11 cases, document@e56b0e4)
# --------------------------------------------------------------------------

def _take(noise_dbfs, seconds=3.0, seed=3):
    rng = np.random.default_rng(seed)
    n = int(seconds * R.AUDIO_RATE)
    t = np.arange(n) / R.AUDIO_RATE
    x = rng.standard_normal(n) * 10 ** (noise_dbfs / 20)
    voiced = (t % 1.0) < 0.6
    x = x + voiced * 0.2 * np.sin(2 * np.pi * 180 * t) * (1 + 0.3 * np.sin(2 * np.pi * 3 * t))
    return x.astype(np.float32)


def test_the_session_ruling_sets_the_cleanup():
    assert R.human_session({"session": {"room_tone_dbfs": -74.3}, "lines": {"a": {}}})["cleanup"] == R.HUMAN_CLEANUP
    assert R.human_session({"session": {"room_tone_dbfs": -60.0}, "lines": {"a": {}}})["cleanup"] == R.HUMAN_CLEANUP
    rows = {str(i): ({"rescued": True} if i < 2 else {}) for i in range(10)}
    assert R.human_session({"session": {"room_tone_dbfs": -60.0}, "lines": rows})["rerecord"] is True
    assert R.human_session(None) is None


def test_a_human_take_has_no_profile_and_no_eq_and_is_judged_at_72():
    ln = {"id": "N1", "kind": "narration", "text": "one two three four five six"}
    quiet = R.human_session({"session": {"room_tone_dbfs": -74.0}, "lines": {"N1": {}}})
    _, _, rec = R.process_take(_take(-95), ln, {"warmth": {"db": 3}}, None, human=quiet)
    assert rec["cleaned"]["human"] and rec["profile"] is None and rec["eq"] is None
    assert rec["cleaned"]["path"] == "spectral subtraction" and rec["cleaned"]["gate"] is None
    assert R.human_clean_verdict(rec["cleaned"], rec["level"])["ok"]
    noisy = R.human_session({"session": {"room_tone_dbfs": -55.0}, "lines": {"N1": {}}})
    _, _, rec2 = R.process_take(_take(-40), ln, None, None, human=noisy)
    v = R.human_clean_verdict(rec2["cleaned"], rec2["level"])
    assert not v["ok"] and any("over -72" in w for w in v["why"])
    _, _, syn = R.process_take(_take(-95), ln, None, None)
    assert not syn["cleaned"].get("human") and syn["profile"] is not None


def _read(noise_dbfs, words=4, word_s=0.6, gap_s=1.0, seed=5):
    rng = np.random.default_rng(seed)
    step = word_s + gap_s
    n = int(words * step * R.AUDIO_RATE)
    t = np.arange(n) / R.AUDIO_RATE
    x = rng.standard_normal(n) * 10 ** (noise_dbfs / 20)
    voiced = (t % step) < word_s
    x = x + voiced * 0.2 * np.sin(2 * np.pi * 180 * t) * (1 + 0.3 * np.sin(2 * np.pi * 3 * t))
    return x.astype(np.float32), [{"start_s": i * step, "end_s": i * step + word_s} for i in range(words)]


def test_the_pause_gate_acts_only_between_the_founders_words():
    ln = {"id": "N1", "kind": "narration", "text": "one two three"}
    sess = R.human_session({"session": {"room_tone_dbfs": -74.0}, "lines": {"N1": {}}})
    x, words = _read(-62)
    y0, r0 = R.clean_human(x, sess)
    y1, r1 = R.clean_human(x, dict(sess, words=words))
    assert r1["path"] == R.HUMAN_CLEANUP and r1["gate"]["regions"] >= 2 and r1["gate"]["gated_near_speech_frames"] == 0
    n = int(R.CLEAN_FRAME_S * R.AUDIO_RATE)
    guard = R.human_word_guard(len(x) // n, words)
    inside = np.repeat(guard, n)[: len(x)]
    assert np.array_equal(y0[: len(inside)][inside], y1[: len(inside)][inside])
    assert r1["after"]["floor_dbfs"] < r0["after"]["floor_dbfs"] - 20
    _, _, rec = R.process_take(x, ln, None, None, human=dict(sess, words=words))
    assert R.human_clean_verdict(rec["cleaned"], rec["level"])["ok"]
    assert "words" not in rec["cleaned"]["session"]


def test_human_take_carries_the_words_in_the_placed_spans_seconds():
    rec = {"dur_s": 4.0, "extent": {"start_s": 1.0, "end_s": 3.0}, "words": [{"w": "a", "start_s": 1.2, "end_s": 1.5}]}
    plan = {"human_timing": {"lines": {"N1": rec}}, "human_session": R.session_cleanup(-74.0, 1)}
    sess, span = R.human_take(plan, {"id": "N1", "kind": "narration"})
    assert span == (0.95, 3.12) and sess["words"] == [{"start_s": 0.25, "end_s": 0.55}]


def test_a_human_take_is_read_from_its_main_channel_and_its_placed_span(tmp_path):
    import soundfile as sf
    n = R.AUDIO_RATE
    f = tmp_path / "t.wav"
    sf.write(str(f), np.stack([np.full(n, 0.5, np.float32), np.full(n, 0.05, np.float32)], axis=1), R.AUDIO_RATE,
             subtype="FLOAT")
    x = R.read_line_audio(f, ({}, (0.25, 0.75)))
    assert len(x) == n // 2 and float(x.mean()) == pytest.approx(0.5)
    assert float(R._read_wav(f).mean()) == pytest.approx(0.275)


def test_fit_voices_moves_the_films_top_level_music_and_moments(tmp_path):
    from studio.engine import journal as J
    film = tmp_path / "film"
    film.mkdir()
    play = {"title": "T", "slug": "t", "cast": {"voices": [dict(NR.HOUSE_NARRATOR)], "speakers": []},
            "parts": [{"id": "p1", "kind": "chapter", "shots": [
                {"id": "S1", "kind": "archive_still", "start_s": 0.0, "dur_s": 40.0, "asset": "a"}],
                "lines": [{"id": "R1", "kind": "testimony", "start_s": 16.0, "text": "We were free.", "read_by": "v-01",
                           "wav": "audio/R1.wav"},
                          {"id": "N2", "kind": "narration", "start_s": 19.0, "text": "Three days earlier.",
                           "read_by": "v-narrator", "wav": "audio/N2.wav"}], "cues": [], "text": []}],
            "music": [{"id": "bed-1", "kind": "music", "start_s": 0.0, "end_s": 20.0}],
            "moments": [{"id": "sil-1", "start_s": 18.0, "end_s": 21.0, "silence": "intended"}]}
    j = J.Journal(film="t", kind="fit", directory=tmp_path / "j", timings=tmp_path / "j" / "t.jsonl")
    out = R.fit_voices(play, film, j, lengths={"R1": 3.0, "N2": 4.0})
    assert out["music"][0]["end_s"] == pytest.approx(20.8)
    assert out["moments"][0]["end_s"] == pytest.approx(21.8) and out["moments"][0]["start_s"] == 18.0


class _Rec:
    def __init__(self):
        self.lints, self.decisions = [], []

    def lint(self, rule, passed, **kw):
        self.lints.append(dict(kw, rule=rule, passed=passed))

    def decision(self, stage, what, why, **kw):
        self.decisions.append(dict(kw, what=what, why=why))


def _noisy_human_rec():
    ln = {"id": "N1", "kind": "narration", "text": "one two three four five six"}
    noisy = R.human_session({"session": {"room_tone_dbfs": -55.0}, "lines": {"N1": {}}})
    _, _, rec = R.process_take(_take(-40), ln, None, None, human=noisy)
    assert not R.human_clean_verdict(rec["cleaned"], rec["level"])["ok"]
    return ln, rec


def test_a_founder_waiver_turns_voice_clean_into_a_journaled_warning():
    ln, rec = _noisy_human_rec()
    j = _Rec()
    unclean, _ = R.journal_take(j, ln, rec, draft=False)
    assert unclean and [x["severity"] for x in j.lints if x["rule"] == "voice-clean"] == ["block"]
    w = {"by": "founder", "date": "2026-12-06", "ruling": "good enough for this draft"}
    j = _Rec()
    unclean, _ = R.journal_take(j, dict(ln, voice_clean_waiver=w), rec, draft=False)
    vc = [x for x in j.lints if x["rule"] == "voice-clean"]
    assert unclean == [] and len(vc) == 1 and vc[0]["passed"] is False and vc[0]["severity"] == "warn"
    assert any("waived by the founder" in d["what"] for d in j.decisions)


def test_only_a_well_formed_founder_waiver_waives():
    ln, rec = _noisy_human_rec()
    for bad in ({"by": "cos", "date": "2026-12-06", "ruling": "fine"}, {"by": "founder", "date": "today", "ruling": "x"},
                {"by": "founder", "date": "2026-12-06", "ruling": " "}, "yes"):
        j = _Rec()
        unclean, _ = R.journal_take(j, dict(ln, voice_clean_waiver=bad), rec, draft=False)
        assert unclean, bad
        assert any(x["rule"] == "voice-clean-waiver" and x["severity"] == "block" for x in j.lints)
    assert R.voice_clean_waiver({"id": "x"}) == (None, None)


# --------------------------------------------------------------------------
# The waiver's boundary (founder ruling 2026-12-11): a line's cleanliness, never its words
# --------------------------------------------------------------------------

WAIVER = {"by": "founder", "date": "2026-12-11", "ruling": "accepted as read"}


@pytest.mark.parametrize("issue", [37, 38])
def test_a_waiver_never_covers_a_misread_a_stale_take_a_missing_line_or_custody(issue):
    play = _play(issue=issue)
    for ln in play["parts"][0]["lines"]:
        if ln["kind"] == "vo":
            ln["voice_clean_waiver"] = dict(WAIVER)
    # a take read against another text (a misread, or a line edited since): refused, to pickups
    stale = copy.deepcopy(play)
    stale["parts"][0]["lines"][1]["text"] = "It voted at one."
    assert any("goes to pickups" in p for p in NVO.human_problems(_man(play), stale, **OK))
    assert any("goes to pickups" in p for p in NVO.problems(_man(play), stale, **OK))
    # an unrecorded line: refused (issue 37: it waits for the next sitting)
    missing = NVO.human_problems(_man(play, drop={"N2"}), play, **OK)
    assert missing and missing[0].startswith("N2: not recorded")
    assert ("waits for the next sitting" in missing[0]) == (issue == 37)
    # custody: refused
    assert NVO.human_problems(_man(play, media="D:/omnibus-media/37/voice"), play, **OK)


def test_a_waiver_covers_voice_clean_and_nothing_else_in_the_take_lints():
    ln, rec = _noisy_human_rec()
    j = _Rec()
    unclean, _ = R.journal_take(j, dict(ln, voice_clean_waiver=WAIVER), rec, draft=False)
    assert unclean == []
    assert {x["rule"] for x in j.lints if x["severity"] == "warn" and not x["passed"]} == {"voice-clean"}
    # a synthetic line is never waived: the waiver is read on a human read only
    _, _, syn = R.process_take(_take(-40), {"id": "N1", "kind": "narration", "text": ln["text"]}, None, None)
    j = _Rec()
    R.journal_take(j, dict(ln, voice_clean_waiver=WAIVER), syn, draft=False)
    assert not any((x.get("evidence") or {}).get("waiver") for x in j.lints)
    assert not any("waived" in d["what"] for d in j.decisions)


def test_the_d_drive_refusal_names_the_custody_rule_not_a_failing_drive():
    p = NVO.take_custody_problems("D:/void-takes/37/N1.wav")
    assert len(p) == 1 and "founder-voice custody rule" in p[0] and "takes never go on D:" in p[0]
    assert "failing" not in p[0]
    play = _play()
    m = NVO.human_problems(_man(play, media="D:/omnibus-media/37/voice"), play, **OK)
    assert len(m) == 1 and "takes never go on D:" in m[0] and "failing" not in m[0]


# --------------------------------------------------------------------------
# PR #51 review regressions (the reviewer's probes 1 to 3)
# --------------------------------------------------------------------------

def test_probe1_a_wav_named_on_a_founder_line_never_replaces_the_founders_take():
    play = _play()
    man = _man(play)
    play["parts"][0]["lines"][0]["wav"] = "audio/N1-kokoro.wav"
    want = "N1: the screenplay names its own take 'audio/N1-kokoro.wav'"
    assert any(p.startswith(want) for p in NVO.human_problems(man, play, **OK))
    assert any(p.startswith(want) for p in NVO.problems(man, play, **OK))
    applied = NVO.apply(play, dict(man))["parts"][0]["lines"][0]
    assert applied["wav"] == _takes("37", "N1.wav")                       # the manifest's take, always
    # the line naming the founder's own take (as the plan does after apply) is accepted
    play["parts"][0]["lines"][0]["wav"] = _takes("37", "N1.wav")
    assert NVO.human_problems(man, play, **OK) == []


def test_probe1_a_founder_lines_words_come_from_its_take():
    play = _play()
    play["parts"][0]["lines"][0]["words"] = [{"w": "Elsewhere", "t": 9.0}]
    n1 = NVO.apply(play, _man(play))["parts"][0]["lines"][0]
    assert n1["words"] == [{"w": "On", "t": 0.2}]


def test_probe1_a_founder_take_is_an_audio_file():
    play = _play()
    man = _man(play)
    man["lines"]["N1"]["wav"] = "N1.json"
    assert any("an audio file" in p for p in NVO.human_problems(man, play, **OK))


def test_probe2_a_reader_voice_with_engine_human_and_class_computer_is_refused():
    play, a, i = EP2.episode()
    play["cast"]["voices"][1].update(engine="human", voice="founder", **{"class": "computer"})
    assert not all(c["ok"] for c in NL.disclosure_checks(play))
    assert [c["unit"] for c in NL.scope_checks(play) if not c["ok"]] == ["R1", "R2"]
    assert {"voice-disclosed", "voice-scope"} <= _failing(NL.checks(play, a, inputs=i))


def test_probe3_a_second_human_narrator_beside_kokoro_is_refused():
    from studio.news import schema as SC
    play, a, i = EP2.episode()
    play["cast"]["voices"].append(dict(NR.HUMAN_NARRATOR, id="v-founder"))
    EP2.line(play, "L-signoff").update(read_by="v-founder")
    assert "one-narrator" in _failing(NL.checks(play, a, inputs=i))
    eng = SC.engine_play(play)
    assert R.narrator_voice(eng)["id"] == NVO.narrator_of(eng)["id"] == "v-narrator"
    assert NVO.human_narrator(eng) is None
    man = {"schema": NVO.SCHEMA, "voices": {}, "lines": {}}
    assert any(p.startswith("L-signoff: read by the founder's voice 'v-founder'") for p in NVO.problems(man, eng))


def test_probe3_the_narrator_resolves_from_the_first_narration_line_as_render_does():
    play = _play()
    play["cast"]["voices"][0]["id"] = "v-founder"
    for ln in play["parts"][0]["lines"]:
        if ln["kind"] == "vo":
            ln["read_by"] = "v-founder"
    assert NVO.human_narrator(play)["id"] == "v-founder"
    man = _man(play)
    man["voices"] = {"v-founder": man["voices"]["v-narrator"], "v-reader": man["voices"]["v-reader"]}
    for lid in ("N1", "N2"):
        man["lines"][lid]["voice"] = "v-founder"
    assert NVO.human_problems(man, play, **OK) == []


def test_probe4_an_engine_spelled_human_is_refused_never_a_test_tone():
    v = dict(NR.HUMAN_NARRATOR, engine="Human")
    assert NR.voice_class(v) == "human"
    assert any("spelled" in p for p in NR.narrator_problems(v))
    assert any("spelled" in p for p in NL.narrator_disclosure_problems(v))
    v2 = dict(v, credit="Narrated by a synthesised voice", dot_label="synthesised voice")
    v2.pop("class")
    assert NL.narrator_disclosure_problems(v2) and NR.narrator_problems(v2)
    p4 = _play()
    p4["cast"]["voices"][0] = v2
    assert any("spelled" in p for p in NVO.problems(_man(p4), p4, **OK))


@pytest.mark.parametrize("credit", [
    "Narrated by void’s founder. Quoted words are read by a computer voice.",
    "Narrated  by void's founder. Quoted words are read by a computer voice.",
    "Voiced by void's founder. Quoted words are read by a computer voice.",
    "Spoken by the founder of void. Quoted words are read by a computer voice.",
    "Narrated by void's founder. Quoted words are read by a computer voice.",
    "Narrated by Void's Founder, in a computer voice",
])
def test_probe5_a_kokoro_credit_never_claims_the_founders_read(credit):
    k = {"id": "v-narrator", "engine": "kokoro", "voice": "af_aoede", "speed": 0.88, "credit": credit,
         "dot_label": "synthesised voice"}
    assert NR.disclosure_problems(k) and NL.narrator_disclosure_problems(k)


@pytest.mark.parametrize("credit", [
    "Narrated by void's founder.\u00a0Quoted words are read by a computer voice.",
    "Narrated by void's founder.  Quoted words are read by a computer voice.",
])
def test_probe5b_a_human_credit_is_the_rulings_text_with_whitespace_collapsed(credit):
    assert NL.narrator_disclosure_problems(dict(NR.HUMAN_NARRATOR, credit=credit)) == []


@pytest.mark.parametrize("credit,dot", [
    ("Narrated by void\u2019s founder. Quoted words are read by a computer voice.", "founder's voice"),
    (NR.HUMAN_CREDIT.upper(), "founder's voice"),
    (NR.HUMAN_CREDIT, "FOUNDER\u2019S VOICE"),
    (NR.HUMAN_CREDIT, "founder\u2019s voice"),
    ("Narrated by void's fo\u200bunder. Quoted words are read by a computer voice.", "founder's voice"),
])
def test_a_human_credit_or_dot_label_variant_is_never_accepted(credit, dot):
    """The normaliser refuses; it never accepts a variant that would then print (PR #51 re-review)."""
    assert NL.narrator_disclosure_problems(dict(NR.HUMAN_NARRATOR, credit=credit, dot_label=dot))


def test_probe3b_a_quote_recast_as_founder_narration_is_refused():
    for wrap in ("{}", '"{}"', "“{}”", "As the clerk wrote, “{}”"):
        play, a, i = EP2.episode()
        EP2.founder_read(play)
        ln = EP2.line(play, "R1")
        ln.update(kind="vo", text=wrap.format(ln["text"]))
        ln.pop("read_by", None)
        ln.pop("quote_sha256", None)
        assert "voice-scope" in _failing(NL.checks(play, a, inputs=i)), wrap
    # a quote_sha256 on a narration line is refused even when its text is changed
    play, a, i = EP2.episode()
    EP2.founder_read(play)
    EP2.line(play, "L-signoff")["quote_sha256"] = "c" * 64
    assert [c["unit"] for c in NL.scope_checks(play, i) if not c["ok"]] == ["L-signoff"]


def test_a_clone_narrator_never_reads_a_quote_either():
    play, a, i = EP2.episode()
    play["cast"]["voices"].append({"id": "v-clone", "engine": "kokoro", "voice": "af_aoede", "speed": 0.88,
                                   "class": "clone", "credit": NR.CLONE_CREDIT, "dot_label": "computer voice"})
    EP2.line(play, "R1").update(read_by="v-clone")
    assert "voice-scope" in _failing(NL.checks(play, a, inputs=i))


def _junction(link: Path, target: Path):
    import os
    import subprocess
    if sys.platform == "win32":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        os.symlink(target, link, target_is_directory=True)


def _unlink(link: Path):
    import os
    if sys.platform == "win32":
        os.rmdir(link)                      # removes the junction only, never its target
    else:
        os.unlink(link)


def test_probe2_custody_follows_a_junction_to_the_real_file(tmp_path, monkeypatch):
    from pathlib import PureWindowsPath
    root = tmp_path / "void-takes"
    root.mkdir()
    monkeypatch.setattr(NVO, "TAKES_ROOT", root.as_posix().lower())
    monkeypatch.setattr(NVO, "TAKES_DRIVE", PureWindowsPath(root.resolve().as_posix()).drive.lower())
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    (repo / "audio").mkdir()
    real = root / "real"
    real.mkdir()
    for d in (repo / "audio", real):
        for n in ("N1.wav", "N2.wav"):
            (d / n).write_bytes(b"RIFF")
    links = [root / "37", root / "alias"]
    try:
        _junction(links[0], repo / "audio")                 # under the root as text, inside a git working copy really
        _junction(links[1], real)                           # a junction that stays under the root: accepted
        play = _play()
        check = dict(OK, exists=lambda p: Path(p).exists(), in_git=R.in_git_working_copy, resolve=R.resolve_take)
        assert not R.in_git_working_copy(links[0] / "N1.wav")    # the text alone passes: the gap the review found
        bad = NVO.human_problems(_man(play, media=links[0].as_posix()), play, **check)
        assert len(bad) == 2 and all("resolves to" in p and "outside" in p for p in bad), bad
        assert NVO.human_problems(_man(play, media=links[1].as_posix()), play, **check) == []
        # without the resolve step the junction would pass: render passes it on both checks
        assert NVO.human_problems(_man(play, media=links[0].as_posix()), play, **dict(check, resolve=None)) == []
    finally:
        for ln in links:
            if os.path.lexists(ln):
                _unlink(ln)
    assert (repo / "audio" / "N1.wav").exists() and (real / "N1.wav").exists()


def test_a_waiver_never_covers_an_unmeasurable_take_or_a_session_to_re_record():
    ln, rec = _noisy_human_rec()
    redo = copy.deepcopy(rec)
    redo["cleaned"]["session"] = dict(redo["cleaned"]["session"], rerecord=True)
    j = _Rec()
    unclean, _ = R.journal_take(j, dict(ln, voice_clean_waiver=WAIVER), redo, draft=False)
    assert unclean and [x["severity"] for x in j.lints if x["rule"] == "voice-clean"] == ["block"]
    assert any("waiver not applied" in d["what"] for d in j.decisions)
    short = copy.deepcopy(rec)
    short["cleaned"] = {"human": True, "cleaned": False, "why": "too short to measure", "session": {}}
    j = _Rec()
    unclean, _ = R.journal_take(j, dict(ln, voice_clean_waiver=WAIVER), short, draft=False)
    assert unclean and any("waiver not applied" in d["what"] for d in j.decisions)
    assert set(R.human_clean_verdict(rec["cleaned"], rec["level"])["reasons"]) <= R.WAIVABLE_CLEAN_REASONS


# --------------------------------------------------------------------------
# PR #51 re-review (probe 4): a quote in the founder's voice in any form, and fixed machine credits
# --------------------------------------------------------------------------

QUOTE = "The contract was signed without the council's vote."


@pytest.mark.parametrize("text", [
    'The council said: "The contract was signed without the council\'s vote."',
    '"The contract was signed without the council\'s vote".',                         # British punctuation
    "\u201cThe contract was signed without the council\u2019s vote.\u201d",              # curly quotes, apostrophe
    "The contract was signed without the council's vote",                              # no final period
    "the contract was signed without the council's vote.",                             # lower case
    "They wrote that the contract was signed without the council's vote.",             # reported speech
    "They wrote that the contract was signed without the council\u2019s vote, and left.",
    "They wrote that the contract was sig\u200bned without the council's vote.",       # a zero-width space
])
def test_probe4_a_quote_in_the_founders_narration_is_refused_in_any_form(text):
    play, a, i = EP2.episode()
    EP2.founder_read(play)
    ln = EP2.line(play, "R1")
    ln.update(kind="vo", text=text)
    ln.pop("read_by", None)
    ln.pop("quote_sha256", None)
    assert "voice-scope" in _failing(NL.checks(play, a, inputs=i))


def test_probe4_any_quotation_mark_in_the_founders_narration_is_refused():
    play, a, i = EP2.episode()
    EP2.founder_read(play)
    EP2.line(play, "L-signoff").update(text="That was the week the council said \u201cenough\u201d.")
    assert [c["unit"] for c in NL.scope_checks(play, i) if not c["ok"]] == ["L-signoff"]


def test_probe4_ordinary_founder_narration_still_passes():
    play, a, i = EP2.episode()
    EP2.founder_read(play)
    EP2.line(play, "L-signoff").update(text="That was the week the council's contract was published.")
    assert "voice-scope" not in _failing(NL.checks(play, a, inputs=i))
    assert NL.quote_norm(QUOTE) == " the contract was signed without the councils vote "


@pytest.mark.parametrize("credit", [
    "Narrated by a person, not a computer voice.",
    "Not a computer voice: narrated by a real person.",
    "Narrated by a computer\u200b voice",                                    # a zero-width space
    "Narrated by a c\u043emputer voice",                                     # a Cyrillic o
    "Narrated by void's foun\u200bder, not a computer voice.",
    "Narrated by void's f\u043eunder, a computer voice.",
    "A synthesised voice? No: narrated by void's creator.",
    "Narrated by a computer voice, Kokoro af_aoede, standing in for nobody",
])
def test_probe4_a_machine_narrator_credit_is_a_fixed_text(credit):
    k = {"id": "v-narrator", "engine": "kokoro", "voice": "af_aoede", "speed": 0.88, "credit": credit,
         "dot_label": "synthesised voice"}
    assert NR.disclosure_problems(k) and NL.narrator_disclosure_problems(k)


def test_probe4_the_fixed_machine_credits_pass():
    for cls, credit in (("computer", NR.CREDIT), ("clone", NR.CLONE_CREDIT),
                        ("computer", "Narrated by a synthesised voice, Kokoro af_aoede"),
                        ("computer", "Narrated by a computer voice, Kokoro af_aoede, standing in for the founder's "
                                     "synthesised voice"),
                        ("computer", "Narrated  by a computer voice")):
        assert NR.machine_credit_allowed(credit, cls), credit
    assert not NR.machine_credit_allowed(NR.CLONE_CREDIT, "computer")


# --------------------------------------------------------------------------
# PR #51 re-review (probe 5): an extract known by its hash alone, and fixed reader credits
# --------------------------------------------------------------------------

SECRET = "The mayor will resign before the vote on Friday."


def _hash_only_extract(text=None):
    play, a, i = EP2.episode()
    i = copy.deepcopy(i)
    rec = {"id": "doc-secret", "date": "2026-03-05", "quote_sha256": NR.sha256_text(SECRET)}
    if text is not None:
        rec["text"] = text
    next(s for s in i["rundown"]["stories"] if s["slug"] == "THE CONTRACT IS PUBLISHED")["primary_sources"].append(rec)
    return play, a, i


def test_probe5_h1_a_hash_only_extract_is_refused_and_the_founder_cannot_read_it():
    play, a, i = _hash_only_extract()
    EP2.founder_read(play)
    EP2.line(play, "L-signoff").update(text=SECRET)
    res = NL.checks(play, a, inputs=i)
    assert {"news-inputs", "voice-scope"} <= _failing(res)
    assert any("has no text, so the founder's narration cannot be checked against it" in c["evidence"]["why"]
               for c in res if c["rule"] == "voice-scope" and not c["ok"])


def test_probe5_a_hash_only_extract_fails_news_inputs_in_every_episode():
    play, a, i = _hash_only_extract()
    assert _failing(NL.checks(play, a, inputs=i)) == {"news-inputs"}
    play, a, i = _hash_only_extract(text="Another text.")
    assert "news-inputs" in _failing(NL.checks(play, a, inputs=i))       # words that do not hash to it


def test_probe5_h1b_the_extract_with_its_words_is_refused_in_the_founders_voice():
    play, a, i = _hash_only_extract(text=SECRET)
    EP2.founder_read(play)
    EP2.line(play, "L-signoff").update(text=SECRET)
    assert _failing(NL.checks(play, a, inputs=i)) == {"voice-scope"}


def test_issue_33s_extracts_all_carry_their_words():
    inputs = {"rundown": json.loads((EPISODES / "33" / "rundown.json").read_text(encoding="utf-8")),
              "echo": json.loads((EPISODES / "33" / "echo-pick.json").read_text(encoding="utf-8"))}
    assert NL.extract_problems(inputs) == []
    assert len([d for src in inputs.values() for d in NL._iter_dicts(src) if "quote_sha256" in d]) == 18


@pytest.mark.parametrize("credit", [
    "Read by a person, not a computer voice.",
    "Read by void's fo​under, not a computer voice.",
    "Read by a computer​ voice",
    "Read by a cоmputer voice, Kokoro am_michael",
    "Read by a computer voice, but not really",
])
def test_a_reader_credit_is_a_fixed_text(credit):
    play, a, i = EP2.episode()
    play["cast"]["voices"][1].update(credit=credit)
    assert "voice-disclosed" in _failing(NL.checks(play, a, inputs=i))


def test_the_reader_credits_in_use_pass():
    for c in ("Read by a computer voice", "Documents read by a computer voice, Kokoro am_michael",
              "Quotations read by a computer voice, Kokoro am_michael", "Read by a computer voice,  Kokoro am_michael"):
        assert NR.READER_CREDIT.fullmatch(" ".join(c.split())), c


def test_a_curly_possessive_in_founder_narration_passes():
    play, a, i = EP2.episode()
    EP2.founder_read(play)
    EP2.line(play, "L-signoff").update(text="The council’s week ended on Friday.")
    assert "voice-scope" not in _failing(NL.checks(play, a, inputs=i))


# --------------------------------------------------------------------------
# Merged with #50: a founder-read v2 episode keeps v2's voicing rules
# --------------------------------------------------------------------------

def test_a_founder_read_v2_episode_never_voices_a_sot_and_keeps_narration_share_advisory():
    play = _play()
    play["parts"][0]["lines"].append({"id": "S1", "kind": "sot", "text": "We voted.", "start_s": 12.0,
                                      "clip": "v-rail", "read_by": "v-narrator"})
    man = _man(play)
    assert "S1" not in {ln["id"] for ln in NVO.voiced_lines(play)}
    assert NVO.human_problems(man, play, **OK) == []                  # no founder take is asked of a sound bite
    assert "S1" not in NVO.human_timing(man, play)["lines"]
    applied = {ln["id"]: ln for ln in NVO.apply(play, man)["parts"][0]["lines"]}
    assert "wav" not in applied["S1"] and applied["N1"]["wav"] == _takes("37", "N1.wav")
    full, a, i = EP2.episode()
    EP2.founder_read(full)
    res = NL.checks(full, a, inputs=i)
    share = [c for c in res if c["rule"] == "narration-share"]
    assert share and all(c["severity"] == "warn" for c in share)
    assert not [c for c in res if c["rule"] == "narration-ceiling"]
