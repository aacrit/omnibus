# 2026-12-11: the founder may waive a line's cleanliness, never its words

**Decision (founder, 2026-12-11, in chat through AskUserQuestion):** the per-line waiver applies on omnibus, issue 37 included. The founder may accept one of their own lines that fails the voice-clean check (hiss, the floor between words, cleanliness) instead of re-recording it. A word-accuracy failure (a misread, a coverage or substitution failure) can never be waived, and that line still waits for the next sitting.

- The waiver is the one void document built in RH-11 (document@e56b0e4, founder ruling 2026-12-06): a narration line read by the founder carries `voice_clean_waiver: {by: "founder", date: "YYYY-MM-DD", ruling: "<the founder's words>"}`. Only a well-formed waiver by the founder counts.
- A waived line is still measured. voice-clean journals it as a warning that names the ruling, plus a decision recording the waiver. The render is not refused.
- What a waiver never covers: a take read against another text (its text_sha256 differs, so the line goes to pickups), a misread found by the recording hub's word-accuracy check, a line not recorded, a take outside the custody rule, or a synthetic line.

**Why:** the issue 37 ruling stops a weak read from being filled by another voice. A line that is read correctly but carries some room noise is still the founder's own read of the right words, and the founder can accept it as it is.

**Narrows:** `2026-12-10-issue-37-unrecorded-lines-wait-for-the-next-sitting.md`. Under that ruling, a line "whose pickups fail" waited for the next sitting. A line whose pickups fail voice-clean alone may now air under the founder's waiver. A line whose pickups fail on its words still waits. An unrecorded line still waits, and nothing fills it.

**Supersedes:** nothing else.

**Enforced by:**

- `studio/engine/render.py`: `voice_clean_waiver` and `_journal_clean_human` (lifted from document@e56b0e4) read the waiver only in `journal_take`'s voice-clean branch for a human read. A malformed waiver is refused as `voice-clean-waiver`.
- `studio/news/voicing_manifest.py`: `human_problems` (narrator-takes-voiced, voicing-manifest) never reads a waiver. Stale-text, missing-line and custody refusals block whatever the line states.
- `studio/tests/test_p1_human_narrator.py`: the three waiver-boundary tests (`test_a_waiver_never_covers_a_misread_a_stale_take_a_missing_line_or_custody`, for issues 37 and 38; `test_a_waiver_covers_voice_clean_and_nothing_else_in_the_take_lints`).
- Word accuracy itself is judged by the recording hub before a take is approved (Agentique `doctrine/decisions/2026-12-04-recording-hub.md`: the only check that can refuse a take). The engine sees only its result, a take whose text_sha256 matches its line.
