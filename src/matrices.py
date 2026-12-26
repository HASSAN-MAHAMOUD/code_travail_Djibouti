"""Matrices d'évaluation du modèle gagnant : confusion (décision) et erreurs (recherche x lecture).

1. MATRICE DE CONFUSION : que fait le système face à chaque type de question ?
     lignes   = type de question (normale, reformulée, hors sujet)
     colonnes = Bon article en tête | Mauvais article | Refus
   + version binaire : (question du sujet / hors sujet) x (le système répond / refuse).

2. MATRICE DES ERREURS RECHERCHE x LECTURE : à quelle étape se trompe-t-on ?
     lignes   = issue de la RECHERCHE (bon article au rang 1, rang 2-3, non fourni, faux refus, hors sujet...)
     colonnes = issue de la LECTURE (réponse fidèle, citation invalide, chiffre absent des articles, repli, sans objet)
   La lecture n'est évaluée que si des articles ont été fournis au lecteur. Sans modèle de langue (réponse extractive :
   le texte est recopié), aucune erreur de lecture n'est possible : la colonne « fidèle » contient alors tout ce qui a été
   livré. Un NON_TROUVE du modèle sur une question hors sujet est un refus correct, pas une erreur.

Usage :
    python -m src.matrices                   # jeu de test, moteur gagnant, fichiers dans resultats/
    python -m src.matrices --jeu tous
    LLM_PROVIDER=anthropic python -m src.matrices      # évalue aussi la lecture par le modèle de langue
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

from . import config
from .evaluation import _attendus, charger_questions
from .generation import chiffres_inconnus, citations_dans
from .pipeline import construire_assistant

TYPES = ["normale", "reformulee", "hors_sujet"]
NOMS_TYPES = {"normale": "Question normale", "reformulee": "Question reformulée", "hors_sujet": "Hors sujet"}
COL_CONFUSION = ["Bon article en tête", "Mauvais article", "Refus"]

LIG_RECHERCHE = [
    "Bon article au rang 1",
    "Bon article au rang 2 ou 3",
    "Bon article non fourni (rang > 3 ou absent)",
    "Faux refus (question du sujet refusée)",
    "Hors sujet répondu à tort",
    "Hors sujet refusé (correct)",
]
COL_LECTURE = ["Lecture fidèle", "Citation invalide", "Chiffre absent des articles", "Repli sur l'extrait",
               "Modèle : NON_TROUVE", "Sans objet (refus)"]
# lignes où une erreur de recherche a eu lieu (pour le résumé)
ERREURS_RECHERCHE = LIG_RECHERCHE[1:5]


def _rang(ids, attendus):
    return next((i + 1 for i, x in enumerate(ids) if x.lower() in attendus), None)


def _issue_lecture(res: dict) -> str:
    """Issue de l'étape « lecture » d'après ce que la génération a réellement fait (voir src/generation.py).

    - extractif : le texte de l'article est recopié, il ne peut donc pas être déformé -> fidèle ;
    - llm : réponse du modèle gardée ; si les garde-fous ont levé une alerte, ce sont des nombres absents des articles ;
    - repli_extractif : réponse du modèle rejetée (citation invalide, modèle muet, ou nombres en mode strict) ;
    - llm_non_trouve : le modèle a répondu NON_TROUVE alors qu'on lui avait fourni des articles.
    """
    mode, alertes = res["mode"], " ".join(res.get("alertes", []))
    if mode in ("refus_seuil", "llm_hors_sujet") or res["statut"] == "invalide":
        return COL_LECTURE[5]
    if mode == "llm_non_trouve":
        return COL_LECTURE[4]
    if mode == "repli_extractif":
        return COL_LECTURE[1] if "Citation invalide" in alertes else COL_LECTURE[3]
    if mode == "llm" and alertes:
        return COL_LECTURE[2]
    return COL_LECTURE[0]


def classer_questions(assistant, df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par question : issue de la recherche, de la décision et de la lecture."""
    lignes = []
    for q in df.itertuples():
        hors = q.type == "hors_sujet"
        ids, _ = assistant.moteur.chercher(q.question, k=10)
        attendus = _attendus(q.article_attendu)
        rang = None if hors else _rang(ids, attendus)
        res = assistant.repondre(q.question)
        lecture = _issue_lecture(res)
        refus_seuil = res["mode"] in ("refus_seuil", "llm_hors_sujet")
        repond = res["statut"] == "ok"
        if hors:
            recherche = LIG_RECHERCHE[4] if repond else LIG_RECHERCHE[5]
            decision = "Mauvais article" if repond else "Refus"
        elif refus_seuil:
            recherche, decision = LIG_RECHERCHE[3], "Refus"
        else:  # des articles ont été fournis au lecteur (même si le modèle a ensuite répondu NON_TROUVE)
            rang_fourni = rang if rang and rang <= assistant.k else None
            recherche = LIG_RECHERCHE[0] if rang_fourni == 1 else LIG_RECHERCHE[1] if rang_fourni else LIG_RECHERCHE[2]
            decision = "Refus" if not repond else ("Bon article en tête" if rang_fourni == 1 else "Mauvais article")
        lignes.append(
            {
                "id": q.id, "question": q.question, "type": q.type, "jeu": q.jeu, "article_attendu": q.article_attendu,
                "rang_recherche": rang if rang else "", "article_en_tete": res["articles"][0]["id"] if repond else "",
                "confiance": res["confiance"], "decision": decision, "issue_recherche": recherche,
                "issue_lecture": lecture, "mode": res["mode"],
            }
        )
    return pd.DataFrame(lignes)


