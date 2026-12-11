"""Pixel compositing: turns static, Chromium-typeset PNGs into a 30 fps
motion sequence per the bible's presets, using `motion.py`'s and
`layout.py`'s timing math. PIL/numpy only, no browser, no ffmpeg;
`studio/tests/test_graphics_compose.py` exercises it on tiny synthetic
images so the gate never opens a real screenshot.

Every preset is a generator: frames stream to the encoder one at a time
and a long sequence (the credits roll is about a thousand 1080p frames)
is never held in memory.
"""

from __future__ import annotations

import io
import math
from typing import Iterator

from PIL import Image

from . import layout
from . import motion

Box = tuple[int, int, int, int]   # x, y, width, height in frame pixels


def load_rgba(png_bytes: bytes) -> Image.Image:
    return Image.open(io.BytesIO(png_bytes)).convert("RGBA")


def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def blank_like(img: Image.Image) -> Image.Image:
    return Image.new("RGBA", img.size, (0, 0, 0, 0))


def _crop(img: Image.Image, box: Box) -> Image.Image:
    x, y, w, h = box
    return img.crop((x, y, x + w, y + h))


def mean_abs_diff(a: Image.Image, b: Image.Image, *, exclude: list[Box] | None = None) -> float:
    """The week-32 regression metric: mean absolute per-channel RGB
    difference (0..255) over every pixel outside the `exclude` boxes."""
    import numpy as np
    if a.size != b.size:
        raise ValueError(f"sizes differ: {a.size} vs {b.size}")
    x = np.asarray(a.convert("RGB"), dtype=np.int16)
    y = np.asarray(b.convert("RGB"), dtype=np.int16)
    keep = np.ones(x.shape[:2], dtype=bool)
    for bx, by, bw, bh in exclude or []:
        keep[max(0, by):by + bh, max(0, bx):bx + bw] = False
    if not keep.any():
        raise ValueError("the exclusions cover the whole frame")
    return float(np.abs(x - y)[keep].mean())


# ---- step: hold the typeset frame, never counts up ------------------------

def step_frames(static: Image.Image, hold_frames: int) -> Iterator[Image.Image]:
    motion.step_frame_index(hold_frames)  # asserts hold_frames >= 1
    for _ in range(hold_frames):
        yield static


# ---- wipe: hard-edge reveal from the left, across the lower third ------

def wipe_frames(static: Image.Image, box: Box, *, duration_ms: float = 240,
                fps: int = motion.FPS) -> Iterator[Image.Image]:
    """The edge travels across `box` (the lower third's own bounding box,
    dot label included), left to right, linear, hard edge; pixels right of
    the edge are transparent. The last wipe frame shows the whole box."""
    x0, _, w, _ = box
    n = motion.wipe_frame_count(duration_ms, fps)
    for i in range(n):
        edge = x0 + round(w * motion.wipe_reveal_fraction(i, duration_ms=duration_ms, fps=fps))
        frame = blank_like(static)
        if edge > 0:
            frame.paste(static.crop((0, 0, edge, static.height)), (0, 0))
        yield frame


# ---- flap: each row falls as a half card, 180 ms, rows 400 ms apart ----

def flap_frames(base: Image.Image, full: Image.Image, rows: list[tuple[Box, Box]], *, hold_frames: int,
                row_gap_ms: float = 400, fall_ms: float = 180, fps: int = motion.FPS) -> Iterator[Image.Image]:
    """`base` is the page without its rows (head, ladder, rung labels and
    any untitled rung); `full` the same page with every row typeset.
    `rows` gives, per board row, the flap card's box and the outlet
    name's box (both measured from the page's own `.brow` elements). Each
    card falls from its top edge (`rotateX(-90deg) -> 0`, projected
    height `motion.flap_scale`), the outlet name cuts in as its card
    seats, and the seated page then holds `hold_frames`."""
    timings = [motion.flap_row_timing(i, row_gap_ms=row_gap_ms, fall_ms=fall_ms, fps=fps) for i in range(len(rows))]
    total = motion.flap_total_frames(len(rows), row_gap_ms=row_gap_ms, fall_ms=fall_ms, fps=fps)
    cards = [(_crop(full, card), card, _crop(full, outlet), outlet) for card, outlet in rows]
    frame = base.copy()
    for f in range(total):
        frame = base.copy()
        for (card_img, (x, y, w, h), outlet_img, outlet_box), timing in zip(cards, timings):
            scale = motion.flap_scale(f, timing)
            if scale <= 0:
                continue
            if scale >= 1:
                frame.alpha_composite(card_img, (x, y))
            else:
                squashed = card_img.resize((w, max(1, round(h * scale))))
                frame.alpha_composite(squashed, (x, y))
            if f >= timing.end_frame:
                frame.alpha_composite(outlet_img, (outlet_box[0], outlet_box[1]))
        yield frame
    for _ in range(hold_frames):
        yield frame


