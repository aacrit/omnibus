# Transplanted from document@b62c4fa:studio/engine/narrator.py (lift); RH-11's human narrator class and three-state
# disclosure lifted from document@7c42e4a on top (tweak, P1: omnibus's takes arrive in the voicing manifest, not
# document's timing manifest; a computer credit may say "synthesised" (bible g). See docs/TRANSPLANT-document-engine.md G1.)
"""The narrator engine (founder ruling 2026-11-07, docs/DECISIONS.md; GRAMMAR A57): void document's narrator is
Kokoro-82M (hexgrad, Apache-2.0), the voice af_aoede at speed 0.88, on the laptop CPU with no WSL, the stand-in
until the founder's own recordings replace her (18 November). Orpheus stays available behind config: a film whose
narrator cast voice says ``engine: "orpheus"`` keeps its takes made outside the engine, as before.

What this module holds:
- the house narrator (HOUSE_NARRATOR), filled in when a film's narrator voice names neither engine nor voice;
- A57's checks on a narrator voice (narrator_problems): an engine named, a Kokoro voice that is in the pinned voice
  bank, a speed in range, natural pitch (the PSOLA shifts tuned to Tara are refused on a Kokoro narrator);
- the model files' lock (studio/kokoro.lock.json): each file's size and sha256 are checked before any use, and a
  mismatch refuses (LockMismatch), never loads; ``fetch`` checks a download before it takes the file's name;
- the take cache: a take is a WAV named by the hash of everything that makes it (the text, the engine, the voice,
  the speed, the shift, the language, the pinned model files and the runtime versions the worker reports), so a take
  of one voice can never stand in for another's (a Tara take is never an aoede one);
- the film's voicing manifest (``<film>/audio/voice.json``, written by ``voice <film>``): line id to its take key,
  the WAV it was written to and that WAV's sha256, under the narrator identity that voiced it. A render's plan
  refuses a Kokoro narration WAV the manifest does not record under the film's current narrator (manifest_problems,
  the narrator-takes-voiced lint), so a stale take (a Tara WAV left in place) never plays credited as aoede;
- the entry point a script calls (``voice_lines``) and the command line:

    python -m studio.engine.narrator verify                 the model files against the lock
    python -m studio.engine.narrator fetch                  download what is missing, check it, then verify
    python -m studio.engine.narrator voice <film dir> [--out <dir>] [--cache <dir>]
    python -m studio.engine.narrator voice <lines.json> --out <dir> [--cache <dir>]
    python -m studio.engine.narrator audition <lines> --out <dir> [--cache <dir>] [--profile]

``voice <film dir>`` voices the screenplay's narration lines as its narrator voice, writes each take to
``--out`` (default ``<film>/audio/narration``) as ``<line id>.wav`` and the manifest to ``<film>/audio/voice.json``;
the screenplay's lines then point their ``wav`` at those files. ``audition`` voices the lines, then runs each
through the voicing chain exactly as a render places a narration line (render.process_take with the narrator's EQ
as render.narrator_eq_resolve gives it: A19's cleanup, levelling to the dialogue target, A14's profile, A38's EQ,
A13's peak control) and reports the real-time factor, the loudness and the profile; ``--profile`` also prints the
stored-profile entry render.narrator_profile_from_takes makes from the raw takes.

Synthesis runs in its own interpreter (studio/requirements-tts.txt; DOCUMENT_KOKORO_PYTHON) through
studio/engine/kokoro_worker.py: one process, OMP and ONNX threads capped (default 2), stopped past a working set cap
(default 6000 MB).

Ported from aacrit/void--news at 775cc33481f72a955e7f6fa6c29b03a17bc7fe39: pipeline/briefing/kokoro_assets.py
(the lock, the sha256 check), pipeline/briefing/onair_producer.py lines 70-84 (af_aoede, speed 0.88) and
pipeline/briefing/tts_engines.py (KokoroEngine's worker protocol and its RTF). Kept: the pinned release and its
hashes, the worker file protocol, RTF as synthesis over audio seconds. Tweaked: a mismatch refuses without deleting
the file, the model folder is document's, takes are cached by input hash. Left behind: edge-tts fallback, pydub,
multi-worker fan-out, voice blends. Net-new: the cache key, the manifest, A57's checks, the D: dirty-bit refusal,
the memory cap, the runtime probe, the audition.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

LOCK_PATH = Path(__file__).resolve().parents[1] / "kokoro.lock.json"
WORKER = Path(__file__).resolve().parent / "kokoro_worker.py"
DEFAULT_MODEL_DIR = Path("C:/document-media/models/kokoro")   # never D: (docs/decisions/2026-12-11-omnibus-media-on-c-only-d-off.md)
MANIFEST = Path("audio") / "voice.json"
WORKER_VERSION = 1                  # bump when the worker's output for the same input changes
# void on air's pace: void--news pipeline/briefing/onair_producer.py at 775cc33 says "0.95 from 2026-09-19 to rev 5;
# 0.88 since CEO 2026-11-08" (dated there by its own commits, UTC). Taken up here by the founder ruling of 2026-11-07.
HOUSE_SPEED = 0.88
CREDIT = "Narrated by a computer voice"
HOUSE_NARRATOR = {"id": "v-narrator", "engine": "kokoro", "voice": "af_aoede", "speed": HOUSE_SPEED, "credit": CREDIT}
# What the printed surfaces say of an engine (the Sources page's notes, description.txt): only what is checked.
ENGINES = {
    "kokoro": {"model": "Kokoro-82M (hexgrad)", "licence": "Apache-2.0", "made_here": True},
    "orpheus": {"model": None, "licence": None, "made_here": False},     # takes made outside the engine (WSL)
    # the founder's own read, recorded in the recording hub (RH-11; Agentique decision 2026-12-04). Its takes never
    # enter the repo or an Actions run: the voicing manifest names each take's file under C:/void-takes with its
    # sha256 and word times, and the audio stays on the laptop (custody: studio/news/voicing_manifest.py)
    "human": {"model": None, "licence": None, "made_here": False},
}

# Three-class disclosure (founder ruling 2026-12-04, design section 7): who the narrator is, as printed. A human read
# says so and keeps the readings' disclosure; a clone and a computer voice keep "computer voice" in their credit.
VOICE_CLASSES = ("human", "clone", "computer")
HUMAN_CREDIT = "Narrated by void's founder. Quoted words are read by a computer voice."
CLONE_CREDIT = "Narrated by Void's voice, a computer voice cloned from its founder's own, with consent"
CREDITS = {"human": HUMAN_CREDIT, "clone": CLONE_CREDIT, "computer": CREDIT}
HUMAN_READINGS_SENTENCE = "Quoted words are read by a computer voice."
# Words that say a voice is made by a machine. A human narrator's own sentence never holds one; a clone's or a
# computer voice's credit always says "computer voice".
_SYNTHETIC_WORDS = re.compile(r"\b(?:computer|synthes[iy]s|synthesi[sz]ed|synthetic|text[- ]to[- ]speech|clone[ds]?|"
                              r"AI|artificial)\b", re.I)
# omnibus tweak (bible g): a machine voice's credit says "computer voice" or "synthesised" in its own first sentence,
# and names no founder: the only founder phrases a machine credit may carry are issue 33's stand-in line and the clone
# credit's own disclosure (PR #51 review). Credits are judged as normalised (normalise_credit).
_MACHINE_CREDIT = re.compile(r"computer voice|synthesi[sz]ed")
_FOUNDER_ALLOWED = ("standing in for the founder's synthesised voice", "cloned from its founder's own")
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "＇": "'", "`": "'", "´": "'"})
# omnibus tweak: no ``timing`` file (the voicing manifest carries the takes); the dot label is the founder ruling's
HUMAN_DOT_LABEL = "founder's voice"
HUMAN_NARRATOR = {"id": "v-narrator", "engine": "human", "voice": "founder", "class": "human",
                  "credit": HUMAN_CREDIT, "dot_label": HUMAN_DOT_LABEL}


def normalise_credit(text) -> str:
    """A credit as judged: NFKC, every apostrophe as ', whitespace (no-break spaces included) collapsed, casefolded."""
    import unicodedata
    t = unicodedata.normalize("NFKC", str(text or "")).translate(_APOSTROPHES)
    return " ".join(t.split()).casefold()


