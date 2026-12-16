# PDF to paper JSON (Docling)

Turns a question-paper PDF into a **draft** JSON in the format of
`backend/app/questions/paper_loader.py`, using
[Docling](https://github.com/docling-project/docling) (MIT licence) for layout and OCR.
Everything runs on this machine; no paper is uploaded anywhere.

## Set up once

```bash
python3.14 -m venv ~/.venvs/docling
~/.venvs/docling/bin/pip install -r tools/pdf_to_json/requirements.txt
```

The first run downloads Docling's public layout models (a few hundred MB) into
`~/.cache/huggingface`.

## Convert a paper

Write drafts inside `paper/` (git-ignored): papers and their text stay private.

```bash
~/.venvs/docling/bin/python tools/pdf_to_json/convert.py \
    paper/icarpg/2024.pdf paper/icarpg/json/2024.draft.json \
    --exam ICAR_PG --year 2024 --prefix ICARPG24 --minutes 120 --marks 4
```

A 30–40 page paper takes about 20 seconds. The tool prints how many questions it found
and any missing or repeated question numbers.

| Option | Use |
|---|---|
| `--ocr auto` (default) | OCR only where the page is a picture of text |
| `--ocr full` | OCR every page: whole-page scans, or when a question's first line is missing |
| `--pages 3-20` | part of the PDF |
| `--tables` | detect tables (off by default: on NTA papers it splits question boxes and drops text) |
| `--formulas` | try to read formulas as LaTeX (slower, downloads another model) |
| `--markdown` | also write Docling's Markdown, handy to compare with the PDF |
| `--question-images` | papers where each question is one embedded picture (NTA 2023–24 PDFs): reads every picture with macOS text recognition (`ocrmac`, on this computer), the n-th picture is question n. About 10 seconds a paper. Each question keeps `image` (page and box) so it can be checked against the PDF. Roman numerals in match options are often misread: check those |

## Then finish the draft

Each question has `"warnings"`; `"answer needed"` is on every question unless the paper
prints answers. Before loading:

1. Fill `subject`, `topic`, `answer`, `kind` (theory/numerical) and `solution` (our own words).
2. Fix what the warnings point to. **Maths is not reliable**: OCR drops or garbles
   symbols (∫, d/dx, fractions, subscripts); rewrite formulas in LaTeX from the PDF.
   Check figure crops and any guessed question number.
3. Add `sections`, `title`, `instructions` as for other papers; remove `page`, `warnings`, `draft` if you like
   (the loader ignores them).
4. `cd backend && python -m app.questions.paper_loader ../paper/.../2024.draft.json --dry-run`, then load.

## How well it does

Measured against hand-checked papers:

| Paper | Questions found | Question text close (≥85%) | All four options right |
|---|---|---|---|
| ICAR PG 2024 (NTA, text as images) | 120 / 120 | 95 | 106 |
| ICAR PG 2019 (NTA, older layout) | 160 / 160 | 142 | 129 |
| OPSC AE (printed, answers printed) | all on pages 1–4 | answers read too | |

Most misses are maths, match-the-list tables and a lost question header, and those are flagged.

MinerU was also considered; it is AGPL-3.0 licensed, which would bind this public
project's server code, and is much heavier, so Docling is used.
