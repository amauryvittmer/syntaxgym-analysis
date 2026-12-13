# Center embedding en français : représentation syntaxique ou astuce statistique ?

## 1. Question et hypothèses

Le score élevé des modèles en center embedding français (91,07 % pour Pagnol-XL dans SyntaxGymFR) vient-il d'une représentation syntaxique, ou d'une astuce statistique (fréquence de la paire de verbes, transitivité) ?

- **H1 : les modèles comprennent la structure, ils ne trichent pas avec un raccourci.** L'effet d'ordre (surprisal du verbe dans la phrase fausse moins phrase correcte, en bits) reste positif dans les deux jeux de contrôle. S'il tombe près de 0 dans un contrôle, le modèle utilisait ce raccourci.

  | Effet d'ordre (valeurs fictives) | Principal | Fréquence | Transitivité | Conclusion |
  |---|---|---|---|---|
  | Modèle A | +3,0 | +2,8 | +3,1 | Il comprend la structure. |
  | Modèle B | +3,0 | +2,7 | +0,2 | Raccourci de transitivité. |

- **H2 : le 91,07 % de SyntaxGymFR est trop optimiste.** Le score baisse avec nos six conditions. Étape 5 : on vérifie que notre protocole retrouve 91,07 %. Étape 8a : on compare le score à deux conditions et le score à six conditions.

Les six conditions (illustratif) :

| | Court | Long | Témoin |
|---|---|---|---|
| **Apparié** (chaque verbe avec le nom qui lui convient) | Le bijou que le voleur dérobe brille. | Le bijou que le voleur au masque noir dérobe brille. | Le voleur dérobe. / Le bijou brille. |
| **Non apparié** (les deux verbes permutés) | \*Le bijou que le voleur brille dérobe. | \*Le bijou que le voleur au masque noir brille dérobe. | Le voleur brille. / Le bijou dérobe. |

**Trois jeux de 40 lots** (120 lots au total), chacun passant par les six conditions :

