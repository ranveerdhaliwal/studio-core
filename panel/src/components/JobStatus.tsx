import type { JobRecord } from "../api/client";

const STATUS_COLORS: Record<string, string> = {
  pending: "#888",
  running: "#4fc3f7",
  completed: "#66bb6a",
  failed: "#ef5350",
};

export function JobStatus({ job }: { job: JobRecord | undefined | null }) {
  if (!job) return null;

  const color = STATUS_COLORS[job.status] ?? "#888";

  return (
    <div className="job-status" style={{ borderLeft: `3px solid ${color}` }}>
      <span className="job-badge" style={{ color }}>
        {job.status}
      </span>
      {job.error && <p className="job-error">{job.error}</p>}
      {job.result && (
        <pre className="job-result">{JSON.stringify(job.result, null, 2)}</pre>
      )}
    </div>
  );
}
