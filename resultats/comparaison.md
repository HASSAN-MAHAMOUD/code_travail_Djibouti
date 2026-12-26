# Comparaison des moteurs de recherche

Données : **officiel_prepare** (300 articles). Questions : 30 de réglage, 20 de test.

Règle de décision : éliminer si refus correct < 80% ; puis meilleur rappel@3 ; à 3% près, le plus rapide.

## Résultats sur le jeu de test (à reporter dans le rapport)

| moteur | seuil | rappel@1 | rappel@3 | ic95_rappel@3 | MRR | refus_correct | faux_refus | temps_moyen_s |
|---|---|---|---|---|---|---|---|---|
| tfidf | 0.30 | 0.53 | 0.73 | [0.48 ; 0.89] | 0.65 | 1.00 | 0.53 | 0.00 |
| tfidf_racines | 0.26 | 0.60 | 0.80 | [0.55 ; 0.93] | 0.71 | 0.80 | 0.20 | 0.00 |
| tfidf_bigrammes | 0.17 | 0.60 | 0.80 | [0.55 ; 0.93] | 0.72 | 1.00 | 0.20 | 0.00 |
| bm25 | 0.74 | 0.60 | 0.80 | [0.55 ; 0.93] | 0.72 | 1.00 | 1.00 | 0.00 |
| bm25_racines | 0.26 | 0.73 | 0.93 | [0.70 ; 0.99] | 0.83 | 0.60 | 0.07 | 0.00 |
| bm25_couverture | 0.15 | 0.60 | 0.80 | [0.55 ; 0.93] | 0.72 | 0.60 | 0.00 | 0.00 |
| bm25_racines_couverture | 0.21 | 0.73 | 0.93 | [0.70 ; 0.99] | 0.83 | 0.80 | 0.07 | 0.00 |
| hybride_lexical | 0.22 | 0.73 | 0.87 | [0.62 ; 0.96] | 0.82 | 0.80 | 0.07 | 0.00 |

## Résultats sur le jeu de réglage (pour repérer le surapprentissage)

| moteur | seuil | rappel@1 | rappel@3 | ic95_rappel@3 | MRR | refus_correct | faux_refus | temps_moyen_s |
|---|---|---|---|---|---|---|---|---|
| tfidf | 0.30 | 0.76 | 0.88 | [0.70 ; 0.96] | 0.83 | 1.00 | 0.32 | 0.00 |
| tfidf_racines | 0.26 | 0.64 | 0.84 | [0.65 ; 0.94] | 0.75 | 1.00 | 0.12 | 0.00 |
| tfidf_bigrammes | 0.17 | 0.64 | 0.80 | [0.61 ; 0.91] | 0.75 | 1.00 | 0.12 | 0.00 |
| bm25 | 0.74 | 0.76 | 0.92 | [0.75 ; 0.98] | 0.83 | 1.00 | 0.96 | 0.00 |
| bm25_racines | 0.26 | 0.72 | 0.80 | [0.61 ; 0.91] | 0.78 | 0.80 | 0.04 | 0.00 |
| bm25_couverture | 0.15 | 0.76 | 0.92 | [0.75 ; 0.98] | 0.83 | 1.00 | 0.00 | 0.00 |
| bm25_racines_couverture | 0.21 | 0.72 | 0.80 | [0.61 ; 0.91] | 0.78 | 1.00 | 0.04 | 0.00 |
| hybride_lexical | 0.22 | 0.72 | 0.84 | [0.65 ; 0.94] | 0.80 | 0.80 | 0.08 | 0.00 |

**Gagnant : bm25_racines_couverture**

Moteurs ignorés : embeddings (embeddings indisponibles : No module named 'sentence_transformers'); hybride_embeddings (embeddings indisponibles : No module named 'sentence_transformers')
