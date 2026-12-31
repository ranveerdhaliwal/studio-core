import { useState } from "react";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobSubmission } from "../hooks/useJobSubmission";

export function TimbreView() {
  const [inputPath, setInputPath] = useState("");
  const [modelName, setModelName] = useState("");
  const { data: jobId, isError: failed, isPending: submitting, mutate } = useJobSubmission();


  const doTimbre = () => {
    if (!inputPath.trim() || !modelName.trim()) return;
    if (submitting) return;
    mutate(() => api.timbre(inputPath, modelName));
  };

  return (
    <section data-testid="timbre-view">
      <h2>Timbre Transfer</h2>
      <p className="muted">
        Input audio + instrument model → re-rendered in that timbre.
      </p>

      <div className="form-row">
        <input data-testid="timbre-view-input-path"
          className="input"
          type="text"
          placeholder="Path to input audio (melody/performance)"
          value={inputPath}
          onChange={(e) => setInputPath(e.target.value)}
        />
      </div>

      <div className="form-row">
        <input data-testid="timbre-view-model-name"
          className="input"
          type="text"
          placeholder="Model name (e.g. cello, piano)"
          value={modelName}
          onChange={(e) => setModelName(e.target.value)}
        />
        <button data-testid="timbre-view-do-timbre"
          className="btn"
          onClick={doTimbre}
          disabled={submitting || !inputPath.trim() || !modelName.trim()}
        >
          Render
        </button>
      </div>

      {failed && <p role="alert">Job submission unconfirmed. Check the job list before retrying.</p>}
      <JobStatus jobId={jobId} />
    </section>
  );
}
