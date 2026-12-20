"use client";

/** The on-screen keypad for numerical-answer questions, laid out as in the GATE exam:
 *  Backspace, digits, decimal point, minus sign and Clear All. */
const MAX = 20;
const KEYS = ["7", "8", "9", "4", "5", "6", "1", "2", "3", "0", ".", "-"];

export function pressKey(value: string, key: string): string {
  if (key === "back") return value.slice(0, -1);
  if (key === "clear") return "";
  if (key === "-") return value.startsWith("-") ? value.slice(1) : `-${value}`; // the sign goes in front
  if (key === "." && value.includes(".")) return value;
  if (value.length >= MAX) return value;
  return value + (key === "." && (value === "" || value === "-") ? "0." : key);
}

export default function NumPad({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const press = (key: string) => onChange(pressKey(value, key));
  return (
    <div className="numpad" role="group" aria-label="Number pad">
      <button type="button" className="numpad-wide" onClick={() => press("back")} aria-label="Backspace">Backspace</button>
      {KEYS.map((k) => (
        <button type="button" key={k} onClick={() => press(k)} aria-label={k === "-" ? "Minus sign" : k === "." ? "Decimal point" : k}>
          {k === "-" ? "−" : k}
        </button>
      ))}
      <button type="button" className="numpad-wide" onClick={() => press("clear")}>Clear All</button>
    </div>
  );
}
