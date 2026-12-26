# Comparaison des moteurs de recherche

Données : **echantillon** (22 articles). Questions : 34 de réglage, 15 de test.

Règle de décision : éliminer si refus correct < 80% ; puis meilleur rappel@3 ; à 3% près, le plus rapide.

## Résultats sur le jeu de test (à reporter dans le rapport)

| moteur | seuil | rappel@1 | rappel@3 | ic95_rappel@3 | MRR | refus_correct | faux_refus | temps_moyen_s |
|---|---|---|---|---|---|---|---|---|
| tfidf | 0.15 | 0.40 | 0.70 | [0.40 ; 0.89] | 0.61 | 1.00 | 0.00 | 0.00 |
| tfidf_racines | 0.40 | 0.90 | 1.00 | [0.72 ; 1.00] | 0.95 | 1.00 | 0.40 | 0.00 |
| tfidf_bigrammes | 0.25 | 0.90 | 1.00 | [0.72 ; 1.00] | 0.95 | 1.00 | 0.20 | 0.00 |
| bm25 | 0.12 | 0.50 | 0.80 | [0.49 ; 0.94] | 0.67 | 1.00 | 0.00 | 0.00 |
| bm25_racines | 0.10 | 0.90 | 1.00 | [0.72 ; 1.00] | 0.95 | 1.00 | 0.00 | 0.00 |
| hybride_lexical | 0.15 | 0.90 | 1.00 | [0.72 ; 1.00] | 0.95 | 1.00 | 0.00 | 0.00 |

## Résultats sur le jeu de réglage (pour repérer le surapprentissage)

| moteur | seuil | rappel@1 | rappel@3 | ic95_rappel@3 | MRR | refus_correct | faux_refus | temps_moyen_s |
|---|---|---|---|---|---|---|---|---|
| tfidf | 0.15 | 0.71 | 0.88 | [0.69 ; 0.96] | 0.80 | 0.80 | 0.00 | 0.00 |
| tfidf_racines | 0.40 | 0.71 | 0.92 | [0.74 ; 0.98] | 0.82 | 1.00 | 0.42 | 0.00 |
| tfidf_bigrammes | 0.25 | 0.75 | 0.92 | [0.74 ; 0.98] | 0.83 | 0.90 | 0.17 | 0.00 |
| bm25 | 0.12 | 0.75 | 0.88 | [0.69 ; 0.96] | 0.82 | 0.80 | 0.00 | 0.00 |
| bm25_racines | 0.10 | 0.79 | 0.92 | [0.74 ; 0.98] | 0.87 | 0.70 | 0.00 | 0.00 |
| hybride_lexical | 0.15 | 0.79 | 0.92 | [0.74 ; 0.98] | 0.86 | 0.70 | 0.00 | 0.00 |

**Gagnant : bm25_racines**

Moteurs ignorés : embeddings (embeddings indisponibles : No module named 'sentence_transformers'); hybride_embeddings (embeddings indisponibles : No module named 'sentence_transformers')

> ATTENTION : résultats obtenus sur l'échantillon de démonstration. Ils ne prouvent rien sur le vrai Code.
