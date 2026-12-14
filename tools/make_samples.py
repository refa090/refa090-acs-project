"""Generate 30 made-up delivery notes as emails, with the correct values next to them.

Every company, article and number is invented. The same seed gives the same notes.
Run: python tools/make_samples.py
"""

import argparse
import io
import json
import random
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parent.parent / "tests" / "samples"
FONT_DIR = Path("C:/Windows/Fonts")
MONTHS = ["januar", "februar", "marec", "april", "maj", "junij", "julij",
          "avgust", "september", "oktober", "november", "december"]

# Each supplier has its own layout, date style and number style.
SUPPLIERS = [
    {"name": "Izmišljeni Gradbinec d.o.o.", "mail": "gradbinec", "layout": "classic", "prices": True},
    {"name": "Testna Pekarna Žitko s.p.", "mail": "pekarna", "layout": "short", "prices": False},
    {"name": "Vzorčna Elektronika d.d.", "mail": "elektronika", "layout": "columns", "prices": True},
    {"name": "Sample Paper Supplies Ltd.", "mail": "paper", "layout": "english", "prices": True},
    {"name": "Namišljeno Sadje Čebašek d.o.o.", "mail": "sadje", "layout": "long", "prices": False},
]
ARTICLES = {
    "gradbinec": [("Cement 25 kg", "vreča"), ("Vijak M8x40", "kos"), ("Mivka 0-4 mm", "t"), ("Gradbena folija", "m2"), ("Opečni zidak 29x19", "kos")],
    "pekarna": [("Beli kruh 1 kg", "kos"), ("Pšenična moka T500", "kg"), ("Žemlja", "kos"), ("Maslo 82 %", "kg"), ("Kvas sveži", "kg")],
    "elektronika": [("Kabel HDMI 2 m", "kos"), ("Napajalnik 12 V 5 A", "kos"), ("Žica za povezave", "m"), ("Razdelilnik 6x", "kos"), ("Senzor temperature TX-3", "kos")],
    "paper": [("Copy paper A4 80 g", "box"), ("Envelopes C5", "pack"), ("Folder blue", "pcs"), ("Toner TN-210", "pcs"), ("Label roll 50x30", "roll")],
    "sadje": [("Jabolka Idared", "kg"), ("Hruške Viljamovka", "kg"), ("Češnje", "kg"), ("Sok jabolčni 1 l", "kos"), ("Zaboj lesen", "kos")],
}


def sl_num(x, places=2):
    """1234.5 -> 1.234,50"""
    return f"{x:,.{places}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def qty_text(q, english):
    if q == int(q):
        return str(int(q))
    return str(q) if english else str(q).replace(".", ",")


def make_note(i, rnd):
    s = SUPPLIERS[i % len(SUPPLIERS)]
    day = date(2026, 10, 1) + timedelta(days=rnd.randrange(70))
    number = {
        "classic": f"DOB-2026-{rnd.randrange(100, 999)}",
        "short": f"{rnd.randrange(1000, 9999)}/26",
        "columns": f"26-{rnd.randrange(10000, 99999)}",
        "english": f"DN{rnd.randrange(100000, 999999)}",
        "long": f"S{rnd.randrange(100, 999)}-{day.month:02d}",
    }[s["layout"]]
    items = []
    for name, unit in rnd.sample(ARTICLES[s["mail"]], rnd.randrange(2, 6)):
        whole = unit not in ("kg", "t", "m", "m2")
        qty = float(rnd.randrange(1, 60)) if whole else round(rnd.uniform(0.5, 80), 1)
        price = round(rnd.uniform(0.4, 90), 2) if s["prices"] else None
        items.append({"artikel": name, "kolicina": qty, "enota": unit, "cena": price})
    return s, {"stevilka": number, "datum": day.isoformat(), "dobavitelj": s["name"], "postavke": items}


