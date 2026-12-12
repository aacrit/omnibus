"""The locator's land: a vendored, simplified subset of Natural Earth 1:10m (public domain), and the pure geometry
that puts it on a regional plate carree (design/spec-info-graphics.md section 5).

The file `studio/graphics/geodata/ne_10m_locator.json` is derived, never hand-edited, from three Natural Earth
1:10m GeoJSON files (`ne_10m_land`, `ne_10m_admin_0_countries`, `ne_10m_admin_0_boundary_lines_land`) at the
nvkelso/natural-earth-vector commit pinned in `SOURCE` below, each checked against its sha256 before it is read.
Rebuild it with

    python -m studio.graphics.geodata build --src <dir holding the three files>

The derivation is stated in the file's own `provenance` block: every ring and line is simplified with
Douglas-Peucker at `TOLERANCE_DEG` and its coordinates stored as integers of `1 / Q` degree, delta-encoded. That
keeps the whole world's land, coast, countries and land borders inside lint-size's 5 MB per file while holding
the outline to about half a kilometre, finer than one pixel on any locator wider than 20 degrees of longitude.
No shape here is traced by hand: a locator draws only what this file holds.

Nothing in this module opens a browser; `studio/tests/test_graphics_v2_info.py` covers it.

Land borders keep Natural Earth's FEATURECLA. The locator draws only `International boundary (verify)` lines;
a disputed line, a line of control, an indefinite or unrecognised frontier, a lease or overlay limit is held in
the file but never drawn as a border (a dashed line there would assert one).
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

VENDORED = Path(__file__).resolve().parent / "geodata" / "ne_10m_locator.json"
SCHEMA = "omnibus.locator-geodata/2"
DRAWN_BORDER = "International boundary (verify)"   # the one FEATURECLA the locator draws as a border
Q = 1000                 # coordinates stored as round(degrees * Q)
TOLERANCE_DEG = 0.005    # Douglas-Peucker tolerance, degrees (about 0.55 km at the equator)

SOURCE = {
    "name": "Natural Earth 1:10m",
    "licence": "public domain (https://www.naturalearthdata.com/about/terms-of-use/)",
    "mirror": "https://github.com/nvkelso/natural-earth-vector",
    "commit": "ca96624a56bd078437bca8184e78163e5039ad19",
    "version": "5.2.0-pre",
    "raw": "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/ca96624a56bd078437bca8184e78163e5039ad19/"
           "geojson/{name}",
    "files": {
        "ne_10m_land.geojson": "1ac90796408bc6ad6911d69448485d3c4dbf2190370080368a09976e1c9f7416",
        "ne_10m_admin_0_countries.geojson": "239eec57ac17f100a11e2536cffc56752c318b50ae765b0918ff7aab4ce8f255",
        "ne_10m_admin_0_boundary_lines_land.geojson":
            "74d9c16229c095fde65943a9919e337682f044bcebccb120764f38edf3b70f4a",
    },
}

Pt = tuple[float, float]


# ---- simplification and encoding (the build) ----------------------------------------------------------------

def simplify(points: list[Pt], tol: float, *, closed: bool = False) -> list[Pt]:
    """Douglas-Peucker: the fewest of `points` that keep every dropped point within `tol` of the kept line. A
    closed ring keeps its first point (which is also its last)."""
    n = len(points)
    if n <= 2:
        return list(points)
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        ax, ay = points[a]
        bx, by = points[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy)
        best, at = -1.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            d = (abs(dy * px - dx * py + bx * ay - by * ax) / norm) if norm else math.hypot(px - ax, py - ay)
            if d > best:
                best, at = d, i
        if best > tol:
            keep[at] = True
            stack.append((a, at))
            stack.append((at, b))
    out = [p for p, k in zip(points, keep) if k]
    if closed and len(out) < 4:
        return []
    return out


def encode(points: list[Pt]) -> list[int]:
    """[x0, y0, dx1, dy1, ...] in integers of 1/Q degree: the first point absolute, each next one as a step."""
    out: list[int] = []
    px = py = 0
    for i, (x, y) in enumerate(points):
        qx, qy = round(x * Q), round(y * Q)
        if i == 0:
            out += [qx, qy]
        else:
            out += [qx - px, qy - py]
        px, py = qx, qy
    return out


def decode(flat: list[int]) -> list[Pt]:
    pts: list[Pt] = []
    x = y = 0
    for i in range(0, len(flat), 2):
        if i == 0:
            x, y = flat[0], flat[1]
        else:
            x, y = x + flat[i], y + flat[i + 1]
        pts.append((x / Q, y / Q))
    return pts


def _polygons(geom: dict) -> list[list[list[Pt]]]:
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return list(geom["coordinates"])
    return []


def _lines(geom: dict) -> list[list[Pt]]:
    if geom["type"] == "LineString":
        return [geom["coordinates"]]
    if geom["type"] == "MultiLineString":
        return list(geom["coordinates"])
    return []


def _encode_polygons(geom: dict, tol: float) -> list[list[list[int]]]:
    out = []
    for poly in _polygons(geom):
        rings = []
        for k, ring in enumerate(poly):
            s = simplify([(float(x), float(y)) for x, y, *_ in ring], tol, closed=True)
            if s:
                rings.append(encode(s))
            elif k == 0:
                break                                   # an outer ring too small to keep drops its holes too
        if rings:
            out.append(rings)
    return out


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(src: Path, *, tol: float = TOLERANCE_DEG) -> dict:
    """The vendored document from the three pinned Natural Earth files under `src`; refuses a file whose bytes
    are not the pinned ones (a different release is a different map)."""
    for name, sha in SOURCE["files"].items():
        got = _sha256(src / name)
        if got != sha:
            raise ValueError(f"{name}: sha256 {got} is not the pinned {sha} (Natural Earth {SOURCE['commit']})")
    read = lambda name: json.loads((src / name).read_text(encoding="utf-8"))  # noqa: E731
    land = [p for f in read("ne_10m_land.geojson")["features"] if f.get("geometry")
            for p in _encode_polygons(f["geometry"], tol)]
    countries = {}
    for f in read("ne_10m_admin_0_countries.geojson")["features"]:
        pr, g = f.get("properties") or {}, f.get("geometry")
        code = pr.get("ADM0_A3")
        if not code or not g:
            continue
        countries[code] = {"name": pr.get("NAME"), "admin": pr.get("ADMIN"),
                           "label": [round(float(pr["LABEL_X"]), 3), round(float(pr["LABEL_Y"]), 3)],
                           "polys": _encode_polygons(g, tol)}
    borders = []
    for f in read("ne_10m_admin_0_boundary_lines_land.geojson")["features"]:
        if not f.get("geometry"):
            continue
        cls = str((f.get("properties") or {}).get("FEATURECLA") or "")
        for line in _lines(f["geometry"]):
            s = simplify([(float(x), float(y)) for x, y, *_ in line], tol)
            if len(s) >= 2:
                borders.append({"cls": cls, "line": encode(s)})
    return {
        "schema": SCHEMA,
        "provenance": dict(SOURCE, urls={n: SOURCE["raw"].format(name=n) for n in SOURCE["files"]}, derivation=(
            f"Douglas-Peucker at {tol} degrees on every ring and line; coordinates as integers of 1/{Q} degree, "
            "delta-encoded ([x0, y0, dx1, dy1, ...]); rings that simplify below 4 points dropped. Built by "
            "`python -m studio.graphics.geodata build`. Countries keep NAME, ADMIN and LABEL_X/LABEL_Y only; land "
            "borders keep FEATURECLA (cls).")),
        "q": Q,
        "land": land,
        "countries": dict(sorted(countries.items())),
        "borders": borders,
    }


def write(doc: dict, path: Path = VENDORED) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")
    return len(text) + 1


@lru_cache(maxsize=2)
def load(path: str = str(VENDORED)) -> dict:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA or doc.get("q") != Q:
        raise ValueError(f"{path}: not {SCHEMA} at q={Q}")
    return doc


# ---- the regional view (spec 5: plate carree, longitude scaled by cos(latitude) at the centre) -------------

@dataclass(frozen=True)
class View:
    """A regional plate carree filling a W x H frame: `span_lon` degrees of longitude across, centred on
    (`lon0`, `lat0`), with one degree of latitude drawn 1 / cos(lat0) times a degree of longitude so land keeps
    its shape at the centre."""
    lon0: float
    lat0: float
    span_lon: float
    width: int = 1920
    height: int = 1080

    @property
    def px_per_lon(self) -> float:
        return self.width / self.span_lon

    @property
    def px_per_lat(self) -> float:
        return self.px_per_lon / math.cos(math.radians(self.lat0))

    @property
    def span_lat(self) -> float:
        return self.height / self.px_per_lat

    def bounds(self, margin_px: float = 0.0) -> tuple[float, float, float, float]:
        """(lon_min, lat_min, lon_max, lat_max) of the frame grown by `margin_px` on every side."""
        hx = (self.width / 2 + margin_px) / self.px_per_lon
        hy = (self.height / 2 + margin_px) / self.px_per_lat
        return self.lon0 - hx, self.lat0 - hy, self.lon0 + hx, self.lat0 + hy

    def xy(self, lon: float, lat: float) -> Pt:
        return (self.width / 2 + (lon - self.lon0) * self.px_per_lon,
                self.height / 2 - (lat - self.lat0) * self.px_per_lat)

    def km_per_px(self, lat: float) -> float:
        """Ground distance of one horizontal pixel at latitude `lat` (a sphere of radius 6371 km)."""
        return (math.pi * 6371.0 / 180.0) * math.cos(math.radians(lat)) / self.px_per_lon


def _clip_ring(ring: list[Pt], box: tuple[float, float, float, float]) -> list[Pt]:
    """Sutherland-Hodgman: `ring` clipped to the axis-aligned `box` (x0, y0, x1, y1), still closed."""
    x0, y0, x1, y1 = box
    edges = (
        (lambda p: p[0] >= x0, lambda a, b: (x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0]))),
        (lambda p: p[0] <= x1, lambda a, b: (x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0]))),
        (lambda p: p[1] >= y0, lambda a, b: (a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0)),
        (lambda p: p[1] <= y1, lambda a, b: (a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1)),
    )
    pts = list(ring)
    for inside, cut in edges:
        if not pts:
            break
        out: list[Pt] = []
        prev = pts[-1]
        for cur in pts:
            if inside(cur):
                if not inside(prev):
                    out.append(cut(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cut(prev, cur))
            prev = cur
        pts = out
    return pts


def _clip_line(line: list[Pt], box: tuple[float, float, float, float]) -> list[list[Pt]]:
    """`line` cut to the pieces inside `box` (Liang-Barsky per segment, consecutive pieces joined)."""
    x0, y0, x1, y1 = box
    pieces: list[list[Pt]] = []
    cur: list[Pt] = []
    for (ax, ay), (bx, by) in zip(line, line[1:]):
        t0, t1, dx, dy = 0.0, 1.0, bx - ax, by - ay
        ok = True
        for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
            if p == 0:
                if q < 0:
                    ok = False
                    break
                continue
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                ok = False
                break
        if not ok:
            if cur:
                pieces.append(cur)
                cur = []
            continue
        a = (ax + t0 * dx, ay + t0 * dy)
        b = (ax + t1 * dx, ay + t1 * dy)
        if not cur:
            cur = [a]
        elif cur[-1] != a:
            pieces.append(cur)
            cur = [a]
        cur.append(b)
        if t1 < 1.0:
            pieces.append(cur)
            cur = []
    if cur:
        pieces.append(cur)
    return [p for p in pieces if len(p) >= 2]


def _thin(points: list[Pt], min_px: float) -> list[Pt]:
    """Drops each point closer than `min_px` to the last one kept (the last point is always kept)."""
    if len(points) <= 2:
        return points
    out = [points[0]]
    for p in points[1:-1]:
        if math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_px:
            out.append(p)
    out.append(points[-1])
    return out


def _bbox(flat: list[int]) -> tuple[float, float, float, float]:
    xs, ys, x, y = [], [], 0, 0
    for i in range(0, len(flat), 2):
        x, y = (flat[0], flat[1]) if i == 0 else (x + flat[i], y + flat[i + 1])
        xs.append(x)
        ys.append(y)
    return min(xs) / Q, min(ys) / Q, max(xs) / Q, max(ys) / Q


def _overlaps(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


MARGIN_PX = 24.0      # land is clipped this far outside the frame, so a clipped edge's stroke never shows


def _path(rings: list[list[Pt]]) -> str:
    return " ".join("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in r) + " Z" for r in rings if len(r) >= 3)


def polygons_path(polys: list[list[list[int]]], view: View, *, min_px: float = 0.6) -> str:
    """An SVG path (even-odd safe: holes are their own sub-paths) of `polys` in `view`, clipped to the frame plus
    MARGIN_PX and thinned to `min_px`."""
    lo = view.bounds(MARGIN_PX)
    box_px = (-MARGIN_PX, -MARGIN_PX, view.width + MARGIN_PX, view.height + MARGIN_PX)
    rings: list[list[Pt]] = []
    for poly in polys:
        if not poly or not _overlaps(_bbox(poly[0]), lo):
            continue
        for ring in poly:
            pts = [view.xy(x, y) for x, y in decode(ring)]
            clipped = _clip_ring(pts, box_px)
            if len(clipped) >= 3:
                rings.append(_thin(clipped, min_px))
    return _path(rings)


def border_lines(doc: dict) -> list[list[int]]:
    """The land borders a locator draws: international boundaries only (see the module's docstring)."""
    return [b["line"] for b in doc["borders"] if b.get("cls") == DRAWN_BORDER]


def lines_path(lines: list[list[int]], view: View, *, min_px: float = 0.6) -> str:
    lo = view.bounds(MARGIN_PX)
    box_px = (-MARGIN_PX, -MARGIN_PX, view.width + MARGIN_PX, view.height + MARGIN_PX)
    parts = []
    for flat in lines:
        if not _overlaps(_bbox(flat), lo):
            continue
        for piece in _clip_line([view.xy(x, y) for x, y in decode(flat)], box_px):
            piece = _thin(piece, min_px)
            parts.append("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in piece))
    return " ".join(parts)


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Build the locator's vendored Natural Earth subset.")
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--src", required=True, help="directory holding the three pinned Natural Earth 1:10m files")
    ap.add_argument("--out", default=str(VENDORED))
    args = ap.parse_args(argv)
    n = write(build(Path(args.src)), Path(args.out))
    print(f"wrote {args.out} ({n / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
