"""Surveillance après la mise en production : résumé du journal des questions et des retours.

Usage : python -m src.surveillance

À regarder chaque semaine :
  - taux de refus qui monte    -> les gens posent des questions que le Code (ou le moteur) ne couvre pas ;
  - confiance moyenne qui baisse -> le vocabulaire des utilisateurs change ;
  - questions refusées fréquentes -> candidates pour de nouveaux tests ou un enrichissement du corpus ;
  - retours « pas utile » avec article correct -> à ajouter au jeu de questions de test.
"""
import json
import sys
from collections import Counter

from . import config


def _lire(nom: str) -> list[dict]:
    chemin = config.JOURNAL_DIR / nom
    if not chemin.exists():
        return []
    lignes = []
    for brut in chemin.read_text(encoding="utf-8").splitlines():
        try:
            lignes.append(json.loads(brut))
        except json.JSONDecodeError:
            continue
    return lignes


def resumer() -> dict:
    questions, retours = _lire("questions.jsonl"), _lire("retours.jsonl")
    total = len(questions)
    refus = [q for q in questions if q.get("statut") == "refus"]
    confiances = [q["confiance"] for q in questions if isinstance(q.get("confiance"), (int, float))]
    frequentes = Counter(q["question"].strip().lower() for q in refus if q.get("question"))
    pas_utile = [r for r in retours if not r.get("utile")]
    return {
        "questions": total,
        "taux_refus": (len(refus) / total) if total else None,
        "confiance_moyenne": (sum(confiances) / len(confiances)) if confiances else None,
        "questions_refusees_frequentes": frequentes.most_common(10),
        "retours": len(retours),
        "taux_utile": ((len(retours) - len(pas_utile)) / len(retours)) if retours else None,
        "corrections_proposees": [(r["id_reponse"], r["article_correct"]) for r in pas_utile if r.get("article_correct")],
    }


def main() -> int:
    r = resumer()
    if not r["questions"]:
        print(f"Aucune question enregistrée dans {config.JOURNAL_DIR}.")
        return 0
    print(f"Questions : {r['questions']}")
    print(f"Taux de refus : {r['taux_refus']:.0%}")
    if r["confiance_moyenne"] is not None:
        print(f"Confiance moyenne : {r['confiance_moyenne']:.2f}")
    print(f"Retours : {r['retours']}" + (f" (utile : {r['taux_utile']:.0%})" if r["taux_utile"] is not None else ""))
    if r["questions_refusees_frequentes"]:
        print("Questions refusées les plus fréquentes :")
        for texte, n in r["questions_refusees_frequentes"]:
            print(f"  {n} x {texte}")
    if r["corrections_proposees"]:
        print("Corrections proposées par les utilisateurs (id réponse, article correct) :", r["corrections_proposees"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
