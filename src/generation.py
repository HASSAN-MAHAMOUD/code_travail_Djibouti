"""Rédaction de la réponse à partir des articles trouvés (la partie « Generation » du RAG).

Trois fournisseurs possibles, choisis avec la variable LLM_PROVIDER :
  aucun              -> réponse « extractive » : on affiche l'article trouvé (aucune invention possible)
  anthropic          -> API Anthropic (variables ANTHROPIC_API_KEY, LLM_MODEL)
  openai_compatible  -> toute API compatible OpenAI (OPENAI_BASE_URL, OPENAI_API_KEY, LLM_MODEL)
  ollama             -> modèle local Ollama (OLLAMA_URL, LLM_MODEL)

Avec un fournisseur, une étape facultative RÉFORMULE d'abord la question avec les mots du Code (REFORMULATION=non pour la couper).
Un plafond d'appels par jour (LLM_MAX_PAR_JOUR, 300 par défaut) protège la clé d'un Space public : au-delà, l'assistant
retombe sur la réponse extractive, sans erreur.

Garde-fous appliqués à toute réponse rédigée par un modèle :
  1. le modèle ne reçoit que les articles trouvés ;
  2. toute citation d'un article NON fourni -> la réponse est remplacée par l'article lui-même ;
  3. un chiffre absent des articles est signalé à l'utilisateur ;
  4. si le modèle répond NON_TROUVE -> refus.
"""
import datetime
import json
import os
import sys
import re
import threading
import urllib.request

CONSIGNE = """Tu es un assistant d'information sur le Code du travail de la République de Djibouti.
Règles strictes :
1. Réponds uniquement à partir des articles fournis dans le message.
2. Cite le numéro de chaque article utilisé sous la forme « article N ».
3. Si les articles ne permettent pas de répondre, réponds exactement : NON_TROUVE
4. N'ajoute aucune règle, aucun chiffre et aucune exception qui ne figure pas dans les articles.
5. Réponds en français simple, en cinq phrases au maximum.
6. Ne donne pas de conseil sur un cas personnel : explique la règle générale."""

CONSIGNE_REFORMULATION = """Tu aides un moteur de recherche dans le Code du travail de la République de Djibouti.
Réécris la question de l'utilisateur en une seule phrase courte, avec le vocabulaire juridique du Code du travail
(par exemple : « patron » -> « employeur », « boire de l'alcool » -> « boissons alcoolisées », « payé en nature » -> « salaire en nature »).
Ne réponds pas à la question. N'ajoute aucun fait.
Si la question ne concerne pas le droit du travail (sport, cuisine, météo, informatique, autre pays, etc.), réponds exactement : HORS_SUJET
Réponds uniquement par la phrase réécrite, ou par HORS_SUJET."""

RE_CITATION = re.compile(
    r"articles?\s+(\d+(?:\s*(?:bis|ter|quater))?(?:\s*(?:,|et|ou)\s*\d+(?:\s*(?:bis|ter|quater))?)*)",
    re.IGNORECASE,
)
RE_ID = re.compile(r"(\d+)(?:\s*(bis|ter|quater))?", re.IGNORECASE)
RE_NOMBRE = re.compile(r"\d+(?:[.,]\d+)?")


def construire_invite(question: str, articles: list[dict]) -> str:
    blocs = [f"[Article {a['id']} - {a.get('version', '')}]\n{a['texte']}" for a in articles]
    return "ARTICLES :\n\n" + "\n\n".join(blocs) + f"\n\nQUESTION : {question}"


def citations_dans(texte: str) -> set[str]:
    """Identifiants d'articles cités dans une réponse (« articles 56 et 57 » -> {'56', '57'})."""
    trouves = set()
    for groupe in RE_CITATION.findall(texte):
        for num, suffixe in RE_ID.findall(groupe):
            trouves.add(f"{int(num)} {suffixe.lower()}".strip())
    return trouves


def chiffres_inconnus(reponse: str, articles: list[dict]) -> list[str]:
    """Nombres de la réponse qui n'apparaissent dans aucun article fourni (hors numéros d'articles)."""
    sans_citations = RE_CITATION.sub(" ", reponse)
    connus = set()
    for a in articles:
        connus.update(n.replace(",", ".") for n in RE_NOMBRE.findall(a["texte"]))
    return sorted({n.replace(",", ".") for n in RE_NOMBRE.findall(sans_citations)} - connus)


def repondre_extractif(question: str, articles: list[dict]) -> str:
    premier = articles[0]
    texte = premier["texte"]
    if len(texte) > 900:
        texte = texte[:900].rsplit(" ", 1)[0] + " […]"
    reponse = f"D'après l'article {premier['id']} du Code du travail ({premier.get('version', '')}) :\n\n{texte}"
    autres = [a["id"] for a in articles[1:]]
    if autres:
        reponse += f"\n\nAutres articles trouvés, moins probables (à vérifier) : {', '.join(autres)}."
    return reponse


def _post_json(url: str, charge: dict, entetes: dict, delai: int = 60) -> dict:
    requete = urllib.request.Request(
        url,
        data=json.dumps(charge).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            # Sans User-Agent propre, urllib s'annonce « Python-urllib » et certains services (derrière Cloudflare, comme Groq) refusent la requête (403).
            "User-Agent": "assistant-code-travail-djibouti/1.0",
            **entetes,
        },
        method="POST",
    )
    with urllib.request.urlopen(requete, timeout=delai) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


