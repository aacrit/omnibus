# 2026-11-22: T9c: a v2 page is a primary document typeset verbatim, or it is refused (builder, CoS go-ahead)

`page` joins `V2_RENDERERS`. A page shot names its document as `page: {source_id, title: [...], body: [...], source}`. The body is the record's own words, one paragraph per string, with `[…]` marking a cut. `source_id` names the record they are set from, and `source` is the source line. The shot's `dot_label`, when it is a `RELEASED BY ...` label, is set over the sheet as the party label. A page with no body, source id or source line is refused (`data.page_spec`): nothing is ever typeset from the narrator's words or from a guess.

The look uses the house tokens and faces:

- The sheet is `--o-paper` and `--o-ink` on the walnut field, or on `--o-echo-field` for an Echo page (`register: umber`).
- Head lines are set in Barlow caps, the body in Playfair with tabular figures, and the source line in Inter.
- It reuses the shared `_head`, the stylesheet injection and the bias-token check.

The body steps down from 40 px to 26 px until the sheet holds it, and every paragraph is read back from the page and held to the record's words. A passage that never fits is refused, with the fix named: cut it with a marked cut in the screenplay. The page is held for the shot's length, and the engine's tour moves over it. `count` is still not drawn and still raises.

Supersedes the line of the same day's graphics decision that left pages waiting on a page renderer.

**On main (2026-12-11, #50; review of #50).** Issue 35's own content (`episodes/35/**` and the decisions about it) is parked on #40, #43 and #45; this decision came to main with the generic code in #50. Three corrections make the claims above true. (1) The words are held to the record, not only to the screenplay: `data.page_record_problems` requires `source_id` to name a rights-ledger item, a transcript or a recorded extract, and each paragraph either to hash to an extract recorded under that same id in the rundown or the echo pick (an extract belongs to its nearest enclosing record, and only when its text hashes to it), or to have its runs between marked cuts inside one text recorded under that id, in order and without overlap, each run at least 3 words when the paragraph is cut. A paraphrase is refused before anything is drawn. (2) No party label is set on a page: T5's decision (`2026-11-21-t5-party-label-recorded-in-the-ledger-the-screenplay-lint-is-t6.md`) keeps RELEASED BY labels off screen until T6's `party-label` lint holds them to the rundown's parties, so the paragraph above about the shot's `dot_label` is withdrawn. (3) The rule on paper is `--o-chrome-deep` (spec 1.1), and every run of figures in the head lines, body and source line is set in IBM Plex Mono (spec 1.2); `studio/tests/test_graphics_t9c.py` checks both.
