"""Motion math at 30 fps for the bible's broadcast presets (spec 1.3):
flap, sweep, step, wipe, credits roll, and the title's typed-paper macro.

Every function here takes plain numbers (frame counts, pixel offsets,
crop windows) and is pure; the handful that also take a PIL Image do
nothing but composite/crop/paste pixels already typeset by Chromium
(`shoot.py`). No network, no subprocess, no browser: this module is the
"fast, no browser" half of the ticket, exercised by
`studio/tests/test_graphics_motion.py` on tiny synthetic fixtures.
"""

from __future__ import annotations

from dataclasses import dataclass

FPS = 30


def ms_to_frames(ms: float, fps: int = FPS) -> int:
    return max(1, round(ms / 1000 * fps))


# ---- flap: rows fall as half-cards, 180 ms each, staggered 400 ms -----

@dataclass(frozen=True)
class FlapTiming:
    row_index: int
    start_frame: int   # first frame where this row has begun falling
    fall_frames: int    # how many frames its 180 ms fall takes
    end_frame: int       # first frame where the whole card is seated


def flap_row_timing(row_index: int, *, row_gap_ms: float = 400, fall_ms: float = 180, fps: int = FPS) -> FlapTiming:
    start = round(row_index * row_gap_ms / 1000 * fps)
    fall = ms_to_frames(fall_ms, fps)
    return FlapTiming(row_index, start, fall, start + fall)


def flap_progress(frame: int, timing: FlapTiming) -> float:
    """0.0 before the row starts falling, 1.0 once seated, linear
    in-between (the easing curve itself is cosmetic and applied when the
    frame is rendered; the progress fraction is what the caller needs to
    decide how many degrees of rotateX to apply)."""
    if frame <= timing.start_frame:
        return 0.0
    if frame >= timing.end_frame:
        return 1.0
    return (frame - timing.start_frame) / timing.fall_frames


FLAP_REBOUND = 0.97   # spec 1.3: settles on one 3% rebound


def flap_scale(frame: int, timing: FlapTiming) -> float:
    """The card's projected height as a fraction of its full height (the
    CSS fold is ``rotateX(-90deg) -> 0`` about the card's top edge, so the
    projected height is ``sin(angle)``). The fall accelerates into the
    stop (gravity: progress squared), then one frame rebounds 3% before
    the card sits flat. 0 before it starts, 1 once seated."""
    import math
    if frame <= timing.start_frame:
        return 0.0
    if frame < timing.end_frame:
        p = (frame - timing.start_frame) / timing.fall_frames
        return math.sin(p * p * math.pi / 2)
    if frame == timing.end_frame + 1:
        return FLAP_REBOUND
    return 1.0


def flap_total_frames(n_rows: int, *, row_gap_ms: float = 400, fall_ms: float = 180, fps: int = FPS) -> int:
    """One more than the last row's own ``end_frame`` so the sequence
    includes a frame where every row has actually settled (``end_frame``
    itself is the first frame *at* full progress, per `flap_progress`)."""
    if n_rows <= 0:
        return 0
    last = flap_row_timing(n_rows - 1, row_gap_ms=row_gap_ms, fall_ms=fall_ms, fps=fps)
    return last.end_frame + 3   # landing frame, its one rebound frame, then seated


# ---- wipe: hard-edge reveal from the left, 240 ms -----------------------

def wipe_reveal_fraction(frame: int, *, duration_ms: float = 240, fps: int = FPS) -> float:
    """Fraction (0..1) of the lower third revealed by ``frame`` (0-based):
    linear, hard edge (no feather), clamped to [0, 1]."""
    total = ms_to_frames(duration_ms, fps)
    return max(0.0, min(1.0, (frame + 1) / total))


def wipe_frame_count(duration_ms: float = 240, fps: int = FPS) -> int:
    return ms_to_frames(duration_ms, fps)


# ---- step: a numeral lands whole on one frame, never counts up ---------

def step_frame_index(hold_frames: int) -> int:
    """`step` draws the final value from frame 0 through the whole hold:
    there is exactly one visible state, so the caller just repeats frame
    0's render ``hold_frames`` times. Kept as a function (not a constant)
    so a test can assert the semantic: it is always 0, regardless of
    hold length."""
    if hold_frames < 1:
        raise ValueError("a step graphic must hold at least one frame")
    return 0


