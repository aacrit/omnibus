// P1 (founder ruling 2026-12-11, docs/decisions/2026-12-11-p1-supremecourt-army-justice-are-federal-hosts.md):
// supremecourt.gov, army.mil and justice.gov are US federal publishers, read with the same checks as every
// federal host: the page names its body and states no credit outside it. A Court transcript is a PDF the
// listing page names by a relative link, dated by a Wayback capture of that listing inside the window.
import { describe, expect, it } from "vitest";
import { agencyFor, pageNames, parseFederalPage } from "../scripts/lib/rights/adapters/gov.mjs";
import { parseCapturePage } from "../scripts/lib/rights/adapters/wayback.mjs";
import { hostRefusal, isFederalHost } from "../scripts/lib/rights/http.mjs";

const AT = "2026-12-11T20:00:00Z";
const page = (body: string, head = "") => `<html><head>${head}</head><body>${body}</body></html>`;

describe("P1: the three new federal hosts", () => {
  it("are reachable and each has its body", () => {
    for (const h of ["www.supremecourt.gov", "www.army.mil", "www.justice.gov", "api.army.mil"]) {
      expect(isFederalHost(h)).toBe(true);
      expect(hostRefusal(`https://${h}/x`)).toBeNull();
    }
    expect(agencyFor("www.supremecourt.gov")?.agency).toBe("the Supreme Court of the United States");
    expect(agencyFor("www.army.mil")?.agency).toBe("the US Army");
    expect(agencyFor("www.justice.gov")?.agency).toBe("the US Department of Justice");
    expect(isFederalHost("army.mil.example.com")).toBe(false);
    expect(isFederalHost("notjustice.gov")).toBe(false);
  });

  it("passes an Army release that names the Army and credits no one else", () => {
    const html = page("<p>The U.S. Army Corrections Brigade carried out the sentence.</p>", '<meta property="article:published_time" content="2026-12-05T14:20:08-05:00" />');
    const r = parseFederalPage(html, { pageUrl: "https://www.army.mil/article/297291/x", kind: "document", capturedAt: AT });
    expect(r.candidate).toMatchObject({ licence: "pd-us-federal", date: "2026-12-05", credit: "US Army" });
  });

  it("passes a Justice Department release and refuses one carrying an agency photo credit", () => {
    const ok = parseFederalPage(page("<p>The Department of Justice announced the sentence.</p>"), { pageUrl: "https://www.justice.gov/opa/pr/x", kind: "document", capturedAt: AT });
    expect(ok.candidate.licence).toBe("pd-us-federal");
    const bad = parseFederalPage(page("<p>The Department of Justice announced it.</p><figure><figcaption>Photo: Reuters/Jane Doe</figcaption></figure>"), { pageUrl: "https://www.justice.gov/opa/pr/y", kind: "document", capturedAt: AT });
    expect(bad.candidate.licence).toBeNull();
    expect(bad.candidate.licence_note).toMatch(/credits a party outside the US Department of Justice/);
  });

  it("refuses a page on a new host that does not name its body", () => {
    const r = parseFederalPage(page("<p>Transcripts of argument.</p>"), { pageUrl: "https://www.supremecourt.gov/x", kind: "document", capturedAt: AT });
    expect(r.candidate.licence).toBeNull();
    expect(r.candidate.licence_note).toMatch(/does not name the Supreme Court of the United States/);
  });
});

describe("P1: a file the page names by a relative link", () => {
  const LIST = "https://www.supremecourt.gov/oral_arguments/argument_transcript/2026";
  const PDF = "https://www.supremecourt.gov/oral_arguments/argument_transcripts/2026/25-238_jiek.pdf";
  const listing = page(`<h1>Supreme Court of the United States</h1><a href='../argument_transcripts/2026/25-238_jiek.pdf'>25-238</a> Viramontes v. Cook County`);

  it("is named on the page, and another file is not", () => {
    expect(pageNames(listing, PDF, LIST)).toBe(true);
    expect(pageNames(listing, "https://www.supremecourt.gov/oral_arguments/argument_transcripts/2026/25-999_zzzz.pdf", LIST)).toBe(false);
  });

  it("is taken through a Wayback capture of its listing, dated by the capture", () => {
    const ref = `https://web.archive.org/web/20261205122554/${LIST}`;
    const r = parseCapturePage(listing, { ref, kind: "document", capturedAt: AT, media: PDF });
    expect(r.candidate).toMatchObject({ licence: "pd-us-federal", media_url: PDF, date: "2026-12-05", item_url: LIST });
  });

  it("refuses a pinned file on another host", () => {
    const r = parseFederalPage(listing, { pageUrl: LIST, kind: "document", media: "https://www.justice.gov/x.pdf", capturedAt: AT });
    expect(r.candidate.licence).toBeNull();
    expect(r.candidate.licence_note).toMatch(/not on supremecourt\.gov/);
  });
});
