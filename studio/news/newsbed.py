# Net-new in omnibus (P1, the news bed in the engine).
"""The news bed in the engine: where it plays, how it is placed, and the lints that hold it (founder rulings
2026-12-10 and 2026-12-11; the music director's spec, episodes/skeleton/score/NEWS-BED.md, sections 2, 3, 6 and 9;
the reference code it lifts, episodes/skeleton/score/news-bed/audit.py: place(), gate_curve(), duck_curve()).

Pure: the cue sheet (``sheet``) is computed from the screenplay alone, the curves and the placed bed
(``render_span``) from arrays, and the measurements (``measure``) from arrays. The engine (studio/engine/render.py)
reads the library's WAVs and journals the measurements; studio/news/lints.py journals the plan checks (``checks``).

**The screenplay.** A news bed is a music cue in a v2 news part's ``cues``: ``{"id", "kind": "music", "role":
"news_bed", "bed": "record" | "ledger" | "open", "ending": 1 | 2}``. It states no times: it spans its part, and the
engine places it. Every v2 story says whether it is an account of violence (``violence``: true or false, set by the
writer and never guessed): each lead and package part, each tease beat (the tease part's ``beats``) and each brief
(the briefs part's ``briefs``), a beat or brief being ``{"id", "start_s", "end_s", "violence"}``, cut to cut. A
narrator line may say ``violence: true`` too (a line that recounts a killing inside a package that is not one). A
missing field refuses (``news-bed-violence``); a boolean, not ``silence: intended``, because "not violence" must be
stated as well as "violence" for a missing field to be told apart from a no.

**Where the bed may sound** (NEWS-BED.md section 2): under the narrator in the tease, the lead, the packages and the
brief run; never under a quote (a read line or a bite: 0.25 s before its first word to 0.5 s after its last), never
over a clip with its own sound up (nat or sot, nat under VO included: cut to cut), never under a line, beat, brief or
package declared an account of violence. In the tease and the run a beat or brief closes cut to cut when it is
violence, carries its footage's own sound, or (the tease) carries a bite; a door out ends 0.25 s before a closed
beat's or brief's first word when that word comes sooner than the cut.

**The doors and the floor** (section 3): 1.5 s raised-cosine doors; two closures under 3.0 s apart, or an open
stretch under 4.0 s once its doors are taken, stay closed (no flutter).

**The ending** (section 6, step 3, with the fit rule): an ending is never paused. It lands only in an open stretch at
least as long as its time to -60 dBFS (the take's measured ring-out, unducked from its start) plus one door. It
reaches -60 dBFS by the stretch's end or by 2.0 s after the stretch's last narrator word, whichever is sooner: the
tease's by the title's first frame, the run's by the Echo bumper's first frame when its stretch ends the part. If the
last stretch is too short the ending lands in the last stretch that fits and the bed stays out after it; if none
fits, the span has no bed.

**The clock** (section 6, steps 2 and 4): the body plays only while the gate is open and pauses under a closure. The
ending joins at the first exit E for which ``E - 2.0 - need`` is not before the bed's unused clock; a bed used twice
in a programme continues from the exit its first span took, and takes the other ending.

**The duck** (section 3): the delivered ``.mix.wav`` sits at the gap level (-32 LUFS played); 7 dB under any voice
(-39), held through a gap under 1.2 s, rising over 1.5 s in a longer one and back over 0.25 s before the next word.
W2 fix (a): after the span's last word the duck releases to the gap level over 1.5 s, never above it, so the written
ending is heard at its written level.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
LIBRARY_PATH = REPO / "episodes" / "skeleton" / "score" / "news-bed" / "news-bed.take.json"
GRAMMAR = "omnibus NEWS-BED 2, 3, 6, 9 (founder 2026-12-10, 2026-12-11)"
RATE = 48000
ROLE = "news_bed"
BEDS = ("record", "ledger", "open")
TEASE_BED = "open"
BED_SEGMENTS = ("tease", "lead", "package", "briefs")
UNIT_KEYS = {"tease": "beats", "briefs": "briefs"}      # the segments closed unit by unit, and the field naming them

DOOR_S = 1.5                        # section 3: a door in or out, raised cosine
QUOTE_LEAD_S, QUOTE_TAIL_S = 0.25, 0.5   # a closure around a quote: from 0.25 s before its first word to 0.5 s after
HOLD_CLOSED_GAP_S = 3.0             # two closures less than this apart stay one
MIN_OPEN_S = 4.0                    # an open stretch under this once its doors are taken stays closed (no flutter)
XFADE_S = 2.0                       # the ending's equal-power join over the 2.0 s before its exit
NIENTE_AFTER_LAST_WORD_S = 2.0      # the ending at -60 dBFS by 2.0 s after the stretch's last narrator word
NIENTE_DBFS = -60.0
NIENTE_TOL_S = 0.1                  # the 50 ms envelope's grain, as audit.py judges it
RING_MIN_S = 1.5                    # A60 (6): from within 6 dB of the closing level to -60 dBFS
GAP_LUFS = -32.0                    # the delivered .mix.wav's level, played, and the gap level
UNDER_VOICE_LUFS = -39.0            # the founder's level under the narrator
DUCK_DB = GAP_LUFS - UNDER_VOICE_LUFS    # 7 dB
DUCK_HOLD_S, LIFT_S, DUCK_LEAD_S = 1.2, 1.5, 0.25
LEVEL_TOL_DB = 2.0                  # NEWS-BED.md section 3's +-2 around -39 (the music director's spec of the
                                    # founder's -39), and this builder's gap ceiling: -32 + 2 LU momentary
# "Holds still" (section 3 left the threshold to this ticket): at least half of the 3 s windows under the narrator,
# where the gate is fully open and before the ending, within +-2 dB of -39. The measured placements held 89.4% (the
# record), 78.8% (the ledger) and 50% (the tease, whose few windows the door in cut into); this engine measures only
# where the gate is fully open, so the tease's door no longer counts against it, and holds every span to 75%
# (review of PR #58). No window to judge is a warning, never a silent pass.
HOLDS_STILL_SHARE = 0.75
GAP_LIFT_MIN_DB = 0.5               # this builder's: in a gap of 1.2 s or more the duck lifts by more than this
OPEN_SHARE_MIN = 0.5                # the run has no bed when its open briefs hold under half its narrator time
# W3: the record's last exit joins 2.09 LU up, the ledger's at 68.9 s 2.01 LU up (founder ruling 2026-12-11: never
# used); the placement never takes either
WAIVED_EXITS = {"record": (150.0,), "ledger": (68.889,)}
EPS = 1e-6

# judged on the screenplay (studio/news/lints.py journals them at plan time)
RULES = ("news-bed-violence", "news-bed-tease", "news-bed-briefs", "news-bed-ending-fit", "news-bed-no-replay",
         "no-music-under-archival", "news-bed-only")
# judged on the bed as placed (studio/engine/render.py, news_bed_lints): the levels, the doors and the closures
MIX_RULES = ("news-bed-under-voice", "news-bed-gap", "news-bed-doors", "news-bed-ending", "no-music-under-archival",
             "no-music-under-quote", "news-bed-violence")


def _check(rule, ok, *, unit=None, severity="block", evidence=None) -> dict:
    return {"rule": rule, "ok": bool(ok), "unit": unit, "severity": severity, "evidence": evidence, "grammar": GRAMMAR}


def is_bed_cue(c) -> bool:
    return isinstance(c, dict) and c.get("kind", "music") == "music" and c.get("role") == ROLE


# --------------------------------------------------------------------------- the library

def library(path: Path | str = LIBRARY_PATH) -> dict:
    """The bed library as the placement reads it, from its take record (news-bed.take.json): each bed's exits (W3's
    waived exits removed), its endings with their measured time to -60 dBFS and their ring-out (the audit's, on the
    ending itself, unducked from its first sample; a ``ring_out_mid`` the record carries, measured on the mono mid the
    engine plays, wins where present), and each delivered file's name and played-minus-mid offset."""
    take = json.loads(Path(path).read_text(encoding="utf-8"))
    ring = ((take.get("audit") or {}).get("cues") or {})
    beds = {}
    for name, b in (take.get("beds") or {}).items():
        exits = [float(e) for e in b.get("exits_s") or [] if float(e) not in WAIVED_EXITS.get(name, ())]
        endings = []
        for cue in b.get("endings") or []:
            rec = ring.get(cue) or {}
            ro = rec.get("ring_out_mid") or rec.get("ring_out") or {}
            t, r = ro.get("t_minus60_s"), ro.get("ring_s")
            endings.append({"cue": cue, "niente_s": None if t is None else float(t),
                            "ring_s": None if r is None else float(r),
                            "ring_from": "ring_out_mid" if rec.get("ring_out_mid") else "ring_out"})
        beds[name] = {"body": b.get("body"), "exits_s": exits, "endings": endings}
    files = {}
    for fn, o in (take.get("outputs") or {}).items():
        lv = o.get("loudness") or {}
        files[fn] = {"cue": o.get("cue"), "shaped": o.get("shaped"), "sha256": o.get("sha256"),
                     "decoded_sha256": o.get("decoded_sha256"), "played": lv.get("played"), "mid": lv.get("mid")}
    return {"path": str(path), "media_dir": take.get("media_dir"), "beds": beds, "files": files}


