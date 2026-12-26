"""Étapes 1.2 et 1.3 : découper le texte en articles, vérifier, intégrer les modifications."""
import re

ORDRE_SUFFIXES = {"": 0, "bis": 1, "ter": 2, "quater": 3}

RE_ARTICLE = re.compile(
    r"^Article\s+(\d{1,3})\s*(?:er)?\s*(bis|ter|quater)?\s*[:.\-–—]\s*(.*)$", re.IGNORECASE
)
RE_ENTETE = re.compile(
    r"^(titre|chapitre|section)\s+([ivxlcdm]+|\d+|premier|unique|préliminaire)\b\s*[:.\-–—]?\s*(.*)$",
    re.IGNORECASE,
)
RE_PUCE = re.compile(r"^(\d+\s*[\)°.\-]|[a-z]\)|[-•*–—])\s")
RE_IDENTIFIANT = re.compile(r"^\s*(\d+)\s*(bis|ter|quater)?\s*$", re.IGNORECASE)


def _majuscules(texte: str) -> bool:
    lettres = [c for c in texte if c.isalpha()]
    return bool(lettres) and sum(c.isupper() for c in lettres) / len(lettres) >= 0.6


def _entete(lignes: list[str], i: int):
    """Détecte TITRE / CHAPITRE / SECTION. Retourne (niveau, libellé, lignes_consommées) ou None."""
    ligne = lignes[i].strip()
    m = RE_ENTETE.match(ligne)
    if not m:
        return None
    niveau, numero, reste = m.group(1).lower(), m.group(2).upper(), m.group(3).strip()
    consommees = 0
    if reste and not _majuscules(reste):
        return None  # phrase ordinaire commençant par « Titre … », pas un en-tête
    if not reste and i + 1 < len(lignes):
        suivante = lignes[i + 1].strip()
        if (
            suivante
            and _majuscules(suivante)
            and not RE_ARTICLE.match(suivante)
            and not RE_ENTETE.match(suivante)
        ):
            reste, consommees = suivante, 1
    libelle = f"{niveau.capitalize()} {numero}" + (f" : {reste}" if reste else "")
    return niveau, libelle, consommees


def _paragraphes(lignes: list[str]) -> str:
    blocs: list[str] = []
    for ligne in lignes:
        ligne = ligne.strip()
        if not ligne:
            continue
        if not blocs or RE_PUCE.match(ligne):
            blocs.append(ligne)
        else:
            blocs[-1] += " " + ligne
    return "\n".join(blocs)


def cle_tri(identifiant: str):
    m = RE_IDENTIFIANT.match(identifiant)
    if not m:
        return (10**6, 0)
    return (int(m.group(1)), ORDRE_SUFFIXES.get((m.group(2) or "").lower(), 9))


def corriger_ocr(texte: str) -> str:
    """Corrige les confusions « l » / « 1 » de la couche texte de certains PDF (« Artic1e 247 », « 1'obligation »).
    Sans cela, un article dont l'en-tête est mal lu serait fondu dans le précédent."""
    texte = re.sub(r"\s*Page d'accueil\s*-\s*Sommaire du JO\s*", "\n", texte)       # pied de page de la copie web
    texte = re.sub(r"\bArtic1es?\b", lambda m: m.group(0).replace("1", "l"), texte)
    texte = re.sub(r"(?<![\d/])1'(?=[a-zà-ÿ])", "l'", texte)           # 1'obligation -> l'obligation
    return re.sub(r"(?<=[a-zà-ÿ])1(?=[a-zà-ÿ])", "l", texte)           # étab1issements -> établissements


def decouper(texte: str):
    """Retourne (articles, doublons). Un article = numéro, intitulé du titre/chapitre, texte."""
    texte = corriger_ocr(texte)
    articles: list[dict] = []
    doublons: list[dict] = []
    vus: set[str] = set()
    niveaux = {"titre": "", "chapitre": "", "section": ""}
    courant = None

    def clore():
        nonlocal courant
        if courant is None:
            return
        courant["texte"] = _paragraphes(courant.pop("_lignes"))
        if courant["id"] in vus:
            doublons.append(courant)
        else:
            vus.add(courant["id"])
            articles.append(courant)
        courant = None

    lignes = texte.split("\n")
    i = 0
    while i < len(lignes):
        ligne = lignes[i].strip()
        m = RE_ARTICLE.match(ligne)
        if m:
            clore()
            numero = int(m.group(1))
            suffixe = (m.group(2) or "").lower()
            courant = {
                "id": f"{numero} {suffixe}".strip(),
                "numero": numero,
                "suffixe": suffixe,
                "intitule": " > ".join(v for v in (niveaux["titre"], niveaux["chapitre"], niveaux["section"]) if v),
                "_lignes": [m.group(3)],
            }
        else:
            entete = _entete(lignes, i)
            if entete:
                clore()
                niveau, libelle, consommees = entete
                niveaux[niveau] = libelle
                if niveau == "titre":
                    niveaux["chapitre"] = niveaux["section"] = ""
                elif niveau == "chapitre":
                    niveaux["section"] = ""
                i += consommees
            elif courant is not None and ligne:
                courant["_lignes"].append(ligne)
        i += 1
    clore()
    return articles, doublons


def verifier(articles: list[dict]) -> dict:
    """Contrôle d'intégrité : nombre, dernier numéro, numéros manquants, textes suspects."""
    numeros = sorted({a["numero"] for a in articles})
    manquants = []
    if numeros:
        presents = set(numeros)
        manquants = [n for n in range(numeros[0], numeros[-1] + 1) if n not in presents]
    return {
        "nombre_articles": len(articles),
        "premier_numero": numeros[0] if numeros else None,
        "dernier_numero": numeros[-1] if numeros else None,
        "numeros_manquants": manquants,
        "articles_tres_courts": [a["id"] for a in articles if len(a["texte"]) < 25],
        "articles_avec_suffixe": [a["id"] for a in articles if a["suffixe"]],
    }


def appliquer_modifications(articles: list[dict], modifications: list[dict]):
    """Remplace ou ajoute des articles à partir des lois modificatives.

    Chaque modification : {"id": "113", "texte": "<texte complet du nouvel article>",
    "version": "Loi n° ... du ...", "source": "url"}. Une modification sans texte est signalée « a_completer ».
    """
    index = {a["id"]: a for a in articles}
    journal = []
    for mod in modifications:
        identifiant = str(mod.get("id", "")).strip().lower()
        texte = (mod.get("texte") or "").strip()
        m = RE_IDENTIFIANT.match(identifiant)
        if not m:
            journal.append({"id": identifiant, "statut": "identifiant_invalide"})
            continue
        if not texte:
            journal.append({"id": identifiant, "statut": "a_completer", "version": mod.get("version", "")})
            continue
        numero, suffixe = int(m.group(1)), (m.group(2) or "").lower()
        identifiant = f"{numero} {suffixe}".strip()
        existant = index.get(identifiant)
        if existant:
            existant["texte_precedent"] = existant["texte"]
            existant["texte"] = texte
            existant["version"] = mod.get("version", existant.get("version", ""))
            journal.append({"id": identifiant, "statut": "remplace", "version": existant["version"]})
        else:
            nouveau = {
                "id": identifiant, "numero": numero, "suffixe": suffixe, "intitule": mod.get("intitule", ""),
                "texte": texte, "version": mod.get("version", ""),
            }
            articles.append(nouveau)
            index[identifiant] = nouveau
            journal.append({"id": identifiant, "statut": "ajoute", "version": nouveau["version"]})
    articles.sort(key=lambda a: cle_tri(a["id"]))
    return articles, journal
