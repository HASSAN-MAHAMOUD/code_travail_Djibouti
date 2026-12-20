# Assistant Code du travail de Djibouti

Application de type **mini-RAG** : l'utilisateur pose une question en français, l'application **retrouve l'article** du Code du travail de la République de Djibouti qui répond, **le cite**, et (en option) l'explique en langage simple. Si aucun article ne convient, elle **refuse** de répondre plutôt que d'inventer.

Projet du module *Déploiement IA* (binôme). Inspiré du projet étudiant « Board Game Rules Explainer » du cours Full Stack Deep Learning 2022.

```
Question → Recherche des articles (plusieurs méthodes comparées) → Seuil de refus
        → Rédaction (extractive, ou modèle de langue avec garde-fous) → Réponse + article source
        → API FastAPI → Interface Streamlit → Docker → mise en ligne → journal et surveillance
```

---

## 1. Où en est le projet ? (à lire en premier)

| Fait et testé ici | À faire par vous (je ne pouvais pas le faire depuis mon environnement) |
|---|---|
| Extraction PDF, découpage en articles, contrôle d'intégrité, intégration des lois modificatives | **Télécharger le PDF** du Code et le placer dans `data/raw/` (voir §3) |
| 8 moteurs de recherche (TF-IDF, BM25, hybrides ; embeddings optionnels) | **Intégrer les textes des lois modificatives** (`data/modifications.json`) |
| Benchmark équitable, réglage du seuil, intervalles de confiance, règle de décision | **Écrire vos 50 questions** (`tests/questions.csv`, voir `docs/05`) |
| Génération avec garde-fous (citations, chiffres, repli) | **Choisir et tester un modèle de langue** (optionnel, §6) |
| API FastAPI, interface Streamlit, journal, surveillance | **Lancer le benchmark sur le vrai Code** et reporter les chiffres dans le rapport |
| 116 tests automatiques qui passent | **Construire l'image Docker et mettre en ligne** (le Docker n'a pas pu être testé ici) |
| Documents : rapport, présentation, plan, questions de soutenance | **Compléter le rapport** avec VOS résultats |

> **Important :** le projet est livré avec un **échantillon de 22 articles paraphrasés** (`data/echantillon/`) pour que tout fonctionne tout de suite. Ce n'est **pas** le texte officiel. Les chiffres obtenus sur l'échantillon ne prouvent rien sur le vrai Code : ne les mettez pas dans votre rapport. L'application affiche un avertissement tant que les données officielles ne sont pas préparées.

---

## 2. Démarrage rapide (démonstration sur l'échantillon, 5 minutes)

```bash
# 1. Environnement (au choix)
conda create -n codetravail python=3.11 -y && conda activate codetravail
#    ou : python -m venv .venv  puis activer .venv

# 2. Installation
pip install -r requirements-dev.txt

# 3. Vérifier que tout marche
pytest

# 4. Poser une question en ligne de commande
python -m src.cli "Quel est l'âge minimum pour travailler ?"

# 5. Lancer l'interface web
streamlit run app/interface.py
```

---

## 3. Le parcours complet, étape par étape

### Étape 1 : les données
1. Téléchargez le Code du travail (PDF) et enregistrez-le sous `data/raw/code_du_travail_djibouti.pdf`.
   Sources trouvées lors des recherches (copies, pas des sources officielles) :
   - https://www.icnl.org/wp-content/uploads/Djibouti_labcode.pdf
   - https://www4.aucegypt.edu/CMRS/Files/133%202006.pdf (copie du site de la Présidence en 2017)
   - Journal officiel : https://www.journalofficiel.dj/
2. Lancez la préparation :
   ```bash
   python -m src.preparer
   ```
   Le script affiche le **nombre d'articles**, les **numéros manquants**, les doublons et les articles très courts. D'après ma lecture partielle, le texte devrait aller jusqu'à l'article 299 : c'est une indication, pas un comptage. **Corrigez les numéros manquants à la main** dans `data/processed/code_brut.txt`, puis relancez avec `python -m src.preparer --texte data/processed/code_brut.txt`.
