# 2026-12-11: voice-scope matches a quote's words, not its hash

**Decision (CoS, 2026-12-11, applying the founder ruling of 2026-12-10 that the founder's voice never reads a quote; PR #51 review):** the `voice-scope` lint refuses a quotation read in the founder's voice by its words, not by an exact hash.

- One normaliser, `quote_norm` in `studio/news/lints.py`, applies to extracts, record headlines and narration text alike. It applies NFKC, removes invisible format characters, apostrophes and quotation marks, turns other punctuation into spaces, collapses whitespace and casefolds.
- In a founder-read or clone-read episode, a narration line is refused when it carries a quote_sha256, holds any quotation mark, or contains, anywhere and as whole words, any extract, record headline or reader line the week holds. This catches a quote recast as narration in any punctuation, in any case, or as reported speech.
- Every extract carries its words. An extract that the rundown or the echo pick records by its hash alone fails `news-inputs` in every episode. In a founder- or clone-read episode it also fails `voice-scope`, because the founder's narration cannot be checked against it.

**Known limits, accepted:**

- An extract under 3 words is not matched. A phrase that short is not a quotation the narrator could read, and matching it would refuse ordinary sentences.
- A founder narration line that contains a record headline of 3 or more words is refused, even when the narrator only means to name the story. This false positive is deliberate: the narrator says it another way, or the headline is shown as a graphic.

**Why:** an exact hash let the founder read a quote with only its punctuation, case or framing changed.

**Supersedes:** nothing. It narrows how `voice-scope` enforces `2026-12-10-founder-read-credit.md`'s rule that the founder's voice never reads a quote.

**Enforced by:** `studio/news/lints.py` (`quote_norm`, `quote_texts`, `extract_problems`, `scope_checks`); tests in `studio/tests/test_p1_human_narrator.py`.