def first_sentence(text: str) -> str:
    return re.split(r"(?<=[.;])\s", text, maxsplit=1)[0] if text else ""


def engine_spelling_problems(voice: dict | None) -> list[str]:
    """An engine named in another case or with spaces (``Human``, ``kokoro ``) is refused: it would slip past every
    check keyed on the engine's exact name."""
    eng = (voice or {}).get("engine")
    if isinstance(eng, str) and eng not in ENGINES and eng.strip().casefold() in ENGINES:
        return [f"engine {eng!r} is spelled {eng.strip().casefold()!r}"]
    return []


def voice_class(voice: dict | None) -> str:
    """The narrator's disclosure class: ``human`` (a real read), ``clone`` (a computer voice cloned from a real
    person's, with consent) or ``computer``. A declared ``class`` wins; else the human engine is human, and every
    other engine is a computer voice. omnibus tweak: an engine spelled ``Human`` counts as human here (and is refused
    by engine_spelling_problems), so a misspelling never reads as a computer voice."""
    v = voice or {}
    if v.get("class") in VOICE_CLASSES:
        return v["class"]
    eng = v.get("engine")
    return "human" if isinstance(eng, str) and eng.strip().casefold() == "human" else "computer"


def disclosure_problems(voice: dict | None, role: str = "narrator") -> list[str]:
    """voice-disclosed, three-state, on a narrator cast voice's credit (design section 7). Both directions:
    - human: the engine is ``human``; the credit says who reads it and never calls the narrator a machine (its first
      sentence holds no synthetic word), and it says the quoted words are read by a computer voice;
    - clone: the credit's first sentence says "computer voice" (omnibus tweak: or "synthesised", bible g), and the
      credit says it is cloned;
    - computer: the credit's first sentence says "computer voice" (or "synthesised"), and it claims no clone.
    omnibus tweak: a clone's or computer voice's credit names no founder, except issue 33's "standing in for the
    founder's synthesised voice" and the clone credit's "cloned from its founder's own". Credits are judged
    normalised (normalise_credit) to refuse; ``role="narrator"`` also holds a machine credit to the fixed list
    (machine_credit_allowed), compared with whitespace collapsed only. A reader voice (``role="reader"``) is held
    to the class and engine agreement and the founder rules, not to the narrator's list.
    A computer or clone voice with no credit is left alone (sources.json then prints no narrator line); a human one
    needs its credit, since only the credit says the readings are still computer voices."""
    if not voice:
        return []
    cls, raw = voice_class(voice), str(voice.get("credit") or "").strip()
    credit = normalise_credit(raw)
    declared = voice.get("class")
    out = engine_spelling_problems(voice)
    is_human_engine = isinstance(voice.get("engine"), str) and voice["engine"].strip().casefold() == "human"
    if declared is not None and declared not in VOICE_CLASSES:
        out.append(f"class {declared!r} is not one of {', '.join(VOICE_CLASSES)}")
    if cls == "human" and not is_human_engine:
        out.append(f"a human narrator's engine is \"human\", not {voice.get('engine')!r}: a synthetic take is never "
                   "credited as a real read")
    if is_human_engine and cls != "human":
        out.append(f"the human engine is a real read: its class is human, not {cls!r}")
    if cls == "human":
        if not credit:
            out.append(f"a human narrator needs its credit (\"{HUMAN_CREDIT}\"): it is what says the readings are "
                       "still computer voices")
        else:
            first = first_sentence(credit)
            if _SYNTHETIC_WORDS.search(first):
                out.append(f"a human narrator's credit calls the narrator a machine: {raw!r}")
            if normalise_credit(HUMAN_READINGS_SENTENCE) not in credit:
                out.append(f"a human narrator's credit must say \"{HUMAN_READINGS_SENTENCE}\" (the readings are "
                           "computer voices)")
    elif credit:
        if not _MACHINE_CREDIT.search(first_sentence(credit)):
            out.append(f"a {cls} narrator's credit says \"computer voice\" or \"synthesised\" in its first sentence: "
                       f"{raw!r}")
        if cls == "clone" and "clone" not in credit:
            out.append(f"a cloned voice's credit must say it is cloned: {raw!r}")
        rest = credit
        for ok in _FOUNDER_ALLOWED:
            rest = rest.replace(ok, " ")
        if "founder" in rest:
            out.append(f"a {cls} voice's credit names the founder: only the founder's own read does ({raw!r})")
        if cls == "computer" and re.search(r"\bclone", credit):
            out.append(f"a computer voice's credit claims a clone: {raw!r}")
        if role == "reader" and not READER_CREDIT.fullmatch(" ".join(raw.split())):
            out.append("a reader voice's credit is \"Read by a computer voice\" (or \"Quotations read by\", "
                       f"\"Documents read by\"), optionally \", Kokoro <voice>\", word for word: {raw!r}")
        if role == "narrator" and not machine_credit_allowed(raw, cls):
            out.append(f"a {cls} narrator's credit is one of the fixed machine credits ({', '.join(map(repr, CREDITS_FOR[cls]))}"
                       f", or \"Narrated by a synthesised voice, Kokoro <voice>\"), word for word: {raw!r}")
    return out


