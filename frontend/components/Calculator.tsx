"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** On-screen scientific calculator for GATE tests, like the virtual calculator in the GATE exam:
 *  basic, trigonometric (degrees or radians), hyperbolic, logarithmic and power functions, factorial,
 *  brackets, memory and the last answer. Used with the mouse; digits and operators can also be typed while
 *  it has focus. The expression is read by a small parser here (never eval). */

type Tok = { show: string; code: string };

const clean = (v: number) => (Math.abs(v) < 1e-15 ? 0 : v); // sin(180°) is 0, not 1.2e-16
const FUNCS: Record<string, (x: number, deg: boolean) => number> = {
  sin: (x, d) => clean(Math.sin(d ? (x * Math.PI) / 180 : x)),
  cos: (x, d) => clean(Math.cos(d ? (x * Math.PI) / 180 : x)),
  tan: (x, d) => {
    if (d && Math.abs(((x % 180) + 180) % 180 - 90) < 1e-12) return NaN; // tan 90°
    return clean(Math.tan(d ? (x * Math.PI) / 180 : x));
  },
  asin: (x, d) => (d ? (Math.asin(x) * 180) / Math.PI : Math.asin(x)),
  acos: (x, d) => (d ? (Math.acos(x) * 180) / Math.PI : Math.acos(x)),
  atan: (x, d) => (d ? (Math.atan(x) * 180) / Math.PI : Math.atan(x)),
  sinh: Math.sinh, cosh: Math.cosh, tanh: Math.tanh,
  asinh: Math.asinh, acosh: Math.acosh, atanh: Math.atanh,
  log: Math.log10, ln: Math.log, log2: Math.log2, exp: Math.exp,
  sqrt: Math.sqrt, cbrt: Math.cbrt, abs: Math.abs,
};

function factorial(n: number): number {
  if (n < 0 || !Number.isInteger(n) || n > 170) return NaN;
  let r = 1;
  for (let i = 2; i <= n; i++) r *= i;
  return r;
}

/** Evaluate an expression in the calculator's own code: numbers, + - * / ^ mod root !, brackets,
 *  pi, e, ans and the functions above. Throws on anything else. */
