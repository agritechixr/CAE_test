"""Read an answer key that comes separately from the paper, and match it to the extracted questions by number.

Official keys come in a few shapes, all handled here:
  pairs      "1. B   2. (c)   3-A   4 : d"  (or one cell per line, as PDF tables often extract)
  rows       "Q.No.  1  2  3  4  5" followed by "Ans.  B  C  A  D  B"
  digits     "1 (3)   2 (1)"   (option numbers instead of letters: 1 = A, 2 = B ...)
  dropped    "7 - Deleted", "7 *", "7 Bonus"   (the question was cancelled in the final key)
Several letters ("12. A, C" or "12. A/C") mean any of them was accepted.

The key never overwrites anything silently: the caller lists every change and every disagreement.
"""
import re
from dataclasses import dataclass, field

LETTERS = "ABCDEFGH"
_SEP = r"\s*(?:[.):\-–=]|(?i:\bans(?:wer)?\b\.?))?\s*"
PAIR = re.compile(r"(?<![\d.])(\d{1,3})" + _SEP + r"\(?\s*([A-Ha-h](?:\s*[,&/]\s*[A-Ha-h])*)\s*\)?(?![A-Za-z0-9])")
DIGIT_PAIR = re.compile(r"(?<![\d.])(\d{1,3})" + _SEP + r"\(\s*([1-8](?:\s*[,&/]\s*[1-8])*)\s*\)")
DROPPED = re.compile(r"(?<![\d.])(\d{1,3})" + _SEP + r"(?:\*+|deleted|dropped|cancelled|canceled|bonus|withdrawn)",
                     re.IGNORECASE)
NUMBERS_ROW = re.compile(r"^(?:q\.?\s*no\.?|question\s*(?:no\.?)?|s\.?\s*no\.?)?[\s:]*((?:\d{1,3}\s+){2,}\d{1,3})\s*$",
                         re.IGNORECASE)
LETTERS_ROW = re.compile(r"^(?:ans(?:wer)?s?\.?|key)?[\s:]*((?:[A-Ha-h*]\s+){2,}[A-Ha-h*])\s*$", re.IGNORECASE)


@dataclass
class Key:
    answers: dict[int, list[str]] = field(default_factory=dict)  # number -> accepted letters
    dropped: set[int] = field(default_factory=set)

    def __len__(self) -> int:
        return len(self.answers) + len(self.dropped)


def _letters(raw: str, digits: bool = False) -> list[str]:
    found = re.findall(r"[1-8]" if digits else r"[A-Ha-h]", raw)
    return sorted({LETTERS[int(x) - 1] if digits else x.upper() for x in found})


def _rows(lines: list[str]) -> Key:
    """Tables printed as a row of question numbers with a row of answers under it."""
    key = Key()
    for top, below in zip(lines, lines[1:]):
        numbers, answers = NUMBERS_ROW.match(top.strip()), LETTERS_ROW.match(below.strip())
        if not numbers or not answers:
            continue
        nums, marks = numbers.group(1).split(), answers.group(1).split()
        if len(nums) != len(marks):
            continue
        for n, a in zip(nums, marks):
            if a.startswith("*"):
                key.dropped.add(int(n))
            else:
                key.answers.setdefault(int(n), [a.upper()])
    return key


def _pairs(text: str) -> Key:
    key = Key()
    flat = re.sub(r"\s+", " ", text)
    for m in DROPPED.finditer(flat):
        key.dropped.add(int(m.group(1)))
    for m in PAIR.finditer(flat):
        n = int(m.group(1))
        if n not in key.dropped:
            key.answers.setdefault(n, _letters(m.group(2)))
    if len(key.answers) < 3:  # option numbers instead of letters
        for m in DIGIT_PAIR.finditer(flat):
            n = int(m.group(1))
            if n not in key.dropped:
                key.answers.setdefault(n, _letters(m.group(2), digits=True))
    return key


def parse(text: str) -> Key:
    """The answer key in `text`: whichever reading (row tables or number-answer pairs) finds more questions."""
    lines = [ln for ln in text.splitlines() if ln.strip()]
    rows, pairs = _rows(lines), _pairs(text)
    best = rows if len(rows) and len(rows) >= len(pairs) else pairs
    # Keep plausible question numbers only (page numbers and years are not questions).
    best.answers = {n: a for n, a in best.answers.items() if 1 <= n <= 300 and a}
    best.dropped = {n for n in best.dropped if 1 <= n <= 300}
    return best


@dataclass
class Applied:
    filled: int = 0      # questions that had no answer and got one from the key
    confirmed: int = 0   # the paper's own answer agrees with the key
    changed: list[int] = field(default_factory=list)   # the key differs from the paper: key used
    dropped: list[int] = field(default_factory=list)
    not_in_key: list[int] = field(default_factory=list)
    bad_letter: list[int] = field(default_factory=list)  # the key names an option the question does not have


def apply(candidates: list, key: Key) -> Applied:
    """Put the key's answers on the candidates (by question number) and note every change on the candidate."""
    out = Applied()
    for c in candidates:
        if c.number in key.dropped:
            out.dropped.append(c.number)
            c.warnings.insert(0, "Dropped (cancelled) in the official answer key: usually leave it out.")
            continue
        answer = key.answers.get(c.number)
        if not answer:
            out.not_in_key.append(c.number)
            continue
        options = {k for k, _ in c.options}
        if options and not set(answer) <= options:
            out.bad_letter.append(c.number)
            c.warnings.insert(0, f"The answer key says {', '.join(answer)}, which is not one of this question's "
                                 "options: check the key and the options.")
            continue
        if not c.correct_answer:
            out.filled += 1
            c.warnings = [w for w in c.warnings if not w.startswith("No answer in the paper")]
            c.warnings.insert(0, f"Answer {', '.join(answer)} taken from the answer key.")
        elif sorted(c.correct_answer) == answer:
            out.confirmed += 1
            continue
        else:
            out.changed.append(c.number)
            c.warnings.insert(0, f"The paper says {', '.join(c.correct_answer)}, the answer key says "
                                 f"{', '.join(answer)}: the key's answer is used. Check which is right.")
        if len(answer) > 1:
            c.warnings.insert(1, "The key accepts more than one option: keep it as multiple-answer or pick one.")
        c.correct_answer = answer
    return out


def summary(applied: Applied, key: Key) -> list[str]:
    """Notes for the admin about what the key did."""
    def nums(xs: list[int]) -> str:
        return ", ".join(map(str, xs[:15])) + (" …" if len(xs) > 15 else "")
    def n(count: int, word: str) -> str:
        return f"{count} {word}{'' if count == 1 else 's'}"
    notes = [f"Answer key: {n(len(key.answers), 'answer')} and {n(len(key.dropped), 'dropped question')} read; "
             f"{n(applied.filled, 'answer')} filled in, {applied.confirmed} matched the paper."]
    if applied.changed:
        notes.append(f"The key differs from the paper for Q. {nums(applied.changed)}: the key is used; check them.")
    if applied.dropped:
        notes.append(f"Dropped in the key: Q. {nums(applied.dropped)}.")
    if applied.bad_letter:
        notes.append(f"Key answer is not an option for Q. {nums(applied.bad_letter)}.")
    if applied.not_in_key:
        notes.append(f"Not in the key: Q. {nums(applied.not_in_key)}.")
    return notes