# ---- sweep: the clock's hands, constant angular velocity ---------------

def rotate_layer(layer: Image.Image, angle: float, pivot: tuple[int, int]) -> Image.Image:
    """`layer` is a transparent hand typeset at rotate(0) (pointing to 12);
    returns it turned `angle` degrees clockwise about `pivot`. Rotated in
    premultiplied alpha, so a hand's antialiased edge never picks up a
    dark fringe from its transparent neighbours."""
    if angle % 360 == 0:
        return layer
    return layer.convert("RGBa").rotate(-angle, center=pivot, resample=Image.BICUBIC).convert("RGBA")


def clock_dial_frames(base: Image.Image, hour: Image.Image, minute: Image.Image, angles: list[dict[str, float]],
                      pivot: tuple[int, int]) -> Iterator[Image.Image]:
    """The dial layer: frame, field, dial, ticks, wordmark and date, with
    the hour and minute hands turned to each frame's time."""
    for a in angles:
        frame = base.copy()
        frame.alpha_composite(rotate_layer(hour, a["hour"], pivot))
        frame.alpha_composite(rotate_layer(minute, a["minute"], pivot))
        yield frame


def second_hand_frames(hand: Image.Image, angles: list[float], pivot: tuple[int, int]) -> Iterator[Image.Image]:
    """The separate, transparent second-hand layer (hub included, over the
    hand), turned to `angles[i]` on frame i."""
    for angle in angles:
        yield rotate_layer(hand, angle, pivot)


# ---- rostrum: a slow, centred push on a static field (bible i: the locator) ---

def rostrum_frames(static: Image.Image, *, hold_s: float, push_start_s: float, push_end_s: float,
                    zoom_from: float = 1.0, zoom_to: float = 1.08, fps: int = motion.FPS) -> Iterator[Image.Image]:
    """`static` held at `zoom_from` until `push_start_s`, eased to a centred crop at `zoom_to` by `push_end_s`
    (bible i: 1.0 to 2.5 s into the shot), held at `zoom_to` for the rest of `hold_s`. The crop is always centred
    and always inside the frame's own edges, so the field's border never shows a seam; never a globe, 3D or
    relief move (bible i), just a push."""
    if push_end_s > hold_s:
        raise ValueError(f"the push ends at {push_end_s} s, past the shot's {hold_s} s hold")
    n = motion.rostrum_frame_count(hold_s, fps)
    w, h = static.size
    for i in range(n):
        scale = motion.rostrum_scale(i / fps, push_start_s=push_start_s, push_end_s=push_end_s,
                                      zoom_from=zoom_from, zoom_to=zoom_to)
        if scale <= 1.0:
            yield static
            continue
        cw, ch = w / scale, h / scale
        x0, y0 = (w - cw) / 2, (h - ch) / 2
        yield static.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


# ---- v2 cards: rise, hold, settle-out (design/spec-info-graphics.md 2.4) ----

def _with_alpha(layer: Image.Image, alpha: float) -> Image.Image:
    if alpha >= 1.0:
        return layer
    a = layer.getchannel("A").point(lambda v: round(v * max(0.0, alpha)))
    out = layer.copy()
    out.putalpha(a)
    return out


def _shifted(layer: Image.Image, dy: float) -> Image.Image:
    """`layer` moved down `dy` pixels (whole pixels: a card's lift is 12 px, so a step a frame reads as motion,
    and no resample softens the type)."""
    d = round(dy)
    if d == 0:
        return layer
    out = blank_like(layer)
    out.paste(layer, (0, d))
    return out


def card_frames(plate: Image.Image, lines: list[Image.Image], *, n_frames: int, label: Image.Image | None = None,
                label_box: Box | None = None, label_at_s: float | None = None,
                fps: int = motion.FPS) -> Iterator[Image.Image]:
    """A v2 card from its layers (each a full transparent frame, shot apart by render.py): the plate (with the
    dot), each line in order, and the dot label. Per frame, `motion.card_state` gives the plate's and each
    line's opacity and lift and how far the label is open; the label opens left to right across `label_box`
    (the ink reveal). The last frame is clear."""
    if label is not None and (label_box is None or label_at_s is None):
        raise ValueError("a labelled card needs the label's box and the time it opens")
    for f in range(n_frames):
        st = motion.card_state(f, n_frames, len(lines), label_at_s=label_at_s if label is not None else None,
                               fps=fps)
        frame = blank_like(plate)
        if st.plate_alpha > 0:
            frame.alpha_composite(_shifted(_with_alpha(plate, st.plate_alpha), st.plate_dy))
        for layer, (alpha, dy) in zip(lines, st.lines):
            if alpha > 0:
                frame.alpha_composite(_shifted(_with_alpha(layer, alpha), dy))
        if label is not None and st.label_open > 0 and st.plate_alpha > 0:
            x, y, w, h = label_box
            right = x + round(w * st.label_open)
            if right > x:
                part = blank_like(label)
                part.paste(label.crop((x, 0, right, label.height)), (x, 0))
                frame.alpha_composite(_with_alpha(part, st.plate_alpha))
        yield frame