# omnibus tweak (PR #51 review): a machine narrator's credit is a fixed text, compared after collapsing whitespace
# only, so a negation ("not a computer voice"), a zero-width character or a homoglyph never passes as a disclosure.
ISSUE33_STANDIN = re.compile(r"Narrated by a computer voice, Kokoro [a-z]{2}_[a-z]+, standing in for the founder's "
                             r"synthesised voice")
KOKORO_CREDIT = re.compile(r"Narrated by a (?:synthesised|computer) voice, Kokoro [a-z]{2}_[a-z]+")
CREDITS_FOR = {"computer": (CREDIT,), "clone": (CLONE_CREDIT,)}
# a reader voice's credit (issue 33's "Quotations read by a computer voice, Kokoro am_michael" among them), compared
# with whitespace collapsed only
READER_CREDIT = re.compile(r"(?:Read|Quotations read|Documents read) by a computer voice(?:, Kokoro [a-z]{2}_[a-z]+)?")


def machine_credit_allowed(credit: str, cls: str) -> bool:
    c = " ".join(str(credit or "").split())
    if c in CREDITS_FOR.get(cls, ()):
        return True
    return cls == "computer" and bool(ISSUE33_STANDIN.fullmatch(c) or KOKORO_CREDIT.fullmatch(c))


THREADS = 2
MAX_RSS_MB = 6000.0
SPEED_RANGE = (0.5, 2.0)


class LockMismatch(RuntimeError):
    """A model file is missing, or its size or sha256 is not the pinned one: it is never loaded."""


class NarratorError(RuntimeError):
    """The narrator cannot be voiced as declared."""


# --------------------------------------------------------------------------
# A cast voice's identity, and A57's checks
# --------------------------------------------------------------------------

def _num(v, default: float) -> float:
    if v is None:
        return default
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return float("nan")
    return float(v)


def identity(voice: dict | None) -> dict:
    """What makes a narrator's take: engine, voice, speed (absent is the engine's own 1.0) and pitch_shift_st
    (absent is 0). Two voices with the same identity make the same takes."""
    v = voice or {}
    return {"engine": v.get("engine"), "voice": v.get("voice"), "speed": _num(v.get("speed"), 1.0),
            "pitch_shift_st": _num(v.get("pitch_shift_st"), 0.0)}


def kokoro_voices(lock: dict | None = None) -> set[str]:
    """The voice names in the pinned voice bank (voices-v1.0.bin), as the lock records them."""
    lock = lock or load_lock()
    return set(((lock.get("conversion") or {}).get("voices") or {}).get("names") or [])


