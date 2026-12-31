import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "./api/client";
import { UploadView } from "./views/UploadView";
import { StemsView } from "./views/StemsView";
import { GenerateView } from "./views/GenerateView";
import { TimbreView } from "./views/TimbreView";
import { PatternsView } from "./views/PatternsView";

const TABS = ["Upload", "Stems", "Generate", "Timbre", "Patterns"] as const;
type Tab = (typeof TABS)[number];

export default function App() {
  const [tab, setTab] = useState<Tab>("Upload");
  const [selectedSource, setSelectedSource] = useState<string | null>(null);

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    refetchInterval: 10000,
    retry: 2,
  });

  const onSourceSelect = (id: string) => {
    setSelectedSource(id);
    setTab("Stems");
  };

  return (
    <div data-testid="app" className="app">
      <header>
        <div className="header-row">
          <h1>studio-core</h1>
          <span className={`status-dot ${health ? "online" : "offline"}`} />
        </div>
        {health && (
          <p className="muted">
            v{health.version} — {health.shared_root}
          </p>
        )}
      </header>

      <nav>
        {TABS.map((t) => (
          <button data-testid="app-set-tab"
            key={t}
            className={`tab ${tab === t ? "active" : ""}`}
            onClick={() => setTab(t)}
          >
            {t}
          </button>
        ))}
      </nav>

      <main>
        {tab === "Upload" && <UploadView onSourceSelect={onSourceSelect} />}
        {tab === "Stems" && <StemsView sourceId={selectedSource} />}
        {tab === "Generate" && <GenerateView />}
        {tab === "Timbre" && <TimbreView />}
        {tab === "Patterns" && <PatternsView />}
      </main>
    </div>
  );
}
