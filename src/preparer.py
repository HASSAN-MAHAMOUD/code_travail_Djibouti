"""Étapes 1.1 à 1.3 en une commande : PDF -> texte -> articles.json (+ rapport de vérification).

Usage :
    python -m src.preparer                       # utilise data/raw/code_du_travail_djibouti.pdf
    python -m src.preparer --pdf mon_fichier.pdf
    python -m src.preparer --texte data/processed/code_brut.txt   # repart du texte déjà extrait
"""
import argparse
import sys
from pathlib import Path

from . import config
from .decoupage import appliquer_modifications, decouper, verifier
from .donnees import ecrire_json, lire_json
from .extraction import extraire_texte_pdf


def preparer(pdf=None, texte=None, modifications=None, sortie=None) -> dict:
    sortie = Path(sortie or config.ARTICLES)
    if texte:
        brut = Path(texte).read_text(encoding="utf-8")
    else:
        brut = extraire_texte_pdf(pdf or config.PDF_PAR_DEFAUT)
        config.TEXTE_BRUT.parent.mkdir(parents=True, exist_ok=True)
        config.TEXTE_BRUT.write_text(brut, encoding="utf-8")

    articles, doublons = decouper(brut)
    for a in articles:
        a["version"] = config.VERSION_BASE

    mods_chemin = Path(modifications) if modifications else config.MODIFICATIONS
    journal_mods = []
    if mods_chemin.exists():
        articles, journal_mods = appliquer_modifications(articles, lire_json(mods_chemin))

    rapport = verifier(articles)
    rapport["doublons_ignores"] = [d["id"] for d in doublons]
    rapport["modifications"] = journal_mods
    rapport["modifications_fichier"] = str(mods_chemin) if mods_chemin.exists() else None
    ecrire_json(sortie, articles)
    ecrire_json(config.RAPPORT_VERIFICATION, rapport)
    return rapport


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pdf", help="chemin du PDF du Code du travail")
    p.add_argument("--texte", help="texte brut déjà extrait (saute l'extraction)")
    p.add_argument("--modifications", help="fichier JSON des articles modifiés (défaut data/modifications.json)")
    p.add_argument("--sortie", help="fichier articles.json à produire")
    args = p.parse_args(argv)
    try:
        r = preparer(args.pdf, args.texte, args.modifications, args.sortie)
    except (FileNotFoundError, ValueError) as e:
        print(f"ERREUR : {e}")
        return 1
    print(f"Articles trouvés : {r['nombre_articles']} (du {r['premier_numero']} au {r['dernier_numero']})")
    print(f"Numéros manquants : {r['numeros_manquants'] or 'aucun'}")
    print(f"Articles avec suffixe (bis, ter) : {r['articles_avec_suffixe'] or 'aucun'}")
    print(f"Articles très courts à relire : {r['articles_tres_courts'] or 'aucun'}")
    print(f"Doublons ignorés : {r['doublons_ignores'] or 'aucun'}")
    if r["modifications_fichier"] is None:
        print(
            "\nAucun fichier data/modifications.json : le texte est celui de 2006 SANS les modifications.\n"
            "Copiez data/modifications_modele.json en data/modifications.json et complétez-le (voir README)."
        )
    else:
        for m in r["modifications"]:
            print(f"  modification {m['id']} : {m['statut']}")
    print(f"\nFichiers écrits : {config.ARTICLES}, {config.RAPPORT_VERIFICATION}")
    return 0 if not r["numeros_manquants"] else 2


if __name__ == "__main__":
    sys.exit(main())
