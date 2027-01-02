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

  const [building, setBuilding] = useState(false);

  const doPattern = async () => {
    if (building) return;
    setError(null);
    setResultPath(null);
    if (
      !Number.isFinite(bpm) ||
      bpm < 4 ||
      bpm > 60_000_000 ||
      !Number.isInteger(bars) ||
      bars < 1 ||
      bars > 16
    ) {
      setError("Use a valid MIDI tempo of at least 4 BPM and 1 to 16 whole bars.");
      return;
    }
    const tracks: PatternTrack[] = [];
    for (const [instrument, input] of Object.entries({ kick, snare, hihat })) {
      const value = input.trim().toLowerCase();
      if (!value) continue;
      if (["quarter", "4th", "8th", "16th", "32nd"].includes(value)) {
        tracks.push({ instrument, subdivision: value });
        continue;
      }
      const steps = value.split(",").map(Number);
      if (steps.some((step) => !Number.isInteger(step) || step < 1 || step > bars * 16)) {
        setError(`Use a subdivision or steps from 1 to ${bars * 16} for ${instrument}.`);
        return;
      }
      tracks.push({ instrument, steps });
    }
    if (!tracks.length) {
      setError("Enter at least one track.");
      return;
    }
    setBuilding(true);
    try {
      const result = await api.pattern({ bpm, bars, beats_per_bar: 4, steps_per_beat: 4, tracks });
      if (!result || typeof result.path !== "string" || !result.path.trim()) {
        throw new Error("Missing pattern path");
      }
      setResultPath(result.path);
    } catch {
      setError(
        "Pattern could not be confirmed. Check your settings and MIDI folder before retrying.",
      );
    } finally {
      setBuilding(false);
    }
  };

  return (
    <section data-testid="patterns-view">
      <h2>Patterns</h2>
      <p className="muted">Build a MIDI drum/bass groove.</p>

      <div className="form-row">
        <label>
          BPM:
          <input
            disabled={building}
            data-testid="patterns-view-bpm"
            className="input input-sm"
            type="number"
            value={bpm}
            onChange={(e) => setBpm(Number(e.target.value))}
          />
        </label>
        <label>
          Bars:
          <input
            disabled={building}
            data-testid="patterns-view-bars"
            className="input input-sm"
            type="number"
            min={1}
            max={16}
            value={bars}
            onChange={(e) => setBars(Number(e.target.value))}
          />
        </label>
      </div>

      <div className="form-row">
        <label>
          Kick:
          <input
            disabled={building}
            data-testid="patterns-view-kick"
            className="input"
            placeholder="1,5,9,13"
            value={kick}
            onChange={(e) => setKick(e.target.value)}
          />
        </label>
      </div>
      <div className="form-row">
        <label>
          Snare:
          <input
            disabled={building}
            data-testid="patterns-view-snare"
            className="input"
            placeholder="5,13"
            value={snare}
            onChange={(e) => setSnare(e.target.value)}
          />
        </label>
      </div>
      <div className="form-row">
        <label>
          Hi-hat:
          <input
            disabled={building}
            data-testid="patterns-view-hihat"
            className="input"
            placeholder="16th or 3,7,11,15"
            value={hihat}
            onChange={(e) => setHihat(e.target.value)}
          />
        </label>
      </div>

      <button
        data-testid="patterns-view-do-pattern"
        className="btn"
        disabled={building}
        onClick={doPattern}
      >
        Build Pattern
      </button>

      {resultPath && (
        <div className="result-box" data-testid="pattern-result" role="status">
          <span className="label">MIDI:</span>
          <code>{resultPath}</code>
        </div>
      )}
      {error && (
        <p role="alert" data-testid="pattern-error" className="error">
          {error}
        </p>
      )}
    </section>
  );
}
