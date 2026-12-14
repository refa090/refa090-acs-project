# InboxSumm specification

Suppliers email delivery notes (dobavnice) as PDF attachments and somebody
retypes them into a database. InboxSumm reads the email, lets a local language
model extract the fields, checks the result with plain code and stores it in
SQLite. No document leaves the computer.

## Scope, taken from the pitch of 16 Nov 2026

| Pitch milestone | Content |
|---|---|
| 23 Nov | repository, DB schema, 30 test notes |
| 13 Dec | full email -> DB pipeline |
| 21 Dec | line items, review list, Excel export |
| 11 Jan | accuracy on 50 notes, report, demo |

## Pipeline

1. `mail.py`: read emails and take out PDF attachments. Input is a folder of
   `.eml` files. Reading a live mailbox over IMAP is not built yet.
2. `pdftext.py`: extract the text layer. A PDF without text is not guessed at.
3. `extract.py`: the model returns JSON that must follow a fixed schema.
4. `validate.py` and `layout.py`: plain code checks the JSON. The model never decides whether
   its own answer is correct.
5. `db.py`: write the note and its line items in one transaction.

## Rules

- A note gets status `ok` only if every check passes, otherwise `pregled`
  (review) with the reasons written down.
- Every extracted value must be found in the PDF text. A value that is not there
  was invented by the model.
- It must also stand under the right label: not next to "naročilo" (order), and
  quantity and price in their own table columns.
- A rejected value is removed from the note and kept in the reason. Code never
  puts another value in its place.
- The same supplier and note number is stored once.
- Missing values stay empty. They are never filled in.
- Test data is made up. No real company or delivery note is in this repository.

## Database

- `dobavnice`: stevilka, datum (ISO), dobavitelj, vir (email/file), status, razlogi
- `postavke`: dobavnica_id, artikel, kolicina, enota, cena (empty if not printed)
