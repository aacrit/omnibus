# 2026-12-11: labelled file footage never sets a story's shape

**Decision (founder, 2026-12-11, through AskUserQuestion, relayed by the coordinator on PR #57).** Labelled file footage does not change a story's shape. Issue 37's package 4 stays a document package, and its file b-roll airs as labelled cutaways.

**Why it came up.** After the verifier's reviews, package 4 (Kim Jong Un's state visit) had 58.286 s of labelled file b-roll and no footage of the week. The normaliser counted that b-roll toward the 30 s cap (`2026-11-21-t2-footage-cleared.md`), so the story's shape changed from document to full.

**How it is enforced: a normaliser rule, never a hand edit of the generated rundown.**

- **The count.** `footageByStory` in `scripts/lib/rundown2.mjs` (read by `scripts/normalise-rundown.mjs`) leaves every ledger item that carries `file_footage` out of `footage_cleared_s`. That is the count the cap reads to set the shape, and the count the rundown lints and `studio/news/rundown_shape.py` check against.
- **Where file footage goes instead.** It is listed apart, in the story's `footage.file_footage` (id and seconds), with the total in `file_footage_s`.
- **Older records.** Both fields appear only when a story has file footage. A rundown without any is written exactly as before: week 33's and issue 35's rebuild byte for byte.

This amends `2026-11-21-t2-footage-cleared.md`: an item that carries `file_footage` is no longer counted in `footage_cleared_s`.

**Issue 37 at 7401726.**

| Story | Shape | `footage_cleared_s` | `file_footage_s` |
|---|---|---|---|
| package 4 | document | 0 | 58.286 |
| brief 7 | brief | 60 | not set |
| brief 9 | brief | 0 | 30.809 |

**Enforced by:** `tests/rundown2.test.ts`. One test shows that file footage alone, past the cap, keeps a document shape. The existing byte-for-byte rebuilds still hold for week 33, issue 35 and issue 37.
