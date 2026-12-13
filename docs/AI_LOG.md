# AI-use log

Source for the AI-use declaration in the report. One row per piece of work.

## Models

| Model (pinned tag) | Tool | Dates | Role |
|---|---|---|---|
| `claude-opus-5-5` | Claude Code (desktop app) | 14 Dec 2026 | wrote all code, tests and documents in this repository so far |
| `qwen3:8b-q4_K_M` | Ollama 0.40.22 | 14 Dec 2026 | runs inside the app, extracts fields; wrote no code |

The student also used Claude to prepare the pitch slide in November 2026.

## Session 1, 14 Dec 2026

**Decided by the student:** the topic (delivery notes from email), SQL as the
storage, a local Ollama model, asking for a written plan before any
installation, and having the plan checked against the course instructions.

**Prompts (translated from Slovenian):** "write me a plan of what you will do,
according to the instructions and prerequisites"; "did you take the instructions
from the start of the chat into account"; "you will now do InboxSumm, go through
all the PDFs in the folder and check that you have not forgotten anything".

| Part | How it was verified before the commit |
|---|---|
| DB schema | 3 unit tests |
| 30 generated notes | generated twice with identical hashes; extracted text of 8 notes read |
| Email and PDF reading | same text check |
| Extraction prompt | run on 30 notes and compared with the correct values |
| Checks | unit tests, then runs 2 and 3; run 2 exposed a false accept, which got its own test |
| Accuracy | one run on 30 unseen notes, no changes afterwards |

**Reviewed by the student:** not yet. Fill in what you read, what you changed
and what you rejected.
