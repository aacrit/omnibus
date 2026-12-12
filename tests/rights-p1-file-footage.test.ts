// P1 (founder ruling 2026-12-11, docs/decisions/2026-12-11-p1-file-footage-is-labelled-b-roll.md): file b-roll
// from Commons may air, labelled. A file_footage item records its own date and place; the blocking lint
// file-footage holds it to them, to a date on the record, to a date before the week, and to a fit that says file.
import { describe, expect, it } from "vitest";
import { RULES, lintFileFootage } from "../scripts/lib/rights/lints.mjs";
import { fileFootageProblems } from "../scripts/lib/rights/records.mjs";
import { resolveRequests } from "../scripts/lib/rights/resolve.mjs";

const WINDOW = { from: "2026-11-30", to: "2026-12-06T09:06:29Z" };
const item = (over: Record<string, unknown> = {}) => ({
  id: "e37-p4-file-beijing",
  kind: "footage",
  date: "2019-06-20",
  file_footage: { date: "2019-06-20", place: "Beijing" },
  fit: { beat: "thread-20885894", why: "File footage of Beijing from 2019, never this week's visit.", in_s: 0, out_s: 10 },
  ...over,
});

describe("P1: file-footage", () => {
  it("is a blocking rule", () => {
    expect(RULES).toContain("file-footage");
  });

  it("passes a labelled file item dated before the week", () => {
    expect(fileFootageProblems(item(), { window: WINDOW })).toEqual([]);
  });

  it("refuses an item with no place or no date of its own", () => {
    expect(fileFootageProblems(item({ file_footage: { date: "2019-06-20", place: " " } }), { window: WINDOW }).join(" ")).toMatch(/place/);
    expect(fileFootageProblems(item({ file_footage: { place: "Beijing" } }), { window: WINDOW }).join(" ")).toMatch(/date/);
    expect(fileFootageProblems(item({ date: null }), { window: WINDOW }).join(" ")).toMatch(/no date on the record/);
  });

  it("refuses a file date the record does not bear out", () => {
    expect(fileFootageProblems(item({ date: "2021-03-01" }), { window: WINDOW }).join(" ")).toMatch(/does not match the record's date 2021-03-01/);
  });

  it("refuses file footage dated inside or after the week: it would claim to be this week's event", () => {
    const p = fileFootageProblems(item({ date: "2026-12-02", file_footage: { date: "2026-12-02", place: "Beijing" } }), { window: WINDOW });
    expect(p.join(" ")).toMatch(/is not before the week's window/);
  });

  it("refuses a fit that does not say file, or that claims the day's own event", () => {
    expect(fileFootageProblems(item({ fit: { beat: "x", why: "Beijing streets." } }), { window: WINDOW }).join(" ")).toMatch(/must say it is file/);
    expect(fileFootageProblems(item({ fit: { beat: "x", why: "File footage.", shows_days_event: true } }), { window: WINDOW }).join(" ")).toMatch(/shows_days_event/);
  });

  it("refuses it on a still or a document", () => {
    expect(fileFootageProblems(item({ kind: "document" }), { window: WINDOW }).join(" ")).toMatch(/footage or a still/);
  });

  it("names nothing for an item that is not file footage", () => {
    expect(fileFootageProblems({ id: "x", kind: "footage", date: "2026-12-03" }, { window: WINDOW })).toEqual([]);
  });

  it("runs over a ledger, with or without the window", () => {
    const ledger = { issue: 37, items: [item(), item({ id: "bad", fit: { beat: "x", why: "Beijing." } })] };
    const found = lintFileFootage(ledger, { window: WINDOW });
    expect(found.map((x: { item: string }) => x.item)).toEqual(["bad"]);
    expect(found[0].rule).toBe("file-footage");
    expect(lintFileFootage(ledger).map((x: { item: string }) => x.item)).toEqual(["bad"]);
  });
});

describe("P1: a pin's file_footage reaches the candidate", () => {
  const rundown = { issue: 37, asset_requests: [{ id: "r1", for: "package_4", kind: "footage", purpose: "file b-roll", ladder: [{ tier: 1, adapter: "commons", query: "File:Beijing.webm", window: { from: "1900-01-01", to: WINDOW.to } }], fallback: "tier 4" }] };
  const http = { getJson: async () => ({ status: "not_found" }), getText: async () => ({ status: "not_found" }) };

  it("is carried, and a malformed one is refused", async () => {
    const pin = { tier: 1, adapter: "commons", ref: "File:Beijing.webm", fit: { beat: "b", why: "File footage." }, file_footage: { date: "2019-06-20", place: "Beijing" } };
    const doc = await resolveRequests(rundown, { pins: { r1: [pin] }, http });
    expect(doc.requests[0].candidates[0].file_footage).toEqual({ date: "2019-06-20", place: "Beijing" });
    await expect(resolveRequests(rundown, { pins: { r1: [{ ...pin, file_footage: { date: "", place: "Beijing" } }] }, http })).rejects.toThrow(/file_footage must be \{ date, place \}/);
  });
});
