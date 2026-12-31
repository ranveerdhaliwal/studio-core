import { useJobPoller } from "../hooks/useJobPoller";

const STATUS_COLORS: Record<string, string> = {
  pending: "#888",
  running: "#4fc3f7",
  completed: "#66bb6a",
  failed: "#ef5350",
};

export function JobStatus({ jobId }: { jobId?: string | null }) {
  const { data: job, isError, refetch } = useJobPoller(jobId ?? null);
  if (isError) {
    return (
      <p role="alert" data-testid="job-error">
        Job status unavailable.{" "}
        <button data-testid="retry-status" onClick={() => void refetch()}>Check again</button>
      </p>
    );
  }
  if (!job) return null;

  const color = STATUS_COLORS[job.status] ?? "#888";

  return (
    <div data-testid="job-status" className="job-status" style={{ borderLeft: `3px solid ${color}` }}>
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