1. **Principal** : paires de verbes plausibles.
2. **Fréquence faible mais juste (contrôle)** : l'ordre des deux verbes de la phrase appariée est moins fréquent que l'ordre inverse dans Wikipédia, donc la fréquence ne favorise pas la bonne réponse.
3. **Transitivité (contrôle)** : deux verbes à objet facultatif (qui s'emploient aussi sans objet), pour que le verbe final sans objet ne signale pas la phrase non appariée.

Décompte : 8 phrases par lot (chaque témoin compte deux phrases), soit 960 phrases et 360 paires minimales par modèle.

<br><br>

## 2. Vue d'ensemble

```mermaid
flowchart TD
    A["1. Collecte<br/>data/raw"] --> B["2. Prétraitement<br/>data/work"]
    B --> C["3. Construction et validation<br/>des 120 lots"]
    C --> D["4. Génération des phrases<br/>data/work"]
    D --> E["5. Reproduction des scores publiés"]
    E --> F["6. Baselines n-gramme"]
    F --> G["7. Calcul du surprisal des 16 modèles<br/>results/raw_outputs"]
    G --> H["8. Analyse et figures<br/>mesures de base, puis comparaisons"]
```

<br><br>

## 3. Structure du dépôt

```text
center-embedding-fr/
├── README.md
├── data/
│   ├── raw/               
│   └── work/              # corpus nettoyés, liste des verbes, fréquences des paires,
│                          # modèles n-gramme, lots validés, phrases générées
├── src/
│   ├── corpus/            # nettoyage des textes, puis extraction des verbes
│   ├── items/             # construction des lots et génération des phrases
│   ├── scoring/           # surprisal des modèles et des n-grammes
│   └── analysis/          # mesures de base, comparaisons, statistiques
└── results/
    ├── raw_outputs/       # surprisal par token, un fichier par modèle
    ├── tables/
    └── figures/
```

Règle : `raw/` n'est jamais modifié, `work/` se reconstruit par script, `raw_outputs/` n'est jamais retouché (l'analyse repart toujours de ces fichiers).

<br><br>

## 4. Étapes

### Étape 1 : collecte (`data/raw/`)

| Donnée | Où la récupérer |
|---|---|
| Dump Wikipédia français (noter la date du dump) | https://dumps.wikimedia.org/frwiki/ |
| Romans de Dumas, Flaubert, Hugo, Proust, Zola | https://fr.wikisource.org, https://www.gutenberg.org, https://gallica.bnf.fr |
| Items et résultats de SyntaxGymFR (épingler un commit précis) | https://github.com/TaniaBladier/SyntaxGymFR |
| Étude originale (gabarit des conditions) | https://arxiv.org/abs/1906.04068 |
| Modèles | https://huggingface.co |

### Étape 2 : prétraitement

Deux opérations distinctes, dans cet ordre :

1. **Nettoyage** (les deux corpus) : retirer ce qui n'est pas du texte courant (balisage et tableaux de Wikipédia, en-têtes, notes et licences des romans), normaliser les caractères, segmenter en phrases.
2. **Extraction des verbes** (corpus littéraire seulement) : lemmatiser et étiqueter avec un analyseur du français dont la version est fixée, puis lister chaque verbe avec son lemme et sa transitivité.

Puis calculer sur le dump Wikipédia la fréquence de chaque paire de verbes (formes exactes) dans les deux ordres ; elle sert notamment à créer le jeu "fréquence faible mais juste".

Remarque : corpus littéraire sert à choisir les verbes, tandis que le dump Wikipédia sert à mesurer leurs fréquences seulement (seulement!!).

### Étape 3 : construction et validation des lots

Un lot est composé de deux noms (avec leur déterminant), un verbe transitif, un verbe intransitif et un complément pour la version longue.

**Choix des paires candidates.** Partir des verbes du corpus littéraire, demander à un modèle de langue de proposer des lots plausibles (un nom qui convient à chaque verbe), puis ne garder que ceux que les linguistes valident.

**Exemples de lots complets** :

| Champ | Principal | Fréquence faible mais juste (contrôle) | Transitivité (contrôle) |
|---|---|---|---|
| Nom 1 | le bijou | la lettre | le tonnerre |
| Nom 2 | le voleur | le notaire | l'enfant |
| Verbe transitif | dérobe | rédige | guette (objet facultatif) |
| Verbe intransitif | brille | arrive | gronde (objet facultatif) |
| Complément long | au masque noir | de la ville voisine | au regard inquiet |
| Animation des noms | bijou : inanimé, voleur : animé | lettre : inanimé, notaire : animé | tonnerre : inanimé, enfant : animé |
| Ambiguïté lexicale | aucune | aucune | aucune |
| Condition propre au jeu | aucune | f(« rédige arrive ») < f(« arrive rédige ») dans Wikipédia, à calculer à l'étape 2 | « L'enfant guette. » et « Le tonnerre gronde. » sont des phrases complètes : les deux verbes s'emploient sans objet |

**Jeux de contrôle** (à créer en plus du jeu principal) :

- *Fréquence faible mais juste (contrôle)* : parmi les paires candidates, garder celles où l'ordre apparié est moins fréquent que l'ordre inverse dans Wikipédia (formes exactes ; exclure les paires absentes dans les deux ordres).
- *Transitivité (contrôle)* : on vérifie qu'un modèle ne choisit pas la phrase appariée simplement parce qu'elle se termine par un verbe qui n'attend pas d'objet. Pour cela, choisir deux verbes qui s'emploient aussi sans objet. Exemple : « Le soldat guette. » est une phrase complète (comme « Le soldat guette l'ennemi. »), alors que « \*Le soldat saisit. » ne l'est pas : *guette* convient, *saisit* non.

Relecture et validation des lots par les linguistes.

### Étape 4 : génération des phrases

Un script remplit des gabarits avec les mots de chaque lot. Aucun modèle de langue n'intervient.

{GN1} et {GN2} sont les groupes nominaux du lot, avec leur déterminant (« le bijou », « la lettre »).

| Condition | Gabarit |
|---|---|
| Court, apparié | {GN1} que {GN2} {Vtrans} {Vintrans}. |
| Court, non apparié | {GN1} que {GN2} {Vintrans} {Vtrans}. |
| Long, apparié | {GN1} que {GN2} {complément} {Vtrans} {Vintrans}. |
| Long, non apparié | {GN1} que {GN2} {complément} {Vintrans} {Vtrans}. |
| Témoin, apparié | {GN2} {Vtrans}. / {GN1} {Vintrans}. |
| Témoin, non apparié | {GN2} {Vintrans}. / {GN1} {Vtrans}. |

### Étape 5 : reproduction des scores publiés

But : vérifier que notre code de calcul donne les mêmes résultats que Bladier et al. avant de l'utiliser sur nos phrases. Cette étape porte sur **leurs** items, pas sur les nôtres.

1. Prendre les 28 items de `center_embedding` du dépôt SyntaxGymFR (dans `data/raw/`).
2. Calculer le surprisal avec le code de l'étape 7, en commençant par un modèle (par exemple Pagnol-XL).
3. Appliquer leur formule d'accuracy (`evaluation_formulas.json` dans le dépôt).
4. Comparer au score publié (91,07 % pour Pagnol-XL ; résultats dans `results_LLMs.ods`).

Si l'écart est important, chercher d'abord la tokenisation, le token de début de séquence ou la quantification.

### Étape 6 : baselines n-gramme

5-gramme avec lissage Kneser-Ney ([KenLM](https://github.com/kpu/kenlm)), entraîné séparément sur Wikipédia et sur le corpus des cinq auteurs. Rapporter le taux de mots hors vocabulaire de chaque corpus.

**Sortie attendue** : pour chaque phrase, le surprisal en bits de chaque mot, un fichier par n-gramme dans `results/raw_outputs/`. Exemple pour « Le bijou que le voleur dérobe brille. » (valeurs fictives) : Le 3,2 ; bijou 11,4 ; que 5,0 ; le 2,1 ; voleur 9,6 ; dérobe 13,8 ; brille 12,3.

### Étape 7 : calcul du surprisal des 16 modèles

Chaque modèle lit les 960 phrases et donne, pour chaque token, sa « surprise » (surprisal) compte tenu de ce qui précède.

| Famille | Modèles |
|---|---|
| Autorégressifs français (6) | gpt2-base-french, gpt2-finetuned-oscar-fr, fr-boris, gpt-fr-cased-small, Claire-7B-0.1, Pagnol-xl |
| Autorégressifs multilingues (4) | xglm-4.5B, bloom-560m, Llama-3.1-8B, Mistral-7B-v0.1 |
| Masqués français (3) | camembert-base, flaubert_large_cased, distilcamembert-base |
| Masqués multilingues (3) | xlm-roberta-base, swissbert, mdeberta-v3-base |

### Étape 8 : analyse et figures

Les tableaux et figures sont produits par script depuis `raw_outputs/`, en deux temps.

**8a. Mesures de base** : deux tableaux de même forme, avec 18 lignes (16 modèles et 2 n-grammes) et 9 colonnes (3 jeux × 3 structures), chaque cellule portant sur 40 paires.

- **Tableau d'accuracy** (façon SyntaxGym, pour comparer à Bladier et al.) : proportion de lots où le modèle préfère la version appariée.
- **Tableau d'effet d'ordre** : moyenne, sur les 40 lots, du surprisal du verbe en condition non appariée moins condition appariée, en bits, par verbe puis sommé.

**8b. Comparaisons** (une fois les mesures de base calculées)

- **H1** : effet d'ordre en jeu principal contre jeux de contrôle (fréquence faible mais juste, transitivité).
- **H2** : critère à deux conditions de SyntaxGymFR contre design complet à six conditions.
- **Premier verbe contre second verbe** : seul le second exige une dépendance à distance.
- **Modèles mixtes** avec effet aléatoire par item, un par modèle de langue, avec comme covariables le nombre de tokens des verbes, l'animation et l'ambiguïté lexicale.
- **Sensibilité** : effet minimal détectable avec 40 lots par jeu.
