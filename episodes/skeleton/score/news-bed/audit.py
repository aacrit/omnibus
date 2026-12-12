"""void omnibus: the news bed library's self-audit (music director, 2026-12-11). Measures; never listens.

    python episodes/skeleton/score/news-bed/audit.py [--voice <dir of narration WAVs>] [--demo]

Reads news-bed.take.json and the WAVs it names (C:/omnibus-media/score/news-bed). Writes the measurements into
news-bed.take.json's `audit` (and prints them). With --demo, also writes two listening aids beside the audio
(demo/package-demo*.wav, demo/tease-demo*.wav: a probe narration, the bed placed by the reference placement below,
the house room tone at -72 dBFS); they are not deliverables and nothing points at them.

What is measured, per the house standard and the founder's ruling of 2026-12-10:
1. levels: each file's programme loudness three ways (played, mid, sum; build.py's `loudness`), BS.1770 true peak (4x
   oversampled), and the body's short-term (3 s) steadiness: the share of windows within +-2 dB of its median.
2. bands (omnibus engine band_shares on the shaped mid): the voice's low-mids (150 to 400 Hz) at most 10%, the treble
   (over 5 kHz) at most 2% of the energy over 100 Hz.
3. stereo (studio/engine/hall.py check, A58 (3)): correlation at least 0 over the take and every section, mono fold-down
   loss at most 3 dB per section, every rest at or under -72 dBFS; each player's azimuth, ILD and ITD.
4. repetition (omnibus engine score-repetition): each cue's strongest back-to-back recurrence (a tiled loop fails) and
   the cross-cue matrix (a near-duplicate fails).
5. joins: every exit of every body joined to every ending of its bed (an equal-power crossfade over the 2.0 s before
   the exit): the momentary level across the join against the 3 s before it, and the hall ringing out (from within
   6 dB of the closing level to -60 dBFS in at least 1.5 s).
6. the arc: per section of each body, its loudness, spectral centroid and highest written note.
7. a placed package (the reference placement, below) with a probe narration: the bed under voice (target -39 LUFS
   short-term +-2), in the voice's gaps (the lift toward -32), under every quote (must be digital zero: room tone
   only), the doors (at least 1.5 s), the phone check (the voice's band at least 15 dB over the bed's on a simulated
   small speaker, every 1 s window), the written ending's ring-out, and the stereo check on the placed bed.

The reference placement (NEWS-BED.md, "Placing a bed"): the bed keeps the narrator's time. Its clock runs only while
its gate is open, so the music pauses under a quote and resumes where it left off. Gate: closed from 0.25 s before a
quote's first word to 0.5 s after its last; a door of 1.5 s (raised cosine) out before it and in after it; two
closures under 3.0 s apart, or an open stretch under 4.0 s, stay closed (no flutter). Duck: 7 dB under any voice,
held through a gap under 1.2 s, rising over 1.5 s in a longer gap, back down over 0.25 s before the next word, and
held after the last narrator word, so the written ending is never lifted. The
ending: joined at an exit E of the body (crossfade over the 2.0 s before E), chosen as the first exit at which the
counted-back start of the body is not before the bed's unused clock, so that the ending's last sound reaches -60 dBFS
no later than 2.0 s after the last narrator word.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "2")

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
import yaml
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402  (omnibus engine as B.OSC, the hall as B.H)

OSC, H, ST = B.OSC, B.H, B.H.ST
RATE = B.RATE
G = math.sqrt(0.5)
VOICE_DEFAULT = Path("C:/Users/aacri/document-media-c/black-sunday-narration/lines-tara")
ROOM_TONE = Path("C:/Users/aacri/document-media-c/house-room/roomtone/house-roomtone-706045.wav")
XFADE_S = 2.0
DOOR_S = 1.5
QUOTE_LEAD_S, QUOTE_TAIL_S = 0.25, 0.5
HOLD_CLOSED_GAP_S, MIN_OPEN_S = 3.0, 4.0
DUCK_DB = B.GAP_LUFS - B.UNDER_VOICE_LUFS          # 7 dB
DUCK_HOLD_S, LIFT_S, DUCK_LEAD_S = 1.2, 1.5, 0.25
JOIN_RISE_MAX_LU = 2.0              # a join's momentary level over the 3 s before it, at most (the full audit's limit)
NIENTE_AFTER_LAST_WORD_S = 2.0


def read(p: Path) -> np.ndarray:
    x, sr = sf.read(str(p), dtype="float64", always_2d=True)
    assert sr == RATE, (p, sr)
    return x


def db(x: float) -> float:
    return 10 * math.log10(max(x, 1e-30))


def true_peak(st: np.ndarray) -> float:
    return 20 * math.log10(max(float(np.max(np.abs(resample_poly(st[:, c], 4, 1)))) for c in range(st.shape[1])) + 1e-20)


def kpow(st: np.ndarray) -> np.ndarray:
    """Per-sample K-weighted power as the engine plays a stereo WAV (mean of the channels)."""
    ys = [OSC.k_weight(np.asarray(st[:, c], np.float32)).astype(np.float64) for c in range(st.shape[1])]
    return sum(y * y for y in ys) / len(ys)


def window_lufs(p: np.ndarray, win_s: float, hop_s: float) -> tuple[np.ndarray, np.ndarray]:
    w, h = int(win_s * RATE), int(hop_s * RATE)
    c = np.concatenate(([0.0], np.cumsum(p)))
    starts = np.arange(0, max(1, len(p) - w + 1), h)
    v = (c[np.minimum(starts + w, len(p))] - c[starts]) / w
    return starts / RATE, -0.691 + 10 * np.log10(np.maximum(v, 1e-30))


def env_dbfs(st: np.ndarray, win_s: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    w = int(win_s * RATE)
    n = len(st) // w
    e = np.sqrt(np.mean(st[: n * w].reshape(n, w, st.shape[1]) ** 2, axis=1)).max(axis=1)
    return (np.arange(n) + 0.5) * win_s, 20 * np.log10(np.maximum(e, 1e-12))


def ring_out(st: np.ndarray) -> dict:
    """A60 (6): from within 6 dB of the closing level (the loudest 50 ms of the last 3 s before -60 dBFS) to -60 dBFS."""
    t, e = env_dbfs(st)
    over = np.flatnonzero(e > -60.0)
    if not len(over):
        return {"judged": False}
    i60 = int(over[-1]) + 1
    t60 = float(t[min(i60, len(t) - 1)])
    a = max(0, i60 - int(3.0 / 0.05))
    close = float(e[a:i60].max())
    last = a + int(np.flatnonzero(e[a:i60] >= close - 6.0)[-1])
    return {"judged": True, "closing_dbfs": round(close, 1), "t_close_s": round(float(t[last]), 2),
            "t_minus60_s": round(t60, 2), "ring_s": round(t60 - float(t[last]), 2),
            "ok": t60 - float(t[last]) >= 1.5, "ends_before_file_end": t60 < len(st) / RATE - 0.05}


def stereo_measure(st: np.ndarray, spans: list[dict], rests: list[dict] | None = None) -> dict:
    chk = H.check(st.astype(np.float32), spans=spans, rests=rests)
    secs = chk.get("sections") or []
    return {"ok": chk["ok"], "problems": chk["problems"], "correlation": chk["whole"].get("correlation"),
            "fold_loss_db": chk["whole"].get("fold_loss_db"),
            "sections_min_corr": min((s.get("correlation") for s in secs if s.get("correlation") is not None), default=None),
            "sections_max_fold_db": max((s.get("fold_loss_db") for s in secs if s.get("fold_loss_db") is not None), default=None),
            "floors": chk.get("floors")}


def equal_power_join(body: np.ndarray, end: np.ndarray, exit_s: float) -> np.ndarray:
    e = int(round(exit_s * RATE))
    x = int(round(XFADE_S * RATE))
    a = e - x
    r = np.arange(x) / x
    out = np.zeros((a + len(end), 2))
    out[:a] = body[:a]
    out[a:e] += body[a:e] * np.cos(0.5 * np.pi * r)[:, None]
    out[a:a + len(end)] += end
    out[a:e] -= end[:x] * (1 - np.sin(0.5 * np.pi * r))[:, None]       # the ending rises as sin over the crossfade
    return out


# --------------------------------------------------------------------------- the reference placement

def ramp(n: int, up: bool) -> np.ndarray:
    r = 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / max(n, 1))
    return r if up else 1 - r


def gate_curve(n: int, open_from: float, quotes: list[tuple[float, float]], close_at: float) -> tuple[np.ndarray, list]:
    """1 where the bed may sound: open from open_from (a door in of DOOR_S), closed around every quote (a door out
    before, a door in after), open to close_at (the ending's own diminuendo closes it). Returns the gain and the doors."""
    g = np.zeros(n)
    win = []
    for a, b in sorted(quotes):
        a, b = a - QUOTE_LEAD_S, b + QUOTE_TAIL_S
        if win and (a - win[-1][1] < HOLD_CLOSED_GAP_S or a - DOOR_S - (win[-1][1] + DOOR_S) < MIN_OPEN_S):
            win[-1][1] = max(win[-1][1], b)
            continue
        win.append([a, b])
    opens, t = [], open_from
    for a, b in win:
        opens.append((t, a))
        t = b
    opens.append((t, close_at))
    doors = []
    for k, (a, b) in enumerate(opens):
        i0, i1 = int(a * RATE), min(n, int(b * RATE))
        if i1 <= i0:
            continue
        g[i0:i1] = 1.0
        d = int(DOOR_S * RATE)
        g[i0:i0 + d] = np.minimum(g[i0:i0 + d], ramp(min(d, i1 - i0), True)[: min(d, i1 - i0)])
        doors.append({"in_from_s": round(a, 3), "in_s": DOOR_S})
        if k < len(opens) - 1:                                  # a door out before each closure
            g[i1 - d:i1] = np.minimum(g[i1 - d:i1], ramp(d, False))
            doors.append({"out_to_s": round(b, 3), "out_s": DOOR_S})
    return g, doors


def duck_curve(n: int, lines: list[tuple[float, float]]) -> np.ndarray:
    """Gain (linear) for the bed: -DUCK_DB under any voice, held through gaps under DUCK_HOLD_S, rising over LIFT_S in a
    longer gap, falling over DUCK_LEAD_S before the next word."""
    lo = 10 ** (-DUCK_DB / 20)
    gdb = np.zeros(n)
    t = np.arange(n) / RATE
    ls = sorted(lines)
    for a, b in ls:
        gdb[(t >= a) & (t < b)] = -DUCK_DB
    for (a0, b0), (a1, b1) in zip(ls, ls[1:]):
        gap = a1 - b0
        sel = (t >= b0) & (t < a1)
        if gap < DUCK_HOLD_S:
            gdb[sel] = -DUCK_DB
            continue
        up = np.clip((t[sel] - b0) / LIFT_S, 0, 1)
        dn = np.clip((a1 - t[sel]) / DUCK_LEAD_S, 0, 1)
        k = np.minimum(0.5 - 0.5 * np.cos(np.pi * up), 0.5 - 0.5 * np.cos(np.pi * dn))
        gdb[sel] = -DUCK_DB * (1 - k)
    if ls:                                                          # before the first word and after the last: lifted
        a, b = ls[0][0], ls[-1][1]
        gdb[t < a - DUCK_LEAD_S] = 0.0
        sel = (t >= a - DUCK_LEAD_S) & (t < a)
        gdb[sel] = -DUCK_DB * (0.5 - 0.5 * np.cos(np.pi * (t[sel] - (a - DUCK_LEAD_S)) / DUCK_LEAD_S))
        gdb[t >= b] = -DUCK_DB          # after the last word the duck holds: a written ending is never lifted
    return 10 ** (gdb / 20)


def place(body: np.ndarray, ending: np.ndarray, exits_s: list[float], ending_niente_s: float, n: int,
          gate: np.ndarray, last_word_s: float, unused_from_s: float = 0.0,
          niente_after_s: float = NIENTE_AFTER_LAST_WORD_S) -> tuple[np.ndarray, dict]:
    """The bed on the programme clock: the body on the paused clock, then the ending joined at an exit."""
    # where the ending must start on the programme clock: its niente at the last word + niente_after_s
    p_end = last_word_s + niente_after_s - ending_niente_s
    i_end = int(round(p_end * RATE))
    openness = gate > 0
    need = float(np.count_nonzero(openness[:i_end])) / RATE             # body clock used before the ending starts
    E = next((e for e in exits_s if e - XFADE_S - need >= unused_from_s), None)
    if E is None:
        raise SystemExit(f"no exit fits: the package needs {need:.1f} s of the body before its ending")
    c0 = E - XFADE_S - need
    clock = c0 + np.cumsum(openness) / RATE                              # body seconds at each programme sample
    idx = np.clip((clock * RATE).astype(int), 0, len(body) - 1)
    bed = np.zeros((n, 2))
    bed[:i_end] = body[idx[:i_end]] * openness[:i_end, None]
    # the crossfade on the programme clock: the body's last XFADE_S before E fades as cos, the ending rises as sin
    x = int(XFADE_S * RATE)
    r = np.arange(x) / x
    seg = min(x, n - i_end)
    bodytail = body[int(round((E - XFADE_S) * RATE)):int(round((E - XFADE_S) * RATE)) + seg]
    bed[i_end:i_end + seg] = bodytail * np.cos(0.5 * np.pi * r[:seg])[:, None]
    m = min(len(ending), n - i_end)
    e = ending[:m].copy()
    e[:seg] *= np.sin(0.5 * np.pi * r[:seg])[:, None]
    bed[i_end:i_end + m] += e
    return bed, {"exit_s": E, "body_from_s": round(c0, 3), "body_seconds_used": round(need + XFADE_S, 2),
                 "ending_at_s": round(p_end, 3), "ending_niente_after_start_s": round(ending_niente_s, 2)}


def voice_line(p: Path) -> np.ndarray:
    x, sr = sf.read(str(p), dtype="float64", always_2d=True)
    x = x.mean(axis=1)
    if sr != RATE:
        x = resample_poly(x, RATE, sr)
    lv = OSC.integrated_lufs(x)
    return x * 10 ** ((B.OSC.DIALOGUE_LUFS - lv) / 20)


def build_timeline(spec: list, voice_dir: Path) -> tuple[np.ndarray, list[dict], float]:
    """spec: [("pause", s) | ("vo", file) | ("quote", file)], laid end to end. Returns the mono voice, the events and
    the length."""
    t, ev, parts = 0.0, [], []
    for kind, v in spec:
        if kind == "pause":
            t += float(v)
            continue
        x = voice_line(voice_dir / v)
        ev.append({"kind": kind, "file": v, "start": round(t, 3), "end": round(t + len(x) / RATE, 3)})
        parts.append((int(round(t * RATE)), x))
        t += len(x) / RATE
    n = int(round(t * RATE))
    voice = np.zeros(n)
    for i, x in parts:
        voice[i:i + len(x)] += x[: n - i]
    return voice, ev, t


def niente_s(x: np.ndarray) -> float:
    t, e = env_dbfs(x)
    over = np.flatnonzero(e > -60.0)
    return float(t[over[-1]]) + 0.05 if len(over) else 0.0


def simulate(name: str, spec: list, body: np.ndarray, ending: np.ndarray, exits: list[float], voice_dir: Path,
             demo_dir: Path | None, niente_after_s: float = NIENTE_AFTER_LAST_WORD_S) -> dict:
    """spec kinds: vo (the narrator, the bed under it), quote (a reader line or a bite: the bed closed), silent (a
    narrator line declared silent, an account of violence: the bed closed, as under a quote)."""
    voice, ev, T = build_timeline(spec, voice_dir)
    n = len(voice)
    vo = [(e["start"], e["end"]) for e in ev if e["kind"] == "vo"]
    qs = [(e["start"], e["end"]) for e in ev if e["kind"] in ("quote", "silent")]
    first, last = vo[0][0], vo[-1][1]
    # the door in ends on the first narrator word, never before the end of a closure (plus its tail) before it
    open_from = max([0.0, first - DOOR_S] + [b + QUOTE_TAIL_S for a, b in qs if b <= first])
    gate, doors = gate_curve(n, open_from, [q for q in qs if q[0] >= open_from], T)
    duck = duck_curve(n, [(e["start"], e["end"]) for e in ev])
    bed, plc = place(body, ending, exits, niente_s(ending), n, gate, last, niente_after_s=niente_after_s)
    # after the ending starts the gate stays open (no quote after the last narrator line in a package)
    i_end = int(round(plc["ending_at_s"] * RATE))
    g = gate.copy()
    g[i_end:] = 1.0
    bed = bed * (g * duck)[:, None]
    # measurements on the bed bus as the engine plays it (file x G per channel: its `played` loudness)
    played = bed * G
    kp = kpow(played) * 2                                          # the two channels' power summed: the programme's
    res = {"timeline": ev, "placement": plc, "doors": doors}
    under, gaps = [], []
    for a, b in vo:
        a2, b2 = a + DOOR_S + 0.5, b - 0.2
        if a2 + 3.0 <= b2:
            ts, lv = window_lufs(kp[int(a2 * RATE):int(b2 * RATE)], 3.0, 0.5)
            under += [float(v) for v in lv]
    for (a0, b0), (a1, b1) in zip(sorted(vo + qs), sorted(vo + qs)[1:]):
        if a1 - b0 >= 1.2 and not any(qa - QUOTE_LEAD_S - DOOR_S <= b0 <= qb + QUOTE_TAIL_S + DOOR_S for qa, qb in qs):
            seg = kp[int(b0 * RATE):int(a1 * RATE)]
            ts, lv = window_lufs(seg, 0.4, 0.1)
            gaps.append({"from_s": b0, "gap_s": round(a1 - b0, 2), "momentary_max_lufs": round(float(lv.max()), 1)})
    res["under_voice_short_term_lufs"] = {"median": round(float(np.median(under)), 2), "min": round(float(min(under)), 2),
                                          "max": round(float(max(under)), 2), "windows": len(under),
                                          "within_2db_of_-39_share": round(float(np.mean(np.abs(np.array(under) - B.UNDER_VOICE_LUFS) <= 2.0)), 3)}
    res["gaps"] = gaps
    qpk = []
    for a, b in qs:
        s = bed[int((a - QUOTE_LEAD_S) * RATE):int((b + QUOTE_TAIL_S) * RATE)]
        pk = float(np.max(np.abs(s))) if len(s) else 0.0
        qpk.append({"quote_s": [a, b], "bed_peak_dbfs": None if pk == 0 else round(20 * math.log10(pk), 1),
                    "digital_zero": pk == 0.0})
    res["under_quotes"] = qpk
    # phone check: the voice's band over the bed's, every 1 s window (hop 0.5 s) inside narrator lines
    vst = np.stack([voice * G, voice * G], axis=1)
    vp = np.mean([OSC._filtered(vst[:, c], OSC.phone_mag) ** 2 for c in range(2)], axis=0) * 2
    bp = np.mean([OSC._filtered(played[:, c], OSC.phone_mag) ** 2 for c in range(2)], axis=0) * 2
    margins = []
    for a, b in vo:
        _, vl = window_lufs(vp[int(a * RATE):int(b * RATE)], 1.0, 0.5)
        _, bl = window_lufs(bp[int(a * RATE):int(b * RATE)], 1.0, 0.5)
        mean_v = 10 * np.log10(np.mean(10 ** (vl / 10)))
        sp = vl >= mean_v - 10.0                                    # speech windows (PHONE_SPEECH_DB)
        margins += list((vl - bl)[sp])
    res["phone_margin_db"] = {"min": round(float(min(margins)), 1), "median": round(float(np.median(margins)), 1),
                              "windows": len(margins), "ok": float(min(margins)) >= OSC.PHONE_VOICE_MARGIN_DB}
    res["ring_out"] = ring_out(bed[int(plc["ending_at_s"] * RATE):])
    res["ending_niente_s"] = round(plc["ending_at_s"] + niente_s(bed[i_end:]), 2)
    res["last_word_s"] = round(last, 2)
    res["niente_after_s"] = niente_after_s
    spans = [{"id": f"open-{k}", "start_s": a + DOOR_S, "end_s": b} for k, (a, b) in enumerate(vo) if b - a > DOOR_S + 1]
    rests = [{"id": f"quote-{k}", "start_s": a, "end_s": b} for k, (a, b) in enumerate(qs)]
    res["stereo_bed_bus"] = stereo_measure(bed, spans, rests)
    if demo_dir is not None:
        demo_dir.mkdir(parents=True, exist_ok=True)
        tone, _, _ = ST.read_ms(str(ROOM_TONE))
        room = H.room_tone(tone, n)
        mix = vst + played + room
        sf.write(str(demo_dir / f"{name}.wav"), mix.astype(np.float32), RATE, subtype="PCM_24")
        sf.write(str(demo_dir / f"{name}.bed.wav"), played.astype(np.float32), RATE, subtype="PCM_24")
        res["demo"] = [str(demo_dir / f"{name}.wav").replace("\\", "/"), str(demo_dir / f"{name}.bed.wav").replace("\\", "/")]
        res["demo_mix_lufs"] = round(B.loudness(mix)["sum"], 1)
    return res


# --------------------------------------------------------------------------- the audit

def mono_bus(x: np.ndarray, rec: dict) -> np.ndarray:
    """A stereo take as PR #58's mono bus plays it: the mid, raised by the file's played-minus-mid (its `played`
    level, the founder's numbers), as one channel."""
    off = float(rec["loudness"]["played"]) - float(rec["loudness"]["mid"])
    return (x.mean(axis=1) * 10 ** (off / 20))[:, None]


def cue_audit(name: str) -> int:
    """One re-rendered ending, both files, on the stereo mix and on the mono mid: loudness, true peak, bands, the
    stereo check, ring-out and time to -60 dBFS, every join to its body on both readings, and repetition against its
    bed's other cues. Writes the cue's rows of the take record's `audit`; the rest of the audit is kept."""
    take = json.loads(B.TAKE.read_text(encoding="utf-8"))
    m = yaml.safe_load(B.SCORE.read_text(encoding="utf-8"))
    media = Path(take["media_dir"])
    bed = take["cues"][name]["bed"]
    b = m["beds"][bed]
    au = take["audit"]
    fails = []
    for fn in (f"{name}.wav", f"{name}.mix.wav"):
        o = take["outputs"][fn]
        x = read(media / fn)
        assert B.sha_file(media / fn) == o["sha256"], f"{fn}: sha256 differs from the take record"
        au["files"][fn] = {"loudness": {k: (None if v is None else round(v, 2)) for k, v in B.loudness(x).items()},
                           "true_peak_dbtp": round(true_peak(x), 2), "sample_peak_dbfs": o["peak_dbfs"]}
        if au["files"][fn]["true_peak_dbtp"] > -1.5:
            fails.append(f"{fn}: true peak {au['files'][fn]['true_peak_dbtp']}")
    x = read(media / f"{name}.mix.wav")
    xm = mono_bus(x, take["outputs"][f"{name}.mix.wav"])
    mid = 0.5 * (x[:, 0] + x[:, 1])
    row = {"bands": OSC.band_shares(mid)}
    row["bands"]["ok"] = row["bands"]["lowmid_share"] <= OSC.STANDARD["bed_lowmid_max_share"] and \
        row["bands"]["treble_share"] <= OSC.STANDARD["music_treble_max_share"]
    n = len(x)
    row["stereo"] = stereo_measure(x, [{"id": "ending", "start_s": 0.0, "end_s": n / RATE}],
                                   [{"id": "after", "start_s": n / RATE - 1.0, "end_s": n / RATE}])
    row["ring_out"] = ring_out(x)
    row["ring_out_mono"] = ring_out(xm)
    row["niente_s"] = {"stereo": row["ring_out"].get("t_minus60_s"), "mono": row["ring_out_mono"].get("t_minus60_s")}
    au["cues"][name] = row
    for k, ok in (("bands", row["bands"]["ok"]), ("stereo", row["stereo"]["ok"]),
                  ("ring-out (stereo)", row["ring_out"].get("ok")), ("ring-out (mono mid)", row["ring_out_mono"].get("ok"))):
        if not ok:
            fails.append(f"{name}: {k}")
    body = read(media / f"{b['body']}.mix.wav")
    bm = mono_bus(body, take["outputs"][f"{b['body']}.mix.wav"])
    rows = []
    for e in take["beds"][bed]["exits_s"]:
        r = {"exit_s": e}
        for tag, bb, ee in (("stereo", body, x), ("mono", bm, xm)):
            j = equal_power_join(bb if bb.shape[1] == 2 else np.repeat(bb, 2, axis=1),
                                 ee if ee.shape[1] == 2 else np.repeat(ee, 2, axis=1), e)
            if tag == "mono":
                j = j[:, :1]
            kp = kpow(j)
            pre = -0.691 + db(float(np.mean(kp[max(0, int((e - XFADE_S - 3.0) * RATE)):int((e - XFADE_S) * RATE)])))
            _, mom = window_lufs(kp[int((e - XFADE_S) * RATE):int((e + 0.5) * RATE)], 0.4, 0.1)
            ro = ring_out(j[int((e - XFADE_S) * RATE):])
            rise = float(mom.max()) - pre                  # judged before rounding (the full audit's limit)
            r[tag] = {"join_momentary_max_lu": round(rise, 3), "ring_s": ro.get("ring_s"),
                      "ring_ok": ro.get("ok"), "join_ok": rise <= JOIN_RISE_MAX_LU}
            if rise > JOIN_RISE_MAX_LU:
                fails.append(f"{b['body']} + {name} at {e} ({tag}): the join rises {rise:.3f} LU")
            if not ro.get("ok"):
                fails.append(f"{b['body']} + {name} at {e} ({tag}): ring {ro.get('ring_s')} s")
        rows.append(r)
    au["joins"][f"{b['body']} + {name}"] = rows
    every = sorted({o["cue"] for o in take["outputs"].values()})       # every cue of the library: each cross row
    feats = {c: OSC.rep_features(0.5 * read(media / f"{c}.mix.wav").sum(axis=1)) for c in every}
    au["repetition"]["self"][name] = OSC.self_repetition(feats[name])
    if au["repetition"]["self"][name]["loop"]:
        fails.append(f"{name}: tiled loop")
    for c in feats:
        if c == name:
            continue
        p, q = sorted((c, name))
        r = OSC.cross_repetition(feats[p], feats[q])
        au["repetition"]["cross"][f"{p} x {q}"] = {k: r[k] for k in ("duplicate", "score", "chroma", "env", "onset",
                                                                      "a_at_s", "b_at_s")}
    for k, r in au["repetition"]["cross"].items():
        if name in k.split(" x ") and r["duplicate"]:
            fails.append(f"{k}: near-duplicate")
    au.setdefault("rerendered", {})[name] = {"fails": fails, "ok": not fails,
                                             "mono_reading": "PR #58: the mid raised by the file's played-minus-mid"}
    # the whole audit's verdict, refreshed: every earlier finding about this cue is replaced by this audit's
    au["fails"] = [f for f in (au.get("fails") or []) if name not in f] + fails
    au["ok"] = not au["fails"]
    B.TAKE.write_text(json.dumps(take, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(json.dumps({"files": {k: au["files"][k] for k in (f"{name}.wav", f"{name}.mix.wav")}, "cue": row,
                      "joins": rows, "self": au["repetition"]["self"][name]["best"],
                      "cross": {k: v for k, v in au["repetition"]["cross"].items() if name in k}, "fails": fails},
                     indent=1, default=str))
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", type=Path, default=VOICE_DEFAULT)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--cue", default="", help="audit one re-rendered ending only (stereo and mono mid)")
    a = ap.parse_args(argv)
    if a.cue:
        return cue_audit(a.cue)
    take = json.loads(B.TAKE.read_text(encoding="utf-8"))
    m = yaml.safe_load(B.SCORE.read_text(encoding="utf-8"))
    media = Path(take["media_dir"])
    audit = {"files": {}, "cues": {}, "joins": {}, "repetition": {}, "arc": {}, "placed": {}}
    mixes = {}
    for fn, o in take["outputs"].items():
        p = media / fn
        x = read(p)
        assert B.sha_file(p) == o["sha256"], f"{fn}: sha256 differs from the take record"
        audit["files"][fn] = {"loudness": {k: (None if v is None else round(v, 2)) for k, v in B.loudness(x).items()},
                              "true_peak_dbtp": round(true_peak(x), 2), "sample_peak_dbfs": o["peak_dbfs"]}
        if fn.endswith(".mix.wav"):
            mixes[o["cue"]] = x
    feats = {}
    for cue, x in mixes.items():
        c = m["cues"][cue]
        beat = 60.0 / float(c["tempo_bpm"])
        mid = 0.5 * (x[:, 0] + x[:, 1])
        row = {"bands": OSC.band_shares(mid)}
        row["bands"]["ok"] = row["bands"]["lowmid_share"] <= OSC.STANDARD["bed_lowmid_max_share"] and \
            row["bands"]["treble_share"] <= OSC.STANDARD["music_treble_max_share"]
        if c["role"] == "bed":
            last_exit = max(c["exits_beats"]) * beat
            ts, lv = window_lufs(kpow(x[: int(last_exit * RATE)]) * 1.0, 3.0, 1.0)
            lv = lv[ts >= 4.0]
            med = float(np.median(lv))
            row["short_term_3s"] = {"median": round(med, 2), "p10": round(float(np.percentile(lv, 10)), 2),
                                    "p90": round(float(np.percentile(lv, 90)), 2),
                                    "within_2db_share": round(float(np.mean(np.abs(lv - med) <= 2.0)), 3)}
            spans = [{"id": f"s{k}", "start_s": s[0] * beat, "end_s": min(s[1] * beat, len(x) / RATE)}
                     for k, s in enumerate(c["sections"])]
            row["stereo"] = stereo_measure(x, spans)
            arc = []
            for s in c["sections"]:
                seg = x[int(s[0] * beat * RATE):int(min(s[1] * beat, last_exit) * RATE)]
                smid = 0.5 * (seg[:, 0] + seg[:, 1])
                P = np.abs(np.fft.rfft(smid)) ** 2
                f = np.fft.rfftfreq(len(smid), 1 / RATE)
                sel = (f >= 100) & (f <= 8000)
                cen = float((P[sel] * f[sel]).sum() / P[sel].sum())
                cum = np.cumsum(P[sel]) / P[sel].sum()
                roll = float(f[sel][np.searchsorted(cum, 0.9)])
                notes = [r for r in c["notes"] if s[0] <= float(r[2]) < s[1] and r[0] != "bass"]
                top = max(notes, key=lambda r: B.S.note_to_midi(r[1]))[1] if notes else None
                lufs = -0.691 + db(float(np.mean(kpow(seg))))
                arc.append({"beats": s[:2], "what": s[2], "lufs": round(lufs, 2), "centroid_hz": round(cen),
                            "rolloff90_hz": round(roll), "top_note": top,
                            "voices": len({r[0] for r in notes})})
            audit["arc"][cue] = arc
        else:
            n = len(x)
            row["stereo"] = stereo_measure(x, [{"id": "ending", "start_s": 0.0, "end_s": n / RATE}],
                                           [{"id": "after", "start_s": n / RATE - 1.0, "end_s": n / RATE}])
            row["ring_out"] = ring_out(x)
        audit["cues"][cue] = row
        feats[cue] = OSC.rep_features(mid)
    # repetition
    for cue, f in feats.items():
        audit["repetition"].setdefault("self", {})[cue] = OSC.self_repetition(f)
    names = sorted(feats)
    cross = {}
    for i, p in enumerate(names):
        for q in names[i + 1:]:
            r = OSC.cross_repetition(feats[p], feats[q])
            cross[f"{p} x {q}"] = {k: r[k] for k in ("duplicate", "score", "chroma", "env", "onset", "a_at_s", "b_at_s")}
    audit["repetition"]["cross"] = cross
    # joins: every exit x every ending of its bed
    for bed, b in m["beds"].items():
        body = mixes[b["body"]]
        exits = take["beds"][bed]["exits_s"]
        for en in b["endings"]:
            end = mixes[en]
            rows = []
            for e in exits:
                j = equal_power_join(body, end, e)
                kp = kpow(j)
                a0 = int((e - XFADE_S - 3.0) * RATE)
                pre = -0.691 + db(float(np.mean(kp[max(0, a0):int((e - XFADE_S) * RATE)])))
                _, mom = window_lufs(kp[int((e - XFADE_S) * RATE):int((e + 0.5) * RATE)], 0.4, 0.1)
                ro = ring_out(j[int((e - XFADE_S) * RATE):])
                rows.append({"exit_s": e, "pre_lufs": round(pre, 2), "join_momentary_min_lu": round(float(mom.min()) - pre, 2),
                             "join_momentary_max_lu": round(float(mom.max()) - pre, 2), "ring_s": ro.get("ring_s"),
                             "ring_ok": ro.get("ok"), "total_s": round(len(j) / RATE, 2)})
            audit["joins"][f"{b['body']} + {en}"] = rows
    # placed packages with a probe narration
    vd = a.voice
    demo = (media / "demo") if a.demo else None
    rec_bed = m["beds"]["record"]
    pkg_spec = [("pause", 2.5), ("vo", "N1.wav"), ("pause", 1.6), ("vo", "N10.wav"), ("pause", 1.0), ("quote", "N3.wav"),
                ("pause", 1.0), ("vo", "N2.wav"), ("pause", 0.6), ("vo", "N4.wav"), ("pause", 1.0), ("quote", "N5.wav"),
                ("pause", 1.0), ("vo", "N11.wav"), ("pause", 2.5)]
    audit["placed"]["package (the record, ending 1)"] = simulate(
        "package-demo", pkg_spec, mixes[rec_bed["body"]], mixes[rec_bed["endings"][0]], take["beds"]["record"]["exits_s"],
        vd, demo)
    led = m["beds"]["ledger"]
    audit["placed"]["package (the ledger, ending 2)"] = simulate(
        "package-demo-ledger", pkg_spec, mixes[led["body"]], mixes[led["endings"][1]], take["beds"]["ledger"]["exits_s"],
        vd, demo)
    op = m["beds"]["open"]
    # the tease: beat 1 (the lead, an account of violence) is a narrator line with no bed; beats 2 to 4 carry it; the
    # title's first frame cuts in 0.3 s after the last word, so the ending's niente must come by then
    tease_spec = [("pause", 1.0), ("silent", "N10.wav"), ("pause", 1.2), ("vo", "N2.wav"), ("pause", 1.2),
                  ("vo", "N3.wav"), ("pause", 1.2), ("vo", "N6.wav"), ("pause", 0.3)]
    audit["placed"]["tease (the open; beat 1 silent)"] = simulate(
        "tease-demo", tease_spec, mixes[op["body"]], mixes[op["endings"][0]], take["beds"]["open"]["exits_s"], vd, demo,
        niente_after_s=0.3)
    # verdicts
    fails = []
    for fn, f in audit["files"].items():
        if f["true_peak_dbtp"] > -1.5:
            fails.append(f"{fn}: true peak {f['true_peak_dbtp']} dBTP")
    for cue, r in audit["cues"].items():
        if not r["bands"]["ok"]:
            fails.append(f"{cue}: bands {r['bands']}")
        if not r["stereo"]["ok"]:
            fails.append(f"{cue}: stereo {r['stereo']['problems']}")
        if r.get("ring_out") and not r["ring_out"].get("ok", True):
            fails.append(f"{cue}: ring-out {r['ring_out']}")
    for cue, r in audit["repetition"]["self"].items():
        if r["loop"]:
            fails.append(f"{cue}: tiled loop {r['loop']}")
    for k, r in audit["repetition"]["cross"].items():
        if r["duplicate"]:
            fails.append(f"{k}: near-duplicate")
    for k, rows in audit["joins"].items():
        for r in rows:
            if not r["ring_ok"]:
                fails.append(f"{k} at {r['exit_s']}: ring {r['ring_s']} s")
            if r["join_momentary_max_lu"] > JOIN_RISE_MAX_LU:
                fails.append(f"{k} at {r['exit_s']}: the join rises {r['join_momentary_max_lu']} LU")
    for k, r in audit["placed"].items():
        if not all(q["digital_zero"] for q in r["under_quotes"]):
            fails.append(f"{k}: music under a quote")
        if not r["phone_margin_db"]["ok"]:
            fails.append(f"{k}: phone margin {r['phone_margin_db']}")
        if abs(r["under_voice_short_term_lufs"]["median"] - B.UNDER_VOICE_LUFS) > 2.0:
            fails.append(f"{k}: under voice {r['under_voice_short_term_lufs']}")
        if not r["ring_out"].get("ok"):
            fails.append(f"{k}: ring-out {r['ring_out']}")
        if r["ending_niente_s"] > r["last_word_s"] + r["niente_after_s"] + 0.1:
            fails.append(f"{k}: the ending outlasts the last word by more than {r['niente_after_s']} s")
        if not r["stereo_bed_bus"]["ok"]:
            fails.append(f"{k}: stereo {r['stereo_bed_bus']['problems']}")
    audit["ok"] = not fails
    audit["fails"] = fails
    audit["probe_voice"] = {"dir": str(vd).replace("\\", "/"),
                            "what": "a synthetic narrator's lines from another film, levelled to -20 LUFS each: a "
                                    "probe for the levels and the phone check only. The founder's own read is lower "
                                    "in pitch; re-run with --voice on issue 37's takes once they exist."}
    take["audit"] = audit
    B.TAKE.write_text(json.dumps(take, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("ok", "fails")}, indent=1))
    return 0 if audit["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
