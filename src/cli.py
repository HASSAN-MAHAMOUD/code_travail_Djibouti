"""Poser une question en ligne de commande : python -m src.cli "Quel est l'âge minimum pour travailler ?" """
import sys

from .pipeline import construire_assistant


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 1
    assistant = construire_assistant()
    for alerte in assistant.avertissements:
        print(f"[!] {alerte}")
    r = assistant.repondre(" ".join(argv))
    print(f"\n{r['reponse']}\n")
    print(f"statut={r['statut']} confiance={r['confiance']} moteur={r['moteur']} mode={r['mode']} ({r['duree_s']} s)")
    for a in r["articles"]:
        print(f"  - article {a['id']} ({a['version']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