def delivered(cue: str) -> str:
    """The file the engine plays for a cue: the shaped take at the gap level (section 3, "as delivered")."""
    return f"{cue}.mix.wav"


# --------------------------------------------------------------------------- the screenplay, read

def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _shot_dur(s: dict) -> float:
    if s.get("kind") == "archive_video" and _num(s.get("out_s")) and _num(s.get("in_s")):
        return float(s["out_s"]) - float(s["in_s"])
    return float(s.get("dur_s") or 0.0)


def part_span(p: dict) -> tuple[float, float] | None:
    shots = p.get("shots") or []
    if shots:
        return (min(float(s.get("start_s") or 0.0) for s in shots),
                max(float(s.get("start_s") or 0.0) + _shot_dur(s) for s in shots))
    spans = [(float(x["start_s"]), float(x["start_s"]) + float(x.get("dur_s") or 0.0)) for x in p.get("lines") or []
             if _num(x.get("start_s"))]
    return (min(a for a, _ in spans), max(b for _, b in spans)) if spans else None


def line_time(ln: dict, durations: dict | None) -> tuple[float, float]:
    a = float(ln.get("start_s") or 0.0)
    if durations and ln.get("id") in durations:
        return a, a + float(durations[ln["id"]])
    if _num(ln.get("dur_s")):
        return a, a + float(ln["dur_s"])
    words = len(str(ln.get("text") or "").split())
    return a, a + words / 2.5                       # 150 words a minute, as lints.EST_WPM


def own_sound(p: dict) -> list[tuple[float, float, str]]:
    """The part's clips with their own sound up (nat, nat under VO included, and sot): (from, to, shot id)."""
    out = []
    for s in p.get("shots") or []:
        if s.get("kind") != "archive_video":
            continue
        snd = s.get("sound") if isinstance(s.get("sound"), dict) else {}
        role = snd.get("role") or ("muted" if snd.get("mode") == "mute" else "nat")
        if role in ("nat", "sot"):
            a = float(s.get("start_s") or 0.0)
            out.append((a, a + _shot_dur(s), s.get("id")))
    return out


