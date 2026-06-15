import { useState } from "react";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { useJobPoller } from "../hooks/useJobPoller";

export function GenerateView() {
  const [prompt, setPrompt] = useState("");
  const [duration, setDuration] = useState(8);
  const [jobId, setJobId] = useState<string | null>(null);
  const { data: job } = useJobPoller(jobId);

  const doGenerate = async () => {
    if (!prompt.trim()) return;
    const res = await api.generate(prompt, duration);
    setJobId(res.job_id);
  };

  return (
    <section>
      <h2>Generate</h2>
      <p className="muted">Text prompt → audio loop via ACE-Step (ComfyUI).</p>

      <div className="form-row">
        <input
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
            className="input input-sm"
            type="number"
            min={1}
            max={60}
            value={duration}
            onChange={(e) => setDuration(Number(e.target.value))}
          />
        </label>
        <button className="btn" onClick={doGenerate} disabled={!prompt.trim()}>
          Generate
        </button>
      </div>

      <JobStatus job={job} />
    </section>
  );
}
