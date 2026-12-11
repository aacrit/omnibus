# 2026-11-22: T9b: a planned graphics ledger for the draft

The screenplay's graphics (clock, title, locators, typeset pages, lower thirds, brief strips, bumpers, credits) are drawn by E6 on Actions, after the screenplay. The lints read a graphic's ledger item (fps, frames, alpha, content_date) before any clip exists. So `episodes/35/graphics-plan.json` lists the 63 planned items as ledger items, each `planned: true`, with no file. The screenplay names it as `ledgers.graphics`.

`render --check --draft --fit-voices` therefore refuses only on those items: no file, so `asset-file` fails. Every cleared archive item and every plan-time lint passes. The graphics step replaces the plan with E6's real ledger (`format: e6-graphics`).

**On main (2026-12-11, #50).** Issue 35's own content (`episodes/35/**` and the decisions about it) is parked on #40, #43 and #45; this decision came to main with the generic code in #50. The plan's schema, `omnibus.graphics-plan/1`, is what `studio/news/graphics_ledger.py use_drawn` and `studio/graphics/render.py plan_fields` read for any issue.
