import { hasKeys, integer } from "./contract-values";
import type { SourceFilters, SourceHistory, SourceKind, SourcePage, SourceRecord } from "./cke-contract";
export const sourceId = (v: unknown): v is string => typeof v === "string" && v.length >= 3 && v.length <= 80 && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(v);
const plain = (v: unknown, max: number): v is string => typeof v === "string" && v.length > 0 && v.trim() === v && Array.from(v).length <= max && !/[\p{C}<>]/u.test(v);
const hash = (v: unknown): v is string => typeof v === "string" && /^[0-9a-f]{64}$/.test(v);
export const sourceKind = (v: unknown): v is SourceKind => v === "INFORMATOR" || v === "ARKUSZ" || v === "ZASADY";
export function officialSourceUrl(v: unknown): v is string {
  if (typeof v !== "string" || v.length > 600 || !/^https:\/\/[A-Za-z0-9./_%?=&,+-]+$/.test(v)) return false;
  try {
    let decoded = v;
    for (let i = 0; i < 4; i++) {
      const next = decodeURIComponent(decoded);
      if (next === decoded) break;
      decoded = next;
    }
    if (decoded.includes("%") || decoded.includes("..") || /[\p{C}<>\\]/u.test(decoded)) return false;
    const url = new URL(v), host = v.split("/")[2];
    const oke = ["oke.wroc.pl", "oke.lomza.pl", "oke.waw.pl", "oke.poznan.pl", "oke.jaworzno.pl"];
    return ((host === "cke.gov.pl" || host === "www.cke.gov.pl") && url.pathname.startsWith("/images/")) ||
      (host === "bip.cke.gov.pl" && (url.pathname.startsWith("/artykul/") || url.pathname.startsWith("/attachments/download/"))) ||
      (host === "egzaminy.gov.pl" && url.pathname.startsWith("/cke/")) ||
      oke.some(domain => host === domain || host === "www." + domain);
  } catch { return false; }
}

function observedDate(v: unknown): v is string {
  if (typeof v !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(v) || v < "2023-01-01") return false;
  const date = new Date(v + "T00:00:00Z");
  return Number.isFinite(date.getTime()) && date.toISOString().slice(0, 10) === v &&
    v <= new Date().toLocaleDateString("sv-SE", { timeZone: "Europe/Warsaw" });
}
export function isSource(v: unknown): v is SourceRecord {
  return hasKeys(v, ["id", "revision", "title", "description", "kind", "formula", "level", "year", "tags",
    "source_url", "landing_url", "retrieved_on", "sha256", "size_bytes"]) &&
    sourceId(v.id) && integer(v.revision, 1, 100) && plain(v.title, 180) && plain(v.description, 500) &&
    sourceKind(v.kind) && typeof v.formula === "string" && ["2002", "2015", "2023"].includes(v.formula) && v.level === "BASIC" && integer(v.year, 2002, 2100) &&
    Array.isArray(v.tags) && v.tags.length >= 1 && v.tags.length <= 10 && v.tags.every((t) => plain(t, 50)) &&
    new Set(v.tags).size === v.tags.length && officialSourceUrl(v.source_url) && officialSourceUrl(v.landing_url) &&
    observedDate(v.retrieved_on) && hash(v.sha256) && integer(v.size_bytes, 10, 20000000);
}
export function parseSourceFilters(params: URLSearchParams): SourceFilters | null {
  if ([...params.keys()].some((key) => !["q", "kind", "year", "offset"].includes(key) || params.getAll(key).length !== 1)) return null;
  const q = (params.get("q") ?? "").trim(), kind = params.get("kind"), year = params.get("year"), offset = params.get("offset") ?? "0";
  if (Array.from(q).length > 80 || /[\p{C}<>]/u.test(q) || (kind !== null && !sourceKind(kind)) ||
    (year !== null && (!/^\d{4}$/.test(year) || !integer(Number(year), 2002, 2100))) ||
    !/^(0|[1-9][0-9]{0,3})$/.test(offset) || Number(offset) > 1000) return null;
  return { q, kind, year: year === null ? null : Number(year), offset: Number(offset) };
}
export function sourceQuery(f: SourceFilters): string {
  const p = new URLSearchParams({ q: f.q, offset: String(f.offset) });
  if (f.kind !== null) p.set("kind", f.kind);
  if (f.year !== null) p.set("year", String(f.year));
  return "?" + p.toString();
}
export function isSourcePage(v: unknown): v is SourcePage {
  if (!hasKeys(v, ["schema_version", "catalog_sha256", "items", "total", "offset", "limit", "q", "kind", "year"]) ||
    v.schema_version !== "cke-source-page-v1" || !hash(v.catalog_sha256) || !integer(v.total, 0, 1000) ||
    !integer(v.offset, 0, 1000) || v.limit !== 10 || typeof v.q !== "string" || v.q.trim() !== v.q ||
    Array.from(v.q).length > 80 || /[\p{C}<>]/u.test(v.q) || (v.kind !== null && !sourceKind(v.kind)) ||
    (v.year !== null && !integer(v.year, 2002, 2100)) || !Array.isArray(v.items) ||
    v.items.length !== Math.min(10, Math.max(0, v.total - v.offset)) || !v.items.every(isSource)) return false;
  return new Set(v.items.map((row) => row.id)).size === v.items.length &&
    v.items.every((row) => (v.kind === null || row.kind === v.kind) && (v.year === null || row.year === v.year));
}
export function isSourceHistory(v: unknown): v is SourceHistory {
  if (!hasKeys(v, ["schema_version", "catalog_sha256", "source_id", "versions"]) ||
    v.schema_version !== "cke-source-history-v1" || !hash(v.catalog_sha256) || !sourceId(v.source_id) ||
    !Array.isArray(v.versions) || v.versions.length < 1 || v.versions.length > 100 || !v.versions.every(isSource)) return false;
  const first = v.versions[0];
  return v.versions.every((row, index, all) => row.id === v.source_id && row.revision === all.length - index &&
    row.kind === first.kind && row.formula === first.formula && row.level === first.level && row.year === first.year &&
    (index === 0 || row.retrieved_on <= all[index - 1].retrieved_on));
}
export function pageMatches(v: SourcePage, f: SourceFilters) {
  return v.q === f.q && v.kind === f.kind && v.year === f.year && v.offset === f.offset;
}
