import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

ITEMS = Path("data/work/items.jsonl")
RAW = Path("results/raw_outputs")
TAB = Path("results/tables")


def wilson(k, n, z=1.96):
    """Intervalle de Wilson à 95 %."""
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    args = ap.parse_args()

    scored = {}
    for line in open(ITEMS, encoding="utf-8"):
        r = json.loads(line)
        scored[(r["test"], r["item_id"])] = r["scored_regions"]

    sums = defaultdict(dict)
    for line in open(RAW / f"{args.name}.jsonl", encoding="utf-8"):
        r = json.loads(line)
        key = (r["test"], r["item_id"])
        sums[key][r["condition"]] = sum(r["region_surprisal"][reg] for reg in scored[key])

    rows = []
    for (test, item), s in sorted(sums.items()):
        assert set(s) == {"plaus", "implaus"}, f"{test} {item} : conditions {set(s)}"
        rows.append({"test": test, "item_id": item,
                     "s_plaus": s["plaus"], "s_implaus": s["implaus"],
                     "success": int(s["plaus"] < s["implaus"])})

    result = {"model": args.name}
    groups = {"c_emb": [r for r in rows if r["test"] == "c_emb"],
              "c_emb_mod": [r for r in rows if r["test"] == "c_emb_mod"],
              "all": rows}
    for g, rs in groups.items():
        k, n = sum(r["success"] for r in rs), len(rs)
        lo, hi = wilson(k, n)
        result[g] = {"k": k, "n": n, "accuracy": round(100 * k / n, 2) if n else None,
                     "wilson95": [round(100 * lo, 2), round(100 * hi, 2)]}
        print(f"{args.name:20s} {g:10s} {k:3d}/{n:<3d} = {100*k/n:6.2f} %  "
              f"IC95 [{100*lo:.1f} ; {100*hi:.1f}]")

    TAB.mkdir(parents=True, exist_ok=True)
    json.dump(result, open(TAB / f"accuracy_{args.name}.json", "w"), indent=2)
    with open(TAB / f"items_{args.name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
