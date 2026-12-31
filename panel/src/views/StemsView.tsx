import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type AssetRecord } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobSubmission } from "../hooks/useJobSubmission";

export function StemsView({ sourceId }: { sourceId: string | null }) {
  const { data: jobId, isError: failed, isPending: submitting, mutate } = useJobSubmission();

  const queryClient = useQueryClient();

  const { data: source } = useQuery({
    queryKey: ["source", sourceId],
    queryFn: () => api.getSource(sourceId!),
    enabled: !!sourceId,
    refetchInterval: 3000,
  });

  const stems = source?.assets.filter((a: AssetRecord) => a.kind === "stem") ?? [];

  const doSeparate = () => {
    if (!sourceId) return;
    if (submitting) return;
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
      <button data-testid="stems-view-do-separate" className="btn" disabled={submitting} onClick={doSeparate}>
        Separate into stems
      </button>

      {failed && <p role="alert">Job submission unconfirmed. Check the job list before retrying.</p>}
      <JobStatus jobId={jobId} />

      {stems.length > 0 && (
        <ul className="asset-list">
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