# ---- v2 locator: the rostrum push, then the mark ---------------------------

def locator_frames(base: Image.Image, ring: Image.Image, hero: Image.Image, countries: Image.Image,
                   fixed: Image.Image, *, ring_centre: tuple[float, float], hold_s: float, push_start_s: float,
                   push_end_s: float, zoom_to: float = motion.ROSTRUM_ZOOM,
                   fps: int = motion.FPS) -> Iterator[Image.Image]:
    """The locator (spec 5): the map cuts in and the rostrum pushes (centred crop, `rostrum_frames`' math); once
    the push has settled, `mark` (`motion.mark_state`): the ring scales in about the hero, the hero's name
    rises, the country names fade in. The marks are laid on the map before the crop, so they ride the push.
    `fixed` (the scale bar and source line) is laid on after the crop, with the country names: it stays on
    title-safe, and the bar (typeset for the pushed frame) is only shown once it is true."""
    if push_end_s > hold_s:
        raise ValueError(f"the push ends at {push_end_s} s, past the shot's {hold_s} s hold")
    n = motion.rostrum_frame_count(hold_s, fps)
    w, h = base.size
    cx, cy = ring_centre
    for i in range(n):
        t = i / fps
        m = motion.mark_state(t, mark_at_s=push_end_s)
        frame = base.copy()
        if m.countries_alpha > 0:
            frame.alpha_composite(_with_alpha(countries, m.countries_alpha))
        if m.ring_alpha > 0:
            if m.ring_scale >= 0.999:
                frame.alpha_composite(ring)
            else:
                r = 40
                x0, y0 = round(cx) - r, round(cy) - r
                patch = ring.crop((x0, y0, x0 + 2 * r, y0 + 2 * r))
                size = max(1, round(2 * r * m.ring_scale))
                small = patch.resize((size, size), Image.LANCZOS)
                frame.alpha_composite(small, (round(cx - size / 2), round(cy - size / 2)))
        if m.label_alpha > 0:
            frame.alpha_composite(_shifted(_with_alpha(hero, m.label_alpha), m.label_dy))
        scale = motion.rostrum_scale(t, push_start_s=push_start_s, push_end_s=push_end_s, zoom_to=zoom_to)
        if scale > 1.0:
            cw, ch = w / scale, h / scale
            x0, y0 = (w - cw) / 2, (h - ch) / 2
            frame = frame.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))
        if m.countries_alpha > 0:
            frame.alpha_composite(_with_alpha(fixed, m.countries_alpha))
        yield frame


# ---- credits roll: integer crop, 3 px a frame ---------------------------

def credits_roll_frames(strip: Image.Image, viewport_height: int, *, px_per_frame: int = 3) -> Iterator[Image.Image]:
    w, full_h = strip.size
    for y in motion.credits_crop_offsets(full_h, viewport_height, px_per_frame=px_per_frame):
        yield strip.crop((0, y, w, y + viewport_height))


# ---- typed-paper macro: a character at a time, at the strike rate -----

def typed_paper_frames(full: Image.Image, rows: list[str], row_boxes: list[Box], advances: list[list[float]],
                        rate_cps: float, *, total_s: float, platen_s: float = 0.060,
                        fps: int = motion.FPS) -> Iterator[Image.Image]:
    """`full` is the paper with every row struck. Row i's characters land
    one by one at `rate_cps`, rows in turn with a `platen_s` step between
    them (`layout.typed_chars_at`); `advances[i][k]` is the measured right
    edge (frame x) of row i's character k, so the revealed width is the
    glyphs actually struck, never an estimate. Unstruck paper is the
    paper's own ground (sampled from `full`), so the whole frame stays
    paper. Runs `total_s` (the declared print window)."""
    if len(rows) != len(row_boxes) or len(rows) != len(advances):
        raise ValueError("rows, row_boxes and advances must align")
    for row, adv in zip(rows, advances):
        if len(adv) != len(row):
            raise ValueError(f"row {row!r} has {len(row)} characters but {len(adv)} measured advances")
    end_s = layout.typed_strike_end_s(rows, rate_cps, platen_s=platen_s)
    if end_s > total_s + 1e-9:
        raise ValueError(f"the strikes end at {end_s:.2f} s, after the {total_s} s window")
    ground = Image.new("RGBA", full.size, full.getpixel((2, 2)))
    n = max(1, math.ceil(round(total_s * fps, 6)))
    for f in range(n):
        shown = layout.typed_chars_at(rows, rate_cps, f / fps, platen_s=platen_s)
        frame = ground.copy()
        for k, (x, y, w, h), adv in zip(shown, row_boxes, advances):
            if k <= 0:
                continue
            right = round(adv[k - 1])
            if right > x:
                frame.paste(full.crop((x, y, right, y + h)), (x, y))
        yield frame
