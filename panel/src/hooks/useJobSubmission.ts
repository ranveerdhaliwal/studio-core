import { useMutation } from "@tanstack/react-query";

export function useJobSubmission() {
  return useMutation({
    mutationFn: async (submit: () => Promise<{ job_id: string }>) => {
      const result = await submit();
      if (!result || typeof result.job_id !== "string" || !result.job_id.trim()) {
        throw new Error("Missing job receipt");
      }
      return result.job_id;
    },
    retry: false,
  });
}