# ---- sweep: constant angular velocity (the clock's second hand) --------

def sweep_angle(elapsed_s: float, *, degrees_per_second: float = 6.0) -> float:
    return (elapsed_s * degrees_per_second) % 360


# ---- credits roll: an integer crop, 3 px a frame ------------------------

def credits_crop_offsets(strip_height: int, viewport_height: int, *, px_per_frame: int = 3) -> list[int]:
    """The y-offset (top of the viewport window inside the tall strip) for
    each frame, 3 px higher than the last, stopping once the strip's last
    pixel has scrolled through. Integer only (no sub-pixel blur, so the
    roll "stays sharp" per spec 3.11)."""
    if strip_height < viewport_height:
        return [0]
    last = strip_height - viewport_height
    offsets = list(range(0, last + 1, px_per_frame))
    if offsets[-1] != last:
        offsets.append(last)
    return offsets


# ---- typed-paper macro: characters appear at the strike rate -----------

# ---- rostrum: a slow, held push on a static field (bible e: the locator) ---

def rostrum_frame_count(hold_s: float, fps: int = FPS) -> int:
    if hold_s <= 0:
        raise ValueError("a rostrum graphic must hold a positive number of seconds")
    return max(1, round(hold_s * fps))


def rostrum_progress(t_s: float, *, push_start_s: float, push_end_s: float) -> float:
    """0.0 before `push_start_s`, 1.0 from `push_end_s` on, smoothstep-eased in between: a slow push, never a
    snap (bible i: the locator's rostrum push runs 1.0 to 2.5 s into the shot)."""
    if push_end_s <= push_start_s:
        raise ValueError("a rostrum push needs push_end_s > push_start_s")
    if t_s <= push_start_s:
        return 0.0
    if t_s >= push_end_s:
        return 1.0
    p = (t_s - push_start_s) / (push_end_s - push_start_s)
    return p * p * (3 - 2 * p)


def rostrum_scale(t_s: float, *, push_start_s: float, push_end_s: float, zoom_from: float = 1.0,
                   zoom_to: float = 1.08) -> float:
    """The centred crop's scale at `t_s` seconds in: `zoom_from` held, easing to `zoom_to`, then held."""
    if zoom_to <= zoom_from:
        raise ValueError("a rostrum push zooms in: zoom_to must be greater than zoom_from")
    p = rostrum_progress(t_s, push_start_s=push_start_s, push_end_s=push_end_s)
    return zoom_from + (zoom_to - zoom_from) * p


def typed_paper_frame_count(rows: list[str], rate_cps: float, *, row_gap_frames: int = 0, fps: int = FPS) -> int:
    """Total frames for every row to finish striking, rows typed one after
    another (each row starts once the previous row's text is complete)."""
    import math
    total = 0
    for row in rows:
        total += max(1, math.ceil(len(row) / rate_cps * fps)) + row_gap_frames
    return max(1, total)


# ===========================================================================
# v2 information graphics (design/spec-info-graphics.md section 2.4): the
# house grammar. A fact rises in after the cut and settles out before the
# next; a voice's label ink-reveals; a located place is marked. Ink &
# Momentum's tiers and curves, the values design/tokens.css declares.
# ===========================================================================

def cubic_bezier(x1: float, y1: float, x2: float, y2: float):
    """CSS ``cubic-bezier(x1, y1, x2, y2)`` as a function of progress 0..1 (x solved by bisection, so it is
    exact to well under a pixel at any size this programme draws)."""
    def bez(t: float, a: float, b: float) -> float:
        return 3 * a * (1 - t) ** 2 * t + 3 * b * (1 - t) * t ** 2 + t ** 3

    def ease(p: float) -> float:
        if p <= 0:
            return 0.0
        if p >= 1:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if bez(mid, x1, x2) < p:
                lo = mid
            else:
                hi = mid
        return bez((lo + hi) / 2, y1, y2)
    return ease


EASE_CINEMATIC = cubic_bezier(0.22, 1, 0.36, 1)   # --ease-cinematic: the rise
EASE_OUT = cubic_bezier(0.16, 1, 0.3, 1)          # --ease-out: the ink reveal
EASE_WHIP = cubic_bezier(0.25, 0, 0, 1)           # --ease-whip: the settle-out


