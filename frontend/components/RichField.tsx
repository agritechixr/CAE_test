"use client";

import { useRef, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { questions } from "@/lib/questions";

/**
 * Textarea with "Insert image" (upload, or paste a screenshot with Ctrl/Cmd+V) and a live preview of
 * Markdown + LaTeX. Images are stored on our server and written into the text as Markdown.
 */
export default function RichField({ label, value, onChange, required, hint, rows }: {
  label: string; value: string; onChange: (v: string) => void; required?: boolean; hint?: string; rows?: number;
}) {
  const fileRef = useRef<HTMLInputElement>(null);
  const areaRef = useRef<HTMLTextAreaElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function insertImage(file: File, ask = true) {
    setUploading(true);
    setError(null);
    try {
      const alt = ask
        ? window.prompt("Short description of the image (for screen readers):", "diagram") ?? "diagram"
        : "screenshot";
      const { markdown } = await questions.uploadImage(file, alt);
      const at = areaRef.current?.selectionStart ?? value.length;
      onChange(`${value.slice(0, at)}\n${markdown}\n${value.slice(at)}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  function onPaste(e: React.ClipboardEvent<HTMLTextAreaElement>) {
    const file = Array.from(e.clipboardData.files).find((f) => f.type.startsWith("image/"));
    if (file) {
      e.preventDefault();
      insertImage(file, false);
    }
  }

  return (
    <div>
      <label>
        {label}
        <textarea ref={areaRef} required={required} value={value} rows={rows} onPaste={onPaste}
          onChange={(e) => onChange(e.target.value)} />
      </label>
      <div className="actions">
        <span className="hint">{hint ?? "Markdown; equations as $x^2$ or $$\\frac{a}{b}$$. Paste a screenshot to add it."}</span>
        <button type="button" className="link" disabled={uploading} onClick={() => fileRef.current?.click()}>
          {uploading ? "Uploading…" : "Insert image"}
        </button>
        <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/gif,image/webp" hidden
          onChange={(e) => e.target.files?.[0] && insertImage(e.target.files[0])} />
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {value.trim() && (
        <div className="preview"><div className="label">Preview</div><MathText text={value} /></div>
      )}
    </div>
  );
}
