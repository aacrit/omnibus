# 2026-12-10: the credit for a founder-read episode

**Decision (founder, 2026-12-10, in chat through AskUserQuestion):** the same credit as the films.

- Credit line: "Narrated by void's founder. Quoted words are read by a computer voice."
- Dot label: "founder's voice".
- The end credits carry a Voices list naming who read whom.
- The founder's voice never reads a quote.

**Derived (CoS), from On Air 2026-12-05:**

- Player label: "Read by void's founder".
- No personal name appears.

**Sources:** the credit and dot label are from Agentique `doctrine/decisions/2026-12-04-recording-hub.md`; the player label and the unnamed founder from `2026-12-05-onair-founder-read.md`; the Voices credit and the rule that the narrator never reads a quote from `2026-12-07-voices-camera-sound.md`.

**Why:** one credit across void's films and the weekly, so a viewer reads the same disclosure everywhere.

**Supersedes:** for a founder-read episode, the narrator copy in `design/spec.md` (the Episode disclosure, the Sources page's Voice section and the credits roll line, which name a synthesised voice). The Kokoro stand-in lines stay for a week the founder does not read.

**Enforced by:** the `voice-disclosed` lint (`studio/news/lints.py`). Today the credit line passes it: `VOICE_CREDIT` (line 109) matches "computer voice". The dot label fails it: `DOT_LABELS["narrator"]` (line 110) is "synthesised voice", so "founder's voice" is refused. `VOICE_CREDIT` also passes any credit that merely mentions a computer voice, whoever narrates. A later ticket makes the lint three-state (human, clone, computer) as the hub decision's tickets set out, tightens the credit check to the narrator's own state, accepts "founder's voice" for a human narrator, adds the player label and the Voices credit, and checks that no reader line is read by the narrator's voice.
