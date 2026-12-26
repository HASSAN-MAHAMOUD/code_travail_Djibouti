"""Évaluer la partie « rédaction » : produit un tableau à relire à la main (fidélité).

Pour chaque question du jeu choisi, on enregistre la réponse, les articles cités, et deux contrôles automatiques
(citations valides, chiffres connus). La colonne `fidele_manuel` est à remplir par vous (oui / partiel / non / invente).

Usage :
    LLM_PROVIDER=anthropic python -m src.evaluation_reponses --jeu test --max 20
    python -m src.evaluation_reponses --jeu test            # sans modèle de langue : réponse extractive
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

from . import config
from .evaluation import charger_questions
from .generation import chiffres_inconnus, citations_dans
from .pipeline import construire_assistant


def evaluer_reponses(assistant, df: pd.DataFrame, sortie: Path) -> pd.DataFrame:
    lignes = []
    for r in df.itertuples():
        res = assistant.repondre(r.question)
        cites = citations_dans(res["reponse"])
        fournis = {a["id"] for a in res["articles"]}
        lignes.append(
            {
                "id": r.id,
                "question": r.question,
                "type": r.type,
                "article_attendu": r.article_attendu,
                "statut": res["statut"],
                "mode": res["mode"],
                "confiance": res["confiance"],
                "articles_fournis": ", ".join(sorted(fournis)),
                "articles_cites": ", ".join(sorted(cites)),
                "citations_valides": cites <= fournis if res["statut"] == "ok" else "",
                "chiffres_non_trouves": ", ".join(chiffres_inconnus(res["reponse"], res["articles"])) if res["statut"] == "ok" else "",
                "reponse": res["reponse"],
                "fidele_manuel": "",
                "commentaire": "",
            }
        )
    resultat = pd.DataFrame(lignes)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    resultat.to_csv(sortie, index=False, encoding="utf-8-sig")  # utf-8-sig : s'ouvre correctement dans Excel
    return resultat


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--questions", help="CSV de questions")
    p.add_argument("--jeu", default="test", choices=["reglage", "test"])
    p.add_argument("--max", type=int, default=20)
    p.add_argument("--sortie", default=str(config.RESULTATS / "reponses_a_relire.csv"))
    args = p.parse_args(argv)
    chemin = Path(args.questions) if args.questions else (config.QUESTIONS if config.QUESTIONS.exists() else config.QUESTIONS_EXEMPLE)
    assistant = construire_assistant()
    df = charger_questions(chemin)
    df = df[df["jeu"] == args.jeu].head(args.max)
    resultat = evaluer_reponses(assistant, df, Path(args.sortie))
    ok = resultat[resultat["statut"] == "ok"]
    print(f"{len(resultat)} questions, {len(ok)} réponses rédigées, {(resultat['statut'] == 'refus').sum()} refus.")
    if len(ok):
        invalides = (ok["citations_valides"] == False).sum()  # noqa: E712
        print(f"Citations invalides : {invalides}. Relisez maintenant {args.sortie} et remplissez « fidele_manuel ».")
    return 0


if __name__ == "__main__":
    sys.exit(main())
