"""Normalisation et découpage en mots (tokens) du texte français."""
import re
import unicodedata

try:  # racinisation française de qualité si la bibliothèque est installée
    import snowballstemmer

    _STEMMER = snowballstemmer.stemmer("french")
except Exception:  # pragma: no cover
    _STEMMER = None

# Mots très fréquents qui n'aident pas la recherche (déjà sans accents).
# « djibouti » et « republique » : mots du domaine présents dans presque tout texte du pays (art. 299 « Fait à Djibouti »),
# qui faisaient accepter à tort des questions hors sujet.
MOTS_VIDES = frozenset(
    """a ai as au aux avec ce ces cet cette comme comment dans de des du elle elles en est et
    etre eu il ils j je l la le les leur leurs lors ma mais me mes mon n ne nos notre nous on ou
    par pas peut peuvent plus pour pourquoi qu que quel quelle quelles quels qui quoi s sa se ses si
    son sont sur t ta te tes ton tu un une vos votre vous y combien faut doit doivent ont fait c d m
    ete sans aussi tout tous toute toutes dont ainsi alors donc entre difference differences
    djibouti republique""".split()
)

_MOT = re.compile(r"\w+", re.UNICODE)
_SUFFIXES = (
    "issements", "issement", "ations", "ation", "ements", "ement", "ences", "ence",
    "ances", "ance", "iques", "ique", "ites", "ite", "euses", "euse", "eurs", "eur",
    "aux", "ions", "ion", "ees", "ee", "es", "s", "x", "e",
)


def sans_accents(texte: str) -> str:
    decompose = unicodedata.normalize("NFD", texte)
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def normaliser(texte: str) -> str:
    """Minuscules, apostrophes simples, sans accents."""
    t = texte.lower().replace("’", "'").replace("œ", "oe").replace("æ", "ae")
    return sans_accents(t)


def racine(mot: str) -> str:
    """Ramène un mot à sa racine (congés, congé -> cong)."""
    if _STEMMER is not None:
        return sans_accents(_STEMMER.stemWord(mot))
    mot = sans_accents(mot)
    if len(mot) <= 4:
        return mot
    for suf in _SUFFIXES:
        if mot.endswith(suf) and len(mot) - len(suf) >= 4:
            return mot[: -len(suf)]
    return mot


# Sigles courants que les utilisateurs écrivent mais que le Code ne contient pas (il écrit « contrat à durée déterminée »).
ABREVIATIONS = {
    "cdi": "contrat durée indéterminée",
    "cdd": "contrat durée déterminée",
    "smig": "salaire minimum interprofessionnel garanti",
}


def tokens(texte: str, racines: bool = False) -> list[str]:
    """Liste de mots utiles. `racines=True` active la racinisation. Les sigles de ABREVIATIONS sont développés."""
    sortie = []
    brut = texte.lower().replace("’", "'").replace("œ", "oe").replace("æ", "ae")
    for mot in _MOT.findall(brut):
        sans = sans_accents(mot)
        if sans in ABREVIATIONS:
            sortie.extend(tokens(ABREVIATIONS[sans], racines))
            continue
        if sans in MOTS_VIDES or sans == "_":
            continue
        if len(sans) < 2 and not sans.isdigit():
            continue
        if racines and not sans.isdigit():
            sortie.append(racine(mot))
        else:
            sortie.append(sans)
    return sortie
