"use client";

import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import { remarkSymbols } from "@/lib/symbols";

/**
 * Question text: Markdown with LaTeX ($x^2$ inline, $$...$$ display) and tables
 * (| List-I | List-II |, for match-the-following questions).
 * Raw HTML is never rendered, and only images uploaded to this site are shown.
 */
export default function MathText({ text, className, lang }: { text: string; className?: string; lang?: string }) {
  return (
    <div className={`math-text ${className ?? ""}`} lang={lang}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath, remarkSymbols]}
        rehypePlugins={[[rehypeKatex, { throwOnError: false, trust: false, strict: "ignore" }]]}
        components={{
          img: ({ src, alt }) =>
            typeof src === "string" && src.startsWith("/api/v1/media/") ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={src} alt={alt ?? ""} className="question-image" />
            ) : (
              <span className="muted">[image: {alt || "not shown"}]</span>
            ),
          table: ({ children }) => <div className="table-wrap"><table>{children}</table></div>,
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noopener noreferrer nofollow">{children}</a>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
    </div>
  );
}
