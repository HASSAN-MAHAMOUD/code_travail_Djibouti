"""Benchmark : comparer les moteurs de recherche avec EXACTEMENT les mêmes règles, puis choisir le gagnant.

Règles figées (à écrire dans le rapport AVANT de regarder les résultats) :
  - mêmes articles, mêmes questions pour tous les moteurs ;
  - le seuil de refus de chaque moteur est réglé UNIQUEMENT sur les questions du jeu « reglage » ;
  - les résultats retenus sont ceux du jeu « test », calculé une seule fois ;
  - règle de décision : (1) éliminer les moteurs dont le refus correct est < MIN_REFUS ;
    (2) prendre le meilleur rappel@3 ; (3) si l'écart est <= ECART, prendre le plus rapide.

Format du fichier de questions (CSV, UTF-8) :
  id,question,article_attendu,type,jeu
  type : normale | reformulee | hors_sujet      jeu : reglage | test
  article_attendu : numéro (ex. 56, 205 bis) ; plusieurs réponses acceptées : 56;57 ; vide pour hors_sujet

Usage :
    python -m src.evaluation                       # tests/questions.csv (ou l'exemple si absent)
    python -m src.evaluation --questions tests/questions.csv --candidats bm25_racines tfidf_racines
"""
import argparse
import datetime
import math
import sys
import time
from pathlib import Path

import pandas as pd

from . import config
from .donnees import charger_articles, ecrire_json
from .recherche import NOMS_MOTEURS, MoteurIndisponible, construire_moteur

MIN_REFUS = 0.80
ECART = 0.03
COLONNES = ["id", "question", "article_attendu", "type", "jeu"]
TYPES = {"normale", "reformulee", "hors_sujet"}


def charger_questions(chemin) -> pd.DataFrame:
    df = pd.read_csv(chemin, dtype=str, keep_default_na=False, encoding="utf-8")
    manquantes = [c for c in COLONNES if c not in df.columns]
    if manquantes:
        raise ValueError(f"Colonnes manquantes dans {chemin} : {manquantes}")
    for c in COLONNES:
        df[c] = df[c].str.strip()
    mauvais = df[~df["type"].isin(TYPES)]
    if len(mauvais):
        raise ValueError(f"Type invalide (attendu {sorted(TYPES)}) pour les questions : {list(mauvais['id'])}")
    incoherentes = df[(df["type"] == "hors_sujet") & (df["article_attendu"] != "")]
    if len(incoherentes):
        raise ValueError(f"Une question hors_sujet ne doit pas avoir d'article attendu : {list(incoherentes['id'])}")
    sans = df[(df["type"] != "hors_sujet") & (df["article_attendu"] == "")]
    if len(sans):
        raise ValueError(f"Article attendu manquant pour : {list(sans['id'])}")
    return df


def verifier_articles_attendus(df: pd.DataFrame, articles: list[dict]) -> list[str]:
    """Numéros attendus qui n'existent pas dans le corpus (faute de frappe ou mauvais corpus)."""
    ids = {a["id"] for a in articles}
    inconnus = set()
    for valeur in df.loc[df["type"] != "hors_sujet", "article_attendu"]:
        inconnus |= _attendus(valeur) - ids
    return sorted(inconnus)


def _attendus(valeur) -> set[str]:
    return {v.strip().lower() for v in str(valeur).split(";") if v.strip()}


