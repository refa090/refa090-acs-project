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
| G3 | A note with a wrong or missing value is never accepted silently | "accepted with a wrong value" is 0 | 0 of 55 new notes |
| G4 | Doubtful notes are listed with a reason | `inboxsumm review` | works, cannot be corrected in the app yet |
| G5 | Accepted notes can be exported to Excel | open the file | not started |
| G6 | Accuracy is reported per field on 50 labelled notes | `docs/results/` | measured on 55 new generated notes, no real ones |

## Agentic stack

| Tool | Model (pinned tag) | What it did |
|---|---|---|
| Claude Code | `claude-opus-5-5` | wrote, ran and fixed the code, tests and documents |
| Ollama 0.40.22 | `qwen3:8b-q4_K_M` (ID `500a1f067a9f`) | part of the app: extracts the fields |
| Ollama 0.40.22 | `qwen3.8:27b-mtp-q4_K_M` (ID `22130167c4c2`) | compared with the model above, optional in the app |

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
.\.venv\Scripts\python.exe -m inboxsumm run tests/samples --company "Kupec Primer d.o.o."   # 30 emails, about 2 minutes on an RTX 5070 Ti
.\.venv\Scripts\python.exe -m inboxsumm list                # accepted notes with line items
.\.venv\Scripts\python.exe -m inboxsumm review              # notes that need a person, with reasons
```

Pick the model. The app remembers it and never switches on its own:

```powershell
ollama pull qwen3.8:27b-mtp-q4_K_M                          # once, 17 GB
.\.venv\Scripts\python.exe -m inboxsumm model 27b           # or 8b, the default
.\.venv\Scripts\python.exe -m inboxsumm model               # show the current one
```

`run ... --model 8b` or `--model 27b` changes it for one run only.

`--company` is our own name, so the app never takes the buyer for the supplier.
A second `run` skips what is already stored. The database is `data/inboxsumm.db`.

Tests and accuracy:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe tools/evaluate.py data/inboxsumm.db
```

## Results so far

Final comparison on 55 new notes, run once after the code was frozen:

| Notes | Version | Fields right | Sent to review | Accepted with a wrong value |
|---|---|---|---|---|
| 30, known layouts (seed 501) | checkpoint | 522/523 | 3 | 0 |
| 30, known layouts (seed 501) | current | 523/523 | 3 | 0 |
| 25, harder layouts (seed 502) | checkpoint | 597/907 | 8 | **10** |
| 25, harder layouts (seed 502) | current | 877/907 | 13 | **0** |

In the harder set 10 notes are faulty on purpose, so 3 of the 13 reviews were
not needed. "Checkpoint" is the git tag `checkpoint-2026-12-14`. All runs,
including the earlier ones, are in `docs/results/`.

### A larger model

The same 55 notes, code and checks, 14 Dec 2026, RTX 5070 Ti with 16 GB:

| | `qwen3:8b-q4_K_M` (default) | `qwen3.8:27b-mtp-q4_K_M` |
|---|---|---|
| Fields right, 25 harder notes | 877/907 | 906/907 |
| Harder notes sent to review (10 had to be) | 13 | 10 |
| Accepted with a wrong value, 55 notes | 0 | 0 |
| Time for 55 notes, with loading | 178 s | 639 s |
| Where it runs | GPU only | 76 % GPU, 24 % CPU |

Details (in Slovenian): `docs/PRIMERJAVA_MODELOV.md`.

**Limits of these numbers:**

- Fields are compared after the checks. A rejected value is empty, so it counts
  as right only if the note really has no such value.
- The current version is told our own company name, the checkpoint version had no such option.
- The notes are generated. The new ones have new values, but the same ten layouts
  the checks were written for. Real notes will be harder.

## Layout

- `src/inboxsumm/`: the app
- `tools/`: two sample generators and evaluation
- `tests/`: unit tests, 30 made-up notes and 25 harder ones, with correct values
- `docs/`: specification, progress, AI log, results