def _overlap(a0, a1, b0, b1) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def _union(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def violence_problems(play: dict, segments: list) -> list[dict]:
    """Every v2 story that does not say whether it is an account of violence (refused, never guessed): a lead or
    package part with no ``violence``, a tease or brief run with narrator lines and no beats or briefs, a beat or
    brief with no ``violence`` or no times, and a narrator line of the tease or the run that lies in no beat or
    brief."""
    out = []
    for p, seg in zip(play.get("parts") or [], segments):
        for ln in p.get("lines") or []:
            if isinstance(ln, dict) and "violence" in ln and not isinstance(ln["violence"], bool):
                out.append({"unit": ln.get("id"), "why": f"a line's violence is true or false, not {ln['violence']!r}"})
        if seg in ("lead", "package") and not isinstance(p.get("violence"), bool):
            out.append({"unit": f"part {p.get('id')}", "why": "a lead or package part states violence: true or false"})
        key = UNIT_KEYS.get(seg)
        if not key:
            continue
        units = p.get(key)
        vo = [ln for ln in p.get("lines") or [] if ln.get("kind") == "vo"]
        if not isinstance(units, list) or not units:
            if vo:
                out.append({"unit": f"part {p.get('id')}", "why": f"the {seg} part declares its {key} "
                            "([{id, start_s, end_s, violence}], cut to cut)"})
            continue
        for k, u in enumerate(units):
            uid = u.get("id") if isinstance(u, dict) else None
            if not isinstance(u, dict) or not isinstance(u.get("violence"), bool):
                out.append({"unit": uid or f"{p.get('id')}.{key}[{k}]", "why": f"each of the {key} states violence: "
                            "true or false"})
            elif not (_num(u.get("start_s")) and _num(u.get("end_s")) and float(u["end_s"]) > float(u["start_s"])):
                out.append({"unit": uid or f"{p.get('id')}.{key}[{k}]", "why": "start_s and end_s, end after start"})
        timed = [u for u in units if isinstance(u, dict) and _num(u.get("start_s")) and _num(u.get("end_s"))]
        for ln in vo:
            a = float(ln.get("start_s") or 0.0)
            if not any(float(u["start_s"]) - EPS <= a < float(u["end_s"]) for u in timed):
                out.append({"unit": ln.get("id"), "why": f"a narrator line of the {seg} lies in one of its {key}"})
    return out


# --------------------------------------------------------------------------- the cue sheet

def _flutter_merge(closures: list[dict]) -> list[dict]:
    """Closures merged where they overlap, lie under HOLD_CLOSED_GAP_S apart, or leave an open stretch under
    MIN_OPEN_S once its two doors are taken (no flutter)."""
    out: list[dict] = []
    for c in sorted(closures, key=lambda c: (c["from_s"], c["to_s"])):
        if out:
            gap = c["from_s"] - out[-1]["to_s"]
            if gap < HOLD_CLOSED_GAP_S - EPS or gap - 2 * DOOR_S < MIN_OPEN_S - EPS:
                out[-1]["to_s"] = max(out[-1]["to_s"], c["to_s"])
                out[-1]["reasons"] = sorted(set(out[-1]["reasons"]) | set(c["reasons"]))
                out[-1]["what"] = out[-1]["what"] + c["what"]
                continue
        out.append(dict(c, reasons=list(c["reasons"]), what=list(c["what"])))
    return out


def _programme(play: dict, durations: dict | None) -> tuple[list[dict], list[tuple[float, float, str]]]:
    """Every voice line of the programme (timed) and every clip with its own sound up: a quote or a clip of another
    part that reaches into a span closes it too."""
    lines, snd = [], []
    for p in play.get("parts") or []:
        if not isinstance(p, dict):
            continue
        for ln in p.get("lines") or []:
            a, b = line_time(ln, durations)
            lines.append({"id": ln.get("id"), "kind": ln.get("kind"), "from_s": a, "to_s": b, "part": p.get("id"),
                          "violence": ln.get("violence") is True})
        snd += own_sound(p)
    return lines, snd


def _span(cue: dict, p: dict, seg: str, durations: dict | None, lib: dict, programme=None) -> dict:
    """One bed span's cue sheet, before the programme's clock (exits and no replay) is applied."""
    t = part_span(p) or (0.0, 0.0)
    t0, t1 = t
    bed = cue.get("bed")
    ending_i = cue.get("ending", 1)
    sp = {"cue": cue.get("id"), "part": p.get("id"), "segment": seg, "bed": bed, "ending_index": ending_i,
          "t0": t0, "t1": t1, "units": [], "closures": [], "stretches": [], "lines": [], "narrator": [],
          "dropped": None}
    all_lines, all_snd = programme if programme is not None else _programme({"parts": [p]}, durations)
    lines = [x for x in all_lines if _overlap(x["from_s"], x["to_s"], t0, t1) > EPS]
    sp["lines"] = lines
    narr = [x for x in lines if x["kind"] == "vo"]
    sp["narrator"] = [(x["from_s"], x["to_s"]) for x in narr]
    closures = []
    # line level: every quote and every line declared violence; every clip with its own sound up
    for x in lines:
        if x["kind"] in ("read", "sot"):
            closures.append({"from_s": x["from_s"] - QUOTE_LEAD_S, "to_s": x["to_s"] + QUOTE_TAIL_S,
                             "reasons": ["quote"], "what": [x["id"]]})
        elif x["violence"]:
            closures.append({"from_s": x["from_s"] - QUOTE_LEAD_S, "to_s": x["to_s"] + QUOTE_TAIL_S,
                             "reasons": ["account of violence"], "what": [x["id"]]})
    snd = [x for x in all_snd if _overlap(x[0], x[1], t0, t1) > EPS]
    for a, b, sid in snd:
        closures.append({"from_s": a, "to_s": b, "reasons": ["archival sound"], "what": [sid]})
    # unit level: the tease's beats and the run's briefs, cut to cut
    key = UNIT_KEYS.get(seg)
    if key:
        for u in p.get(key) or []:
            if not (isinstance(u, dict) and _num(u.get("start_s")) and _num(u.get("end_s"))):
                continue
            a, b = float(u["start_s"]), float(u["end_s"])
            why = []
            if u.get("violence") is True:
                why.append("account of violence")
            if any(_overlap(a, b, x0, x1) > EPS for x0, x1, _ in snd):
                why.append("archival sound")
            if seg == "tease" and any(x["kind"] in ("read", "sot") and _overlap(a, b, x["from_s"], x["to_s"]) > EPS
                                      for x in lines):
                why.append("a bite")
            vo_s = sum(_overlap(a, b, x0, x1) for x0, x1 in sp["narrator"])
            sp["units"].append({"id": u.get("id"), "from_s": a, "to_s": b, "closed": bool(why), "reasons": why,
                                "narrator_s": round(vo_s, 3)})
            if why:
                own = [x for x in lines if a - EPS <= x["from_s"] < b]
                first = min((x["from_s"] for x in own), default=None)
                lead = a if first is None else min(a, first - QUOTE_LEAD_S)
                # a line of the closed unit that runs past its cut keeps the bed out until 0.5 s after its last word
                tail = max([b] + [x["to_s"] + QUOTE_TAIL_S for x in own])
                closures.append({"from_s": lead, "to_s": tail, "reasons": why, "what": [u.get("id")]})
    else:
        sp["units"].append({"id": p.get("id"), "from_s": t0, "to_s": t1, "closed": p.get("violence") is True,
                            "reasons": ["account of violence"] if p.get("violence") is True else [],
                            "narrator_s": round(sum(b - a for a, b in sp["narrator"]), 3)})
    sp["closures"] = _flutter_merge(closures)
    if sp["units"] and not key and sp["units"][0]["closed"]:
        sp["dropped"] = "the package is an account of violence: voice over room tone"
        return sp
    if not narr:
        sp["dropped"] = "no narrator line in the part"
        return sp
    if seg == "briefs":
        total = sum(u["narrator_s"] for u in sp["units"])
        opened = sum(u["narrator_s"] for u in sp["units"] if not u["closed"])
        sp["open_share"] = round(opened / total, 4) if total > 0 else 0.0
        if total <= 0 or opened / total < OPEN_SHARE_MIN - EPS:
            sp["dropped"] = (f"the open briefs hold {sp['open_share']:.0%} of the run's narrator time, under half: the "
                             "run has no bed")
            return sp
    # the open range: the tease from its first frame (after the clock's sting); everything else from a door in that
    # ends on the first narrator word
    first = min(a for a, _ in sp["narrator"])
    open_from = t0 if seg == "tease" else max(t0, first - DOOR_S)
    if seg == "briefs":                                # the run's door in never starts over its bumper (the sting)
        bump = [float(x.get("start_s") or 0.0) + _shot_dur(x) for x in p.get("shots") or []
                if x.get("kind") == "graphic" and x.get("subtype") == "bumper"]
        if bump:
            open_from = max(open_from, min(bump))
    close_at = t1
    stretches, cur = [], open_from
    for c in sp["closures"]:
        if c["to_s"] <= cur + EPS:
            continue
        if c["from_s"] > cur + EPS:
            stretches.append({"from_s": cur, "to_s": min(c["from_s"], close_at), "door_out": True})
        cur = max(cur, c["to_s"])
        if cur >= close_at - EPS:
            break
    if cur < close_at - EPS:
        stretches.append({"from_s": cur, "to_s": close_at, "door_out": False})
    # an open stretch too short for its doors and the floor stays closed (the first one included)
    kept = [s for s in stretches if (s["to_s"] - s["from_s"]) - (2 * DOOR_S if s["door_out"] else DOOR_S)
            >= MIN_OPEN_S - EPS or not s["door_out"]]
    for s in kept:
        words = [b for a, b in sp["narrator"] if s["from_s"] - EPS <= a < s["to_s"]]
        s["last_word_s"] = max(words) if words else None
        s["niente_by_s"] = s["to_s"] if not words else min(s["to_s"], max(words) + NIENTE_AFTER_LAST_WORD_S)
    sp["stretches"] = kept
    sp["open_from_s"] = open_from
    # the ending, and whether it fits (never paused: a stretch at least its time to -60 dBFS plus one door)
    beds = lib.get("beds") or {}
    endings = (beds.get(bed) or {}).get("endings") or []
    if not (isinstance(ending_i, int) and not isinstance(ending_i, bool) and 1 <= ending_i <= len(endings)):
        sp["dropped"] = f"the bed {bed!r} has no ending {ending_i!r}"
        sp["ending_problem"] = True
        return sp
    end = endings[ending_i - 1]
    sp["ending"], sp["ending_niente_s"] = end["cue"], end["niente_s"]
    sp["ending_ring_s"], sp["ending_ring_from"] = end.get("ring_s"), end.get("ring_from")
    if end["niente_s"] is None:
        sp["dropped"] = f"the take record holds no time to -60 dBFS for {end['cue']}"
        sp["ending_problem"] = True
        return sp
    need_s = end["niente_s"] + DOOR_S
    sp["fit_needs_s"] = round(need_s, 3)
    pin = cue.get("ending_at_s")
    if pin is not None:
        # the writer's pin of where the ending starts: held to the fit rule (never paused, a door before it, -60 dBFS
        # by its stretch's deadline); a pin that breaks it is refused (news-bed-ending-fit), never moved
        sp["pinned_ending_at_s"] = pin
        host = next((i for i, s in enumerate(kept) if _num(pin) and s["from_s"] - EPS <= float(pin) < s["to_s"]), None)
        why = None
        if host is None:
            why = f"ending_at_s {pin!r} is in no open stretch"
        else:
            s = kept[host]
            if float(pin) < s["from_s"] + DOOR_S - EPS:
                why = f"the ending starts {float(pin) - s['from_s']:.2f} s into its stretch, inside the door in"
            elif float(pin) + end["niente_s"] > s["niente_by_s"] + EPS:
                why = (f"the ending would reach -60 dBFS at {float(pin) + end['niente_s']:.2f} s, after its stretch's "
                       f"deadline {s['niente_by_s']:.2f} s: it would be paused or outlast the words")
        if why:
            sp["pin_problem"] = why
        else:
            sp["stretches"] = kept[: host + 1]
            last = sp["stretches"][-1]
            last["door_out"], last["ends_bed"] = False, True
            last["niente_by_s"] = float(pin) + end["niente_s"]
            sp["ending_stretch"] = host
            sp["niente_by_s"] = last["niente_by_s"]
            sp["ending_at_s"] = float(pin)
            sp["need_s"] = round(sum(max(0.0, min(s["to_s"], sp["ending_at_s"]) - s["from_s"])
                                     for s in sp["stretches"]), 4)
            return sp
    k = next((i for i in range(len(kept) - 1, -1, -1)
              if kept[i]["niente_by_s"] - kept[i]["from_s"] >= need_s - EPS and kept[i]["last_word_s"] is not None),
             None)
    if k is None:
        longest = max((s["niente_by_s"] - s["from_s"] for s in kept), default=0.0)
        sp["dropped"] = (f"no open stretch fits {end['cue']} ({need_s:.2f} s: its {end['niente_s']:.2f} s to -60 dBFS "
                         f"and one door; the longest holds {longest:.2f} s): the span has no bed")
        return sp
    sp["stretches"] = kept[: k + 1]
    last = sp["stretches"][-1]
    last["door_out"] = False                           # the ending's own diminuendo closes it, never a door
    last["ends_bed"] = True
    sp["ending_stretch"] = k
    sp["niente_by_s"] = last["niente_by_s"]
    sp["ending_at_s"] = last["niente_by_s"] - end["niente_s"]
    sp["need_s"] = round(sum(max(0.0, min(s["to_s"], sp["ending_at_s"]) - s["from_s"]) for s in sp["stretches"]), 4)
    return sp


def sheet(play: dict, durations: dict | None = None, lib: dict | None = None, segments: list | None = None) -> dict:
    """The programme's news-bed cue sheet: every span (section 6, step 5: bed, body_from_s, exit_s, ending, the
    gate's open stretches, the doors, the closures with their reasons), in programme order, with the clock carried
    from one span of a bed to the next (no replay). ``segments`` is the checked order (schema.segments); the
    problems are the cues the engine cannot place."""
    from studio.news import schema as SC
    lib = lib if lib is not None else library()
    segs = segments if segments is not None else SC.segments(play)
    spans, problems = [], []
    prog = _programme(play, durations)
    for p, seg in zip(play.get("parts") or [], segs):
        if not isinstance(p, dict):
            continue
        cues = [c for c in p.get("cues") or [] if is_bed_cue(c)]
        for c in cues:
            if seg not in BED_SEGMENTS:
                problems.append({"unit": c.get("id"), "why": f"a news bed plays only in {list(BED_SEGMENTS)}, not in "
                                 f"{seg or 'an untrusted part'}"})
                continue
            if c.get("bed") not in (lib.get("beds") or {}):
                problems.append({"unit": c.get("id"), "why": f"bed {c.get('bed')!r} is not in the library "
                                 f"{sorted(lib.get('beds') or {})}"})
                continue
            if len(cues) > 1:
                problems.append({"unit": c.get("id"), "why": f"one bed span per part ({p.get('id')} has {len(cues)})"})
                continue
            spans.append(_span(c, p, seg, durations, lib, prog))
    for x in play.get("music") or []:
        if is_bed_cue(x):
            problems.append({"unit": x.get("id"), "why": "a news bed is a cue of its part, never a top-level music cue"})
    # the programme clock: a bed's second span continues from the exit its first took, and takes the other ending
    unused: dict[str, float] = {}
    for sp in spans:
        if sp["dropped"]:
            continue
        exits = (lib["beds"][sp["bed"]] or {}).get("exits_s") or []
        u = unused.get(sp["bed"], 0.0)
        E = next((e for e in exits if e - XFADE_S - sp["need_s"] >= u - EPS), None)
        sp["unused_from_s"] = u
        if E is None:
            sp["dropped"] = (f"the {sp['bed']} bed's unused body (from {u:g} s) is shorter than the span needs "
                             f"({sp['need_s'] + XFADE_S:.2f} s before an exit)")
            continue
        sp["exit_s"] = E
        sp["body_from_s"] = round(E - XFADE_S - sp["need_s"], 4)
        unused[sp["bed"]] = E
    return {"spans": spans, "problems": problems, "library": lib.get("path")}


# --------------------------------------------------------------------------- the curves and the placed bed

def ramp(n: int, up: bool) -> np.ndarray:
    r = 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / max(n, 1))
    return r if up else 1 - r