def wilson(succes: int, n: int, z: float = 1.96):
    """Intervalle de confiance à 95 % d'une proportion (utile : peu de questions = résultat incertain)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = succes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    marge = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - marge), min(1.0, centre + marge))


def metriques(moteur, df: pd.DataFrame, seuil: float) -> dict:
    dans = df[df["type"] != "hors_sujet"]
    hors = df[df["type"] == "hors_sujet"]
    r1 = r3 = faux_refus = 0
    inverses, temps = [], []
    for ligne in dans.itertuples():
        t0 = time.perf_counter()
        ids, confiance = moteur.chercher(ligne.question, k=10)
        temps.append(time.perf_counter() - t0)
        attendus = _attendus(ligne.article_attendu)
        rang = next((i + 1 for i, x in enumerate(ids) if x.lower() in attendus), None)
        r1 += int(rang == 1)
        r3 += int(rang is not None and rang <= 3)
        inverses.append(1.0 / rang if rang else 0.0)
        faux_refus += int(confiance < seuil)
    refus = 0
    for ligne in hors.itertuples():
        t0 = time.perf_counter()
        _, confiance = moteur.chercher(ligne.question, k=3)
        temps.append(time.perf_counter() - t0)
        refus += int(confiance < seuil)
    n, m = len(dans), len(hors)
    bas, haut = wilson(r3, n)
    nan = float("nan")
    return {
        "n_questions": n,
        "n_hors_sujet": m,
        "rappel@1": r1 / n if n else nan,
        "rappel@3": r3 / n if n else nan,
        "MRR": sum(inverses) / n if n else nan,
        "refus_correct": refus / m if m else nan,
        "faux_refus": faux_refus / n if n else nan,
        "temps_moyen_s": sum(temps) / len(temps) if temps else nan,
        "ic95_rappel@3": f"[{bas:.2f} ; {haut:.2f}]",
    }


def choisir_seuil(moteur, df_reglage: pd.DataFrame, pas: float = 0.01, maximum: float = 0.9) -> float:
    """Seuil qui maximise : 0,5 x (bonnes réponses livrées) + 0,5 x (refus corrects), sur le jeu de réglage."""
    mesures = []
    for ligne in df_reglage.itertuples():
        ids, confiance = moteur.chercher(ligne.question, k=3)
        correct = bool(ids) and ids[0].lower() in _attendus(ligne.article_attendu)
        mesures.append((ligne.type == "hors_sujet", correct, confiance))
    if not any(h for h, _, _ in mesures):
        raise ValueError("Le jeu de réglage doit contenir des questions hors_sujet pour régler le seuil de refus.")
    n_dans = sum(1 for h, _, _ in mesures if not h)
    n_hors = sum(1 for h, _, _ in mesures if h)
    meilleurs, meilleur_score = [], -1.0
    for i in range(int(round(maximum / pas)) + 1):
        s = round(i * pas, 4)
        livrees = sum(1 for h, ok, c in mesures if not h and ok and c >= s)
        refus = sum(1 for h, _, c in mesures if h and c < s)
        score = 0.5 * (livrees / n_dans if n_dans else 0) + 0.5 * (refus / n_hors)
        if score > meilleur_score + 1e-12:
            meilleurs, meilleur_score = [s], score
        elif abs(score - meilleur_score) <= 1e-12:
            meilleurs.append(s)
    return round(meilleurs[len(meilleurs) // 2], 2)  # milieu de la plage optimale


def choisir_gagnant(df: pd.DataFrame, min_refus: float = MIN_REFUS, ecart: float = ECART):
    """Applique la règle de décision. Retourne le nom du gagnant, ou None si personne ne passe le filtre."""
    eligibles = df[df["refus_correct"].fillna(0) >= min_refus]
    if eligibles.empty:
        return None
    meilleur = eligibles["rappel@3"].max()
    proches = eligibles[eligibles["rappel@3"] >= meilleur - ecart]
    return proches.sort_values("temps_moyen_s").iloc[0]["moteur"]


def _tableau_md(df: pd.DataFrame, colonnes: list[str]) -> str:
    def fmt(v):
        return f"{v:.2f}" if isinstance(v, float) else str(v)

    lignes = ["| " + " | ".join(colonnes) + " |", "|" + "|".join("---" for _ in colonnes) + "|"]
    for _, r in df.iterrows():
        lignes.append("| " + " | ".join(fmt(r[c]) for c in colonnes) + " |")
    return "\n".join(lignes)


def executer_benchmark(articles, origine, df, sortie=None, candidats=None, min_refus=MIN_REFUS, ecart=ECART):
    sortie = Path(sortie or config.RESULTATS)
    reglage, test = df[df["jeu"] == "reglage"], df[df["jeu"] == "test"]
    if reglage.empty or test.empty:
        raise ValueError("Le fichier de questions doit contenir des lignes jeu=reglage ET jeu=test.")
    lignes_test, lignes_reglage, seuils, ignores = [], [], {}, []
    for nom in candidats or NOMS_MOTEURS:
        try:
            moteur = construire_moteur(nom, articles)
        except MoteurIndisponible as e:
            ignores.append((nom, str(e)))
            continue
        seuil = choisir_seuil(moteur, reglage)
        seuils[nom] = seuil
        lignes_reglage.append({"moteur": nom, "seuil": seuil, **metriques(moteur, reglage, seuil)})
        lignes_test.append({"moteur": nom, "seuil": seuil, **metriques(moteur, test, seuil)})
    if not lignes_test:
        raise RuntimeError("Aucun moteur n'a pu être évalué.")
    res_test, res_reglage = pd.DataFrame(lignes_test), pd.DataFrame(lignes_reglage)
    gagnant = choisir_gagnant(res_test, min_refus, ecart)

    sortie.mkdir(parents=True, exist_ok=True)
    res_test.to_csv(sortie / "comparaison_test.csv", index=False, encoding="utf-8")
    res_reglage.to_csv(sortie / "comparaison_reglage.csv", index=False, encoding="utf-8")
    colonnes = ["moteur", "seuil", "rappel@1", "rappel@3", "ic95_rappel@3", "MRR", "refus_correct", "faux_refus", "temps_moyen_s"]
    md = [
        "# Comparaison des moteurs de recherche",
        "",
        f"Données : **{origine}** ({len(articles)} articles). Questions : {len(reglage)} de réglage, {len(test)} de test.",
        "",
        "Règle de décision : éliminer si refus correct < "
        f"{min_refus:.0%} ; puis meilleur rappel@3 ; à {ecart:.0%} près, le plus rapide.",
        "",
        "## Résultats sur le jeu de test (à reporter dans le rapport)",
        "",
        _tableau_md(res_test, colonnes),
        "",
        "## Résultats sur le jeu de réglage (pour repérer le surapprentissage)",
        "",
        _tableau_md(res_reglage, colonnes),
        "",
        f"**Gagnant : {gagnant or 'aucun (aucun moteur ne respecte le refus minimum)'}**",
    ]
    if ignores:
        md += ["", "Moteurs ignorés : " + "; ".join(f"{n} ({m})" for n, m in ignores)]
    if origine == "echantillon":
        md += ["", "> ATTENTION : résultats obtenus sur l'échantillon de démonstration. Ils ne prouvent rien sur le vrai Code."]
    (sortie / "comparaison.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    if gagnant:
        ligne = res_test[res_test["moteur"] == gagnant].iloc[0]
        ecrire_json(
            sortie / "gagnant.json",
            {
                "moteur": gagnant,
                "seuil": seuils[gagnant],
                "origine_donnees": origine,
                "rappel@3_test": round(float(ligne["rappel@3"]), 3),
                "refus_correct_test": round(float(ligne["refus_correct"]), 3),
                "date": datetime.date.today().isoformat(),
                "regle": f"refus_correct >= {min_refus}, puis meilleur rappel@3 a {ecart} pres, puis le plus rapide",
            },
        )
    return res_test, res_reglage, gagnant, ignores


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--questions", help="fichier CSV de questions")
    p.add_argument("--articles", help="articles.json (défaut : données préparées, sinon échantillon)")
    p.add_argument("--candidats", nargs="+", help=f"moteurs à comparer parmi : {', '.join(NOMS_MOTEURS)}")
    p.add_argument("--sortie", help="dossier des résultats")
    p.add_argument("--min-refus", type=float, default=MIN_REFUS)
    p.add_argument("--ecart", type=float, default=ECART)
    args = p.parse_args(argv)

    articles, origine = charger_articles(args.articles)
    chemin = Path(args.questions) if args.questions else (config.QUESTIONS if config.QUESTIONS.exists() else config.QUESTIONS_EXEMPLE)
    if chemin == config.QUESTIONS_EXEMPLE and origine != "echantillon":
        print("ERREUR : tests/questions_exemple.csv ne correspond qu'à l'échantillon. Créez tests/questions.csv (voir docs/05).")
        return 1
    try:
        df = charger_questions(chemin)
        inconnus = verifier_articles_attendus(df, articles)
        if inconnus:
            print(f"ERREUR : articles attendus absents du corpus : {inconnus}. Corrigez le CSV ou les articles.")
            return 1
        res_test, _, gagnant, ignores = executer_benchmark(
            articles, origine, df, args.sortie, args.candidats, args.min_refus, args.ecart
        )
    except (ValueError, RuntimeError) as e:
        print(f"ERREUR : {e}")
        return 1
    print(f"Données : {origine} ({len(articles)} articles) | questions : {chemin.name}\n")
    print(res_test.drop(columns=["n_questions", "n_hors_sujet"]).round(3).to_string(index=False))
    for nom, raison in ignores:
        print(f"Ignoré : {nom} ({raison})")
    print(f"\nGagnant : {gagnant or 'aucun'}")
    print(f"Fichiers dans {args.sortie or config.RESULTATS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
