# 2026-12-11: P1, the news bed in the engine (placement, lints; no-music-under-news retired for v2)

Builder session, branch `p1/news-bed-wiring`. Implements `episodes/skeleton/score/NEWS-BED.md` section 9 under the
founder's rulings of 2026-12-10 and 2026-12-11.

**Spec ambiguities resolved, and why:**

1. **The violence field is a boolean, `violence`**, on every lead and package part, every tease beat (the tease
   part's `beats`) and every brief (the briefs part's `briefs`, `{id, start_s, end_s, violence}`), and optionally
   `violence: true` on a narrator line. Section 9 named `silence: intended` with `why`; a boolean lets "not violence"
   be stated, so a missing field is told apart from a no and refused (`news-bed-violence`), never guessed.
2. **A bed cue states no times**: `{kind: music, role: news_bed, bed, ending}` in its part's cues; the engine places
   it (`studio/news/newsbed.py`). A writer may pin `ending_at_s`; the pin is held to the fit rule and refused, never
   moved, when it breaks it. This gives `news-bed-ending-fit` a failure a writer can cause.
3. **`no-music-under-news` stays V1 ONLY** (the frozen issue 33, whose lint results are pinned by hash in
   `studio/tests/test_p1_news_bed.py`). For v2 it is retired; its protection against any other music under the news
   is kept as `news-bed-only`.
4. **Plan checks vs mix checks.** Levels, the doors and digital zero in each closure are judged on the bed bus as
   placed (`render.news_bed_lints`); at plan time they would only restate the sheet.
5. **This builder's thresholds** (none is the founder's; the +-2 around -39 is the music director's NEWS-BED.md
   section 3): "holds still" is at least 75% of the 3 s windows under the narrator (gate fully open, before the
   ending) within +-2 dB of -39, and a span with no window to judge warns; in a gap of 1.2 s or more the bed's
   momentary level stays at or under -32 + 2 LU and the duck lifts by more than 0.5 dB; the ending is judged reached
   only when the bed is under -60 dBFS before its window ends.
8. **Review of PR #58.** A36 edges now see the bed's open stretches as placed sound (`plan_edges`), so a clip's own
   sound never carries past its cut under the bed's door; `no-music-under-archival` is also measured as digital zero
   on the bed wherever the placed clips+sot bus sounds. A closed beat's or brief's closure runs to 0.5 s after its
   last line's end when that line crosses its cut. A line's `violence` that is not a boolean is refused. The run's
   door in never starts over its bumper. A rundown story of `category: conflict` written `violence: false` warns.
9. **The endings as the mono bus plays them** (mid, raised by the body's played-minus-mid; measured 2026-12-11 on
   C:/omnibus-media/score/news-bed): time to -60 dBFS and ring-out, against the take record's stereo values used by the
   placement: record-end-1 14.62 s, 2.00 s (stereo 14.78); record-end-2 13.83 s, 2.30 s (14.48); ledger-end-1
   11.23 s, 1.80 s (11.28); ledger-end-2 13.43 s, **1.35 s** (14.12); open-end 11.33 s, 2.30 s (11.68). Every mono
   time is earlier, so the placement's deadline holds. **ledger-end-2 rings out 1.35 s on the mono bus, under the 1.5 s
   floor: `news-bed-ending` will block a render that places it** (issue 37's package 4) until the music director's
   fix (a longer hall release, or the founder's stereo mix in Resolve, a separate ticket). Not waived here.
10. **The bed library in CI: deferred.** `episode-draft.yml` does not yet download the library (as it does the
   own-score release); until a ticket publishes it as a release and adds the step, a draft on Actions that places a
   news bed is refused by `score_check` (its takes are missing) and by the mix (`audio-present`), never silent.
6. **Mono bus level**: the engine plays the stereo `.mix.wav` as its mid raised by the take record's played-minus-mid,
   so the bus sits at the founder's `played` -32 LUFS. The `.mix.wav` is already shaped at 500 Hz; it is not reshaped.
7. **The record's exit at 150 s is never taken** (W3). A span with no stretch that fits its ending has no bed and
   warns (W5).
