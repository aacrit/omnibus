# The news bed: spotting, rules and the first library

Music director, 2026-12-11. This implements the founder's ruling of 2026-12-10 (`docs/decisions/2026-12-10-a-low-bed-under-news-narration.md`): a low music bed under news narration that is not a quote, at about -39 LUFS short-term under the voice, dropping to room tone under every quote and under all archival sound. The ruling supersedes show bible v2 section c's "No music" for the tease and the "news" half of section j. The "quotes" half stands.

This document composes and spots. It does not wire the engine. `no-music-under-news` (`studio/news/lints.py`) keeps blocking every music cue over a news part until the implementing ticket retires it and puts the checks of section 9 in its place. `no-music-under-quote` stays as it is.

The note data, the renderer and the audit are in `news-bed/` beside this file. The measured take record is `news-bed/news-bed.take.json`. Issue 37's spotting, the first application, is `episodes/37/score/SPOTTING.md`.

## 1. What the bed is for

The narrator binds the package and stays out of it (bible e). The bed is the narrator's companion, and it is only that. It sits under the narrator's own words, holds low and still, and leaves whenever the record speaks for itself: a quote, a sound bite, a page read aloud, the sound of the place. It never comments on the news, so it never states a major or minor chord, never swells under a fact, and never resolves the week. The week is resolved once, by the theme at the title and the credits, which stays the programme's only melody.

## 2. Where it plays and where it must not

