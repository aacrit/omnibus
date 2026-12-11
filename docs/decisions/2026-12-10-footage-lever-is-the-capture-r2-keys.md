# 2026-12-10: footage, the lever for now is the capture job's R2 keys

**Decision (founder, 2026-12-10, in chat through AskUserQuestion):**

- The lever for more footage, for now, is the capture job's missing R2 keys. `.github/workflows/capture.yml` skips its "Capture into R2" step unless the secrets `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` and `R2_ACCOUNT_ID` are all set. `R2_ACCOUNT_ID` is set; the other two are not. The repo variable `CAPTURE_R2_ENABLED` must also be set to "true", so `verify-production` reads the capture heartbeat.
- Issue 37 is sourced after the fact.
- No new rights class is opened. The licence allowlist in `scripts/lib/rights/licences.mjs` is unchanged.

**Why:** capture already lists the week's federal, Commons, DVIDS, VOA and NASA items; it only needs the keys to keep them in the private bucket `omnibus-capture`. Issue 37's footage share is expected to be low, but part of its pool can still be recovered. A run without R2 keeps its public-domain and Creative Commons proxies as a workflow artifact for 14 days, and `node scripts/capture-r2.mjs --root <downloaded artifacts>` backfills them into R2. If the keys land by about 14 Dec, the runs from the start of issue 37's week (30 Nov) are still inside that window; after that, its earliest days drop out one by one. Editorial-use items in those runs were kept as URL and evidence only.

**Answers:** part of note 4 in Agentique `reports/omnibus-35-founder-notes.md` (footage about 15% of screen time). This takes the full-week-of-capture lever. No other lever in that note was opened.

**Supersedes:** nothing.

**Enforced by:** setting the two secrets and the variable is a repo-settings action outside git. Each capture run shows which of its two capture steps ran: into R2, or into the run's artifact when R2 is not configured. Opening any new rights class still needs its own decision file, as `CLAUDE.md`'s Rights section requires.
