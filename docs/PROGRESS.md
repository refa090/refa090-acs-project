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
| 11 Jan: accuracy on 50 notes, report, demo | measured on 55 generated notes, report and demo not started |

## 14 Dec 2026, session 1, after the checkpoint version

Asked why two fields were wrong and how to improve that. A harder set showed the
checks were too weak: 10 of 25 notes were accepted with wrong values, mostly a
quantity stored as a price. Now each value is checked against its label or column,
rejected values are removed, and the buyer is never accepted as the supplier.

## Next

1. Read a test mailbox over IMAP. The password comes from an environment variable, never from the repository.
2. Excel export.
3. Accept or correct a note from the review list.
4. Layouts made by somebody else, or real anonymised notes.
5. Report in the ERK template.

## Known problems

- On tables without a price column the model often puts the quantity under price. The checks catch it, but a person has to fix the note.
- On long tables (about 30 rows) the model sometimes skips or mixes rows. The checks catch a skipped row.
- A table whose quantity heading is not recognised always goes to review.
- The supplier is checked against our own name and field labels. Any other company printed on the page would be accepted.
- Units are only checked for being present.
- Scans have no text layer and always go to review.
