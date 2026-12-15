"""Étape 4a : surprisal par région pour un modèle autorégressif.

Usage (depuis la racine du dépôt) :
    python src/scoring/surprisal_ar.py --model ID_HF --name NOM [--dtype fp32|fp16|bf16] [--4bit] [--trust-remote-code] [--limit N]

Entrée  : data/work/items.jsonl (112 lignes)
Sortie  : results/raw_outputs/NOM.jsonl (une ligne par phrase)

Conventions :
- Un jeton BOS est ajouté devant la phrase (BOS, sinon EOS si le modèle n'a pas de BOS),
  sans autre jeton spécial. Le premier mot est donc bien conditionné.
- Surprisal en bits : -log2 p(token | contexte). Les surprisals des jetons d'une région sont sommés.
- Un jeton appartient à la région qui contient son DERNIER caractère (les espaces entre
  régions n'appartiennent à aucune région).
"""
import argparse
import json
import math
from pathlib import Path

ITEMS = Path("data/work/items.jsonl")
OUT_DIR = Path("results/raw_outputs")


def region_spans(regions):
    """Positions (début, fin) de chaque région dans la phrase jointe par un espace."""
    spans, pos = [], 0
    for r in regions:
        spans.append((r["region_id"], pos, pos + len(r["text"])))
        pos += len(r["text"]) + 1
    return spans


def assign_tokens(offsets, spans):
    """Région de chaque jeton (None si aucun caractère de région)."""
    out = []
    for start, end in offsets:
        region = None
        if end > start:
            last = end - 1
            for rid, a, b in spans:
                if a <= last < b:
                    region = rid
                    break
        out.append(region)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="identifiant Hugging Face")
    ap.add_argument("--name", required=True, help="nom du fichier de sortie")
    ap.add_argument("--dtype", default="fp32", choices=["fp32", "fp16", "bf16"])
    ap.add_argument("--4bit", dest="q4", action="store_true", help="quantification 4 bits")
    ap.add_argument("--trust-remote-code", dest="trc", action="store_true",
                    help="nécessaire pour les modèles à code personnalisé (ex. pagnol-xl)")
    ap.add_argument("--limit", type=int, default=None, help="n'évaluer que les N premières lignes")
    args = ap.parse_args()

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(args.model, trust_remote_code=args.trc)
    assert tok.is_fast, "tokenizer rapide requis (offsets des jetons)"

    kw = {}
    if args.q4:
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16)
        kw["device_map"] = "auto"
    else:
        kw["torch_dtype"] = {"fp32": torch.float32, "fp16": torch.float16, "bf16": torch.bfloat16}[args.dtype]
    model = AutoModelForCausalLM.from_pretrained(args.model, trust_remote_code=args.trc, **kw)
    if not args.q4:
        model.to("cuda" if torch.cuda.is_available() else "cpu")
    model.eval()

    bos = tok.bos_token_id if tok.bos_token_id is not None else tok.eos_token_id
    assert bos is not None, "ni BOS ni EOS : préciser un jeton de début"

    rows = [json.loads(l) for l in open(ITEMS, encoding="utf-8")]
    if args.limit:
        rows = rows[: args.limit]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"{args.name}.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for row in rows:
            spans = region_spans(row["regions"])
            enc = tok(row["sentence"], add_special_tokens=False, return_offsets_mapping=True)
            ids = [bos] + enc["input_ids"]
            x = torch.tensor([ids], device=model.device)
            with torch.no_grad():
                logits = model(x).logits[0].float()
            logp = torch.log_softmax(logits[:-1], dim=-1)
            nll = -logp.gather(1, x[0, 1:, None])[:, 0] / math.log(2)
            surprisals = nll.tolist()
            regions = assign_tokens(enc["offset_mapping"], spans)

            reg_sum = {rid: 0.0 for rid, _, _ in spans}
            reg_n = {rid: 0 for rid, _, _ in spans}
            for s, rid in zip(surprisals, regions):
                if rid is not None:
                    reg_sum[rid] += s
                    reg_n[rid] += 1
            f.write(json.dumps({
                "model": args.name,
                "test": row["test"], "item_id": row["item_id"], "condition": row["condition"],
                "sentence": row["sentence"],
                "region_surprisal": reg_sum,
                "region_n_tokens": reg_n,
                "n_unassigned_tokens": sum(r is None for r in regions),
                "tokens": tok.convert_ids_to_tokens(enc["input_ids"]),
                "token_surprisal": surprisals,
            }, ensure_ascii=False) + "\n")
    print(f"{len(rows)} lignes écrites dans {out_path}")


if __name__ == "__main__":
    main()