# void omnibus: information graphics v2 (signed off 2026-12-11)

Studio designer, 2026-12-11. Answers the founder's ruling of 2026-12-10, "retro frame, modern information" (`docs/decisions/2026-12-10-look-retro-frame-modern-information.md`). Design only: no engine code changes with this spec. The restyle ticket that follows changes `studio/graphics/typeset.py`, `graphics.css` and `render.py` to match it. The founder signed off the mocks on 2026-12-11 through AskUserQuestion on PR #53 (`docs/decisions/2026-12-11-info-graphics-v2-signed-off.md`); section 8 records the rulings.

**Scope.** Four graphics move to void news's house style: the lower third (the slate: place and date), the SOT super (a speaker's name and role), the locator map, and the brief strip. Everything else keeps `design/spec.md` unchanged: the airtime clock (3.9), the teleprinter title (3.2), the test-card bumpers and segment cards (3.3, 3.4), the split-flap board (3.6), the count card (3.7), credits and end board (3.11), and the page (T9c). This spec supersedes `design/spec.md` 3.5 (lower third), 3.8 (locator) and the ticket-4 styling of the SOT super and brief strip in `studio/graphics/graphics.css`. It keeps 3.5's provenance dot and its disclosure labels, at the end of the lower third.

**Content.** Every word in the mocks is issue 37's own, read from `data/week-37.json` and `episodes/37/rundown.json`. Where the record names no one, the slot shows its role only. No picture is fetched: footage slots are drawn as slots, and issue 37 has 0 s of cleared footage (rundown notes).

| File | What it is |
|---|---|
| `design/mocks/broadcast/info-v2.css` | the shared v2 rules for the four mocks (colours only through `tokens.css`) |
| `design/mocks/broadcast/lower-third.v2.html` | the Gaza package's slate, with the dot label `founder's voice`; `?state=echo` the Echo register; `?state=cut` the transition frames of section 6 |
| `design/mocks/broadcast/sot-super.v2.html` | the Gaza package's US general, role only; `?state=named` Gadi Eisenkot; `?state=third` a third line |
| `design/mocks/broadcast/locator.v2.html` | the Kim visit: Beijing, and North Korea as the country the record names; land is a labelled placeholder |
| `design/mocks/broadcast/brief-strip.v2.html` | brief 8 of 10, Reko Diq, Balochistan |
| `design/tokens.css` | the v2 tokens (plate, land, sea, coast, type sizes), measured pairs in its header |

---

## 1. The idea: the frame cuts, the information sits in the picture

The retro pieces own the edit points. The clock sweeps to a cut, the title strikes, the test card cuts in and cuts out, the board flaps. They are the programme's furniture, and they move like machines.

The information graphics never touch an edit point. They are void news's cards laid on the picture: a dark plate, a hairline, a Playfair place, a Mono date. They arrive after the picture has settled and leave before it changes. One grammar for the frame (period, mechanical, on the cut) and one for the facts (house, calm, inside the shot) is what keeps the two styles from fighting: they never share a frame boundary.

Rule (the restyle ticket's lint): a v2 graphic starts at least 12 frames (0.4 s at 30 fps) after the cut that opens its shot, and is gone at least 12 frames before the cut that closes it. A shot shorter than 2.4 s carries no v2 graphic.

## 2. Shared grammar: void news's card on a picture

Read from void news's own repo (read-only): `frontend/app/styles/tokens.css` (Evening Edition walnut `#1C1A17`, card `#2A2725`, ink `#EDE8E0` / `#B8B0A5` / `#9A938B`, `--radius-md: 2px`, `--rule-thin: 1px`), `brand/type/type.md` (four faces, four jobs: Playfair carries meaning, Inter carries information, Barlow caps is the meta register, Mono is anything measured), `components.css` (the story card: no fill, a 1 px rule, Playfair head, Mono tally beneath), and `onair.css` (the On Air kicker: a 7 px dot beside a Plex Mono lowercase label, tracked).

The omnibus palette is already void's walnut and cream, so the move is in form, not hue:

