"""The news bed's note-data law, checked on score.yaml before anything is rendered (music director, 2026-12-11).

    python episodes/skeleton/score/news-bed/notecheck.py [--json out.json]

1. kin, never a quote: no instrument's line holds the theme's cell (up a perfect fourth, then up a major second, as
   "the wire" E4 A4 B4) or the Echo's "account" (down a major second, then down a perfect fourth, as D5 C5 G4), in
   any transposition. Every pair of consecutive notes of one player counts, however far apart.
2. neutral harmony: no voice holds the third (minor or major) of the sounding pedal for a beat or more.
3. register: the pedal under 100 Hz; every other voice at F#4 (370 Hz) or over, so 150 to 400 Hz stays the voice's.
4. no tiled phrase: no run of four or more notes of one player (pitch, length and spacing) heard three times back to
   back.
5. exits: in the 2.0 s before every exit, the pedal is the bed's home and every upper voice sounding is the home's
   root, ninth, fourth or fifth (sixth in the ledger), so a written ending can be joined there.
6. endings: each ending starts on its bed's home pedal.
Pure Python and PyYAML; exit 1 on any failure.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
SCORE = HERE / "score.yaml"
NOTE = re.compile(r"([A-G])([#b]?)(-?\d)")
IDX = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
THEME_CELL = (5, 2)                  # the wire: E4 A4 B4
ECHO_ACCOUNT = (-2, -5)              # the account: D5 C5 G4
PEDAL = "bass"
VOICE_FLOOR_HZ = 369.0               # F#4 (369.99 Hz), with a cent of slack
PEDAL_CEIL_HZ = 100.0
THIRD_MAX_BEATS = 1.0
EXIT_WINDOW_S = 2.0
HOME_DEGREES = {"record": {0, 2, 5, 7}, "ledger": {0, 2, 7, 9}, "open": {0, 2, 7}}   # root, 9th, 4th/6th, 5th


def midi(n: str) -> int:
    m = NOTE.fullmatch(n)
    if not m:
        raise SystemExit(f"not a note: {n}")
    return 12 * (int(m.group(3)) + 1) + IDX[m.group(1)] + {"#": 1, "b": -1, "": 0}[m.group(2)]


def hz(m: int) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def rows(cue: dict) -> list[dict]:
    out = []
    for r in cue["notes"]:
        out.append({"inst": r[0], "note": r[1], "m": midi(r[1]), "at": float(r[2]), "dur": float(r[3]),
                    "end": float(r[2]) + float(r[3])})
    return out


def check(score: dict) -> dict:
    problems, facts = [], {}
    homes = {k: midi(v["home"] + "1") % 12 for k, v in score["beds"].items()}
    bed_of = {}
    for b, v in score["beds"].items():
        bed_of[v["body"]] = b
        for e in v["endings"]:
            bed_of[e] = b
    for name, cue in score["cues"].items():
        rs = rows(cue)
        beat = 60.0 / float(cue["tempo_bpm"])
        f = {"notes": len(rs), "cells": 0, "thirds_passing": 0, "max_tile": 1}
        # 1 kin, never a quote; and the news cell's own statements counted
        for inst in sorted({r["inst"] for r in rs}):
            line = sorted((r for r in rs if r["inst"] == inst), key=lambda r: r["at"])
            iv = [b["m"] - a["m"] for a, b in zip(line, line[1:])]
            for i in range(len(iv) - 1):
                pair = (iv[i], iv[i + 1])
                where = f"{name} {inst} beats {line[i]['at']:g}-{line[i + 2]['at']:g} ({line[i]['note']} {line[i + 1]['note']} {line[i + 2]['note']})"
                if pair == THEME_CELL:
                    problems.append(f"theme's cell quoted: {where}")
                if pair == ECHO_ACCOUNT:
                    problems.append(f"the Echo's account quoted: {where}")
                if pair == (2, -5):
                    f["cells"] += 1
            # 4 no tiled phrase: a run of k notes repeated three times back to back
            sig = [(r["m"], r["dur"]) + ((round(line[j + 1]["at"] - r["at"], 3),) if j + 1 < len(line) else (None,))
                   for j, r in enumerate(line)]
            for k in range(4, len(sig) // 3 + 1):
                for s in range(0, len(sig) - 3 * k + 1):
                    if sig[s:s + k] == sig[s + k:s + 2 * k] == sig[s + 2 * k:s + 3 * k]:
                        problems.append(f"{name} {inst}: a {k}-note phrase from beat {line[s]['at']:g} heard three times")
            # how many times back to back the longest repeated run of >= 2 notes recurs (reported)
            for k in range(2, len(sig) // 2 + 1):
                for s in range(0, len(sig) - 2 * k + 1):
                    if sig[s:s + k] == sig[s + k:s + 2 * k]:
                        f["max_tile"] = max(f["max_tile"], 2)
        # 3 register
        for r in rs:
            if r["inst"] == PEDAL and hz(r["m"]) >= PEDAL_CEIL_HZ:
                problems.append(f"{name}: pedal {r['note']} at beat {r['at']:g} is {hz(r['m']):.0f} Hz, not under 100")
            if r["inst"] != PEDAL and hz(r["m"]) < VOICE_FLOOR_HZ:
                problems.append(f"{name}: {r['inst']} {r['note']} at beat {r['at']:g} is {hz(r['m']):.0f} Hz, in the voice's low-mids")
        # 2 neutral harmony
        peds = [r for r in rs if r["inst"] == PEDAL]
        for r in rs:
            if r["inst"] == PEDAL:
                continue
            for p in peds:
                ov = min(r["end"], p["end"]) - max(r["at"], p["at"])
                if ov <= 0:
                    continue
                deg = (r["m"] - p["m"]) % 12
                if deg in (3, 4):
                    if ov >= THIRD_MAX_BEATS:
                        problems.append(f"{name}: {r['inst']} {r['note']} holds the third of the pedal {p['note']} for "
                                        f"{ov:g} beats from beat {max(r['at'], p['at']):g}")
                    else:
                        f["thirds_passing"] += 1
        # 5 exits
        bed = bed_of[name]
        home = homes[bed]
        for e in cue.get("exits_beats") or []:
            a = e - EXIT_WINDOW_S / beat
            sounding = [r for r in rs if r["at"] < e and r["end"] > a]
            ped = [r for r in sounding if r["inst"] == PEDAL]
            if not ped or any(p["m"] % 12 != home for p in ped):
                problems.append(f"{name}: exit {e} is not over the home pedal ({[p['note'] for p in ped]})")
            for r in sounding:
                if r["inst"] != PEDAL and (r["m"] - home) % 12 not in HOME_DEGREES[bed]:
                    problems.append(f"{name}: exit {e}: {r['inst']} {r['note']} is not a home degree")
            if e * beat + EXIT_WINDOW_S > float(cue["length_s"]) + 1e-6 and e != max(cue["exits_beats"]):
                problems.append(f"{name}: exit {e} too near the cue's end")
        if cue.get("exits_beats"):
            f["exits_s"] = [round(e * beat, 3) for e in cue["exits_beats"]]
        # 6 endings start on the home pedal
        if cue.get("role") == "ending":
            first = [r for r in rs if r["inst"] == PEDAL and r["at"] == 0]
            if not first or first[0]["m"] % 12 != home:
                problems.append(f"{name}: an ending must start on its bed's home pedal")
        facts[name] = f
    return {"ok": not problems, "problems": problems, "cues": facts}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    rep = check(yaml.safe_load(SCORE.read_text(encoding="utf-8")))
    for p in rep["problems"]:
        print("FAIL", p)
    for k, v in rep["cues"].items():
        print(f"  {k:14} notes {v['notes']:3}  news cells {v['cells']}  passing thirds {v['thirds_passing']}  "
              f"exits {v.get('exits_s', '')}")
    if a.json:
        Path(a.json).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print("ok" if rep["ok"] else f"{len(rep['problems'])} problems")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
