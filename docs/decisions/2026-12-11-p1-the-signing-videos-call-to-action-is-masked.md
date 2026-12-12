# 2026-12-11: issue 37's signing video airs with its call to action masked

**Decision (founder, 2026-12-11, through AskUserQuestion, relayed by the coordinator on PR #57).** Brief 7 may use the White House's video of the permitting-act signing (`File:President Trump Signs the Bipartisan American Affordability and Jobs Act into Law.webm`). Its burned-in banner and QR code are masked first, and the masked shot is alteration-marked. The video needs a marks review and a `record_kind`.

**The precedent.** Issue 35's 20 Nov news conference carried the same banner, "TEXT POTUS TO 45470" with a QR code. The sourcing pass deleted it then because masking was a ruling, not a sourcing call (`2026-11-22-t9a-issue-35-videos-wait-for-a-marks-review.md`, on #40). So no shot has been masked before. The treatment already exists in code:

- **The record.** `marks_checked.mask { covers, region }` in `scripts/lib/rights/licences.mjs`. `unmaskedCtas` refuses every call-to-action mark that the mask does not cover at a located region.
- **On screen.** The masked shot is alteration-marked (RECONSTRUCTED).

This ruling applies that treatment once, to this file. It opens no general rule: another call to action still needs its own ruling.

**What the sourcing pass did, and did not do.**

- **The pin and fit.** The pin in `episodes/37/candidates/us-permitting-act.json` names the file. Its fit is 2244 to 2304 s: the signing at the desk, one shot, starting after the remarks and stopping before the wide shots and the end card.
- **The review request.** Its `awaiting_review` block holds everything a checking role needs to sign:
  - the file, staged as Commons' 480p transcode;
  - a 25-frame contact sheet, one frame every 2.5 s over the span, with its sha256;
  - the cuts found by `scenes.mjs` over the span (none at threshold 0.2);
  - the two marks seen;
  - the proposed mask region in the original's pixels;
  - a proposed `record_kind` of `remarks`.
- **What it left unsigned.** The marks review, the mask and the kind are not signed. The code refuses a builder or a sourcer as their reviewer (`REVIEWER` and `recordKindReviewProblems`), and this ruling does not change who may review. Until a verifier, the CoS or the founder signs them into the pin, the fetcher refuses the item and the ledger records the refusal. The footage counts 0 s until then.

**Enforced by:** `marksProblems` and `unmaskedCtas` (the fetch and the `licence-allowlist` lint), and `record-kind`.
