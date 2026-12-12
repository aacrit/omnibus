# 2026-12-11: the news bed's spotting, the founder's ruling

**Decision (founder, 2026-12-11, through AskUserQuestion on PR #56, relayed by the coordinator, in two rounds):**

1. No bed over footage with its own sound up. This was the music director's proposal, accepted.
2. No bed under accounts of violence. This was the proposal, accepted. Issue 37's lead (the execution of Nidal Hasan) runs voice over room tone.
3. A bed under the briefs. This overrides the first proposal, which had no bed in Around the world.
4. The levels are approved by ear: -39 LUFS short-term under the voice and the lift toward -32 in gaps. Wire the bed in. Room tone under every quote stands from the 2026-12-10 ruling (`2026-12-10-a-low-bed-under-news-narration.md`).
5. The briefs rule is accepted as proposed:
   - one span across the run;
   - closed cut to cut for each brief that is an account of violence or has its own sound up;
   - no bed for the run when its open briefs hold under half of its narrator time.
6. Issue 37's brief 10 (the explosion at the nuclear centre in Sarov, five workers killed) is an account of violence and has no bed. Issue 37's briefs bed therefore ends under brief 7.
7. The bed plays under the tease and drops only for a beat that carries its footage's own sound. This overrides the proposal, which had no tease bed in a week whose beats carry nat-ups.

**The music director's design and reasoning, not ruled** (`episodes/skeleton/score/NEWS-BED.md`, sections 2 and 6):

- The doors inside the tease and the run:
  - 1.5 s each, ending and starting on the cuts;
  - adjacent closures merge;
  - a door out ends 0.25 s before a closed beat's or brief's first word if that word comes within 0.25 s of its cut (the quote rule's lead wins).
- Which bed takes the run: the one package 4 did not use, continuing its clock.
- The fit rule for endings: an ending is never paused, and it lands only in an open stretch at least as long as its time to -60 dBFS plus one door. Otherwise the span's bed ends at the cut into the closure after the last stretch that fits. The ending reaches -60 dBFS by the title's first frame (tease) or by the Echo bumper's first frame (briefs) when its stretch ends the segment.
- Deaths by disease or storm are read as not violence.
- The reasoning that the run's bed is "one continuous ground across hard cuts", so the stories change in the picture and the strip rather than in the music, is the music director's.
- A tease with only single open beats cannot fit `open-end` (13.2 s with its door), so it has no bed until a short tease ending is written (NEWS-BED.md W5). Under issue 37's tease this happens only if beat 3 recounts the strikes.

**Open question:** whether a death by accident takes a bed. The ruling on brief 10 settles issue 37's case only.

**Why:** the bed is the narrator's companion. It leaves wherever the record speaks for itself: a quote, the sound of a place, a killing.

**Supersedes:** the first draft of NEWS-BED.md on the briefs (no bed in Around the world, and its proposed `news-bed-not-in-briefs` lint) and on the tease (no tease bed in a week with nat-ups).

**Enforced by:** nothing yet. `no-music-under-news` (`studio/news/lints.py`) keeps blocking until the implementing ticket retires it and adds the checks in NEWS-BED.md section 9: `news-bed-tease`, `news-bed-briefs` and `news-bed-ending-fit` among them.
