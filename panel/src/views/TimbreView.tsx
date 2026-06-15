import { useState } from "react";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobPoller } from "../hooks/useJobPoller";

export function TimbreView() {
  const [inputPath, setInputPath] = useState("");
  const [modelName, setModelName] = useState("");
  const [jobId, setJobId] = useState<string | null>(null);
  const { data: job } = useJobPoller(jobId);

  const doTimbre = async () => {
    if (!inputPath.trim() || !modelName.trim()) return;
    const res = await api.timbre(inputPath, modelName);
    setJobId(res.job_id);
  };

  return (
    <section>
      <h2>Timbre Transfer</h2>
      <p className="muted">
        Input audio + instrument model → re-rendered in that timbre.
      </p>

      <div className="form-row">
        <input
          className="input"
          type="text"
          placeholder="Path to input audio (melody/performance)"
          value={inputPath}
          onChange={(e) => setInputPath(e.target.value)}
        />
      </div>

      <div className="form-row">
        <input
          className="input"
          type="text"
          placeholder="Model name (e.g. cello, piano)"
          value={modelName}
          onChange={(e) => setModelName(e.target.value)}
        />
        <button
          className="btn"
          onClick={doTimbre}
          disabled={!inputPath.trim() || !modelName.trim()}
        >
          Render
        </button>
      </div>

      <JobStatus job={job} />
    </section>
  );
}
