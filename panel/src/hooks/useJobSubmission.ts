import { useMutation } from "@tanstack/react-query";
import type { JobReceipt } from "../api/client";
import { useJobPoller } from "./useJobPoller";

export function useJobSubmission() {
  const mutation = useMutation({
    mutationFn: (submit: () => Promise<JobReceipt>) => submit(),
    gcTime: 0,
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
