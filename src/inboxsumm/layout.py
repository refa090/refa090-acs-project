"""Find out which label or column heading a printed value belongs to.

Works on the layout text from pdftext.py, where columns keep their position.
"""

import re
from datetime import date

MONTHS = {}
for _i, _names in enumerate([
        "januar january", "februar february", "marec march", "april", "maj may", "junij june",
        "julij july", "avgust august", "september", "oktober october", "november",
        "december"], 1):
    for _n in _names.split():
        MONTHS[_n] = _i

_DATE = re.compile(r"\b(?:(\d{4})-(\d{2})-(\d{2})|(\d{1,2})\.\s*(\d{1,2})\.\s*(\d{4})"
                   r"|(\d{1,2})\.?\s+([^\W\d]+)\s+(\d{4}))\b")
_ORDER = r"naročil\w*|order"
_LABEL = re.compile(rf"(?P<order>{_ORDER})|dobav\w*|izda\w*|odprem\w*|delivery|note|issued", re.I)
_QTY = re.compile(r"(kol\b|količina|qty|quantity)", re.I)
_PRICE = re.compile(r"(cena|unit price|price)", re.I)


def squash(s):
    return re.sub(r"\s+", " ", s).strip().casefold()


def find_dates(line):
    """Every date in a line as (ISO string, start position)."""
    out = []
    for m in _DATE.finditer(line):
        y1, m1, d1, d2, m2, y2, d3, name, y3 = m.groups()
        if name and name.lower() not in MONTHS:
            continue
        y, mo, d = (y1, m1, d1) if y1 else (y2, m2, d2) if y2 else (y3, MONTHS[name.lower()], d3)
        try:
            out.append((date(int(y), int(mo), int(d)).isoformat(), m.start()))
        except ValueError:
            pass
    return out


def numbers_in(text):
    """Every number printed in the text, read as Slovenian (1.234,5) and English (1,234.5).

    A separator can mean thousands only in front of exactly three digits, so 2,5 is never 25.
    """
    out = set()
    for tok in re.findall(r"\d[\d.,]*", text):
        tok = tok.rstrip(".,")
        for thousands, decimal in ((".", ","), (",", ".")):
            t, d = re.escape(thousands), re.escape(decimal)
            if re.fullmatch(rf"(\d+|\d{{1,3}}({t}\d{{3}})+)({d}\d+)?", tok):
                out.add(round(float(tok.replace(thousands, "").replace(decimal, ".")), 4))
    return out


def segments(line):
    """Split a line into (start, text) where two or more spaces separate columns."""
    return [(m.start(), m.group()) for m in re.finditer(r"\S+(?: \S+)*", line)]


def _nearest(heads, start, text):
    end = start + len(text)
    return min(heads, key=lambda h: min(abs(h[0] - start), abs(h[0] + len(h[1]) - end)))


def _is_order(lines, i, start):
    """True if the value at lines[i][start] is labelled as order data."""
    labels = list(_LABEL.finditer(lines[i][:start]))
    if labels:
        return bool(labels[-1].group("order"))
    for above in reversed(lines[:i]):  # no label on this line: look at the heading above
        if above.strip():
            heading = _nearest(segments(above), start, "")[1]
            return bool(re.search(_ORDER, heading, re.I))
    return False


def date_places(text, iso):
    """For every place where the date is printed: is it an order date?"""
    lines = text.splitlines()
    return [_is_order(lines, i, pos) for i, line in enumerate(lines)
            for found, pos in find_dates(line) if found == iso]


def number_places(text, number):
    """For every place where the note number is printed: is it an order number?"""
    lines = text.splitlines()
    pattern = re.compile(r"(?<!\w)" + re.escape(number.strip()) + r"(?!\w)", re.I)
    return [_is_order(lines, i, m.start()) for i, line in enumerate(lines)
            for m in pattern.finditer(line)]


def table_rows(text):
    """Rows of the item table as dicts: line, kolicina, cena (printed text or None).

    Returns None if no heading for the quantity column is recognised.
    """
    heads, rows = None, []
    for line in text.splitlines():
        segs = segments(line)
        if len(segs) >= 3 and any(_QTY.match(t) for _, t in segs):
            heads = segs
            continue
        if not heads or len(segs) < 3:
            continue
        row = {"line": squash(line), "kolicina": None, "cena": None}
        for start, t in segs:
            heading = _nearest(heads, start, t)[1]
            if re.match(r"\d", t):
                if _QTY.match(heading):
                    row["kolicina"] = t
                elif _PRICE.match(heading):
                    row["cena"] = t
        rows.append(row)
    return rows if heads else None
