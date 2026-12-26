"""Moteurs de recherche d'articles. Tous partagent la même interface :

    moteur.chercher(question, k) -> (liste d'identifiants d'articles triés, confiance entre 0 et 1)

La confiance sert au refus : si elle est sous le seuil, l'assistant répond « je n'ai pas trouvé ».
"""
import math
from collections import Counter, defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .textes import tokens


class MoteurIndisponible(RuntimeError):
    """Le moteur demandé ne peut pas être construit (bibliothèque ou modèle absent)."""


def texte_indexe(article: dict) -> str:
    return f"{article.get('intitule', '')} {article['texte']}"


class Moteur:
    nom = "base"

    def __init__(self, articles: list[dict]):
        self.articles = articles
        self.ids = [a["id"] for a in articles]

    def scores(self, question: str) -> np.ndarray:  # un score dans [0, 1] par article
        raise NotImplementedError

    def chercher(self, question: str, k: int = 3):
        s = self.scores(question)
        if s.size == 0 or float(s.max()) <= 0.0:
            return [], 0.0
        ordre = np.argsort(-s, kind="stable")[:k]
        return [self.ids[i] for i in ordre], float(s[ordre[0]])


    def classer(self, question: str, k: int = 5):
        """Comme chercher, mais renvoie aussi le score de chaque article : (ids, scores, confiance). Seuls les scores > 0 sont gardés."""
        s = self.scores(question)
        if s.size == 0 or float(s.max()) <= 0.0:
            return [], [], 0.0
        ordre = [i for i in np.argsort(-s, kind="stable")[:k] if s[i] > 0]
        return [self.ids[i] for i in ordre], [float(s[i]) for i in ordre], float(s[ordre[0]])


class MoteurTfidf(Moteur):
    def __init__(self, articles, ngrams=(1, 1), racines=False, nom="tfidf"):
        super().__init__(articles)
        self.nom = nom
        self.vectoriseur = TfidfVectorizer(
            tokenizer=lambda s: tokens(s, racines),
            lowercase=False,
            token_pattern=None,
            ngram_range=ngrams,
            sublinear_tf=True,
        )
        self.matrice = self.vectoriseur.fit_transform([texte_indexe(a) for a in articles])

    def scores(self, question):
        return cosine_similarity(self.vectoriseur.transform([question]), self.matrice)[0]


class MoteurBM25(Moteur):
    """BM25 (Okapi). Le score est ramené à [0, 1] en le divisant par le maximum théorique de la question."""

    def __init__(self, articles, racines=False, k1=1.5, b=0.75, nom="bm25", couverture=False):
        super().__init__(articles)
        self.nom, self.racines, self.k1, self.b, self.couverture = nom, racines, k1, b, couverture
        docs = [tokens(texte_indexe(a), racines) for a in articles]
        self.longueurs = np.array([max(len(d), 1) for d in docs], dtype=float)
        self.moyenne = float(self.longueurs.mean()) if len(docs) else 1.0
        n = len(docs)
        frequence_doc = Counter()
        for d in docs:
            frequence_doc.update(set(d))
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in frequence_doc.items()}
        self.idf_inconnu = math.log(1 + (n - 1 + 0.5) / (1 + 0.5))  # poids d'un mot jamais vu : celui du mot le plus rare
        self.postings = defaultdict(list)  # mot -> [(index_article, fréquence)]
        for i, d in enumerate(docs):
            for mot, f in Counter(d).items():
                self.postings[mot].append((i, f))

    def scores(self, question):
        s = np.zeros(len(self.ids))
        tous = set(tokens(question, self.racines))
        mots = {t for t in tous if t in self.idf}
        if not mots:
            return s
        maximum = sum(self.idf[t] * (self.k1 + 1) for t in mots)
        if self.couverture:
            # « couverture » : un mot de la question que le Code ne contient jamais compte comme NON trouvé.
            # Sans cela il est ignoré, et une question hors sujet dont un seul mot figure dans le Code (« Djibouti »)
            # obtient une confiance élevée.
            maximum += sum(self.idf_inconnu * (self.k1 + 1) for t in tous if t not in self.idf)
        for t in mots:
            for i, f in self.postings[t]:
                norme = f + self.k1 * (1 - self.b + self.b * self.longueurs[i] / self.moyenne)
                s[i] += self.idf[t] * f * (self.k1 + 1) / norme
        return s / maximum


