const API = "/api";

async function request<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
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

// ---- Endpoints ----

export const api = {
  health: () => request<HealthResponse>("/health"),

  listSources: () => request<SourceInfo[]>("/sources"),

  getSource: (id: string) => request<SourceInfo>(`/sources/${id}`),

  ingest: async (file: File, force = false) => {
    const form = new FormData();
    form.append("file", file);
    const result = await request<{ job_id: string; source_id: string }>(
      `/ingest?force=${force}`,
      { method: "POST", body: form },
    );
    if (!result || typeof result.job_id !== "string" || !result.job_id.trim() ||
        typeof result.source_id !== "string" || !result.source_id.trim()) {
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

  getJob: (id: string) => request<JobRecord>(`/jobs/${encodeURIComponent(id)}`),

  listJobs: () => request<JobRecord[]>("/jobs"),
};
