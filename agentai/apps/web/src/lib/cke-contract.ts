export type SourceKind = "INFORMATOR" | "ARKUSZ" | "ZASADY";
export type SourceRecord = {
  id: string; revision: number; title: string; description: string; kind: SourceKind;
  formula: "2002" | "2015" | "2023"; level: "BASIC"; year: number; tags: string[];
  source_url: string; landing_url: string; retrieved_on: string; sha256: string; size_bytes: number;
};
export type SourceFilters = { q: string; kind: SourceKind | null; year: number | null; offset: number };
export type SourcePage = SourceFilters & {
  schema_version: "cke-source-page-v1"; catalog_sha256: string;
  items: SourceRecord[]; total: number; limit: 10;
};
export type SourceHistory = {
  schema_version: "cke-source-history-v1"; catalog_sha256: string; source_id: string; versions: SourceRecord[];
};
export const kindLabels: Record<SourceKind, string> = {
  INFORMATOR: "Informator", ARKUSZ: "Arkusz", ZASADY: "Zasady oceniania",
};
