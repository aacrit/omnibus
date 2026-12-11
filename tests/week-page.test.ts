import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import week32 from "../data/week-32.json";
import week37 from "../data/week-37.json";
import { LEAN_BASELINES, LEAN_LABEL_TEXT, leanToBucket } from "../web/src/lib/ladder.mjs";
import { dayLabel, esc, renderWeek, type Week } from "../web/src/render/week";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const week = week32 as Week;
const html = renderWeek(week, { status: "rehearsal" });

describe("the ladder (lifted from void news)", () => {
  it("places every outlet baseline on its own rung, and ties go toward the centre", () => {
    for (const [rung, base] of LEAN_BASELINES) expect(leanToBucket(base)).toBe(rung);
    expect(leanToBucket(15)).toBe("left");
    expect(leanToBucket(85)).toBe("right");
    expect(Object.keys(LEAN_LABEL_TEXT)).toEqual(LEAN_BASELINES.map(([r]) => r));
  });
});

describe("week 32 record", () => {
  it("is the issue the brief names, with its edition cutoff as the horizon", () => {
    expect(week.issue).toBe(32);
    expect(week.week_start).toBe("2026-10-26");
    expect(week.week_end).toBe("2026-11-01");
    expect(week.as_of).toMatch(/^2026-11-0\dT/);
  });

  it("holds seven days in order, each printed snapshot taken on its own day", () => {
    expect(week.days.map((d) => d.date)).toEqual(["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31", "2026-11-01"]);
    for (const d of week.days.filter((x) => x.available)) {
      expect(d.printed_at!.slice(0, 10)).toBe(d.date);
      expect(d.lead!.buckets).toHaveLength(7);
      expect(d.snapshot).toMatch(/^https:\/\/github\.com\/aacrit\/void--news\/blob\/[0-9a-f]{40}\//);
    }
  });

  it("knows nothing published after its horizon", () => {
    for (const a of week.lead.ledger) expect(a.published_at <= week.as_of, a.url).toBe(true);
  });

  it("draws at most one board row per rung, in ladder order, each from an outlet in the lead's record", () => {
    const order = LEAN_BASELINES.map(([r]) => r);
    const rungs = week.lead.board.map((b) => b.rung);
    expect(new Set(rungs).size).toBe(rungs.length);
    expect([...rungs].sort((a, b) => order.indexOf(a) - order.indexOf(b))).toEqual(rungs);
    expect(rungs.length).toBeLessThanOrEqual(6);
    for (const b of week.lead.board) {
      const hit = week.lead.ledger.find((a) => a.url === b.url);
      expect(hit?.headline, b.outlet).toBe(b.headline);
      expect(hit?.rung).toBe(b.rung);
    }
  });

  it("is small (rule 8)", () => {
    expect(readFileSync(path.join(root, "data", "week-32.json")).byteLength).toBeLessThan(200_000);
  });
});

describe("week 32 page", () => {
  it("shows all seven days, the board, the echo, the margins and the ledger end the reader event watches", () => {
    for (const d of ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]) expect(html).toContain(d);
    expect(html.match(/class="board-row"/g)?.length).toBe(week.lead.board.length);
    expect(html).toContain("The echo");
    expect(html.match(/class="margin"/g)?.length).toBe(week.margins.stories.length);
    expect(html).toContain('id="ledger-end"');
  });

  it("quotes every board headline verbatim (escaped, never rewritten)", () => {
    for (const b of week.lead.board) expect(html).toContain(esc(b.headline));
  });

  it("our own copy has no em dash; only quoted headlines may carry one", () => {
    let own = html;
    const quoted = [
      ...week.days.flatMap((d) => [d.lead?.title ?? "", ...(d.next ?? []).map((n) => n.title)]),
      ...week.lead.ledger.map((a) => a.headline),
      ...week.lead.board.map((b) => b.headline),
      ...week.lead.records.map((r) => r.title),
      ...week.margins.stories.map((m) => m.title),
      week.cover_headline,
      week.echo.title,
    ];
    for (const q of quoted) own = own.split(esc(q)).join("");
    expect(own).not.toContain("—");
  });

  it("sets no inline style (the CSP forbids it) and leaves no placeholder", () => {
    expect(html).not.toMatch(/\sstyle=/);
    expect(html).not.toMatch(/undefined|NaN|__/);
  });
});

