# Center embedding en français : le score SyntaxGymFR se généralise-t-il à des modèles plus récents ?

---

## 1. Question et hypothèses

**Question.** Bladier et al. (SyntaxGymFR) rapportent 91,07 % pour Pagnol-XL en center embedding. Ce niveau de performance se retrouve-t-il, ou se dépasse-t-il, avec des modèles publiés **après** ceux du papier (le plus récent du papier est Llama-3.1-8B, juillet 2024) ?

**Hypothèses.**

- **H1 (validation du pipeline).** Notre code retrouve, pour un modèle ancre du papier, le score publié. Sans cela, aucun résultat sur les nouveaux modèles n'est interprétable.
- **H2 (récence).** Les modèles récents obtiennent une accuracy au moins égale à celle des modèles du papier de même catégorie.

**Pourquoi ces modèles.** Règle de sélection unique : *publié après tous les modèles du papier*. Deux modèles par catégorie, plus un modèle du papier gardé comme ancre.

**Limite assumée.** 28 items : un écart de quelques points entre deux modèles n'est pas interprétable. Tous les résultats sont rapportés avec des intervalles de confiance, sans classement fin des modèles.

---

## 2. Structure du dépôt

```
center-embedding-fr-micro/
├── README.md
├── requirements.txt
├── data/
│   ├── raw/               # items SyntaxGymFR, evaluation_formulas.json, résultats publiés
│   └── work/              # items convertis au format interne
├── src/
│   ├── items/             # chargement et mise en forme des 28 items
│   ├── scoring/           # surprisal : autorégressifs, masqués (pseudo-vraisemblance)
│   └── analysis/          # accuracy, intervalles de confiance, comparaisons
└── results/
    ├── raw_outputs/       # surprisal par token, un fichier par modèle
    ├── tables/
    └── figures/
```