def spring_snappy(p: float) -> float:
    """--spring-snappy, ``linear(0 0%, 0.41 12.7%, 0.71 27.1%, 0.91 39.7%, 1.02 50.2%, 1 100%)``."""
    stops = ((0.0, 0.0), (0.127, 0.41), (0.271, 0.71), (0.397, 0.91), (0.502, 1.02), (1.0, 1.0))
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    for (x0, y0), (x1, y1) in zip(stops, stops[1:]):
        if p <= x1:
            return y0 + (y1 - y0) * (p - x0) / (x1 - x0)
    return 1.0


DUR_MORPH = 0.360       # --dur-morph: the rise
DUR_FAST = 0.160        # --dur-fast: the settle-out
DUR_NORMAL = 0.240      # --dur-normal: the ink reveal, the ring, the country names
LINE_STAGGER = 0.060    # each line of a card follows the one before by 60 ms
RISE_PX, LINE_RISE_PX = 12, 8
LABEL_HOLD_S, LABEL_EXIT_S = 2.0, 0.75   # A42, unchanged: the label holds 2.0 s, then folds over 0.75 s
CUT_CLEAR_S = 0.4       # spec 1: 12 frames clear of a cut either side
SLATE_HOLD_MAX_S = 4.0  # spec 3: a slate holds at most 4 s (rise start to settle-out start)
MIN_SHOT_S = 2.4        # spec 1: a shorter shot carries no v2 graphic


def _clamp01(x: float) -> float:
    return 0.0 if x <= 0 else 1.0 if x >= 1 else x


@dataclass(frozen=True)
class CardState:
    """One frame of a card (slate, super or strip): the plate's opacity and lift, each line's, and how much of
    the dot label is open (0..1)."""
    plate_alpha: float
    plate_dy: float
    lines: tuple[tuple[float, float], ...]    # (alpha, dy) per line, dy including the plate's own lift
    label_open: float                         # how much of the label is revealed; it fades with the plate


def settle_frames(fps: int = FPS) -> int:
    return ms_to_frames(DUR_FAST * 1000, fps)


def card_state(frame: int, n_frames: int, n_lines: int, *, label_at_s: float | None = None,
               fps: int = FPS) -> CardState:
    """`rise`, then hold, then `settle-out` over the clip's last frames (the last frame is fully gone, so the
    clip ends clear). The plate fades in from 0 and rises 12 px over --dur-morph on --ease-cinematic; line i
    follows i x 60 ms later, rising 8 px; a label opens left to right from `label_at_s` over --dur-normal on
    --ease-out, holds A42's 2.0 s and folds back over 0.75 s. Opacity multiplies down the tree, as CSS's does."""
    if n_frames < 1 or n_lines < 1:
        raise ValueError("a card has at least one frame and one line")
    t = frame / fps
    k = settle_frames(fps)
    out = 1.0
    if frame >= n_frames - k:
        out = 1.0 - EASE_WHIP(_clamp01((frame - (n_frames - k) + 1) / k))
    p = EASE_CINEMATIC(_clamp01(t / DUR_MORPH))
    plate_dy = RISE_PX * (1 - p)
    lines = []
    for i in range(n_lines):
        q = EASE_CINEMATIC(_clamp01((t - LINE_STAGGER * i) / DUR_MORPH))
        lines.append((p * q * out, plate_dy + LINE_RISE_PX * (1 - q)))
    label = 0.0
    if label_at_s is not None:
        opened = EASE_OUT(_clamp01((t - label_at_s) / DUR_NORMAL))
        fold_at = label_at_s + DUR_NORMAL + LABEL_HOLD_S
        folded = EASE_OUT(_clamp01((t - fold_at) / LABEL_EXIT_S))
        label = opened * (1 - folded)
    return CardState(plate_alpha=p * out, plate_dy=plate_dy, lines=tuple(lines), label_open=label)


LABEL_OPEN_S = DUR_MORPH   # spec 7: the slate is at rest 11 frames after its rise begins, and the label opens


@dataclass(frozen=True)
class MarkState:
    ring_alpha: float
    ring_scale: float
    label_alpha: float
    label_dy: float
    countries_alpha: float


ROSTRUM_ZOOM = 1.08     # the locator's push (compose.rostrum_frames' default): the settled frame is 1.08x the map
MARK_S = DUR_NORMAL + DUR_MORPH + DUR_NORMAL   # ring, then the hero label's rise, then the country names