def appeler_llm(fournisseur: str, invite: str, systeme: str | None = None, max_tokens: int = 500) -> str:
    systeme = systeme or CONSIGNE
    modele = os.environ.get("LLM_MODEL", "")
    if fournisseur == "anthropic":
        cle = os.environ.get("ANTHROPIC_API_KEY")
        if not cle:
            raise RuntimeError("ANTHROPIC_API_KEY absente")
        rep = _post_json(
            "https://api.anthropic.com/v1/messages",
            {
                "model": modele or "claude-sonnet-5-5",
                "max_tokens": max_tokens,
                "system": systeme,
                "messages": [{"role": "user", "content": invite}],
            },
            {"x-api-key": cle, "anthropic-version": "2023-06-01"},
        )
        return "".join(b.get("text", "") for b in rep.get("content", []) if b.get("type") == "text")
    if fournisseur == "openai_compatible":
        base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        cle = os.environ.get("OPENAI_API_KEY", "")
        rep = _post_json(
            f"{base}/chat/completions",
            {
                "model": modele or "gpt-4o-mini",
                "temperature": 0,
                "messages": [{"role": "system", "content": systeme}, {"role": "user", "content": invite}],
            },
            {"Authorization": f"Bearer {cle}"},
        )
        return rep["choices"][0]["message"]["content"]
    if fournisseur == "ollama":
        base = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
        rep = _post_json(
            f"{base}/api/generate",
            {
                "model": modele or "llama3.2:3b",
                "system": systeme,
                "prompt": invite,
                "stream": False,
                "options": {"temperature": 0},
            },
            {},
        )
        return rep.get("response", "")
    raise ValueError(f"Fournisseur inconnu : {fournisseur}")


def signaler_erreur(contexte: str, erreur: Exception) -> None:
    """Écrit la cause d'un échec du modèle dans les journaux du serveur (jamais la clé, jamais la question)."""
    detail = f"{type(erreur).__name__}"
    code = getattr(erreur, "code", None)
    if code:
        detail += f" HTTP {code}"
        try:
            detail += " : " + erreur.read().decode("utf-8", "replace")[:200].replace("\n", " ")
        except Exception:
            pass
    elif str(erreur):
        detail += " : " + str(erreur)[:200]
    print(f"[LLM] {contexte} indisponible - {detail}", file=sys.stderr, flush=True)


_VERROU = threading.Lock()
_COMPTEUR = {"jour": None, "n": 0}


def quota_disponible() -> bool:
    """Compte un appel au modèle ; faux quand le plafond du jour (LLM_MAX_PAR_JOUR) est atteint. Protège la clé API."""
    maximum = int(os.environ.get("LLM_MAX_PAR_JOUR", "300"))
    aujourd_hui = datetime.date.today().isoformat()
    with _VERROU:
        if _COMPTEUR["jour"] != aujourd_hui:
            _COMPTEUR["jour"], _COMPTEUR["n"] = aujourd_hui, 0
        if _COMPTEUR["n"] >= maximum:
            return False
        _COMPTEUR["n"] += 1
        return True


def reformuler(question: str, fournisseur: str):
    """Réécrit la question avec les mots du Code. Retourne (texte, "ok") | (None, "hors_sujet") | (None, "indisponible").

    La sortie ne sert QUE de requête de recherche (jamais affichée comme réponse) : elle est courte, sans retour à la ligne.
    """
    if fournisseur == "aucun" or os.environ.get("REFORMULATION", "oui").lower() in ("non", "0", "false"):
        return None, "indisponible"
    if not quota_disponible():
        return None, "indisponible"
    try:
        brut = appeler_llm(fournisseur, f"QUESTION : {question}", systeme=CONSIGNE_REFORMULATION, max_tokens=80).strip()
    except Exception as erreur:
        signaler_erreur("reformulation", erreur)
        return None, "indisponible"
    if "HORS_SUJET" in brut.upper():
        return None, "hors_sujet"
    texte = " ".join(brut.split())[:200]
    return (texte, "ok") if len(texte) >= 3 else (None, "indisponible")


def generer(question: str, articles: list[dict], fournisseur: str = "aucun"):
    """Retourne (texte ou None, mode, alertes). texte=None signifie : refuser de répondre.

    mode : 'extractif' | 'llm' | 'repli_extractif' | 'llm_non_trouve'
    """
    if fournisseur == "aucun" or not quota_disponible():
        return repondre_extractif(question, articles), "extractif", []
    try:
        brut = appeler_llm(fournisseur, construire_invite(question, articles)).strip()
    except Exception as erreur:
        signaler_erreur("génération", erreur)
        return repondre_extractif(question, articles), "repli_extractif", ["Le modèle de langue n'a pas répondu."]
    if "NON_TROUVE" in brut.upper():
        return None, "llm_non_trouve", []
    fournis = {a["id"] for a in articles}
    cites = citations_dans(brut)
    if not brut or cites - fournis:
        return repondre_extractif(question, articles), "repli_extractif", ["Citation invalide : article affiché à la place."]
    alertes = []
    if not cites:
        brut += f"\n\nArticles consultés : {', '.join(a['id'] for a in articles)}."
    inconnus = chiffres_inconnus(brut, articles)
    if inconnus:
        alertes.append(f"Vérifiez dans l'article les nombres suivants : {', '.join(inconnus)}.")
        if os.environ.get("VERIF_CHIFFRES", "souple") == "strict":
            return repondre_extractif(question, articles), "repli_extractif", alertes
    return brut, "llm", alertes