| | v1 (retro, ticket 4) | v2 (house) |
|---|---|---|
| Ground | solid two-tier bars, `--color-bar` at 92% | one plate, `--color-plate` (walnut at 90%), 2 px radius, the shape of a void news card |
| Edge | 4 px chrome rule over tier 1 | 1 px `--color-plate-rule` hairline on the plate's top edge (void news's `--rule-thin`) |
| Place | Barlow caps 44 px | Playfair Display 600, sentence case, 56 px: the place is the frame's headline |
| Name | Inter 700 38 px | Inter 600 44 px (void news keeps Inter off 700) |
| Role, kicker | Barlow caps 26 px | Barlow Condensed 600 caps 24 px, +0.08 em, `--o-grey-2` (void news's meta register) |
| Date and every numeral | Mono 26 px | IBM Plex Mono 400, 24 px, caps, `tabular-nums`, `--o-grey-2` |
| Dot label | Barlow caps 22 px on a bar plate | Plex Mono 400 lowercase 22 px, +0.06 em, on its own small plate (void news's On Air kicker) |
| Safe area | text on 4:3 title-safe, x 384 | 16:9 title-safe, x 192 to 1728, y 108 to 972; nothing past action-safe x 1824 |
| Entry | hard-edged linear wipe, cut off | rise and fade (section 2.4) |

### 2.1 Safe areas at 1920 x 1080

The four graphics sit over full-bleed 16:9 picture or are full-bleed themselves (the locator), so they use the 16:9 areas: **title-safe x 192 to 1728, y 108 to 972** (10%); **action-safe x 96 to 1824, y 54 to 1026** (5%). Every plate's text starts on x 224 (the plate's 32 px padding inside x 192), and every plate's bottom edge sits on y 972. The retro pieces keep the 4:3 field and its title-safe (x 384 to 1536), as before.

### 2.2 Colour roles (all from `design/tokens.css`)

| Role | Token | Where |
|---|---|---|
| plate | `--color-plate` | under every super; walnut at 90%, so a bright picture reads through at the edges only |
| plate edge | `--color-plate-rule` | 1 px hairline on the plate's top edge; decorative, carries nothing |
| primary text | `--o-white` | place, name, strip place |
| secondary text | `--o-grey-2` | role, date, dot label, scale, source line |
| station mark | `--o-chrome` | the provenance dot, and the locator's hero place marker ring; nothing else |
| map | `--color-sea`, `--color-land`, `--color-land-focus`, `--color-coast`, `--color-border` | locator only |
| Echo | `--o-echo-accent` | the dot inside the Echo (3.10, unchanged) |

Measured (tokens.css header, v2 block): cream on the plate holds 10.78:1 over a white picture and 14.66:1 over black; grey-2 6.13 and 8.34. `--o-grey-3` on a plate over white is 4.33:1, under AA, so **no v2 plate sets grey-3 type**. On the locator, grey-2 on the focus country is 3.72:1, so a name on the focus country is set in cream (6.54:1).

**No lean colour on any of the four.** Nothing on a slate, super, locator or strip is a measurement of lean, so no `--bias-*`, `--spectrum-*` or `--rung-ink-*` token appears, and the engine's `check_bias` (bumper-no-bars) holds for all four. Lean stays where it is measured: the test cards' bars and the board.

**No new hue.** void news's terracotta (`#D89A7C` on walnut) is its brand accent, used decoratively; Ink & Momentum bans decorative colour, and on this programme a coral beside the measured spectrum (center-right `#D05C48`) would read as a lean. So v2 adds no accent. The house style comes through the faces, the card and the hairline. (Decided: section 8, choice 2.)

### 2.3 Type (four faces, no fifth)

| Voice | Face | v2 use | Size at 1080p |
|---|---|---|---|
| Display | Playfair Display 600, -0.015 em | slate place (sentence case); locator hero place; Echo slate in italic | 56 px; 44 px on the map |
| Structure | Inter 600, -0.01 em | a speaker's name, or the role standing in for it | 44 px |
| Caps register | Barlow Condensed 600, caps, +0.08 em | role line; brief-strip place; country names on the map (+0.14 em) | 24 px; 30 px strip; 24 px map |
| Data | IBM Plex Mono 400, `tabular-nums` | every date and numeral; the dot label (lowercase); scale bar; source line; brief index | 24 px; 22 px dot label |

The dot label at 22 px is 2.0% of the frame height, and the locator's source line at 24 px is 2.2%: the house phone-legibility floor (`studio/tests/test_phone_legibility.py`).

### 2.4 Motion

The retro frame keeps its presets: `cut`, `wipe` (now only the bumper's own), `flap`, `step`, `sweep`, `rostrum`, `echo-dissolve`. The v2 graphics use Ink & Momentum's tiers, each movement naming a state:

| Preset | State it names | Spec |
|---|---|---|
| `rise` | a fact arrives | the plate fades in from 0 and rises 12 px to rest over 360 ms (`--dur-morph`) on `--ease-cinematic`; its lines follow 60 ms apart (place, then date), each rising 8 px; at most three lines, so the stagger ends inside 480 ms |
| `settle-out` | the fact leaves | opacity to 0 over 160 ms (`--dur-fast`) on `--ease-whip`; no movement on the way out |
| `ink-reveal` | a voice starts (the dot label) | the label's plate opens left to right, `clip-path: inset(0 100% 0 0)` to `inset(0)`, 240 ms on `--ease-out`; it closes the same way in reverse on the label's fold (A42 timings unchanged: hold 2.0 s, exit 0.75 s, regrow every 40 s) |
| `mark` | a place is located | on the locator, after the rostrum's push has settled: the chrome ring scales 0.6 to 1 on `--spring-snappy` over 240 ms, then the hero label `rise`s, then the country names fade in over 240 ms |
| `step` | a numeral | unchanged: lands whole on one frame; never counts up (dates, scale, brief index) |

Hold: a slate or super holds at most 4 s (3.5's rule, kept). A brief strip holds for its brief. **Reduced motion** (the mocks, and the site player's poster frames) renders each final state at once: no rise, no reveal, no ring.

### 2.5 The provenance dot (kept from 3.5)

A 20 px `--o-chrome` disc with a 4 px walnut keyline, 16 px right of the plate's right edge, centred on the plate's first line. Its label grows to the right of the dot, 12 px clear, on its own plate (`--color-plate`, 2 px radius, 4 px 12 px padding), in Plex Mono lowercase 22 px `--o-grey-2`. Labels, as 3.5's triggers fire:

- `founder's voice`: the narrator speaks. The credit roll and the episode page carry the full line: **Narrated by void's founder. Quoted words are read by a computer voice.**
- `computer voice`: a quotation is read.
- `reconstructed`, `transcribed page`, `picture from {date}`: as 3.5.

No `RELEASED BY` party label is set on screen, on the dot or on a third line, until T6's `party-label` lint holds it to the rundown's parties (`docs/decisions/2026-11-22-t9c-page-renderer-verbatim-or-refused.md`, correction 2).

If the label would cross action-safe x 1824, it grows above the dot instead, right-aligned to it (the v1 self-heal, kept). Inside the Echo the dot is `--o-echo-accent`.

---

## 3. Lower third (the slate), mock `lower-third.v2.html`

**Job:** say where and when the picture is. **Hero:** the place, in Playfair.

```
 x192                                               dot   label
 ┌──────────────────────────────┐ 1px hairline      ●  ┌───────────────┐
 │  Gaza                         │ Playfair 600 56   │  │founder's voice│ Mono 22 lc
 │  THU 03 DEC 2026              │ Mono 24 grey-2       └───────────────┘
 └──────────────────────────────┘ y 972
```

- Plate: x 192, bottom y 972, padding 22 px 32 px 24 px, width to its content (min 360 px), height 142 px (y 830 to 972). Top edge 1 px hairline.
- Line 1: the place, Playfair Display 600 56 px, line 1.05, -0.015 em, `--o-white`, sentence case, as the screenplay's `PLACE` field is written (the engine sets title case from the shot line; a place keeps its own capitals).
- Line 2, 10 px below: the date, Plex Mono 400 24 px, caps, +0.04 em, `--o-grey-2`, `tabular-nums` (`THU 03 DEC 2026`).
- Dot and label as 2.5.
- **Long places.** The place never wraps. If the plate, dot and label would cross x 1824, the label grows above (2.5); if the plate alone would, the place steps to 44 px (the v1 `compact` self-heal, same trigger); past that the shot is refused with its fix named (shorten the place to the record's own shorter form).
- **Echo** (`?state=echo`): the place in Playfair 600 *italic*, the period's own words; the dot umber; the plate unchanged. 3.10 otherwise holds.
- **Issue 37 (the mock).** The Gaza package (rank 3, joined by the founder's ruling of 2026-12-11). The camps flooded on 3 Dec: void news printed `Winter Storm Floods Thousands of Tents Housing Displaced Palestinians in Gaza` that day. Slate: `Gaza` / `THU 03 DEC 2026`; dot label `founder's voice`.
- Motion: `rise` 12 frames after the cut, hold at most 4 s, `settle-out`.

## 4. SOT super, mock `sot-super.v2.html`

**Job:** name who is speaking, in their own recorded voice. **Hero:** the name.

```
 ┌────────────────────────────────┐     ●
 │  Gadi Eisenkot                  │ Inter 600 44
 │  ISRAELI OPPOSITION LEADER      │ Barlow 600 caps 24 grey-2
 ├────────────────────────────────┤ 1px hairline (only with a third line)
 │  TRANSLATION · ...              │ Barlow 600 caps 24 grey-2
 └────────────────────────────────┘ y 972
```

- Plate as the slate's: x 192, bottom y 972, padding 22 px 32 px 24 px.
- Line 1: the name, Inter 600 44 px, -0.01 em, `--o-white`.
- Line 2, 8 px below: the role, Barlow Condensed 600 caps 24 px, +0.08 em, `--o-grey-2`. Any numeral in it in Mono.
- Line 3 (optional, `SOT_SUPER_LABELS` only: a translation or a transcript credit): below a 1 px hairline inset 32 px, 12 px above and below, Barlow caps 24 px `--o-grey-2`. It grows the plate; it never replaces lines 1 and 2. No party label (2.5).
- **Role only.** When the record names no one, the role stands in line 1 in Inter 600 and line 2 is dropped: the slot is never filled with a guess. Issue 37's Gaza package has one: void news's headline `US General Warns Gaza Deployment Is Risky as Winter Floods Deepen Crisis` (4 Dec) names no general, so the super reads `US general` (the record's words, sentence case). This is the mock's default state.
- The dot: unlabelled while the speaker's own recorded voice plays (a SOT is real sound); it labels `computer voice` only if the words are instead read for them, which makes the shot a quotation, not a SOT.
- **Issue 37.** Default: `US general` (role only). `?state=named`: `Gadi Eisenkot` / `ISRAELI OPPOSITION LEADER`, both from the headline `Israeli Opposition Leader Gadi Eisenkot Nears Coalition Government Deal` (package 2). `?state=third` adds a third line to show the grown plate; its words are the slot's role, `TRANSLATION · {SOURCE}`, because issue 37 has no transcript yet.
- Motion: `rise` 12 frames after the speaker's first word, hold at most 4 s or to the end of the bite, `settle-out`.

## 5. Locator, mock `locator.v2.html`

**Job:** show where a place is, in one look. **Hero:** the place's marker and its Playfair name.

- **Full bleed.** A map is a picture: it fills 16:9 and the `rostrum` pushes into it (spec 1.3, unchanged). It does not sit in the 4:3 field.
- **Projection.** A regional plate carrée, centred between the places, with longitude scaled by cos(latitude) at the centre so land keeps its shape (v1 drew the whole world at 1152 px, which put Beijing and Pyongyang 27 px apart and showed no land; founder note 1 on issue 35). For the Kim visit: centre 121° E, 39.5° N; 36° of longitude across, 16° of latitude down.
- **Ground.** Sea `--color-sea`; land `--color-land`; the country the story names `--color-land-focus`; coastline 1.5 px `--color-coast`; land borders 1 px `--color-border`, dashed 6 / 6. Natural Earth 1:10m land, coastline and admin-0 boundaries, public domain, from `studio/engine/maps.py`'s geodata (`naturalearth/ne_10m_admin_0_countries.geojson`). No relief, no globe, no 3D, no graticule.
- **Natural Earth is not in this repo** (the engine reads it from the geodata directory outside git). The mock therefore draws a hand-traced placeholder outline, labelled on the frame `Placeholder land`, so the founder can judge the treatment, not the geography. **The build draws Natural Earth**, never the placeholder: 1:10m land, coastline and admin-0 boundaries from `studio/engine/maps.py`'s geodata. The hand-traced outline exists in the mock only and never enters an episode (`docs/decisions/2026-12-11-info-graphics-v2-signed-off.md`).
- **The hero place.** A 10 px `--o-white` disc with a 3 px sea keyline, inside a 2 px `--o-chrome` ring of 48 px. A 1.5 px `--o-white` leader runs 64 px to a plate holding the name, Playfair Display 600 44 px, `--o-white`. One hero place per map.
- **Context places.** A second place the story names is shown as its country, not as a second marker, when the record names the country and not the city. Country names: Barlow Condensed 600 caps 24 px, +0.14 em; `--o-grey-2` on land, `--o-white` on the focus country.
- **Scale and source.** Bottom left on title-safe: a 4 px `--o-grey-2` bar true at the hero's latitude, labelled in Mono 24 px (`200 KM`). Bottom right, right-aligned to x 1728: the source line in Mono 24 px `--o-grey-2`, `NATURAL EARTH · GEONAMES`.
- **Issue 37.** Package 4, `North Korean Leader Kim Jong Un Concludes Rare State Visit to China`; void news printed `North Korean Leader Kim Jong Un Arrives in Beijing for State Visit` on 1 Dec. Hero place `Beijing`. The record names the visitor's country, `North Korean`, and not Pyongyang, so North Korea is the focus country, named `NORTH KOREA`, with no city marker; `CHINA` is named as context. No route line: the record does not say how he travelled.
- Motion: cut in (the rostrum's push begins on the first frame), then `mark` once the push has slowed to its creep; hold the shot's length.

## 6. Brief strip, mock `brief-strip.v2.html`

**Job:** tell a viewer where and when this brief is, and how far through the briefs they are. **Hero:** the place.

```
 ┌─────────────────────────────────────────────────────┐
 │ REKO DIQ, BALOCHISTAN  │  WED 02 DEC 2026     8 / 10 │  y 916 to 972
 └─────────────────────────────────────────────────────┘
```

- One plate, x 192, bottom y 972, height 56 px, padding 0 28 px, one line, never wraps.
- The place, Barlow Condensed 600 caps 30 px, +0.08 em, `--o-white`; a 1 px `--color-plate-rule` vertical hairline, 24 px tall, 20 px either side; the date, Plex Mono 24 px caps `--o-grey-2`; then, 40 px on, the brief's position in the run, Plex Mono 24 px `--o-grey-2` (`8 / 10`). In the tease the position is left out (the tease is four stories, not a run).
- No dot: the strip names no voice. The narrator's dot appears on a slate, never on the strip.
- **Issue 37.** Brief 8 of 10 in `briefs_order`: `Militants Attack Reko Diq Mining Camp in Balochistan Leaving Eight Dead`, first printed 2 Dec. Strip: `REKO DIQ, BALOCHISTAN` · `WED 02 DEC 2026` · `8 / 10`.
- Motion: `rise` with the brief's first picture (12 frames in), hold to the brief's last 12 frames, `settle-out`. Between two briefs the strip leaves and comes back; it never changes text in place.

## 7. Beside the retro pieces: test-card bumper, cut, a package with its slate

`lower-third.v2.html?state=cut` shows four frames side by side. At 30 fps, from the bumper's first frame:

| Frame | Time | What is on screen | Grammar |
|---|---|---|---|
| 0 | 0.00 s | `THE WEEK` test card cuts in, bars measured, sting | retro: cut |
| 0 to 53 | to 1.77 s | the test card holds, nothing moves | retro: hold |
| 54 | 1.80 s | hard cut to the Gaza package's first picture; no graphic | retro: cut |
| 66 | 2.20 s | the slate begins its `rise` (12 frames after the cut) | house: rise |
| 77 | 2.57 s | the slate is at rest; the dot label `founder's voice` opens as the narrator's first word lands | house: ink-reveal |
| 186 | 6.20 s | the slate `settle`s out (4 s hold) | house: settle-out |

The two grammars meet at one place only, the cut, and the house graphic waits 12 frames past it. Both use the same walnut and cream, the same four faces and the chrome dot, so the programme still reads as one station: the frame is the period set, the information is today's paper laid on it.

## 8. Choices for the founder: decided 2026-12-11

The founder ruled on all five through AskUserQuestion on PR #53, and approved the direction for build: one dark card per graphic that rises in after the cut, and no void news terracotta on the programme (`docs/decisions/2026-12-11-info-graphics-v2-signed-off.md`).

1. **Placement on 16:9 title-safe (x 192), not the 4:3 field (x 384).** Decided: x 192.
2. **No new accent.** Decided: void news's terracotta stays off the programme; the house style comes through the faces, the card and the hairline.
3. **The place in Playfair, sentence case** (`Gaza`), where v1 set it in Barlow caps. Decided: Playfair, sentence case.
4. **The dot label in Plex Mono lowercase** (`founder's voice`), where v1 set it in Barlow caps. Decided: Plex Mono, lowercase.
5. **The brief's position on the strip** (`8 / 10`). Decided: kept; the tease leaves it out.

## 9. Anti-slop checklist, per graphic

| Graphic | 1 Template look? | 2 Accents earned? | 3 Numerals in Mono, tabular? | 4 Copy clean? | 5 Motion means state? | 6 Negative space? | Result |
|---|---|---|---|---|---|---|---|
| Lower third | No: void news's card with the station's dot, on a picture | Chrome only on the dot | Yes: the date | Yes: record words, no exclamation, no em dash | Rise = arrives, reveal = a voice starts, settle = leaves | One plate, two lines | Pass |
| SOT super | No | Chrome only on the dot | Yes (none in the 37 content; a numeral in a role would be Mono) | Yes; the role stands in for an absent name, never a guess | Rise, settle | Two lines; a third only when a translation exists | Pass |
| Locator | No: no globe, no relief, one marker | Chrome only on the hero ring; no lean | Yes: scale | Yes | Push = camera (retro), mark = located | Two names, one marker, scale, source | Pass, with the land placeholder until the engine draws Natural Earth |
| Brief strip | No | None | Yes: date and position | Yes | Rise, settle; never retypes in place | One line | Pass |
