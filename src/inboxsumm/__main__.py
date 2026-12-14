"""Command line: python -m inboxsumm run|list|review"""

import argparse
import sys
from functools import partial

from . import db
from .extract import MODEL, ModelUnavailable, extract
from .pipeline import run


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="inboxsumm")
    ap.add_argument("--db", default="data/inboxsumm.db")
    sub = ap.add_subparsers(dest="cmd", required=True)
    run_cmd = sub.add_parser("run", help="process new emails")
    run_cmd.add_argument("folder")
    run_cmd.add_argument("--company", help="our own company name, so it is never taken as the supplier")
    run_cmd.add_argument("--model", default=MODEL, help="pinned Ollama model tag (default: %(default)s)")
    sub.add_parser("list", help="show accepted notes")
    sub.add_parser("review", help="show notes that need a person")
    args = ap.parse_args()
    con = db.connect(args.db)

    if args.cmd == "run":
        counts = {}
        try:
            for source, status, reasons in run(con, args.folder, args.company,
                                               partial(extract, model=args.model)):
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
