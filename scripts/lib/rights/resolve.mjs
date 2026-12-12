// Stage 8, step 1: the rundown's asset requests (episodes/<issue>/rundown.json
// asset_requests, each a ladder of searches) resolved into the fetcher's
// request file (episodes/<issue>/assets.json): concrete candidates in ladder
// order, each with its step's tier and date window. Nothing is chosen here;
// the fetcher still checks every candidate's rights, provenance and date.
//
// How each step is resolved:
//   commons  a "File:" name is pinned as given; anything else is a Commons
//            search (CirrusSearch syntax, as the rundown writes it), top hits
//   nasa     NASA Images search with the step's parameters, top hits
//   loc      loc.gov search with the step's parameters, top items
//   dvids    with DVIDS_API_KEY, one search per OR alternative (DVIDS has no
//            OR), hits published by the window's end, newest first; without
//            the key, passed through and the adapter skips it with its reason
//   gov-federal, wayback-date-witness
//            the episode's pins file (episodes/<issue>/asset-pins.json) says
//            how: a pinned item, a federal RSS feed filtered to the window, a
//            Wayback CDX search inside the window, or a probe of a host that
//            has no readable search (its answer becomes the reason)
//   e6-graphics, and hosts outside the allowlist
//            not fetched; recorded with the reason, for the drop record
// Net-new. Network only through the injected http.

import { hostRefusal, isOwnUrl } from "./http.mjs";
import { titleKey } from "./fetcher.mjs";
import { REQUESTS_SCHEMA_ID } from "./ledger.mjs";
import { findCaptures } from "./adapters/wayback.mjs";
import { queryAlternatives as dvidsAlternatives, redact as dvidsRedact, searchResults as dvidsResults, searchUrl as dvidsSearchUrl } from "./adapters/dvids.mjs";
import { clip } from "./text.mjs";
import { recordKindReviewProblems } from "./records.mjs";

/** Adapters with no search: their items are pinned by page (a sourcing pass finds them on the source's own site). */
export const PIN_ONLY = new Set(["kremlin", "kantei"]);

export const SEARCH_HITS = 8;

/** "q=Explorer 1 teletype; media_type=video; year_start=1958" as an object. */
export function stepParams(query) {
  const out = {};
  for (const part of String(query).split(/;\s*/)) {
    const m = part.match(/^\s*([a-z_]+)=(.*)$/);
    if (m) out[m[1]] = m[2].trim();
  }
  return out;
}

export function commonsSearchUrl(q, limit = SEARCH_HITS) {
  const p = new URLSearchParams({ action: "query", format: "json", formatversion: "2", list: "search", srnamespace: "6", srlimit: String(limit), srsearch: q });
  return `https://commons.wikimedia.org/w/api.php?${p}`;
}

export function nasaSearchUrl(params) {
  const p = new URLSearchParams();
  for (const k of ["q", "media_type", "year_start", "year_end", "center"]) if (params[k]) p.set(k, params[k]);
  p.set("page_size", String(SEARCH_HITS));
  return `https://images-api.nasa.gov/search?${p}`;
}

export function locSearchUrl(params) {
  const p = new URLSearchParams({ q: params.q ?? "", fo: "json", c: String(SEARCH_HITS) });
  if (params.dates) p.set("dates", params.dates);
  return `https://www.loc.gov/search/?${p}`;
}

/** The fallback tier a request's fallback text names: tier 4 (drawn), tier 5 (typeset), or null. */
export function fallbackTier(text) {
  const m = String(text ?? "").match(/\btier ([45])\b/i);
  if (m) return Number(m[1]);
  if (/\bDRAWN\b|\blocator map\b|\bprinted (front )?page\b|\bcount card\b|\bend frame\b/.test(String(text))) return 4;
  if (/\btypeset\b/i.test(String(text))) return 5;
  return null;
}

function hostOfStep(step) {
  return String(step.host ?? "").split(/\s/)[0];
}