def narrator_problems(voice: dict | None, lock: dict | None = None) -> list[str]:
    """What A57 refuses in a narrator cast voice. A voice that names no engine is refused (the house narrator is
    filled in only when neither engine nor voice is named). A Kokoro voice must be in the pinned voice bank and
    plays at her natural pitch: the PSOLA shifts were tuned to Tara (DECISIONS 2026-10-18, Real World's +0.76 st)
    and are never applied to her. Only the Kokoro and Orpheus engines are judged further: any other engine (a test
    tone) passes untouched."""
    if not voice:
        return []
    eng = voice.get("engine")
    if not eng:
        return [f"the narrator voice {voice.get('voice')!r} names no engine: say engine \"kokoro\" or \"orpheus\" "
                "(the house narrator is filled in only when neither engine nor voice is named)"]
    if eng not in ENGINES:
        return engine_spelling_problems(voice)      # omnibus tweak: ``Human`` is refused, never passed as a test tone
    if eng == "human":
        # a real read: no speed, no pitch shift (no profile shift on a human voice), and its disclosure
        # (its disclosure is the narrator-disclosed lint's: disclosure_problems)
        return [f"{k} is a synthesis setting; a human narrator's read is never altered" for k in ("speed", "pitch_shift_st")
                if k in voice]
    out = []
    ident = identity(voice)
    if ident["speed"] != ident["speed"] or not SPEED_RANGE[0] <= ident["speed"] <= SPEED_RANGE[1]:
        out.append(f"narrator speed {voice.get('speed')!r} is not a number from {SPEED_RANGE[0]:g} to {SPEED_RANGE[1]:g}")
    if eng == "kokoro":
        if voice.get("voice") not in kokoro_voices(lock):
            out.append(f"{voice.get('voice')!r} is not a voice in the pinned voice bank (voices-v1.0.bin, "
                       "studio/kokoro.lock.json conversion.voices.names)")
        if ident["pitch_shift_st"] != 0:
            out.append(f"a Kokoro narrator plays at her natural pitch: pitch_shift_st {voice.get('pitch_shift_st')!r} "
                       "was tuned to Tara; remove it")
    elif "speed" in voice:
        out.append(f"speed is a Kokoro setting; the {eng} narrator's takes are made outside the engine")
    return out


def lang_of(voice: str) -> str:
    """Kokoro's language for a voice: British voices (b*) en-gb, every other English reading en-us."""
    return "en-gb" if str(voice or "").startswith("b") else "en-us"


def printed(voice: dict | None) -> dict:
    """What a printed surface may say of the narrator's engine: its model name and licence, when checked."""
    e = ENGINES.get((voice or {}).get("engine")) or {}
    return {k: e[k] for k in ("model", "licence") if e.get(k)}


# --------------------------------------------------------------------------
# The lock
# --------------------------------------------------------------------------

def load_lock(path: Path | None = None) -> dict:
    return json.loads(Path(path or LOCK_PATH).read_text(encoding="utf-8"))


def model_dir() -> Path:
    env = os.environ.get("DOCUMENT_KOKORO_DIR", "").strip()
    return Path(env).expanduser() if env else DEFAULT_MODEL_DIR