def _rc(x: np.ndarray) -> np.ndarray:
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0.0, 1.0))


def window(sp: dict, rate: int = RATE) -> tuple[int, int]:
    """The span's samples on the programme clock: [its part's first frame, its last)."""
    return int(round(sp["t0"] * rate)), max(int(round(sp["t0"] * rate)), int(round(sp["t1"] * rate)))


def gate_curve(sp: dict, rate: int = RATE) -> np.ndarray:
    """The gate over the span's window: 1 where the bed may sound, a raised-cosine door in at the start of every
    open stretch and a door out at the end of every stretch a closure follows; the ending's stretch has no door out
    (the ending is never paused, and reaches -60 dBFS by the stretch's end)."""
    i0, i1 = window(sp, rate)
    m = i1 - i0
    g = np.zeros(m, np.float64)
    d = int(round(DOOR_S * rate))
    for s in sp.get("stretches") or []:
        a = max(0, int(round(s["from_s"] * rate)) - i0)
        end = min(s["to_s"], sp["niente_by_s"]) if s.get("ends_bed") and sp.get("niente_by_s") is not None else s["to_s"]
        b = min(m, int(round(end * rate)) - i0)
        if b <= a:
            continue
        g[a:b] = 1.0
        k = min(d, b - a)
        g[a:a + k] = np.minimum(g[a:a + k], ramp(d, True)[:k])
        if s.get("door_out"):
            g[b - k:b] = np.minimum(g[b - k:b], ramp(d, False)[d - k:])
    return g


