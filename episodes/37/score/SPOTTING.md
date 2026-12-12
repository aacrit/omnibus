# Issue 37: the news bed's spotting (the first application)

Music director, 2026-12-11. Rules: `episodes/skeleton/score/NEWS-BED.md`. The library: `episodes/skeleton/score/news-bed/`.

This is spotted at the rundown's level (`episodes/37/rundown.json`). Issue 37 has no screenplay and no recorded read yet (the founder reads it: `docs/decisions/2026-12-10-issue-37-is-the-first-founder-read-episode.md`), so no gap map exists, and in and out times are not given. Every span below is placed by the reference placement (NEWS-BED.md section 6) once the screenplay's lines and the founder's read exist, and is measured again on the mix with that read. All four packages are document packages on today's record (0 s of cleared moving picture), so the narrator speaks over maps, documents and stills, and the bed may play under every narrator line that is not closed below. If a package gains cleared footage, its lines over footage with sound up lose the bed (NEWS-BED.md section 2).

| Part | Story | Bed | Function | Entry and exit | Closed (room tone only) and why |
|---|---|---|---|---|---|
| Tease, beat 1 | Fort Hood, the execution of Nidal Hasan | none | | | Declared silence: an account of violence (an execution by firing squad). The narrator's line plays over room tone. |
| Tease, beats 2 to 4 | Israel's coalition; Gaza; Kim Jong Un in China | `the open` from 0 | establish, then hand to the title | Door in (1.5 s) after beat 1's last word, ending on beat 2's first word. The ending (`open-end`) lands under beat 4's line and reaches -60 dBFS by the title's first frame. | Beat 3 if its line recounts the strikes (the 1 Dec strikes or the 6 Dec strike on Hamas's military commander): an account of violence. If beat 3 names the force or the floods, the bed holds. A beat that carries a sound bite: a quote. |
| Title | | none (the theme) | | Hard cut | |
| Lead | Fort Hood: the Army's execution of Nidal Hasan | none | | | Declared silence for the whole package: an account of violence. Voice over room tone, every quote as always. |
| Package 2 | Israel: Eisenkot's attempt to form a government | `the ledger` from its first unused second (0) | carry | Door in ending on the first narrator word after the slate. Ending 1 (settles) at the exit the placement picks. | Every page read and every bite (Eisenkot, Netanyahu, Bennett's faction): quotes. |
| Package 3 | Gaza: the stabilization force, the floods, the strikes | `the record` from 0 (the lead used none of it) | carry | As above. Ending 2 (stays open). | Every line on the 1 Dec strikes and the 6 Dec strike on Hamas's military commander: accounts of violence. The US general's statement and every page read: quotes. The flood lines keep the bed and it never rises there. If what is left open is under 4 s between closures, it stays closed (no flutter). |
| Package 4 | Kim Jong Un's state visit to China | `the ledger`, continuing from where package 2's span ended | carry | As above. Ending 2 (the other ending from package 2's). | Every page read and bite: quotes. |
| Bumper, Around the world | | none (the sting) | | | |
| Around the world | ten briefs | `the record`, one span continuing from package 3's span, ending 1 (package 3 took ending 2) | carry, held still at -39 under the run | Door in (1.5 s) ending on brief 1's first word. The duck holds through the run. Ending 1 lands under brief 10 and reaches -60 dBFS by the Echo bumper's first frame. | Closed cut to cut, per the briefs rule (NEWS-BED.md section 2, a proposal); see the table below. |
| Bumper, The Echo | | none (the sting) | | | |
| The Echo | Suez 1956 | the Echo's own bed, not a news bed | | Enters on the dissolve | The Echo's own spotting; its bed is never under an account of violence (bible j). |
| Room, sign-off, credits | | none; the theme under the credits | | | The 2.0 s room is declared. |

**The briefs, brief by brief** (founder ruling 2026-12-11: a bed under the briefs; the gate is the music director's proposal). The order is `briefs_order` in `episodes/37/rundown.json`. On today's record every brief is pictured by a map or a still, so none is closed for footage sound. A brief that gains cleared footage with its sound up closes too.

| # | Brief | Bed | Why |
|---|---|---|---|
| 1 | The Supreme Court hears the AR-15 ban cases | open | A hearing on a law. If its line recounts a shooting, it closes. |
| 2 | India's parliament passes the delimitation bills | open | |
| 3 | The California forest and peak renamed for John Wayne | open | |
| 4 | Israeli settlers attack churches and a monastery in the West Bank | closed | An account of violence (an attack). Door out over the last 1.5 s of brief 3, ending on the cut. Door in over the first 1.5 s of brief 5. |
| 5 | The Ebola outbreak in the DRC | open, never rising | Deaths by disease are not violence (NEWS-BED.md row 23). |
| 6 | John Bolton sentenced to six months | open | |
| 7 | Congress passes the permitting act | open | |
| 8 | Militants attack the Reko Diq mining camp | closed | An account of violence; eight dead. Briefs 8 and 9 make one closure. |
| 9 | Houthi drones intercepted over Riyadh | closed | An account of violence (an attack). |
| 10 | Five workers die in an explosion at a Russian nuclear centre | open, never rising | Deaths by accident: the music director's reading, which the founder has not ruled on. If the founder rules it violence, briefs 8 to 10 make one closure, the run's ending lands under brief 7 and reaches -60 dBFS by the cut into brief 8. |

Three of the ten briefs are accounts of violence (4, 8, 9). The first draft of NEWS-BED.md said five; by its own definition that was a miscount. Seven briefs are open, which is well over half of the run's narrator time, so the run has a bed. Brief 5, the one brief left open between two closures (4 and 8 to 9), is open for at least 5 s between its doors, over the 4.0 s floor at which the gate stops fluttering.

**Share of the programme.** The bed sounds for roughly three minutes of a programme of about twelve, before its closures: about 30 to 45 s of narrator time in each of packages 2 to 4, about 20 s in the tease, and about 70 s in the open briefs.

**What the screenplay must state for this to be checkable:** on each tease beat and narrator line that recounts violence, `silence: intended` with `why: account of violence`; on the lead, the same at the part level; on briefs 4, 8 and 9, the same at the brief level; and on every package and the brief run, the bed span's fields (NEWS-BED.md section 6, step 5).
