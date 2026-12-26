"""Lecture et écriture des fichiers de données."""
import json
from pathlib import Path

from . import config


def lire_json(chemin):
    return json.loads(Path(chemin).read_text(encoding="utf-8"))


def ecrire_json(chemin, objet) -> None:
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(objet, ensure_ascii=False, indent=2), encoding="utf-8")


def charger_articles(chemin=None):
    """Retourne (articles, origine).

    origine : 'personnalise', 'officiel_prepare' (data/processed/articles.json)
    ou 'echantillon' (articles paraphrasés fournis pour les tests seulement).
    """
    if chemin:
        return lire_json(chemin), "personnalise"
    if config.ARTICLES.exists():
        return lire_json(config.ARTICLES), "officiel_prepare"
    return lire_json(config.ARTICLES_ECHANTILLON), "echantillon"
