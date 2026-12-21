"""Turn a question-paper PDF into candidate questions for an admin to check.

Nothing here is trusted: every candidate carries warnings for anything that
needs a human look (missing answer, garbled text, equations, figures), and
candidates only become questions as drafts, through the normal import checks.

Handles the common layouts of Indian exam papers:
  "12. Question text"  or  "Q.12 Question text"  or a number alone on a line,
  options "(A) ..." / "A. ..." / "a) ...", and answer lines "Answer: c" / "Ans. (B)".
Bilingual papers repeat each number in Hindi and English: the readable English
copy is kept (Hindi printed in legacy fonts extracts as unreadable characters).
"""
import re
from collections import Counter
from dataclasses import dataclass, field

import pymupdf

from app.questions import ocr

QUESTION_START = re.compile(r"^(?:Q(?:uestion)?\.?\s*)?(\d{1,3})\s*[.)]\s*(.*)$", re.IGNORECASE)
OPTION_START = re.compile(r"^(?:\(([A-Ha-h])\)|([A-Ha-h])[.)])\s*(.*)$")
ANSWER_LINE = re.compile(
    r"^(?:Answer|Ans|Correct\s+answer|Key)\s*[:.\-]*\s*\(?\s*([A-Ha-h](?:\s*[,&/]\s*[A-Ha-h])*)\b\)?[.)]?\s*(.*)$",
    re.IGNORECASE)
MATCH_TABLE = re.compile(r"\bmatch\b.*\b(list|column)", re.IGNORECASE)
EXPLANATION_LINE = re.compile(r"^(?:Explanation|Solution|Sol)\s*[:.\-]\s*(.*)$", re.IGNORECASE)
SKIP_OPTION = re.compile(r"question\s+not\s+attempted", re.IGNORECASE)
WORD = re.compile(r"^[A-Za-z][a-z]+[.,;:?'\")]*$")
LETTERS = "ABCDEFGH"


@dataclass
class Block:
    number: int
    page: int
    stem: list[str] = field(default_factory=list)
    options: list[list[str]] = field(default_factory=list)  # each option's lines
    answer: list[str] = field(default_factory=list)
    explanation: list[str] = field(default_factory=list)
    list_counter: int = 0  # numbered list inside the stem ("1. ... 2. ...")
    match_table: bool = False  # "Match List-I with List-II": a./1. lines are table rows, not options
    state: str = "stem"  # stem | options | explanation

    def text(self) -> str:
        return " ".join(self.stem + [line for opt in self.options for line in opt])


@dataclass
class Candidate:
    number: int
    page: int
    question: str
    options: list[tuple[str, str]]
    correct_answer: list[str]
    explanation: str
    warnings: list[str]


@dataclass
class Extraction:
    pages: int
    candidates: list[Candidate]
    notes: list[str]


class ExtractionError(Exception):
    pass


def _join(lines: list[str]) -> str:
    out = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if out.endswith("-") and line[:1].isalpha():
            out += line  # word split across lines: "over-" + "consolidated"
        else:
            out += (" " if out else "") + line
    return re.sub(r"\s+", " ", out).strip()


def english_score(text: str) -> float:
    """Share of tokens that look like ordinary English words (Hindi in legacy fonts scores near 0)."""
    tokens = text.split()
    if not tokens:
        return 0.0
    return sum(bool(WORD.match(t)) for t in tokens) / len(tokens)


def _looks_like_equation(lines: list[str]) -> bool:
    short = [ln.strip() for ln in lines if ln.strip()]
    if not short:
        return False
    fragments = sum(1 for ln in short if ln in {"/", "=", "-", "+"} or re.fullmatch(r"[\d\s/.^-]{1,6}", ln))
    return fragments >= 2 or any(re.search(r"\b\d\s\d\b\s*/", ln) for ln in short)


SCANNED_PAGE_CHARS = 100  # a page with less text than this is a picture of a page: read it with OCR


