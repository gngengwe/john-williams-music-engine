import type { PayloadT } from "./types";
import { ApiError } from "./apiError";
import { staticApi } from "./staticApi";

export { ApiError };

async function call<T = PayloadT>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = body?.detail ?? {};
    throw new ApiError(res.status, d.field ?? "", d.message ?? res.statusText);
  }
  return body as T;
}

export const DEFAULT_PROJECT = "synthetic-demo-01";
const P = (id: string) => `/api/projects/${encodeURIComponent(id)}`;

export interface CatalogTarget {
  id: string; title: string; status: string; projects: { project_id: string; title: string; publishable: boolean }[];
  priority?: number; work?: string; year?: number; purpose?: string; questions?: string[]; supply?: string;
  composer?: string; controls_for?: string; corpus_path?: string;
}
export interface CatalogT { note: string; williams: CatalogTarget[]; comparison: CatalogTarget[] }
export interface ProfileRow { project_id: string; title: string; attribution: string; catalog_id: string; publishable: boolean;
  metrics: Record<string, any> }
export interface ProfilesT { definitions: Record<string, string>; caveat: string; rows: ProfileRow[] }

export interface PartInfo { index: number; name: string; note_count: number; measures: number; voices: string[]; has_chord_symbols: boolean }

const engineApi = {
  isStatic: false,
  list: () => call<{ project_id: string; title: string; revision: number; publishable?: boolean; catalog_id?: string }[]>("/api/projects"),
  load: (pid: string) => call(P(pid)),
  edits: (pid: string, base_revision: number, version_id: string, ops: Record<string, unknown>[]) =>
    call(`${P(pid)}/edits`, { method: "POST", body: JSON.stringify({ base_revision, version_id, ops }) }),
  replaceHarmony: (pid: string, base_revision: number, source_version_id: string, span_q: { start: string; end: string }, symbol: string) =>
    call(`${P(pid)}/variations`, {
      method: "POST",
      body: JSON.stringify({ base_revision, source_version_id, operation: "replace_harmony", span_q, replacement: { symbol } }),
    }),
  revert: (pid: string, base_revision: number, to_revision: number) =>
    call(`${P(pid)}/revert`, { method: "POST", body: JSON.stringify({ base_revision, to_revision }) }),
  reset: (pid: string, base_revision: number) =>
    call(`${P(pid)}/reset`, { method: "POST", body: JSON.stringify({ base_revision }) }),
  exportUrl: (pid: string) => `${P(pid)}/export`,
  exportXmlUrl: (pid: string, version: string) => `${P(pid)}/export.musicxml?version=${encodeURIComponent(version)}`,
  inspectImport: (filename: string, data_base64: string) =>
    call<{ title: string; parts: PartInfo[] }>("/api/import", { method: "POST", body: JSON.stringify({ filename, data_base64 }) }),
  doImport: (filename: string, data_base64: string, part_index: number, title: string, composer_attribution: string,
    extra: { measure_from?: number; measure_to?: number; catalog_id?: string; redistribution?: string } = {}) =>
    call("/api/import", { method: "POST", body: JSON.stringify({ filename, data_base64, part_index, title, composer_attribution, ...extra }) }),
  catalog: () => call<CatalogT>("/api/catalog"),
  buildTarget: (id: string) => call(`/api/catalog/${encodeURIComponent(id)}/build`, { method: "POST", body: "{}" }),
  profiles: () => call<ProfilesT>("/api/profiles"),
};

/** `npm run build:static` sets VITE_STATIC=1: precomputed engine output + browser storage. */
export const api: typeof engineApi = import.meta.env.VITE_STATIC === "1" ? (staticApi as unknown as typeof engineApi) : engineApi;
