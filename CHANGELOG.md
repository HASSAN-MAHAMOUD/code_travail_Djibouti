# Journal des versions

Numérotation `MAJEUR.MINEUR.CORRECTIF` : le numéro courant est dans le fichier `VERSION` et s'affiche dans la plateforme (barre latérale et page « À propos »).

## 1.2.3 — 22 décembre 2026
- Correctif du menu latéral sur ordinateur : une fois replié, il ne pouvait plus être rouvert. Un bouton « Menu » reste maintenant visible en haut à gauche et le rouvre ; le bouton qui replie le menu est toujours visible ; l'image d'accueil occupe tout l'écran quand le menu est replié. Vérifié à 1400 px et à 390 px de large (replier et rouvrir deux fois). Le moteur de recherche n'a pas changé.

## 1.2.2 — 21 décembre 2026
- Plateforme installable comme application sur téléphone : nom, icône et affichage plein écran (manifeste et icônes dans `static/`, service statique activé dans `.streamlit/config.toml`). Aucun changement du moteur ni des résultats.

## 1.2.1 — 20 décembre 2026
- Correctif d'affichage sur téléphone : le titre de l'accueil ne passe plus sous la photo et le sous-titre n'a plus de mots collés.

## 1.2.0 — 20 décembre 2026
- Plateforme utilisable sur smartphone : menu latéral replié par défaut avec un bouton d'ouverture en haut à gauche, qui se referme après le choix d'une page ; marges et tailles de texte réduites ; cartes et colonnes empilées ; barre de question de l'accueil adaptée à la largeur de l'écran. Vérifié à 390 px de large : aucun débordement horizontal. Le moteur de recherche n'a pas changé.

## 1.1.2 — 20 décembre 2026
- Correctif d'interface : la barre de saisie du chat retrouve son texte simple « Posez votre question sur le Code du travail… ». L'accès direct (« article 8 ») fonctionne toujours, il est expliqué dans l'aide (?) du choix de K et par la page « Articles ».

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
