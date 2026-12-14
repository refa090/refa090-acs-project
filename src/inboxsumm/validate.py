"""Plain-code checks of what the model returned. No model is involved here.

A value that fails its own check is removed, so the database never holds a value
known to be wrong. The reason keeps what the model said. Nothing is corrected.
"""

import copy
import re

from .layout import date_places, find_dates, number_places, numbers_in, squash, table_rows

# Words that name a field. The model sometimes returns the label instead of the value.
LABELS = {"dobavitelj", "izdajatelj", "pošiljatelj", "kupec", "prejemnik", "naslovnik",
          "supplier", "issuer", "seller", "consignee", "buyer"}


def review(note, text, company=None):
    """Return (note without the rejected values, reasons). No reasons = accept."""
    note = copy.deepcopy(note)
    reasons = []
    flat = squash(text)

    def reject(where, key, why):
        reasons.append(f"{why} (model: {where[key]})")
        where[key] = None

    for field in ("stevilka", "datum", "dobavitelj"):
        if not (note.get(field) or "").strip():
            note[field] = None
            reasons.append(f"manjka {field}")

    number = note["stevilka"]
    if number:
        places = number_places(text, number)
        if not re.search(r"\d", number):
            reject(note, "stevilka", "stevilka nima nobene števke")
        elif find_dates(number):
            reject(note, "stevilka", "stevilka je datum")
        elif not places:
            reject(note, "stevilka", "stevilka ni v besedilu")
        elif all(places):
            reject(note, "stevilka", "stevilka je številka naročila")

    if note["datum"]:
        places = date_places(text, note["datum"])
        if not places:
            reject(note, "datum", "datum ni v besedilu")
        elif all(places):
            reject(note, "datum", "datum je datum naročila")

    supplier = squash(note["dobavitelj"] or "")
    if supplier:
        if supplier not in flat:
            reject(note, "dobavitelj", "dobavitelj ni v besedilu")
        elif set(re.findall(r"\w+", supplier)) <= LABELS:
            reject(note, "dobavitelj", "dobavitelj je samo napis")
        elif re.search(r"\b\d{4}\b|www\.|@", supplier):
            reasons.append("dobavitelj vsebuje tudi naslov")
        elif company and squash(company) in supplier:
            reject(note, "dobavitelj", "dobavitelj je naše podjetje")

    items = note.get("postavke") or []
    if not items:
        reasons.append("ni postavk")
    rows = table_rows(text)
    if rows is None and items:
        reasons.append("stolpec količine ni prepoznan")
    free = list(rows or [])
    for i, p in enumerate(items, 1):
        name = squash(p.get("artikel") or "")
        if not name or name not in flat:
            reject(p, "artikel", f"postavka {i}: artikel ni v besedilu")
        if not p.get("enota"):
            reasons.append(f"postavka {i}: manjka enota")
        row = next((r for r in free if name and name in r["line"]), None)
        if row:
            free.remove(row)
        elif rows is not None:
            reasons.append(f"postavka {i}: vrstica v tabeli ni najdena")
        for key, label in (("kolicina", "količina"), ("cena", "cena")):
            value = p.get(key)
            if value is None:
                if key == "kolicina" or (row and row["cena"]):
                    reasons.append(f"postavka {i}: manjka {label}")
            elif key == "kolicina" and value <= 0:
                reject(p, key, f"postavka {i}: neveljavna količina")
            elif row and round(value, 4) not in numbers_in(row[key] or ""):
                reject(p, key, f"postavka {i}: {label} ni v svojem stolpcu")
            elif not row and round(value, 4) not in numbers_in(text):
                reject(p, key, f"postavka {i}: {label} ni v besedilu")
    skipped = sum(1 for r in free if r["kolicina"])
    if skipped:
        reasons.append(f"izpuščene vrstice tabele: {skipped}")

    # The printed total catches mistakes in the document itself.
    total = note.get("skupaj")
    priced = [p for p in items if p.get("cena") is not None and p.get("kolicina") is not None]
    if total is not None and priced and len(priced) == len(items):
        if abs(sum(p["cena"] * p["kolicina"] for p in items) - total) > 0.01 * len(items) + 0.005:
            reasons.append(f"vsota postavk se ne ujema s skupnim zneskom (model: {total})")
    return note, reasons


def check(note, text, company=None):
    """Only the reasons, see review()."""
    return review(note, text, company)[1]