def duck_curve(sp: dict, voice: list[tuple[float, float]] | None = None, rate: int = RATE) -> np.ndarray:
    """The bed's gain (linear) over the span's window: 0 dB is the gap level. -DUCK_DB under any voice (the
    narrator, a reader, a bite), held through a gap under DUCK_HOLD_S, rising over LIFT_S in a longer gap and back
    over DUCK_LEAD_S before the next word. Before the first word: the gap level. After the last word (W2 fix (a)):
    released to the gap level over LIFT_S, never above it."""
    i0, i1 = window(sp, rate)
    t = (i0 + np.arange(i1 - i0)) / rate
    ls = _union(voice if voice is not None else [(x["from_s"], x["to_s"]) for x in sp.get("lines") or []])
    gdb = np.zeros(len(t))
    for a, b in ls:
        gdb[(t >= a) & (t < b)] = -DUCK_DB
    for (a0, b0), (a1, b1) in zip(ls, ls[1:]):
        sel = (t >= b0) & (t < a1)
        if a1 - b0 < DUCK_HOLD_S:
            gdb[sel] = -DUCK_DB
            continue
        k = np.minimum(_rc((t[sel] - b0) / LIFT_S), _rc((a1 - t[sel]) / DUCK_LEAD_S))
        gdb[sel] = -DUCK_DB * (1 - k)
    if ls:
        a, b = ls[0][0], ls[-1][1]
        gdb[t < a - DUCK_LEAD_S] = 0.0
        sel = (t >= a - DUCK_LEAD_S) & (t < a)
        gdb[sel] = -DUCK_DB * _rc((t[sel] - (a - DUCK_LEAD_S)) / DUCK_LEAD_S)
        sel = t >= b
        gdb[sel] = -DUCK_DB * (1 - _rc((t[sel] - b) / LIFT_S))         # W2 (a): released to the gap level, no higher
    return 10 ** (np.minimum(gdb, 0.0) / 20)


def render_span(sp: dict, body: np.ndarray, ending: np.ndarray, voice: list[tuple[float, float]] | None = None,
                rate: int = RATE) -> tuple[int, np.ndarray, dict]:
    """The placed bed (mono, at the delivered level) over the span's window: the body on the paused clock from
    ``body_from_s``, the ending joined (equal power over XFADE_S) where it must start, gated and ducked. Returns the
    window's first sample, the samples, and the placement as rendered."""
    i0, i1 = window(sp, rate)
    m = i1 - i0
    if sp.get("dropped") or m <= 0:
        return i0, np.zeros(max(m, 0), np.float32), {"dropped": sp.get("dropped")}
    g = gate_curve(sp, rate)
    open_ = g > 0
    i_end = min(m, max(0, int(round(sp["ending_at_s"] * rate)) - i0))
    need = float(np.count_nonzero(open_[:i_end])) / rate
    E = float(sp["exit_s"])
    c0 = E - XFADE_S - need
    clock = c0 + np.cumsum(open_) / rate
    idx = np.clip((clock * rate).astype(np.int64), 0, len(body) - 1)
    y = np.zeros(m, np.float64)
    y[:i_end] = body[idx[:i_end]] * open_[:i_end]
    x = int(round(XFADE_S * rate))
    r = np.arange(x) / x
    seg = min(x, m - i_end)
    j = int(round((E - XFADE_S) * rate))
    tail = np.zeros(seg)
    got = body[j:j + seg]
    tail[:len(got)] = got
    y[i_end:i_end + seg] = tail * np.cos(0.5 * np.pi * r[:seg])
    n_e = min(len(ending), m - i_end)
    e = np.asarray(ending[:n_e], np.float64).copy()
    e[:seg] *= np.sin(0.5 * np.pi * r[:seg])
    y[i_end:i_end + n_e] += e
    y *= g * duck_curve(sp, voice, rate)
    return i0, y.astype(np.float32), {"exit_s": E, "body_from_s": round(c0, 4), "body_seconds_used": round(need + XFADE_S, 3),
                                      "ending_at_s": round(sp["ending_at_s"], 3), "niente_by_s": round(sp["niente_by_s"], 3)}


# --------------------------------------------------------------------------- measured on the bed as placed

def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    d = np.diff(np.concatenate(([0], np.asarray(mask, np.int8), [0])))
    return list(zip(np.flatnonzero(d == 1).tolist(), np.flatnonzero(d == -1).tolist()))


def _kpow(y: np.ndarray) -> np.ndarray:
    from studio.engine import score as SCORE
    k = SCORE.k_weight(np.asarray(y, np.float32)).astype(np.float64)
    return k * k


def window_lufs(p: np.ndarray, win_s: float, hop_s: float, rate: int = RATE) -> tuple[np.ndarray, np.ndarray]:
    w, h = int(win_s * rate), int(hop_s * rate)
    if len(p) < w:
        return np.zeros(0), np.zeros(0)
    c = np.concatenate(([0.0], np.cumsum(p)))
    starts = np.arange(0, len(p) - w + 1, h)
    v = (c[starts + w] - c[starts]) / w
    return starts / rate, -0.691 + 10 * np.log10(np.maximum(v, 1e-30))


def env_dbfs(y: np.ndarray, win_s: float = 0.05, rate: int = RATE) -> tuple[np.ndarray, np.ndarray]:
    w = int(win_s * rate)
    n = len(y) // w
    e = np.sqrt(np.mean(np.asarray(y[: n * w], np.float64).reshape(n, w) ** 2, axis=1)) if n else np.zeros(0)
    return (np.arange(n) + 0.5) * win_s, 20 * np.log10(np.maximum(e, 1e-12))


def ring_out(y: np.ndarray, rate: int = RATE) -> dict:
    """A60 (6), as audit.py measures it: from within 6 dB of the closing level (the loudest 50 ms of the 3 s before
    -60 dBFS) to -60 dBFS."""
    t, e = env_dbfs(y, rate=rate)
    over = np.flatnonzero(e > NIENTE_DBFS)
    if not len(over):
        return {"judged": False}
    i60 = int(over[-1]) + 1
    t60 = float(t[min(i60, len(t) - 1)])
    a = max(0, i60 - int(3.0 / 0.05))
    close = float(e[a:i60].max())
    last = a + int(np.flatnonzero(e[a:i60] >= close - 6.0)[-1])
    return {"judged": True, "closing_dbfs": round(close, 1), "t_minus60_s": round(t60, 2),
            "ring_s": round(t60 - float(t[last]), 2), "ok": t60 - float(t[last]) >= RING_MIN_S - EPS}


