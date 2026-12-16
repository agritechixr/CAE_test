"""Read a question-paper PDF with Docling and write a draft paper JSON for the paper loader.

    python convert.py PAPER.pdf OUT.json [--pages 3-20] [--exam ICAR_PG --year 2024
        --prefix ICARPG24 --minutes 120 --marks 4] [--ocr auto|full|off] [--tables] [--formulas] [--markdown]

Docling (https://github.com/docling-project/docling, MIT licence) finds the page layout
and reads scanned or image-only pages with OCR, all on this machine: nothing is uploaded.
The result is a DRAFT. Every question carries "warnings" for what needs a human look
(answer missing, option count, maths that OCR may have garbled, figures), and subject,
topic, kind, answer and solution must be filled in before loading:

    cd backend && python -m app.questions.paper_loader OUT.json --dry-run

Layouts handled: NTA computer-based papers ("6 100006" headers and "A1 : 1" answer boxes from
2023; "Question Number : 1 Question Id: ..." headers and option ids up to 2022; options 1-4)
and printed papers ("12." / "Q.12" questions, options
"(a)" / "A." / "a)", optional "Answer: c" lines). Figures Docling detects are cropped by
page and position, so they are kept as {figN} in the question.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

# --- what a line is ----------------------------------------------------------------

NTA_HEADER = re.compile(r"^(?:(\d{1,3})\s+)?(1\d{5})$")            # "6 100006" or "100007" (2023 on)
NTA_OLD_HEADER = re.compile(r"^Question\s*Number\s*:\s*(\d{1,3})\b", re.I)  # "Question Number : 1 Question Id: ..." (to 2022)
QUESTION_START = re.compile(r"^(?:Q(?:uestion)?\.?\s*(?:No\.?\s*)?)?(\d{1,3})\s*[.):]\s*(.*)$", re.I)
NUMBER_OPTION = re.compile(r"^(?:([1-4])[.)]|\(([1-4])\)(?!\.))\s*(.*)$")  # "1. x" or "(1) x"; not "(1)." (a list row)              # NTA options: "1. text"
LETTER_OPTION = re.compile(r"^(?:\(([A-Ea-e])\)|([A-Ea-e])[.)])\.?\s*(.*)$")
ANSWER_LINE = re.compile(r"^(?:Answer|Ans|Correct\s+answer|Key)\s*[:.\-]*\s*\(?\s*([A-Da-d1-4])\b\)?\.?\s*(.*)$", re.I)
SOLUTION_LINE = re.compile(r"^(?:Explanation|Solution|Sol)\s*[:.\-]\s*(.*)$", re.I)
NOISE = [
    re.compile(r"^[AА][1-4З]\s*[:;÷.]?\s*[1-4З]?$"),               # NTA answer boxes, incl. OCR's Cyrillic З
    re.compile(r"^\d\.\d\d?\s*\d\.\d\d$"),     # "4.0 1.00" / "4.01.00" marks columns (not "1.80": option 1, 80)
    re.compile(r"^Objective Question$", re.I),
    re.compile(r"^Correct\s*Marks\s*:", re.I),
    re.compile(r"^\d{9,}\s*[.,]?\s*\d?$"),                           # NTA option ids "5531722641. 1"
    re.compile(r"^(?:Question Body and Alternatives|Marks|Negative Marks|Sr\.?|No\.?|ID|Client Question)\b.*$"
               r"|^PREVIEW QUESTION BANK$|^Module Name\s*:", re.I),                  # NTA print headings
    re.compile(r"\.html?$", re.I),                                   # browser print headers
    re.compile(r"^(?:Page\s*)?\d{1,3}(?:\s*(?:of|/)\s*\d{1,3})?$", re.I),  # page numbers
]
# Signs that OCR or text extraction lost maths: check these against the PDF.
MATH_HINTS = re.compile(r"[∫∑∂√∞≤≥±×÷πθλμσΔ^]|\bd[xy]\b|\bdy/dx\b|\blog\b|\bsin\b|\bcos\b|\btan\b|=|\b\d+\s*/\s*\d+\b")
# Where a table cell packs a whole question into one line, break it at option and answer-box markers.
CELL_BREAK = re.compile(r"\s+(?=(?:[1-4]\.\s|\([1-4a-dA-D]\)\s|[AА][1-4]\s*[:;]))")
OPTION_IDS = re.compile(r"\s*Options\s*:\s*(?:\d{9,}\s*[.,]?\s*\d?\s*)*$|(?:\s*\d{9,}\s*[.,]?\s*\d?)+\s*$", re.I)  # NTA 2019-22 option ids
AFTER_BOX = re.compile(r"(\b[AА][1-4З]\s*[:;÷]?\s*[1-4З])\s+")
LETTERS = "ABCDE"


def explode(cell: str) -> list[str]:
    """Split a table cell that holds several page parts (header, marks, stem, options) into lines."""
    cell = re.sub(r"\bObjective\b|\bQuestion\b(?=\s+\d)|\bQuestion$", "\n", cell)
    cell = re.sub(r"(?:^|\s)(\d{1,3}\s+\d{5,})(?:\s+\d\.\d)?(?=\s|$)", r"\n\1\n", cell)  # "7 100007 [4.0]"
    cell = re.sub(r"(?:^|\s)(\d{5,})(?:\s+\d\.\d)?(?=\s|$)", r"\n\1\n", cell)            # "100007" alone
    cell = re.sub(r"(?:^|\s)(\d\.\d\s+\d\.\d\d)(?=\s|$)", r"\n\1\n", cell)               # "4.0 1.00" marks
    return [p for piece in cell.split("\n") for p in breaks(piece)]


def breaks(text: str) -> list[str]:
    """Break a line where an option or NTA answer box starts inside it."""
    text = AFTER_BOX.sub(r"\1\n", OPTION_IDS.sub("", text))
    return [p.strip() for piece in text.split("\n") for p in CELL_BREAK.split(piece) if p.strip()]


def is_noise(line: str) -> bool:
    return not line or any(p.search(line) for p in NOISE)


# --- Docling -------------------------------------------------------------------------

def run_docling(pdf: Path, pages: tuple[int, int] | None, ocr: str, formulas: bool, tables: bool = False):
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    opts = PdfPipelineOptions(do_ocr=ocr != "off", do_table_structure=tables,
                              do_formula_enrichment=formulas)
    opts.images_scale = 2.0
    if ocr != "off":
        try:  # Apple Vision on a Mac: fast, no model download
            import ocrmac  # noqa: F401
            from docling.datamodel.pipeline_options import OcrMacOptions
            opts.ocr_options = OcrMacOptions(lang=["en-US"])
        except ImportError:
            pass  # Docling's default OCR engine
        opts.ocr_options.force_full_page_ocr = ocr == "full"
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    kwargs = {"page_range": pages} if pages else {}
    return converter.convert(str(pdf), **kwargs).document


def lines_of(doc) -> list[dict]:
    """Every piece of the page in reading order: {"text", "page"} or {"figure": {"page", "clip"}}."""
    from docling_core.types.doc import PictureItem, TableItem, TextItem

    out: list[dict] = []
    for item, _level in doc.iterate_items():
        prov = item.prov[0] if getattr(item, "prov", None) else None
        page = prov.page_no if prov else 0
        if isinstance(item, PictureItem) and prov:
            height = doc.pages[page].size.height
            box = prov.bbox.to_top_left_origin(page_height=height)
            out.append({"figure": {"page": page, "clip": [round(box.l, 1), round(box.t, 1),
                                                          round(box.r, 1), round(box.b, 1)]}})
        elif isinstance(item, TableItem):
            for row in item.data.grid:
                cells = [c.text.strip() for c in row if c.text.strip()]
                for cell in dict.fromkeys(cells):  # spanning cells repeat
                    out += [{"text": part, "page": page} for part in explode(cell)]
        elif isinstance(item, TextItem):
            text = item.text
            if getattr(item, "label", "") == "formula":
                text = f"${text}$" if text else "[formula]"
            marker = getattr(item, "marker", "") or ""
            if marker and not text.startswith(marker):
                text = f"{marker} {text}"
            for part in text.splitlines():
                out += [{"text": piece, "page": page} for piece in breaks(part)]
    return out


# --- NTA papers where each question is one picture ------------------------------------

LABEL = re.compile(r"^\(?([1-4])[.)]?\s*(.*)$")


def question_images(pdf: Path, min_width: int = 60) -> list[dict]:
    """OCR every question picture on its own (NTA 2023-on papers print each question as one image).

    Pictures come in paper order, so the n-th wide picture is question n. Lines are read with
    Apple Vision (ocrmac) with their positions: option labels "1." to "4." sit at the left
    edge and the option text is indented, which tells options from the question text.
    """
    import io

    import pymupdf
    from ocrmac import ocrmac
    from PIL import Image

    doc = pymupdf.open(pdf)
    out = []
    for pno, page in enumerate(doc, 1):
        for info in page.get_image_info(xrefs=True):
            if not info["xref"] or info["width"] < min_width:
                continue  # logos, ticks
            img = Image.open(io.BytesIO(pymupdf.Pixmap(doc, info["xref"]).tobytes("png")))
            lines = ocrmac.OCR(img, language_preference=["en-US"], recognition_level="accurate").recognize(px=True)
            q = _picture_question(lines, img.size[0])
            box = [round(v, 1) for v in info["bbox"]]
            q.update(no=len(out) + 1, page=pno, answer="", solution=[], figures=[],
                     image={"page": pno, "clip": box})
            out.append(q)
    return out


def _picture_question(lines, width: int) -> dict:
    """Question text and four options from the OCR lines of one question picture.

    Option text starts in one column (indented); the labels "1." to "4." sit at the left edge but
    OCR often misses them. The options are the block of lines at the bottom that start in that
    column; they are split at the labels that were read, then at the widest gaps between lines.
    """
    frags = sorted((box[1], box[0], box[3] - box[1], text.strip()) for text, _conf, box in lines if text.strip())
    # Group the pieces into visual lines (a label and the text beside it are read as separate pieces).
    visual: list[list[tuple]] = []
    for f in frags:
        if visual and f[0] - visual[-1][0][0] <= max(8.0, 0.5 * f[2]):
            visual[-1].append(f)
        else:
            visual.append([f])
    edge = max(40.0, width * 0.05)
    labels, body = [], []
    for line in visual:
        line.sort(key=lambda f: f[1])
        y, x, _h, first = line[0]
        rest = " ".join(f[3] for f in line[1:]).strip()
        m = LABEL.match(first)
        if x < edge and m and (m.group(2) == "" or first[1:2] in ".)"):
            labels.append(y)
            text = " ".join(t for t in (m.group(2), rest) if t)
            if text:
                body.append((y, x, text, True))  # an option, label and text on one line
        else:
            body.append((y, x, " ".join(f[3] for f in line), False))
    column = [x for _y, x, _t, opt in body if not opt and edge <= x < max(width * 0.2, 150)]
    col = sorted(column)[len(column) // 2] if column else None

    def option_line(row) -> bool:
        return row[3] or (col is not None and abs(row[1] - col) <= 25)

    k = len(body)
    while k > 0 and option_line(body[k - 1]):
        k -= 1
    options_block = [(y, t) for y, _x, t, _o in body[k:]]
    stem_rows = [(y, x, t) for y, x, t, _o in body[:k]]
    options: list[list[str]] = []
    if options_block:
        gaps = [(options_block[i][0] - options_block[i - 1][0], i) for i in range(1, len(options_block))]
        cuts = {i for _g, i in gaps if any(abs(options_block[i][0] - ly) <= 12 for ly in labels)}
        for _g, i in sorted(gaps, reverse=True):
            if len(cuts) >= 3:
                break
            cuts.add(i)
        current: list[str] = []
        for i, (_y, t) in enumerate(options_block):
            if i in cuts and current:
                options.append(current)
                current = []
            current.append(t)
        options.append(current)
    stem_lines: list[str] = []
    prev_x = None
    for _y, x, t in stem_rows:  # join wrapped lines; a new item starts a new paragraph
        new_item = re.match(r"^(\(?[ivxIVX]+\)|\(?[A-E][.)]|Statement|Assertion|Reason|Choose|In (the )?light|List)", t)
        if stem_lines and not new_item and not stem_lines[-1].endswith((":", "?")) or \
                (stem_lines and prev_x is not None and x > prev_x + 40 and not new_item):
            stem_lines[-1] += " " + t
        else:
            stem_lines.append(t)
        prev_x = x if not stem_lines or x < edge * 2 else prev_x
    q = {"stem": stem_lines, "options": options}
    if len(labels) < 4:
        q["note"] = f"{len(labels)} option labels read: options split by spacing, check them"
    return q


# --- questions -----------------------------------------------------------------------

def split_questions(lines: list[dict]) -> tuple[str, list[dict]]:
    nta = sum(1 for x in lines if "text" in x and (NTA_HEADER.match(x["text"]) or NTA_OLD_HEADER.match(x["text"]))) >= 3
    layout = "nta" if nta else "printed"
    questions: list[dict] = []
    current = None
    for x in lines:
        if "figure" in x:
            if current is not None:
                current["figures"].append(x["figure"])
                tag = f"{{fig{len(current['figures'])}}}"
                if current["options"]:
                    current["options"][-1].append(tag)  # a figure inside an option
                else:
                    current["stem"].append(tag)
            continue
        text = x["text"]
        if is_noise(text):
            continue
        start = None
        if nta:
            m = NTA_HEADER.match(text)
            if m:
                start = (int(m.group(1)) if m.group(1) else int(m.group(2)[-3:]), "")
            elif m := NTA_OLD_HEADER.match(text):
                start = (int(m.group(1)), "")
        else:
            m = QUESTION_START.match(text)
            expected = questions[-1]["no"] + 1 if questions else None
            if m and (expected is None or int(m.group(1)) == expected):
                start = (int(m.group(1)), m.group(2))
        if start and nta and current is not None:
            empty = not current["stem"] and not current["options"]
            if start[0] == current["no"] and current.get("note"):
                current.pop("note")  # the guessed number was right: its header came after the text
                continue
            if empty and start[0] != current["no"] + 1:
                current["note"] = f"header '{text}' found inside this question and ignored (OCR misread?)"
                continue
        if start:
            current = {"no": start[0], "page": x["page"], "stem": [start[1]] if start[1] else [],
                       "options": [], "answer": "", "solution": [], "figures": []}
            questions.append(current)
            continue
        if current is None:
            continue  # cover page, instructions
        if current["solution"]:
            current["solution"].append(text)
            continue
        if m := ANSWER_LINE.match(text):
            letter = m.group(1).upper()
            current["answer"] = LETTERS[int(letter) - 1] if letter.isdigit() else letter
            if m.group(2):
                current["solution"].append(m.group(2))
            continue
        if m := SOLUTION_LINE.match(text):
            current["solution"].append(m.group(1) or "")
            continue
        option = NUMBER_OPTION.match(text) if nta else LETTER_OPTION.match(text)
        if option:
            label = option.group(1) or option.group(2)
            body = option.group(3)
            index = int(label) - 1 if nta else LETTERS.index(label.upper())
            if nta and index == 0 and len(current["options"]) == 4:
                # Options start again: OCR lost the next question's header, and its text was
                # taken as option 4 running on. Option 4 keeps its first line.
                stem = current["options"][3][1:]
                current["options"][3] = current["options"][3][:1]
                current = {"no": current["no"] + 1, "page": x["page"], "stem": stem, "options": [],
                           "answer": "", "solution": [], "figures": [],
                           "note": "question header not found: number guessed, and check the last option "
                                   "of the question before"}
                questions.append(current)
            if index == len(current["options"]):
                current["options"].append([body])
                continue
        if current["options"]:
            current["options"][-1].append(text)   # an option running onto the next line
        else:
            current["stem"].append(text)
    return layout, questions


def tidy_option(lines: list[str]) -> str:
    return re.sub(r"\(([A-E])\)", r"\1", re.sub(r"\s+", " ", " ".join(lines)).strip())  # "(A) and (B)" -> "A and B"


def tidy(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return re.sub(r"^\(([A-E])\)\.?\s*", r"\1. ", text)  # statement "(A). Text" -> "A. Text"


def to_paper(questions: list[dict], args) -> dict:
    out = []
    for q in questions:
        stem = "\n\n".join(tidy(s) for s in q["stem"] if s.strip())
        options = [tidy_option(o) for o in q["options"]]
        warnings = [q["note"]] if q.get("note") else []
        if not stem:
            warnings.append("no question text found")
        if len(options) != 4:
            warnings.append(f"{len(options)} options found, expected 4")
        if not q["answer"]:
            warnings.append("answer needed")
        if q["figures"]:
            warnings.append(f"{len(q['figures'])} figure(s): check the crop")
        if "[formula]" in " ".join([stem] + options):
            warnings.append("[formula]: a formula area was not read, copy it from the PDF")
        if MATH_HINTS.search(" ".join([stem] + options)):
            warnings.append("maths: check symbols against the PDF")
        out.append({"no": q["no"], "type": "MCQ", "marks": args.marks, "subject": "", "topic": "",
                    "subtopic": "", "question": stem, "options": options, "answer": q["answer"],
                    "figures": q["figures"], "kind": "", "solution": " ".join(q["solution"]).strip(),
                    "difficulty": "moderate", "page": q["page"], "warnings": warnings,
                    **({"image": q["image"]} if q.get("image") else {})})
    numbers = [q["no"] for q in out]
    missing = sorted(set(range(1, max(numbers) + 1)) - set(numbers)) if numbers else []
    duplicates = sorted({n for n in numbers if numbers.count(n) > 1})
    return {"exam": args.exam, "year": args.year, "pdf": str(args.pdf), "duration_minutes": args.minutes,
            "code_prefix": args.prefix, "sections": [], "questions": out,
            "draft": {"tool": "docling", "missing_numbers": missing, "duplicate_numbers": duplicates}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--pages", help="page range, e.g. 3-20 (counted from 1)")
    ap.add_argument("--ocr", choices=["auto", "full", "off"], default="auto",
                    help="auto: OCR pictures of text only; full: OCR every page (scans, image-only papers)")
    ap.add_argument("--tables", action="store_true",
                    help="detect tables (off by default: it splits NTA question boxes and drops text)")
    ap.add_argument("--formulas", action="store_true", help="read formulas as LaTeX (slower, downloads a model)")
    ap.add_argument("--markdown", action="store_true", help="also write Docling's Markdown next to OUT, for review")
    ap.add_argument("--question-images", action="store_true",
                    help="NTA 2023-on papers: each question is one picture; OCR each picture (Mac: ocrmac)")
    ap.add_argument("--exam", default="")
    ap.add_argument("--year", type=int, default=0)
    ap.add_argument("--prefix", default="")
    ap.add_argument("--minutes", type=int, default=120)
    ap.add_argument("--marks", type=float, default=1)
    args = ap.parse_args()
    pages = tuple(int(p) for p in args.pages.split("-")) if args.pages else None

    started = time.time()
    if args.question_images:
        layout, questions = "question-images", question_images(args.pdf)
    else:
        doc = run_docling(args.pdf, pages, args.ocr, args.formulas, args.tables)
        if args.markdown:
            args.out.with_suffix(".md").write_text(doc.export_to_markdown())
        layout, questions = split_questions(lines_of(doc))
    paper = to_paper(questions, args)
    paper["draft"]["layout"] = layout
    args.out.write_text(json.dumps(paper, indent=1, ensure_ascii=False))

    flagged = sum(1 for q in paper["questions"] if len(q["warnings"]) > 1)  # "answer needed" is expected
    print(f"{len(questions)} questions ({layout} layout) in {time.time() - started:.0f}s -> {args.out}")
    if paper["draft"]["missing_numbers"]:
        print("missing numbers:", paper["draft"]["missing_numbers"])
    if paper["draft"]["duplicate_numbers"]:
        print("duplicate numbers:", paper["draft"]["duplicate_numbers"])
    print(f"{flagged} question(s) with warnings besides the answer")


if __name__ == "__main__":
    sys.exit(main())
