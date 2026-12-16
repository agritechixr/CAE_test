"""Theory or numerical: does answering the question need a calculation?

Some exams are mostly theory (e.g. 80% theory, 20% numerical), so test generation can keep a
chosen share of numerical questions. Each question stores `is_numerical`. Admins can set it in
the editor or import file; when they leave it blank it is guessed here:

  * NAT questions are always numerical;
  * an MCQ/MSQ is numerical when the stem needs mathematical working (a matrix, integral, limit,
    series or derivative), or when it gives at least two values and either most options are
    values (e.g. "4.95 m³/s", "0.35 and 7373") or it asks to calculate something.
  * One number in the stem is taken as recall ("Beaufort number 6 corresponds to"), and options
    such as "1 and 2 only" or "P-3, Q-2" are choices, not values.
A guess can be wrong (e.g. recalling "1 kg mole at 273 K occupies 22.4 m³"): set it by hand then.
"""
import re

# A number in the text, but not a year such as 2002 or an item label such as "Q.12".
_NUMBER = re.compile(r"(?<![\w.])(?!(?:19|20)\d\d\b)\d+(?:[.,]\d+)?")
_MATH = re.compile(r"\$+|\\[a-z]+|[{}]")
_CALC = re.compile(r"\b(calculate|compute|estimate|work out|determine|find|what is the value|how (much|many|long|far))\b"
                   r"|_{3,}|\(in [^)]+\)", re.IGNORECASE)
# "1 and 2 only", "1, 2 and 3", "II only": a choice among numbered statements, not a value.
_STATEMENT_CHOICE = re.compile(r"[\d\s,]*(\b(only|and|or|both|all|none|neither|of|the|above)\b[\d\s,]*)+",
                               re.IGNORECASE)
_MATCH_CODE = re.compile(r"\b[A-Za-z]{1,4}\s*[-–]\s*\d")  # "P-3, Q-2" in match-the-column answers
# Working needed: matrices, integrals, limits, series, derivatives.
_MATH_WORK = re.compile(r"\\begin\{[bpv]?matrix\}|\\int|\\lim|\\sum|\\d?frac\{d|y''")
_NUMERIC_OPTION = re.compile(r"^[\s(≈~±−\-+₹$]*\d[\d\s.,×x^*/:%−\-+eE()]*(\s*[^\d\s].{0,25})?$")


def _plain(text: str) -> str:
    return _MATH.sub(" ", text or "").strip()


def numeric_option(text: str) -> bool:
    """An option that is a value ("4.95 m³/s", "45%", "1/2500"), not a choice of statements ("1 and 2 only")."""
    plain = _plain(text)
    return (bool(plain) and len(plain) <= 40 and bool(_NUMERIC_OPTION.match(plain))
            and not _MATCH_CODE.search(plain)
            and not (_STATEMENT_CHOICE.fullmatch(plain) and all(int(n) <= 9 for n in re.findall(r"\d+", plain))))


def looks_numerical(qtype: str, stem: str, options: list[str]) -> bool:
    if str(getattr(qtype, "value", qtype)) == "NAT":
        return True
    if _MATH_WORK.search(stem or ""):
        return True
    numbers = len(_NUMBER.findall(_plain(stem)))
    if numbers < 2:  # a calculation needs given data; one number is usually recall ("Beaufort number 6 is")
        return False
    numeric_options = sum(numeric_option(o) for o in options)
    return numeric_options * 2 > len(options) or bool(_CALC.search(stem))
