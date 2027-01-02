import { useQuery } from "@tanstack/react-query";
import { api, type JobRecord, type JobReceipt } from "../api/client";

/**
 * Poll a background job until it reaches a terminal state.
 * Returns the latest JobRecord (or null before first fetch).
 */
export function useJobPoller(receipt: JobReceipt | null) {
  return useQuery<JobRecord>({
    queryKey: ["job", receipt],
    queryFn: async ({ signal }) => {
      if (!receipt) throw new Error("Missing job");
      return api.getJob(receipt.job_id, receipt, signal);
    },
    retry: 2,
    refetchOnWindowFocus: false,
    enabled: !!receipt,
    refetchInterval: (query) => {
      if (query.state.status === "error") return false;
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 1500;
    },
  });
}
