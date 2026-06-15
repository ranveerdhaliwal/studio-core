import { useQuery } from "@tanstack/react-query";
import { api, type SourceInfo } from "../api/client";

export function SourceList({
  onSelect,
}: {
  onSelect: (id: string) => void;
}) {
  const { data: sources, isLoading } = useQuery({
    queryKey: ["sources"],
    queryFn: api.listSources,
    refetchInterval: 5000,
  });

  if (isLoading) return <p className="muted">Loading sources…</p>;
  if (!sources?.length) return <p className="muted">No sources yet. Upload one above.</p>;

  return (
    <ul className="source-list">
      {sources.map((s: SourceInfo) => (
        <li key={s.source_id}>
          <button className="source-btn" onClick={() => onSelect(s.source_id)}>
            <strong>{s.source_id}</strong>
            <span className="muted"> — {s.asset_count} assets</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
