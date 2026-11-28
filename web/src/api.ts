import type { PayloadT } from "./types";
import { ApiError } from "./apiError";
import { staticApi } from "./staticApi";

export { ApiError };

async function call(path: string, init?: RequestInit): Promise<PayloadT> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const d = body?.detail ?? {};
    throw new ApiError(res.status, d.field ?? "", d.message ?? res.statusText);
  }
  return body as PayloadT;
}

export const PROJECT_ID = "synthetic-demo-01";

const engineApi = {
  isStatic: false,
  load: () => call(`/api/projects/${PROJECT_ID}`),
  edits: (base_revision: number, version_id: string, ops: Record<string, unknown>[]) =>
    call(`/api/projects/${PROJECT_ID}/edits`, { method: "POST", body: JSON.stringify({ base_revision, version_id, ops }) }),
  replaceHarmony: (base_revision: number, source_version_id: string, span_q: { start: string; end: string }, symbol: string) =>
    call(`/api/projects/${PROJECT_ID}/variations`, {
      method: "POST",
      body: JSON.stringify({ base_revision, source_version_id, operation: "replace_harmony", span_q, replacement: { symbol } }),
    }),
  revert: (base_revision: number, to_revision: number) =>
    call(`/api/projects/${PROJECT_ID}/revert`, { method: "POST", body: JSON.stringify({ base_revision, to_revision }) }),
  reset: (base_revision: number) =>
    call(`/api/projects/${PROJECT_ID}/reset`, { method: "POST", body: JSON.stringify({ base_revision }) }),
  exportUrl: () => `/api/projects/${PROJECT_ID}/export`,
};

/** `npm run build:static` sets VITE_STATIC=1: precomputed engine output + browser storage. */
export const api = import.meta.env.VITE_STATIC === "1" ? staticApi : engineApi;