def _page_lines(doc: "pymupdf.Document", ocr_pages: dict[int, list[str]] | None = None
                ) -> tuple[list[tuple[int, str]], set[int], int]:
    """All text lines with their page number, minus running headers/footers/watermarks.

    `ocr_pages` ({page: lines}) replaces the text of scanned pages with what OCR read."""
    pages = [[ln.strip() for ln in page.get_text("text").splitlines()] for page in doc]
    for number, lines in (ocr_pages or {}).items():
        pages[number - 1] = [ln.strip() for ln in lines]
    total_chars = sum(len("".join(p)) for p in pages)
    seen_on = Counter()
    for lines in pages:
        for ln in set(lines):
            if ln:
                seen_on[ln] += 1
    repeated = {ln for ln, n in seen_on.items() if len(pages) >= 3 and n >= max(3, 0.3 * len(pages))}
    # Repeated short labels like "(A)" are real content, not headers.
    repeated = {ln for ln in repeated if not OPTION_START.match(ln) and not QUESTION_START.match(ln)}

    # Figures: images big enough to matter and not repeated on many pages (logos, watermarks).
    placements: list[tuple[int, int]] = []
    for index, page in enumerate(doc):
        for info in page.get_image_info(xrefs=True):
            x0, y0, x1, y1 = info["bbox"]
            if (x1 - x0) > 60 and (y1 - y0) > 40:
                placements.append((index + 1, info.get("xref") or 0))
    pages_per_image = Counter(xref for _, xref in set(placements) if xref)
    figure_pages = {page for page, xref in placements
                    if not xref or pages_per_image[xref] < max(3, 0.3 * len(pages))} - set(ocr_pages or {})

    out = []
    for index, lines in enumerate(pages):
        for ln in lines:
            if not ln or ln in repeated or ln == str(index + 1) or ln.startswith("[ P.T.O"):
                continue
            out.append((index + 1, ln))
    return out, figure_pages, total_chars


def _blocks(lines: list[tuple[int, str]]) -> list[Block]:
    blocks: list[Block] = []
    current: Block | None = None
    for page, line in lines:
        q = QUESTION_START.match(line)
        if q:
            number, rest = int(q.group(1)), q.group(2)
            # "1. ... 2. ..." inside a question (match-the-pairs, statements) is part of the stem.
            # A "1." on a new page is a new question (e.g. the first question after the cover's instructions).
            in_match = (current is not None and current.match_table and not current.options
                        and current.list_counter < number <= 10)
            in_stem_list = in_match or (current is not None and number == current.list_counter + 1 and number <= 10
                            and bool(current.stem) and current.state in ("stem", "options")
                            and (page == current.page or current.list_counter > 0))
            if in_stem_list and len(current.options) == 1:
                # "a. ... 1. ..." is a match-the-columns table in the stem, not options: put it back.
                current.stem.append(_join(["a.", *current.options[0]]))
                current.options, current.state = [], "stem"
            if in_stem_list and not current.options:
                current.list_counter = number
                current.stem.append(f"{number}. {rest}".strip())
                continue
            if number == 0:
                continue
            current = Block(number=number, page=page)
            blocks.append(current)
            if rest:
                current.stem.append(rest)
            current.match_table = bool(MATCH_TABLE.search(rest))
            continue
        if current is None:
            continue
        if current.state == "stem" and not current.options and MATCH_TABLE.search(line):
            current.match_table = True

        a = ANSWER_LINE.match(line)
        if a and current.options:
            current.answer = [c.upper() for c in re.findall(r"[A-Ha-h]", a.group(1))]
            current.state = "answer"
            continue
        e = EXPLANATION_LINE.match(line)
        if e:
            current.state = "explanation"
            if e.group(1):
                current.explanation.append(e.group(1))
            continue
        if current.state == "explanation":
            current.explanation.append(line)
            continue
        if current.state == "answer":
            continue  # text after "Answer: c) ..." repeats the option

        o = OPTION_START.match(line)
        if o and current.match_table and not current.options and not line.startswith("("):
            current.stem.append(line)  # "a. Rainfall simulator" is a row of List-I
            continue
        if o:
            letter = (o.group(1) or o.group(2)).upper()
            expected = LETTERS[len(current.options)] if len(current.options) < len(LETTERS) else None
            if letter == expected:
                current.options.append([o.group(3)] if o.group(3) else [])
                current.state = "options"
                continue
        if current.state == "options" and current.options:
            current.options[-1].append(line)
        else:
            current.stem.append(line)
    return blocks


def _candidate(block: Block, figure_pages: set[int]) -> Candidate:
    warnings: list[str] = []
    options = [(LETTERS[i], _join(lines)) for i, lines in enumerate(block.options)]
    options = [(k, t) for k, t in options if not SKIP_OPTION.search(t)]  # RPSC's "e. Question not attempted"
    options = [(LETTERS[i], t) for i, (_, t) in enumerate(options)]
    question = _join(block.stem)

    if not options:
        warnings.append("No options found: a numerical (NAT) question, or the options did not extract.")
    elif len(options) < 4:
        warnings.append(f"Only {len(options)} options found: check against the PDF.")
    if any(not t for _, t in options):
        warnings.append("An option is empty (probably an equation or figure).")
    if not block.answer:
        warnings.append("No answer in the paper: add it from the official answer key.")
    elif any(a not in [k for k, _ in options] for a in block.answer):
        warnings.append("The answer letter does not match an option.")
    if _looks_like_equation(block.stem + [ln for o in block.options for ln in o]):
        warnings.append("Looks like an equation or fraction that did not extract well: retype it in LaTeX.")
    if block.match_table:
        warnings.append("Match-the-list question: check the table and the answer codes against the PDF "
                        "(write the table as a Markdown table).")
    if block.page in figure_pages:
        warnings.append(f"Page {block.page} has a figure: attach it if this question needs it.")
    if english_score(block.text()) < 0.4:
        warnings.append("Text looks garbled (non-Unicode font): retype it from the PDF.")
    return Candidate(number=block.number, page=block.page, question=question, options=options,
                     correct_answer=block.answer, explanation=_join(block.explanation), warnings=warnings)


