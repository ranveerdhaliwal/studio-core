import { useQuery } from "@tanstack/react-query";
import { api, type JobRecord } from "../api/client";

/**
 * Poll a background job until it reaches a terminal state.
 * Returns the latest JobRecord (or null before first fetch).
 */
export function useJobPoller(jobId: string | null) {
  return useQuery<JobRecord>({
    queryKey: ["job", jobId],
    queryFn: () => api.getJob(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 1500;
    },
  });
}