/** Pure: the items an RSS feed lists inside a window whose title or description matches. */
export function rssItems(xml, { match, window, field = "title" }) {
  const re = new RegExp(match, "i");
  const from = Date.parse(String(window.from).length === 10 ? `${window.from}T00:00:00Z` : window.from);
  const to = Date.parse(String(window.to).length === 10 ? `${window.to}T23:59:59Z` : window.to);
  const out = [];
  for (const m of String(xml).matchAll(/<item>([\s\S]*?)<\/item>/g)) {
    const g = (k) => (m[1].match(new RegExp(`<${k}>(?:<!\\[CDATA\\[)?([\\s\\S]*?)(?:\\]\\]>)?</${k}>`)) ?? [])[1] ?? "";
    const t = Date.parse(g("pubDate"));
    if (!Number.isFinite(t) || t < from || t > to) continue;
    if (!re.test(field === "title" ? g("title") : `${g("title")} ${g("description")}`)) continue;
    const link = g("link").trim();
    if (/^https:\/\//.test(link)) out.push({ link, title: g("title").trim(), at: new Date(t).toISOString() });
  }
  return out;
}

async function resolvePin(pin, step, { http, echoPick }) {
  const tier = pin.tier ?? step.tier;
  const window = step.window ? { from: step.window.from, to: step.window.to } : undefined;
  const host = pin.host ?? hostOfStep(step);
  if (pin.finder === "rss") {
    const found = [];
    for (let page = 1; page <= (pin.pages ?? 1); page++) {
      const url = page === 1 ? pin.feed : `${pin.feed}?paged=${page}`;
      let r;
      try {
        r = await http.getText(url);
      } catch (err) {
        return { candidates: [], not_fetched: [{ tier, host, reason: `the feed ${url} could not be read: ${clip(err.message, 200)}` }] };
      }
      if (r.status !== "ok") break;
      found.push(...rssItems(r.text, { match: pin.match, window, field: pin.field }));
    }
    if (!found.length) return { candidates: [], not_fetched: [{ tier, host, reason: `${pin.feed} lists no item matching /${pin.match}/ between ${window.from} and ${window.to}` }] };
    return { candidates: found.map((f) => ({ adapter: "gov", ref: f.link, tier, window })), not_fetched: [] };
  }
  if (pin.finder === "cdx") {
    const caps = [];
    for (const pattern of [].concat(pin.pattern)) {
      try {
        caps.push(...(await findCaptures(pattern, window, { http })));
      } catch (err) {
        return { candidates: [], not_fetched: [{ tier, host: "web.archive.org", reason: `the Wayback index could not be read for ${pattern}: ${clip(err.message, 200)}` }] };
      }
    }
    if (!caps.length) {
      return { candidates: [], not_fetched: [{ tier, host: "web.archive.org", reason: `not captured: the Wayback Machine holds no capture of ${[].concat(pin.pattern).join(" or ")} between ${window.from} and ${window.to}` }] };
    }
    const latest = caps.sort((a, b) => b.timestamp.localeCompare(a.timestamp)).slice(0, pin.limit ?? 5);
    return { candidates: latest.map((c) => ({ adapter: "wayback", ref: c.capture_url, tier, window, pinned: true })), not_fetched: [] };
  }
  if (pin.finder === "probe") {
    try {
      const r = await http.getText(pin.url);
      return { candidates: [], not_fetched: [{ tier, host, reason: r.status === "ok" ? pin.why : `${pin.url} answered not found` }] };
    } catch (err) {
      return { candidates: [], not_fetched: [{ tier, host, reason: `${pin.url}: ${clip(err.message, 200)}; ${pin.why}` }] };
    }
  }
  const c = { adapter: pin.adapter, ref: pin.ref, tier, pinned: true };
  if (window) c.window = window;
  if (pin.media) c.media = pin.media;
  // How the item's own sound airs (the CoS's ruling recorded on the pin); the fetcher carries it into the ledger.
  if (pin.audio !== undefined) {
    if (pin.audio?.mode !== "muted" || !String(pin.audio?.reason ?? "").trim()) throw new Error(`pin ${pin.ref}: audio must be { mode: "muted", reason }`);
    c.audio = { mode: "muted", reason: clip(String(pin.audio.reason), 600) };
  }
  // The sourcing pass's fit (why the item shows the beat, its in and out seconds) and a fair-use record ride with the candidate.
  if (pin.fit !== undefined) {
    if (!String(pin.fit?.why ?? "").trim()) throw new Error(`pin ${pin.ref}: fit must state why the item shows its beat`);
    c.fit = pin.fit;
  }
  if (pin.fair_use !== undefined) c.fair_use = pin.fair_use;
  // A dot label the shot must carry wherever the item airs (a sourcing pass's requirement: another place or day than the line names).
  if (pin.dot_label !== undefined) {
    if (!String(pin.dot_label?.text ?? "").trim() || !String(pin.dot_label?.why ?? "").trim()) throw new Error(`pin ${pin.ref}: dot_label must be { text, why }`);
    c.dot_label = { text: clip(String(pin.dot_label.text), 120), why: clip(String(pin.dot_label.why), 600) };
  }
  // Labelled file b-roll (P1, founder ruling 2026-12-11): the footage's own date and place; the file-footage lint holds it.
  if (pin.file_footage !== undefined) {
    const ff = pin.file_footage;
    if (!/^\d{4}(?:-\d{2}(?:-\d{2})?)?$/.test(String(ff?.date ?? "")) || !String(ff?.place ?? "").trim()) throw new Error(`pin ${pin.ref}: file_footage must be { date, place } (the footage's own date, YYYY[-MM[-DD]], and place)`);
    c.file_footage = { date: String(ff.date), place: clip(String(ff.place), 120) };
  }
  // Whether the file shows bodies, and the seconds that do, which the fit must leave out (CoS ruling, rights fix round 4).
  if (pin.shows_bodies !== undefined) {
    if (typeof pin.shows_bodies !== "boolean") throw new Error(`pin ${pin.ref}: shows_bodies must be true or false`);
    c.shows_bodies = pin.shows_bodies;
  }
  if (pin.bodies_excluded !== undefined) {
    const b = pin.bodies_excluded;
    if (pin.shows_bodies !== true || !(Number.isFinite(b?.from_s) && Number.isFinite(b?.to_s) && b.to_s > b.from_s) || !String(b?.note ?? "").trim()) throw new Error(`pin ${pin.ref}: bodies_excluded must be { from_s, to_s, note } beside shows_bodies: true`);
    const f = pin.fit ?? {};
    if (!(Number.isFinite(f.in_s) && Number.isFinite(f.out_s) && (f.out_s <= b.from_s || f.in_s >= b.to_s))) throw new Error(`pin ${pin.ref}: its fit must name an in_s..out_s clear of the excluded ${b.from_s}..${b.to_s} s`);
    c.bodies_excluded = { from_s: b.from_s, to_s: b.to_s, note: clip(String(b.note), 400) };
  }
  // A checking role's review of what kind of record the footage is (T5): only a signed one is carried.
  if (pin.record_kind !== undefined) {
    const p = recordKindReviewProblems(pin.record_kind);
    if (p.length) throw new Error(`pin ${pin.ref}: ${p.join("; ")}`);
    c.record_kind = { kind: pin.record_kind.kind, by: String(pin.record_kind.by).toLowerCase(), at: String(pin.record_kind.at), why: clip(String(pin.record_kind.why), 600) };
  }
  // The record of a frame check of the item's on-screen marks (S4 review): the fetcher and the lint hold it to marksProblems.
  if (pin.marks_checked !== undefined) c.marks_checked = pin.marks_checked;
  // A second catalogue record that states the item's day (the fetcher reads it and refines the date).
  if (pin.date_record !== undefined) {
    if (!String(pin.date_record?.adapter ?? "").trim() || !String(pin.date_record?.ref ?? "").trim()) throw new Error(`pin ${pin.ref}: date_record must be { adapter, ref }`);
    c.date_record = { adapter: String(pin.date_record.adapter), ref: String(pin.date_record.ref) };
  }
  const sha = pin.sha256 ?? (pin.sha256_from ? echoPick?.sources?.find((s) => `echo-pick:${s.id}` === pin.sha256_from)?.sha256 : undefined);
  if (pin.sha256_from && !sha) throw new Error(`pin ${pin.ref}: ${pin.sha256_from} names no source with a sha256`);
  if (sha) c.sha256 = sha;
  return { candidates: [c], not_fetched: [] };
}

/** A video file name, or a DVIDS video id ("video:1028785"). */
const VIDEO = /\.(webm|ogv|mp4|m4v|mov|mpe?g)$|^video:\d+$/i;

/** For a footage request, a step's video hits before its stills (stills stay as the rostrum fallback). */
export function videoFirst(cands) {
  return [...cands.filter((c) => VIDEO.test(c.ref)), ...cands.filter((c) => !VIDEO.test(c.ref))];
}

async function searchStep(stepIn, { http, env, searchTo = null }) {
  const step = { ...stepIn, query: stepIn.query ?? stepIn.ref ?? "" };
  const window = step.window ? { from: step.window.from, to: step.window.to } : undefined;
  const base = { tier: step.tier, ...(window ? { window } : {}) };
  if (step.adapter === "commons") {
    if (/^File:/.test(step.query)) return [{ adapter: "commons", ref: step.query, ...base, pinned: true }];
    const r = await http.getJson(commonsSearchUrl(step.query));
    const hits = r.status === "ok" ? (r.json?.query?.search ?? []).map((h) => h.title) : [];
    return hits.map((t) => ({ adapter: "commons", ref: t, ...base }));
  }
  if (step.adapter === "uastate") {
    // Ukraine's state bodies through Commons (T5): a Commons search whose hits the uastate adapter holds to the body checks.
    if (/^File:/.test(step.query)) return [{ adapter: "uastate", ref: step.query, ...base, pinned: true }];
    const r = await http.getJson(commonsSearchUrl(step.query));
    const hits = r.status === "ok" ? (r.json?.query?.search ?? []).map((h) => h.title) : [];
    return hits.map((t) => ({ adapter: "uastate", ref: t, ...base }));
  }
  if (step.adapter === "nasa") {
    const r = await http.getJson(nasaSearchUrl(stepParams(step.query)));
    const ids = r.status === "ok" ? (r.json?.collection?.items ?? []).map((i) => i.data?.[0]?.nasa_id).filter(Boolean) : [];
    return ids.slice(0, SEARCH_HITS).map((id) => ({ adapter: "nasa", ref: id, ...base }));
  }
  if (step.adapter === "loc") {
    const r = await http.getJson(locSearchUrl(stepParams(step.query)));
    const ids = r.status === "ok" ? (r.json?.results ?? []).map((x) => String(x.id ?? "").match(/\/item\/([^/]+)\/?$/)?.[1]).filter(Boolean) : [];
    return [...new Set(ids)].slice(0, SEARCH_HITS).map((id) => ({ adapter: "loc", ref: id, ...base }));
  }
  if (step.adapter === "dvids") {
    // Without a key the step stays a search the adapter skips with its reason; with one, DVIDS is searched inside the window.
    const key = env?.DVIDS_API_KEY;
    if (!key) return [{ adapter: "dvids", ref: clip(`search: ${step.query}`, 400), ...base }];
    try {
      // DVIDS has no OR: each alternative is its own search, and the hits are merged newest first.
      const params = stepParams(step.query);
      const hits = new Map();
      for (const q of dvidsAlternatives(params.q)) {
        // Ruling A: a Week day's search runs to the edition cutoff; the fetcher still holds each hit to the day's own event.
        const reach = searchTo && window ? { ...window, to: searchTo } : window;
        const r = await http.getJson(dvidsSearchUrl({ ...params, q }, reach, key));
        if (r.status === "ok") for (const h of dvidsResults(r.json, reach)) if (!hits.has(h.id)) hits.set(h.id, h);
      }
      return [...hits.values()].sort((a, b) => b.published - a.published).slice(0, SEARCH_HITS).map((h) => ({ adapter: "dvids", ref: h.id, ...base }));
    } catch (err) {
      throw new Error(dvidsRedact(err.message, key));
    }
  }
  return null;
}

/**
 * Resolves every request. pins: { <request id>: [pin, ...] } for the
 * federal and Wayback steps; echoPick: the episode's echo-pick.json (for
 * pinned sha256 values). Returns the assets.json document.
 */
export async function resolveRequests(rundown, { pins = {}, echoPick = null, http, env = process.env, log = () => {} }) {
  const requests = [];
  // The edition cutoff (the rundown's as_of): ruling A admits a Week day's own picture published by it.
  const editionCutoff = typeof rundown.as_of === "string" && /^\d{4}-\d{2}-\d{2}/.test(rundown.as_of) ? rundown.as_of : null;
  for (const req of rundown.asset_requests ?? []) {
    const searchTo = /^week-day-\d+$/.test(String(req.for ?? "")) ? editionCutoff : null;
    const candidates = [];
    const notFetched = [];
    for (const step of req.ladder ?? []) {
      const host = hostOfStep(step);
      const adapter = String(step.adapter ?? "");
      if (adapter === "e6-graphics") {
        notFetched.push({ tier: step.tier, host, reason: `drawn by E6 from ${host} data, not fetched: ${clip(step.query ?? step.ref, 300)}` });
        continue;
      }
      if (/^gov-federal|^wayback/.test(adapter)) {
        const mine = (pins[req.id] ?? []).filter((p) => !p.exclude && (p.tier ?? step.tier) === step.tier && (!p.host || p.host === host));
        if (!mine.length) {
          notFetched.push({ tier: step.tier, host, reason: `no readable search on ${host} and no pinned item, so the step was not resolved` });
          continue;
        }
        for (const pin of mine) {
          const r = await resolvePin(pin, step, { http, echoPick });
          candidates.push(...r.candidates);
          notFetched.push(...r.not_fetched);
        }
        continue;
      }
      if (adapter === "voidnews") {
        // void news's own pages are pinned (deployment, page, tour target); the capture step renders them.
        const mine = (pins[req.id] ?? []).filter((p) => p.adapter === "voidnews" && (p.tier ?? step.tier) === step.tier);
        if (!mine.length) notFetched.push({ tier: step.tier, host, reason: "no own page is pinned for this request" });
        for (const p of mine) candidates.push({ adapter: "voidnews", ref: p.ref, tier: step.tier, pinned: true, ...(step.window ? { window: { from: step.window.from, to: step.window.to } } : {}) });
        continue;
      }
      if (!adapter || adapter === "null") {
        notFetched.push({ tier: step.tier, host, reason: `${host} is outside the fetcher's allowlist and its federal extension` });
        continue;
      }
      // A pinned item for a searchable step (a founder ruling, an echo pick) goes before the search's hits.
      for (const pin of (pins[req.id] ?? []).filter((p) => !p.exclude && p.adapter === adapter && (p.tier ?? step.tier) === step.tier)) {
        candidates.push(...(await resolvePin(pin, step, { http, echoPick })).candidates);
      }
      if (PIN_ONLY.has(adapter)) {
        if (!(pins[req.id] ?? []).some((p) => !p.exclude && p.adapter === adapter && (p.tier ?? step.tier) === step.tier)) {
          notFetched.push({ tier: step.tier, host, reason: `${adapter} has no search: its items are pinned by page, and none is pinned for this step` });
        }
        continue;
      }
      let found;
      try {
        found = await searchStep(step, { http, env, searchTo });
      } catch (err) {
        notFetched.push({ tier: step.tier, host, reason: `the search failed: ${clip(err.message, 300)}` });
        continue;
      }
      if (found === null) notFetched.push({ tier: step.tier, host, reason: `adapter ${adapter} is not one the fetcher has` });
      else if (!found.length) notFetched.push({ tier: step.tier, host, reason: `the search found nothing: ${clip(step.query ?? step.ref, 300)}` });
      else candidates.push(...(req.kind === "footage" ? videoFirst(found) : found));
    }
    // A sourcing pass's pin on an adapter no ladder step names (NARA film for a Commons ladder) is
    // not dropped: it joins at its own tier and window, which it must state, then ladder order holds.
    const stepAdapters = new Set((req.ladder ?? []).map((s) => String(s.adapter ?? "")));
    const extra = (pins[req.id] ?? []).filter((p) => p.from_file && !p.exclude && !stepAdapters.has(p.adapter) && !/^gov-federal|^wayback/.test(String(p.adapter)));
    for (const pin of extra) {
      if (!Number.isInteger(pin.tier) || !pin.window?.from || !pin.window?.to) throw new Error(`pin ${pin.ref} (${pin.from_file}): a pin on an adapter outside the ladder must state its tier and window`);
      const found = (await resolvePin(pin, { tier: pin.tier, window: pin.window }, { http, echoPick })).candidates;
      // Before the first ladder candidate of a later tier; the ladder's own order is never changed.
      const at = candidates.findIndex((c) => c.tier > pin.tier);
      candidates.splice(at < 0 ? candidates.length : at, 0, ...found);
    }
    const seen = new Set();
    const excludes = (pins[req.id] ?? []).filter((p) => p.exclude);
    const unique = candidates.filter((c) => {
      const k = `${c.adapter}|${c.ref}`;
      if (seen.has(k)) return false;
      seen.add(k);
      const ex = excludes.find((p) => (p.exclude === "*" ? !c.pinned && (p.tier ?? c.tier) === c.tier : p.exclude === c.ref));
      if (ex) {
        notFetched.push({ tier: c.tier, host: c.adapter, reason: `excluded on review: ${clip(c.ref, 200)}: ${clip(ex.why ?? "no reason given", 300)}` });
        return false;
      }
      return true;
    });
    requests.push({
      id: req.id,
      kind: req.kind,
      for: req.for,
      title: clip(req.purpose ?? req.id, 400),
      fallback: { tier: fallbackTier(req.fallback), text: clip(req.fallback ?? "none stated", 1000) },
      candidates: unique,
      not_fetched: notFetched,
    });
    log(`${req.id}: ${unique.length} candidate(s), ${notFetched.length} step(s) not fetched`);
  }
  // The episode-wide dignity list: every exclude pin marked dignity, by normalised title and sha (S4 review).
  const dignity = Object.values(pins)
    .flat()
    .filter((p) => p?.dignity === true && typeof p.exclude === "string" && p.exclude !== "*")
    .map((p) => ({ ref: clip(p.exclude, 400), title_key: titleKey(p.exclude), ...(p.sha1 ? { sha1: String(p.sha1) } : {}), ...(p.sha256 ? { sha256: String(p.sha256) } : {}), why: clip(p.why ?? "dignity", 600) }))
    // A pin's excluded span (rights fix round 4): those seconds of that file never air, for any request, by title or sha.
    .concat(Object.values(pins).flat().filter((p) => p?.shows_bodies === true && p.bodies_excluded && typeof p.ref === "string" && !p.exclude)
      .map((p) => {
        const b = p.bodies_excluded;
        const f = p.fit ?? {};
        if (!(Number.isFinite(b?.from_s) && Number.isFinite(b?.to_s) && b.to_s > b.from_s && Number.isFinite(f.in_s) && Number.isFinite(f.out_s) && (f.out_s <= b.from_s || f.in_s >= b.to_s))) throw new Error(`pin ${p.ref}: its fit must name an in_s..out_s clear of the excluded ${b?.from_s}..${b?.to_s} s`);
        return p;
      })
      .map((p) => ({ ref: clip(p.ref, 400), title_key: titleKey(p.ref), ...(p.sha1 ? { sha1: String(p.sha1) } : {}), ...(p.sha256 ? { sha256: String(p.sha256) } : {}), span: { from_s: p.bodies_excluded.from_s, to_s: p.bodies_excluded.to_s }, why: clip(p.bodies_excluded.note, 600) })));
  return { schema: REQUESTS_SCHEMA_ID, issue: rundown.issue, source: "rundown.json asset_requests, resolved by node scripts/rights.mjs resolve", ...(editionCutoff ? { edition_cutoff: editionCutoff } : {}), ...(dignity.length ? { dignity } : {}), requests };
}

export const CANDIDATES_SCHEMA_ID = "omnibus.asset-candidates/1";

/**
 * Merges the sourcing passes' candidate-pin files (episodes/<issue>/candidates/<source>.json,
 * schema omnibus.asset-candidates/1) into the episode's pins, after the hand pins, in file-name
 * order. Each file names its issue and source, and every pin it adds must state a fit (beat and
 * why) and name a request the rundown has. Pure: returns { pins, problems }.
 */
export function mergeCandidatePins(pins, files, { issue, requestIds }) {
  const out = Object.fromEntries(Object.entries(pins ?? {}).map(([k, v]) => [k, [...v]]));
  const problems = [];
  for (const { name, doc } of [...files].sort((a, b) => a.name.localeCompare(b.name))) {
    if (doc?.schema !== CANDIDATES_SCHEMA_ID) problems.push(`${name}: schema must be ${CANDIDATES_SCHEMA_ID}`);
    if (doc?.issue !== issue) problems.push(`${name}: issue ${doc?.issue} is not ${issue}`);
    if (!String(doc?.source ?? "").trim()) problems.push(`${name}: names no source`);
    for (const [id, list] of Object.entries(doc?.pins ?? {})) {
      if (!requestIds.has(id)) {
        problems.push(`${name}: ${clip(id, 80)} is not a request in the rundown`);
        continue;
      }
      for (const p of list) {
        if (!p.exclude && (!String(p.fit?.beat ?? "").trim() || !String(p.fit?.why ?? "").trim())) problems.push(`${name}: ${id} ${clip(p.ref, 120)} states no fit (beat and why)`);
        (out[id] ??= []).push({ ...p, from_file: name });
      }
    }
  }
  return { pins: out, problems };
}

/** Every pinned address must be one the fetcher may reach (a pins file cannot widen the allowlist). */
export function pinProblems(pins) {
  const out = [];
  for (const [id, list] of Object.entries(pins ?? {})) {
    for (const p of list) {
      // An own page is reached only on void news's own hosts, never through the fetcher's allowlist.
      if (p.adapter === "voidnews") {
        for (const u of [p.ref, p.deployment?.url]) if (!isOwnUrl(u)) out.push(`${id}: ${u} is not one of void news's own hosts`);
        continue;
      }
      for (const u of [p.ref, p.media, p.feed, p.url].filter((x) => typeof x === "string" && /^https?:/.test(x))) {
        const r = hostRefusal(u);
        if (r) out.push(`${id}: ${r}`);
      }
    }
  }
  return out;
}