export function evaluate(src: string, deg: boolean, ans: number): number {
  const tokens = src.match(/\d+\.?\d*(?:E[+-]?\d+)?|\.\d+(?:E[+-]?\d+)?|log2(?=\()|[a-z]+|[-+*/^()!]/g) ?? [];
  if (tokens.join("") !== src.replace(/\s+/g, "")) throw new Error("bad input");
  let i = 0;
  const peek = () => tokens[i];
  const take = (t?: string) => {
    const got = tokens[i++];
    if (t !== undefined && got !== t) throw new Error(`expected ${t}`);
    return got;
  };
  const expr = (): number => {
    let v = term();
    while (peek() === "+" || peek() === "-") v = take() === "+" ? v + term() : v - term();
    return v;
  };
  const term = (): number => {
    let v = unary();
    while (peek() === "*" || peek() === "/" || peek() === "mod") {
      const op = take();
      const r = unary();
      v = op === "*" ? v * r : op === "/" ? v / r : v - r * Math.floor(v / r);
    }
    return v;
  };
  const unary = (): number => {
    if (peek() === "-") { take(); return -unary(); }
    if (peek() === "+") { take(); return unary(); }
    return power();
  };
  const power = (): number => {
    const base = postfix();
    if (peek() === "^") { take(); return Math.pow(base, unary()); }
    if (peek() === "root") { take(); return Math.pow(base, 1 / unary()); } // x root y = y-th root of x
    return base;
  };
  const postfix = (): number => {
    let v = primary();
    while (peek() === "!") { take(); v = factorial(v); }
    return v;
  };
  const primary = (): number => {
    const t = take();
    if (t === undefined) throw new Error("incomplete");
    if (t === "(") { const v = expr(); if (peek() === ")") take(); return v; } // a missing ")" is forgiven
    if (/^[\d.]/.test(t)) return Number(t);
    if (t === "pi") return Math.PI;
    if (t === "e") return Math.E;
    if (t === "ans") return ans;
    if (FUNCS[t]) {
      take("(");
      const v = expr();
      if (peek() === ")") take();
      return FUNCS[t](v, deg);
    }
    throw new Error(`unknown ${t}`);
  };
  const v = expr();
  if (i !== tokens.length) throw new Error("extra input");
  return v;
}

function format(v: number): string {
  if (!Number.isFinite(v)) return "Error";
  if (v === 0) return "0";
  const a = Math.abs(v);
  if (a >= 1e12 || a < 1e-9) return v.toExponential(8).replace(/\.?0+e/, "e");
  return String(Number(v.toPrecision(12)));
}

type Key = { label: string; tok?: Tok; act?: string; title?: string; wide?: boolean; kind?: "op" | "fn" | "eq" | "clear" };
const fn = (label: string, code: string, title?: string): Key => ({ label, tok: { show: `${label.replace(/x$/, "")}(`, code: `${code}(` }, title, kind: "fn" });
const SCI: Key[] = [
  { label: "MC", act: "mc", title: "Clear memory", kind: "fn" }, { label: "MR", act: "mr", title: "Recall memory", kind: "fn" },
  { label: "MS", act: "ms", title: "Store in memory", kind: "fn" }, { label: "M+", act: "m+", title: "Add to memory", kind: "fn" },
  { label: "M−", act: "m-", title: "Subtract from memory", kind: "fn" },
  fn("sin", "sin"), fn("cos", "cos"), fn("tan", "tan"), fn("log", "log", "Logarithm, base 10"), fn("ln", "ln", "Natural logarithm"),
  fn("sin⁻¹", "asin"), fn("cos⁻¹", "acos"), fn("tan⁻¹", "atan"),
  { label: "10ˣ", tok: { show: "10^(", code: "10^(" }, kind: "fn" }, { label: "eˣ", tok: { show: "e^(", code: "exp(" }, kind: "fn" },
  fn("sinh", "sinh"), fn("cosh", "cosh"), fn("tanh", "tanh"),
  { label: "x²", tok: { show: "²", code: "^2" }, kind: "fn" }, { label: "x³", tok: { show: "³", code: "^3" }, kind: "fn" },
  fn("sinh⁻¹", "asinh"), fn("cosh⁻¹", "acosh"), fn("tanh⁻¹", "atanh"),
  { label: "xʸ", tok: { show: "^", code: "^" }, title: "x to the power y", kind: "fn" },
  { label: "ʸ√x", tok: { show: " root ", code: "root" }, title: "y-th root of x: type x, press this, type y", kind: "fn" },
  { label: "√", tok: { show: "√(", code: "sqrt(" }, title: "Square root", kind: "fn" },
  { label: "∛", tok: { show: "∛(", code: "cbrt(" }, title: "Cube root", kind: "fn" },
  { label: "1/x", tok: { show: "⁻¹", code: "^(-1)" }, title: "Reciprocal", kind: "fn" },
  { label: "n!", tok: { show: "!", code: "!" }, title: "Factorial", kind: "fn" },
  { label: "|x|", tok: { show: "abs(", code: "abs(" }, title: "Absolute value", kind: "fn" },
  { label: "π", tok: { show: "π", code: "pi" }, kind: "fn" }, { label: "e", tok: { show: "e", code: "e" }, kind: "fn" },
  { label: "log₂", tok: { show: "log₂(", code: "log2(" }, kind: "fn" },
  { label: "mod", tok: { show: " mod ", code: "mod" }, title: "Remainder", kind: "op" },
  { label: "Ans", tok: { show: "Ans", code: "ans" }, title: "The last answer", kind: "fn" },
];
const num = (d: string): Key => ({ label: d, tok: { show: d, code: d } });
const op = (label: string, code: string): Key => ({ label, tok: { show: label, code }, kind: "op" });
const PAD: Key[] = [
  { label: "C", act: "clear", title: "Clear all", kind: "clear" }, { label: "←", act: "back", title: "Delete the last entry", kind: "clear" },
  op("(", "("), op(")", ")"),
  num("7"), num("8"), num("9"), op("÷", "/"),
  num("4"), num("5"), num("6"), op("×", "*"),
  num("1"), num("2"), num("3"), op("−", "-"),
  num("0"), num("."), { label: "±", tok: { show: "−", code: "-" }, title: "Minus sign" }, op("+", "+"),
  { label: "=", act: "eq", wide: true, kind: "eq" },
];

export default function Calculator({ onClose }: { onClose: () => void }) {
  const [toks, setToks] = useState<Tok[]>([]);
  const [shown, setShown] = useState("0");
  const [deg, setDeg] = useState(true);
  const [ans, setAns] = useState(0);
  const [mem, setMem] = useState<number | null>(null);
  const [done, setDone] = useState(false); // the display shows a result: a digit starts a new calculation
  const [last, setLast] = useState(""); // the calculation whose result is shown
  const [pos, setPos] = useState<{ x: number; y: number } | null>(null);
  const drag = useRef<{ dx: number; dy: number } | null>(null);
  const box = useRef<HTMLDivElement>(null);

  const code = toks.map((t) => t.code).join("");
  const current = (): number | null => {
    try { return toks.length ? evaluate(code, deg, ans) : done ? ans : 0; } catch { return null; }
  };

  const press = useCallback((k: Key) => {
    if (k.act === "clear") { setToks([]); setShown("0"); setLast(""); setDone(false); return; }
    if (k.act === "back") { setToks((t) => t.slice(0, -1)); setDone(false); return; }
    if (k.act === "eq") {
      try {
        const v = evaluate(code, deg, ans);
        const text = format(v);
        setShown(text);
        setLast(`${toks.map((t) => t.show).join("") || "Ans"} =`);
        if (text !== "Error") setAns(v);
      } catch {
        setShown("Error");
      }
      setToks([]);
      setDone(true);
      return;
    }
    if (k.act?.startsWith("m")) {
      const v = current();
      if (k.act === "mc") setMem(null);
      else if (k.act === "mr") { if (mem != null) { setToks((t) => [...(done ? [] : t), { show: format(mem), code: String(mem) }]); setDone(false); } }
      else if (v != null && Number.isFinite(v)) {
        if (k.act === "ms") setMem(v);
        if (k.act === "m+") setMem((m) => (m ?? 0) + v);
        if (k.act === "m-") setMem((m) => (m ?? 0) - v);
      }
      return;
    }
    if (!k.tok) return;
    const tok = k.tok;
    setToks((t) => {
      // After "=": an operator carries on from the answer; anything else starts afresh.
      if (done) return k.kind === "op" && tok.code !== "(" || ["^", "^2", "^3", "^(-1)", "!", "root"].includes(tok.code)
        ? [{ show: "Ans", code: "ans" }, tok] : [tok];
      return [...t, tok];
    });
    setDone(false);
  }, [ans, code, deg, done, mem, toks]); // eslint-disable-line react-hooks/exhaustive-deps

  const onKey = (e: React.KeyboardEvent) => {
    const map: Record<string, Key> = { "*": op("×", "*"), "/": op("÷", "/"), "-": op("−", "-"), "+": op("+", "+"),
      "(": op("(", "("), ")": op(")", ")"), "^": { label: "^", tok: { show: "^", code: "^" }, kind: "fn" }, ".": num(".") };
    let k: Key | undefined = /^\d$/.test(e.key) ? num(e.key) : map[e.key];
    if (e.key === "Enter" || e.key === "=") k = PAD.find((p) => p.act === "eq");
    if (e.key === "Backspace") k = PAD.find((p) => p.act === "back");
    if (e.key === "Delete") k = PAD.find((p) => p.act === "clear");
    if (k) { e.preventDefault(); e.stopPropagation(); press(k); }
  };

  // Dragging by the title bar; kept inside the window.
  useEffect(() => {
    const move = (e: PointerEvent) => {
      if (!drag.current || !box.current) return;
      const w = box.current.offsetWidth, h = box.current.offsetHeight;
      setPos({ x: Math.min(Math.max(0, e.clientX - drag.current.dx), window.innerWidth - w),
               y: Math.min(Math.max(0, e.clientY - drag.current.dy), window.innerHeight - h) });
    };
    const up = () => { drag.current = null; };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
    return () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); };
  }, []);
  useEffect(() => { box.current?.focus(); }, []);

  const startDrag = (e: React.PointerEvent) => {
    if ((e.target as HTMLElement).closest("button")) return;
    const r = box.current!.getBoundingClientRect();
    drag.current = { dx: e.clientX - r.left, dy: e.clientY - r.top };
  };

  const preview = toks.length ? toks.map((t) => t.show).join("") : "";
  const keyButton = (k: Key, i: number) => (
    <button key={`${k.label}${i}`} type="button" title={k.title}
            className={`calc-key${k.kind ? ` ${k.kind}` : ""}${k.wide ? " wide" : ""}`} onClick={() => press(k)}>
      {k.label}
    </button>
  );

  return (
    <div ref={box} className="calculator" role="dialog" aria-label="Scientific calculator" tabIndex={-1} onKeyDown={onKey}
         style={pos ? { left: pos.x, top: pos.y, right: "auto" } : undefined}>
      <div className="calc-bar" onPointerDown={startDrag}>
        <b>Scientific Calculator</b>
        <span className="calc-mode" role="radiogroup" aria-label="Angle unit">
          <label><input type="radio" checked={deg} onChange={() => setDeg(true)} /> Deg</label>
          <label><input type="radio" checked={!deg} onChange={() => setDeg(false)} /> Rad</label>
        </span>
        <button type="button" className="calc-close" aria-label="Close the calculator" onClick={onClose}>×</button>
      </div>
      <div className="calc-screen" aria-live="polite">
        <div className="calc-expr">{toks.length ? " " : last || " "}{mem != null && <span className="calc-m" title="A number is in memory">M</span>}</div>
        <div className="calc-value">{toks.length ? preview : shown}</div>
      </div>
      <div className="calc-keys">
        <div className="calc-sci">{SCI.map(keyButton)}</div>
        <div className="calc-pad">{PAD.map(keyButton)}</div>
      </div>
    </div>
  );
}
