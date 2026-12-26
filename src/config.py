"""Chemins et constantes du projet. Tout part de la racine du dossier."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DATA = RACINE / "data"

PDF_PAR_DEFAUT = DATA / "raw" / "code_du_travail_djibouti.pdf"
TEXTE_BRUT = DATA / "processed" / "code_brut.txt"
ARTICLES = DATA / "processed" / "articles.json"
RAPPORT_VERIFICATION = DATA / "processed" / "rapport_verification.json"
ARTICLES_ECHANTILLON = DATA / "echantillon" / "articles_echantillon.json"
MODIFICATIONS = DATA / "modifications.json"
MODIFICATIONS_MODELE = DATA / "modifications_modele.json"

QUESTIONS = RACINE / "tests" / "questions.csv"
QUESTIONS_EXEMPLE = RACINE / "tests" / "questions_exemple.csv"

RESULTATS = RACINE / "resultats"
GAGNANT = RESULTATS / "gagnant.json"
CONFIG_PRODUCTION = RACINE / "config_production.json"
JOURNAL_DIR = Path(os.environ.get("JOURNAL_DIR", RACINE / "journal"))

def _lire_version() -> str:
    try:
        return (RACINE / "VERSION").read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


VERSION_APP = _lire_version()  # numéro de version de la plateforme (fichier VERSION, voir CHANGELOG.md)
K_MAX = 30  # plafond du nombre d'articles renvoyés pour une question

VERSION_BASE = "Loi n° 133/AN/05/5ème L du 28 janvier 2006 (Code du travail)"

AVERTISSEMENT = (
    "Information générale tirée du Code du travail de la République de Djibouti. "
    "Ce n'est pas un conseil juridique : pour votre situation, consultez l'inspection "
    "du travail ou un professionnel du droit. Le Code peut avoir été modifié ou être en cours de révision."
)

MESSAGE_REFUS = (
    "Je n'ai pas trouvé d'article du Code du travail qui réponde à cette question. "
    "Essayez de la reformuler avec d'autres mots, ou contactez l'inspection du travail."
)
