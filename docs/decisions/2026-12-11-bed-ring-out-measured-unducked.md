# 2026-12-11: the news bed's ring-out is measured unducked; the ledger's exit at 68.9 s is never used

**Decision (founder, 2026-12-11, relayed by the coordinator):**

1. `news-bed-ending`'s ring-out (A60 (6): from within 6 dB of the closing level to -60 dBFS in at least 1.5 s) is
   measured on the written ending itself, from its own unducked closing level. The duck is a level change, not part of
   the ending's decay (NEWS-BED.md W2, fix (b)). The deadline is unchanged and stays on the bus as placed: -60 dBFS
   by 2.0 s after the stretch's last narrator word (or the stretch's end), with the window's last 50 ms under it.
2. The engine never joins the ledger at its exit at 68.889 s (W3: 2.01 LU over the join limit), as it never joins the
   record at 150 s.

**How (`studio/news/newsbed.py`):**

- `library()` reads each ending's `ring_s` and `t_minus60_s` from the take record's audit (`audit.cues.<cue>.ring_out`,
  measured unducked from the ending's first sample). A `ring_out_mid` there (the same measure on the mono mid the
  engine plays) wins where present. None is recorded yet, so today's values are the stereo ones: record-end-1 2.15 s,
  record-end-2 2.40, ledger-end-1 1.85, ledger-end-2 1.65, open-end 2.05. On the mono mid (measured 2026-12-11,
  `docs/decisions/2026-12-11-p1-the-news-bed-in-the-engine.md` item 9) ledger-end-2 rings 1.35 s, so recording
  `ring_out_mid` in the take record would make it block again. The music director chooses between doing that and
  writing a longer release. This ticket does not choose.
- `measure()` judges the ring-out from that record. It keeps the placed bus's own ring-out in the evidence
  (`placed_bus`) for the reviewer. An ending with no recorded ring-out fails.
- `WAIVED_EXITS` gains `"ledger": (68.889,)`.
- Review of #58: the gate of an ending's stretch now shuts at the ending's deadline (`niente_by_s`), not at the
  stretch's end. The tail under -60 dBFS can no longer reach a clip's lead-in.

**Tests:** `studio/tests/test_p1_news_bed.py`. Ledger-end-1 and record-end-1 are placed with the last word 2.0 s before
the deadline and pass; the reviewer's sweep had them at 0.90 s and 1.30 s on the ducked bus. Also tested: an ending
with no recorded ring-out fails, the waived exits, and the gate shutting at the deadline.
