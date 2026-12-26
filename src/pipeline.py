"""Assemblage : question -> recherche -> (refus ou) réponse sourcée."""
import hashlib
import os
import re
import time

from . import config, journal
from .donnees import charger_articles, lire_json
from .generation import generer, reformuler
from .recherche import construire_moteur

CONFIG_PAR_DEFAUT = {"moteur": "bm25_racines", "seuil": 0.15, "fournisseur": "aucun", "k": 5}
ARTICLES_POUR_LLM = 5  # le modèle de langue ne reçoit jamais plus de 5 articles, même si K est plus grand

# « article 8 », « art. 8 », « articles 8 et 9 », « articles 8 à 10 », « article 205 bis »
_NUMERO = r"\d{1,3}(?!\d)(?:\s*(?:bis|ter))?"
RE_REFERENCE = re.compile(rf"\bart(?:icles?)?\.?\s*((?:{_NUMERO})(?:\s*(?:,|;|et|ou|à|a|-)\s*(?:{_NUMERO}))*)", re.IGNORECASE)
MAX_ARTICLES_DIRECTS = 10


def references_articles(question: str) -> list[str]:
    """Numéros d'articles demandés explicitement dans la question (« l'article 8 », « articles 8 à 10 »). Liste vide sinon."""
    trouves: list[str] = []
    for m in RE_REFERENCE.finditer(question):
        groupe = m.group(1)
        if re.search(r"\d\s*(?:à|a|-)\s*\d", groupe, re.IGNORECASE):  # intervalle : 8 à 10
            bornes = [int(x) for x in re.findall(r"\d+", groupe)]
            if len(bornes) == 2 and bornes[0] <= bornes[1]:
                trouves += [str(n) for n in range(bornes[0], min(bornes[1], bornes[0] + MAX_ARTICLES_DIRECTS - 1) + 1)]
                continue
        for n, suffixe in re.findall(r"(\d{1,3})(?!\d)(?:\s*(bis|ter))?", groupe, re.IGNORECASE):
            trouves.append(f"{int(n)} {suffixe.lower()}".strip())
    vus: list[str] = []
    for t in trouves:
        if t not in vus:
            vus.append(t)
    return vus[:MAX_ARTICLES_DIRECTS]


