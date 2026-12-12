# 2026-12-11: scene cuts seek to the span instead of decoding from 0 (amends S4 rights fix round 4)

**Decision (CoS go-ahead, 2026-12-11, relayed by the coordinator on PR #57).** Change where the scene detector starts decoding, and nothing else. It now seeks on input to the aired span's start instead of decoding the file from 0. The method stays as `2026-11-13-s4-rights-fix-4-a-video-s-cuts-come-from-the-file-e33-day2-pic-airs-0.md` set it: the cuts are still read from the file itself, over the aired span, with ffmpeg's scene filter at 0.2, writing nothing out.

**Why.** Issue 37's White House signing video (1080p, 2488 s) airs from 2244 to 2304 s. `scripts/lib/rights/scenes.mjs` decoded it from 0 to reach 2244 s and hit its 600 s timeout, so the fetcher refused the item even though the verifier had signed its review. `studio/engine/render.py`'s `scene_cuts` (the render's `file_cuts` check) decodes the same way and would time out the same way.

**What changed.** Both detectors (`cutArgs` and `detectCuts` in scenes.mjs, `scene_cuts` in render.py) add `-ss <in> -copyts -start_at_zero` before `-i` when the span starts after 0. The flags do three things:

- **Where decoding starts.** `-ss` on input starts decoding at the keyframe before `<in>`. With ffmpeg's accurate seek, frames before `<in>` are decoded and dropped.
- **The clock.** `-copyts -start_at_zero` keeps every frame on the clock the decode-from-0 path used: seconds into the file, with the file's start at 0. That is the clock ffmpeg uses by default.
- **The first frame.** `trim=start=<in>` stays, so the scene filter sees the same frames in the same order, including the same first frame.

The decode-from-0 path stays available as `seek: false` (scenes.mjs) and `seek=False` (render.py), but only so the tests can compare against it.

**The proof: identical cut times.**

- **Fixture clips.** On the hard-cut and soft-cut fixture clips, over seven spans including spans that start and end on a cut, seeking gives exactly the decode-from-0 times. Tested in `tests/rights-rfix4-cuts.test.ts` and `studio/tests/test_e9i_ledgers.py`.
- **Real clips.** Issue 37's real clips gave identical times by both paths:

  | Clip and span | Cuts found |
  |---|---|
  | Tiananmen over 0 s to the end | 15.349, 16.417, 17.584 |
  | Tiananmen over 10 to 29 s | 15.349, 16.417, 17.584 |
  | Tiananmen over 15.5 s to the end | 15.549, 16.417, 17.584 |
  | Tiananmen over 16 to 17.6 s | 16.417, 17.584 |
  | Pyongyang drive over 5.3 to 20 s | none |
  | Riyadh over 12.7 s to the end | none |
  | the signing video's 480p copy over 2180 to 2488 s | none |
  | the signing video's 480p copy over 2244 to 2304 s | none |

  render.py's `scene_cuts` matched on the Tiananmen spans too.
- **Time.** On the signing span, decoding took 83 s from 0 against 2.6 s with the seek.

**Enforced by:** the tests named above.
