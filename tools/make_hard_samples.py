"""Generate 25 harder made-up notes: five new layouts, ten notes faulty on purpose.

The layouts differ from make_samples.py: order data comes first, the buyer is
more visible than the supplier, columns are in another order, a note has two pages.
Run: python tools/make_hard_samples.py [--out DIR] [--seed N]
"""

import argparse
import io
import json
import random
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from make_samples import qty_text, register_fonts, sl_num, write_mail

OUT = Path(__file__).resolve().parent.parent / "tests" / "samples_hard"
BUYER = "Kupec Primer d.o.o."
SUPPLIERS = [
    {"name": "Domišljijske Barve d.o.o.", "mail": "barve", "layout": "order_first", "prices": True},
    {"name": "Neobstoječa Kmetija Škrjanec", "mail": "kmetija", "layout": "letter", "prices": False},
    {"name": "Prazna Polica d.o.o.", "mail": "polica", "layout": "footer", "prices": True},
    {"name": "Fiktivni Servis Žagar s.p.", "mail": "servis", "layout": "qty_first", "prices": True},
    {"name": "Papirnati Zmaj d.d.", "mail": "zmaj", "layout": "two_pages", "prices": False},
]
ARTICLES = {
    "barve": [("Barva bela 10 l", "kos"), ("Razredčilo 0,5 l", "kos"), ("Čopič 50 mm", "kos"), ("Lak mat", "l"), ("Kit za les", "kg")],
    "kmetija": [("Krompir pozni", "kg"), ("Čebula rdeča", "kg"), ("Jajca M 10/1", "pak"), ("Med cvetlični 900 g", "kos"), ("Korenje", "kg")],
    "polica": [("Polica hrast 80x20", "kos"), ("Nosilec kovinski", "par"), ("Vložek 6 mm", "pak"), ("Robni trak", "m"), ("Plošča iverna 18", "m2")],
    "servis": [("Filter olja F-12", "kos"), ("Olje 5W-30", "l"), ("Zavorne ploščice", "komplet"), ("Delo mehanika", "ura"), ("Tesnilo 22x3", "kos")],
    "zmaj": [(f"Zvezek A{a} {k}", "kos") for a in (4, 5) for k in ("črte", "karo", "brez")]
            + [(f"Svinčnik {h}", "pak") for h in ("HB", "2B", "4B", "H", "2H")]
            + [(f"Mapa {b}", "kos") for b in ("rdeča", "modra", "zelena", "črna", "bela", "rumena")]
            + [(f"Kuverta {v}", "pak") for v in ("A4", "B5", "C5", "C6", "DL")]
            + [(f"Flomaster {b}", "kos") for b in ("rdeč", "moder", "zelen", "črn", "vijoličen", "siv", "oranžen", "rjav")],
}
FAULTS = {1: "stevilka", 5: "datum", 7: "kolicina", 8: "dobavitelj", 10: "stevilka",
          12: "skupaj", 16: "datum", 18: "skupaj", 22: "dobavitelj", 24: "kolicina"}


def dots(d, sep=". "):
    return f"{d.day}.{sep[1:]}{d.month}.{sep[1:]}{d.year}"


def make_note(i, rnd):
    s = SUPPLIERS[i % 5]
    day = date(2026, 9, 1) + timedelta(days=rnd.randrange(100))
    number = {
        "order_first": f"{rnd.randrange(10000, 99999)}",
        "letter": f"K-{rnd.randrange(10, 99)}/2026",
        "footer": f"PP{day:%y%m}.{rnd.randrange(100, 999)}",
        "qty_first": f"2026/{rnd.randrange(100, 999)}/D",
        "two_pages": f"ZM-{rnd.randrange(1000, 9999)}-B",
    }[s["layout"]]
    count = rnd.randrange(24, 31) if s["layout"] == "two_pages" else rnd.randrange(2, 6)
    items = []
    for name, unit in rnd.sample(ARTICLES[s["mail"]], count):
        qty = round(rnd.uniform(0.5, 40), 1) if unit in ("kg", "l", "m", "m2", "ura") else float(rnd.randrange(1, 50))
        items.append({"artikel": name, "kolicina": qty, "enota": unit,
                      "cena": round(rnd.uniform(0.5, 120), 2) if s["prices"] else None})
    return s, {"stevilka": number, "datum": day.isoformat(), "dobavitelj": s["name"], "postavke": items}


