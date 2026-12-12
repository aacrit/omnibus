# 2026-12-11: supremecourt.gov, army.mil and justice.gov are federal hosts

**Decision (founder, 2026-12-11, through AskUserQuestion, relayed by the coordinator on PR #57).** Three US federal publishers are opened as sources:

- supremecourt.gov;
- army.mil;
- justice.gov.

Each is read as `pd-us-federal` (17 U.S.C. 105), with the same checks as every federal host. The sourcing pass did not see the question itself; this file records the ruling as the coordinator relayed it.

**Why.** Issue 37's lead (Nidal Hasan's execution), brief 1 (the Supreme Court's AR-15 argument) and brief 6 (John Bolton's sentence) had no primary source on any fetcher host. The Army's release, the Court's orders, transcripts and audio, and the Justice Department's releases are on these three hosts.

**What changed.**

- **Hosts.** The three hosts join `FEDERAL_HOSTS` in `scripts/lib/rights/http.mjs`. Each host and its subdomains (api.army.mil, for example) become reachable.
- **Bodies.** Each host gets a body in `AGENCIES` (`scripts/lib/rights/adapters/gov.mjs`), with the words its pages must name:
  - "Supreme Court of the United States";
  - "U.S. Army" or "United States Army";
  - "Department of Justice" or "Justice Department".
- **Checks.** A page still passes only when it names its body and states no credit outside it. A file it names must sit on the same body's host.
- **Relative links.** A page may name a file by a relative link, as the Court's transcript list does (`../argument_transcripts/2026/25-238_jiek.pdf`). `pageNames` now resolves such a link against the page's own address, and nothing else changes.
- **Dates through Wayback.** A Wayback capture of a federal page may carry a pinned file the page names (`media`). The file is taken from the body's own host, and the capture witnesses that the page named it by the capture time. The Court's listing pages carry no publication time, so this is how the transcript, the audio and the order are dated inside the week. The capture is never the licence.

**The Court's audio.** The Court releases argument audio, never video. Its recording is a `sound` item, not footage, and counts for nothing in the footage share.

**Open questions for review.**

- Argument transcripts are made for the Court by its reporting contractor (Heritage Reporting Corporation). The Court publishes them as its own record and states no credit outside itself on the page, so they pass the check. Whether a contractor's transcript is a work of the US government is a question the founder's ruling settles here, not the code.
- justice.gov serves a script check on its listing pages to the fetcher's honest request. A release page itself loads, so releases are pinned by their address, found by web search. Nothing works around the check.

**Enforced by:** `tests/rights-p1-federal-courts.test.ts` and the existing federal-host tests.