def extract(pdf: bytes, use_ocr: bool = True) -> Extraction:
    try:
        doc = pymupdf.open(stream=pdf, filetype="pdf")
    except Exception as exc:  # PyMuPDF raises several types for damaged files
        raise ExtractionError("Could not open this PDF.") from exc
    if doc.needs_pass:
        raise ExtractionError("This PDF is password-protected.")
    notes: list[str] = []
    try:
        scanned = [i + 1 for i, page in enumerate(doc)
                   if len(page.get_text("text").strip()) < SCANNED_PAGE_CHARS]
        ocr_pages = ocr.read_pages(doc, scanned) if use_ocr and scanned else {}
        lines, figure_pages, total_chars = _page_lines(doc, ocr_pages)
        pages = doc.page_count
    finally:
        doc.close()

    if ocr_pages:
        notes.append(f"{len(ocr_pages)} scanned page{'s' if len(ocr_pages) != 1 else ''} read with text recognition "
                     "(OCR): check every question, number and symbol against the PDF.")
    if pages and total_chars / pages < 200:
        if scanned and not ocr_pages:
            notes.append("Very little text found: this looks like a scanned PDF, and text recognition (OCR) is not "
                         "available on this server (see backend/tools/ocr). Type these questions in or import them "
                         "from a spreadsheet.")
        elif ocr_pages:
            notes.append("Text recognition found little text: the scan may be faint or rotated.")

    blocks = [b for b in _blocks(lines) if b.stem or b.options]
    # Numbered instructions before the first real question (cover page) are not questions.
    first_real = next((i for i, b in enumerate(blocks) if len(b.options) >= 2), 0)
    if first_real:
        notes.append(f"Skipped {first_real} numbered lines before the first question (instructions).")
        blocks = blocks[first_real:]
    # Keep the most readable copy of each number (bilingual papers print Hindi and English).
    best: dict[int, Block] = {}
    duplicates_dropped = 0
    keep: list[Block] = []
    for b in blocks:
        score = english_score(b.text()) + (0.5 if b.options else 0)
        if b.number in best:
            old = best[b.number]
            old_score = english_score(old.text()) + (0.5 if old.options else 0)
            if english_score(b.text()) >= 0.6 and english_score(old.text()) >= 0.6:
                keep.append(b)  # two readable questions share a number (e.g. separate sections)
                continue
            duplicates_dropped += 1
            if score > old_score:
                keep[keep.index(old)] = b
                best[b.number] = b
            continue
        best[b.number] = b
        keep.append(b)

    candidates = [_candidate(b, figure_pages) for b in keep]
    for c in candidates:
        if c.page in ocr_pages:
            c.warnings.insert(0, "Read by OCR from a scanned page: check the wording, numbers and symbols.")
    candidates.sort(key=lambda c: (c.number, c.page))
    with_answers = sum(1 for c in candidates if c.correct_answer)
    notes.insert(0, f"Found {len(candidates)} questions, {with_answers} with answers.")
    if duplicates_dropped:
        notes.append(f"Skipped {duplicates_dropped} second-language copies (kept the readable English version).")
    numbers = [c.number for c in candidates]
    if numbers:
        missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers))
        if missing:
            shown = ", ".join(map(str, missing[:20])) + (" …" if len(missing) > 20 else "")
            notes.append(f"Question numbers not found: {shown}. Add them by hand.")
    return Extraction(pages=pages, candidates=candidates, notes=notes)


def document_text(pdf: bytes, use_ocr: bool = True) -> str:
    """All the text of a PDF (an answer key, say), with scanned pages read by OCR."""
    try:
        doc = pymupdf.open(stream=pdf, filetype="pdf")
    except Exception as exc:
        raise ExtractionError("Could not open the answer-key PDF.") from exc
    if doc.needs_pass:
        raise ExtractionError("The answer-key PDF is password-protected.")
    try:
        pages = [page.get_text("text") for page in doc]
        scanned = [i + 1 for i, t in enumerate(pages) if len(t.strip()) < SCANNED_PAGE_CHARS]
        for number, lines in (ocr.read_pages(doc, scanned) if use_ocr and scanned else {}).items():
            pages[number - 1] = "\n".join(lines)
    finally:
        doc.close()
    return "\n".join(pages)