describe("telemetry wiring", () => {
  const main = readFileSync(path.join(root, "web", "src", "main.ts"), "utf8");

  it("week_opened fires only from the ledger-end observer, never on load", () => {
    const calls = [...main.matchAll(/sendEvent\("week_opened"\)/g)];
    expect(calls).toHaveLength(1);
    const observer = main.slice(main.indexOf("new IntersectionObserver"), main.indexOf("observer.observe(end)"));
    expect(observer).toContain('sendEvent("week_opened")');
  });

  it("episode_completed fires only from the episode player's final 30 seconds", () => {
    expect(main).toMatch(/currentTime >= video\.duration - COMPLETION_WINDOW_S/);
    expect(main).toContain("COMPLETION_WINDOW_S = 30");
    expect([...main.matchAll(/reportCoreSuccess\(\)/g)]).toHaveLength(2); // definition + the player hook
  });
});

// Week 37 is a schema 2 record (printed editions, the claim, an echo not yet picked) published as sources only.
describe("week 37 page (schema 2, sources only)", () => {
  const w37 = week37 as Week;
  const page = renderWeek(w37, { status: "sources-only" });

  it("says the week is published as its record, and never calls it a rehearsal", () => {
    expect(page).toContain("This week is published as its record.");
    expect(page).toContain("The video has not aired. If it airs later, it plays here, dated to its week. Everything it would show is below.");
    expect(page).not.toMatch(/rehearsal/i);
  });

  it("shows seven printed days, each lead headline verbatim, and counts printed days rather than snapshots", () => {
    for (const d of w37.days) expect(page).toContain(esc(d.lead!.title));
    expect(page).toContain("printed days are in the record");
    expect(page).not.toContain("daily snapshots");
  });

  it("quotes every board headline verbatim and links the printed archive once", () => {
    for (const b of w37.lead.board) expect(page).toContain(esc(b.headline));
    expect(page.split(esc(w37.normalised_from.archive!)).length - 1).toBe(1);
  });

  it("names the founder's late pick, Suez, discloses it was picked late, and labels the span as the record's", () => {
    expect(w37.echo.slug).toBe("suez-crisis");
    expect(w37.echo.status).toBe("candidate");
    expect(w37.echo.picked).toEqual({ advance: false, on: "2026-12-11" });
    expect(page).toContain(
      'Picked on <span class="num" data-numeral>11 Dec 2026</span>, after this week\'s stories were known, from outside the programme\'s echo bank.',
    );
    expect(page).toContain(`<p class="muted echo-span">The record's span</p>\n  <p class="echo-year" data-numeral>${esc(w37.echo.date_display!)}</p>`);
    expect(page).not.toContain("with its own horizon");
    expect(page).toContain(esc(w37.echo.title!));
    expect(page).toContain("Status: candidate.");
    expect(page).not.toContain("Alternate");
    expect(page).not.toContain("Not picked yet.");
    expect(page).not.toMatch(/undefined|null|NaN|__/);
  });

  it("says a pending echo is not picked, and prints no candidate fields it does not have", () => {
    const w = structuredClone(w37) as Week;
    w.echo = { slug: null, status: "pending" };
    const p = renderWeek(w, { status: "sources-only" });
    expect(p).toContain("Not picked yet.");
    expect(p).toContain("the echo (not picked yet)");
    expect(p).not.toMatch(/undefined|null|NaN|__/);
  });

  it("claims no coverage gap: the deep dives hold every article the archive leaves out", () => {
    expect(w37.lead.coverage_complete).toBe(true);
    expect(w37.lead.excluded_clusters).toBeUndefined();
    expect(page).not.toContain("the rest are not in these counts");
  });

  it("states a coverage gap only with counts the record holds: taken, listed, after the horizon, missing from the deep dive", () => {
    const w = structuredClone(w37) as Week;
    const rec = w.lead.records[3];
    const N = (n: number) => `<span class="num" data-numeral>${n}</span>`;
    const at = `For the record of ${N(0).replace("0", dayLabel(rec.date))}, `;
    w.lead.excluded_clusters = [
      { cluster_id: rec.cluster_id!, source_count: rec.source_count, member_count: 90, members_read: 60, links_listed: 84, links_read: 81, after_horizon: 3, members_not_in_deepdive: 2 },
    ];
    expect(renderWeek(w, { status: "sources-only" })).toContain(
      `${at}void news counts ${N(90)} articles, and ${N(81)} of them are in these counts; its archive and coverage record together list ${N(84)} links; ${N(3)} listed links were published after the horizon and are left out; ${N(2)} archive links are missing from its coverage record.</li>`,
    );
    // A union equal to member_count names no listed total, and zeros name nothing.
    w.lead.excluded_clusters = [
      { cluster_id: rec.cluster_id!, source_count: rec.source_count, member_count: 5, members_read: 5, links_listed: 5, links_read: 5, after_horizon: 0, members_not_in_deepdive: 1 },
    ];
    expect(renderWeek(w, { status: "sources-only" })).toContain(
      `${at}void news counts ${N(5)} articles, and ${N(5)} of them are in these counts; ${N(1)} archive links are missing from its coverage record.</li>`,
    );
  });

  it("says plainly that the weekly edition printed no numbers, instead of an empty list", () => {
    expect(w37.cover_numbers).toEqual([]);
    expect(page).toContain("The weekly edition printed no numbers with its cover.");
    expect(page).not.toContain('<ul class="heroes"></ul>');
  });

  it("says the record has no cover numbers field when it is missing, apart from an empty list", () => {
    const w = structuredClone(w37) as Week;
    w.cover_numbers = null;
    const p = renderWeek(w, { status: "sources-only" });
    expect(p).toContain("The record holds no cover numbers field for this weekly edition.");
    expect(p).not.toContain("printed no numbers");
  });

  it("tells apart coverage record links that share a date by the record's title", () => {
    const labels = [...page.matchAll(/>(Lead coverage record, [^<]*)<\/a>/g)].map((m) => m[1]);
    expect(labels.length).toBe(w37.lead.records.filter((r) => r.deepdive).length);
    expect(new Set(labels).size).toBe(labels.length);
  });

  it("marks context records, names the margins' rank as headline rank, and shows every ledger row", () => {
    expect(page.match(/record-role">Context</g)?.length).toBe(w37.lead.records.filter((r) => r.role === "context").length);
    expect(page).toContain("headline rank at or above the week's 70th percentile");
    expect(page.match(/<tr><td data-numeral>/g)?.length).toBe(w37.lead.ledger.length);
  });

  it("sets no inline style, and our own copy has no em dash", () => {
    // A tag, not text: one record headline quotes markup with a style attribute, and is printed escaped.
    expect(page).not.toMatch(/<[^>]*\sstyle=/);
    expect(page).toContain("&lt;span style=&quot;");
    let own = page;
    const quoted = [
      ...w37.days.flatMap((d) => [d.lead?.title ?? "", ...(d.next ?? []).map((n) => n.title)]),
      ...w37.lead.ledger.map((a) => a.headline ?? ""),
      ...w37.lead.board.map((b) => b.headline),
      ...w37.lead.records.map((r) => r.title),
      ...w37.margins.stories.map((m) => m.title),
      w37.cover_headline,
    ];
    for (const q of quoted) if (q) own = own.split(esc(q)).join("");
    expect(own).not.toContain("—");
  });
});

describe("escaping in the week renderer", () => {
  const XSS = '"><img src=x onerror=alert(1)>';
  const w37 = week37 as Week;
  const hostile = (): Week => {
    const w = structuredClone(w37) as Week;
    w.cover_headline = XSS;
    w.days[0].lead!.title = XSS;
    w.days[0].next![0].title = XSS;
    w.days[1] = { date: w.days[1].date, available: false, archive_missing: XSS };
    w.lead.records[0].title = XSS;
    w.lead.board[0].headline = XSS;
    w.lead.board[0].url = XSS;
    w.lead.board[0].outlet = XSS;
    w.lead.ledger[0] = { ...w.lead.ledger[0], outlet: XSS, url: XSS, headline: XSS };
    w.lead.ledger[1] = { ...w.lead.ledger[1], headline: null, published_at: null };
    w.margins.stories[0].title = XSS;
    w.margins.stories[0].category = XSS;
    w.normalised_from.weekly = XSS;
    w.normalised_from.archive = XSS;
    w.normalised_from.origin_main = XSS;
    w.echo = { slug: "x", title: XSS, date_display: XSS, horizon: XSS, status: XSS, page: XSS, record: XSS, alternate: XSS };
    return w;
  };

  for (const status of ["rehearsal", "sources-only"] as const) {
    it(`escapes every record value in text and attributes (${status})`, () => {
      const page = renderWeek(hostile(), { status });
      expect(page).not.toContain("<img");
      expect(page).not.toContain(XSS);
      expect(page).toContain("&quot;&gt;&lt;img src=x onerror=alert(1)&gt;");
    });
  }

  it("refuses a rung that is not on the ladder rather than printing it into a class", () => {
    const w = structuredClone(w37) as Week;
    (w.lead.board[0] as { rung: string }).rung = XSS;
    expect(() => renderWeek(w, { status: "sources-only" })).toThrow(/rung/);
  });

  it("says a ledger row has no headline or time when the record holds none", () => {
    const page = renderWeek(hostile(), { status: "sources-only" });
    expect(page).toContain("No headline in the record");
    expect(page).toContain("Not recorded");
  });
});
