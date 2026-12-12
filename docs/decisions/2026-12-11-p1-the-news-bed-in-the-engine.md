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
5. **"Holds still"**: at least half of the 3 s windows under the narrator, gate fully open, before the ending, within
   +-2 dB of -39 (the tease measured 50%).
6. **Mono bus level**: the engine plays the stereo `.mix.wav` as its mid raised by the take record's played-minus-mid,
   so the bus sits at the founder's `played` -32 LUFS. The `.mix.wav` is already shaped at 500 Hz; it is not reshaped.
7. **The record's exit at 150 s is never taken** (W3). A span with no stretch that fits its ending has no bed and
   warns (W5).
