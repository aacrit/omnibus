# 2026-12-10: charter amendment, the founder's read and Resolve finishing on the weekly path

**Decision (founder, 2026-12-10, in chat through AskUserQuestion; both parts approved):**

- (a) "A founder voice-recording workflow" leaves `CHARTER.md`'s Not in v1 list. The Studio row's narration is now the founder's read in the local recording hub, with the labelled Kokoro fallback for clock weeks (past 3 unrecorded lines, the whole show falls back). Takes stay on C: only, never in Actions, git or D:, per the hub's custody rule. Both rules are from Agentique `doctrine/decisions/2026-12-04-recording-hub.md`.
- (b) "Resolve finishing on the weekly path (per-episode opt-in only)" leaves the Not in v1 list. Resolve finishing becomes the weekly route: the engine builds the layers and the stems, loom assembles the Resolve timeline (.drp), and Resolve finishes. This follows Agentique `doctrine/decisions/2026-12-10-resolve-only-finishing.md`.

The charter edit is minimal: the Studio row's Why column names both, an amendment line under the table points here, the two items leave Not in v1, and the `episode-draft` workflow line states its part in the new route. No surface is added, so the row count and the kill dates are unchanged.

**Why:** the founder wants their own voice on the weekly show, and a Resolve timeline makes a fix (a voice line, a trim, a fade) a timeline edit instead of an engine change and a full re-render.

**Constraint:** from the Resolve decision: intermediates are large, C: has about 16 GB free, and D: is failing. The weekly route's intermediate codec and disk budget must fit C:'s free space.

**Supersedes:** the two Not in v1 items above, and the per-episode opt-in for Resolve finishing.

**CLAUDE.md:** checked line by line. No line contradicts either part (it names no recording workflow and no finishing route), so it is not changed.

**Enforced by:**

- Custody: the hub's path guard (Agentique RH tickets) refuses D: and git working copies. An audio rule in the secret scan is planned in the RH tickets and not built. Today only `.gitignore`'s `*.wav` and `*.mp3` keep a take out of git, and `git add -f` or a `.flac` or `.m4a` file gets past it.
- The weekly Resolve route's own checks (the export passing the same final checks before release) are a later ticket in this repo.
