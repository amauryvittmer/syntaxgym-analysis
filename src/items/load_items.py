"""Étape 2 : produit data/work/items.jsonl (112 lignes) depuis les deux fichiers
center embedding de SyntaxGymFR. À lancer depuis la racine du dépôt :
    python src/items/load_items.py
Convention retenue : le texte des régions est gardé tel quel, régions jointes par
un espace (« s' enfuit », « . »)."""
import json
from pathlib import Path

RAW = Path("data/raw")
OUT = Path("data/work/items.jsonl")
TESTS = {
    "c_emb": "center_embedding.json",
    "c_emb_mod": "center_embedding_pairs_w_modifier.json",
}
CONDITIONS = ["plaus", "implaus"]
SCORED = ["verb1", "verb2"]   # formule : somme(verb1, verb2), plaus < implaus
N_ITEMS = 28


def main():
    rows = []
    for test, fname in TESTS.items():
        items = json.load(open(RAW / fname, encoding="utf-8"))
        assert len(items) == N_ITEMS, f"{fname} : {len(items)} items au lieu de {N_ITEMS}"
        for it in items:
            for cond in CONDITIONS:
                regions = [
                    {"region_id": r["region_id"], "text": r["text"].strip()}
                    for r in it["conditions"][cond]
                ]
                ids = [r["region_id"] for r in regions]
                assert all(s in ids for s in SCORED), f"{test} {it['item_id']} {cond} : région manquante"
                sentence = " ".join(r["text"] for r in regions)
                rows.append({
                    "test": test,
                    "item_id": it["item_id"],
                    "condition": cond,
                    "sentence": sentence,
                    "regions": regions,
                    "scored_regions": SCORED,
                })

    keys = {(r["test"], r["item_id"], r["condition"]) for r in rows}
    assert len(rows) == len(keys) == 2 * N_ITEMS * len(CONDITIONS), "doublons ou lignes manquantes"

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"{len(rows)} lignes écrites dans {OUT}")
    for r in (rows[0], rows[1], rows[2 * N_ITEMS * 1 // 1 + 0]):
        print(r["test"], r["item_id"], r["condition"], "->", r["sentence"])


if __name__ == "__main__":
    main()
