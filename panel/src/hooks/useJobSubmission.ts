import { useMutation } from "@tanstack/react-query";
import { useJobPoller } from "./useJobPoller";

export function useJobSubmission() {
  const mutation = useMutation({
    mutationFn: async (submit: () => Promise<{ job_id: string }>) => {
      const result = await submit();
      if (!result || typeof result.job_id !== "string" || !result.job_id.trim()) {
        throw new Error("Missing job receipt");
      }
      return result.job_id;
    },
    retry: false,
  });
  const poll = useJobPoller(mutation.data ?? null);
  const status = poll.data?.status;
  // Acceptance ends the POST, but does not mean the worker has finished.
  const busy =
    mutation.isPending ||
    (!!mutation.data && (poll.isError || (status !== "completed" && status !== "failed")));
  return { ...mutation, busy, poll };
}
