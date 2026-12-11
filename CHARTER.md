# Charter

At most 5 surfaces for v1. Any surface added later needs a charter amendment. From the G1 brief (2026-11-11). Kill dates assume the pilot airs by 2026-12-14 and are re-dated at G3.

| Surface | Why | Justifying user event | Kill date |
|---|---|---|---|
| Home `/` | The latest episode, the programme guide (next airtime, past weeks), what the programme is in three lines | `episode_started` | 2027-03-14 |
| Episode `/e/<issue>` | Our own player (1080p and 720p from R2, range requests, no cookies), chapters, captions, transcript. In Spark: the week's record as a page, `/e/32` "Week 32, in sources" (`week_opened`) | `episode_completed` | 2027-03-14 |
| Sources `/e/<issue>/sources` | Every shot to its source, licence, credit and treatment; the ladder data behind every board; the echo's horizon and sources; the voice disclosure; corrections | `source_opened` | 2027-03-14 |
| Corrections `/e/<issue>/correct` | Anyone can flag an error; accepted corrections are read in the next episode and listed here | `correction_submitted` | 2027-03-14 |
| Studio (local CLI `omnibus`, the cloud drafting routine, the Board ask) | Snapshot, rundown, screenplay, lints, narration (the founder's read in the local recording hub, with the labelled Kokoro fallback for clock weeks per the 2026-12-04 hub rule; takes stay on C: only, never in Actions, git or D:), render (the engine builds layers and stems, loom assembles the Resolve timeline, Resolve finishes), QC, publish | `episode_published` | 2027-03-14 |

Amended 2026-12-10 by the founder: the founder's read and Resolve finishing join the Studio row (`docs/decisions/2026-12-10-charter-founder-read-and-resolve-weekly.md`).

`/privacy` (aggregate counts, the form, the rate limit) and `/feed.xml` ship with Home. Events other than `page_view`, `episode_completed` and `week_opened` are added to `contract.yaml` by the ticket that builds their surface.

## Kill criteria

Aggregate counts in D1 (`/e`'s `event_counts`); nothing per person. No money changes hands.

- **Cadence.** Fewer than 3 episodes aired in any rolling 4 weeks after the pilot: archive. Measured by `episode_published` rows in D1, written by the publish step.
- **Audience, site.** 2027-03-14 (pilot + 90 days): fewer than 600 `episode_completed` in total: archive.
- **Audience, YouTube** (armed only when YouTube publishing starts). 90 days after the first public YouTube episode: fewer than 6,000 YouTube views across all episodes (`videos.list?part=statistics`, read once a day by a GitHub Action into D1) and fewer than 600 site `episode_completed` in the same 90 days: archive. Dormant until then, and the G4 card says so.
- **Cost.** Two consecutive episodes each consuming more than 15% of the week's Claude usage (logged to the registry row by the drafting session): pause and re-scope before the next edition.

`week_opened` (the Spark unit) is reported on the G4 card beside these counts and never substitutes for `episode_completed`.

Reading the counts: every count is capped by its daily ceiling, and a browser-sent one can be inflated by anyone who posts to `/e`. So the G4 packet shows each count's day-level spikes (days at or near a ceiling, or far above the usual day) next to the totals, and a total carried by a spike is read as suspect, not as progress.

## Not in v1

- YouTube publishing before the Data API audit passes; Shorts or clips; comments; accounts; dubbing or non-English subtitles; live; guests or interviews.
- Any opinion segment (the weekly edition's generated opinions are not used).
- Day-precision "on this day" history (the echo matches by mechanism, not by date).
- PeerTube; a US edition; a mobile app.
- Any product-side LLM call.

## Workflows: 8 (gate, verify-production, branch-prune, snapshot, studio-full, episode-draft, probe-hosts, capture)

`studio-full` (added 2026-11-12) runs the lifted engine's whole test suite (`studio/tests`, about 2,560
cases); the per-commit `gate` runs only a fast subset (`docs/decisions/2026-11-12-studio-test-s-real-ci-timings-every-test-tweak-and-main-s-branch-prote.md`).
`episode-draft` (added 2026-11-13, C8) renders an episode's CPU-heavy draft on Actions, dispatched by hand per episode: the graphics, the Kokoro narration, the sources, and the engine's draft with its layers and stems. The founder's takes never go there, and every episode is finished in Resolve (`docs/decisions/2026-11-13-c8-the-cpu-heavy-draft-runs-on-github-actions-episode-draft-yml.md`, `docs/decisions/2026-12-10-charter-founder-read-and-resolve-weekly.md`).

`probe-hosts` (added 2026-11-13, C0 of the footage capture) is manual dispatch only: it probes the capture
job's hosts once with the fetcher's honest identity, no retries (`docs/decisions/2026-11-13-c0-the-capture-hosts-probed-once-from-github-actions.md`).

`capture` (added 2026-11-13, C6 of the footage capture, the Studio row) runs three times a day: it keeps the
week's federal, Commons, DVIDS, VOA and NASA items with their evidence and a <=480p proxy in the private R2
bucket `omnibus-capture`, and the week's pool once per weekly issue (`docs/decisions/`).
