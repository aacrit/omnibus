# Net-new in omnibus (C8, issue 33): the engine's media roots, configurable by environment.
# P1 follow-up 8 (2026-12-11): the default root a run resolves media to is C:/omnibus-media, never D:
# (docs/decisions/2026-12-11-omnibus-media-on-c-only-d-off.md).
"""Where the media live on this machine.

An episode's committed JSON names its media where the laptop used to keep them, under one root
(``D:/omnibus-media``: the screenplay's ``ledgers.*.media``, its music cues' ``wav``, the voicing manifest's
``media``). The media never enter git, so a machine that keeps them elsewhere (the GitHub Actions runner of
``.github/workflows/episode-draft.yml``, or this laptop since the founder's 2026-12-11 ruling) says where with
``OMNIBUS_MEDIA_ROOT``; every path under the replaced root then reads under that root instead, with the same
sub-path. ``OMNIBUS_MEDIA_ROOT_FROM`` names the root being replaced (default ``D:/omnibus-media``).

Unset, a run still resolves media under ``DEFAULT_TO`` (``C:/omnibus-media``), not the laptop's old D: root: D:
stands refused while the decision above stands, so nothing should read or write it without saying so explicitly.
Only an absolute path that starts with the replaced root (case-insensitive, either slash) moves; a relative path, a
path under any other root and every non-path string stay as written. A root that resolves to D: (``OMNIBUS_MEDIA_ROOT``
set to one, any case, either slash, or drive-relative) is refused outright. Nothing is written back to a committed
file.
"""
from __future__ import annotations

import os
import re

DEFAULT_FROM = "D:/omnibus-media"
DEFAULT_TO = "C:/omnibus-media"
D_DRIVE_DECISION = "docs/decisions/2026-12-11-omnibus-media-on-c-only-d-off.md"


def _norm(s: str) -> str:
    return s.replace("\\", "/").rstrip("/")


def _strip_device_prefix(s: str) -> str:
    """``s`` with a leading extended-length/device prefix stripped, as studio/engine/render.py's ``drive_letter``
    does for the backslash form; by the time this runs ``s`` has already gone through ``_norm``, so the prefix is
    always the forward-slash form ``//?/`` or ``//./`` (pure)."""
    return s[4:] if s[:4] in ("//?/", "//./") else s


def _refuse_if_d(to: str) -> None:
    """Raise when ``to`` (what a run would resolve media under) names D:, in any case, either slash,
    drive-relative, an extended-length/device path (``\\\\?\\D:\\...``), or a UNC admin share for D:
    (``\\\\host\\D$``, any host) (pure: raises, writes nothing)."""
    s = _strip_device_prefix(to)
    if re.match(r"^[Dd]:", s):
        raise ValueError(f"OMNIBUS_MEDIA_ROOT resolves to {to}, on D:, refused while {D_DRIVE_DECISION} stands "
                          "(D: is not read or written until a new drive arrives, or the cable or port is proven)")
    if re.match(r"^//[^/]+/[Dd]\$(?:/|$)", s):
        raise ValueError(f"OMNIBUS_MEDIA_ROOT resolves to {to}, an admin share for D:, refused while "
                          f"{D_DRIVE_DECISION} stands (D: is not read or written until a new drive arrives, or "
                          "the cable or port is proven)")


def roots(env=None) -> tuple[str, str]:
    """(the replaced root, the root it reads under) normalised to forward slashes. Unset, the root it reads under
    defaults to ``DEFAULT_TO``, never the laptop's old D: root."""
    env = os.environ if env is None else env
    to = _norm(str(env.get("OMNIBUS_MEDIA_ROOT") or "").strip() or DEFAULT_TO)
    frm = _norm(str(env.get("OMNIBUS_MEDIA_ROOT_FROM") or "").strip() or DEFAULT_FROM)
    _refuse_if_d(to)
    return frm, to


def remap(value, env=None):
    """``value`` read under this machine's media root: a string under the replaced root gets the new root, with the
    same sub-path (forward slashes); anything else is returned unchanged."""
    if not isinstance(value, str):
        return value
    frm, to = roots(env)
    s = value.replace("\\", "/")
    low, flow = s.lower(), frm.lower()
    if low.rstrip("/") == flow:
        return to
    if low.startswith(flow + "/"):
        return to + s[len(frm):]
    return value


def remap_tree(doc, env=None):
    """``doc`` (parsed JSON) with every string under the replaced root remapped (``remap``); a new structure, the
    input untouched. Keys are never changed."""
    roots(env)  # resolved once up front so a refused root (D:) raises before any value is touched

    def walk(x):
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v) for v in x]
        return remap(x, env)

    return walk(doc)


def rights_dir(film, env=None) -> str:
    """T9c: the folder a film's rights-ledger media live in on this machine: its screenplay's ``ledgers.rights.media``
    read under this machine's root, else the rights ledger's own folder (the engine's load_ledgers reading)."""
    import json
    from pathlib import Path
    film = Path(film)
    ref = (json.loads((film / "screenplay.json").read_text(encoding="utf-8")).get("ledgers") or {}).get("rights")
    if isinstance(ref, dict) and ref.get("media"):
        media = _norm(remap(ref["media"], env))
        absolute = media.startswith("/") or (len(media) > 1 and media[1] == ":")    # POSIX or a drive, on any OS
        return media if absolute else _norm(str(film / media))
    path = film / (ref if isinstance(ref, str) else (ref or {}).get("path", "rights-ledger.json"))
    return _norm(str(path.parent))


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "rights-dir":
        print(rights_dir(sys.argv[2]))
        raise SystemExit(0)
    print("usage: python -m studio.engine.mediaroot rights-dir <film>", file=sys.stderr)
    raise SystemExit(2)
