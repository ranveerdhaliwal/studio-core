import type { useJobSubmission } from "../hooks/useJobSubmission";

const STATUS_COLORS = {
  pending: "#888",
  running: "#4fc3f7",
  completed: "#66bb6a",
  failed: "#ef5350",
};

export function JobStatus({ submission }: { submission: ReturnType<typeof useJobSubmission> }) {
  const { data: job, isError, refetch, isFetching } = submission.poll;
  const checkingAgain = isFetching && !job && submission.poll.errorUpdateCount > 0;
  if (submission.isPending || (submission.data && !job && !isError && !checkingAgain)) {
    return (
      <p role="status" data-testid="job-pending">
        {submission.isPending ? "Submitting…" : "Job accepted. Checking status…"}
      </p>
    );
  }
  if (isError || checkingAgain) {
    return (
      <div role="alert" data-testid="job-error">
        Job status unavailable. Stopping checks will not cancel the job.
        <div className="job-actions">
          <button
            className="btn"
            data-testid="retry-status"
            disabled={isFetching}
            onClick={() => void refetch()}
          >
            Check again
          </button>
          <button className="btn" data-testid="stop-status" onClick={submission.reset}>
            Stop tracking
          </button>
        </div>
      </div>
    );
  }
  if (!job) return null;

  const color = STATUS_COLORS[job.status];
  return (
    <div
      role="status"
      data-testid="job-status"
      className="job-status"
      style={{ borderLeft: `3px solid ${color}` }}
    >
      <span className="job-badge" style={{ color }}>
        {job.status}
      </span>
      {job.error && (
        <p data-testid="job-failure" className="job-error">
          {job.error}
        </p>
      )}
      {job.result && (
        <pre data-testid="job-result" className="job-result">
          {JSON.stringify(job.result, null, 2)}
        </pre>
      )}
    </div>
  );
}

export function SubmissionError({ view }: { view: "generate" | "stems" | "timbre" }) {
  return (
    <p role="alert" data-testid={`${view}-submission-error`}>
      Job submission unconfirmed. Check{" "}
      <a href="/api/jobs" target="_blank" rel="noreferrer" data-testid={`${view}-jobs`}>
        recent jobs
      </a>{" "}
      before retrying.
    </p>
  );
}
