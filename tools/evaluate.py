"""Compare a database made from tests/samples with the correct values.

Run: python tools/evaluate.py data/inboxsumm.db [truth.json]
"""

import json
import sqlite3
import sys
from pathlib import Path

TRUTH = Path(__file__).resolve().parent.parent / "tests" / "samples" / "truth.json"
HEAD = ("stevilka", "datum", "dobavitelj")
ITEM = ("artikel", "kolicina", "enota", "cena")


def main(path, truth_file=TRUTH):
    sys.stdout.reconfigure(encoding="utf-8")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    truth = json.loads(Path(truth_file).read_text(encoding="utf-8"))
    score = {f: [0, 0] for f in HEAD + ITEM}
    routed, wrong_ok, errors = 0, [], []

    for source, t in truth.items():
        d = con.execute("SELECT * FROM dobavnice WHERE vir = ?", (source,)).fetchone()
        if d is None:
            sys.exit(f"Not in the database: {source}")
        items = con.execute("SELECT * FROM postavke WHERE dobavnica_id = ? ORDER BY id", (d["id"],)).fetchall()
        mistakes = []
        if t["ima_besedilo"]:  # a scan cannot be read yet, so it only counts for routing
            pairs = [(f, d[f], t[f]) for f in HEAD]
            for i, p in enumerate(t["postavke"]):
                pairs += [(f, items[i][f] if i < len(items) else "(manjka)", p[f]) for f in ITEM]
            for f, got, want in pairs:
                score[f][1] += 1
                if got == want:
                    score[f][0] += 1
                else:
                    mistakes.append(f"{f}: {got!r} != {want!r}")
            if len(items) > len(t["postavke"]):
                mistakes.append(f"{len(items) - len(t['postavke'])} extra rows")
        routed += d["status"] == t["pricakovan_status"]
        if mistakes:
            errors.append(f"{source} [{d['status']}] " + "; ".join(mistakes))
            if d["status"] == "ok":
                wrong_ok.append(source)

    for f, (good, n) in score.items():
        print(f"{f:<12}{good:>4}/{n:<4} {100 * good / n:5.1f} %")
    good, n = (sum(v[k] for v in score.values()) for k in (0, 1))
    print(f"{'all fields':<12}{good:>4}/{n:<4} {100 * good / n:5.1f} %")
    print(f"status as expected: {routed}/{len(truth)}")
    print(f"accepted with a wrong value: {len(wrong_ok)}")
    print(*errors, sep="\n")


if __name__ == "__main__":
    main(*(sys.argv[1:] or ["data/inboxsumm.db"]))