def draw(s, note, rnd, hide=()):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    w, h = A4
    en = s["layout"] == "english"
    d = date.fromisoformat(note["datum"])
    order = f"N-{rnd.randrange(1000, 9999)}"          # distractor: order number
    order_day = d - timedelta(days=rnd.randrange(2, 9))  # distractor: order date
    number = "" if "stevilka" in hide else note["stevilka"]
    dates = {
        "classic": f"{d.day}. {d.month}. {d.year}", "short": d.strftime("%d.%m.%Y"),
        "columns": d.isoformat(), "english": d.strftime("%d %B %Y"),
        "long": f"{d.day}. {MONTHS[d.month - 1]} {d.year}",
    }
    day = "" if "datum" in hide else dates[s["layout"]]

    def text(x, y, t, size=10, bold=False):
        c.setFont("ArialB" if bold else "Arial", size)
        c.drawString(x, y, t)

    buyer = "Kupec Primer d.o.o., Poskusna ulica 7, 1000 Ljubljana"
    if s["layout"] == "classic":
        text(50, h - 60, s["name"], 15, True)
        text(50, h - 76, "Izmišljena cesta 1, 2000 Maribor")
        text(50, h - 120, f"DOBAVNICA št. {number}", 14, True)
        text(50, h - 140, f"Datum dobave: {day}")
        text(50, h - 155, f"Naročilo: {order} z dne {order_day.day}. {order_day.month}. {order_day.year}")
        text(50, h - 180, f"Prejemnik: {buyer}")
    elif s["layout"] == "short":
        text(50, h - 60, f"Dobavnica {number}", 16, True)
        text(400, h - 60, day)
        text(50, h - 90, f"Izdal: {s['name']}")
        text(50, h - 105, f"Za: {buyer}")
    elif s["layout"] == "columns":
        text(50, h - 60, "DOBAVNICA", 18, True)
        for k, (label, value) in enumerate([("Št. dokumenta", number), ("Datum", day),
                                            ("Št. naročila", order), ("Datum naročila", order_day.isoformat())]):
            text(50 + k * 125, h - 95, label, 8)
            text(50 + k * 125, h - 110, value, 10, True)
        text(50, h - 140, "Dobavitelj", 8)
        text(50, h - 154, s["name"])
        text(300, h - 140, "Kupec", 8)
        text(300, h - 154, "Kupec Primer d.o.o.")
    elif en:
        text(50, h - 60, s["name"], 15, True)
        text(380, h - 60, "DELIVERY NOTE", 14, True)
        text(380, h - 80, f"No.: {number}")
        text(380, h - 95, f"Date: {day}")
        text(380, h - 110, f"Your order: {order}")
        text(50, h - 110, "Deliver to: Kupec Primer d.o.o.")
    else:
        text(50, h - 60, s["name"], 12, True)
        text(50, h - 90, f"Spremni dokument - dobavnica številka {number}", 12)
        text(50, h - 110, f"Blago je bilo odpremljeno dne {day} po naročilu {order}.")
        text(50, h - 125, f"Naslovnik: {buyer}")

    heads = ["No", "Description", "Qty", "Unit", "Unit price", "Amount"] if en else \
            ["Z.", "Artikel", "Količina", "EM", "Cena", "Znesek"]
    if not s["prices"]:
        heads = heads[:4]
    xs = [50, 80, 290, 350, 410, 480]
    y = h - 215
    for x, t in zip(xs, heads):
        text(x, y, t, 9, True)
    c.line(50, y - 5, 545, y - 5)
    total = 0
    for k, p in enumerate(note["postavke"], 1):
        y -= 20
        row = [str(k), p["artikel"], qty_text(p["kolicina"], en), p["enota"]]
        if s["prices"]:
            amount = round(p["kolicina"] * p["cena"], 2)
            total += amount
            row += [f"{p['cena']:.2f}", f"{amount:,.2f}"] if en else [sl_num(p["cena"]), sl_num(amount)]
        for x, t in zip(xs, row):
            text(x, y, t)
    if s["prices"]:
        text(410, y - 30, f"Total: {total:,.2f} EUR" if en else f"Skupaj: {sl_num(total)} EUR", 10, True)
    text(50, 80, "Goods received by: ________________" if en else "Blago prevzel: ________________")
    c.save()
    return buf.getvalue()


def scanned(note):
    """A PDF that holds only a picture, like a scan: it has no text layer."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (800, 400), "white")
    ImageDraw.Draw(img).text((40, 40), f"DOBAVNICA {note['stevilka']}", fill="black")
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    c.drawImage(ImageReader(img), 40, 500, 500, 250)
    c.save()
    return buf.getvalue()


def register_fonts():
    pdfmetrics.registerFont(TTFont("Arial", FONT_DIR / "arial.ttf"))
    pdfmetrics.registerFont(TTFont("ArialB", FONT_DIR / "arialbd.ttf"))


def write_mail(out, name, sender, subject, pdf):
    msg = EmailMessage()
    msg["From"] = f"dobava@{sender}.example"
    msg["To"] = "prevzem@kupec.example"
    msg["Subject"] = subject
    msg["Message-ID"] = f"<{name}@inboxsumm.example>"
    msg.set_content("V priponki je dobavnica.\n")
    msg.add_attachment(pdf, maintype="application", subtype="pdf", filename=f"{name}.pdf")
    msg.set_boundary(f"=={name}==")  # fixed, so the files are reproducible
    (out / f"{name}.eml").write_bytes(msg.as_bytes())


def main(out, seed):
    register_fonts()
    out.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(seed)
    truth = {}
    for i in range(30):
        s, note = make_note(i, rnd)
        expected, hide = "ok", ()
        if i == 10:
            hide, expected = ("stevilka",), "pregled"
        elif i == 21:
            hide, expected = ("datum",), "pregled"
        pdf = draw(s, note, rnd, hide)
        if i == 27:
            pdf, expected = scanned(note), "pregled"
        for field in hide:
            note[field] = None
        name = f"{i + 1:02d}_{s['mail']}"
        write_mail(out, name, s["mail"], "Delivery note" if s["layout"] == "english" else "Dobavnica", pdf)
        truth[f"{name}.eml/{name}.pdf"] = {**note, "pricakovan_status": expected,
                                           "ima_besedilo": i != 27}
    (out / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(truth)} notes written to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    main(a.out, a.seed)
