# 2026-12-10: the credit for a founder-read episode

**Decision (founder, 2026-12-10, in chat through AskUserQuestion):** the same credit as the films.

- Credit line: "Narrated by void's founder. Quoted words are read by a computer voice."
- Player label: "Read by void's founder".
- Dot label: "founder's voice".
- The end credits carry a Voices list naming who read whom.
- No personal name appears.
- The founder's voice never reads a quote.

**Sources:** the credit and dot label are from Agentique `doctrine/decisions/2026-12-04-recording-hub.md`; the player label from `2026-12-05-onair-founder-read.md`; the Voices credit and the rule that the narrator never reads a quote from `2026-12-07-voices-camera-sound.md`.

**Why:** one credit across void's films and the weekly, so a viewer reads the same disclosure everywhere.

**Supersedes:** for a founder-read episode, the narrator copy in `design/spec.md` (the Episode disclosure, the Sources page's Voice section and the credits roll line, which name a synthesised voice). The Kokoro stand-in lines stay for a week the founder does not read.

**Enforced by:** the `voice-disclosed` lint (`studio/news/lints.py`) today accepts only a credit that names a synthesised or computer voice, so it would refuse this credit. A later ticket makes it three-state (human, clone, computer) as the hub decision's tickets set out, adds the player label and the Voices credit, and checks that no reader line is read by the narrator's voice.
