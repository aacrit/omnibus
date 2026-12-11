# 2026-12-11: the locator's land is a vendored, simplified Natural Earth subset (builder, P1 info graphics build)

**Decision:** the v2 locator (`design/spec-info-graphics.md` section 5) draws Natural Earth 1:10m land, coastline, the focus country and land borders from `studio/graphics/geodata/ne_10m_locator.json`, committed to this repo. This supersedes `2026-11-22-t4-locator-graticule.md`, which kept Natural Earth out of git and drew a graticule instead; the founder's sign-off (`2026-12-11-info-graphics-v2-signed-off.md`) asks for real land and no graticule, and the ticket asked for the subset to be vendored when it is not already in the repo.

**What the file is:** derived, never hand-edited, by `python -m studio.graphics.geodata build --src <dir>` from three public-domain Natural Earth 1:10m GeoJSON files (`ne_10m_land`, `ne_10m_admin_0_countries`, `ne_10m_admin_0_boundary_lines_land`) at nvkelso/natural-earth-vector commit `ca96624a56bd078437bca8184e78163e5039ad19` (VERSION 5.2.0-pre). The build refuses any input whose sha256 is not the pinned one. Every ring and line is simplified with Douglas-Peucker at 0.005 degrees (about 0.55 km) and stored as delta-encoded integers of 1/1000 degree; countries keep only NAME, ADMIN and LABEL_X/LABEL_Y. The file's own `provenance` block states all of this.

**Size:** 3.89 MB, inside lint-size's 5 MB per file. The full 1:10m sources are 25.7 MB. At the issue 37 locator's scale (36 degrees across 1920 px) the simplification is under 0.3 px.

**Not hand-traced:** the mock's placeholder outline never enters an episode. A locator draws only what this file holds, and it names Natural Earth on its source line (GeoNames too, when a place's position is GeoNames').

**Limits:** no antimeridian handling (a locator spanning 180 degrees of longitude is not drawn correctly), and centres past 75 degrees of latitude are refused.
