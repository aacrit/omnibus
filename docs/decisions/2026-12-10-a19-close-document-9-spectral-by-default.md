# 2026-12-10: A19, close document#9 (spectral by default)

Five `xfail(strict=True)` markers in `studio/tests/test_render.py` were transplanted from void document. They waited on the founder's choice between spectral cleanup and a neural denoiser for hiss riding inside the speech extent (aacrit/document#9), renewed once already (2026-11-22, expiry 2026-12-06) and now expired again, turning main's gate red (lint-workflows rule 14).

The founder ruled on this in void document on 2026-12-04 (Agentique/doctrine/decisions/2026-12-04-recording-hub.md): spectral subtraction is the cleanup chain by default. Neural isolation is only a logged rescue, and a session needing it on more than 1 line in 10 is re-recorded. This resolves document#9.

void document already implemented the ruling, commit `cd21d2a` ("A19: close issue #9 by the founder's cleanup ruling (spectral by default, neural only a journaled rescue) (#111)"), touching `studio/engine/render.py` and `studio/tests/test_render.py`. This decision transplants that fix into omnibus's own copy of the engine (see `docs/TRANSPLANT-document-engine.md`), which lifted `render.py` and `test_render.py` before the ruling landed:

- `render.py` gains `CLEAN_HISS_MIN_S`, `CLEAN_AUDIBLE_DBFS`, `CLEAN_RESCUE_MAX_SHARE`, `_band_flatness`, `extent_hiss` and `session_cleanup`. `clean_voice` measures the hiss; `_journal_clean` refuses a take that holds 200 ms or more of it heard over -72 dBFS as levelled, naming a re-render or the journaled neural rescue as the fix.
- The five xfail markers in `test_render.py` are removed; each test now asserts the refusal through a shared `_assert_extent_hiss_refused` helper. Two new tests pin that the check only judges (the cleaned take is unchanged sample for sample) and that `session_cleanup` follows the room-tone and rescue-share rules.
- RH-11's human-narrator class (document#112, #113) is not pulled in; it is a later ticket. `session_cleanup` is lifted in its 2026-12-04 form and has no caller in omnibus yet; the RH-11 lift replaces it under the founder's 2026-12-06 ruling (document@6398ea3, a quiet room's path).

No tweak to the ruling itself: omnibus's wording keeps "issue aacrit/document#9" (set by the 2026-11-12 transplant naming), not document's own "issue #9", since the ruling and issue are document's.
