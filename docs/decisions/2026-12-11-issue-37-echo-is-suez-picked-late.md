# 2026-12-11: issue 37, the Echo is Suez 1956, picked late and disclosed

**Decision (founder, 2026-12-11, through AskUserQuestion on PR #49, relayed by the coordinator):** issue 37's Echo is Suez 1956. The founder named the pairing: the first UN force deployed after a ceasefire, set beside Gaza's stabilization force (package 3, `gaza-stabilization-force`).

**A late pick, disclosed.** This follows issue 35's precedent (`2026-11-22-t9b-the-echo-for-issue-35-is-yalta-picked-late.md` on PR #43):

- The pick was made after the week of 30 Nov to 6 Dec 2026 and its stories were known.
- It comes from outside the five entries of `ledgers/echo-bank.json`. Its record is void news's history bank entry `suez-crisis` (`data/history/events/suez-crisis.yaml`), read at void news commit bb438244, the commit the week record is read at. Both `rundown-edit.json` and `data/week-37.json` name that commit.
- Bible g's advance-pick rule therefore cannot pass. The week page `/e/37` says so now. The sources page and the credits will say so when they are built.

**Where it is recorded:**

- `episodes/37/rundown-edit.json` holds the pick in `echo`, with `advance_pick: false` and the late-pick statement. `episodes/37/rundown.json` carries it as written.
- `data/week-37.json` names `suez-crisis` as the week's echo, rebuilt by `scripts/normalise-week.mjs --echo suez-crisis --echo-picked-late 2026-12-11`. The flag writes `echo.picked` (`advance: false`, `on: 2026-12-11`) into the record. From it, the page prints: "Picked on 11 Dec 2026, after this week's stories were known, from outside the programme's echo bank." Under that line the span is labelled "The record's span". Its status is `candidate`, because no `--echo-horizon` is given and the approve-before-render ask has not been answered. Until a horizon is given, the record's horizon reads the history record's own span (`July 26 - November 7, 1956`). That is the normaliser's default, not a date this PR sets.

**Not decided here:**

- the Echo's own horizon date, inside the record's span (1956);
- the Echo's content, its sources and `episodes/37/echo-pick.json`.

The screenplay ticket writes these. No date or fact is set for them in this PR.

**Supersedes:** nothing outside issue 37.
