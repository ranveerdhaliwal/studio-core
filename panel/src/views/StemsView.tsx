import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type AssetRecord } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobSubmission } from "../hooks/useJobSubmission";

export function StemsView({ sourceId }: { sourceId: string | null }) {
  const [jobSource, setJobSource] = useState<string | null>(null);
  const submission = useJobSubmission();
  const { isError: failed, busy: submitting, mutate } = submission;

  const queryClient = useQueryClient();

  const {
    data: source,
    isError,
    refetch,
    isFetching,
  } = useQuery({
    queryKey: ["source", sourceId],
    queryFn: () => api.getSource(sourceId!),
    enabled: !!sourceId,
    retry: false,
    refetchInterval: 3000,
  });

  const stems = source?.assets.filter((a: AssetRecord) => a.kind === "stem") ?? [];

  const doSeparate = () => {
    if (!sourceId || !source || isError) return;
    if (submitting) return;
    setJobSource(sourceId);
    mutate(() => api.separate(sourceId), {
      onSuccess: () => queryClient.invalidateQueries({ queryKey: ["source", sourceId] }),
    });
  };

  if (!sourceId) {
    return (
      <section data-testid="stems-view">
        <h2>Stems</h2>
        <p className="muted">Select a source from the Upload tab first.</p>
      </section>
    );
  }

  return (
    <section data-testid="stems-view">
      <h2>Stems — {sourceId}</h2>
      {isError ? (
        <p data-testid="source-detail-error" role="alert">
          Source unavailable.{" "}
          <button
            className="btn"
            disabled={isFetching}
            data-testid="source-detail-retry"
            onClick={() => void refetch()}
          >
            Retry
          </button>
        </p>
      ) : (
        !source && (
          <p data-testid="source-detail-loading" role="status">
            Loading source…
          </p>
        )
      )}
      <button
        data-testid="stems-view-do-separate"
        className="btn"
        disabled={!source || isError || submitting}
        onClick={doSeparate}
      >
        Separate into stems
      </button>

      {submitting && jobSource !== sourceId && (
        <p data-testid="separation-owner" role="status">
          Separation in progress for {jobSource}
        </p>
      )}
      {failed && jobSource === sourceId && (
        <p role="alert" data-testid="stems-submission-error">
          Job submission unconfirmed. Check{" "}
          <a href="/api/jobs" target="_blank" rel="noreferrer" data-testid="stems-jobs">
            recent jobs
          </a>{" "}
          before retrying.
        </p>
      )}
      {(submitting || jobSource === sourceId) && <JobStatus submission={submission} />}

      {!isError && stems.length > 0 && (
        <ul data-testid="stem-assets" className="asset-list">
          {stems.map((s: AssetRecord, i: number) => (
            <li key={i} className="asset-card">
              <span className="asset-kind">{String(s.meta.stem ?? "stem")}</span>
              <code className="asset-path">{s.path}</code>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