def measure(sp: dict, y: np.ndarray, voice: list[tuple[float, float]] | None = None, narrator=None,
            rate: int = RATE, own: np.ndarray | None = None) -> list[dict]:
    """The mix's checks of one placed span, on the bed bus over the span's window (``y``, from its first sample):
    news-bed-under-voice, news-bed-gap, news-bed-ending, and digital zero in every closure (by its reason:
    no-music-under-archival, no-music-under-quote, news-bed-violence). ``voice`` is every voice as placed (for the
    gaps), ``narrator`` the narrator's lines as placed (for the level under them); both default to the sheet's."""
    unit = sp.get("cue")
    if sp.get("dropped"):
        return [_check("news-bed-ending", True, unit=unit, evidence={"dropped": sp["dropped"], "bed": None})]
    i0, _ = window(sp, rate)
    t0 = i0 / rate
    y = np.asarray(y, np.float64)
    m = len(y)
    g = gate_curve(sp, rate)[:m]
    duck = duck_curve(sp, voice, rate)[:m]
    narr = _union(narrator if narrator is not None else sp.get("narrator") or [])
    allv = _union(voice if voice is not None else [(x["from_s"], x["to_s"]) for x in sp.get("lines") or []])
    kp = _kpow(y)
    full = g >= 1.0 - 1e-9
    end_i = int(round((sp["ending_at_s"] - t0) * rate))
    out = []
    # under the narrator: 3 s windows inside a line, the gate fully open, before the ending
    w, h = int(3.0 * rate), int(0.5 * rate)
    under = []
    for a, b in narr:
        ia, ib = max(0, int(round((a - t0) * rate))), min(m, end_i, int(round((b - t0) * rate)))
        for s in range(ia, ib - w + 1, h):
            if full[s:s + w].all():
                under.append(-0.691 + 10 * math.log10(max(float(np.mean(kp[s:s + w])), 1e-30)))
    if under:
        med = float(np.median(under))
        share = float(np.mean(np.abs(np.array(under) - UNDER_VOICE_LUFS) <= LEVEL_TOL_DB))
        ok = abs(med - UNDER_VOICE_LUFS) <= LEVEL_TOL_DB and share >= HOLDS_STILL_SHARE - EPS
        ev = {"median_lufs": round(med, 2), "min": round(min(under), 2), "max": round(max(under), 2),
              "windows": len(under), "within_2db_share": round(share, 3), "target": UNDER_VOICE_LUFS,
              "tol_db": LEVEL_TOL_DB, "holds_still_share_min": HOLDS_STILL_SHARE}
    else:
        ok, ev = False, {"windows": 0, "judged": False, "why": "no 3 s of narrator with the gate fully open before the "
                                                           "ending: nothing to judge"}
    out.append(_check("news-bed-under-voice", ok, unit=unit, evidence=ev, severity="block" if under else "warn"))
    # the gaps: the gain never above the gap level; in a gap of DUCK_HOLD_S or more, fully open, the bed lifts toward
    # the gap level and its momentary level stays within LEVEL_TOL_DB over it
    gaps = []
    gap_ok = bool(np.all(duck <= 1.0 + 1e-9))
    for (a0, b0), (a1, b1) in zip(allv, allv[1:]):
        if a1 - b0 < DUCK_HOLD_S:
            continue
        ia, ib = max(0, int(round((b0 - t0) * rate))), min(m, int(round((a1 - t0) * rate)))
        if ib - ia < int(0.4 * rate) or not full[ia:ib].all() or ia >= end_i:
            continue
        _, mom = window_lufs(kp[ia:ib], 0.4, 0.1, rate)
        lift_db = 20 * math.log10(max(float(duck[ia:ib].max()), 1e-12)) + DUCK_DB
        row = {"from_s": round(b0, 3), "gap_s": round(a1 - b0, 3), "momentary_max_lufs": round(float(mom.max()), 1),
               "lift_db": round(lift_db, 2)}
        row["ok"] = row["momentary_max_lufs"] <= GAP_LUFS + LEVEL_TOL_DB and lift_db > GAP_LIFT_MIN_DB
        gap_ok = gap_ok and row["ok"]
        gaps.append(row)
    out.append(_check("news-bed-gap", gap_ok, unit=unit, evidence={
        "gaps": gaps, "gain_max_db": round(20 * math.log10(max(float(duck.max()), 1e-12)), 3), "gap_lufs": GAP_LUFS,
        "why": "the duck rises toward the gap level in a gap of 1.2 s or more and is never lifted above it"}))
    # the doors, on the gate as rendered: every open run rises over DOOR_S, falls over DOOR_S unless it is the bed's
    # last (the ending's own diminuendo), holds fully open for MIN_OPEN_S, and closed runs are HOLD_CLOSED_GAP_S apart
    tol = 2.0 / rate
    runs = _runs(g > 0)
    door_probs = []
    for k, (a, b) in enumerate(runs):
        full_i = np.flatnonzero(g[a:b] >= 1.0 - 1e-9)
        at = round(t0 + a / rate, 3)
        if not len(full_i):
            door_probs.append({"at_s": at, "why": "the gate never opens fully"})
            continue
        last = k == len(runs) - 1
        rise, fall = full_i[0] / rate, (b - a - 1 - full_i[-1]) / rate
        held = (full_i[-1] - full_i[0] + 1) / rate
        if rise < DOOR_S - tol:
            door_probs.append({"at_s": at, "door_in_s": round(rise, 3)})
        if not last and fall < DOOR_S - tol:
            door_probs.append({"at_s": at, "door_out_s": round(fall, 3)})
        if not last and held < MIN_OPEN_S - tol:
            door_probs.append({"at_s": at, "open_s": round(held, 3), "why": "flutter: open under the floor"})
    for (a0, b0), (a1, b1) in zip(runs, runs[1:]):
        if (a1 - b0) / rate < HOLD_CLOSED_GAP_S - tol:
            door_probs.append({"at_s": round(t0 + b0 / rate, 3), "closed_s": round((a1 - b0) / rate, 3),
                               "why": "flutter: closed for under the hold"})
    out.append(_check("news-bed-doors", not door_probs, unit=unit, evidence={
        "door_s": DOOR_S, "min_open_s": MIN_OPEN_S, "hold_closed_s": HOLD_CLOSED_GAP_S, "open_runs": len(runs),
        "problems": door_probs}))
    # the ending: -60 dBFS by its deadline, on the bus as placed; and a performed ring-out, measured on the ending
    # itself from its own unducked closing level (founder ruling 2026-12-11: the duck is a level change, not part of the
    # ending's decay; NEWS-BED.md W2 fix (b)), read from the library's take record
    _, e = env_dbfs(y, rate=rate)
    over = np.flatnonzero(e > NIENTE_DBFS)
    t_n = t0 + (float(over[-1] + 1) * 0.05 if len(over) else 0.0)
    reached = not len(over) or int(over[-1]) < len(e) - 1     # the window's last 50 ms are under -60 dBFS
    ring_s = sp.get("ending_ring_s")
    ro = {"judged": ring_s is not None, "ring_s": ring_s, "measured_on": "the ending unducked (take record "
          f"{sp.get('ending_ring_from') or 'ring_out'})", "ok": ring_s is not None and ring_s >= RING_MIN_S - EPS,
          "placed_bus": ring_out(y[max(0, end_i):], rate)}
    ok = reached and t_n <= sp["niente_by_s"] + NIENTE_TOL_S and ro["ok"]
    out.append(_check("news-bed-ending", ok, unit=unit, evidence={
        "niente_s": round(t_n, 3), "reached_in_window": reached, "niente_by_s": round(sp["niente_by_s"], 3), "ring_out": ro,
        "ending": sp.get("ending"), "exit_s": sp.get("exit_s")}))
    # digital zero wherever the gate is shut: in every closure and after the bed's last stretch
    rule_of = {"archival sound": "no-music-under-archival", "quote": "no-music-under-quote", "a bite": "no-music-under-quote",
               "account of violence": "news-bed-violence"}
    found: dict[str, list] = {}
    for c in sp.get("closures") or []:
        ia, ib = max(0, int(round((c["from_s"] - t0) * rate))), min(m, int(round((c["to_s"] - t0) * rate)))
        if ib <= ia:
            continue
        pk = float(np.max(np.abs(y[ia:ib])))
        for r in c["reasons"]:
            found.setdefault(rule_of[r], []).append({"from_s": round(c["from_s"], 3), "to_s": round(c["to_s"], 3),
                                                     "what": c["what"], "digital_zero": pk == 0.0,
                                                     "peak_dbfs": None if pk == 0 else round(20 * math.log10(pk), 1)})
    if own is not None:
        # every sample where a clip's own sound (nat or sot, its A36 edges included) is placed: the bed is digital zero
        both = (np.asarray(own[:m]) != 0) & (y[: len(own)] != 0)
        for a, b in _runs(both):
            found.setdefault("no-music-under-archival", []).append({
                "from_s": round(t0 + a / rate, 3), "to_s": round(t0 + b / rate, 3), "what": ["clips+sot bus"],
                "digital_zero": False, "peak_dbfs": round(20 * math.log10(float(np.max(np.abs(y[a:b])))), 1)})
    for rule in ("no-music-under-archival", "no-music-under-quote", "news-bed-violence"):
        rows = found.get(rule, [])
        out.append(_check(rule, all(r["digital_zero"] for r in rows), unit=unit,
                          evidence={"closures": rows, "measured": "the bed bus as placed"}))
    return out


