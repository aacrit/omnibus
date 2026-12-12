# P1 follow-ups from review

**Owner:** the CoS assigns each to a builder through `/ship`. **Status:** not started. Each item was found non-blocking
by the reviewer on the PR named, and each tightens a check that already blocks the cases seen in real data.

## Page renderer (from #50)

1. **Framing verbs in a cut.** A visible cut may remove a framing clause ("The White House rejects the claim that",
   "refuses to", "opposes", "without", "alleges that"), so "[…] the strikes were lawful." passes against a record that
   rejects that claim. Refuse a cut whose removed text ends in a reporting or framing word, or write every cut's removed
   text into the render journal for the editor to confirm. `studio/graphics/data.py` (`_NEGATION`, `_cut_problem`).
2. **Hard-wrapped transcripts.** `_paragraphs` splits at single line breaks. A transcript stored one caption per line
   would make each line a "whole paragraph". Merge a line into the next unless it ends in sentence punctuation, or have
   the transcript recorder state that a line break is a paragraph break.

## Title (from #52)

3. **Day of month range.** `DAY_OF_MONTH_RE` takes any one or two digits after a month, so "May 45" reads as a day. Use
   `(?:3[01]|[12]\d|0?[1-9])`. `studio/news/title.py`.
4. **Approximation markers.** "c 1956", "Ca 1956" and "~1956" pass. Make the full stop optional and add "~".
5. **The same year twice.** "Oct 31, 1956 to Nov 7, 1956" raises. De-duplicate the numbers before counting.

## Voice (from #51)

6. **The founder-read manifest writer.** `studio/news/voice_episode.py` (E7) writes a Kokoro-only `voice.json` with a
   `media` root, so a founder episode with Kokoro readers needs a hand-merged manifest. The recording hub's export
   writes the founder's records into the same `omnibus-voicing/1` file. Belongs to the hub ticket.

## Media root (from #54)

8. **Default media root to C: (done, `p1/media-root-c`).** `scripts/pull-render.mjs` (`OMNIBUS_MEDIA_ROOT || "D:/omnibus-media"`) and
   `studio/engine/mediaroot.py` default to D:. Change the default destination to `C:/omnibus-media`, refuse D: as a
   destination while `docs/decisions/2026-12-11-omnibus-media-on-c-only-d-off.md` stands, and keep reading committed
   JSON that names `D:/omnibus-media` through the existing remap (`OMNIBUS_MEDIA_ROOT_FROM`). Also moved off D: by the
   same ruling: `studio/engine/narrator.py`'s Kokoro model dir, `studio/engine/sheets.py`'s contact-sheet output,
   `studio/engine/viewxf.py`'s Blender tool dir, `studio/vision-models.json`'s `model_dir`, and
   `episodes/33/score/audit.py`/`build.py`'s `STAND_IN`/`--media`/`--out` defaults (each a `document-media` or
   `omnibus-media` default, unrelated to `OMNIBUS_MEDIA_ROOT`, moved from D: to C: in place, or (`audit.py`) read
   through a new `DOCUMENT_MEDIA_ROOT` env var defaulting to C:). Review of #59 at d8cbb8c: `dRefusal`/`roots()` now
   also check `OMNIBUS_MEDIA_ROOT` itself (not only `--dest`), strip extended-length/device prefixes
   (`\\?\`, `\\.\`) and leading spaces before the drive test, and refuse a UNC admin share for D: (`\\host\D$`);
   `studio/engine/render.py`'s `preflight` now refuses D: outright (never stat'd), replacing the old
   floor/health-check branch.
9. **A master's second copy.** Nothing copies a finished master off the laptop, and files the laptop writes are never
   hashed. Record each master's sha256 in the QC step right after the Resolve export, and copy it off C: at release (the C9 R2
   route or the release step).

## Bumper (from #53)

7. **Week line spacing.** SVG collapses the three spaces in the bumper's week line. Folded into the info-graphics build
   ticket (`p1/info-graphics-build`); close this item when that merges.
