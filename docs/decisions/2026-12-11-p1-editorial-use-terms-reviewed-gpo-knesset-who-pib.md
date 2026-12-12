# 2026-12-11: four institutions' terms read against the editorial-use test; none is added yet

**Decision (founder, 2026-12-11, through AskUserQuestion, relayed by the coordinator on PR #57).** Review the terms of four sources against the existing editorial-use class (`2026-11-13-e5d-real-footage-policy-founder-ruling-relayed-by-the-coordinator.md`):

- Israel's Government Press Office (GPO);
- the Knesset;
- WHO;
- India's PIB and Sansad TV.

A source passes only if its terms allow free news or editorial use. Terms that charge a fee, require prior permission or a licence, or bar news, online or broadcast use refuse it. Add only the sources that pass, each with its terms record. List the refusals with their reasons.

Every page was read on 2026-12-11 with the fetcher's honest User-Agent. The quotes below are each page's own words.

## The reviews

### GPO (gpophoto.gov.il): passes the test; not added this week

The page is "Terms of Site Use and License to Use State Photographs", https://gpophoto.gov.il/haetonot/Eng_ShowPage.aspx?id=30.

What it grants:

> "the Licensor hereby grants the User a global, non-exclusive license, without royalties, which is unlimited vis-à-vis time and which is for any purpose – apart from use in the framework of commercial advertising of any kind ... and apart from use in the framework of political activity – Copying the Photograph, distributing the copies thereof, displaying it publicly, broadcasting it ..."

What it requires and forbids:

> "In any use ... the name of the photographer and the Government Press Office"
>
> "the User is not given the right to make changes in the Photograph or create derivative works ... unless the Licensor gave him advance written consent"

Against the test:

- **No fee:** "without royalties".
- **No permission to seek:** the licence is granted to the public as it stands.
- **Broadcast and online use allowed:** "broadcasting it" is named, and nothing bars news or online use.
- **So it passes.**

Restrictions to record:

- the credit to the photographer and the GPO;
- no change beyond "such technical changes as are necessary in order to realize the rights in other media or formats";
- no commercial advertising and no political activity;
- the clause that the licence ends when the author or licensor "give notice that, in his opinion," a use casts aspersion on them.

It is not added now, for two reasons:

1. **No picture of the week.** gpophoto.gov.il is the National Photo Collection, a historical archive. Its pages list the State's historical photographs, and it holds no picture of the week's coalition talks. Commons holds no GPO upload of the week either: the uploads of 29 Nov to 8 Dec are photographs from 1950 to 1979.
2. **The class is closed in code.** editorial-use was closed by the S4 review (`scripts/lib/rights/licences.mjs`, `EDITORIAL_USE`). It reopens only with an adapter that fetches the terms page itself and a `REVIEWED_TERMS_PAGES` entry for the reviewed text. Building that for a host with nothing to fetch this week is left to the founder: see the question below.

### Knesset (knesset.gov.il): refused, terms not readable

main.knesset.gov.il answers the honest request with status 247 and a 573-byte block page, for its home page and every terms path tried. With no terms text, there is no terms record, and none can pass. The web search's only summary of its terms was "all rights are reserved to the State of Israel, the Knesset, or third parties". That reading is unconfirmed, and if it is right it refuses the Knesset too.

### WHO (multimedia.who.int): refused, a licence that must be obtained

The page is "Terms of Use - WHO Multimedia Library", https://multimedia.who.int/C.aspx?VF=TermsAndConditionsv2_VForm&VP3=CMS3.

> "WHO grants to you ... (the "Licensee") a worldwide, non-transferable, non-exclusive license, royalty free ... to access, view, download, use, reproduce, publish, display, broadcast selected image(s) ... for a single use only"
>
> "Images are licensed on a non-exclusive basis for a one-time usage."
>
> "Media – Register here"
>
> "WHO Photos cannot be sold individually, redistributed or used to create derivative works."
>
> "Licensed Materials shall not be altered or modified."

The use is journalistic and royalty-free, but it is a licence granted to a registered licensee for a single use. That is the "requires ... a licence" the test refuses.

### PIB (pib.gov.in) and Sansad TV (sansadtv.nic.in): refused, terms not readable

- **PIB:** the copyright policy, https://www.pib.gov.in/content/102_2_Copyright-Policy.aspx, answers 403 "Access Denied" to the honest request, on both www. and the bare host.
- **Sansad TV:** sansadtv.nic.in does not connect.

A search engine's summary of PIB's policy reads: "Material featured on the PIB website may be reproduced free of charge and there is no need for any prior approval". That would pass the test, but the page cannot be captured as evidence, so it is not a terms record. Nothing works around the refusal.

## Result

No host or terms page is added, and the allowlist and the fetcher's hosts are unchanged.

**Question for the founder.** Should GPO's terms reopen the editorial-use class, given that this week it would fetch nothing? Reopening needs three things: a GPO adapter that fetches the terms page itself, gpophoto.gov.il on the fetcher's hosts, and a reviewed-terms entry.
