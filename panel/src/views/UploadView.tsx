import { useCallback, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { SourceList } from "../components/SourceList";

export function UploadView({ onSourceSelect }: { onSourceSelect: (id: string) => void }) {
  const [error, setError] = useState(false);
  const [jobId, setJobId] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const upload = useCallback(async (file: File) => {
    if (uploading) return;
    setError(false);
    setJobId(null);
    setUploading(true);
    try {
      const res = await api.ingest(file);
      setJobId(res.job_id);
      queryClient.invalidateQueries({ queryKey: ["sources"] });
    } catch {
      setError(true);
    } finally {
      setUploading(false);
    }
  }, [queryClient, uploading]);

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
    <section data-testid="upload-view">
      <h2>Upload</h2>
      <p><a href="/api/extractor">Extract audio from a YouTube link</a></p>
      <button data-testid="upload-view-button" type="button" disabled={uploading}
        className={`dropzone ${dragging ? "drag-over" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        onClick={() => fileRef.current?.click()}
      >
        {uploading ? "Uploading…" : "Drop audio/video here or click to browse"}
      </button>
      {error && <p role="alert" data-testid="upload-error">Upload unconfirmed. Check Sources, then select the file again to retry.</p>}
      <input data-testid="upload-view-input"
        ref={fileRef}
        type="file"
        accept="audio/*,video/*"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (f) void upload(f);
        }}
      />

      <JobStatus jobId={jobId} />

      <h3>Sources</h3>
      <SourceList onSelect={onSourceSelect} />
    </section>
  );
}