# --------------------------------------------------------------------------- the plan's checks

def checks(play: dict, durations: dict | None = None, lib: dict | None = None, segments: list | None = None,
           music: list | None = None) -> list[dict]:
    """The news bed's plan checks for a v2 screenplay (NEWS-BED.md section 9), from the cue sheet: every rule in
    RULES returns at least one check. ``music`` is every other music cue with its times (lints.music_cues)."""
    from studio.news import schema as SC
    segs = segments if segments is not None else SC.segments(play)
    lib = lib if lib is not None else library()
    sh = sheet(play, durations, lib, segs)
    spans = sh["spans"]
    parts = [p for p in play.get("parts") or [] if isinstance(p, dict)]
    by_seg: dict[str, list] = {}
    for p, s in zip(parts, segs):
        by_seg.setdefault(s, []).append(p)
    out = []
    # news-bed-violence: every story says whether it is an account of violence; no bed sounds over one
    vp = violence_problems(play, segs)
    out += [_check("news-bed-violence", False, unit=x["unit"], evidence={
        "why": x["why"], "fix": "the writer states violence: true or false; the engine never guesses"}) for x in vp]
    for sp in spans:
        bad = []
        for u in sp["units"]:
            if "account of violence" in u["reasons"] and sounds(sp, u["from_s"], u["to_s"]):
                bad.append(u["id"])
        for x in sp["lines"]:
            if x["violence"] and sounds(sp, x["from_s"], x["to_s"]):
                bad.append(x["id"])
        if bad:
            out.append(_check("news-bed-violence", False, unit=sp["cue"], evidence={"sounds_over": bad}))
    if not any(not c["ok"] for c in out if c["rule"] == "news-bed-violence"):
        out.append(_check("news-bed-violence", True, evidence={"spans": len(spans)}))
    # news-bed-only: under the news the one music is the news bed (the retired no-music-under-news, for every other cue)
    found = []
    for c in sh["problems"]:
        found.append(_check("news-bed-only", False, unit=c["unit"], evidence={"why": c["why"]}))
    for c in music or []:
        for p, s in zip(parts, segs):
            if s is not None and s not in BED_SEGMENTS:
                continue
            ps = part_span(p)
            if ps and _overlap(ps[0], ps[1], float(c["start_s"]), float(c["end_s"])) > EPS:
                found.append(_check("news-bed-only", False, unit=c.get("id"), evidence={
                    "part": p.get("id"), "trusted_segment": s,
                    "why": "under the news the only music is the news bed (role news_bed); any other cue stays out"}))
    out += found or [_check("news-bed-only", True, evidence={"music_cues": len(music or [])})]
    # no-music-under-archival (plan): no bed stretch and no other music over a clip with its own sound up
    arch = []
    for p, s in zip(parts, segs):
        if s is not None and s not in BED_SEGMENTS:
            continue
        for a, b, sid in own_sound(p):
            for sp in spans:
                if sounds(sp, a, b):
                    arch.append(_check("no-music-under-archival", False, unit=sid, evidence={"bed": sp["cue"]}))
            for c in music or []:
                ov = _overlap(a, b, float(c["start_s"]), float(c["end_s"]))
                if ov > EPS:
                    arch.append(_check("no-music-under-archival", False, unit=sid, evidence={
                        "cue": c.get("id"), "overlap_s": round(ov, 3)}))
    out += arch or [_check("no-music-under-archival", True, evidence={"spans": len(spans)})]
    # news-bed-ending-fit: the ending lands in a stretch that holds it whole; a span where none fits has no bed
    for sp in spans:
        if sp.get("pin_problem"):
            out.append(_check("news-bed-ending-fit", False, unit=sp["cue"], evidence={
                "ending_at_s": sp.get("pinned_ending_at_s"), "why": sp["pin_problem"],
                "fix": "move ending_at_s into an open stretch that holds the ending whole, or drop the pin and let the "
                       "engine place it"}))
        elif sp.get("ending_problem"):
            out.append(_check("news-bed-ending-fit", False, unit=sp["cue"], evidence={
                "why": sp["dropped"], "fix": "an ending the bed has (1 or 2; the open has 1), with its take's measured "
                                            "time to -60 dBFS"}))
        elif sp["dropped"] and sp["dropped"].startswith("no open stretch fits"):
            out.append(_check("news-bed-ending-fit", False, unit=sp["cue"], severity="warn", evidence={
                "dropped": sp["dropped"], "fit_needs_s": sp.get("fit_needs_s")}))
        elif not sp["dropped"]:
            s = sp["stretches"][-1]
            room = sp["niente_by_s"] - s["from_s"]
            inside = any(c["from_s"] < sp["niente_by_s"] - EPS and c["to_s"] > sp["ending_at_s"] + EPS
                         for c in sp["closures"])
            ok = room >= sp["fit_needs_s"] - EPS and not inside and sp["ending_at_s"] >= s["from_s"] + DOOR_S - EPS
            out.append(_check("news-bed-ending-fit", ok, unit=sp["cue"], evidence={
                "ending": sp["ending"], "stretch": [round(s["from_s"], 3), round(s["to_s"], 3)],
                "room_s": round(room, 3), "needs_s": sp["fit_needs_s"], "ending_at_s": round(sp["ending_at_s"], 3),
                "niente_by_s": round(sp["niente_by_s"], 3), "paused": inside,
                "last_stretch": sp["ending_stretch"] == len(sp["stretches"]) - 1}))
    if not any(c["rule"] == "news-bed-ending-fit" for c in out):
        out.append(_check("news-bed-ending-fit", True, evidence={"spans": 0}))
    # news-bed-no-replay: a bed's spans take its endings once each, its clock forward; adjacent spans alternate
    rows: dict[str, list] = {}
    for sp in spans:
        if sp.get("bed") in BEDS:
            rows.setdefault(sp["bed"], []).append(sp)
    rep = []
    for bed, ss in rows.items():
        endings = [s["ending_index"] for s in ss if not s["dropped"]]      # a span with no bed takes no ending
        if len(set(endings)) != len(endings):
            rep.append(_check("news-bed-no-replay", False, unit=bed, evidence={
                "spans": [s["cue"] for s in ss], "endings": endings,
                "why": "a bed used twice in a programme takes the other ending the second time"}))
        for a, b in zip(ss, ss[1:]):
            if a.get("exit_s") is not None and b.get("body_from_s") is not None and b["body_from_s"] < a["exit_s"] - EPS:
                rep.append(_check("news-bed-no-replay", False, unit=b["cue"], evidence={
                    "body_from_s": b["body_from_s"], "previous_exit_s": a["exit_s"]}))
        for s in ss:
            if s["dropped"] and s["dropped"].startswith(f"the {bed} bed's unused body"):
                rep.append(_check("news-bed-no-replay", False, unit=s["cue"], evidence={
                    "why": s["dropped"], "fix": "take the other bed for this span"}))
    seq = [sp for sp in spans if sp["segment"] in ("lead", "package")]
    for a, b in zip(seq, seq[1:]):
        if a["bed"] == b["bed"]:
            rep.append(_check("news-bed-no-replay", False, unit=b["cue"], severity="warn", evidence={
                "why": "adjacent packages alternate beds, so a story change is heard as a change of home",
                "beds": [a["bed"], b["bed"]]}))
    out += rep or [_check("news-bed-no-replay", True, evidence={"beds": {k: len(v) for k, v in rows.items()}})]
    # news-bed-tease and news-bed-briefs
    out += _segment_checks("tease", spans, by_seg, parts, segs, play)
    out += _segment_checks("briefs", spans, by_seg, parts, segs, play)
    return out