| Part | Bed | Why |
|---|---|---|
| Clock, sting | No | The sting is the only electronic sound and is never varied (bible j). |
| Tease | Yes, `the open`, one span across the beats, closed beat by beat | The 2026-12-10 ruling supersedes "No music" here. The founder ruled on 2026-12-11 that the bed plays under the tease and drops only for a beat that carries its footage's own sound. A beat that carries a bite (a quote, 2026-12-10) or is an account of violence (2026-12-11, item 2) closes as well. See the tease rule below. |
| Title, sign-on | No | The theme plays whole here and nowhere else but the credits. |
| Lead and packages | Yes, `the record` or `the ledger`, under the narrator's lines only | One bed span per package (section 6). |
| A quote of any kind | No: room tone only | Founder ruling 2026-11-13, kept in the 2026-12-10 ruling. A quote is a reader line, a page read aloud, a translation, a sound bite (SOT), and a tease beat that carries a bite. Music under a claim is instigation (bible j). |
| Archival sound | No: room tone only | The ruling's words: "under all archival sound". This covers nat sound full (slates, outs, the tease's nat-ups), SOT, archival speech, and the narrator's lines over footage whose own sound is up under them (nat under VO at -24 LUFS). Our music over a real place's sound would make a produced video of it, the kind bible e refuses as a source because its edit already argues. So the bed plays under the narrator over pictures with no sound of their own: the locator map, stills, typeset or scanned documents, count cards, and B-roll muted with its `mute_reason`. Confirmed by the founder, 2026-12-11 (`docs/decisions/2026-12-11-news-bed-spotting-founder-ruling.md`). |
| An account of violence | No: room tone only, declared | No bed under any line that recounts people killed, wounded or executed, an attack, a strike or a bombing; and no bed in a package whose story is one (issue 37's lead is an execution by firing squad, for the Fort Hood shooting). Music under a killing takes a side by its affect: solemn mourns someone, neutral is indifferent, and the programme does not choose. This carries bible j's rule for the Echo beds ("never under an account of violence") to the news and matches the films' declared silences for accounts of violence. **Ruled by the founder, 2026-12-11:** no bed under accounts of violence. Issue 37's lead runs voice over room tone. Issue 37's brief 10 (the explosion at the Russian nuclear centre in Sarov, five workers killed) is an account of violence and has no bed. **The music director's reading, not ruled:** deaths by disease or storm are not violence, so the bed may play there and never rises. **Open:** whether a death by accident takes a bed. |
| Around the world | Yes, one span across the run, closed brief by brief | Founder ruling, 2026-12-11: a bed under the briefs. This overrides this document's first proposal (no bed in the run). How it plays is the briefs rule below. |
| Bumpers | No | The sting. Every news bed reaches niente before a bumper's first frame. |
| The Echo | No news bed | The Echo has its own bed from the Echo library (bible g, ticket T8b), entering on the dissolve. A news bed never crosses a part card. |
| Room, sign-off, credits | No | The 2.0 s room after the Echo is declared; the theme plays under the credits. |

**The tease rule** (founder ruling 2026-12-11: the bed plays under the tease and drops only for a beat that carries its footage's own sound; the doors below are the music director's design).

- **One span across the beats**, on `the open`, the way the briefs rule works. The span starts at the tease's first frame, after the clock's sting, so the sting never sounds over the bed.
- **A beat closes from cut to cut** when its footage's own sound is up. That covers the 0.8 to 1.2 s nat-up of bible c and the nat at -24 under the sentence after it, so the whole beat closes, not only the nat-up. It covers the cold open's clean nat frame, which is beat 1's, and a beat that carries a sound bite. A beat that is an account of violence closes too. A beat on a map, a still or a document stays open.
- **The doors.** A closed beat's door out runs over the last 1.5 s of the beat before it and ends on the cut into it, so the nat comes up over room tone. Its door in starts on the cut out of it and runs over the first 1.5 s of the next open beat, under that beat's sentence. Adjacent closed beats make one closure. Beats are 7 to 10 s, so an open beat between two closed ones is open for at least 7 - 2 x 1.5 = 4 s, which meets section 3's 4.0 s no-flutter floor. When the quote-lead rule ends a door 0.25 s before the cut (a closed beat whose first word comes within 0.25 s of it), a 7 s open beat between two closures has 3.75 s open and stays closed. A beat shorter than 7 s (outside bible c) between two closures would also stay closed.
- **The ending, and whether it fits.** An ending is never paused: it plays whole, with no closure inside it (section 6, step 3). `open-end` needs 11.68 s from its start to -60 dBFS. So it fits only in an open stretch of at least 11.68 + 1.5 = 13.2 s: its time to -60 dBFS plus one door. Two adjacent open beats (14 to 20 s) fit; one beat (7 to 10 s) does not. The ending lands in the last open stretch that fits. If that stretch ends the tease, the ending reaches -60 dBFS by the title's first frame. Otherwise it reaches -60 dBFS by the cut into the closure that follows the stretch, and the bed stays out after it. The theme never overlaps the ending. In the measured tease demo (one stretch of three open beats), niente fell 0.15 s before the title's first frame (section 8).
- **A tease where no open stretch fits** has only single open beats, and cannot carry the bed with the library as it is. To honour the founder's ruling that the bed plays under the tease, the next render must write a short tease ending, about 6 s to -60 dBFS. Until then such a tease has no bed. This is listed as W5.

**The briefs rule** (founder ruling 2026-12-11: the briefs have a bed and it plays as the music director proposed, below).

- **Which bed.** The run takes the bed that package 4 did not use. It continues that bed's clock from where the bed's earlier span ended (no replay, section 6) and takes the ending that span did not take. If the bed's unused body is shorter than the run's open narrator time, the run takes the other bed. The run's narrator time is about 60 to 100 s, minus its closures. In issue 37 the run takes `the record` after package 3.
- **One span across the hard cuts.** Every picture cut and every `brief_strip` stays hard (bible f). The bed does not cut with them: it is the run's one continuous ground, so the stories change in the picture and the strip, not in the music. A new bed or a new phrase at each cut would turn every brief into a sting. A brief's line starts within 0.5 s of its cut and the gaps between lines are under 1.2 s, so the duck holds through the run: the bed sits at -39 from the first brief's first word to the ending, never lifts between briefs, and holds still.
- **The gate, brief by brief.** A brief closes the bed for its whole length, cut to cut, when it is an account of violence (row 23) or when its picture has its own sound up (row 22: bible f's footage brief, whose nat comes up at the cut). A closed brief's door out runs over the last 1.5 s of the brief before it and ends on the cut into it. If the closed brief's first word comes within 0.25 s of the cut, the door out instead ends 0.25 s before that word (the quote rule's lead, section 3, wins). Its door in starts on the cut out of it and runs over the first 1.5 s of the next open brief, under that brief's voice. Adjacent closed briefs make one closure. Briefs are 8 to 15 s, so even a single open brief between two closed ones is open for at least 8 - 2 x 1.5 = 5 s, over section 3's 4.0 s no-flutter floor. No brief is too short to open.
- **Violence inside the run (ruled 2026-12-11).** The closure is per brief, as above. The run has no bed at all when its open briefs hold less than half of its narrator time: a bed reduced to fragments between closures would be heard as the music reacting to the news. In issue 37 six of ten briefs are open. At equal lengths they hold 60% of the run, and the rule holds unless the open briefs average under two thirds of the closed briefs' length (`episodes/37/score/SPOTTING.md`).
- **The ending, and whether it fits.** An ending is never paused (section 6, step 3). It lands only in an open stretch at least as long as its time to -60 dBFS plus one door (1.5 s). Measured unducked from each ending's start, with its 2.0 s join included, the times to -60 dBFS are 14.78 s and 14.48 s for the record's endings and 11.28 s and 12.53 s for the ledger's (ledger-end-2 as re-rendered on 2026-12-11, section 8). So a stretch needs about 16.3 s for the record and up to 14.03 s for the ledger. The ending lands in the last open stretch of the run that fits. If that stretch ends the run, the ending reaches -60 dBFS by the Echo bumper's first frame. Otherwise it reaches -60 dBFS by the cut into the closure that follows the stretch, or 0.25 s before that brief's first word if that is sooner, and the bed stays out for the rest of the run. One brief (8 to 15 s) may not be long enough on its own; two always reach 16 s. The bumper's sting always enters over room tone.

## 3. Levels, doors and the room

The founder's numbers are A60's, measured as the mix plays the music (a stereo WAV's channels each at G = 0.707: the mean of the channels' K-weighted power, BS.1770). `news-bed.take.json` records each file three ways: `played` (this convention), `mid` ((L+R)/2), and `sum` (a raw two-channel meter on the file, 3 dB over `played` for a centred cue).

| What | Value |
|---|---|
| Under any voice (narrator) | -39 LUFS short-term (3 s), with its median within +-2 of -39, and it holds still. That is 19 dB under the -20 LUFS dialogue. "Holds still" is not yet a share threshold in `audit.py`. The measured shares of 3 s windows within +-2 of -39 were 89.4% (record package), 78.8% (ledger package) and 50% (tease: few windows, and the door in falls inside them) (section 8). The implementing ticket sets the threshold. |
| In a gap of 1.2 s or more | Rises over 1.5 s toward -32 LUFS; held through a shorter gap. Back down over 0.25 s before the next word. |
| As delivered | `<cue>.mix.wav` at -32 LUFS integrated (`played`), the gap level. The engine ducks it 7 dB under voice. `<cue>.wav` is the same take unshaped, for the engine to shape with `bed_shape` and level. Both are at the same gain. |
| Door in, door out | At least 1.5 s, raised cosine. A door out ends 0.25 s before a quote's first word; a door in starts 0.5 s after its last word. Two closures less than 3.0 s apart, or an open stretch under 4.0 s, stay closed (no flutter). These are issue 33's reader-gate numbers (`episodes/33/score/build.py`, READER_GATE). |
| Under a quote or archival sound | The music bus is digital zero. Room tone only, from the `amb` bus at -72 dBFS or under (bible j). |
| Entry into a package | The door in ends on the narrator's first word, and never overlaps archival sound or a quote before it. |
| The written ending | Reaches -60 dBFS no later than 2.0 s after the package's last narrator word, and before the next archival sound, quote, bumper or part card. In the tease: by the title's first frame. |
| Rings out | From within 6 dB of its closing level to -60 dBFS in at least 1.5 s (A60 (6)), performed (long releases in the hall), never a fader. The founder ruled on 2026-12-11 (fix (b) of W2) that it is measured on the ending itself, from its own unducked closing level, so the duck under a voice does not shorten the measure. Pending: until `p1/news-bed-ringout` lands, the engine still measures the ending as placed, with the duck held. |
| Never | Lifted for emphasis, swelled under a fact, or gained up more than the duck's 7 dB. |
| Stereo | Performed, not panned (A58): seated players, a modelled chamber room, an ORTF pair. Correlation at least 0 over the take and every section, mono fold-down loss at most 3 dB per section, true peak at most -1.5 dBTP. No room tone is baked into a bed: the `amb` bus carries the floor under the whole programme, so a bed's rests are digital zero. |
| Bands | Shaped by omnibus's `bed_shape` with its corner at 500 Hz (A29 allows 400 to 500; the implementing ticket sets `score_standard.bed_lowmid_hz: 500` for the news), so the sub-bass is kept, 150 to 500 Hz cut and the treble shelved: low-mids at most 10% and treble at most 2% of the energy over 100 Hz. On a simulated phone speaker the voice's band stays at least 15 dB over the bed's in every 1 s window of speech. |

## 4. The library

Three beds. Each is a through-composed body with marked exits and one or two written endings, performed by one small group that keeps its chairs across the library: a solo contrabass (the pedal) at the back centre, violas left, cellos right, violins left rear, and the upright piano or the bowed vibraphone (never both) right rear. Samples are CC0 only (VSCO 2 Community Edition, the Versilian Community Sample Library); the room is the hall engine's own synthesis.

| Bed | Home | Players | Body | Exits (s) | Endings | Use |
|---|---|---|---|---|---|---|
| `the record` | A, pedal A1 (55 Hz) | contrabass, violas, cellos, violins | 150 s at 48 bpm | 13.75, 26.25, 41.25, 53.75, 67.5, 82.5, 95, 110, 125, 138.75 (150 is waived, section 8) | 1 settles (the cellos fall D5, B4 to the octave A), 2 stays open (the cellos rise D5 to E5; the fall never comes). 20 s each. | the lead and the longer packages; the brief run when package 4 used the ledger |
| `the ledger` | C, pedal C2 (65 Hz) | contrabass, violas, piano, violins | 120 s at 54 bpm | 22.2, 34.4, 45.6, 57.8, 68.9, 81.1, 94.4, 106.7, 120 (none at 11.1: the first phrase is too thin to join level) | 1 settles (the piano steps A5 to G5, the fifth), 2 stays open (the piano rises C5 to D5 and stops). 18 s each. | packages, alternating with the record; the brief run when package 4 used the record |
| `the open` | B, pedal B1 (62 Hz) | contrabass, violas, bowed vibraphone | 50 s at 48 bpm | 10, 18.75, 37.5, 50 | one: the open fifth B and F-sharp left ringing. 16 s. | the tease only |

**Why these lengths.** The bed keeps the narrator's time (section 6), so a package uses only its narrator's seconds: about 30 to 45 s in a document package (45 to 75 s on the clock, bible e), 45 to 65 s in a full package 2 to 4, and 60 to 95 s in a full lead. Two packages on the same bed in one programme share its body without replaying it (section 6), so the record's 150 s covers a full lead plus a package, and the ledger's 120 s covers two packages.

**Why a body with exits and written endings, not fixed lengths.** A package's narrator time changes every week. A body through-composed once, with an exit at the end of every phrase (12 to 14 s apart), lets a package end at the exit nearest its need with a composed ending, never a loop and never a fade. At every exit the bed sits on its home sonority (the pedal and an open fifth, octave or ninth over it) for the 2.0 s before it, so the ending, which starts on the same pedal and pitch, crossfades in over those 2.0 s. `news-bed/notecheck.py` checks every exit's sonority and every ending's first pedal; `news-bed/audit.py` measures every join.

## 5. The thematic map

**The theme, "the wire"** (issue 33): E Dorian, the cell E4 A4 B4, up a perfect fourth then up a major second. It plays at the title and under the credits only.

**The Echo's motif, "the account"** (issue 33): D5 C5 G4, down a major second then down a perfect fourth. Its home, D, is a tone below the theme's: another time.

**The news cell, "the record":** up a major second, then down a perfect fourth: D5 E5 B4 over A. These are the theme's two intervals in a third contour. The theme rises twice, the Echo falls twice, and the news rises once and settles. It is kin by construction and never a quote. `notecheck.py` fails any line that contains the theme's cell or the Echo's motif in any transposition, and none does.

**Neutral harmony.** Every bed is built on a pedal under 100 Hz with open fifths, fourths, ninths and the Dorian or Lydian sixth over it. No voice holds the third of the sounding pedal for a beat or more (`notecheck.py`), so no major or minor chord is ever stated under the news. Every voice over the pedal sits at F-sharp 4 (370 Hz) or higher, so the voice's 150 to 400 Hz is clear by orchestration before any shaping.

**The homes.** `the record` lives on A, the theme's held suspension, the note the theme resolves only after the week closes: the week's open question. `the ledger` lives on C, the step the credits' development turns to (issue 33, section B of the credits). `the open` lives on B, the theme's own fifth, and ends on the open fifth B and F-sharp: the dominant of the title's E. Across the hard cut from the tease to the title, that is the programme's one structural release: the tease asks on B and the title answers on E. No news bed ever sounds E as its home, so the theme's key stays the theme's.

| Bed | Section | Harmony | Orchestration | The cell |
|---|---|---|---|---|
| the record | establish (0 to 41 s) | A; F (the flat sixth) and back | the pedal, then the violas' octave, then the violins' fifth | stated once, in the cellos (D5 E5 B4) |
| | carry (41 to 95 s) | G, D and back | violins high, the violas' step | up a fourth in the violins (G5 A5 E5); fragmented to its rising step in the violas |
| | widening (95 to 125 s) | A, then F with the violins' G5 | the fullest: all four sections | augmented in the cellos, the violins' A5 over it; the bed's one high moment |
| | settle (125 to 152 s) | G touched once; home | thinning to the pedal and violas | the fall completes across a phrase line |
| the ledger | establish (0 to 34 s) | C; G and back | the pedal, the violas' C, the piano | stated in the piano (C5 D5 A4) |
| | carry (34 to 81 s) | B-flat, F and back | piano single notes, the violas' step | the Lydian form (A5 B5 F#5); over F as D5 E5 B4 |
| | widening (81 to 107 s) | C, the violins' G5 and A5 | all four | augmented in the piano, then the Lydian form over the violins |
| | settle (107 to 122 s) | home | the pedal, the violas | |
| the open | establish (0 to 19 s) | B | the pedal, the violas, the bowed vibraphone (the theme's colour, unquoted) | in the vibraphone (E5 F#5 C#5) |
| | carry (19 to 37.5 s) | G and home | | up a fourth (A5 B5 F#5) |
| | settle (37.5 to 52 s) | E under the F#5, home on the open fifth | | |

**The arc and its payoff.** Inside a bed the arc is a widening, never a climax: the fullest texture and the highest note arrive about two thirds in, at the same level (the short-term loudness stays within +-2 dB of its median for most of every body: measured in section 8). Across the programme the payoff is the theme's, unchanged: the news beds never resolve, the tease's B hands the week to the title's E, and the credits carry the theme to its peak as issue 33 wrote it.

## 6. Placing a bed (the reference placement)

`news-bed/audit.py` implements this as `place()`, `gate_curve()` and `duck_curve()`, for the builder to lift.

1. **One bed span per package**, each with its own door in and its own written ending. Adjacent packages alternate beds (`the record`, `the ledger`), so a story change is heard as a change of home, as a chapter would be. The brief run is one more span, placed by the briefs rule (section 2).
2. **The bed keeps the narrator's time.** Its clock runs only while its gate is open. Under a quote it pauses and resumes where it left off, so the listener hears its phrases in order and its arc follows the narration's progress, not the clock's.
3. **The ending.** It is never paused. It plays whole, with no quote or closure inside it, and it lands only in an open stretch at least as long as its time to -60 dBFS plus one door (the fit rule). If the span's last open stretch is shorter, the ending lands in the last stretch that fits, and the span's bed ends at the cut into the closure after that stretch. The reference code (`audit.py`, `place()`) does not check this yet: it assumes the last stretch fits, and the implementing ticket adds the check. From the package's last narrator word, count back: the ending must reach -60 dBFS by 2.0 s after that word. That fixes the programme time at which the ending starts. The body's clock used up to then is `need`. The ending joins at the first exit `E` of the body for which `E - 2.0 - need` is not before the bed's unused clock. The body then plays from `E - 2.0 - need` on the paused clock, and the ending crossfades in (equal power) over the 2.0 s before `E` on that clock.
4. **No replay in a programme.** A bed used twice in one programme continues where its first span ended, and the second span takes the other ending. Across issues the library recurs by design, as the theme does.
5. **The cue sheet the builder needs per span:** bed, `body_from_s`, `exit_s`, ending, the gate's open windows, the doors, and the lines that close it (quotes, archival sound, declared silences) with their reasons.

## 7. How stories change

One bed per package, not one through-composed bed for the news half. The bed is out at every package boundary anyway: the slate's nat, the out, the first and last quotes. A single long bed would lose its architecture to the gate, and it would make the week one mood. A new home per story tells the ear "a new story" without a word, the way a chapter card does, and lets a story with no bed (an account of violence) sit between two that have one without a hole in a continuous line.

## 8. Measured

The full numbers are in `news-bed/news-bed.take.json` (`audit`). The summary is below. `audit.py` fails on any of the limits named.

Measured on the final take, the fifth render. The work stopped there under the iteration cap, which the coordinator applied by analogy from the films' cap (Agentique `doctrine/decisions/2026-12-07-voices-camera-sound.md`, amendment of 2026-12-09: rule freeze and iteration cap) and the omnibus handover lesson "too many iterations": one diagnosed fix batch, one re-render, then delivery with a waiver list. "Played" is the engine's stereo programme of a WAV (section 3). Every bed and ending is performed in the hall engine's chamber room (an FDN tail, our own synthesis) by seated players, heard by an ORTF pair.

**Levels and peaks (`.mix.wav`, shaped at 500 Hz).**
- Each body is -32.0 LUFS played (mid -32.5 to -33.0; the raw two-channel meter reads -29.0).
- The endings, at their body's gain, are -33.1 to -34.8 played.
- The highest true peak is -12.97 dBTP (record.wav, unshaped), against a ceiling of -1.5.
- Short-term (3 s) steadiness of each body: the record's median is -31.8, with 82.6% of windows within +-2 dB; the ledger's is -31.6 (86.8%); the open's is -31.8 (72.7%).

**Bands (the mid, shaped).** The low-mid (150 to 400 Hz) share is 3.5% for the record, 5.3% for the ledger, 0.9% for the open, and 0.3 to 4.2% for the endings, against a limit of 10%. The treble (over 5 kHz) is at most 0.86% (ledger-end-2), against a limit of 2%.

**Stereo (`hall.py check`, A58 (3)).**
- Correlation over each take: record 0.835, ledger 0.720, open 0.843, endings 0.70 to 0.88. The lowest section is 0.700 (ledger-end-1).
- Mono fold-down loss is at most 0.80 dB in any section (limit 3 dB).
- The players at the ORTF pair (azimuth, ILD, ITD):
  - contrabass: 0 deg, 0 dB, 0 us;
  - violas: -23.8 deg, +3.6 dB, +190 us;
  - cellos: +23.8 deg, -3.5 dB, -187 us;
  - violins: -24.5 deg, +3.8 dB, +200 us;
  - piano: +19.4 deg, -3.0 dB, -160 us;
  - vibraphone: +21.0 deg, -3.2 dB, -174 us.

**Repetition (score-repetition).**
- No cue has a tiled loop. The strongest back-to-back recurrence in each cue scores 0.607 (ledger), 0.600 (record), 0.493 (open) and 0.422 (ledger-end-2, re-rendered), where 1.0 is near-identical.
- Across beds, the highest matches are open x record 0.933, ledger x record 0.897 and ledger x open 0.851. None is a duplicate.
- Within a bed, a body against its own ending scores 0.92 to 0.98 at the join. This is by design: an ending starts on its body's exit sonority.

**Joins.** Every exit of every body was joined to every ending of its bed. Across the 2.0 s crossfade, the momentary level rises between 1.32 LU (ledger with ending 1) and 2.09 LU over the 3 s before it, then falls as the ending thins. Every join's ring-out is at least 1.65 s, except where listed in the waivers.

**Placed (the reference placement, with a probe narration).** The probe is a synthetic narrator from another film, each line levelled to -20 LUFS. It is not the founder's read.
- Under the narrator, short-term:
  - the record package: median -39.0 LUFS, with 89.4% of windows within +-2 of -39;
  - the ledger package: median -39.3 (78.8%);
  - the tease: median -38.6 (50%: it has few windows and its door in is short).
- In the 1.6 s gap the bed rises to -33.1 momentary (record and ledger). In the tease's 1.2 s gap it rises to -35.9.
- Under every quote, and under the tease's silent beat, the bed bus is digital zero (floor -300 dBFS). Only the room tone sounds there.
- Doors: 1.5 s each way.
- The written endings reach -60 dBFS 0.9 s (record) and 0.4 s (ledger) after the last narrator word. In the tease they reach it 0.15 s before the title's first frame.
- Ring-out from the closing level, as placed with the duck held: 1.35 s (record), 1.5 s (ledger), 2.15 s (tease). Under the founder's ruling it is measured unducked on the ending itself instead (W2): 2.15 s for record-end-1.
- Phone check (the voice's band over the bed's on a simulated small speaker, every speech window):
  - the record package: minimum 14.8 dB, median 24.5;
  - the ledger package: minimum 16.8 dB, median 26.2;
  - the tease: minimum 16.4 dB, median 24.0.
- Stereo on the placed bed bus: correlation 0.72 to 0.87, fold-down loss at most 1.28 dB.

**The arc (spectrogram summary per section).**
- The record's body holds -31.9 LUFS through establish, carry and widening, then settles to -32.7. Its spectral centroid climbs 235, 266, 299 Hz to the widening and falls to 246 Hz. Its top note goes G5, A5, A5, E5.
- The ledger widens in level (-32.3 to -31.4) and in brightness (centroid 1117 to 1377 Hz, top note B5), then holds.
- The open is brightest in its middle (centroid 774 Hz, B5) and settles to 502 Hz on F#5.

### ledger-end-2, re-rendered for the mono bus (2026-12-11)

The engine (PR #58) plays the beds as their mono mid, raised by each file's played-minus-mid. On that reading the first ledger-end-2 rang out in 1.35 s, under the 1.5 s floor, so `news-bed-ending` would block any render that placed it (issue 37's package 4).

**The cause.** The last 3 s before -60 dBFS held only the violins' G5 release. A swell in it (vibrato or the sustain loop's seam, -47 dBFS at 12.0 s on the mono mid) reset the closing level. A cosine release can't ring out much past 1.5 s on this measure alone: it stays within 6 dB of its closing level for most of its length, then plunges.

**The fix, written.** The contrabass C2 now holds 7.5 beats instead of 5, and lets go over 3.5 s instead of 4.5 s, inside the last 3 s. The violins' G5 holds 5 beats instead of 6, keeps its 6.5 s release, and sits more than 6 dB under the pedal. The fall to -60 dBFS is now the pedal's release over the violins' quieter tail, the shape the record's endings already have. The ending still "stays open", and the violins still outlast the pedal.

Only this cue was re-rendered (one render, one audit, under HEAVY.lock), at the ledger body's recorded gain (+21.69 dB, `beds.ledger.gain_db`), so its joins stay level-true. The body and every other cue are untouched. The new file is louder in its middle, because the pedal holds longer: -33.61 LUFS played against -34.71 before, still under the body's -32.

| ledger-end-2 (.mix.wav, as delivered) | Before (mono mid) | Before (stereo) | Now (mono mid) | Now (stereo) |
|---|---|---|---|---|
| Ring-out, from within 6 dB of the closing level to -60 dBFS | 1.35 s (fail) | 1.65 s | **2.00 s** | **2.05 s** |
| Time to -60 dBFS from the ending's start | 13.43 s | 14.12 s | 12.38 s | 12.53 s |
| Closing level | -44.0 dBFS | -45.2 dBFS | -31.8 dBFS | -32.1 dBFS |
| Every join to the ledger body (9 exits): ring-out | 1.35 s | 1.65 s | 2.00 s at every exit | 2.05 s at every exit |

Also measured on the new files:
- **Fit:** the time to -60 dBFS is 1.6 s earlier, so the fit rule's budget for this ending falls from 15.62 s to 14.03 s with its door (12.53 s + 1.5 s). Every stretch that fitted before still fits.
- **Levels:** true peak -16.81 dBTP (`.wav`) and -20.01 dBTP (`.mix.wav`).
- **Bands:** low-mid 4.2%, treble 0.86%.
- **Stereo:** correlation 0.728, mono fold-down loss 0.74 dB.
- **Joins:** the momentary level rises at most +2.003 LU stereo and +2.148 LU on the mono mid, at the exit at 68.889 s. By the founder's ruling that exit is never used; this is pending in the engine (W3). At every other exit the rise is at most +1.684 LU stereo and +1.938 LU mono.
- **Repetition** (`audit.py --cue`, against every cue of the library): no tiled loop (its strongest recurrence is 0.422). Across cues, the highest match is ledger x ledger-end-2 at 0.958 (by design: the ending starts on the body's exit sonority). Against ledger-end-1 it is 0.916. None is a duplicate.

The take record holds the old and new sha256 and decoded sha256 (`cues.ledger-end-2.rerendered`) and both readings (`audit.cues.ledger-end-2`: `ring_out`, `ring_out_mono`, `niente_s`).

### Findings of the audit, and how each stands

These four still failed the audit (`news-bed/audit.py`) after the one permitted fix batch. None is a phone-check margin under 8 dB. The lowest margin is 14.8 dB, 0.2 dB under the house's 15 dB limit.

| # | Finding | Measured | Limit | Why it stands, and the fix |
|---|---|---|---|---|
| W1 | The phone check in the record package | Minimum 14.8 dB (median 24.5), in the probe voice's two softest speech windows, about 9 dB under their line's mean | 15 dB | It can be waived: the 8 dB floor is far off. The fix batch raised it from 13.7 dB. Measure it again on the founder's own read. If it still fails, the next fix is to play the F1 and G1 pedals from the C2 recording, which has a strong fundamental, instead of the E1 recording, whose energy is in its harmonics (section 11). |
| W2 | **Ruled, pending in the engine.** The founder ruled on 2026-12-11 for fix (b): ring-out is measured from the ending's own unducked closing level. On that measure record-end-1 rings out in 2.15 s (stereo) and 2.00 s on the mono mid (PR #58), and passes. Until `p1/news-bed-ringout` lands, the engine still measures it ducked, as placed. The record package's placed ending read 1.35 s with the duck held | 1.35 s placed and ducked; 2.15 s unducked | 1.5 s | The cause was the reference placement, not the deadline. `audit.py`'s `duck_curve` holds the 7 dB duck through the written ending (`gdb[t >= b] = -DUCK_DB`), so the whole ending plays 7 dB down. Its decay then crosses the absolute -60 dBFS line 7 dB earlier. `record-end-1` alone rings out for 2.15 s; 7 dB down, it rings out for the placed 1.35 s. The deadline was met with room to spare: the placed ending reached -60 dBFS 0.9 s after the last word, against 2.0 s. Fixes, for the implementing ticket to choose one: (a) release the duck after the last narrator word to the gap level over 1.5 s, as section 3 does in any gap of 1.2 s or more, and never above the gap level (the music director's preference: the ending is then heard at its written level, and this is the gap rule, not a lift for emphasis); (b) measure ring-out from the ending's unducked closing level; or (c) write longer hall releases into the endings. With (a), the niente moves later by the 7 dB of decay. That is estimated, not measured, to stay inside the 2.0 s deadline. The founder chose (b). Once `p1/news-bed-ringout` lands, the duck may still be held through the ending and the measure no longer reads it. |
| W3 | **Ruled, pending in the engine: neither exit is ever used** (founder ruling, 2026-12-11). The join level at the record's last exit (150 s) and at the ledger's exit at 68.889 s | Record at 150 s: +2.09 LU. Ledger at 68.889 s with the re-rendered ledger-end-2: +2.003 LU stereo, +2.148 LU on the mono mid (`audit.py --cue` still records both as fails) | 2.0 LU (the audit's own limit) | PR #58 already drops the record's 150 s exit. Until `p1/news-bed-ringout` lands, the engine can still place an ending at the ledger's 68.889 s exit; that branch adds it to WAIVED_EXITS. |
| W5 | Not measured: a tease with no open stretch that fits an ending | `open-end` needs 11.68 s to -60 dBFS, so 13.2 s with its door; one beat has 7 to 10 s | the fit rule | The library lacks a short tease ending (about 6 s to -60 dBFS). Until the next render writes one, such a tease has no bed, which falls short of the founder's tease ruling. Issue 37's tease fits if beats 2 to 4 stay open, and does not if beat 3 closes (`episodes/37/score/SPOTTING.md`). |
| W4 | `record-end-1` and `record-end-2` are near-duplicates | Score 1.003 over the first 4 s of both (chroma 0.973, spectrum 0.966, rhythm 0.909) | Under 1.0 | By design, both endings begin on the same 2.0 s of the record's exit sonority, so either can join any exit. They diverge after the join: one falls, the other rises. Only one ending plays in a span, and a programme's second span takes the other ending. |

## 9. What the implementing ticket wires (not this one)

- Retire `no-music-under-news` and put in its place: `news-bed-under-voice` (-39 LUFS short-term +-2 under the narrator), `news-bed-gap` (the lift toward -32), `news-bed-doors` (at least 1.5 s each way, no flutter), `no-music-under-archival` (the music bus at digital zero wherever a clip's own sound is up, nat under VO included), `news-bed-violence` (no bed on a line, brief or package declared an account of violence), `news-bed-ending` (niente by 2.0 s after the last narrator word; ring-out at least 1.5 s), `news-bed-no-replay`, `news-bed-ending-fit` (an ending is never paused and lands only in an open stretch at least as long as its time to -60 dBFS plus one door), `news-bed-briefs` (one span across the run; closed cut to cut for each violent or sound-up brief; no bed when the open briefs hold less than half of the run's narrator time; niente by the Echo bumper's first frame), and `news-bed-tease` (one span across the beats on `the open`, starting after the clock's sting; closed cut to cut for each beat with its footage's own sound up, a bite, or an account of violence; doors of 1.5 s ending and starting on the cuts; niente by the title's first frame, the theme never overlapping). `no-music-under-quote` stays.
- The schema: a line-level and brief-level `silence: intended` with `why: account of violence` (the films' declared silence), and a music cue kind for a placed bed span carrying the fields of section 6, step 5.
- W2's fix (a): release the duck after the last narrator word to the gap level, never above it.
- The files: publish the library like issue 33's score (C8: prerelease assets of an `own-score` release), checked by sha256 against `news-bed.take.json` before any frame renders.
- Measure the bed again on the mix with the founder's read: `audit.py --voice <dir>` takes any folder of narration WAVs.

## 10. For the founder

Every item is resolved. The founder ruled on all of them on 2026-12-11 (`docs/decisions/2026-12-11-news-bed-spotting-founder-ruling.md`).

1. **Resolved: no bed over footage with its own sound up**, as proposed.
2. **Resolved: a bed under the briefs**, overriding the first proposal, and played by the briefs rule as proposed (section 2).
3. **Resolved: no bed under accounts of violence**, as proposed. Issue 37's lead runs voice over room tone, and its brief 10 (the Sarov explosion) counts as violence.
4. **Resolved: the bed plays under the tease** and drops only for a beat that carries its footage's own sound. This overrides the proposal of no tease bed in a week with nat-ups. The doors are the tease rule (section 2).
5. **Resolved: the levels**, approved by ear on the demos (`C:/omnibus-media/score/news-bed/demo/`), to be wired in.

Raised since, and not yet put to the founder: whether a death by accident takes a bed (row 23). A tease with only single open beats has no bed until a short tease ending is written (W5).

## 11. What the sample palette could not do

- **One dynamic layer.** The VSCO string sections and the solo contrabass are played from their softest recorded layer only, so a phrase's dynamics are velocity (level), not a change of bow pressure or colour. A real section playing *pp* to *p* would change timbre as well as level.
- **The pedal's lowest notes have no floor.** The contrabass's E1 recording carries almost all its energy in its harmonics (measured: 3% of it under 100 Hz), so F1 and G1, played from it, put more of the bed where a phone hears it. The C2 recording (56% under 100 Hz) plays A1, B1, C2 and D2. A recorded contrabass with a full low string would fix W1.
- **The pedal re-bows.** The contrabass samples are a few seconds long, so a held pedal is a sustain loop with an equal-power seam, re-attacked at every phrase. A real player would carry one long bow and change it inaudibly; here the bow change at each phrase is audible as a soft re-attack.
- **No solo cello, no harmonics.** The high cello line is a section (VSCO 2 CE has no solo cello sustain), and nothing in the palette plays string harmonics or *sul tasto*, the texture a bed under speech would ideally use.
- **The piano is the softest of two layers, without a soft pedal.** Its single notes in the ledger are the brightest attacks in the library; a real player with *una corda* would round them.
- **The bowed vibraphone has six bars.** Every note in `the open` is a bar shifted by up to three semitones.
- **The room is modelled,** not recorded: the hall engine's chamber room (image-source reflections and an FDN tail). It is our own synthesis and needs no licence; a real room and real players would need a session.
