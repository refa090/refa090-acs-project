"""Command line: python -m inboxsumm run|list|review|model"""

import argparse
import sys
from functools import partial

from . import choice, db
from .extract import ModelUnavailable, extract
from .pipeline import run


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="inboxsumm")
    ap.add_argument("--db", default="data/inboxsumm.db")
    sub = ap.add_subparsers(dest="cmd", required=True)
    run_cmd = sub.add_parser("run", help="process new emails")
    run_cmd.add_argument("folder")
    run_cmd.add_argument("--company", help="our own company name, so it is never taken as the supplier")
    run_cmd.add_argument("--model", help="8b, 27b or an Ollama tag, for this run only")
    sub.add_parser("list", help="show accepted notes")
    sub.add_parser("review", help="show notes that need a person")
    model_cmd = sub.add_parser("model", help="show or pick the model for all next runs")
    model_cmd.add_argument("name", nargs="?", help="8b, 27b or an Ollama tag")
    args = ap.parse_args()

    if args.cmd == "model":
        try:
            print("Model:", choice.pick(args.name) if args.name else choice.current())
        except (ValueError, ModelUnavailable) as e:
            sys.exit(f"Napaka: {e}")
        return

    con = db.connect(args.db)

    if args.cmd == "run":
        counts = {}
        model = choice.full_tag(args.model) if args.model else choice.current()
        print("Model:", model)
        try:
            for source, status, reasons in run(con, args.folder, partial(extract, model=model), args.company):
                counts[status] = counts.get(status, 0) + 1
                print(f"{status:<10} {source}" + (f"  ({'; '.join(reasons)})" if reasons else ""))
        except ModelUnavailable as e:
            sys.exit(f"Napaka: {e}")
        print(", ".join(f"{k}: {v}" for k, v in counts.items()) or "Ni novih dobavnic.")
    elif args.cmd == "list":
        for d in con.execute("SELECT * FROM dobavnice WHERE status = 'ok' ORDER BY datum"):
            print(f"\n{d['datum']}  {d['stevilka']}  {d['dobavitelj']}")
            for p in con.execute("SELECT * FROM postavke WHERE dobavnica_id = ? ORDER BY id", (d["id"],)):
                price = "" if p["cena"] is None else f"  po {p['cena']:.2f} EUR"
                print(f"    {p['artikel']:<28}{p['kolicina']:>8g} {p['enota']}{price}")
    else:
        for d in con.execute("SELECT * FROM dobavnice WHERE status = 'pregled' ORDER BY id"):
            print(f"{d['vir']}\n    {d['razlogi']}")


if __name__ == "__main__":
    main()
