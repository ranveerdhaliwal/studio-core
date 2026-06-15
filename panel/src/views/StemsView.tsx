import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, type AssetRecord } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobPoller } from "../hooks/useJobPoller";

export function StemsView({ sourceId }: { sourceId: string | null }) {
  const [jobId, setJobId] = useState<string | null>(null);
  const queryClient = useQueryClient();
  const { data: job } = useJobPoller(jobId);

  const { data: source } = useQuery({
    queryKey: ["source", sourceId],
    queryFn: () => api.getSource(sourceId!),
    enabled: !!sourceId,
    refetchInterval: 3000,
  });

  const stems = source?.assets.filter((a: AssetRecord) => a.kind === "stem") ?? [];

  const doSeparate = async () => {
    if (!sourceId) return;
    const res = await api.separate(sourceId);
    setJobId(res.job_id);
    queryClient.invalidateQueries({ queryKey: ["source", sourceId] });
  };

  if (!sourceId) {
    return (
      <section>
        <h2>Stems</h2>
        <p className="muted">Select a source from the Upload tab first.</p>
      </section>
    );
  }

  return (
    <section>
      <h2>Stems — {sourceId}</h2>
      <button className="btn" onClick={doSeparate}>
        Separate into stems
      </button>

      <JobStatus job={job} />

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
