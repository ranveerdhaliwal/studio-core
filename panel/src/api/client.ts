const API = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    ...init,
    headers: {
      ...(init?.headers ?? {}),
      ...(!init?.body || init.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText);
    if (path.startsWith("/ingest?") && res.status === 422) {
      throw new InvalidUpload(
        "Choose a readable recording with an audio track and a short filename.",
      );
    }
    throw new Error(`API ${res.status}: ${text}`);
  }
  return res.json();
}

// ---- Types ----

export interface HealthResponse {
  status: string;
  version: string;
  shared_root: string;
}

export interface AssetRecord {
  kind: string;
  path: string;
  created_at: string;
  meta: Record<string, unknown>;
}

export interface SourceInfo {
  source_id: string;
  original_path: string | null;
  asset_count: number;
  assets: AssetRecord[];
}

export interface JobRecord {
  job_id: string;
  status: "pending" | "running" | "completed" | "failed";
  command: string;
  args: Record<string, unknown>;
  result: Record<string, unknown> | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface AnalysisResult {
  source_id: string;
  bpm: number;
  beat_times: number[];
  duration_seconds: number;
}

export interface PatternTrack {
  instrument: string;
  steps?: number[];
  subdivision?: string;
  note?: string;
  velocity?: number;
}

export interface PatternSpec {
  bpm: number;
  bars: number;
  beats_per_bar: number;
  steps_per_beat: number;
  tracks: PatternTrack[];
}

function object(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function identifier(value: unknown): value is string {
  return typeof value === "string" && !!value.trim() && value !== "." && value !== "..";
}

function sourceInfo(value: unknown, expected?: string): SourceInfo {
  if (
    !object(value) ||
    !identifier(value.source_id) ||
    (expected !== undefined && value.source_id !== expected) ||
    !Array.isArray(value.assets) ||
    value.asset_count !== value.assets.length ||
    !value.assets.every(
      (a) => object(a) && identifier(a.kind) && identifier(a.path) && object(a.meta),
    )
  ) {
    throw new Error("Unexpected source response");
  }
  return value as unknown as SourceInfo;
}

export class InvalidUpload extends Error {}

// ---- Endpoints ----

export const api = {
  health: () => request<HealthResponse>("/health"),

  listSources: async () => {
    const sources = await request<unknown>("/sources");
    if (!Array.isArray(sources)) throw new Error("Unexpected source list");
    return sources.map((s) => sourceInfo(s));
  },

  getSource: async (id: string) =>
    sourceInfo(await request<unknown>(`/sources/${encodeURIComponent(id)}`), id),

  ingest: async (file: File, force = false) => {
    if (!file.size) throw new InvalidUpload("The file is empty. Choose another recording.");
    const form = new FormData();
    form.append("file", file);
    const result = await request<{ job_id: string; source_id: string }>(`/ingest?force=${force}`, {
      method: "POST",
      body: form,
    });
    if (!result || !identifier(result.job_id) || !identifier(result.source_id)) {
      throw new Error("Missing upload receipt");
    }
    return result;
  },

  separate: (source_id: string, force = false) =>
    request<{ job_id: string }>("/separate", {
      method: "POST",
      body: JSON.stringify({ source_id, force }),
    }),

  transcribe: (source_id: string, stem?: string) =>
    request<{ job_id: string }>("/transcribe", {
      method: "POST",
      body: JSON.stringify({ source_id, stem }),
    }),

  analyze: (source_id: string, stem?: string) =>
    request<AnalysisResult>(`/analyze?source_id=${source_id}${stem ? `&stem=${stem}` : ""}`, {
      method: "POST",
    }),

  pattern: (spec: PatternSpec) =>
    request<{ path: string }>("/pattern", {
      method: "POST",
      body: JSON.stringify(spec),
    }),

  generate: (prompt: string, duration = 8, seed?: number) =>
    request<{ job_id: string }>("/generate", {
      method: "POST",
      body: JSON.stringify({ prompt, duration, seed }),
    }),

  timbre: (input_path: string, model_name: string) =>
    request<{ job_id: string }>("/timbre", {
      method: "POST",
      body: JSON.stringify({ input_path, model_name }),
    }),

  getJob: async (id: string) => {
    const job = await request<JobRecord>(`/jobs/${encodeURIComponent(id)}`);
    if (
      !job ||
      job.job_id !== id ||
      !["pending", "running", "completed", "failed"].includes(job.status) ||
      (job.error != null && typeof job.error !== "string") ||
      (job.result != null && !object(job.result))
    ) {
      throw new Error("Unexpected job response");
    }
    return job;
  },

  listJobs: () => request<JobRecord[]>("/jobs"),
};
