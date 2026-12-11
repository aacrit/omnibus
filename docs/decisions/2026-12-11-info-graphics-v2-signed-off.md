# 2026-12-11: the v2 information graphics are signed off

**Decision (founder, 2026-12-11, through AskUserQuestion on PR #53):** the founder signed off the mocks of `design/spec-info-graphics.md` and ruled on its section 8 as follows.

1. **Safe area.** The lower third, SOT super, locator and brief strip sit on the 16:9 title-safe area, with the left edge at x 192. They do not align to the 4:3 test-card field (x 384).
2. **Type.** The slate's place is set in Playfair Display, sentence case (`Gaza`). The provenance dot's label is set in IBM Plex Mono, lowercase (`founder's voice`).
3. **Brief strip.** The brief's position in the run stays on the strip (`8 / 10`). The tease leaves it out.
4. **Direction.** The founder approved the direction and asked for it to be built: one dark card per graphic (`--color-plate`, a 1 px hairline, 2 px radius) that rises in after the cut and settles out before the next one, and no void news terracotta on the programme.

**Answers:** section 8 of `design/spec-info-graphics.md` (choices 1 to 5), marked decided there.

**Kept:** the airtime clock, the teleprinter title, the test-card bumpers and segment cards, and the split-flap board keep the 70s and 80s broadcast grammar (`docs/decisions/2026-12-10-look-retro-frame-modern-information.md`). The provenance dot and its disclosure labels stay at the end of the lower third. No `RELEASED BY` party label is set on screen until T6's party-label lint holds it to the rundown's parties.

**Locator land:** the build draws Natural Earth 1:10m land, coastline and admin-0 boundaries (public domain) from the geodata that `studio/engine/maps.py` reads. The hand-traced outline in `design/mocks/broadcast/locator.v2.html` is a placeholder for the mock only and never enters an episode.

**Enforced by:** the restyle ticket that follows. It changes `studio/graphics/typeset.py`, `studio/graphics/graphics.css` and `studio/graphics/render.py` to match `design/spec-info-graphics.md` and its mocks.