def sha256_path(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()


_VERIFIED: dict[tuple, str] = {}


def check_file(p: Path, entry: dict) -> None:
    """One file against its lock entry: size, then sha256. Raises LockMismatch."""
    st = p.stat()
    if int(entry.get("size") or st.st_size) != st.st_size:
        raise LockMismatch(f"{entry['name']} is {st.st_size} bytes, the lock pins {entry['size']}: refused")
    memo = (str(p.resolve()), st.st_size, st.st_mtime_ns)
    digest = _VERIFIED.get(memo) or sha256_path(p)
    if digest != entry["sha256"]:
        raise LockMismatch(f"{entry['name']} sha256 {digest[:12]} is not the pinned {entry['sha256'][:12]}: refused")
    _VERIFIED[memo] = digest


def verify_files(folder: Path | None = None, lock: dict | None = None) -> dict[str, Path]:
    """{role: path} for the lock's files in ``folder``, each checked (size, then sha256) before use. A missing
    file or any mismatch raises LockMismatch; the file is left where it is for a person to look at."""
    lock = lock or load_lock()
    folder = Path(folder or model_dir())
    out = {}
    for f in lock["files"]:
        p = folder / f["name"]
        if not p.exists():
            raise LockMismatch(f"{f['name']} is missing from {folder} (python -m studio.engine.narrator fetch)")
        check_file(p, f)
        out[f["role"]] = p
    return out


def lock_digest(lock: dict | None = None) -> str:
    lock = lock or load_lock()
    return hashlib.sha256("".join(f"{f['name']}:{f['sha256']};" for f in lock["files"]).encode()).hexdigest()[:16]


# --------------------------------------------------------------------------
# Disk safety: never write to a volume whose dirty bit is set (the exFAT D: of 2026-10-10)
# --------------------------------------------------------------------------

def dirty_refusal(path: Path) -> str | None:
    """Why writing under ``path`` is refused (None: it is not). On Windows, a volume other than the system drive is
    queried with ``fsutil dirty query``; a dirty volume, or a query that fails, refuses."""
    if os.name != "nt":
        return None
    drive = Path(path).resolve().drive.upper()
    system = (os.environ.get("SystemDrive") or "C:").upper()
    if not drive or drive == system:
        return None
    try:
        r = subprocess.run(["fsutil", "dirty", "query", drive], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        return f"fsutil dirty query {drive} failed ({e}): not writing to {drive}"
    text = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 0 or "NOT Dirty" not in text:
        return f"{drive} is dirty or could not be queried ({text.strip()[:120]}): not writing to it"
    return None


def _download(url: str, dest: Path) -> None:
    with urllib.request.urlopen(url, timeout=120) as r, dest.open("wb") as w:
        shutil.copyfileobj(r, w, 1 << 20)


def fetch(folder: Path | None = None, lock: dict | None = None, download=_download) -> dict[str, Path]:
    """Download the lock's files that are missing into ``folder``: each lands as ``<name>.part``, is checked
    against the lock, and only then takes its name. A download that fails the check is kept as
    ``<name>.rejected`` for a person to look at, and refuses (LockMismatch). Then every file is verified."""
    lock = lock or load_lock()
    folder = Path(folder or model_dir())
    for f in lock["files"]:
        p = folder / f["name"]
        if p.exists():
            continue
        why = dirty_refusal(folder)
        if why:
            raise NarratorError(why)
        folder.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(p.name + ".part")
        download(f["url"], tmp)
        try:
            check_file(tmp, f)
        except LockMismatch:
            os.replace(tmp, p.with_name(p.name + ".rejected"))
            raise
        os.replace(tmp, p)
    return verify_files(folder, lock)


# --------------------------------------------------------------------------
# The runtime, and the take cache
# --------------------------------------------------------------------------

def tts_python() -> str:
    return os.environ.get("DOCUMENT_KOKORO_PYTHON", "").strip() or sys.executable


def probe_runtime(python: str | None = None) -> dict:
    """The runtime versions as the worker reports them (kokoro-onnx, onnxruntime, numpy, phonemizer, the espeak-ng
    library, the interpreter): ``kokoro_worker.py --probe``, which loads no model."""
    with tempfile.TemporaryDirectory(prefix="kokoro-probe-") as d:
        r = subprocess.run([python or tts_python(), str(WORKER), "--probe", "--out", d],
                           capture_output=True, text=True, timeout=300)
        f = Path(d) / "result.json"
        if not f.exists():
            raise NarratorError(f"the Kokoro worker's probe wrote no result (exit {r.returncode}): "
                                f"{(r.stderr or '').strip()[-300:]}")
        rt = json.loads(f.read_text(encoding="utf-8")).get("runtime") or {}
    if not rt.get("kokoro-onnx") or not rt.get("onnxruntime"):
        raise NarratorError(f"the TTS interpreter has no kokoro-onnx or onnxruntime ({rt}): "
                            "install studio/requirements-tts.txt and set DOCUMENT_KOKORO_PYTHON")
    return rt


def take_key(text: str, voice: dict, lock: dict | None = None, runtime: dict | None = None) -> str:
    """The take's cache key: the hash of its text and everything that voices it, the runtime versions included."""
    ident = identity(voice)
    doc = {"text": str(text), "engine": ident["engine"], "voice": ident["voice"], "speed": ident["speed"],
           "pitch_shift_st": ident["pitch_shift_st"], "lang": lang_of(ident["voice"]),
           "model": lock_digest(lock), "runtime": runtime or {}, "worker": WORKER_VERSION}
    return hashlib.sha256(json.dumps(doc, sort_keys=True).encode()).hexdigest()


def cache_dir(film: Path | None = None) -> Path:
    """Where takes are kept: DOCUMENT_VOICE_CACHE, else <film>/cache/voice."""
    env = os.environ.get("DOCUMENT_VOICE_CACHE", "").strip()
    if env:
        return Path(env)
    if film is None:
        raise NarratorError("no take cache: pass --cache or set DOCUMENT_VOICE_CACHE")
    return Path(film) / "cache" / "voice"


def _phoneme_runs(timings: list[tuple[str, float, float]]) -> list[list[tuple[str, float, float]]]:
    """``timings`` split at its space entries: a run of non-space entries is one spoken word, in order."""
    runs: list[list[tuple[str, float, float]]] = []
    cur: list[tuple[str, float, float]] = []
    for ch, a, b in timings:
        if ch == " ":
            if cur:
                runs.append(cur)
                cur = []
            continue
        cur.append((ch, float(a), float(b)))
    if cur:
        runs.append(cur)
    return runs


def words_from_timings(text: str, timings: list[tuple[str, float, float]], *, total_s: float | None = None) -> list[dict]:
    """[{"w", "start_s", "end_s"}] for each of ``text``'s whitespace-split words, from a phoneme timeline
    (character, start seconds, end seconds, in the model's own vocabulary, which includes a space character
    between words) such as kokoro_worker.py reports (empty when the pinned model exposes no phoneme durations).

    A run of non-space entries is one spoken word (``_phoneme_runs``); when the timeline has exactly as many runs
    as ``text`` has written words, each is paired with the written word at its position in order (so a word
    timing always names the word as written, never a respelling fed to the model: E7's pronunciation guide
    substitutes before this is called, and only into a one-token respelling, so the count still matches). When
    it does not (a number read as several spoken words, a model that reports no durations at all), every written
    word instead gets a share of the line's span proportional to its character length, so the list is still in
    order and inside the line (``total_s``, the take's measured length, bounds the span when the timeline itself
    is empty). ``words_timed`` also reports which of the two this was."""
    words = text.split()
    if not words:
        return []
    runs = _phoneme_runs(timings)
    if runs and len(runs) == len(words):
        return [{"w": w, "start_s": round(r[0][1], 3), "end_s": round(r[-1][2], 3)} for w, r in zip(words, runs)]
    span_start = float(timings[0][1]) if timings else 0.0
    span_end = float(timings[-1][2]) if timings else float(total_s or 0.0)
    total_chars = sum(len(w) for w in words) or 1
    out, t = [], span_start
    for w in words:
        share = max(span_end - span_start, 0.0) * (len(w) / total_chars)
        out.append({"w": w, "start_s": round(t, 3), "end_s": round(t + share, 3)})
        t += share
    return out


def words_timed(text: str, timings: list[tuple[str, float, float]], *, total_s: float | None = None) -> tuple[list[dict], bool]:
    """``words_from_timings``, plus whether it had to fall back to the proportional estimate (True) rather than
    pairing the model's own per-word runs one for one with the written text (False)."""
    words = text.split()
    estimated = not (words and len(_phoneme_runs(timings)) == len(words))
    return words_from_timings(text, timings, total_s=total_s), estimated


def run_worker(jobs: list[dict], files: dict[str, Path], out: Path, *, threads: int, max_rss_mb: float,
               python: str | None = None) -> dict:
    """Run kokoro_worker.py on ``jobs`` in the TTS interpreter; returns its result.json."""
    out.mkdir(parents=True, exist_ok=True)
    (out / "jobs.json").write_text(json.dumps(jobs), encoding="utf-8")
    env = dict(os.environ, OMP_NUM_THREADS=str(threads), MKL_NUM_THREADS=str(threads))
    cmd = [python or tts_python(), str(WORKER), "--jobs", str(out / "jobs.json"), "--out", str(out),
           "--model", str(files["model"]), "--voices", str(files["voices"]), "--threads", str(threads),
           "--max-rss-mb", str(max_rss_mb)]
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=3600)
    res = out / "result.json"
    if not res.exists():
        raise NarratorError(f"the Kokoro worker wrote no result (exit {r.returncode}): {(r.stderr or '').strip()[-300:]}")
    return json.loads(res.read_text(encoding="utf-8"))


def voice_lines(lines: list[dict], voice: dict | None = None, cache: Path | None = None, *, film: Path | None = None,
                threads: int = THREADS, max_rss_mb: float = MAX_RSS_MB, python: str | None = None,
                folder: Path | None = None, runner=run_worker, prober=probe_runtime, lock: dict | None = None) -> dict:
    """Voice narration lines ({id, text}) as ``voice`` (the house narrator by default). The runtime is probed
    first, so its versions are in every key. A take already in the cache under its key is reused; the rest are
    synthesised in one worker run and stored under their keys; a worker run whose reported runtime is not the probed
    one refuses. Returns {"lines": {id: {key, wav, cached, timeline}}, "timing", "peak_rss_mb", "runtime", ...};
    ``timeline`` is the take's phoneme timeline (kokoro_worker.py's own, cached beside the take so a later cache
    hit still carries it; words_from_timings turns it into word spans), or None when the worker reported none.
    Refuses an engine other than Kokoro and Orpheus, an Orpheus narrator (its takes are made outside the engine),
    a voice A57 refuses, and a model file off the lock."""
    voice = dict(voice or HOUSE_NARRATOR)
    if voice.get("engine") not in ENGINES:
        raise NarratorError(f"narrator engine {voice.get('engine')!r} is not one of {sorted(ENGINES)}")
    lock = lock or load_lock()
    problems = narrator_problems(voice, lock)
    if problems:
        raise NarratorError("; ".join(problems))
    if not ENGINES[voice["engine"]]["made_here"]:
        raise NarratorError(f"the {voice['engine']} narrator's takes are made outside the engine; "
                            "only a Kokoro narrator is voiced here")
    cache = Path(cache) if cache else cache_dir(film)
    ident = identity(voice)
    runtime = prober(python)
    out, jobs = {}, []
    for ln in lines:
        key = take_key(ln["text"], voice, lock, runtime)
        wav = cache / f"{key}.wav"
        out[ln["id"]] = {"key": key, "wav": str(wav), "cached": wav.exists()}
        if not wav.exists() and not any(j["id"] == key for j in jobs):
            jobs.append({"id": key, "text": ln["text"], "voice": ident["voice"], "speed": ident["speed"],
                         "lang": lang_of(ident["voice"])})
    timing, peak = {"synth_s": 0.0, "audio_s": 0.0, "rtf": None, "load_s": 0.0}, None
    if jobs:
        why = dirty_refusal(cache)
        if why:
            raise NarratorError(why)
        files = verify_files(folder, lock)              # before any use: a model off the lock is never loaded
        cache.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="kokoro-", dir=cache))
        try:
            t0 = time.perf_counter()
            res = runner(jobs, files, work, threads=threads, max_rss_mb=max_rss_mb, python=python)
            wall = time.perf_counter() - t0
            if res.get("failed"):
                raise NarratorError(f"Kokoro failed ({res.get('status')}): "
                                    + "; ".join(f"{k[:12]}: {v}" for k, v in res["failed"].items()))
            if res.get("runtime") and res["runtime"] != runtime:
                raise NarratorError(f"the worker ran on {res['runtime']}, the keys were made for {runtime}")
            timelines = res.get("timings") or {}
            for j in jobs:
                os.replace(work / f"{j['id']}.wav", cache / f"{j['id']}.wav")
                tl = timelines.get(j["id"])
                if tl is not None:          # the phoneme timeline, cached beside the take for a later cache hit
                    (cache / f"{j['id']}.timeline.json").write_text(json.dumps(tl), encoding="utf-8")
            timing = dict(res.get("timing") or {}, wall_s=round(wall, 2))
            if timing.get("audio_s"):
                timing["rtf_wall"] = round(wall / timing["audio_s"], 3)
            peak = res.get("peak_rss_mb")
        finally:
            shutil.rmtree(work, ignore_errors=True)
    for lid, info in out.items():
        tf = cache / f"{info['key']}.timeline.json"
        info["timeline"] = json.loads(tf.read_text(encoding="utf-8")) if tf.exists() else None
    return {"voice": voice, "identity": ident, "lines": out, "synthesised": len(jobs), "timing": timing,
            "peak_rss_mb": peak, "threads": threads, "model": lock_digest(lock), "runtime": runtime}