def _placed(spans):
    return [sp for sp in spans if not sp["dropped"]]


def sounds(sp: dict, a: float, b: float) -> bool:
    """Whether the span's bed can sound anywhere in [a, b] (an open stretch, up to its ending's -60 dBFS)."""
    if sp["dropped"]:
        return False
    for s in sp["stretches"]:
        end = sp["niente_by_s"] if s.get("ends_bed") else s["to_s"]
        if _overlap(a, b, s["from_s"], end) > EPS:
            return True
    return False


def _segment_checks(seg: str, spans, by_seg, parts, segs, play) -> list[dict]:
    rule = f"news-bed-{seg}"
    mine = [sp for sp in spans if sp["segment"] == seg]
    out = []
    if not mine:
        return [_check(rule, True, evidence={"bed": None, "why": f"no news bed in the {seg}"})]
    after = None                                 # the next part's first frame: the title's, or the Echo bumper's
    nxt = {"tease": "title", "briefs": "echo"}[seg]
    for p in by_seg.get(nxt) or []:
        ps = part_span(p)
        after = ps[0] if ps else None
        break
    sting_end = None
    for p in by_seg.get("clock") or []:
        ps = part_span(p)
        sting_end = ps[1] if ps else None
    theme = [c for p in parts for c in p.get("cues") or [] if c.get("role") == "main_title"
             and _num(c.get("start_s")) and _num(c.get("end_s"))]
    for sp in mine:
        probs = []
        if seg == "tease" and sp["bed"] != TEASE_BED:
            probs.append(f"the tease's bed is {TEASE_BED!r}, not {sp['bed']!r}")
        if not sp["units"]:
            probs.append(f"the {seg} declares its {UNIT_KEYS[seg]}")
        if sp["dropped"]:
            ok = not probs
            out.append(_check(rule, ok, unit=sp["cue"], evidence={"dropped": sp["dropped"], "problems": probs,
                                                                   "units": _units(sp)}))
            continue
        if seg == "tease" and sting_end is not None and sp["stretches"][0]["from_s"] < sting_end - EPS:
            probs.append(f"the bed opens at {sp['stretches'][0]['from_s']:.2f} s, before the clock's sting ends "
                         f"({sting_end:.2f} s)")
        if after is not None and sp["niente_by_s"] > after + EPS:
            probs.append(f"-60 dBFS at {sp['niente_by_s']:.2f} s, after the {nxt}'s first frame ({after:.2f} s)")
        for c in theme:
            if _overlap(sp["t0"], sp["niente_by_s"], float(c["start_s"]), float(c["end_s"])) > EPS:
                probs.append(f"the theme ({c.get('id')}) overlaps the bed")
        for u in sp["units"]:
            if u["closed"] and sounds(sp, u["from_s"], u["to_s"]):
                probs.append(f"{u['id']} is closed ({', '.join(u['reasons'])}) but the bed sounds in it")
        if seg == "briefs":
            ev_share = sp.get("open_share")
        else:
            ev_share = None
        out.append(_check(rule, not probs, unit=sp["cue"], evidence={
            "problems": probs, "units": _units(sp), "open_share": ev_share, "niente_by_s": round(sp["niente_by_s"], 3),
            "next_first_frame_s": after, "stretches": [[round(s["from_s"], 3), round(s["to_s"], 3)] for s in sp["stretches"]]}))
    if seg == "briefs":
        pk = [sp for sp in spans if sp["segment"] == "package"]
        if pk and mine and mine[0]["bed"] == pk[-1]["bed"]:
            out.append(_check(rule, False, unit=mine[0]["cue"], severity="warn", evidence={
                "why": "the run takes the bed the last package did not use, continuing its clock (NEWS-BED.md 2)",
                "run_bed": mine[0]["bed"], "last_package_bed": pk[-1]["bed"]}))
    return out


def _units(sp: dict) -> list[dict]:
    return [{"id": u["id"], "closed": u["closed"], "reasons": u["reasons"]} for u in sp["units"]]
