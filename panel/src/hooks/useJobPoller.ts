import { useQuery } from "@tanstack/react-query";
import { api, type JobRecord } from "../api/client";

/**
 * Poll a background job until it reaches a terminal state.
 * Returns the latest JobRecord (or null before first fetch).
 */
export function useJobPoller(jobId: string | null) {
  return useQuery<JobRecord>({
    queryKey: ["job", jobId],
    queryFn: async () => {
      if (!jobId) throw new Error("Missing job");
      const job = await api.getJob(jobId);
      if (job.job_id !== jobId || !["pending", "running", "completed", "failed"].includes(job.status)) {
        throw new Error("Unexpected job response");
      }
      return job;
    },
    retry: 2,
    enabled: !!jobId,
    refetchInterval: (query) => {
      if (query.state.status === "error") return false;
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 1500;
    },
  });
}
