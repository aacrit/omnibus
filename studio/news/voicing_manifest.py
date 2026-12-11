# Net-new in omnibus (E9i); the founder's recorded takes (human records, custody) net-new in P1.
"""The voicing manifest: every voiced line's take, as E7 writes it, read by the engine at plan time. Pure: no I/O
(render.py reads the file, and passes a sha256 reader for the WAVs).

It is the engine's own A57 manifest (``<film>/audio/voice.json``, studio/engine/narrator.py MANIFEST, which
narrator-takes-voiced already reads) with the fields an omnibus plan needs, schema ``omnibus-voicing/1``::

    {
      "schema": "omnibus-voicing/1",
      "identity": {"engine": "kokoro", "voice": "af_aoede", "speed": 0.88, "pitch_shift_st": 0.0},
      "voices": {"<cast voice id>": {"engine": ..., "voice": ..., "speed": ..., "pitch_shift_st": ...}},
      "lines": {
        "<line id>": {
          "voice": "<cast voice id>",
          "wav": "audio/<line id>.wav",
          "sha256": "<the WAV's sha256>",
          "text_sha256": "<sha256 of the line's text as voiced>",
          "dur_s": 2.31,
          "words": [{"w": "Tuesday,", "start_s": 0.12, "end_s": 0.58}]
        }
      }
    }

- ``identity`` is the narrator's (narrator.identity of the screenplay's narrator voice): A57 holds the narration's
  takes to it. ``voices`` holds each cast voice that voiced a line (an omnibus film has two narrator speeds, the Echo's
  0.84, and its readers), and each line names the one that voiced it, which must be the line's own ``read_by`` (or
  the narrator for a narration line that names none) with that voice's identity.
- ``wav`` is relative to the film folder; ``media`` (optional, top level) is the folder E7 wrote the takes to
  (week 33: ``D:/omnibus-media/33/voice``; media never enter git), and then each take is read as ``<media>/<wav's
  file name>`` (``take``); ``sha256`` is the file's; ``text_sha256`` the line's text when voiced
  (narrator.sha256_text), so a line edited since is re-voiced.
- ``dur_s`` is the take's length, ``words`` its word timings in seconds from the take's start, in order, each inside
  the take. The plan reads them as the line's measured words (tour anchors, A41 and A47), placed at the line's
  ``start_s``; a line's own ``wav`` or ``words`` in the screenplay wins.

Every narration and reader (testimony) line voiced by a judged engine (Kokoro, Orpheus, or the founder's read)
needs an entry; an archival span (A26) plays its clip's own sound and a test tone is not judged. Until E7 writes the
file the plan refuses (``voicing-manifest``), in --draft as in a final render.

The founder's read (P1; RH-11, Agentique decision 2026-12-04; docs/decisions/2026-12-10-*): when the narrator cast
voice's engine is ``human``, each narration line's record is a recorded take from the recording hub, in the same
shape: ``voice`` (the narrator, whose ``voices`` entry says ``engine: "human"``), ``wav`` (the take: a bare file name
under the top-level ``media``, or a path under C:/void-takes), ``sha256`` (the take's), ``text_sha256`` (the text
it was read against), ``dur_s`` and ``words`` (forced alignment); optionally ``extent`` ({start_s, end_s}: the read
inside the take, placed 50 ms before to 120 ms after, narrator.placed_span) and ``rescued`` (the neural rescue was
used). A top-level ``session`` ({id, room_tone_dbfs}) records the sitting. ``human_problems`` holds them to:
- custody: a take lives under C:/void-takes only, never on D: (founder-voice custody rule; D: holds media, not
  takes) and never inside a git working copy (``take_custody_problems``); no audio enters the repo;
- the founder's per-line waiver (``voice_clean_waiver`` on a screenplay line, render.py; founder ruling 2026-12-11)
  covers voice-clean alone. It is never read here: a stale take, a misread, a missing line or a custody refusal is
  never waived;
- one narrator per episode: every narration line is the founder's take; a line read by another voice is a fill,
  refused;
- a take read against another text is refused: the line goes to pickups;
- an unrecorded line is a blocking refusal. Issue 37 waits for the next sitting, nothing fills it (founder ruling
  2026-12-10); other weeks: past 3 unrecorded lines the whole show falls back to Kokoro, labelled, which is a new
  screenplay with a Kokoro narrator, never a mixed one.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath, PureWindowsPath

SCHEMA = "omnibus-voicing/1"
PATH = Path("audio") / "voice.json"         # = studio.engine.narrator.MANIFEST (a test holds them equal)
SHA256 = re.compile(r"^[0-9a-f]{64}$")
BACKSLASH = chr(92)
TAKE_PART = re.compile(r"^(?!\.\.?$)[A-Za-z0-9._-]+$")   # a take's file or folder name: letters, digits, . _ -
IDENTITY_KEYS = ("engine", "voice", "speed", "pitch_shift_st")
LINE_KEYS = {"voice", "wav", "sha256", "text_sha256", "dur_s", "words"}
VOICE_KINDS = ("narration", "testimony")
JUDGED = ("kokoro", "orpheus", "human")     # = narrator.ENGINES
HUMAN = "human"
HUMAN_LINE_KEYS = LINE_KEYS | {"extent", "rescued"}
TAKES_ROOT = "c:/void-takes"                # the hub's custody root (C: only); compared case-insensitively
TAKES_DRIVE = "c:"                          # the drive the real (resolved) takes root must be on
WAITS_FOR_THE_NEXT_SITTING = (37,)          # docs/decisions/2026-12-10-issue-37-unrecorded-lines-wait-for-the-next-sitting.md
FALLBACK_AFTER = 3                          # recording hub decision 2026-12-04: past 3 unrecorded lines, all Kokoro


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def relative_inside(w: str) -> bool:
    """A path relative to the film folder that stays inside it, judged the same on every OS: absolute in neither the
    Windows nor the POSIX sense (``C:/x``, ``\\\\host\\x``, ``/x``) and no ``..`` part."""
    return not (PureWindowsPath(w).is_absolute() or PurePosixPath(w).is_absolute() or PureWindowsPath(w).drive
                or ".." in PurePosixPath(w.replace("\\", "/")).parts)


def take(man, wav: str) -> str:
    """Where a line's take is: ``<media>/<the wav's file name>`` when the manifest names its ``media`` root (E7 writes
    the WAVs there, outside the repo, as a ledger's ``media`` names its asset root), else ``wav`` itself, relative to
    the film folder. render.py joins it to the film folder either way (an absolute path stands alone)."""
    media = man.get("media") if isinstance(man, dict) else None
    if not (isinstance(media, str) and media.strip()):
        return wav
    return (PurePosixPath(media.strip().replace("\\", "/")) / PurePosixPath(wav.replace("\\", "/")).name).as_posix()


def _kind(ln: dict):
    """The engine's kind for a line: a v2 kind (vo, sot, read, signon, signoff) read through schema.ENGINE_LINE_KIND."""
    from studio.news.schema import ENGINE_LINE_KIND
    return ENGINE_LINE_KIND.get(ln.get("kind"), ln.get("kind"))


def _news_kind(ln: dict):
    """The line's own v2 kind, whether the screenplay states it or the engine's reading kept it (``news_kind``)."""
    return ln.get("news_kind") or ln.get("kind")


def voiced_lines(play: dict) -> list[dict]:
    """The lines a take must exist for: narration (v2 vo, signon, signoff) and testimony (v2 read), not an archival
    span (its clip's own sound) and never a v2 ``sot`` line: a sound bite is the speaker's own voice, played from its
    clip on the sot bus, so no synthesised take is ever made or required for it (bible v2 j)."""
    out = []
    for part in play.get("parts") or []:
        for ln in part.get("lines") or []:
            if _news_kind(ln) == "sot":
                continue
            if _kind(ln) in VOICE_KINDS and not (ln.get("archival_audio") and ln.get("clip")):   # render.archival_span
                out.append(ln)
    return out


def line_voice(play: dict, ln: dict) -> dict | None:
    """The cast voice that reads the line: its ``read_by``, else the narrator ``v-narrator`` for narration."""
    voices = {v.get("id"): v for v in (play.get("cast") or {}).get("voices") or [] if isinstance(v, dict)}
    vid = ln.get("read_by") or ("v-narrator" if _kind(ln) == "narration" else None)
    return voices.get(vid)


def judged(play: dict) -> bool:
    """Whether any voiced line is read by a judged engine (a film of test tones has no manifest to hold)."""
    return any((line_voice(play, ln) or {}).get("engine") in JUDGED for ln in voiced_lines(play))


def _posix(w: str) -> str:
    return w.strip().replace(BACKSLASH, "/")


def under_takes_root(w: str) -> bool:
    """A path under C:/void-takes (either slash, any case): every part below it a plain name (TAKE_PART), so no
    ``..`` and nothing a manifest could smuggle into a path or a page."""
    p = _posix(w)
    if not p.lower().startswith(TAKES_ROOT + "/"):
        return False
    parts = p[len(TAKES_ROOT) + 1:].split("/")
    return all(TAKE_PART.match(x) for x in parts)


def bare_name(w: str) -> bool:
    """A file name alone (TAKE_PART): no folder, no drive."""
    return bool(TAKE_PART.match(_posix(w)))


def take_custody_problems(where: str, *, in_git=None) -> list[str]:
    """Custody of a founder take (recording hub decision 2026-12-04; charter amendment 2026-12-10): the take as the
    engine reads it (``take``: the manifest's media joined to the record's file name) lives under C:/void-takes only.
    D: is refused by name (D: holds media, never takes), and so is any other place; ``in_git`` (a callable on the
    path, render.py passes a real check) refuses a take inside a git working copy, C:/void-takes included if it ever
    became one."""
    p = _posix(where)
    if PureWindowsPath(p).drive.lower() == "d:":
        return [f"{p} is on D:: under the founder-voice custody rule takes never go on D: (it holds media, not takes); "
                "a founder take lives on C: only (C:/void-takes)"]
    if not under_takes_root(p):
        return [f"{p} is not under C:/void-takes: a founder take lives there only (never in the repo, Actions or D:)"]
    if in_git is not None and in_git(p):
        return [f"{p} is inside a git working copy: a founder take never enters git"]
    return []


def is_human_record(man, rec) -> bool:
    """Whether a record is a founder take: its voice's ``voices`` entry says ``engine: "human"``."""
    voices = man.get("voices") if isinstance(man, dict) and isinstance(man.get("voices"), dict) else {}
    return isinstance(rec, dict) and (voices.get(rec.get("voice")) or {}).get("engine") == HUMAN


def line_problems(lid: str, rec, ident: dict | None, *, human: bool = False) -> list[str]:
    if not isinstance(rec, dict):
        return [f"lines.{lid} is an object"]
    out = []
    known = HUMAN_LINE_KEYS if human else LINE_KEYS
    extra = sorted(set(rec) - known)
    if extra:
        out.append(f"lines.{lid} has unknown keys {extra} (known: {sorted(known)})")
    if human:
        w = rec.get("wav")
        from studio.engine.narrator import AUDIO_EXTENSIONS
        if not (isinstance(w, str) and w.strip() and (bare_name(w) or under_takes_root(w))
                and w.strip().lower().endswith(AUDIO_EXTENSIONS)):
            out.append(f"lines.{lid}.wav is the founder take's bare file name or a path under C:/void-takes, an audio "
                       "file")
        ext = rec.get("extent")
        if ext is not None and not (isinstance(ext, dict) and _num(ext.get("start_s")) and _num(ext.get("end_s"))
                                    and 0 <= ext["start_s"] < ext["end_s"]
                                    and (not _num(rec.get("dur_s")) or ext["end_s"] <= rec["dur_s"] + 1e-3)):
            out.append(f"lines.{lid}.extent is {{start_s, end_s}} inside the take")
        if "rescued" in rec and not isinstance(rec["rescued"], bool):
            out.append(f"lines.{lid}.rescued is true or false")
    elif not (isinstance(rec.get("wav"), str) and rec["wav"].strip()) or not relative_inside(rec["wav"]):
        out.append(f"lines.{lid}.wav is the take's path relative to the film folder, inside it")
    for k in ("sha256", "text_sha256"):
        if not (isinstance(rec.get(k), str) and SHA256.match(rec[k])):
            out.append(f"lines.{lid}.{k} is a sha256 (64 hex)")
    dur = rec.get("dur_s")
    if not (_num(dur) and dur > 0):
        out.append(f"lines.{lid}.dur_s is the take's length in seconds")
        dur = None
    words = rec.get("words")
    if not (isinstance(words, list) and words):
        out.append(f"lines.{lid}.words lists the take's word timings")
    else:
        prev = 0.0
        for k, w in enumerate(words):
            if not (isinstance(w, dict) and isinstance(w.get("w"), str) and w["w"].strip()
                    and _num(w.get("start_s")) and _num(w.get("end_s"))):
                out.append(f"lines.{lid}.words[{k}] is {{w, start_s, end_s}}")
                break
            a, b = float(w["start_s"]), float(w["end_s"])
            if not (prev - 1e-6 <= a <= b) or (dur is not None and b > dur + 1e-3):
                out.append(f"lines.{lid}.words[{k}] is in order and inside the take ({a:g} to {b:g} s)")
                break
            prev = a
    if ident is not None:
        if rec.get("voice") is None:
            out.append(f"lines.{lid}.voice names the cast voice that voiced it")
    return out


def problems(man, play: dict, *, exists=None, read_sha=None, text_sha=None, in_git=None,
             resolve=None) -> list[str]:
    """Why the manifest cannot carry the plan, one line each ([] when it can). ``exists`` and ``read_sha`` take a
    take's path (``take``: under the manifest's ``media`` root, else relative to the film folder) (render.py passes file checks; a pure caller may pass None to skip them);
    ``text_sha`` hashes a line's text (narrator.sha256_text)."""
    if man is None:
        return [f"no voicing manifest at {PATH.as_posix()}: E7 voices every narration and reader line and writes it "
                f"(schema {SCHEMA}, studio/news/voicing_manifest.py)"]
    if not isinstance(man, dict):
        return [f"{PATH.as_posix()} is an object"]
    out = []
    if man.get("schema") != SCHEMA:
        out.append(f"{PATH.as_posix()} schema is {SCHEMA!r}, not {man.get('schema')!r}")
    voices = man.get("voices") if isinstance(man.get("voices"), dict) else None
    if voices is None:
        out.append(f"{PATH.as_posix()} voices is an object keyed by cast voice id")
        voices = {}
    if "media" in man and not (isinstance(man["media"], str) and man["media"].strip()):
        out.append(f"{PATH.as_posix()} media is the folder E7 wrote the takes to (a path), when it names one")
    lines = man.get("lines") if isinstance(man.get("lines"), dict) else None
    if lines is None:
        return out + [f"{PATH.as_posix()} lines is an object keyed by line id"]
    from studio.engine import narrator as NR      # identity() only: pure
    founder = human_narrator(play)
    if founder is not None:
        out += human_problems(man, play, exists=exists, read_sha=read_sha, text_sha=text_sha, in_git=in_git,
                              resolve=resolve)
    for ln in voiced_lines(play):
        lid = ln["id"]
        voice = line_voice(play, ln)
        if founder is not None and _kind(ln) == "narration":
            continue                                 # human_problems judged it: every narration line is the founder's
        eng = (voice or {}).get("engine")
        if isinstance(eng, str) and eng not in JUDGED and eng.strip().casefold() in JUDGED:
            out.append(f"{lid}: its voice's engine {eng!r} is spelled {eng.strip().casefold()!r}")
            continue
        if eng == HUMAN:
            # a founder line human_problems did not judge: the episode's narrator is not this voice (or the line is a
            # reading); refused, never skipped (one narrator per episode; the founder never reads a quote)
            nv = narrator_of(play) or {}
            out.append(f"{lid}: read by the founder's voice {voice.get('id')!r} in an episode narrated by "
                       f"{nv.get('id')!r} ({nv.get('engine')}): one narrator per episode, and the founder never reads "
                       "a quote")
            continue
        if eng not in JUDGED:
            continue
        rec = lines.get(lid)
        if rec is None:
            out.append(f"{lid}: not in the voicing manifest")
            continue
        p = line_problems(lid, rec, voice)
        if p:
            out += p
            continue
        if rec["voice"] != voice.get("id"):
            out.append(f"{lid}: voiced by {rec['voice']!r}, the screenplay reads it with {voice.get('id')!r}")
            continue
        want = NR.identity(voice)
        have = voices.get(rec["voice"]) or {}
        if {k: have.get(k) for k in IDENTITY_KEYS} != want:
            out.append(f"{lid}: {rec['voice']} was voiced as {have}, the cast voice is {want}: re-voice it")
            continue
        if text_sha is not None and rec["text_sha256"] != text_sha(ln.get("text") or ""):
            out.append(f"{lid}: its text changed since it was voiced")
            continue
        where = take(man, rec["wav"])
        if ln.get("wav") and Path(ln["wav"]).as_posix() not in (Path(rec["wav"]).as_posix(), Path(where).as_posix()):
            out.append(f"{lid}: the screenplay plays {ln['wav']}, the manifest voiced {where}")
            continue
        if exists is not None and not exists(where):
            out.append(f"{lid}: {where} is missing")
            continue
        if read_sha is not None and read_sha(where) != rec["sha256"]:
            out.append(f"{lid}: {where} is not the take the manifest records")
    return out


def apply(play: dict, man, *, words: bool = True) -> dict:
    """The screenplay with each voiced line's ``wav`` and measured ``words`` from the manifest, where the line states
    neither (the screenplay's own wins). Words become the engine's {w, t}: film time, the line's start plus the
    word's start in the take, so they are placed only once the line's start is final (``words=False`` places the take
    alone, before --fit-voices moves the lines). A manifest that is not an object of lines changes nothing."""
    lines = (man or {}).get("lines") if isinstance(man, dict) else None
    if not isinstance(lines, dict):
        return play
    out = dict(play, parts=[])
    for part in play.get("parts") or []:
        new = []
        for ln in part.get("lines") or []:
            rec = lines.get(ln.get("id"))
            if (_kind(ln) in VOICE_KINDS and _news_kind(ln) != "sot" and isinstance(rec, dict)
                    and not line_problems(ln["id"], rec, None, human=is_human_record(man, rec))):
                ln = dict(ln)
                if is_human_record(man, rec):
                    # a founder take: the manifest's take always, never a wav or words the screenplay states (PR #51
                    # review: a Kokoro WAV named on the line would play credited as the founder)
                    ln["wav"] = take(man, rec["wav"])
                    ln.pop("words", None)
                else:
                    ln.setdefault("wav", take(man, rec["wav"]))
                if words and not ln.get("words"):
                    t0 = float(ln.get("start_s") or 0.0)
                    ln["words"] = [{"w": w["w"], "t": round(t0 + float(w["start_s"]), 4)} for w in rec["words"]]
            new.append(ln)
        out["parts"].append(dict(part, lines=new) if "lines" in part else part)
    return out


# --------------------------------------------------------------------------
# The founder's read (P1): recorded takes from the recording hub
# --------------------------------------------------------------------------

def narrator_of(play: dict) -> dict | None:
    """The narrator cast voice, resolved as render.narrator_voice resolves it: the first narration line's ``read_by``,
    else ``v-narrator``. (The one-narrator lint, studio/news/lints.py, refuses a screenplay whose narration lines
    resolve to more than one narrator.)"""
    voices = {v.get("id"): v for v in (play.get("cast") or {}).get("voices") or [] if isinstance(v, dict)}
    for part in play.get("parts") or []:
        for ln in part.get("lines") or []:
            if _kind(ln) == "narration" and not ln.get("archival_audio"):
                return voices.get(ln.get("read_by") or "v-narrator")
    return voices.get("v-narrator")


def human_narrator(play: dict) -> dict | None:
    """The narrator cast voice (narrator_of) when it is the founder's read (engine ``human``), else None."""
    v = narrator_of(play)
    return v if (v or {}).get("engine") == HUMAN else None


def resolved_custody_problems(where: str, *, resolve, in_git=None) -> list[str]:
    """Custody of the file a take path really names (PR #51 review): ``resolve`` follows junctions and symbolic links
    (render.py passes Path.resolve(strict=True)); the real file must lie under the real C:/void-takes, on C:, and
    outside every git working copy. A path text under C:/void-takes that leads elsewhere is refused."""
    try:
        real = _posix(str(resolve(where)))
        root = _posix(str(resolve(TAKES_ROOT)))
    except (OSError, RuntimeError, ValueError) as e:
        return [f"{_posix(where)} cannot be resolved ({type(e).__name__}): a founder take is a real file under "
                "C:/void-takes"]
    if PureWindowsPath(root).drive.lower() != TAKES_DRIVE:
        return [f"C:/void-takes resolves to {root}, off C:: founder takes live on C: only"]
    if not real.casefold().startswith(root.casefold().rstrip("/") + "/"):
        return [f"{_posix(where)} resolves to {real}, outside C:/void-takes: a founder take lives there only"]
    if in_git is not None and in_git(real):
        return [f"{_posix(where)} resolves to {real}, inside a git working copy: a founder take never enters git"]
    return []


def unrecorded_problem(play: dict, lid: str, count: int) -> str:
    """Why an unrecorded narration line refuses the plan: issue 37 waits for the next sitting (nothing fills it);
    any other week records it, or past FALLBACK_AFTER unrecorded lines falls back to Kokoro as a whole show."""
    try:
        issue = int(play.get("issue"))
    except (TypeError, ValueError):
        issue = None
    if issue in WAITS_FOR_THE_NEXT_SITTING:
        return (f"{lid}: not recorded. Issue {issue} waits for the next sitting (founder ruling 2026-12-10): "
                "nothing fills it, no Kokoro line and no clone")
    tail = (f"{count} lines are unrecorded, past {FALLBACK_AFTER}: the whole show falls back to Kokoro, labelled "
            "(a new screenplay with a Kokoro narrator)" if count > FALLBACK_AFTER else
            "record it at the next sitting; a founder-read episode is never filled with another voice")
    return f"{lid}: not recorded: {tail}"


def human_problems(man, play: dict, *, exists=None, read_sha=None, text_sha=None, in_git=None,
                   resolve=None) -> list[str]:
    """narrator-takes-voiced for the founder's read: every narration line's record is a founder take (custody, its
    text, its file), and nothing fills a line the founder has not read. [] when the narrator is not human."""
    founder = human_narrator(play)
    if founder is None:
        return []
    if not isinstance(man, dict) or not isinstance(man.get("lines"), dict):
        return [f"no recorded takes: the founder's read needs {PATH.as_posix()} (schema {SCHEMA}) from the "
                "recording hub's export"]
    lines = man["lines"]
    voices = man.get("voices") if isinstance(man.get("voices"), dict) else {}
    if (voices.get(founder.get("id")) or {}).get("engine") != HUMAN:
        return [f"{PATH.as_posix()} voices.{founder.get('id')} is not a human read: these takes were not recorded "
                "by the founder, so none is credited as the founder's"]
    media = man.get("media")
    if media is not None and not (isinstance(media, str) and under_takes_root(_posix(media).rstrip("/") + "/x")):
        drive = PureWindowsPath(_posix(media)).drive.lower() if isinstance(media, str) else ""
        where = ("is on D:, and under the founder-voice custody rule takes never go on D: (it holds media, not takes)"
                 if drive == "d:" else "is not under C:/void-takes")
        return [f"{PATH.as_posix()} media {media!r} {where}: founder takes live under C:/void-takes only"]
    out, unrecorded = [], []
    for ln in voiced_lines(play):
        if _kind(ln) != "narration":
            continue
        lid = ln["id"]
        voice = line_voice(play, ln) or {}
        if voice.get("id") != founder.get("id"):
            out.append(f"{lid}: read by {voice.get('id')!r} ({voice.get('engine')}), not the founder: one narrator per "
                       "episode, and a founder-read episode's narration is never filled by another voice")
            continue
        rec = lines.get(lid)
        if rec is None:
            unrecorded.append(lid)
            continue
        if not is_human_record(man, rec) or rec.get("voice") != founder.get("id"):
            out.append(f"{lid}: its take is voiced by {rec.get('voice') if isinstance(rec, dict) else rec!r}, not "
                       "the founder's read")
            continue
        p = line_problems(lid, rec, founder, human=True)
        if p:
            out += p
            continue
        if text_sha is not None and rec["text_sha256"] != text_sha(ln.get("text") or ""):
            out.append(f"{lid}: the take was read against another text: refused, the line goes to pickups")
            continue
        where = take(man, rec["wav"])
        if ln.get("wav") and _posix(str(ln["wav"])).casefold() != _posix(where).casefold():
            out.append(f"{lid}: the screenplay names its own take {ln['wav']!r}, not the founder's {where}: a founder "
                       "line plays the manifest's take only")
            continue
        bad = take_custody_problems(where, in_git=in_git)
        if bad:
            out += [f"{lid}: {b}" for b in bad]
            continue
        if exists is not None and not exists(where):
            out.append(f"{lid}: {where} is missing")
            continue
        if resolve is not None:
            bad = resolved_custody_problems(where, resolve=resolve, in_git=in_git)
            if bad:
                out += [f"{lid}: {b}" for b in bad]
                continue
        if read_sha is not None and read_sha(where) != rec["sha256"]:
            out.append(f"{lid}: {where} is not the founder's take the manifest records")
    out += [unrecorded_problem(play, lid, len(unrecorded)) for lid in unrecorded]
    return out


def human_timing(man, play: dict) -> dict | None:
    """What render.py places a founder read by (RH-11's human timing): the session and each founder take's record,
    by line id. None when the narrator is not human or there are no takes."""
    if human_narrator(play) is None or not isinstance(man, dict) or not isinstance(man.get("lines"), dict):
        return None
    narr = {ln["id"] for ln in voiced_lines(play) if _kind(ln) == "narration"}
    rows = {lid: rec for lid, rec in man["lines"].items()
            if lid in narr and is_human_record(man, rec) and not line_problems(lid, rec, None, human=True)}
    return {"session": man.get("session") if isinstance(man.get("session"), dict) else {}, "lines": rows}