class Assistant:
    def __init__(self, articles, moteur, seuil, fournisseur="aucun", k=3, origine_donnees="inconnue", avertissements=None):
        self.articles = articles
        self.index = {a["id"]: a for a in articles}
        self.moteur = moteur
        self.seuil = float(seuil)
        self.fournisseur = fournisseur
        self.k = int(k)
        self.origine_donnees = origine_donnees
        self.avertissements = avertissements or []

    def informations(self) -> dict:
        return {
            "moteur": self.moteur.nom,
            "seuil": self.seuil,
            "fournisseur": self.fournisseur,
            "origine_donnees": self.origine_donnees,
            "nombre_articles": len(self.articles),
            "version_code": config.VERSION_BASE,
            "version_application": config.VERSION_APP,
            "version_donnees": self.version_donnees(),
            "version_moteur": f"{self.moteur.nom}@{self.seuil}",
            "k_par_defaut": self.k,
            "k_max": config.K_MAX,
            "avertissements": self.avertissements,
        }

    def version_donnees(self) -> str:
        """Empreinte courte du contenu des articles : change dès qu'un texte change."""
        contenu = "\n".join(f"{a['id']}|{a['texte']}" for a in self.articles)
        return f"{len(self.articles)} articles • empreinte {hashlib.sha256(contenu.encode('utf-8')).hexdigest()[:8]}"

    def liste_articles(self) -> list[dict]:
        return [{"id": a["id"], "intitule": a.get("intitule", "")} for a in self.articles]

    def article(self, reference: str):
        """Article complet à partir de son numéro (« 8 », « 205 bis »), ou None."""
        cle = " ".join(str(reference).lower().split())
        return self.index.get(cle)

    def _resultat(self, statut, texte, confiance, articles, mode, alertes, debut, scores=None):
        liste = [
            {"id": a["id"], "intitule": a.get("intitule", ""), "version": a.get("version", ""), "texte": a["texte"]}
            for a in articles
        ]
        for i, a in enumerate(liste):
            if scores and i < len(scores):
                a["score"] = round(float(scores[i]), 3)
        return {
            "statut": statut,  # ok | refus | invalide
            "reponse": texte,
            "confiance": round(float(confiance), 3),
            "articles": liste,
            "k": len(liste),
            "alertes": alertes,
            "moteur": self.moteur.nom,
            "mode": mode,
            "origine_donnees": self.origine_donnees,
            "avertissement": config.AVERTISSEMENT,
            "duree_s": round(time.perf_counter() - debut, 3),
        }

    def _acces_direct(self, q: str, references: list[str], debut, journaliser: bool) -> dict:
        """« Donne-moi l'article 8 » : renvoie le texte complet de l'article demandé, sans passer par la recherche."""
        trouves = [a for a in (self.article(r) for r in references) if a]
        absents = [r for r in references if not self.article(r)]
        if not trouves:
            texte = (f"L'article {', '.join(absents)} n'existe pas dans le Code du travail chargé "
                     f"({len(self.articles)} articles, numérotés de 1 à {max(a['numero'] for a in self.articles)}).")
            resultat = self._resultat("refus", texte, 0.0, [], "article_inconnu", [], debut)
        else:
            blocs = [f"Article {a['id']} — {a.get('version', '')}\n{a.get('intitule', '')}\n\n{a['texte']}" for a in trouves]
            alertes = [f"L'article {r} n'existe pas dans le Code chargé." for r in absents]
            resultat = self._resultat("ok", "\n\n———\n\n".join(blocs), 1.0, trouves, "article_direct", alertes, debut)
        if journaliser:
            resultat["id_reponse"] = journal.enregistrer_question(q, resultat)
        return resultat

    def repondre(self, question: str, journaliser: bool = False, k: int | None = None) -> dict:
        """k = nombre d'articles à renvoyer (1 à K_MAX) ; par défaut, la valeur de la configuration."""
        debut = time.perf_counter()
        q = (question or "").strip()
        if not 3 <= len(q) <= 500:
            return self._resultat("invalide", "Posez une question de 3 à 500 caractères.", 0.0, [], "aucun", [], debut)
        try:
            k = self.k if k is None else int(k)
        except (TypeError, ValueError):
            k = self.k
        k = max(1, min(k, config.K_MAX))

        references = references_articles(q)
        if references:
            return self._acces_direct(q, references, debut, journaliser)

        reformulee = None
        if self.fournisseur != "aucun":
            reformulee, etat = reformuler(q, self.fournisseur)
            if etat == "hors_sujet":
                resultat = self._resultat("refus", config.MESSAGE_REFUS, 0.0, [], "llm_hors_sujet", [], debut)
                if journaliser:
                    resultat["id_reponse"] = journal.enregistrer_question(q, resultat)
                return resultat

        ids, scores, confiance = self.moteur.classer(q, k=k)
        if reformulee:  # on garde la meilleure des deux recherches (question d'origine / question reformulée)
            ids2, scores2, confiance2 = self.moteur.classer(reformulee, k=k)
            if ids2 and confiance2 > confiance:
                ids, scores, confiance = ids2, scores2, confiance2
            else:
                reformulee = None  # la reformulation n'a pas aidé : on ne l'affiche pas
        if not ids or confiance < self.seuil:
            resultat = self._resultat("refus", config.MESSAGE_REFUS, confiance, [], "refus_seuil", [], debut)
        else:
            trouves = [self.index[i] for i in ids]
            texte, mode, alertes = generer(q, trouves[:ARTICLES_POUR_LLM], self.fournisseur)
            if texte is None:
                resultat = self._resultat("refus", config.MESSAGE_REFUS, confiance, [], mode, alertes, debut)
            else:
                resultat = self._resultat("ok", texte, confiance, trouves, mode, alertes, debut, scores)
        if reformulee:
            resultat["question_reformulee"] = reformulee
        if journaliser:
            resultat["id_reponse"] = journal.enregistrer_question(q, resultat)
        return resultat


def construire_assistant(articles_chemin=None) -> Assistant:
    """Construit l'assistant avec, par ordre de priorité : variables d'environnement,
    resultats/gagnant.json (écrit par le benchmark), config_production.json, valeurs par défaut."""
    articles, origine = charger_articles(articles_chemin)
    cfg = dict(CONFIG_PAR_DEFAUT)
    avertissements = []
    for source in (config.CONFIG_PRODUCTION, config.GAGNANT):
        if source.exists():
            contenu = lire_json(source)
            cfg.update({k: v for k, v in contenu.items() if k in cfg})
            if source == config.GAGNANT and contenu.get("origine_donnees") not in (None, origine):
                avertissements.append(
                    f"Le moteur gagnant a été choisi sur des données « {contenu.get('origine_donnees')} » "
                    f"mais l'application utilise des données « {origine} » : relancez le benchmark."
                )
    cfg["moteur"] = os.environ.get("MOTEUR", cfg["moteur"])
    cfg["seuil"] = float(os.environ.get("SEUIL", cfg["seuil"]))
    cfg["fournisseur"] = os.environ.get("LLM_PROVIDER", cfg["fournisseur"])
    cfg["k"] = int(os.environ.get("K", cfg["k"]))
    if origine == "echantillon":
        avertissements.append("Données d'échantillon : ce n'est pas le texte officiel complet du Code du travail.")
    moteur = construire_moteur(cfg["moteur"], articles)
    return Assistant(articles, moteur, cfg["seuil"], cfg["fournisseur"], cfg["k"], origine, avertissements)