def _morceaux(texte: str, taille: int = 500, recouvrement: int = 100) -> list[str]:
    if len(texte) <= taille:
        return [texte]
    pas = taille - recouvrement
    return [texte[i : i + taille] for i in range(0, max(len(texte) - recouvrement, 1), pas)]


class MoteurEmbeddings(Moteur):
    """Recherche par le sens, avec un modèle multilingue (sentence-transformers).
    Les articles longs sont coupés en morceaux ; le score d'un article est celui de son meilleur morceau."""

    MODELE = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    def __init__(self, articles, modele=None, nom="embeddings"):
        super().__init__(articles)
        self.nom = nom
        try:
            from sentence_transformers import SentenceTransformer

            self.modele = SentenceTransformer(modele or self.MODELE)
        except Exception as e:  # bibliothèque absente ou modèle non téléchargeable
            raise MoteurIndisponible(f"embeddings indisponibles : {e}") from e
        textes, self.proprietaire = [], []
        for i, a in enumerate(articles):
            for m in _morceaux(texte_indexe(a)):
                textes.append(m)
                self.proprietaire.append(i)
        self.proprietaire = np.array(self.proprietaire)
        self.vecteurs = self.modele.encode(textes, normalize_embeddings=True, show_progress_bar=False)

    def scores(self, question):
        v = self.modele.encode([question], normalize_embeddings=True, show_progress_bar=False)[0]
        sim = np.clip(self.vecteurs @ v, 0.0, 1.0)
        s = np.zeros(len(self.ids))
        np.maximum.at(s, self.proprietaire, sim)
        return s


class MoteurHybride(Moteur):
    """Moyenne pondérée des scores de deux moteurs : alpha * A + (1 - alpha) * B."""

    def __init__(self, articles, moteur_a: Moteur, moteur_b: Moteur, alpha=0.5, nom="hybride"):
        super().__init__(articles)
        self.nom, self.a, self.b, self.alpha = nom, moteur_a, moteur_b, alpha

    def scores(self, question):
        return self.alpha * self.a.scores(question) + (1 - self.alpha) * self.b.scores(question)


NOMS_MOTEURS = [
    "tfidf",
    "tfidf_racines",
    "tfidf_bigrammes",
    "bm25",
    "bm25_racines",
    "bm25_couverture",
    "bm25_racines_couverture",
    "hybride_lexical",
    "embeddings",
    "hybride_embeddings",
]


def construire_moteur(nom: str, articles: list[dict]) -> Moteur:
    if nom == "tfidf":
        return MoteurTfidf(articles, nom=nom)
    if nom == "tfidf_racines":
        return MoteurTfidf(articles, racines=True, nom=nom)
    if nom == "tfidf_bigrammes":
        return MoteurTfidf(articles, ngrams=(1, 2), racines=True, nom=nom)
    if nom == "bm25":
        return MoteurBM25(articles, nom=nom)
    if nom == "bm25_racines":
        return MoteurBM25(articles, racines=True, nom=nom)
    if nom == "bm25_couverture":
        return MoteurBM25(articles, nom=nom, couverture=True)
    if nom == "bm25_racines_couverture":
        return MoteurBM25(articles, racines=True, nom=nom, couverture=True)
    if nom == "hybride_lexical":
        return MoteurHybride(
            articles, MoteurBM25(articles, racines=True), MoteurTfidf(articles, ngrams=(1, 2), racines=True), nom=nom
        )
    if nom == "embeddings":
        return MoteurEmbeddings(articles, nom=nom)
    if nom == "hybride_embeddings":
        return MoteurHybride(articles, MoteurBM25(articles, racines=True), MoteurEmbeddings(articles), nom=nom)
    raise ValueError(f"Moteur inconnu : {nom}. Choix : {', '.join(NOMS_MOTEURS)}")
