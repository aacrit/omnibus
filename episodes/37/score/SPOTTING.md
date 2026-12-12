# Issue 37: the news bed's spotting (the first application)

Music director, 2026-12-11. Rules: `episodes/skeleton/score/NEWS-BED.md`. The library: `episodes/skeleton/score/news-bed/`. The founder's rulings: `docs/decisions/2026-12-11-news-bed-spotting-founder-ruling.md`.

This sheet is spotted at the rundown's level (`episodes/37/rundown.json`). Issue 37 has no screenplay and no recorded read yet (the founder reads it: `docs/decisions/2026-12-10-issue-37-is-the-first-founder-read-episode.md`). So no gap map exists, and no in or out times are given.

Once the screenplay's lines and the founder's read exist, every span below is placed by the reference placement (NEWS-BED.md section 6) and measured again on the mix with that read. Every ending is held to the fit rule: it is never paused, and it lands only in an open stretch at least as long as its time to -60 dBFS plus one 1.5 s door.

All four packages are document packages on today's record (0 s of cleared moving picture). The narrator speaks over maps, documents and stills, and the bed may play under every narrator line that is not closed below. If a story gains cleared footage, its lines over footage with sound up lose the bed (NEWS-BED.md section 2).

| Part | Story | Bed | Function | Entry and exit | Closed (room tone only) and why |
|---|---|---|---|---|---|
| Tease, beat 1 | Fort Hood, the execution of Nidal Hasan | closed | | | An account of violence (an execution by firing squad). The narrator's line plays over room tone. |
| Tease, beats 2 to 4 | Israel's coalition; Gaza; Kim Jong Un in China | `the open` from 0 | establish, then hand to the title | The door in starts on the cut into beat 2 and runs over its first 1.5 s. If beats 2 to 4 stay open, they make one stretch of 21 to 30 s. `open-end` needs 13.2 s with its door, so it fits and lands under beats 3 and 4, reaching -60 dBFS by the title's first frame. | Beat 3 closes if its line recounts the strikes (the 1 Dec strikes or the 6 Dec strike on Hamas's military commander), as an account of violence. Then beats 2 and 4 are single-beat stretches of 7 to 10 s, `open-end` fits neither, and the tease has no bed until the short tease ending exists (NEWS-BED.md W5). A beat that carries footage with its own sound up, or a bite, closes too (none can on today's record). For the writer: if beat 3 names the force or the floods, the tease keeps its bed. |
| Title | | none (the theme) | | Hard cut | |
| Lead | Fort Hood: the Army's execution of Nidal Hasan | none | | | An account of violence for the whole package (founder ruling). Voice over room tone, every quote as always. |
| Package 2 | Israel: Eisenkot's attempt to form a government | `the ledger` from 0 | carry | The door in ends on the first narrator word after the slate. Ending 1 (settles) at the exit the placement picks, in a stretch of at least 12.8 s. | Every page read and every bite (Eisenkot, Netanyahu, Bennett's faction): quotes. |
| Package 3 | Gaza: the stabilization force, the floods, the strikes | `the record` from 0 (the lead used none of it) | carry | As above. Ending 2 (stays open), in a stretch of at least 16.0 s. | Every line on the 1 Dec strikes and on the 6 Dec strike on Hamas's military commander: accounts of violence. The US general's statement and every page read: quotes. The flood lines keep the bed, and it never rises there. An open stretch under 4 s between closures stays closed (no flutter). |
| Package 4 | Kim Jong Un's state visit to China | `the ledger`, continuing from where package 2's span ended | carry | As above. Ending 2, the one package 2 did not take, in a stretch of at least 14.03 s (its time to -60 dBFS, 12.53 s as re-rendered, plus one door). By the founder's ruling of 2026-12-11 it never joins at the ledger's 68.889 s exit. That is pending: until `p1/news-bed-ringout` lands, the engine can still place it there. | Every page read and bite: quotes. |
| Bumper, Around the world | | none (the sting) | | | |
| Around the world | ten briefs | `the record`, one span continuing from where package 3's span ended; ending 1 (package 3 took ending 2) | carry, held still at -39 under the run | The door in ends on brief 1's first word. The duck holds through the run. Ending 1 lands under briefs 6 and 7 and reaches -60 dBFS by the cut into brief 8, or 0.25 s before brief 8's first word if that is sooner. The bed stays out through briefs 8 to 10, so the Echo bumper's sting enters over room tone. | Closed cut to cut by the briefs rule (founder ruling 2026-12-11); see the table below. |
| Bumper, The Echo | | none (the sting) | | | |
| The Echo | Suez 1956 | the Echo's own bed, not a news bed | | Enters on the dissolve | The Echo's own spotting; its bed is never under an account of violence (bible j). |
| Room, sign-off, credits | | none; the theme under the credits | | | The 2.0 s room is declared. |

