import { useState } from "react";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobSubmission } from "../hooks/useJobSubmission";

export function GenerateView() {
  const [prompt, setPrompt] = useState("");
  const [duration, setDuration] = useState(8);
  const { data: jobId, isError: failed, isPending: submitting, mutate } = useJobSubmission();


  const doGenerate = () => {
    if (!prompt.trim()) return;
    if (submitting) return;
    mutate(() => api.generate(prompt, duration));
  };

  return (
    <section data-testid="generate-view">
      <h2>Generate</h2>
      <p className="muted">Text prompt → audio loop via ACE-Step (ComfyUI).</p>

      <div className="form-row">
        <input data-testid="generate-view-prompt"
          className="input"
          type="text"
          placeholder="warm rhodes loop, 80 bpm"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && doGenerate()}
        />
      </div>

      <div className="form-row">
        <label>
          Duration (s):
          <input data-testid="generate-view-duration"
            className="input input-sm"
            type="number"
            min={1}
            max={60}
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
          />
        </label>
        <button data-testid="generate-view-do-generate" className="btn" onClick={doGenerate} disabled={submitting || !prompt.trim()}>
          Generate
        </button>
      </div>

      {failed && <p role="alert">Job submission unconfirmed. Check the job list before retrying.</p>}
      <JobStatus jobId={jobId} />
    </section>
  );
}
