# 2026-12-11: omnibus media on C: only; D: off

**Decision (founder, 2026-12-11, in chat through AskUserQuestion):** omnibus media go on C: only. D: is not read or written until a new drive arrives, or the cable or port is proven.

**How it was reached.** Earlier the same day the founder ruled "use D: fully" (options offered: soak-test then scratch only, keep D: off, use D: fully). That ruling rested on the CoS's report at 09:29 of no disk warnings in the previous 12 hours. From 09:43 the drive logged warnings again, and by 14:15 its volume had dropped off the system. The CoS reported this and asked again, and the founder chose "C: only, D: off". This decision replaces the morning's ruling.

**What was known.** D: is the external SanDisk PRO-G40 USB drive (931 GB, exFAT). The Windows System log showed:
- about 5,900 warnings from 2 to 7 Dec 2026 (disk 153, IO retried at block 0; UASPStor 129, link resets), 3,353 of them on 5 Dec;
- three exFAT 50 events, "Delayed Write Failed ... D:\. The data has been lost", on 2, 5 and 6 Dec;
- on 11 Dec, after reconnection, 131 disk 153 and 334 UASPStor 129 events between 09:43 and 14:15, after which Windows listed the disk but no D: volume.

**Takes:** unchanged. The founder's takes stay on C: only (`C:/void-takes`) under the founder-voice custody rule (Agentique `doctrine/decisions/2026-12-04-recording-hub.md`). That rule is doctrine and neither ruling reached it.

**Disk budget.** C: had 17.3 GB free at 14:17 on 11 Dec. The engine keeps a 10 GB floor on C: (`MIN_FREE_GB` in `studio/engine/render.py`). One show's intermediates are about 4 GB, so finished worktrees, their `node_modules` and old intermediates are removed as each step lands.

**What the guards cover today:**
- `scripts/pull-render.mjs` checks each pulled file against its sha256 once, when it is pulled. Files the laptop writes itself (the engine's layers and stems, Resolve's master) are not hashed.
- No code yet copies a master off the laptop. The R2 route is off until `docs/tickets/C9-r2-route.md` lands, so a master's only copy is the one on C: until then.

**Enforced by:** today, nothing in code: the default media root in `scripts/pull-render.mjs` and `studio/engine/mediaroot.py` is still `D:/omnibus-media`, and runs must set `OMNIBUS_MEDIA_ROOT=C:/omnibus-media` until the follow-up in `docs/tickets/P1-followups.md` (item 8) changes the default.

**Supersedes:** confirms the constraint line in `docs/decisions/2026-12-10-charter-founder-read-and-resolve-weekly.md` ("D: is failing"; the weekly route must fit C:), and replaces the founder's earlier 2026-12-11 "use D: fully".
