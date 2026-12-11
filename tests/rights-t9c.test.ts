// T9c: whether a footage item is telecined is measured from its own file (ffmpeg idet), never assumed, and written
// to the ledger by scripts/rights.mjs telecine (the engine's A6 telecine-declared reads it). No media, no ffmpeg.
// Lifted from #45; the ledger is the frozen issue 33's, copied to a scratch root, not issue 35's.
import { describe, expect, it } from "vitest";
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { runTelecine } from "../scripts/rights.mjs";
import { decide, parseIdet, windowOf } from "../scripts/lib/rights/telecine.mjs";
import { validateLedger } from "../scripts/lib/rights/ledger.mjs";

const IDET = (p: number, neither: number, top: number, bottom = 0, tff = 0) => [
  "[Parsed_idet_0 @ 0x1] Repeated Fields: Neither:     0 Top:     0 Bottom:     0",
  "[Parsed_idet_0 @ 0x1] Multi frame detection: TFF:     0 BFF:     0 Progressive:     0 Undetermined:     0",
  `[Parsed_idet_0 @ 0x2] Repeated Fields: Neither: ${neither} Top: ${top} Bottom: ${bottom}`,
  `[Parsed_idet_0 @ 0x2] Single frame detection: TFF: ${tff} BFF: 0 Progressive: ${p} Undetermined: 0`,
  `[Parsed_idet_0 @ 0x2] Multi frame detection: TFF: ${tff} BFF: 0 Progressive: ${p} Undetermined: 0`,
].join("\n");

describe("telecine: idet's counts decide it, or nothing is decided", () => {
  it("reads the input's own counts (the last idet block), not the first, empty one", () => {
    expect(parseIdet(IDET(600, 600, 0))).toEqual({
      multi: { tff: 0, bff: 0, progressive: 600, undetermined: 0 },
      repeated: { neither: 600, top: 0, bottom: 0 },
    });
    expect(parseIdet("no idet here")).toBeNull();
  });
  it("clean progressive with no repeated field is not telecined", () => {
    expect(decide(parseIdet(IDET(600, 600, 0))).telecined).toBe(false);
  });
  it("3:2 pulldown (a field repeated in 2 of 5 frames) is telecined", () => {
    expect(decide(parseIdet(IDET(600, 360, 240))).telecined).toBe(true);
  });
  it("interlaced video, too few frames or an in-between share decide nothing", () => {
    expect(decide(parseIdet(IDET(0, 600, 0, 0, 600))).telecined).toBeNull();
    expect(decide(parseIdet(IDET(10, 10, 0))).telecined).toBeNull();
    expect(decide(parseIdet(IDET(600, 540, 60))).telecined).toBeNull();
    expect(decide(null).telecined).toBeNull();
  });
  it("reads the aired span (the fit), at most 20 s of it", () => {
    expect(windowOf({ fit: { in_s: 45, out_s: 70 } })).toEqual({ fromS: 45, durS: 20 });
    expect(windowOf({ fit: { in_s: 3, out_s: 8 } })).toEqual({ fromS: 3, durS: 5 });
    expect(windowOf({})).toEqual({ fromS: 0, durS: 20 });
  });
});

function episode() {
  // the frozen issue 33's ledger, copied into a scratch root: a real ledger that validates, never written in place
  const root = mkdtempSync(path.join(os.tmpdir(), "t9c-"));
  const dir = path.join(root, "episodes", "33");
  mkdirSync(dir, { recursive: true });
  const ledger = JSON.parse(readFileSync(path.join("episodes", "33", "rights-ledger.json"), "utf8"));
  ledger.items = ledger.items.map(({ telecined, telecine_check, ...i }: Record<string, unknown>) => i);
  writeFileSync(path.join(dir, "rights-ledger.json"), JSON.stringify(ledger));
  const media = path.join(root, "media");
  mkdirSync(path.join(media, "33"), { recursive: true });
  for (const i of ledger.items) writeFileSync(path.join(media, "33", i.file), "x");
  const shaOf = (id: string) => ledger.items.find((i: { id: string }) => i.id === id).sha256;
  return { root, dir, media, shaOf };
}

