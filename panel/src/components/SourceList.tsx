import { useQuery } from "@tanstack/react-query";
import { api, type SourceInfo } from "../api/client";

export function SourceList({ onSelect }: { onSelect: (id: string) => void }) {
  const {
    data: sources,
    isLoading,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["sources"],
    queryFn: api.listSources,
    refetchInterval: 5000,
    retry: false,
  });

  if (isLoading)
    return (
      <p data-testid="source-list" className="muted">
        Loading sources…
      </p>
    );
  if (isError)
    return (
      <p data-testid="source-list" role="alert">
        Sources unavailable.{" "}
        <button className="btn" data-testid="source-list-retry" onClick={() => void refetch()}>
          Retry
        </button>
      </p>
    );
  if (!sources?.length)
    return (
      <p data-testid="source-list" className="muted">
        No sources yet. Upload one above.
      </p>
    );

  return (
    <ul data-testid="source-list" className="source-list">
      {sources.map((s: SourceInfo) => (
        <li key={s.source_id}>
          <button
            data-testid="source-list-on-select"
            className="source-btn"
            onClick={() => onSelect(s.source_id)}
          >
            <strong>{s.source_id}</strong>
            <span className="muted"> — {s.asset_count} assets</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
