# InboxSumm

Delivery notes from email, straight into SQL.

Suppliers email delivery notes (dobavnice) as PDFs and somebody retypes them
into a database. InboxSumm takes the PDF out of the email, lets a local language
model extract the fields, checks the answer with plain code and saves it to
SQLite. Doubtful notes go to a review list. The documents stay on the computer.

Individual project for Agentic Computer Science, UL FRI, 2026/27.

## Goals

| | Goal | How to check | Status, 14 Dec 2026 |
|---|---|---|---|
| G1 | An emailed PDF note becomes database rows with one command | run the demo below | works from `.eml` files, IMAP mailbox not built |
| G2 | Number, date, supplier and all line items are extracted | `tools/evaluate.py` | works on digital PDFs |
| G3 | A note with a wrong or missing value is never accepted silently | "accepted with a wrong value" is 0 | 0 in the last two runs |
| G4 | Doubtful notes are listed with a reason | `inboxsumm review` | works, cannot be corrected in the app yet |
| G5 | Accepted notes can be exported to Excel | open the file | not started |
| G6 | Accuracy is reported per field on 50 labelled notes | `docs/results/` | measured on 30 + 30 generated notes |

## Agentic stack

| Tool | Model (pinned tag) | What it did |
|---|---|---|
| Claude Code | `claude-opus-5-5` | wrote, ran and fixed the code, tests and documents |
| Ollama 0.40.22 | `qwen3:8b-q4_K_M` (ID `500a1f067a9f`) | part of the app: extracts the fields |

The pitch planned the pi agent with Qwen 3.6 35B on dingo. That is not what was
used so far. See `docs/AI_LOG.md`.

## Install

Needs Windows, Python 3.13 and [Ollama](https://ollama.com). Run in PowerShell:

```powershell
ollama pull qwen3:8b-q4_K_M
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH = "src"
```

## Run and demo

```powershell
.\.venv\Scripts\python.exe -m inboxsumm run tests/samples   # 30 emails, about 2 minutes on an RTX 5070 Ti
.\.venv\Scripts\python.exe -m inboxsumm list                # accepted notes with line items
.\.venv\Scripts\python.exe -m inboxsumm review              # notes that need a person, with reasons
```

A second `run` skips what is already stored. The database is `data/inboxsumm.db`.

Tests and accuracy:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe tools/evaluate.py data/inboxsumm.db
```

## Results so far

| Run | Note number | All fields | Accepted with a wrong value |
|---|---|---|---|
| 1, first prompt | 16/29 | 482/495 | 0 |
| 2, number described in the prompt | 28/29 | 490/495 | 1 |
| 3, checks fixed | 28/29 | 494/495 | 0 |
| 30 unseen notes (seed 77) | 28/29 | 461/463 | 0 |

One of each 30 notes is a scan without text and is not counted in the fields.

**Limits of these numbers:** all notes are generated from the same five layouts,
so the unseen set has new values but not new layouts. Real notes will be harder.

## Layout

- `src/inboxsumm/`: the app
- `tools/`: sample generator and evaluation
- `tests/`: unit tests and 30 made-up notes with correct values
- `docs/`: specification, progress, AI log, results