def matrice_confusion(detail: pd.DataFrame) -> pd.DataFrame:
    m = pd.crosstab(detail["type"], detail["decision"]).reindex(index=TYPES, columns=COL_CONFUSION, fill_value=0)
    m.index = [NOMS_TYPES[t] for t in m.index]
    return m


def matrice_binaire(detail: pd.DataFrame) -> pd.DataFrame:
    """Réel (sujet / hors sujet) x décision (répond / refuse)."""
    sujet = detail["type"] != "hors_sujet"
    repond = detail["decision"] != "Refus"
    return pd.DataFrame(
        [[int((sujet & repond).sum()), int((sujet & ~repond).sum())],
         [int((~sujet & repond).sum()), int((~sujet & ~repond).sum())]],
        index=["Question du sujet", "Hors sujet"], columns=["Le système répond", "Le système refuse"])


def indicateurs(detail: pd.DataFrame) -> dict:
    """Chiffres résumés, tous calculés à partir du détail."""
    b = matrice_binaire(detail).values
    vp, fn, fp, vn = int(b[0, 0]), int(b[0, 1]), int(b[1, 0]), int(b[1, 1])
    dans = detail[detail["type"] != "hors_sujet"]
    livrees = detail[detail["decision"] != "Refus"]

    def part(a, b):
        return a / b if b else float("nan")

    return {
        "n_questions": len(detail),
        "bonne_reponse": part(int((dans["decision"] == "Bon article en tête").sum()), len(dans)),
        "precision_reponse": part(vp, vp + fp),     # quand le système répond, est-ce une question du sujet ?
        "rappel_reponse": part(vp, vp + fn),        # parmi les questions du sujet, combien sont traitées ?
        "refus_correct": part(vn, vn + fp),
        "faux_refus": part(fn, vp + fn),
        "erreurs_recherche": int(detail["issue_recherche"].isin(ERREURS_RECHERCHE).sum()),
        "erreurs_lecture": int(detail["issue_lecture"].isin(COL_LECTURE[1:5]).sum() - int(((detail["type"] == "hors_sujet") & (detail["issue_lecture"] == COL_LECTURE[4])).sum())),
        "reponses_livrees": len(livrees),
    }


def matrice_erreurs(detail: pd.DataFrame) -> pd.DataFrame:
    m = pd.crosstab(detail["issue_recherche"], detail["issue_lecture"]).reindex(index=LIG_RECHERCHE, columns=COL_LECTURE, fill_value=0)
    m.index.name = "Recherche \\ Lecture"
    return m


def calculer(assistant, df: pd.DataFrame) -> dict:
    detail = classer_questions(assistant, df)
    return {"detail": detail, "confusion": matrice_confusion(detail), "binaire": matrice_binaire(detail),
            "erreurs": matrice_erreurs(detail), "indicateurs": indicateurs(detail)}


def ecrire(resultats: dict, sortie: Path, suffixe: str = ""):
    sortie.mkdir(parents=True, exist_ok=True)
    resultats["confusion"].to_csv(sortie / f"matrice_confusion{suffixe}.csv", encoding="utf-8-sig")
    resultats["binaire"].to_csv(sortie / f"matrice_binaire{suffixe}.csv", encoding="utf-8-sig")
    resultats["erreurs"].to_csv(sortie / f"matrice_erreurs{suffixe}.csv", encoding="utf-8-sig")
    resultats["detail"].to_csv(sortie / f"matrice_detail{suffixe}.csv", index=False, encoding="utf-8-sig")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--questions", help="CSV de questions")
    p.add_argument("--jeu", default="test", choices=["test", "reglage", "tous"])
    p.add_argument("--sortie", default=str(config.RESULTATS))
    args = p.parse_args(argv)
    chemin = Path(args.questions) if args.questions else (config.QUESTIONS if config.QUESTIONS.exists() else config.QUESTIONS_EXEMPLE)
    assistant = construire_assistant()
    if chemin == config.QUESTIONS_EXEMPLE and assistant.origine_donnees != "echantillon":
        print("ERREUR : tests/questions_exemple.csv ne correspond qu'à l'échantillon. Créez tests/questions.csv (voir docs/05).")
        return 1
    df = charger_questions(chemin)
    if args.jeu != "tous":
        df = df[df["jeu"] == args.jeu]
    if df.empty:
        print("ERREUR : aucune question pour ce jeu.")
        return 1
    r = calculer(assistant, df)
    ecrire(r, Path(args.sortie))
    info = assistant.informations()
    print(f"Moteur : {info['moteur']} (seuil {info['seuil']}) | rédaction : {info['fournisseur']} | données : {info['origine_donnees']} | jeu : {args.jeu} ({len(df)} questions)\n")
    print("Matrice de confusion (lignes : type de question ; colonnes : ce que fait le système)\n", r["confusion"].to_string(), "\n")
    print("Matrice binaire\n", r["binaire"].to_string(), "\n")
    print("Matrice des erreurs (recherche x lecture)\n", r["erreurs"].to_string(), "\n")
    ind = r["indicateurs"]
    print(f"Erreurs de recherche : {ind['erreurs_recherche']} | erreurs de lecture : {ind['erreurs_lecture']} sur {ind['reponses_livrees']} réponses livrées")
    print(f"Fichiers dans {args.sortie} (matrice_*.csv ; matrice_detail.csv liste chaque question)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
