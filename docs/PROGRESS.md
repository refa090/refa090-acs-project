# Progress

State file: read this first in every new agent session, update it at the end.

## 14 Dec 2026, session 1

Coding started today, later than the pitch planned (23 Nov).

| Pitch milestone | State |
|---|---|
| 23 Nov: repository, DB schema, 30 test notes | done late, on 14 Dec |
| 13 Dec: full email -> DB pipeline | works from `.eml` files, IMAP missing |
| 21 Dec: line items | done |
| 21 Dec: review list | listing works, correcting a note does not |
| 21 Dec: Excel export | not started |
| 11 Jan: accuracy on 50 notes, report, demo | not started |

## Next

1. Read a test mailbox over IMAP. The password comes from an environment variable, never from the repository.
2. Excel export.
3. Accept or correct a note from the review list.
4. New layouts the prompt was not tuned on, up to 50 notes.
5. Report in the ERK template.

## Known problems

- With no number on the note, the model returns the label "DOBAVNICA št." instead of null. The check catches it.
- With no date, the model invented one (2026-01-13). The check catches it.
- If the model picked the order date or, in a table layout, the order number, the checks would not notice, because both are really printed on the page.
- Scans have no text layer and always go to review.