def mark_state(t_s: float, *, mark_at_s: float) -> MarkState:
    """`mark` (spec 2.4): once the rostrum's push has settled, the chrome ring scales 0.6 to 1 on
    --spring-snappy over 240 ms, then the hero label rises (12 px over --dur-morph), then the country names
    fade in over 240 ms."""
    r = _clamp01((t_s - mark_at_s) / DUR_NORMAL)
    q = EASE_CINEMATIC(_clamp01((t_s - mark_at_s - DUR_NORMAL) / DUR_MORPH))
    c = _clamp01((t_s - mark_at_s - DUR_NORMAL - DUR_MORPH) / DUR_NORMAL)
    return MarkState(ring_alpha=1.0 if t_s >= mark_at_s else 0.0, ring_scale=0.6 + 0.4 * spring_snappy(r),
                     label_alpha=q, label_dy=RISE_PX * (1 - q), countries_alpha=c)


V2_CARD_SUBTYPES = ("lower_third", "sot_super", "brief_strip")


def _cuts(shots: list[dict]) -> list[float] | None:
    """Every cut a part's shots make (each shot's start and end), or None when its shots are not timed."""
    out = set()
    for sh in shots:
        if not isinstance(sh, dict) or sh.get("start_s") is None:
            return None
        start = float(sh["start_s"])
        if sh.get("dur_s") is not None:
            end = start + float(sh["dur_s"])
        elif sh.get("end_s") is not None:
            end = float(sh["end_s"])
        else:
            return None
        out.update((round(start, 4), round(end, 4)))
    return sorted(out)


def overlay_timing_problems(play: dict) -> list[str]:
    """Spec 1's rule, the restyle ticket's lint: a v2 card (a slate, an SOT super, a brief strip) starts at least
    12 frames after the cut before it and is gone at least 12 frames before the cut after it; a slate or super
    sits inside one shot of 2.4 s or more, and a slate holds at most 4 s. A brief strip may run across its
    brief's cuts, but never begins or ends within 12 frames of one. Parts whose shots carry no times are not
    judged here (nothing to measure against)."""
    out = []
    eps = 1e-6
    for part in play.get("parts") or []:
        if not isinstance(part, dict):
            continue
        cuts = _cuts(part.get("shots") or [])
        if not cuts:
            continue
        for x in part.get("text") or []:
            if not (isinstance(x, dict) and x.get("kind") == "graphic" and x.get("subtype") in V2_CARD_SUBTYPES):
                continue
            if x.get("start_s") is None or x.get("end_s") is None:
                continue
            s, e, gid = float(x["start_s"]), float(x["end_s"]), x.get("id")
            # Either side of a cut: a card that begins just before one would rise across it, and one that ends just
            # after one would settle across it; both share a frame boundary with the retro grammar.
            near = [c for c in cuts if abs(c - s) < CUT_CLEAR_S - eps]
            if near:
                out.append(f"{gid}: starts {abs(s - near[0]):.2f} s from the cut at {near[0]:g} s; a v2 graphic starts "
                           f"at least {CUT_CLEAR_S} s (12 frames) clear of a cut")
            near = [c for c in cuts if abs(c - e) < CUT_CLEAR_S - eps]
            if near:
                out.append(f"{gid}: ends {abs(e - near[0]):.2f} s from the cut at {near[0]:g} s; it must be gone "
                           f"at least {CUT_CLEAR_S} s (12 frames) clear of a cut")
            if x["subtype"] in ("lower_third", "sot_super"):
                inside = [c for c in cuts if s + eps < c < e - eps]
                if inside:
                    out.append(f"{gid}: runs across the cut at {inside[0]:g} s; a {x['subtype']} sits inside one shot")
                before = [c for c in cuts if c <= s + eps]
                after = [c for c in cuts if c >= e - eps]
                if before and after and after[0] - before[-1] < MIN_SHOT_S - eps:
                    out.append(f"{gid}: its shot is {after[0] - before[-1]:.2f} s; a shot under {MIN_SHOT_S} s "
                               "carries no v2 graphic")
            if x["subtype"] == "lower_third" and e - s > SLATE_HOLD_MAX_S + DUR_FAST + eps:
                out.append(f"{gid}: holds {e - s:.2f} s; a slate holds at most {SLATE_HOLD_MAX_S} s")
    return out
