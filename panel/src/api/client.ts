const API = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const timeout = AbortSignal.timeout(init?.method === "POST" ? 300_000 : 15_000);
  const res = await fetch(`${API}${path}`, {
    ...init,
    signal: init?.signal ? AbortSignal.any([init.signal, timeout]) : timeout,
    headers: {
      ...(init?.headers ?? {}),
      ...(!init?.body || init.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
    },
  });
  if (!res.ok) {
    await res.body?.cancel().catch(() => {});
    if (path.startsWith("/ingest?") && res.status === 422) {
      throw new InvalidUpload(
        "Choose a readable recording with an audio track and a short filename.",
      );
    }
    throw new Error(`API ${res.status}`);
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
  return (
    typeof value === "string" &&
    !!value &&
    value === value.trim() &&
    value !== "." &&
    value !== ".."
  );
}

function asset(value: unknown): value is AssetRecord {
  return (
    object(value) &&
    identifier(value.kind) &&
    identifier(value.path) &&
    identifier(value.created_at) &&
    object(value.meta) &&
    (value.meta.stem == null || typeof value.meta.stem === "string")
  );
}

function sourceInfo(value: unknown, expected?: string): SourceInfo {
  if (
    !object(value) ||
    !identifier(value.source_id) ||
    (expected !== undefined && value.source_id !== expected) ||
    (value.original_path !== null && typeof value.original_path !== "string") ||
    !Array.isArray(value.assets) ||
    value.asset_count !== value.assets.length ||
    !value.assets.every(asset)
  ) {
    throw new Error("Unexpected source response");
  }
  return {
    source_id: value.source_id,
    original_path: value.original_path,
    assets: value.assets,
    asset_count: value.assets.length,
  };
}

export interface JobReceipt {
  job_id: string;
  command: "ingest" | "separate" | "transcribe" | "generate" | "timbre";
  source_id?: string;
}

async function submitJob(
  command: Exclude<JobReceipt["command"], "ingest">,
  args: { source_id?: string; [key: string]: unknown },
): Promise<JobReceipt> {
  const result = await request<unknown>("/" + command, {
    method: "POST",
    body: JSON.stringify(args),
  });
  if (!object(result) || !identifier(result.job_id)) throw new Error("Missing job receipt");
  return { job_id: result.job_id, command, source_id: args.source_id };
}

export class InvalidUpload extends Error {}

// ---- Endpoints ----

export const api = {
  health: async () => {
    const health = await request<HealthResponse>("/health");
    if (health?.status !== "ok" || !identifier(health.version) || !identifier(health.shared_root))
      throw new Error("Unexpected health response");
    return health;
  },

  listSources: async () => {
    const sources = await request<unknown>("/sources");
    if (!Array.isArray(sources)) throw new Error("Unexpected source list");
    const rows = sources.map((s) => sourceInfo(s));
    if (new Set(rows.map((row) => row.source_id)).size !== rows.length)
      throw new Error("Duplicate source ID");
    return rows;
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
    return { job_id: result.job_id, source_id: result.source_id, command: "ingest" as const };
  },

  separate: (source_id: string, force = false) => submitJob("separate", { source_id, force }),

  transcribe: (source_id: string, stem?: string) => submitJob("transcribe", { source_id, stem }),

  analyze: (source_id: string, stem?: string) =>
    request<AnalysisResult>(
      `/analyze?source_id=${encodeURIComponent(source_id)}${stem ? `&stem=${encodeURIComponent(stem)}` : ""}`,
      {
        method: "POST",
      },
    ),

  pattern: (spec: PatternSpec) =>
    request<{ path: string }>("/pattern", {
      method: "POST",
      body: JSON.stringify(spec),
    }),

  generate: (prompt: string, duration = 8, seed?: number) =>
    submitJob("generate", { prompt, duration, seed }),

  timbre: (input_path: string, model_name: string) =>
    submitJob("timbre", { input_path, model_name }),

  getJob: async (id: string, expected?: JobReceipt, signal?: AbortSignal) => {
    const job = await request<JobRecord>(`/jobs/${encodeURIComponent(id)}`, { signal });
    if (
      !job ||
      job.job_id !== id ||
      !["pending", "running", "completed", "failed"].includes(job.status) ||
      (job.error != null && typeof job.error !== "string") ||
      (job.result != null && !object(job.result))
    ) {
      throw new Error("Unexpected job response");
    }
    if (expected) {
      const source = expected.source_id;
      if (
        job.command !== expected.command ||
        (source && job.args?.source_id != null && job.args.source_id !== source) ||
        (job.status === "completed" &&
          (source ? job.result?.source_id !== source : !identifier(job.result?.path)))
      )
        throw new Error("Job does not match receipt");
    }
    return job;
  },

  listJobs: () => request<JobRecord[]>("/jobs"),
};