def draw(s, note, rnd, fault):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    h = A4[1]
    d = date.fromisoformat(note["datum"])
    od = d - timedelta(days=rnd.randrange(2, 20))
    order = f"{rnd.randrange(10000, 99999)}"
    no = "" if fault == "stevilka" else note["stevilka"]
    name = "" if fault == "dobavitelj" else s["name"]

    def text(x, y, t, size=10, bold=False):
        c.setFont("ArialB" if bold else "Arial", size)
        c.drawString(x, y, t)

    lay = s["layout"]
    day = "" if fault == "datum" else dots(d)
    if lay == "order_first":
        text(50, h - 55, name, 13, True)
        for k, (label, value) in enumerate([("Št. naročila", order), ("Datum naročila", dots(od)),
                                            ("Št. dobavnice", no), ("Datum dobave", day)]):
            text(50 + k * 125, h - 95, label, 9)
            text(50 + k * 125, h - 110, value, 10, True)
        text(50, h - 140, f"Kupec: {BUYER}")
    elif lay == "letter":
        text(50, h - 55, BUYER)
        text(50, h - 70, "Poskusna ulica 7, 1000 Ljubljana")
        text(50, h - 105, f"Na podlagi vašega naročila {order} z dne {dots(od)} smo vam dobavili spodnje blago.")
        text(50, h - 120, f"Dobava je bila opravljena {day}. Dokument: dobavnica {no}")
        text(50, h - 135, f"Pošiljatelj: {name}")
    elif lay == "footer":
        text(50, h - 60, BUYER, 18, True)
        text(50, h - 80, "Poskusna ulica 7, 1000 Ljubljana")
        text(330, h - 60, f"Dobavnica: {no}", 11, True)
        text(330, h - 76, f"Datum izdaje: {day}")
        text(330, h - 92, f"Vaše naročilo: {order} / {dots(od)}")
        text(50, 50, f"{name}, Neznana pot 3, 3000 Celje, www.polica.example", 8)
    elif lay == "qty_first":
        text(50, h - 55, "DOBAVNICA / DELIVERY NOTE", 14, True)
        text(50, h - 80, f"Naročilo / Order: {order}     {dots(od)}")
        text(50, h - 95, f"Dobavnica / Note: {no}")
        text(50, h - 110, f"Datum / Date: {day}")
        text(50, h - 125, f"Izdajatelj / Issuer: {name}")
        text(50, h - 140, f"Prejemnik / Consignee: {BUYER}")
    else:
        text(50, h - 55, name, 12, True)
        text(50, h - 80, f"DOBAVNICA {no}", 14, True)
        text(50, h - 100, f"Izdano: {day}   Naročilo št. {order} z dne {dots(od)}")
        text(50, h - 115, f"Prejemnik: {BUYER}")

    if lay == "qty_first":
        heads = ["Kol.", "EM", "Šifra", "Naziv", "Cena/EM", "Vrednost"]
        xs = [50, 100, 160, 230, 400, 480]
    else:
        heads = ["Z.", "Šifra", "Naziv blaga", "EM", "Kol."] + (["Cena/EM", "Vrednost"] if s["prices"] else [])
        xs = [50, 75, 135, 310, 360, 410, 480]
    y = h - 180

    def header():
        for x, t in zip(xs, heads):
            text(x, y, t, 9, True)

    header()
    total = 0
    for k, p in enumerate(note["postavke"], 1):
        y -= 25
        if y < 120:
            text(50, 70, "Stran 1", 8)
            c.showPage()
            y = h - 60
            header()
            y -= 25
        q = p["kolicina"]
        qty = "" if fault == "kolicina" and k == 2 else qty_text(q, False)
        code = str(rnd.randrange(1000, 9999))
        row = [str(k), code, p["artikel"], p["enota"], qty]
        if lay == "qty_first":
            row = [qty, p["enota"], code, p["artikel"]]
        if s["prices"]:
            amount = round(q * p["cena"], 2)
            total += amount
            row += [sl_num(p["cena"]), sl_num(amount)]
        for x, t in zip(xs, row):
            text(x, y, t)
    if s["prices"]:
        if fault == "skupaj":
            total += 10
        text(400, y - 30, f"Skupaj: {sl_num(total)} EUR", 10, True)
    c.save()
    return buf.getvalue()


def main(out, seed):
    register_fonts()
    out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(seed)
    truth = {}
    for i in range(25):
        s, note = make_note(i, rnd)
        fault = FAULTS.get(i)
        pdf = draw(s, note, rnd, fault)
        if fault == "kolicina":
            note["postavke"][1]["kolicina"] = None
        elif fault in ("stevilka", "datum", "dobavitelj"):
            note[fault] = None
        name = f"h{i + 1:02d}_{s['mail']}"
        write_mail(out, name, s["mail"], "Dobavnica", pdf)
        truth[f"{name}.eml/{name}.pdf"] = {**note, "napaka": fault,
                                           "pricakovan_status": "pregled" if fault else "ok",
                                           "ima_besedilo": True}
    (out / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(truth)} notes written to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--seed", type=int, default=2027)
    a = ap.parse_args()
    main(a.out, a.seed)
