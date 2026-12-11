# 2026-12-10: footage, the lever for now is the capture job's R2 keys

**Decision (founder, 2026-12-10, in chat through AskUserQuestion):**

- The lever for more footage, for now, is the capture job's missing R2 keys. `.github/workflows/capture.yml` skips its "Capture into R2" step when the R2 secrets are not set, so the week's pool does not reach the private bucket `omnibus-capture`.
- Issue 37 is sourced after the fact, and its footage share is expected to be low.
- No new rights class is opened. The licence allowlist in `scripts/lib/rights/licences.mjs` is unchanged.

**Why:** capture already lists the week's federal, Commons, DVIDS, VOA and NASA items; it only needs the keys to keep them. That adds footage without widening the rights policy.

**Answers:** part of note 4 in Agentique `reports/omnibus-35-founder-notes.md` (footage about 15% of screen time). This takes its lever (c), a full week of capture. Levers (a) editorial-use institutional footage and (b) fair-use excerpts are not opened.

**Supersedes:** nothing.

**Enforced by:** setting the R2 secrets is a repo-settings action outside git. Each capture run shows which of its two capture steps ran: into R2, or into the run's artifact when R2 is not configured. Opening any new rights class still needs its own decision file, as `CLAUDE.md`'s Rights section requires.
