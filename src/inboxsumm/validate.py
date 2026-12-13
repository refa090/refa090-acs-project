"""Plain-code checks of what the model returned. No model is involved here."""

import re
from datetime import date

MONTHS = {}
for _i, _names in enumerate([
        "januar january", "februar february", "marec march", "april", "maj may", "junij june",
        "julij july", "avgust august", "september", "oktober october", "november",
        "december"], 1):
    for _n in _names.split():
        MONTHS[_n] = _i


def _squash(s):
    return re.sub(r"\s+", " ", s).strip().casefold()


def dates_in(text):
    """Every date printed in the text, as ISO strings."""
    found = re.findall(r"\b(\d{4})-(\d{2})-(\d{2})\b", text)
    found += [(y, m, d) for d, m, y in re.findall(r"\b(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})\b", text)]
    for d, m, y in re.findall(r"\b(\d{1,2})\.?\s+([^\W\d]+)\s+(\d{4})\b", text):
        if m.lower() in MONTHS:
            found.append((y, MONTHS[m.lower()], d))
    out = set()
    for y, m, d in found:
        try:
            out.add(date(int(y), int(m), int(d)).isoformat())
        except ValueError:
            pass
    return out


def numbers_in(text):
    """Every number printed in the text, read with both decimal styles."""
    out = set()
    for tok in re.findall(r"\d[\d.,]*", text):
        tok = tok.rstrip(".,")
        for t in (tok.replace(".", "").replace(",", "."), tok.replace(",", "")):
            try:
                out.add(round(float(t), 4))
            except ValueError:
                pass
    return out


def check(note, text):
    """Return the reasons why a person should look at this note (empty = fine)."""
    reasons = []
    flat = _squash(text)
    numbers = numbers_in(text)

    for field in ("stevilka", "datum", "dobavitelj"):
        if not (note.get(field) or "").strip():
            reasons.append(f"manjka {field}")

    for field in ("stevilka", "dobavitelj"):
        value = _squash(note.get(field) or "")
        if value and value not in flat:
            reasons.append(f"{field} ni v besedilu")
    number = _squash(note.get("stevilka") or "")
    if number and not re.search(r"\d", number):
        reasons.append("stevilka nima nobene števke")
    # Same line only: in a table the heading above a value belongs to another column.
    order = re.compile(r"(naročil\w*|order)[\s:.]*" + re.escape(number) + r"(?!\w)")
    if number and any(order.search(_squash(line)) for line in text.splitlines()):
        reasons.append("stevilka je številka naročila")
    if note.get("datum") and note["datum"] not in dates_in(text):
        reasons.append("datum ni v besedilu")

    items = note.get("postavke") or []
    if not items:
        reasons.append("ni postavk")
    for i, p in enumerate(items, 1):
        if not p.get("artikel") or _squash(p["artikel"]) not in flat:
            reasons.append(f"postavka {i}: artikel ni v besedilu")
        if not p.get("enota"):
            reasons.append(f"postavka {i}: manjka enota")
        qty = p.get("kolicina")
        if qty is None or qty <= 0:
            reasons.append(f"postavka {i}: neveljavna količina")
        elif round(qty, 4) not in numbers:
            reasons.append(f"postavka {i}: količina ni v besedilu")
        if p.get("cena") is not None and round(p["cena"], 4) not in numbers:
            reasons.append(f"postavka {i}: cena ni v besedilu")

    # The printed total catches swapped columns and skipped rows.
    total = note.get("skupaj")
    if total is not None and items:
        if any(p.get("cena") is None or p.get("kolicina") is None for p in items):
            reasons.append("skupaj je naveden, manjkajo pa cene ali količine")
        elif abs(sum(p["cena"] * p["kolicina"] for p in items) - total) > 0.01 * len(items) + 0.005:
            reasons.append("vsota postavk se ne ujema s skupnim zneskom")
    return reasons
