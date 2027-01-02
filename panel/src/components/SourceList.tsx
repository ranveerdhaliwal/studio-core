import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

export function SourceList({
  active,
  onSelect,
}: {
  active: boolean;
  onSelect: (id: string) => void;
}) {
  const {
    data: sources,
    isLoading,
    isFetching,
    isError,
    refetch,
  } = useQuery({
    queryKey: ["sources"],
    queryFn: api.listSources,
    enabled: active,
    refetchInterval: 5000,
    retry: false,
  });

  if (isLoading)
    return (
      <p data-testid="source-list" className="muted">
        Loading sources…
      </p>
    );
  return (
    <div data-testid="source-list">
      {isError && (
        <p data-testid="source-list-error" role="alert">
          {sources?.length ? "Refresh failed. Showing previous sources." : "Sources unavailable."}{" "}
          <button
            className="btn"
            data-testid="source-list-retry"
            disabled={isFetching}
            onClick={() => void refetch()}
          >
            Retry
          </button>
        </p>
      )}
      {sources?.length ? (
        <ul className="source-list">
          {sources.map((s) => (
            <li key={s.source_id}>
              <button
                data-testid="source-list-on-select"
                className="source-btn"
                disabled={isError}
                onClick={() => onSelect(s.source_id)}
              >
                <strong>{s.source_id}</strong>
                <span className="muted"> — {s.asset_count} assets</span>
              </button>
            </li>
          ))}
        </ul>
      ) : (
        !isError && (
          <p data-testid="source-list-empty" className="muted">
            No sources yet. Upload one above.
          </p>
        )
      )}
    </div>
  );
}
