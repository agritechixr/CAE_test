// Admin document library: private previous-year papers, answer keys and notes.
import { ApiError, call, errorMessage } from "@/lib/auth";

export type DocumentKind = "pyq_paper" | "answer_key" | "notes" | "other";

export const KIND_LABEL: Record<DocumentKind, string> = {
  pyq_paper: "Question paper",
  answer_key: "Answer key",
  notes: "Notes",
  other: "Other",
};

export type DocumentInfo = {
  public_id: string;
  title: string;
  kind: DocumentKind;
  exam_code: string | null;
  subject_code: string | null;
  year: number | null;
  paper: string | null;
  notes: string | null;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  page_count: number | null;
  question_count: number;
  created_at: string;
  last_extracted_at: string | null;
};

export type DocumentUpdate = Partial<Pick<DocumentInfo, "title" | "kind" | "exam_code" | "subject_code" | "year" | "paper" | "notes">>;

export type Candidate = {
  number: number;
  page: number;
  question: string;
  options: { key: string; text: string }[];
  correct_answer: string[];
  explanation: string;
  warnings: string[];
};

export type Extraction = { document: DocumentInfo; pages: number; candidates: Candidate[]; notes: string[] };

export const MAX_DOCUMENT_MB = 50;

export const documents = {
  list: (params: Record<string, string | undefined>) => {
    const qs = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v) qs.set(k, v);
    return call<DocumentInfo[]>(`/admin/documents?${qs}`);
  },
  get: (id: string) => call<DocumentInfo>(`/admin/documents/${id}`),
  update: (id: string, body: DocumentUpdate) =>
    call<DocumentInfo>(`/admin/documents/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  remove: (id: string) => call<void>(`/admin/documents/${id}`, { method: "DELETE" }),
  /** Read the paper; optionally match an answer key (another uploaded PDF, or pasted text) by question number. */
  extract: (id: string, key?: { key_document?: string; key_text?: string }) =>
    call<Extraction>(`/admin/documents/${id}/extract`, { method: "POST", body: JSON.stringify(key ?? {}) }),
  fileUrl: (id: string, page?: number) => `/api/v1/admin/documents/${id}/file${page ? `#page=${page}` : ""}`,
  upload: async (file: File, fields: Record<string, string>): Promise<DocumentInfo> => {
    const form = new FormData();
    form.append("file", file);
    for (const [k, v] of Object.entries(fields)) if (v) form.append(k, v);
    const res = await fetch("/api/v1/admin/documents", { method: "POST", body: form, credentials: "same-origin" });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new ApiError(errorMessage(data.detail), res.status);
    return data as DocumentInfo;
  },
};

export function fileSize(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${(bytes / (1024 * 1024)).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}