**Règle.** `raw/` n'est jamais modifié, `work/` se reconstruit par script, `raw_outputs/` n'est jamais retouché (l'analyse repart toujours de ces fichiers).

---

## 3. Comment ça marche, en 4 phrases

1. Un **item** = deux phrases presque identiques : une normale (`plaus`) et une où deux mots sont inversés (`implaus`). Les phrases sont découpées en **régions** numérotées.
2. Un modèle de langue donne, pour chaque mot, un **surprisal** (à quel point le mot est surprenant, en bits). On additionne les surprisals des régions qui comptent (par exemple les régions 6 et 7, les deux verbes).
3. L'item est **réussi** si le modèle est moins surpris par la phrase normale que par la phrase inversée.
4. L'**accuracy** d'un modèle = nombre d'items réussis / 28. C'est ce chiffre qu'on compare au score publié (91,07 % pour Pagnol-XL).

**Exemple (format SyntaxGym anglais, les items français suivent la même logique).**

| Condition | Régions 1 à 7 | Régions comptées |
|---|---|---|
| `plaus` | The · painting · that · the · artist · painted · deteriorated | 6 + 7 |
| `implaus` | The · painting · that · the · artist · deteriorated · painted | 6 + 7 |

La formule de l'item est du type : `(6;plaus) + (7;plaus) < (6;implaus) + (7;implaus)`. La vraie formule pour SyntaxGymFR est dans `evaluation_formulas.json` : c'est elle qui fait foi.

---

## 4. Étapes

### Étape 1 : collecte

**Entrée :** rien. **Sortie :** `data/raw/` rempli.

- [ ] Cloner SyntaxGymFR : https://github.com/TaniaBladier/SyntaxGymFR et copier les fichiers dans `data/raw/`
- [ ] Repérer le fichier des items `center_embedding` (28 items), `evaluation_formulas.json` et `results_LLMs.ods`
- [ ] Ouvrir `results_LLMs.ods` et relever les scores publiés en `center_embedding` (91,07 % pour Pagnol-XL)
- [ ] Choisir l'**ancre** : un modèle du papier avec un score publié, assez petit pour tourner sur ta machine
- [ ] Ouvrir `evaluation_formulas.json` et noter noir sur blanc : quelles régions sont sommées, et combien de comparaisons comptent par item (91,07 % = 51/56 suggère 2 par item)

### Étape 2 : prétraitement

**Entrée :** le fichier d'items dans `data/raw/`. **Sortie :** `data/work/items.jsonl`, 56 lignes (28 items × 2 conditions). Script : `src/items/load_items.py`.

Le prétraitement ne nettoie rien : il met les items dans un format simple, une ligne par phrase.

- [ ] Lire le fichier d'items `center_embedding`
- [ ] Pour chaque item et chaque condition, écrire une ligne avec : `item_id`, `condition`, `phrase`, `regions` (liste de mots, dans l'ordre), `regions_comptees` (les numéros de régions de la formule)
- [ ] Vérifier : 56 lignes ; les régions recollées redonnent la phrase ; les régions comptées existent dans chaque phrase
- [ ] Ouvrir le fichier produit et relire à la main 2 ou 3 lignes

```
pour chaque item:
    pour chaque condition (plaus, implaus):
        ecrire {item_id, condition, phrase, regions, regions_comptees}
verifier len(lignes) == 56
```

### Étape 3 : sélection des modèles

**Entrée :** rien. **Sortie :** liste figée ci-dessous, avec la révision (hash) notée au téléchargement.

| Catégorie | Modèle | Identifiant HF | Taille retenue |
|---|---|---|---|
| Autorégressif français | Lucie-7B | `OpenLLM-France/Lucie-7B` | 7B |
| Autorégressif français | Gaperon | `almanach/Gaperon-1125-8B` | 8B |
| Autorégressif multilingue | Qwen3 | `Qwen/Qwen3-1.7B-Base` | 1,7B |
| Autorégressif multilingue | Gemma 3 | `google/gemma-3-1b-pt` | 1B |
| Masqué français | CamemBERTv2 | `almanach/camembertv2-base` | base (~0,1B) |
| Masqué français | ModernCamemBERT | `almanach/moderncamembert-base` | base |
| Masqué multilingue | EuroBERT | `EuroBERT/EuroBERT-210m` | 210M |
| Masqué multilingue | mmBERT | `jhu-clsp/mmBERT-base` | base (307M) |

- [ ] Accepter la licence de Gemma 3 sur Hugging Face
- [ ] Noter pour chaque modèle la révision (hash du commit) téléchargée

### Étape 4 : surprisal et score sur l'ancre (validation du pipeline)

**Entrée :** `data/work/items.jsonl` + l'ancre. **Sortie :** `results/raw_outputs/<ancre>.jsonl` + son accuracy, comparée au score publié. Scripts : `src/scoring/surprisal_ar.py`, `src/analysis/accuracy.py`.

- [ ] Écrire le calcul du surprisal (pseudo-code ci-dessous) et le lancer sur les 56 phrases avec l'ancre
- [ ] Sommer les surprisals des tokens de chaque région, puis des régions comptées
- [ ] Appliquer la formule : l'item est réussi si la phrase `plaus` est moins surprenante que `implaus`
- [ ] Calculer l'accuracy et la comparer au score publié de l'ancre
- [ ] Si l'écart est important, vérifier dans l'ordre : token de début (BOS), tokenisation (espace initial, majuscules), précision numérique, découpage en régions

```
# modèle autorégressif
tokens = tokenizer(phrase)                  # avec BOS
probas = modele(tokens)
surprisal[i] = -log2( P(token_i | tokens avant i) )
region_surprisal[r] = somme des surprisal[i] des tokens du mot de la région r

# score d'un item
s_plaus   = somme region_surprisal sur regions_comptees (plaus)
s_implaus = somme region_surprisal sur regions_comptees (implaus)
reussi    = s_plaus < s_implaus
accuracy  = nb_reussis / 28
```

### Étape 5 : surprisal sur les 8 modèles récents

**Entrée :** `data/work/items.jsonl` + les 8 modèles. **Sortie :** un fichier par modèle dans `results/raw_outputs/` (surprisal par token). Scripts : `src/scoring/surprisal_ar.py`, `src/scoring/surprisal_mlm.py`.

- [ ] Ne lancer cette étape qu'une fois l'étape 4 validée
- [ ] Autorégressifs (Lucie, Gaperon, Qwen3, Gemma 3) : même script qu'à l'étape 4
- [ ] Masqués (CamemBERTv2, ModernCamemBERT, EuroBERT, mmBERT) : script de pseudo-vraisemblance (ci-dessous)
- [ ] Vérifier qu'il y a bien 56 phrases dans chaque fichier de sortie

```
# modèle masqué : pseudo-vraisemblance
pour chaque token i de la phrase:
    entree = phrase avec le token i remplacé par tokenizer.mask_token
    surprisal[i] = -log2( P(token_i | entree) )
```

### Étape 6 : analyse

**Entrée :** `results/raw_outputs/`. **Sortie :** `results/tables/` et `results/figures/`. Scripts : `src/analysis/`.

- [ ] Tableau d'accuracy : une ligne par modèle (ancre + 8 modèles récents), avec intervalle de confiance de Wilson à 95 %
- [ ] H1 : l'ancre retrouve le score publié (étape 4)
- [ ] H2 : chaque modèle récent contre le score publié du modèle du papier le plus proche (même catégorie)
- [ ] Comparer par catégorie (autorégressif / masqué, français / multilingue), sans classement fin
- [ ] Si besoin, test exact de McNemar entre deux modèles sur les mêmes items
- [ ] Indiquer quel écart d'accuracy est détectable avec 28 items

---

## 5. Limites à discuter dans le rapport

- 28 items seulement : forte incertitude, résultats exploratoires.
- Critère à deux conditions : un score élevé ne prouve pas une représentation syntaxique.
- Modèles masqués : pseudo-vraisemblance moins comparable au surprisal autorégressif.
- Quantification et choix de taille : peuvent modifier légèrement les scores.
- Tailles hétérogènes entre familles (de 1B à 8B).
- Identifiants et dates relevés le 15 décembre 2026 ; les dépôts Hugging Face peuvent évoluer, d'où l'épinglage des révisions (hash).
