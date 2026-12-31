import { useState } from "react";
import { api, type PatternTrack } from "../api/client";

export function PatternsView() {
  const [bpm, setBpm] = useState(120);
  const [bars, setBars] = useState(2);
  const [kick, setKick] = useState("1,5,9,13");
  const [snare, setSnare] = useState("5,13");
  const [hihat, setHihat] = useState("16th");
  const [resultPath, setResultPath] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const doPattern = async () => {
    setError(null);
    setResultPath(null);

    const tracks: PatternTrack[] = [];
    if (kick.trim()) {
      const isSteps = /^\d/.test(kick.trim());
      tracks.push(
        isSteps
          ? { instrument: "kick", steps: kick.split(",").map(Number) }
          : { instrument: "kick", subdivision: kick },
      );
    }
    if (snare.trim()) {
      const isSteps = /^\d/.test(snare.trim());
      tracks.push(
        isSteps
          ? { instrument: "snare", steps: snare.split(",").map(Number) }
          : { instrument: "snare", subdivision: snare },
      );
    }
    if (hihat.trim()) {
      const isSteps = /^\d/.test(hihat.trim());
      tracks.push(
        isSteps
          ? { instrument: "hihat", steps: hihat.split(",").map(Number) }
          : { instrument: "hihat", subdivision: hihat },
      );
    }

    try {
      const res = await api.pattern({
        bpm,
        bars,
        beats_per_bar: 4,
        steps_per_beat: 4,
        tracks,
      });
      setResultPath(res.path);
    } catch (err) {
      setError(String(err));
    }
  };

  return (
    <section data-testid="patterns-view">
      <h2>Patterns</h2>
      <p className="muted">Build a MIDI drum/bass groove.</p>

      <div className="form-row">
        <label>
          BPM:
          <input data-testid="patterns-view-bpm" className="input input-sm" type="number" value={bpm} onChange={(e) => setBpm(Number(e.target.value))} />
        </label>
        <label>
          Bars:
          <input data-testid="patterns-view-bars" className="input input-sm" type="number" min={1} max={16} value={bars} onChange={(e) => setBars(Number(e.target.value))} />
        </label>
      </div>

      <div className="form-row">
        <label>
          Kick:
          <input data-testid="patterns-view-kick" className="input" placeholder="1,5,9,13" value={kick} onChange={(e) => setKick(e.target.value)} />
        </label>
      </div>
      <div className="form-row">
        <label>
          Snare:
          <input data-testid="patterns-view-snare" className="input" placeholder="5,13" value={snare} onChange={(e) => setSnare(e.target.value)} />
        </label>
      </div>
      <div className="form-row">
        <label>
          Hi-hat:
          <input data-testid="patterns-view-hihat" className="input" placeholder="16th or 3,7,11,15" value={hihat} onChange={(e) => setHihat(e.target.value)} />
        </label>
      </div>

      <button data-testid="patterns-view-do-pattern" className="btn" onClick={doPattern}>
        Build Pattern
      </button>

      {resultPath && (
        <div className="result-box">
          <span className="label">MIDI:</span>
          <code>{resultPath}</code>
        </div>
      )}
      {error && <p className="error">{error}</p>}
    </section>
  );
}
