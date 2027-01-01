import { useState } from "react";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobSubmission } from "../hooks/useJobSubmission";

export function GenerateView() {
  const [prompt, setPrompt] = useState("");
  const [duration, setDuration] = useState(8);
  const submission = useJobSubmission();
  const { isError: failed, busy: submitting, mutate } = submission;

  const invalid = !prompt.trim() || !Number.isFinite(duration) || duration < 1 || duration > 60;
  const doGenerate = () => {
    if (invalid) return;
    if (submitting) return;
    mutate(() => api.generate(prompt, duration));
  };

  return (
    <section data-testid="generate-view">
      <h2>Generate</h2>
      <p className="muted">Text prompt → audio loop via ACE-Step (ComfyUI).</p>

      <div className="form-row">
        <input
          data-testid="generate-view-prompt"
          aria-label="Prompt"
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
          <input
            data-testid="generate-view-duration"
            className="input input-sm"
            type="number"
            min={1}
            max={60}
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
          />
        </label>
        <button
          data-testid="generate-view-do-generate"
          className="btn"
          onClick={doGenerate}
          disabled={submitting || invalid}
        >
          Generate
        </button>
      </div>

      {failed && (
        <p role="alert" data-testid="generate-submission-error">
          Job submission unconfirmed. Check{" "}
          <a href="/api/jobs" target="_blank" rel="noreferrer" data-testid="generate-jobs">
            recent jobs
          </a>{" "}
          before retrying.
        </p>
      )}
      <JobStatus submission={submission} />
    </section>
  );
}
