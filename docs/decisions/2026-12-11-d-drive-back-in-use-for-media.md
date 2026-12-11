# 2026-12-11: D: is back in use for media; takes stay on C:

**Decision (founder, 2026-12-11, in chat through AskUserQuestion, offered three options: soak-test then scratch only, keep D: off, use D: fully):** use D: fully. The media root goes back to `D:/omnibus-media`, the default in `scripts/pull-render.mjs` and `studio/engine/mediaroot.py`.

**What it does not change:** the founder's takes stay on C: only (`C:/void-takes`), under the founder-voice custody rule (Agentique `doctrine/decisions/2026-12-04-recording-hub.md`). `studio/news/voicing_manifest.py` refuses a take on D: for that reason, not for the drive's health.

**Why:** C: had 24 GB free on 2026-12-11, against the 12 GB floor heavy jobs keep, so one show's intermediates (about 4 GB) left little room.

**What was known when it was decided:** D: is the external SanDisk PRO-G40 USB drive (931 GB, exFAT). The Windows System log showed about 5,900 disk warnings on it from 2 to 7 Dec 2026 (event 153, IO retried at block 0; UASPStor 129, link resets), peaking at 3,353 on 5 Dec, and none in the 12 hours after it was reconnected on 11 Dec. Windows reported it healthy and its dirty bit clear. The same drive caused the 10 Oct blue screen and has exFAT corruption history. Agentique `doctrine/decisions/2026-12-10-resolve-only-finishing.md` still calls D: failing; that file is the doctrine session's.

**Guards that stay:**
- `scripts/pull-render.mjs` (`dirtyRefusal`) refuses to write to a non-system Windows volume whose dirty bit is set or cannot be read.
- Every pulled file is checked against its sha256 before use, so a bad write costs a re-pull or a re-render, never a silent bad master.
- Nothing whose only copy is on D: is a record: records, ledgers and decisions live in git, and masters are published to R2 at release.

**Supersedes:** for omnibus media only, the constraint line in `docs/decisions/2026-12-10-charter-founder-read-and-resolve-weekly.md` that says "D: is failing" and that the weekly route must fit C:'s free space.