# --------------------------------------------------------------------------
# The film's voicing manifest
# --------------------------------------------------------------------------

def manifest_doc(lines: list[dict], res: dict, wavs: dict[str, Path]) -> dict:
    """The manifest for takes just written: per line, its text's sha256, its take key, the WAV and its sha256."""
    return {"v": 1, "identity": res["identity"], "model": res["model"], "runtime": res["runtime"],
            "lines": {ln["id"]: {"text_sha256": sha256_text(ln["text"]), "key": res["lines"][ln["id"]]["key"],
                                 "wav": Path(wavs[ln["id"]]).as_posix(), "sha256": sha256_path(wavs[ln["id"]])}
                      for ln in lines}}


def manifest_problems(film: Path, lines: list[dict], voice: dict | None, read_sha=sha256_path) -> tuple[list[str], dict]:
    """A57 narrator-takes-voiced: every narration line's WAV, for a Kokoro narrator, must be a take the film's
    manifest (<film>/audio/voice.json) records under the narrator's current identity, for that line's current
    text. Orpheus and other engines are exempt (their takes are made outside the engine). A line whose WAV is
    missing is left to sources-readable. A human narrator is judged on omnibus's voicing manifest
    (studio/news/voicing_manifest.py human_problems, called by render.py), not here. Returns (problems, evidence)."""
    if (voice or {}).get("engine") != "kokoro":
        return [], {"exempt": (voice or {}).get("engine")}
    film = Path(film)
    f = film / MANIFEST
    narr = [ln for ln in lines if ln.get("kind") == "narration" and not ln.get("archival_audio")]
    if not narr:
        return [], {"lines": 0}
    if not f.exists():
        return [f"no voicing manifest at {MANIFEST.as_posix()}: voice the narration with "
                f"python -m studio.engine.narrator voice <film> (a take made elsewhere is not credited as "
                f"{voice.get('voice')})"], {"manifest": None}
    try:
        man = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e:
        return [f"{MANIFEST.as_posix()} is not JSON ({e})"], {"manifest": str(f)}
    want = identity(voice)
    have = man.get("identity") or {}
    if {k: have.get(k) for k in want} != want:
        return [f"{MANIFEST.as_posix()} was voiced as {have}, the film's narrator is {want}: re-voice it"], \
            {"manifest": str(f), "identity": have}
    out, checked = [], 0
    for ln in narr:
        wav = film / (ln.get("wav") or f"audio/{ln['id']}.wav")
        if not wav.exists():
            continue
        rec = (man.get("lines") or {}).get(ln["id"])
        if not rec:
            out.append(f"{ln['id']}: not in the voicing manifest")
            continue
        if rec.get("text_sha256") != sha256_text(ln.get("text") or ""):
            out.append(f"{ln['id']}: its text changed since it was voiced")
            continue
        if read_sha(wav) != rec.get("sha256"):
            out.append(f"{ln['id']}: {wav.name} is not the take voiced as {want['engine']}:{want['voice']}")
            continue
        checked += 1
    return out, {"manifest": str(f), "identity": have, "checked": checked, "lines": len(narr)}


