"""void omnibus: render the news bed library (music director, 2026-12-11) from score.yaml, as stereo performances.

    python episodes/skeleton/score/news-bed/build.py [--out C:/omnibus-media/score/news-bed] [--only name,name]

Run it under the machine's heavy lock (C:/Users/aacri/document-work/smallpox/fit-founder/guarded.py): one heavy job
at a time.

How each cue is made (the films' A58 performance, reused, never re-implemented):
1. note data: score.yaml's rows, humanised with the cue's seed (onsets by a normal 18 ms, velocities by 4%, the pedal
   never moved). A row's own release becomes a copy of its instrument with that release (render_cue reads five
   columns), seated in the same chair.
2. the players: void-history's pinned sampler (voidnews pipeline/history/score.py render_cue) over score-tools
   library.yaml's CC0 blocks plus score.yaml's add_samples, each sha256 pinned; every added sample's pitch is measured
   here against its stated note before anything is played.
3. the performance: score-tools cues_stereo.perform_cue, unchanged: one dry stem per seat, the room's colouring
   equalised out per seat, studio/engine/hall.py's chamber room (image-source early reflections, an FDN tail, our own
   synthesis, no impulse response), every player at the seat score.yaml declares, heard by an ORTF pair, mastered by
   the hall's linked 20 Hz high-pass only. No panning, no width processing.
4. the level: each bed's body is band-shaped with omnibus's own engine (studio/engine/score.py bed_shape at 400 Hz,
   identical on both channels) and set so its programme loudness as the engine plays a stereo WAV (BS.1770 gated, the
   mean of the two channels' K-weighted power, which is the mid's loudness for a centred cue) is -32 LUFS, the gap
   level; the engine ducks it 7 dB under any voice (-39, founder ruling 2026-12-10). The bed's endings take the SAME
   gain as their body, so a join is level-true and an ending's diminuendo is played, not normalised away.
5. two files per cue, as issue 33's Echo bed: <cue>.wav unshaped (the engine's input: it shapes and levels at the mix,
   and its gain then comes to about 0 dB) and <cue>.mix.wav shaped and levelled (for a hand edit or a Resolve
   timeline; never shape it again). 48 kHz stereo PCM 24-bit. No room tone is baked in: omnibus's amb bus carries the
   room-tone floor under the whole programme (bible j).
Writes news-bed.take.json beside this script (sha256 of each file and of its decoded samples, every pin, every
sample's licence, the seating and each player's azimuth, ILD and ITD). Audio is written outside the repository only.
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "2")        # the i9 has a degraded core: render gently

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SCORE = HERE / "score.yaml"
TAKE = HERE / "news-bed.take.json"
SCORE_TOOLS = Path(os.environ.get("SCORE_TOOLS", "C:/Users/aacri/document-work/score-tools"))
OUT_DEFAULT = Path("C:/omnibus-media/score/news-bed")
MIN_FREE_GB = 12.0                       # the founder's floor for C: (brief, 2026-12-11)
GAP_LUFS = -32.0                         # the bed in a gap of 1.2 s or more
UNDER_VOICE_LUFS = -39.0                 # under any voice (founder ruling 2026-12-10; Agentique 2026-12-07, 2026-12-08)
LAYOUT, ROOM = "chamber", "chamber"
# The news beds' shaping corner: A29 lets a programme set bed_lowmid_hz from 400 to 500 Hz. The news sets 500 (audit,
# 2026-12-11): at 400 the record's violas (A4, 440 Hz) passed whole and the phone check's softest speech windows sat
# 13.7 dB over the bed, under the 15 dB margin. The implementing ticket sets score_standard.bed_lowmid_hz: 500.
LOWMID_HZ = 500.0

sys.path.insert(0, str(SCORE_TOOLS))
import cues_stereo as CS  # noqa: E402  (imports render.py, stereo_score.py, paths.py, the engine's hall.py)

S, H, SS, R, P = CS.S, CS.H, CS.SS, CS.R, CS.P
RATE = CS.RATE


def load_omnibus_score():
    """omnibus's own engine (studio/engine/score.py: bed_shape, the K-weighting), loaded by path under its own name so it
    never collides with the document engine the hall comes from."""
    spec = importlib.util.spec_from_file_location("omnibus_score", str(REPO / "studio" / "engine" / "score.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


OSC = load_omnibus_score()


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def decoded_sha(p: Path) -> str:
    """The score's decoded hash in omnibus's convention (studio/news/studio_items.py decoded_sha, issue 33's build):
    sha256 of "<rate>:<channels>:" and the samples as float32 as soundfile reads them, interleaved."""
    x, rate = sf.read(str(p), dtype="float32", always_2d=True)
    return hashlib.sha256(f"{rate}:{x.shape[1]}:".encode() + np.ascontiguousarray(x).tobytes()).hexdigest()


# --------------------------------------------------------------------------- loudness, as the engine reads a WAV

def _block_powers(chans: list[np.ndarray]) -> np.ndarray:
    b, h = int(0.4 * RATE), int(0.1 * RATE)
    ys = [OSC.k_weight(np.asarray(c, np.float32)).astype(np.float64) for c in chans]
    n = len(ys[0])
    if n < b:
        ys = [np.concatenate([y, np.zeros(b - n)]) for y in ys]
        n = b
    starts = np.arange(0, n - b + 1, h)
    out = np.zeros(len(starts))
    for y in ys:
        c = np.concatenate(([0.0], np.cumsum(y * y)))
        out += (c[starts + b] - c[starts]) / b
    return out


def gated(power: np.ndarray) -> float | None:
    """BS.1770-4 gating (absolute -70 LUFS, relative -10 LU) on block powers."""
    lk = -0.691 + 10 * np.log10(np.maximum(power, 1e-30))
    p = power[lk > -70.0]
    if not len(p):
        return None
    rel = -0.691 + 10 * math.log10(float(p.mean())) - 10.0
    p = p[(-0.691 + 10 * np.log10(np.maximum(p, 1e-30))) > rel]
    return -0.691 + 10 * math.log10(float(p.mean())) if len(p) else None


def loudness(st: np.ndarray) -> dict:
    """The three readings of one stereo WAV: `played` (the engine's stereo programme: mean of the channels' K-weighted
    power, the founder's numbers are on this), `mid` ((L+R)/2, what every mono lint reads) and `sum` (BS.1770 on L and
    R summed, what a meter on the raw file shows: 3 dB over `played` for a centred cue)."""
    L, Rr = st[:, 0], st[:, 1]
    pl = _block_powers([L, Rr])
    return {"played": gated(pl / 2), "mid": gated(_block_powers([0.5 * (L + Rr)])), "sum": gated(pl)}


def shape(st: np.ndarray) -> np.ndarray:
    lm = LOWMID_HZ
    return np.stack([OSC.bed_shape(st[:, c].astype(np.float64), lm) for c in range(2)], axis=1)


# --------------------------------------------------------------------------- the score

def instruments(m: dict, lib: dict) -> tuple[dict, list]:
    out, measured = {}, []
    for name, blk in m["instruments"].items():
        base = copy.deepcopy(lib[blk["from_library"]])
        base["samples"] = list(base["samples"]) + list(blk.get("add_samples") or [])
        base["library_block"] = blk["from_library"]
        out[name] = base
        for smp in blk.get("add_samples") or []:          # an added sample sounds the note it claims, or nothing plays
            x, sr = S.read_wav(S.ensure_sample(smp))
            want = S.midi_to_hz(S.note_to_midi(smp["note"]))
            # void-history's estimator first; a struck string's thump can fool it (the piano's upper notes), so the
            # strongest spectral peak of the first second is the second witness. Either within 60 cents passes.
            f0 = S.estimate_f0(x[int(0.3 * sr):int(min(len(x) / sr, 2.3) * sr)], sr)
            seg = x[int(0.05 * sr):int(min(len(x) / sr, 1.0) * sr)]
            F = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), 1 << 18))
            fr = np.fft.rfftfreq(1 << 18, 1.0 / sr)
            pk_hz = float(fr[int(np.argmax(F * ((fr > 30.0) & (fr < 2000.0))))])
            offs = {}
            for k, hz in (("estimator", f0), ("peak", pk_hz)):
                offs[k] = None if hz <= 0 else round(1200.0 * math.log2(hz / want), 1)
            ok = any(v is not None and abs(v) <= 60.0 for v in offs.values())
            measured.append({"instrument": name, "file": smp["file"], "note": smp["note"], "want_hz": round(want, 1),
                             "estimator_hz": round(f0, 1), "peak_hz": round(pk_hz, 1), "cents_off": offs, "ok": ok})
            if not ok:
                raise SystemExit(f"{smp['file']}: measured {f0:.1f} / {pk_hz:.1f} Hz, not {smp['note']} ({want:.1f} Hz)")
    bad = R.validate_instruments({"slug": m["slug"], "tempo_bpm": 60, "instruments": out})
    if bad:
        raise SystemExit("instrument blocks fail the rights rules:\n  " + "\n  ".join(bad))
    return out, measured


def humanised(cue: dict, hum: dict) -> list[list]:
    rng = np.random.default_rng(int(cue["seed"]))
    beat = 60.0 / float(cue["tempo_bpm"])
    out = []
    for r in cue["notes"]:
        inst, note, at, dur, vel = r[0], r[1], float(r[2]), float(r[3]), float(r[4])
        if inst not in hum["steady"]:
            off = float(np.clip(rng.normal(0, hum["onset_sd_s"]), -hum["onset_max_s"], hum["onset_max_s"]))
            at = max(0.0, at + off / beat)
            vel = float(np.clip(vel * (1 + rng.normal(0, hum["vel_sd"])), 0.02, 1.0))
        row = [inst, note, round(at, 5), dur, round(vel, 5)]
        if len(r) > 5:
            row.append(float(r[5]))
        out.append(row)
    return out


def cue_manifest(m: dict, insts: dict, name: str) -> dict:
    """The one-cue manifest cues_stereo performs: its rows humanised, a row's own release as a copy of its instrument
    (named <inst>_rel<s>, which stereo_score seats in the instrument's own chair)."""
    cue = m["cues"][name]
    rows, used = [], {}
    for r in humanised(cue, m["humanise"]):
        inst = r[0]
        if len(r) > 5:
            key = f"{inst}_rel{str(r[5]).replace('.', 'p')}"
            used[key] = dict(copy.deepcopy(insts[inst]), release_s=float(r[5]))
            inst = key
        else:
            used[inst] = copy.deepcopy(insts[inst])
        rows.append([inst] + r[1:5])
    return {"slug": m["slug"], "tempo_bpm": cue["tempo_bpm"], "era": "modern", "instruments": used,
            "cues": {name: {"length_s": float(cue["length_s"]), "notes": rows, "eq": "none"}}}


def perform(m: dict, insts: dict, name: str) -> tuple[np.ndarray, dict]:
    """The performed take, raw: cues_stereo levels a new cue's mid to -32 LUFS on its own; that gain is undone here so
    every cue of a bed keeps its played level relative to the others (the bed's gain is set once, on its body)."""
    mm = cue_manifest(m, insts, name)
    take, row = CS.perform_cue(mm, name, None, LAYOUT, ROOM)
    raw = np.asarray(take, np.float64) * 10 ** (-float(row["matched_gain_db"]) / 20)
    return raw, row


def free_gb(p: Path) -> float:
    return shutil.disk_usage(str(p.anchor or p)).free / 1e9


def _git_source(repo: Path, rel: str, name: str) -> str:
    """`<name>@<commit>:<path>` for a file in a clean git checkout; the checkout's path when it is dirty or not git."""
    try:
        head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(repo), "status", "--short", "--", rel], capture_output=True, text=True,
                               check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return str(repo / rel).replace("\\", "/")
    return f"{name}@{head}:{rel}" if not dirty else f"{str(repo / rel)} (uncommitted changes at {head})".replace("\\", "/")


def pins(m: dict) -> dict:
    """Every file the take depends on, by sha256, and where it comes from: `<repo>@<commit>:<path>` for git files."""
    eng = P.ENGINE
    out = {}
    for k, rel in (("score.yaml", "score.yaml"), ("build.py", "build.py"), ("notecheck.py", "notecheck.py")):
        out[k] = {"source": f"omnibus:episodes/skeleton/score/news-bed/{rel}", "sha256": sha_file(HERE / rel)}
    for k in ("cues_stereo.py", "stereo_score.py", "render.py", "paths.py", "library.yaml"):
        out[f"score-tools {k}"] = {"source": f"score-tools ({str(SCORE_TOOLS).replace(chr(92), '/')}, not in git; "
                                             "pinned by sha256)", "sha256": sha_file(SCORE_TOOLS / k)}
    for k, repo, rel, name in (("document engine hall.py", eng, "studio/engine/hall.py", "document"),
                               ("document engine stereo.py", eng, "studio/engine/stereo.py", "document"),
                               ("document engine score.py", eng, "studio/engine/score.py", "document"),
                               ("void-history score.py", P.VOIDNEWS, "pipeline/history/score.py", "voidnews"),
                               ("omnibus engine score.py", REPO, "studio/engine/score.py", "omnibus")):
        out[k] = {"source": _git_source(repo, rel, name), "sha256": sha_file(repo / rel)}
    return out


HOMEPAGE = {"VSCO-2-CE": " (http://vis.versilstudios.net/vsco-community.html, as the VSCO 2 CE README gives it)",
            "VCSL": " (https://github.com/sgossner/VCSL)"}


def samples_record(m: dict, insts: dict, lib: dict) -> list:
    out, seen = [], set()
    for name, blk in m["instruments"].items():
        b = lib[blk["from_library"]]
        for smp in list(b["samples"]) + list(blk.get("add_samples") or []):
            if smp["file"] in seen:
                continue
            seen.add(smp["file"])
            out.append({"instrument": name, "library_block": blk["from_library"], "file": smp["file"],
                        "sounding_note": smp.get("note") or (smp.get("slices") or [{}])[0].get("note"),
                        "sha256": smp["sha256"], "url": smp["url"],
                        "pinned_in": "score.yaml (add_samples)" if smp in (blk.get("add_samples") or []) else "score-tools library.yaml",
                        "licence": "CC0 1.0 Universal", "licence_source": b["licence_source"],
                        "credit_line": b["credit_line"] + HOMEPAGE.get(b["licence_source"].split("/")[4], "")})
    return out


def rerender_cue(name: str, m: dict, insts: dict, out: Path, prev: dict, t0: float) -> int:
    """One ending performed again, at the gain its bed's body set when the library was rendered (the take record's
    `beds.<bed>.gain_db`), so a join stays level-true without touching the body. Only that cue's two files and its
    rows in the take record change; the rest of the record is kept as it was."""
    bed = next((k for k, b in m["beds"].items() if name in b["endings"]), None)
    if bed is None:
        raise SystemExit(f"{name}: --cue re-renders an ending only (a body sets its bed's gain)")
    g_db = float(prev["beds"][bed]["gain_db"])
    need_gb = float(m["cues"][name]["length_s"]) * RATE * 2 * 3 * 2 / 1e9
    if free_gb(out) - need_gb < MIN_FREE_GB:
        raise SystemExit(f"refused: C: would fall under {MIN_FREE_GB} GB free ({free_gb(out):.2f} GB now)")
    print(f"  performing {name} ...", flush=True)
    raw, row = perform(m, insts, name)
    g = 10 ** (g_db / 20)
    before = {k: dict(v) for k, v in prev["outputs"].items() if v.get("cue") == name}
    for suffix, x in (("", raw * g), (".mix", shape(raw) * g)):
        pk = 20 * math.log10(float(np.max(np.abs(x))) + 1e-20)
        if pk > -1.0:
            raise SystemExit(f"{name}{suffix}: peak {pk:.1f} dBFS")
        p = out / f"{name}{suffix}.wav"
        sf.write(str(p), x.astype(np.float32), RATE, subtype="PCM_24")
        prev["outputs"][p.name] = {"sha256": sha_file(p), "decoded_sha256": decoded_sha(p), "samples": int(len(x)),
                                   "seconds": round(len(x) / RATE, 3), "cue": name, "shaped": bool(suffix),
                                   "loudness": {k: (None if v is None else round(v, 2)) for k, v in loudness(x).items()},
                                   "peak_dbfs": round(pk, 2)}
    perf = row.pop("_record")
    cue = m["cues"][name]
    prev["cues"][name] = {"role": cue["role"], "bed": bed, "tempo_bpm": cue["tempo_bpm"], "length_s": cue["length_s"],
                          "seed": cue["seed"], "notes": len(cue["notes"]), "what": cue.get("what"),
                          "seats": row["seats"], "layout": row["layout"], "room": row["room"],
                          "players": row["players"], "gain_db": round(g_db, 2), "hall_check_ok": row["hall_check_ok"],
                          "hall_check_problems": row["hall_check_problems"],
                          "performance": {k: v for k, v in perf.items() if k != "players"},
                          "rerendered": {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t0, 1),
                                         "why": "rings out over 1.5 s on the mono mid as PR #58's engine plays it",
                                         "gain_from": f"beds.{bed}.gain_db (the body's, unchanged)",
                                         "replaced": {k: {"sha256": v["sha256"], "decoded_sha256": v["decoded_sha256"]}
                                                      for k, v in before.items()},
                                         "pins": {"score.yaml": {"source": "omnibus:episodes/skeleton/score/news-bed/score.yaml",
                                                                 "sha256": sha_file(SCORE)},
                                                  "build.py": {"source": "omnibus:episodes/skeleton/score/news-bed/build.py",
                                                               "sha256": sha_file(Path(__file__))}}}}
    TAKE.write_text(json.dumps(prev, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(f"  {name}: gain {g_db:+.2f} dB  corr {row['correlation']}  fold {row['fold_loss_db']}  "
          f"{prev['outputs'][name + '.mix.wav']['loudness']}; wrote {TAKE} ({time.time() - t0:.0f} s)", flush=True)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--only", default="", help="beds to render (record,ledger,open); all when empty")
    ap.add_argument("--cue", default="", help="re-render one ending alone at its bed's recorded gain (the body and "
                                              "the other cues untouched)")
    a = ap.parse_args(argv)
    t0 = time.time()
    m = yaml.safe_load(SCORE.read_text(encoding="utf-8"))
    nc = subprocess.run([sys.executable, str(HERE / "notecheck.py")], capture_output=True, text=True)
    if nc.returncode != 0:
        print(nc.stdout)
        raise SystemExit("notecheck failed: the note data breaks the news bed's law")
    lib = yaml.safe_load((SCORE_TOOLS / "library.yaml").read_text(encoding="utf-8"))
    insts, measured = instruments(m, lib)
    seats = {k: v for k, v in m["seating"]["players"].items()}
    CS.SEATS.clear()
    CS.SEATS.update(seats)
    CS.SEATS["_why"] = m["seating"]["why"]
    out = a.out
    out.mkdir(parents=True, exist_ok=True)
    only = {s for s in a.only.split(",") if s}
    prev = json.loads(TAKE.read_text(encoding="utf-8")) if TAKE.exists() else {}
    if a.cue:
        return rerender_cue(a.cue, m, insts, out, prev, t0)
    rec = {"what": "void omnibus: the news bed library (founder ruling 2026-12-10), performed in stereo",
           "rate": RATE, "format": "WAV, stereo, PCM 24-bit", "media_dir": str(out).replace("\\", "/"),
           "levels": {"bed_lowmid_hz": LOWMID_HZ, "gap_lufs": GAP_LUFS, "under_voice_lufs": UNDER_VOICE_LUFS, "duck_db": GAP_LUFS - UNDER_VOICE_LUFS,
                      "reading": "played: the engine's stereo programme of a WAV (mean of the channels' K-weighted "
                                 "power, BS.1770 gated); sum: the raw file on a two-channel meter (3 dB over played "
                                 "for a centred cue); mid: (L+R)/2"},
           "outputs": dict(prev.get("outputs") or {}), "cues": dict(prev.get("cues") or {}), "beds": {}}
    for bed, b in m["beds"].items():
        if only and bed not in only:
            rec["beds"][bed] = (prev.get("beds") or {}).get(bed)
            continue
        names = [b["body"]] + list(b["endings"])
        need_gb = sum(float(m["cues"][n]["length_s"]) for n in names) * RATE * 2 * 3 * 2 / 1e9
        if free_gb(out) - need_gb < MIN_FREE_GB:
            raise SystemExit(f"refused: C: would fall under {MIN_FREE_GB} GB free ({free_gb(out):.2f} GB now, "
                             f"{need_gb:.2f} GB to write)")
        raws, rows = {}, {}
        for n in names:
            print(f"  performing {n} ...", flush=True)
            raws[n], rows[n] = perform(m, insts, n)
        body = raws[b["body"]]
        lv = loudness(shape(body))["played"]
        g_db = GAP_LUFS - lv
        g = 10 ** (g_db / 20)
        rec["beds"][bed] = {"title": b["title"], "home": b["home"], "mode": b["mode"], "use": b["use"],
                            "body": b["body"], "endings": b["endings"], "gain_db": round(g_db, 2),
                            "exits_s": [round(e * 60.0 / float(m["cues"][b["body"]]["tempo_bpm"]), 3)
                                        for e in m["cues"][b["body"]]["exits_beats"]]}
        for n in names:
            raw = raws[n] * g
            mix = shape(raws[n]) * g
            for suffix, x in (("", raw), (".mix", mix)):
                pk = 20 * math.log10(float(np.max(np.abs(x))) + 1e-20)
                if pk > -1.0:
                    raise SystemExit(f"{n}{suffix}: peak {pk:.1f} dBFS")
                p = out / f"{n}{suffix}.wav"
                sf.write(str(p), x.astype(np.float32), RATE, subtype="PCM_24")
                rec["outputs"][p.name] = {"sha256": sha_file(p), "decoded_sha256": decoded_sha(p),
                                          "samples": int(len(x)), "seconds": round(len(x) / RATE, 3), "cue": n,
                                          "shaped": bool(suffix), "loudness": {k: (None if v is None else round(v, 2))
                                                                               for k, v in loudness(x).items()},
                                          "peak_dbfs": round(pk, 2)}
            row = rows[n]
            perf = row.pop("_record")
            cue = m["cues"][n]
            rec["cues"][n] = {"role": cue["role"], "bed": bed, "tempo_bpm": cue["tempo_bpm"], "length_s": cue["length_s"],
                              "seed": cue["seed"], "notes": len(cue["notes"]), "what": cue.get("what"),
                              "sections": cue.get("sections"), "seats": row["seats"], "layout": row["layout"],
                              "room": row["room"], "players": row["players"], "gain_db": round(g_db, 2),
                              "hall_check_ok": row["hall_check_ok"], "hall_check_problems": row["hall_check_problems"],
                              "performance": {k: v for k, v in perf.items() if k != "players"}}
            print(f"  {n:14} {len(raw) / RATE:6.1f} s  gain {g_db:+6.2f} dB  corr {row['correlation']}  fold "
                  f"{row['fold_loss_db']}  {rec['outputs'][n + '.mix.wav']['loudness']}", flush=True)
    rec["seating"] = m["seating"]
    rec["room_eq"] = {k[0]: v[1] for k, v in CS._EQ.items()} or prev.get("room_eq")
    rec["sample_pitch_check"] = measured
    rec["samples"] = samples_record(m, insts, lib)
    rec["licence"] = {"work": "our own composition and performance, CC BY-SA 4.0 (the programme's licence)",
                      "samples": "CC0 1.0 only (VSCO 2 Community Edition; Versilian Community Sample Library)",
                      "room": "studio/engine/hall.py's modelled room: image-source reflections and an FDN tail, our own "
                              "synthesis; no impulse response, no recording",
                      "room_tone": "none baked in: omnibus's amb bus carries the room-tone floor (bible j)"}
    rec["pins"] = pins(m)
    rec["rendered"] = {"at": time.strftime("%Y-%m-%d %H:%M:%S"), "seconds": round(time.time() - t0, 1),
                       "python": sys.version.split()[0], "numpy": np.__version__}
    TAKE.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")
    print(f"wrote {TAKE} ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