describe("rights.mjs telecine: written only when the file is the ledger's and the counts decide", () => {
  const now = () => new Date("2026-11-22T02:00:00Z");
  it("writes telecined and its measure to the item, and the ledger still passes", async () => {
    const { root, dir, media, shaOf } = episode();
    const r = await runTelecine({ root, issue: 33, itemId: "e33-day6-pic", mediaDir: media, now,
      sha: async () => shaOf("e33-day6-pic"), measure: () => ({ counts: parseIdet(IDET(600, 600, 0)), ffmpeg: "ffmpeg version test" }) });
    expect(r.telecined).toBe(false);
    const ledger = JSON.parse(readFileSync(path.join(dir, "rights-ledger.json"), "utf8"));
    const item = ledger.items.find((i: { id: string }) => i.id === "e33-day6-pic");
    expect(item.telecined).toBe(false);
    expect(item.telecine_check.span_s).toEqual([0, 20]);   // its fit is 0 to 33 s: the first 20 s of it
    expect(validateLedger(ledger)).toEqual([]);
  });
  it("refuses a file that is not the ledger's, before measuring", async () => {
    const { root, media } = episode();
    const measure = () => { throw new Error("measured a file that is not the ledger's"); };
    await expect(runTelecine({ root, issue: 33, itemId: "e33-day6-pic", mediaDir: media, now, sha: async () => "0".repeat(64), measure }))
      .rejects.toThrow(/is not the ledger's/);
  });
  it("writes nothing when the counts do not decide", async () => {
    const { root, dir, media, shaOf } = episode();
    const before = readFileSync(path.join(dir, "rights-ledger.json"), "utf8");
    await expect(runTelecine({ root, issue: 33, itemId: "e33-day6-pic", mediaDir: media, now,
      sha: async () => shaOf("e33-day6-pic"), measure: () => ({ counts: parseIdet(IDET(600, 540, 60)), ffmpeg: null }) }))
      .rejects.toThrow(/not decided/);
    expect(readFileSync(path.join(dir, "rights-ledger.json"), "utf8")).toBe(before);
  });
  it("refuses an item that is not footage", async () => {
    const { root, media } = episode();
    await expect(runTelecine({ root, issue: 33, itemId: "e33-day6-doc", mediaDir: media, now })).rejects.toThrow(/not footage/);
  });
});

import { pdFiles, pdUpload, pdVerified } from "../scripts/lib/rights/pull.mjs";

describe("pd-sources: only pd-us-federal files, and only bytes that hash to the ledger", () => {
  const ledger = { items: [
    { id: "a", licence: "pd-us-federal", file: "a.html", sha256: "1".repeat(64) },
    { id: "b", licence: "cc-by-4.0", file: "b.mp4", sha256: "2".repeat(64) },
    { id: "c", licence: "own-property", file: "c.png", sha256: "3".repeat(64) },
    { id: "d", licence: "pd-us-federal", file: "../d.html", sha256: "4".repeat(64) },
    { id: "e", licence: "pd-us-federal", file: "e.html", sha256: "5".repeat(64) },
  ] };
  it("lists only the federal works' bare file names", () => {
    expect(pdFiles(ledger)).toEqual(["a.html", "e.html"]);
  });
  it("verifies each against the ledger and refuses a mismatch, a missing file and a path", async () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), "t9c-pd-"));
    writeFileSync(path.join(dir, "a.html"), "x");
    writeFileSync(path.join(dir, "b.mp4"), "x");
    const hash = async (p: string) => ({ sha256: p.endsWith("a.html") ? "1".repeat(64) : "9".repeat(64) });
    const r = await pdVerified({ ledger, mediaDir: dir, hash });
    expect(r.ok).toEqual([path.join(dir, "a.html")]);
    expect(r.refused.map((x: { id: string }) => x.id)).toEqual(["d", "e"]);
  });
});

describe("pd-upload: the release gets exactly the verified federal files, or nothing", () => {
  const ledger = { items: [
    { id: "a", licence: "pd-us-federal", file: "a.html", sha256: "1".repeat(64) },
    { id: "b", licence: "cc-by-4.0", file: "b.mp4", sha256: "2".repeat(64) },
  ] };
  const fake = (viewStatus = 0) => {
    const calls: string[][] = [];
    return { calls, gh: (args: string[]) => { calls.push(args); return { status: args[1] === "view" ? viewStatus : 0, stderr: "" }; } };
  };
  it("uploads only pdVerified's ok list, creating the prerelease when absent", async () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), "t9c-up-"));
    writeFileSync(path.join(dir, "a.html"), "x");
    writeFileSync(path.join(dir, "b.mp4"), "x");
    const { calls, gh } = fake(1);
    const r = await pdUpload({ ledger, mediaDir: dir, issue: 37, gh, hash: async () => ({ sha256: "1".repeat(64) }) });
    expect(r.uploaded).toEqual([path.join(dir, "a.html")]);
    expect(calls.map((c) => c.slice(0, 3))).toEqual([["release", "view", "pd-sources-37"], ["release", "create", "pd-sources-37"], ["release", "upload", "pd-sources-37"]]);
    expect(calls[2]).toEqual(["release", "upload", "pd-sources-37", path.join(dir, "a.html"), "--clobber"]);
  });
  it("uploads nothing and calls no gh command when any federal file is refused", async () => {
    const dir = mkdtempSync(path.join(os.tmpdir(), "t9c-up-"));
    writeFileSync(path.join(dir, "a.html"), "x");
    const { calls, gh } = fake();
    const r = await pdUpload({ ledger, mediaDir: dir, issue: 37, gh, hash: async () => ({ sha256: "9".repeat(64) }) });
    expect(r.uploaded).toEqual([]);
    expect(r.refused.map((x: { id: string }) => x.id)).toEqual(["a"]);
    expect(calls).toEqual([]);
  });});
