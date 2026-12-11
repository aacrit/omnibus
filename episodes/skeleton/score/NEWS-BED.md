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
| Tease | Yes, `the open`, under the narrator's tease lines | The ruling supersedes "No music" here. The bed enters with the first beat that is not an account of violence and ends before the title. See the tease rule below. |
| Title, sign-on | No | The theme plays whole here and nowhere else but the credits. |
| Lead and packages | Yes, `the record` or `the ledger`, under the narrator's lines only | One bed span per package (section 6). |
| A quote of any kind | No: room tone only | Founder ruling 2026-11-13, kept in the 2026-12-10 ruling. A quote is a reader line, a page read aloud, a translation, a sound bite (SOT), and a tease beat that carries a bite. Music under a claim is instigation (bible j). |
| Archival sound | No: room tone only | The ruling's words: "under all archival sound". This covers nat sound full (slates, outs, the tease's nat-ups), SOT, archival speech, and the narrator's lines over footage whose own sound is up under them (nat under VO at -24 LUFS). Our music over a real place's sound would make a produced video of it, the kind bible e refuses as a source because its edit already argues. So the bed plays under the narrator over pictures with no sound of their own: the locator map, stills, typeset or scanned documents, count cards, and B-roll muted with its `mute_reason`. Founder to confirm (section 10). |
| An account of violence | No: room tone only, declared | No bed under any line that recounts people killed, wounded or executed, an attack, a strike or a bombing; and no bed in a package whose story is one (issue 37's lead is an execution by firing squad, for the Fort Hood shooting). Music under a killing takes a side by its affect: solemn mourns someone, neutral is indifferent, and the programme does not choose. This carries bible j's rule for the Echo beds ("never under an account of violence") to the news and matches the films' declared silences for accounts of violence. Deaths by disease or storm are not violence: the bed may play, and it never rises there. |
| Around the world | No | Decided, founder to confirm. The run's grammar is hard cuts with each brief's own picture and sound arriving within 0.5 s (bible f); a bed across the cuts would glue them into a montage. The run also changes story every 8 to 15 s and often between violence and the rest (issue 37: five of ten briefs are accounts of violence). A gate with 1.5 s doors cannot follow that without flutter. The bed's absence through the run also lets the bumper sting and The Echo's bed arrive as a change. |
| Bumpers | No | The sting. Every news bed reaches niente before a bumper's first frame. |
| The Echo | No news bed | The Echo has its own bed from the Echo library (bible g, ticket T8b), entering on the dissolve. A news bed never crosses a part card. |
| Room, sign-off, credits | No | The 2.0 s room after the Echo is declared; the theme plays under the credits. |

**The tease rule.** The tease bed plays under the narrator's tease lines when the tease beats are pictures with no sound of their own (maps, stills, documents). A tease beat that cuts to footage with its own sound up for 0.8 to 1.2 s (bible c) is archival sound, and a door of 1.5 s cannot open and close round 1 s. So in a week whose tease beats carry nat-ups, there is no tease bed, unless the founder rules that the bed may be held at its under-voice level through a nat-up shorter than one door. The cold open's clean nat frame (bible c) is archival sound and always plays without the bed. The tease bed's written ending reaches -60 dBFS by the title's first frame, and the theme never overlaps it.

## 3. Levels, doors and the room

The founder's numbers are A60's, measured as the mix plays the music (a stereo WAV's channels each at G = 0.707: the mean of the channels' K-weighted power, BS.1770). `news-bed.take.json` records each file three ways: `played` (this convention), `mid` ((L+R)/2), and `sum` (a raw two-channel meter on the file, 3 dB over `played` for a centred cue).

| What | Value |
|---|---|
| Under any voice (narrator) | -39 LUFS short-term (3 s), within +-2, and it holds still. That is 19 dB under the -20 LUFS dialogue. |
| In a gap of 1.2 s or more | Rises over 1.5 s toward -32 LUFS; held through a shorter gap. Back down over 0.25 s before the next word. |
| As delivered | `<cue>.mix.wav` at -32 LUFS integrated (`played`), the gap level. The engine ducks it 7 dB under voice. `<cue>.wav` is the same take unshaped, for the engine to shape with `bed_shape` and level. Both are at the same gain. |
| Door in, door out | At least 1.5 s, raised cosine. A door out ends 0.25 s before a quote's first word; a door in starts 0.5 s after its last word. Two closures less than 3.0 s apart, or an open stretch under 4.0 s, stay closed (no flutter). These are issue 33's reader-gate numbers (`episodes/33/score/build.py`, READER_GATE). |
| Under a quote or archival sound | The music bus is digital zero. Room tone only, from the `amb` bus at -72 dBFS or under (bible j). |
| Entry into a package | The door in ends on the narrator's first word, and never overlaps archival sound or a quote before it. |
| The written ending | Reaches -60 dBFS no later than 2.0 s after the package's last narrator word, and before the next archival sound, quote, bumper or part card. In the tease: by the title's first frame. |
| Rings out | From within 6 dB of its closing level to -60 dBFS in at least 1.5 s (A60 (6)), performed (long releases in the hall), never a fader. |
| Never | Lifted for emphasis, swelled under a fact, or gained up more than the duck's 7 dB. |
| Stereo | Performed, not panned (A58): seated players, a modelled chamber room, an ORTF pair. Correlation at least 0 over the take and every section, mono fold-down loss at most 3 dB per section, true peak at most -1.5 dBTP. No room tone is baked into a bed: the `amb` bus carries the floor under the whole programme, so a bed's rests are digital zero. |
| Bands | Shaped by omnibus's `bed_shape` (sub-bass kept, 150 to 400 Hz cut, treble shelved): low-mids at most 10% and treble at most 2% of the energy over 100 Hz. On a simulated phone speaker the voice's band stays at least 15 dB over the bed's in every 1 s window of speech. |

## 4. The library

Three beds. Each is a through-composed body with marked exits and one or two written endings, performed by one small group that keeps its chairs across the library: a solo contrabass (the pedal) at the back centre, violas left, cellos right, violins left rear, and the upright piano or the bowed vibraphone (never both) right rear. Samples are CC0 only (VSCO 2 Community Edition, the Versilian Community Sample Library); the room is the hall engine's own synthesis.

| Bed | Home | Players | Body | Exits (s) | Endings | Use |
|---|---|---|---|---|---|---|
| `the record` | A, pedal A1 (55 Hz) | contrabass, violas, cellos, violins | 150 s at 48 bpm | 13.75, 26.25, 41.25, 53.75, 67.5, 82.5, 95, 110, 125, 138.75, 150 | 1 settles (the cellos fall to the octave A), 2 stays open (the cellos rise D5 to E5; the fall never comes) | the lead and the longer packages |
| `the ledger` | C, pedal C2 (65 Hz) | contrabass, violas, piano, violins | 120 s at 54 bpm | 11.1, 22.2, 34.4, 45.6, 57.8, 68.9, 81.1, 94.4, 106.7, 120 | 1 settles (the piano steps D5 to C5), 2 stays open (the piano rises C5 to D5 and stops) | packages, alternating with the record |
| `the open` | B, pedal B1 (62 Hz) | contrabass, violas, bowed vibraphone | 50 s at 48 bpm | 10, 18.75, 37.5, 50 | one: the open fifth B and F-sharp left ringing | the tease only |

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
| the ledger | establish (0 to 34 s) | C; A-flat (fifth and ninth only) and back | the pedal, the violas' C, the piano | stated in the piano (C5 D5 A4) |
| | carry (34 to 81 s) | B-flat, F and back | piano single notes, the violas' step | the Lydian form (A5 B5 F#5); over F as D5 E5 B4 |
| | widening (81 to 107 s) | C, the violins' G5 and A5 | all four | augmented in the piano, then the Lydian form over the violins |
| | settle (107 to 122 s) | home | the pedal, the violas | |
| the open | establish (0 to 19 s) | B | the pedal, the violas, the bowed vibraphone (the theme's colour, unquoted) | in the vibraphone (E5 F#5 C#5) |
| | carry (19 to 37.5 s) | G and home | | up a fourth (A5 B5 F#5) |
| | settle (37.5 to 52 s) | E under the F#5, home on the open fifth | | |

**The arc and its payoff.** Inside a bed the arc is a widening, never a climax: the fullest texture and the highest note arrive about two thirds in, at the same level (the short-term loudness stays within +-2 dB of its median for most of every body: measured in section 8). Across the programme the payoff is the theme's, unchanged: the news beds never resolve, the tease's B hands the week to the title's E, and the credits carry the theme to its peak as issue 33 wrote it.

## 6. Placing a bed (the reference placement)

`news-bed/audit.py` implements this as `place()`, `gate_curve()` and `duck_curve()`, for the builder to lift.

1. **One bed span per package**, each with its own door in and its own written ending. Adjacent packages alternate beds (`the record`, `the ledger`), so a story change is heard as a change of home, as a chapter would be.
2. **The bed keeps the narrator's time.** Its clock runs only while its gate is open. Under a quote it pauses and resumes where it left off, so the listener hears its phrases in order and its arc follows the narration's progress, not the clock's.
3. **The ending.** From the package's last narrator word, count back: the ending must reach -60 dBFS by 2.0 s after that word. That fixes the programme time at which the ending starts. The body's clock used up to then is `need`. The ending joins at the first exit `E` of the body for which `E - 2.0 - need` is not before the bed's unused clock. The body then plays from `E - 2.0 - need` on the paused clock, and the ending crossfades in (equal power) over the 2.0 s before `E` on that clock.
4. **No replay in a programme.** A bed used twice in one programme continues where its first span ended, and the second span takes the other ending. Across issues the library recurs by design, as the theme does.
5. **The cue sheet the builder needs per span:** bed, `body_from_s`, `exit_s`, ending, the gate's open windows, the doors, and the lines that close it (quotes, archival sound, declared silences) with their reasons.

## 7. How stories change

One bed per package, not one through-composed bed for the news half. The bed is out at every package boundary anyway: the slate's nat, the out, the first and last quotes. A single long bed would lose its architecture to the gate, and it would make the week one mood. A new home per story tells the ear "a new story" without a word, the way a chapter card does, and lets a story with no bed (an account of violence) sit between two that have one without a hole in a continuous line.

## 8. Measured

The full numbers are in `news-bed/news-bed.take.json` (`audit`). The summary is below; `audit.py` fails on any of the limits named.

MEASURED_SUMMARY

## 9. What the implementing ticket wires (not this one)

- Retire `no-music-under-news` and put in its place: `news-bed-under-voice` (-39 LUFS short-term +-2 under the narrator), `news-bed-gap` (the lift toward -32), `news-bed-doors` (at least 1.5 s each way, no flutter), `no-music-under-archival` (the music bus at digital zero wherever a clip's own sound is up, nat under VO included unless the founder rules otherwise), `news-bed-violence` (no bed on a line or package declared an account of violence), `news-bed-ending` (niente by 2.0 s after the last narrator word; ring-out at least 1.5 s), `news-bed-no-replay`, and `news-bed-not-in-briefs`. `no-music-under-quote` stays.
- The schema: a line-level `silence: intended` with `why: account of violence` (the films' declared silence), and a music cue kind for a placed bed span carrying the fields of section 6, step 5.
- The files: publish the library like issue 33's score (C8: prerelease assets of an `own-score` release), checked by sha256 against `news-bed.take.json` before any frame renders.
- Measure the bed again on the mix with the founder's read: `audit.py --voice <dir>` takes any folder of narration WAVs.

## 10. For the founder to confirm by listening

1. **The bed under narrator lines over footage with its own sound up.** This document reads "under all archival sound" literally: no bed there, so in a full package the bed plays only over maps, stills, documents and muted B-roll. The alternative is a bed under the narrator over nat at -24.
2. **No bed in the brief run.** Decided for the reasons in section 2; the alternative is one continuous run bed that closes for every brief that is an account of violence.
3. **No bed under accounts of violence, and none in issue 37's lead.** The lead plays as voice over room tone.
4. **The tease rule:** no tease bed in a week whose tease beats carry nat-ups, unless the bed may be held through a nat-up shorter than one door.
5. **The levels by ear:** -39 under the voice and the lift in gaps, on the demos (`C:/omnibus-media/score/news-bed/demo/`).

## 11. What the sample palette could not do

- **One dynamic layer.** The VSCO string sections and the solo contrabass are played from their softest recorded layer only, so a phrase's dynamics are velocity (level), not a change of bow pressure or colour. A real section playing *pp* to *p* would change timbre as well as level.
- **The pedal re-bows.** The contrabass samples are a few seconds long, so a held pedal is a sustain loop with an equal-power seam, re-attacked at every phrase. A real player would carry one long bow and change it inaudibly; here the bow change at each phrase is audible as a soft re-attack.
- **No solo cello, no harmonics.** The high cello line is a section (VSCO 2 CE has no solo cello sustain), and nothing in the palette plays string harmonics or *sul tasto*, the texture a bed under speech would ideally use.
- **The piano is the softest of two layers, without a soft pedal.** Its single notes in the ledger are the brightest attacks in the library; a real player with *una corda* would round them.
- **The bowed vibraphone has six bars.** Every note in `the open` is a bar shifted by up to three semitones.
- **The room is modelled,** not recorded: the hall engine's chamber room (image-source reflections and an FDN tail). It is our own synthesis and needs no licence; a real room and real players would need a session.
