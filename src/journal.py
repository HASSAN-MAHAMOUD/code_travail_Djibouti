"""Journal des questions et des retours (surveillance après la mise en production).

Aucune donnée personnelle n'est demandée. Les questions peuvent pourtant en contenir :
mettez LOG_QUESTIONS=0 pour ne garder que la longueur, le statut et la confiance.
"""
import datetime
import hashlib
import json
import os
import sys
import threading
import traceback
import uuid

from . import config

_verrou = threading.Lock()


def _ecrire(nom: str, objet: dict) -> None:
    try:
        dossier = config.JOURNAL_DIR
        dossier.mkdir(parents=True, exist_ok=True)
        with _verrou, open(dossier / nom, "a", encoding="utf-8") as f:
            f.write(json.dumps(objet, ensure_ascii=False) + "\n")
    except OSError:
        pass  # la surveillance ne doit jamais faire tomber l'application


def _maintenant() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def enregistrer_question(question: str, resultat: dict) -> str:
    identifiant = uuid.uuid4().hex[:12]
    ligne = {
        "id": identifiant,
        "horodatage": _maintenant(),
        "statut": resultat.get("statut"),
        "confiance": resultat.get("confiance"),
        "articles": [a["id"] for a in resultat.get("articles", [])],
        "moteur": resultat.get("moteur"),
        "mode": resultat.get("mode"),
        "longueur_question": len(question),
    }
    if os.environ.get("LOG_QUESTIONS", "1") != "0":
        ligne["question"] = question[:500]
    else:
        ligne["empreinte"] = hashlib.sha256(question.encode("utf-8")).hexdigest()[:12]
    _ecrire("questions.jsonl", ligne)
    return identifiant


def enregistrer_retour(id_reponse: str, utile: bool, article_correct: str | None = None) -> None:
    _ecrire(
        "retours.jsonl",
        {
            "horodatage": _maintenant(),
            "id_reponse": id_reponse,
            "utile": bool(utile),
            "article_correct": (article_correct or "")[:20] or None,
        },
    )


def signaler_exception(contexte: str, erreur: BaseException) -> None:
    """Écrit une erreur imprévue dans les journaux du serveur (onglet « Logs » de Hugging Face), avec sa trace.

    Ni la question de l'utilisateur ni aucune clé n'y figurent : seulement le lieu et le type de l'erreur.
    """
    trace = "".join(traceback.format_exception(type(erreur), erreur, erreur.__traceback__, limit=6))
    print(f"[ERREUR] {contexte} - {type(erreur).__name__}\n{trace}", file=sys.stderr, flush=True)
