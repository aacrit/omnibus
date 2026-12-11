# 2026-12-11: the title has one source of lines, `studio.news.title`; `render.title_spec` draws only what it builds (P1, rebasing #46)

#46 (T7) and #50 (the generic v2 pieces, from T9c's #45) each brought a rule for the title's lines, and they disagreed:

- #50's `render.title_spec` built story lines as `f"{k}  {place:<11}{slug}"`, numbering the lead and packages by list position, and accepted after them nothing, or the week line.
- #46's `title.recompose` builds `f"{rank}  {place:<10} {slug}"` from each story's `rank`, then `   AROUND THE WORLD` and `   THE ECHO       <year>`, with the week line as its own field.

Show bible v2 section d (S2) and section o's `title-lines-from-rundown` row both give #46's shape: the packages in rank order, then the two segment lines, then the week line. Issue 35's real screenplay (PR #43) has that shape, and #50's rule would have refused it. #50's trailing-week-line allowance also let the week line print twice, because `typeset.title_rows` already prints `week_line` after the lines. The two formats agree for a place of up to 10 characters. For a longer place, #50's format drops the space before the slug, and the bible's keeps it.

So:

- `studio/news/title.py` is the only place that builds title text. `render.title_spec(play, rundown2, echo)` recomposes, refuses the shot when `title.drawn_mismatches` finds any difference in `title_lines` or `week_line`, and hands the recompositor's own lines to the typesetter. The `title-lines-from-rundown` lint uses the same comparison, plus the sign-on. #50's inline formula and its week-line allowance are gone. `render_episode` now passes the echo pick to the title.
- The stricter of the two checks is kept on every point. The whole list must match, not only a prefix. The ranks must run 1 to n (new: a gap left by a dropped story raises rather than printing a number the order does not hold). The 32-character slug cap and the 48-character line cap are kept from #46.
- `title_part`, `title_shot` and `signon_line_obj` are public in `studio.news.title`, so the lint, the renderer and the CLI read the same shot. The CLI reads the rundown and echo pick that the screenplay names in `news.rundown` and `news.echo_pick`, as the lint does. It exits 2, saying why, when the title cannot be recomposited yet. For issue 37 today, the reason is that no story has its slug or place.

**After review (PR #52), 2026-12-11:**

- **The segment lines' indent reaches the frame.** `layout.wrap_columns` split each line on spaces and dropped leading empty words, so `   AROUND THE WORLD` was typeset at column 0. The render's DOM check compared the page with those already-stripped rows and passed. Now a line that fits the paper is returned verbatim, and an indented line that would need wrapping raises. Issue 33's rows are unchanged, which is pinned by a test against the old function. `_render_title` also refuses rows that differ from the title's lines when nothing wraps.
- **The Echo bumper's year is the title's.** `title.echo_bumpers` finds each Echo bumper that states a year. The lint checks that year against `title.echo_year` (unit `part <id>.<shot>.year`), and `render_episode` refuses a mismatch before a browser opens.
- **The week line across a month or a year.** The bible's one example, `16 TO 21 NOV 2026`, crosses neither. Across a month, each day carries its month: `29 OCT TO 2 NOV 2026`. Across a new year, each carries its year as well: `29 DEC 2026 TO 4 JAN 2027`, so neither date is read in the wrong year.
- **Ranks** must be integers (not bools), running 1 to n.
- **The CLI** reads only what the screenplay names (`news.rundown`, `news.echo_pick`), through `lints._resolve_path`, as the lint and the renderer do. With no screenplay, or a screenplay that names no rundown, it exits 2.