# --------------------------------------------------------------------------
# A human narrator's takes as placed (RH-11). omnibus tweak: document's timing manifest (document-human-timing/1,
# timing_from_export, timing_problems, custody_problems, human_manifest_problems) is left behind; an omnibus
# founder read reaches the engine through the voicing manifest (studio/news/voicing_manifest.py, omnibus-voicing/1),
# whose human records carry the take's file name under C:/void-takes, and whose custody rule is that module's.
# --------------------------------------------------------------------------

# The recording hub's clip convention (design section 6.1): a take is placed from 50 ms before its first voiced
# sample to 120 ms after its last, found at -70 dBFS. Only room tone outside the read is left out; the read itself is
# never trimmed, sped up or slowed.
HEAD_S, TAIL_S = 0.05, 0.12
AUDIO_EXTENSIONS = (".wav", ".flac", ".aif", ".aiff", ".ogg", ".opus", ".mp3", ".m4a", ".aac", ".w64", ".caf", ".wma")


def placed_span(rec: dict) -> tuple[float, float]:
    """A take's placed span in its own seconds: HEAD_S before its first voiced sample to TAIL_S after its last,
    inside the take. omnibus tweak: a record with no ``extent`` (the hub's export already clipped it) is placed
    whole, 0 to its ``dur_s``."""
    dur = float(rec["dur_s"])
    ext = rec.get("extent")
    if not isinstance(ext, dict):
        return 0.0, round(dur, 6)
    a = max(0.0, float(ext["start_s"]) - HEAD_S)
    b = min(dur, float(ext["end_s"]) + TAIL_S)
    return round(a, 6), round(max(a, b), 6)


