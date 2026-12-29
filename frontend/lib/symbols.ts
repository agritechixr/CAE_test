import type { Nodes, Parent, Text } from "mdast";

/** Plain symbols typed with an underscore in question text ("i_c", "C_p", "theta_s", "COP_R") are shown as real
 *  subscripts (and Greek names as letters). Blanks to fill ("is____"), code names ("parent_id"), list labels
 *  ("E_GHEI_GELK_") and LaTeX ($...$) stay as they are. */
const GREEK: Record<string, string> = {
  alpha: "α", beta: "β", gamma: "γ", delta: "δ", epsilon: "ε", eta: "η", theta: "θ", kappa: "κ", lambda: "λ", mu: "μ",
  nu: "ν", rho: "ρ", sigma: "σ", tau: "τ", phi: "φ", psi: "ψ", omega: "ω",
};
const SYMBOL = new RegExp(`(?<![\\p{L}_\\\\])(?:(Δ|δ|Σ)?(${Object.keys(GREEK).join("|")}|COP|ET|hA|\\p{L}))_([A-Za-z0-9]+)(?![\\p{L}\\p{Nd}_])`, "gu");

export type Piece = string | { sub: string };

export function pieces(text: string): Piece[] {
  const out: Piece[] = [];
  let at = 0;
  for (const m of text.matchAll(SYMBOL)) {
    out.push(text.slice(at, m.index) + (m[1] ?? "") + (GREEK[m[2]] ?? m[2]), { sub: m[3] });
    at = m.index + m[0].length;
  }
  if (at < text.length) out.push(text.slice(at));
  return out;
}

export function remarkSymbols() {
  const walk = (node: Nodes) => {
    if (!("children" in node)) return;
    const parent = node as Parent;
    parent.children = parent.children.flatMap((c) => {
      if (c.type !== "text") { walk(c); return [c]; }
      if (!c.value.includes("_")) return [c];
      return pieces(c.value).map((p): Text | Parent["children"][number] => typeof p === "string" ? { type: "text", value: p }
        : { type: "emphasis", data: { hName: "sub" }, children: [{ type: "text", value: p.sub }] });
    });
  };
  return (tree: Nodes) => walk(tree);
}
