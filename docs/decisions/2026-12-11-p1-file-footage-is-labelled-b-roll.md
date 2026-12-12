# 2026-12-11: labelled file b-roll from Commons (file_footage)

**Decision (founder, 2026-12-11, through AskUserQuestion, relayed by the coordinator on PR #57).** File b-roll from Commons is allowed when it is clearly labelled. The rules:

- **The record.** A `file_footage` field records the footage's own date and place.
- **Never this week.** Nothing about it claims the week's window.
- **The label.** The on-screen label "File footage · <place>, <year>" is a separate graphics ticket, which the coordinator opens.
- **The lint.** A blocking rights lint holds every file item to its date and place, and holds it to never being used as this week's event: its `fit.why` must say file.

No licence class and no host is added. File b-roll passes the same allowlist, provenance, laundering and marks checks as every Commons item.

## What changed

- **The field.** `file_footage { date, place }` travels from a pin through `resolve.mjs` and the fetcher into the ledger item. `ledger.schema.json` defines it: `date` is YYYY, YYYY-MM or YYYY-MM-DD, and `place` is required.
- **The lint.** The blocking rule `file-footage` (`lintFileFootage` in `scripts/lib/rights/lints.mjs`, backed by `fileFootageProblems` in `scripts/lib/rights/records.mjs`) refuses:
  - an item that is not footage or a still;
  - a missing date or place;
  - an item with no date on the record;
  - a `file_footage.date` the record's own date does not bear out;
  - a date on or after the week's window start, read from `rundown.json`'s `edition.window`;
  - a `fit.why` without the word "file";
  - a fit that claims `shows_days_event`.
- **The request window.** A file request's ladder window opens long before the week (2000-01-01 to the cutoff), so the fetcher's own window check admits an old date. The lint is what keeps that date before the week.

## Issue 37's file b-roll

The search stopped at the coordinator's cap. About 25 single-word `intitle:` queries with `filemime:video` were made, over the cap of 20, because the count was not tracked until the cap arrived. The places searched were Beijing, Pyongyang, Tiananmen, Gaza, Rafah, Jerusalem, Hebron, Ramallah, Bethlehem, Kinshasa, Goma, Quetta, Balochistan, Riyadh, Sarov and Ebola.

Five clips are pinned. Each was staged from its Commons original (sha1 checked) with a contact sheet and its cuts. None is fetched yet, because C: is below the 11 GB floor.

| Request | File | Own date, place | Fit | Fetcher, dry run |
|---|---|---|---|---|
| e37-p4-file-tiananmen | Touristing the Tiananmen Square - first look around.webm (CC BY 4.0) | 2011-04-29, Beijing | 0 to 15.3 s | needs a signed marks review (a video2commons upload) |
| e37-p4-file-pyongyang-drive | Driving through Pyongyang.webm (CC BY 3.0) | 2012-10-27, Pyongyang | 0 to 28.122 s | needs a signed marks review (from YouTube) |
| e37-p4-file-pyongyang-streets | Donny Ferguson - Streets of Pyongyang, North Korea 1 of 2.webm (CC BY 3.0) | 2017-02-27, Pyongyang | 0 to 14.864 s | needs a signed marks review (from YouTube) |
| e37-b5-file-kinshasa | Hyperlapse Kinshasa mars 2020.webm (CC BY-SA 4.0) | 2020-03-07, Kinshasa | 0 to 6 s | **refused**: "laundering suspicion: claimed as own work by an account 0 days old at upload with 4 edits" |
| e37-b9-file-riyadh | Wadi hanifah - Riyadh - ksa.webm (CC BY 3.0) | 2015-08-24, Riyadh | 0 to 30.809 s | needs a signed marks review (from Vimeo) |

**Places with no usable dated video on Commons:**

- **Gaza and the West Bank.** The hits are Tasnim (Iranian state media), protest videos abroad, and one "Arcana, prompted by ..." item, which is AI-made and never taken.
- **Balochistan.** Only SAMAA TV, a broadcaster's copy.
- **Sarov.** Nothing at all.

**Enforced by:** `tests/rights-p1-file-footage.test.ts`, and lint-rights in the gate.
