"use client";

import { MAG_CSS } from "@/lib/magazine";

/** Save an issue as one HTML file that opens without the internet, or print it (also "Save as PDF"). */
export default function IssueTools({ title, file }: { title: string; file: string }) {
  const save = () => {
    const page = document.querySelector(".mag")!.outerHTML;
    const html = `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">`
      + `<title>${title}</title><style>body{margin:0;padding:16px;background:#f7f8f5;font-family:system-ui,sans-serif}${MAG_CSS}</style></head><body>${page}</body></html>`;
    const url = URL.createObjectURL(new Blob([html], { type: "text/html" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: file });
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  return (
    <div className="actions">
      <button type="button" className="button small" onClick={save}>Download</button>
      <button type="button" className="button secondary small" onClick={() => window.print()}>Print or save as PDF</button>
    </div>
  );
}