**The briefs, brief by brief.** The founder ruled the briefs rule on 2026-12-11, and ruled brief 10 an account of violence. The order is `briefs_order` in `episodes/37/rundown.json`. On today's record every brief is pictured by a map or a still, so none is closed for footage sound. A brief that gains cleared footage with its sound up closes too.

| # | Brief | Bed | Why |
|---|---|---|---|
| 1 | The Supreme Court hears the AR-15 ban cases | open | A hearing on a law. If its line recounts a shooting, it closes. |
| 2 | India's parliament passes the delimitation bills | open | |
| 3 | The California forest and peak renamed for John Wayne | open | |
| 4 | Israeli settlers attack churches and a monastery in the West Bank | closed | An account of violence (an attack). The door out runs over the last 1.5 s of brief 3. The door in runs over the first 1.5 s of brief 5. |
| 5 | The Ebola outbreak in the DRC | open, never rising | Deaths by disease are not violence. That reading is the music director's (NEWS-BED.md row 23). |
| 6 | John Bolton sentenced to six months | open | |
| 7 | Congress passes the permitting act | open | The run's last open brief. Ending 1 reaches -60 dBFS by the cut into brief 8. |
| 8 | Militants attack the Reko Diq mining camp | closed | An account of violence; eight dead. Briefs 8 to 10 make one closure, which ends the run. |
| 9 | Houthi drones intercepted over Riyadh | closed | An account of violence (an attack). |
| 10 | Five workers die in an explosion at the nuclear centre in Sarov | closed | An account of violence: the founder's ruling, 2026-12-11. |

**The checks.**
- **Four briefs closed.** Briefs 4, 8, 9 and 10 are closed, all as accounts of violence. The first draft of NEWS-BED.md said five of ten were; that was a miscount.
- **Two open stretches.** Briefs 1 to 3, and briefs 5 to 7. Each is three briefs, 24 to 45 s, so each is open well over the 4.0 s no-flutter floor.
- **The half rule.** Six of the ten briefs are open. At equal brief lengths they hold 60% of the run's narrator time. The rule holds unless the open briefs average under two thirds of the closed briefs' length; at the bible's extremes (open briefs all 8 s, closed briefs all 15 s) they hold 44%. Check it on the screenplay. If it fails, the run has no bed.
- **The ending fits.** The run's last open stretch is briefs 5 to 7, at least 24 s at the bible's shortest briefs. Ending 1 needs 14.78 s to -60 dBFS plus 1.5 s for the door, which is 16.3 s, so it fits at any legal brief lengths. No earlier stretch is needed.

**Share of the programme.** Before its closures, the bed sounds for roughly three minutes of a programme of about twelve:
- about 30 to 45 s of narrator time in each of packages 2 to 4;
- about 20 s in the tease;
- about 60 s in the six open briefs.

**What the screenplay must state for this to be checkable:**
- on each tease beat and narrator line that recounts violence, `silence: intended` with `why: account of violence`;
- on the lead, the same at the part level;
- on briefs 4, 8, 9 and 10, the same at the brief level;
- on every package, the tease and the brief run, the bed span's fields (NEWS-BED.md section 6, step 5).