def placed_seconds(rec: dict) -> float:
    """How long a human line is heard as placed (placed_span)."""
    a, b = placed_span(rec)
    return round(b - a, 6)


# --------------------------------------------------------------------------
# The command line
# --------------------------------------------------------------------------

def read_lines(src: str) -> tuple[list[dict], Path | None, dict | None]:
    """{id, text} lines and the narrator voice from a film folder's screenplay (its narration lines), or the lines
    of a JSON list (the house narrator)."""
    p = Path(src)
    if p.is_dir():
        from studio.engine import render as R
        play = json.loads((p / "screenplay.json").read_text(encoding="utf-8"))
        return ([{"id": ln["id"], "text": ln["text"]} for part in play.get("parts", []) for ln in part.get("lines", [])
                 if ln.get("kind") == "narration" and ln.get("text")], p, R.narrator_voice(play))
    data = json.loads(p.read_text(encoding="utf-8"))
    return [{"id": str(x["id"]), "text": str(x["text"])} for x in data], None, None


def safe_name(lid: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", lid)


def audition(lines: list[dict], res: dict, out: Path, *, with_profile: bool = False) -> dict:
    """Each voiced line through the voicing chain as a render places it, with the narrator's own EQ."""
    import soundfile as sf
    from studio.engine import render as R
    from studio.engine import score as SC
    eq, how, problems = R.narrator_eq_resolve({}, res["voice"])
    if problems:
        raise NarratorError("; ".join(problems))
    (out / "chain").mkdir(parents=True, exist_ok=True)
    rows = {}
    for ln in lines:
        raw = Path(res["lines"][ln["id"]]["wav"])
        x = R._read_wav(raw)
        placed, _, rec = R.process_take(x, {"id": ln["id"], "kind": "narration", "text": ln["text"]}, eq, None)
        f = out / "chain" / f"{safe_name(ln['id'])}.wav"
        sf.write(str(f), placed, R.AUDIO_RATE, subtype="FLOAT")
        rows[ln["id"]] = {"raw": str(raw), "chain": str(f), "audio_s": round(len(x) / R.AUDIO_RATE, 2),
                          "lufs_raw": _r(SC.integrated_lufs(x)), "lufs_chain": _r(SC.integrated_lufs(placed)),
                          "level_db": _r(rec["level"]), "profile": rec["profile"],
                          "eq_relevel_db": (rec["eq"] or {}).get("relevel_db"), "eq_applied": rec["eq"] is not None,
                          "peak_reduction_db": (rec["peak"] or {}).get("max_reduction_db"),
                          "bad_take": (rec["peak"] or {}).get("bad_take") or []}
    report = {"voice": res["voice"], "timing": res["timing"], "peak_rss_mb": res["peak_rss_mb"],
              "threads": res["threads"], "runtime": res["runtime"], "lines": rows, "eq": eq, "eq_how": how}
    if with_profile:
        report["profile"] = R.narrator_profile_from_takes(
            [(out / f"{safe_name(ln['id'])}.wav", ln["text"]) for ln in lines],
            {k: res["voice"][k] for k in ("engine", "voice", "speed")})
    (out / "audition.json").write_text(json.dumps(report, indent=1, default=str), encoding="utf-8")
    return report


def _r(v):
    return None if v is None else round(float(v), 2)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m studio.engine.narrator", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("verify")
    sub.add_parser("fetch")
    for name in ("voice", "audition"):
        p = sub.add_parser(name)
        p.add_argument("lines")
        p.add_argument("--out", required=name == "audition")
        p.add_argument("--cache")
        p.add_argument("--threads", type=int, default=THREADS)
        p.add_argument("--max-rss-mb", type=float, default=MAX_RSS_MB)
        if name == "audition":
            p.add_argument("--profile", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd in ("verify", "fetch"):
            files = verify_files() if a.cmd == "verify" else fetch()
            for role, p in files.items():
                print(f"{role}: {p} (sha256 ok)")
            return 0
        lines, film, voice = read_lines(a.lines)
        if a.out:
            out = Path(a.out)
        elif film is not None:
            out = film / "audio" / "narration"
        else:
            raise NarratorError("--out is required for a list of lines")
        for d in (out, film):
            why = dirty_refusal(d) if d is not None else None
            if why:
                raise NarratorError(why)
        res = voice_lines(lines, voice, cache=Path(a.cache) if a.cache else None, film=film, threads=a.threads,
                          max_rss_mb=a.max_rss_mb)
        out.mkdir(parents=True, exist_ok=True)
        wavs = {}
        for ln in lines:
            wavs[ln["id"]] = out / f"{safe_name(ln['id'])}.wav"
            shutil.copyfile(res["lines"][ln["id"]]["wav"], wavs[ln["id"]])
        if a.cmd == "audition":
            res = audition(lines, res, out, with_profile=a.profile)
        else:
            doc = manifest_doc(lines, res, wavs)
            target = (film / MANIFEST) if film is not None else (out / "voice.json")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(doc, indent=1), encoding="utf-8")
            print(f"manifest: {target}")
        print(json.dumps({k: res[k] for k in ("timing", "peak_rss_mb")}, indent=1))
        return 0
    except (LockMismatch, NarratorError) as e:
        print(f"narrator: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
