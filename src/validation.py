"""Validation sur un jeu NEUF (tests/questions_validation.csv), évalué une seule fois.

Les seuils sont ceux réglés sur le jeu de réglage ; rien n'est réajusté ici.
Sert à vérifier que le moteur retenu ne s'est pas seulement adapté au jeu de test.
Usage : python -m src.validation [fichier.csv] [nom_de_sortie]
(défaut : tests/questions_validation.csv -> resultats/validation_neuve.csv)
"""
import json
import sys
from pathlib import Path

import pandas as pd

from . import config
from .evaluation import charger_questions, choisir_seuil, metriques
from .recherche import MoteurIndisponible, NOMS_MOTEURS, construire_moteur

RACINE = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    fichier = argv[0] if argv else "tests/questions_validation.csv"
    sortie_nom = argv[1] if len(argv) > 1 else "validation_neuve"
    articles = json.load(open(RACINE / "data/processed/articles.json", encoding="utf-8"))
    reglage = charger_questions(RACINE / "tests/questions.csv")
    reglage = reglage[reglage["jeu"] == "reglage"]
    val = charger_questions(RACINE / fichier)
    lignes = []
    for nom in NOMS_MOTEURS:
        try:
            moteur = construire_moteur(nom, articles)
        except MoteurIndisponible:
            continue
        s = choisir_seuil(moteur, reglage)
        lignes.append({"moteur": nom, "seuil": s, **metriques(moteur, val, s)})
    res = pd.DataFrame(lignes)
    sortie = Path(config.RESULTATS)
    res.to_csv(sortie / f"{sortie_nom}.csv", index=False, encoding="utf-8")
    cols = ["moteur", "seuil", "rappel@1", "rappel@3", "ic95_rappel@3", "MRR", "refus_correct", "faux_refus"]
    print(res[cols].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
