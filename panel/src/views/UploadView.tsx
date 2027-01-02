import { useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, InvalidUpload } from "../api/client";
import { JobStatus } from "../components/JobStatus";
import { SourceList } from "../components/SourceList";
import { useJobSubmission } from "../hooks/useJobSubmission";

export function UploadView({
  active,
  onSourceSelect,
}: {
  active: boolean;
  onSourceSelect: (id: string) => void;
}) {
  const [dragging, setDragging] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();
  const submission = useJobSubmission();

  function upload(file?: File) {
    if (!file || submission.busy) return;
    submission.mutate(() => api.ingest(file), {
      onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["sources"] }),
    });
  }

  return (
    <section data-testid="upload-view">
      <h2>Upload</h2>
      <p>
        <a data-testid="open-extractor" href="/api/extractor" target="_blank" rel="noreferrer">
          Extract audio from a YouTube link
        </a>
      </p>
      <button
        data-testid="upload-view-button"
        type="button"
        disabled={submission.busy}
        className={`dropzone ${dragging ? "drag-over" : ""}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          upload(e.dataTransfer.files[0]);
        }}
        onClick={() => fileRef.current?.click()}
      >
        {submission.busy ? "Processing upload…" : "Drop audio/video here or click to browse"}
      </button>
      {submission.error && (
        <p role="alert" data-testid="upload-error">
          {submission.error instanceof InvalidUpload
            ? submission.error.message
            : "Upload unconfirmed. Check Sources, then select the file again to retry."}
        </p>
      )}
      <input
        data-testid="upload-view-input"
        ref={fileRef}
        type="file"
        accept="audio/*,video/*"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          upload(f);
        }}
      />

      <JobStatus submission={submission} />

      <h3>Sources</h3>
      <SourceList active={active} onSelect={onSourceSelect} />
    </section>
  );
}
