# Journal des versions

Numérotation `MAJEUR.MINEUR.CORRECTIF` : le numéro courant est dans le fichier `VERSION` et s'affiche dans la plateforme (barre latérale et page « À propos »).

## 1.1.1 — 20 décembre 2026
- Correctif : une erreur imprévue (plateforme ou API) est maintenant écrite dans les journaux du serveur, avec sa trace et sans la question ni aucune clé. Avant, l'utilisateur voyait « service indisponible » mais rien n'était enregistré.

## 1.1.0 — 20 décembre 2026
- Nombre d'articles affichés (K) choisi par l'utilisateur : Top 1, 3, 5, 10 ou « Tous » (30 au maximum). Valeur par défaut : 5.
- Accès direct à un article : écrire « article 8 », « articles 8 à 10 » ou « art. 205 bis » renvoie le texte complet.
- Nouvelle page « Articles » pour lire n'importe quel article (menu déroulant, précédent / suivant).
- Pertinence affichée pour chaque article trouvé.
- Versions affichées : plateforme, texte du Code (nombre d'articles et empreinte), moteur et seuil.
- API : `/article/{numero}`, `/articles`, champ `k` facultatif sur `/question`.
- Option LLM : l'appel à Groq envoie maintenant un User-Agent propre (sinon refus 403) et les échecs sont écrits dans les journaux.

## 1.0.0 — 20 décembre 2026
- Mise en ligne sur Hugging Face Spaces (Docker).
- Option modèle de langue (LLM) : reformulation de la question et rédaction de la réponse, avec plafond d'appels par jour.

## 0.4.0
- Validation sur deux séries de questions neuves ; mot « Djibouti » traité comme mot vide.

## 0.3.0
- Vrai Code du travail (loi 133/AN/05/5ème L) : 300 articles, quatre lois modificatives intégrées.
- Benchmark sur données réelles ; gagnant : `bm25_racines_couverture`, seuil 0,21.
- Plateforme Streamlit en plusieurs pages ; matrices de confusion et d'erreurs.

## 0.2.0
- Premiers moteurs de recherche (TF-IDF, BM25) et refus sous un seuil de confiance.

## 0.1.0
- Première maquette sur des articles d'échantillon.