3. Intégrez les modifications du Code (la loi de 2019 a par exemple changé l'article 113) :
   ```bash
   cp data/modifications_modele.json data/modifications.json   # Windows : copy
   ```
   Ouvrez `data/modifications.json`, et pour chaque entrée collez dans `"texte"` le **texte complet du nouvel article**, lu dans la loi modificative. Une entrée avec un texte vide est ignorée (et signalée). Puis relancez `python -m src.preparer --texte data/processed/code_brut.txt`.
4. Comparez **deux copies** du PDF sur 3 ou 4 articles : le texte doit être identique. Notez-le dans le rapport.

### Étape 2 : les questions de test
Suivez `docs/05_construire_les_questions.md`. Résultat : `tests/questions.csv` avec 50 questions (30 de réglage et 20 de test final, dont 10 hors sujet : 5 + 5). Modèle : `tests/questions_exemple.csv`.

### Étape 3 : comparer les moteurs de recherche
```bash
python -m src.evaluation
```
Le script règle le seuil de refus de chaque moteur **sur le jeu de réglage uniquement**, mesure sur le jeu de **test**, applique la règle de décision écrite dans `src/evaluation.py`, et écrit :
- `resultats/comparaison.md` : les tableaux à copier dans le rapport ;
- `resultats/comparaison_test.csv` et `comparaison_reglage.csv` ;
- `resultats/gagnant.json` : le moteur et le seuil que l'application utilisera automatiquement.

Pour tester les embeddings (recherche par le sens) : `pip install -r requirements-embeddings.txt` puis relancez. Ce moteur n'a **pas pu être testé ici** (le modèle ne se télécharge pas depuis mon environnement) : vérifiez-le chez vous.

### Étape 4 : la rédaction de la réponse (optionnel mais recommandé)
Par défaut, l'application affiche l'article trouvé (mode « extractif », zéro invention possible). Pour ajouter une explication en phrases simples, voir §6, puis :
```bash
python -m src.evaluation_reponses --jeu test --max 20
```
Relisez `resultats/reponses_a_relire.csv` et remplissez la colonne `fidele_manuel`.

### Étape 5 : l'application
```bash
uvicorn app.api:app --reload          # API : http://localhost:8000/docs
streamlit run app/interface.py        # interface (appel direct)
API_URL=http://localhost:8000 streamlit run app/interface.py   # interface via l'API
```
Sous Windows PowerShell : `$env:API_URL="http://localhost:8000"; streamlit run app/interface.py`.

### Étape 6 : Docker et mise en ligne
```bash
docker compose up --build            # API sur :8000, interface sur :8501
```
Voir `docs/06_deploiement.md` (hébergement, code QR, plan B).

### Étape 7 : surveillance
```bash
python -m src.surveillance           # taux de refus, confiance moyenne, questions refusées fréquentes
```

---

## 4. Arborescence

```
src/            le code (extraction, découpage, recherche, génération, pipeline, évaluation, journal)
app/            api.py (FastAPI) et interface.py (Streamlit)
data/           raw/ (PDF), processed/ (articles.json), echantillon/ (démo), modifications_modele.json
tests/          116 tests automatiques + questions_exemple.csv (modèle de vos questions)
resultats/      sorties du benchmark (gagnant.json lu par l'application)
journal/        questions et retours des utilisateurs (non versionné)
docs/           proposition au professeur, rapport, présentation, plan, questions de soutenance
Dockerfile, docker-compose.yml, config_production.json, .env.example
```

## 5. Comment l'application choisit son moteur
Ordre de priorité : variables d'environnement (`MOTEUR`, `SEUIL`) → `resultats/gagnant.json` (écrit par le benchmark) → `config_production.json` → valeurs par défaut. Le seuil de `config_production.json` (0,15) n'est **qu'une valeur de départ** : seul le benchmark sur vos vraies questions le justifie.

## 6. Brancher un modèle de langue (facultatif)
Copiez `.env.example` en `.env`, puis choisissez `LLM_PROVIDER` :

| Valeur | Usage | Variables |
|---|---|---|
| `aucun` (défaut) | affiche l'article trouvé | — |
| `anthropic` | API Anthropic | `ANTHROPIC_API_KEY`, `LLM_MODEL` |
| `openai_compatible` | Groq, Mistral, OpenRouter, etc. | `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `LLM_MODEL` |
| `ollama` | modèle local gratuit (machine puissante) | `OLLAMA_URL`, `LLM_MODEL` |

Vérifiez les noms de modèles, prix et limites dans la documentation du fournisseur. **Le code d'appel aux API n'a pas pu être testé avec un vrai service ici** : seuls les garde-fous sont testés (avec un faux modèle). Faites un premier essai avec 3 questions avant de lancer l'évaluation.

Garde-fous (testés) : le modèle ne reçoit que les articles trouvés ; une citation d'un article non fourni remplace la réponse par l'article lui-même ; un chiffre absent des articles est signalé (ou bloqué avec `VERIF_CHIFFRES=strict`) ; `NON_TROUVE` déclenche un refus ; une panne du modèle déclenche un repli sur l'article.

## 7. Limites assumées (à écrire dans le rapport)
- Copies non officielles du Code ; le texte de 2006 a été modifié, et **une révision complète est annoncée** : mettre à jour = remplacer le PDF et relancer `python -m src.preparer`, puis le benchmark.
- Information générale, **pas un conseil juridique**. Les zones franches relèvent d'une législation particulière.
- Un jeu de test de 15 questions donne des intervalles de confiance larges (colonne `ic95_rappel@3`). Plus de questions = résultats plus fiables.
- Français uniquement. Le somali est une extension possible, à valider avec un locuteur.
- Les questions sont journalisées : prévenez l'utilisateur (c'est fait dans l'interface) ou mettez `LOG_QUESTIONS=0`.

## 8. Sources
- Code du travail, loi n° 133/AN/05/5ème L du 28 janvier 2006, Journal officiel de la République de Djibouti.
- Textes modificatifs : https://ccd.dj/wp-content/uploads/2022/06/Textes-modifiant-ou-completant-le-Code-du-Travail.pdf
- Cours Full Stack Deep Learning 2022 : https://fullstackdeeplearning.com/course/2022/ (Lecture 5 *Deployment*, Lab 7 *Web Deployment*, Lab 8 *Model Monitoring*) et projets d'étudiants : https://fullstackdeeplearning.com/course/2022/project-showcase/

## Rapport LaTeX
Le dossier `rapport/` contient le rapport complet (`main.tex`, PDF dans `rapport/rapport.pdf`). Après avoir lancé votre vrai benchmark : `cd rapport && make` régénère figures, tableaux et PDF avec VOS résultats (compilation avec XeLaTeX). Cherchez les « [À COMPLÉTER] » en rouge.

## Limite connue (à citer dans le rapport)
Un moteur lexical peut répondre à tort à une question très générique dont un seul mot utile apparaît dans un article (ex. « Qu'est-ce qu'un contrat de travail ? » sur l'échantillon, qui n'a pas d'article de définition). Mesure : ajouter de telles questions « article absent » (type `hors_sujet`) au jeu de réglage ; piste : moteur d'embeddings. Avec le vrai Code, vérifiez que ces questions retrouvent leur article.

## Plateforme (interface complète)
`streamlit run plateforme/app.py` : barre latérale (Accueil, Assistant, Tableau de bord, Historique, À propos), discussion avec articles cités, refus, avis « utile / pas utile », tableau de bord (benchmark + journal). Images : `plateforme/assets/` (logo et illustrations générés par `python plateforme/make_assets.py`). Pour utiliser VOS photos ou votre logo : remplacez `logo.png`, `logo_blanc.png`, `fond_accueil.jpg`, `fond_port.jpg`, `bandeau_travail.jpg`, `bureau.jpg`, `justice.jpg` en gardant les noms. Avec l'API : `API_URL=http://localhost:8000 streamlit run plateforme/app.py`.
Les images de fond de la plateforme viennent de votre photo `plateforme/assets/source_accueil.jpg` (recadrages automatiques : `python plateforme/make_assets.py`). Pour changer de photo, remplacez ce fichier puis relancez la commande.

## Matrices du modèle gagnant (confusion et erreurs recherche × lecture)

```
python -m src.matrices                 # jeu de test, moteur en production → resultats/matrice_*.csv
python -m src.matrices --jeu tous
LLM_PROVIDER=anthropic python -m src.matrices     # mesure aussi la lecture par un modèle de langue
```

- **Matrice de confusion** : type de question (normale, reformulée, hors sujet) × décision (bon article en tête, mauvais article, refus).
- **Matrice des erreurs** : issue de la **recherche** (bon article rang 1, rang 2-3, non fourni, faux refus, hors sujet répondu / refusé) × issue de la **lecture** (fidèle, citation invalide, chiffre absent des articles, repli, NON_TROUVE).
- `matrice_detail.csv` liste chaque question avec sa catégorie : c'est la base de l'analyse d'erreurs.
- Sans modèle de langue, la réponse est une copie de l'article : **aucune erreur de lecture n'est possible**, les colonnes correspondantes restent à 0. Pour que cette matrice mesure vraiment la lecture, il faut choisir un fournisseur (`LLM_PROVIDER`).
- Affichées dans le **Tableau de bord** de la plateforme et dans le rapport (chapitre Résultats, sections « Matrice de confusion » et « Erreurs de recherche et de lecture »). Sur l'échantillon, ce sont des chiffres de démonstration.


## Données réelles et protocole (décembre 2026)

- `data/raw/` : copie ICNL du Code du travail (base), copie du Journal officiel (comparaison), loi 109/AN/10/6ème L et recueil des textes modificatifs.
- `data/modifications.json` : articles 41, 113, 214, 215 remplacés, 289 complété, 205 bis ajouté. La loi 221/AN/17/8ème L (CDD/CDI) n'est **pas** intégrée : son texte n'était pas fourni.
- Une correction OCR (`corriger_ocr`) rétablit les articles 247 et 256 (« Artic1e »). Résultat : 300 articles, aucun numéro manquant.
- `tests/questions.csv` : 50 questions (30 réglage, 20 test) rédigées en brouillon : à relire et compléter par le binôme.
- Moteurs « couverture » (`bm25_couverture`, `bm25_racines_couverture`) et table de sigles (CDI, CDD, SMIG) ajoutés après un premier essai sans gagnant : voir le rapport, section « Déroulement réel du benchmark ».
- Limite connue : « Qu'est-ce qu'un contrat de travail ? » renvoie encore un mauvais article (l'article 7 est attendu).

## Validation sur des jeux neufs

`python -m src.validation [fichier.csv] [nom]` évalue les moteurs sur des questions jamais utilisées, avec les seuils réglés sur le jeu de réglage.

| Jeu | rappel@1 | rappel@3 | refus correct | faux refus |
|---|---|---|---|---|
| Test (20 q., après correction « Djibouti ») | 0,73 | 0,93 | 0,80 | 0,07 |
| Série 1 (40 q., avant correction) | 0,67 | 0,83 | 0,70 | 0,07 |
| Série 2 (44 q., jamais vue) | 0,62 | 0,75 | 0,58 | 0,22 |

« Djibouti » et « République » sont des mots vides du domaine (ils faisaient accepter des hors sujet via l'article 299). Seule la série 2 est indépendante de cette correction. Erreurs principales : langage courant éloigné du texte du Code, et hors sujet qui parlent de salaire ou d'entreprise. Fichiers : `tests/questions_validation*.csv`, `resultats/validation_*.csv`.

Relecture des 134 questions : une seule étiquette corrigée (t14 : article 42 et non 113).

## Option modèle de langue (LLM)

Avec `LLM_PROVIDER` (`anthropic`, `openai_compatible` ou `ollama`) : (1) le modèle réécrit la question avec les mots du Code avant la recherche (`REFORMULATION=non` pour couper), et répond `HORS_SUJET` aux questions étrangères au droit du travail ; (2) il rédige la réponse à partir des articles trouvés, avec les garde-fous (citations vérifiées, chiffres contrôlés, repli sur l'article). Plafond d'appels par jour : `LLM_MAX_PAR_JOUR` (300 par défaut, protège votre clé sur un Space public).
**Testé avec un faux modèle** (`tests/test_llm.py`) et **une fois avec un vrai service** (Groq, `openai/gpt-oss-120b`, sur l'application en ligne : réponse citant l'article 123). Un essai n'est pas une mesure : aucun gain chiffré. Si le modèle ne répond pas, la cause est écrite dans les journaux (`[LLM] … indisponible - HTTP 403 …`). Pour mesurer le gain : `LLM_PROVIDER=... python -m src.validation tests/questions_validation2.csv validation_2_llm`.
Ne mettez jamais la clé dans un fichier du projet : variable d'environnement, ou **Settings > Secrets** sur Hugging Face.


## Version 1.1.0 : accès aux articles, choix de K, versionnement

- **Lire un article en entier :** dans l'assistant, écrivez « article 8 » (ou « articles 8 à 10 », « art. 205 bis »). Page **Articles** de la plateforme pour tout parcourir. API : `GET /article/8`, `GET /articles`.
- **Choisir K (nombre d'articles affichés) :** boutons Top 1, 3, 5, 10, Tous (30 max) au-dessus du chat ; défaut 5 (variable `K` ou `config_production.json`). API : champ `k` de `POST /question`. Le refus ne dépend pas de K ; le modèle de langue ne reçoit jamais plus de 5 articles. Rappel mesuré (102 questions, moteur retenu) : rappel@1 0,68 ; @3 0,81 ; @5 0,86 ; @10 0,94 (`resultats/rappel_selon_k.csv`).
- **Versions :** fichier `VERSION` (1.1.0), `CHANGELOG.md`, affichage dans la barre latérale et la page « À propos » (plateforme, texte du Code avec empreinte, moteur et seuil), route `/version`.
