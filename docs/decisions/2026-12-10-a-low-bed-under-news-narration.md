# 2026-12-10: a low music bed under news narration

**Decision (founder, 2026-12-10, in chat through AskUserQuestion):**

- A low music bed plays under news narration that is not a quote, at about -39 LUFS short-term under the voice. This is the films' A60 bed level (Agentique `doctrine/decisions/2026-12-07-voices-camera-sound.md`, amendment of 2026-12-08 evening).
- The bed drops out to room tone under every quote and under every archival speaker.
- Operational radio may keep a low bed at about -45 LUFS, as in the films' per-line `archival_bed: silence | low` (default silence).

**Why:** the issue 35 draft's news segments were voice over room tone, and the founder noted "No background music?" (note 3 in Agentique `reports/omnibus-35-founder-notes.md`). This is that note's option (c).

**Supersedes:** show bible v2 section j's no music under news. The 2026-11-13 founder ruling of no music under any quote stands, and this decision keeps it.

**Enforced by:** today the `no-music-under-news` lint (`studio/news/lints.py`) still blocks any music cue over a news part. It keeps blocking until the ticket that builds the bed retires it and puts a bed-level check in its place. `no-music-under-quote` stays.
