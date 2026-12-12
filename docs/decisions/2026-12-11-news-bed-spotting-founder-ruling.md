# 2026-12-11: the news bed's spotting, the founder's ruling

**Decision (founder, 2026-12-11, through AskUserQuestion on PR #56, relayed by the coordinator):**

1. No bed over footage with its own sound up. This was the music director's proposal, accepted.
2. No bed under accounts of violence. This was the proposal, accepted. Issue 37's lead (the execution of Nidal Hasan) runs voice over room tone.
3. A bed under the briefs. This overrides the proposal, which had no bed in Around the world.
4. The levels are approved by ear: -39 LUFS short-term under the voice, the lift toward -32 in gaps, room tone under every quote. Wire the bed in.

**Proposals of the music director, not ruled by the founder** (`episodes/skeleton/score/NEWS-BED.md`, section 2):

- How the briefs' bed plays:
  - It is one span across the run's hard cuts, on the bed package 4 did not use, continuing that bed's clock.
  - It closes cut to cut for each brief that is an account of violence or has its own sound up.
  - The run has no bed when its open briefs hold less than half of its narrator time.
  - Its written ending reaches -60 dBFS by the Echo bumper's first frame.
- Deaths by accident are read as not violence (issue 37's brief 10).
- The tease rule (no tease bed in a week whose tease beats carry nat-ups) is still open.

**Why:** the bed is the narrator's companion. It leaves wherever the record speaks for itself: a quote, the sound of a place, a killing. Under the briefs it gives the run one continuous ground across hard cuts.

**Supersedes:** the first draft of NEWS-BED.md on the briefs (no bed in Around the world, and its proposed `news-bed-not-in-briefs` lint).

**Enforced by:** nothing yet. `no-music-under-news` (`studio/news/lints.py`) keeps blocking until the implementing ticket retires it and adds the checks in NEWS-BED.md section 9, `news-bed-briefs` among them.
