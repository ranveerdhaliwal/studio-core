import { useCallback, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { SourceList } from "../components/SourceList";
import { useJobPoller } from "../hooks/useJobPoller";

export function UploadView({ onSourceSelect }: { onSourceSelect: (id: string) => void }) {
  const [jobId, setJobId] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();
  const { data: job } = useJobPoller(jobId);

  const upload = useCallback(async (file: File) => {
    setUploading(true);
    try {
      const res = await api.ingest(file);
      setJobId(res.job_id);
      queryClient.invalidateQueries({ queryKey: ["sources"] });
    } finally {
      setUploading(false);
    }
  }, [queryClient]);

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) upload(file);
    },
    [upload],
  );

  return (
    <section>
      <h2>Upload</h2>
      <p><a href="/api/extractor">Extract audio from a YouTube link</a></p>
      <div
        className={`dropzone ${dragging ? "drag-over" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => fileRef.current?.click()}
      >
        {uploading ? "Uploading…" : "Drop audio/video here or click to browse"}
      </div>
      <input
        ref={fileRef}
        type="file"
        accept="audio/*,video/*"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) upload(f);
        }}
      />

      <JobStatus job={job} />

      <h3>Sources</h3>
      <SourceList onSelect={onSourceSelect} />
    </section>
  );
}
