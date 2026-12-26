"""Étape 1.1 : extraire le texte brut du PDF du Code du travail."""
import re
import unicodedata
from collections import Counter
from pathlib import Path


def nettoyer(texte: str) -> str:
    t = unicodedata.normalize("NFC", texte)
    t = t.replace("\xa0", " ").replace("\u00ad", "").replace("\r", "")
    t = t.replace("’", "'")
    t = re.sub(r"(?<=\w)-\n(?=[a-zàâçéèêëîïôûùüÿœ])", "", t)  # mots coupés en fin de ligne
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def retirer_en_tetes_repetes(pages: list[str], seuil: float = 0.5) -> list[str]:
    """Supprime les lignes courtes qui reviennent sur au moins la moitié des pages
    (en-têtes, pieds de page, numéros de page). Les lignes 'Article ...' sont protégées."""
    if len(pages) < 6:
        return pages

    def cle(ligne: str) -> str:
        return re.sub(r"\d+", "#", ligne.strip())

    compte = Counter()
    for page in pages:
        compte.update({cle(l) for l in page.split("\n") if l.strip() and len(l.strip()) < 110})
    frequentes = {
        k for k, n in compte.items() if n >= seuil * len(pages) and not k.lower().startswith("article")
    }
    return ["\n".join(l for l in page.split("\n") if cle(l) not in frequentes) for page in pages]


def extraire_texte_pdf(chemin_pdf) -> str:
    chemin = Path(chemin_pdf)
    if not chemin.exists():
        raise FileNotFoundError(
            f"PDF introuvable : {chemin}. Téléchargez le Code du travail (voir README) "
            "et placez-le dans data/raw/code_du_travail_djibouti.pdf"
        )
    pages: list[str] = []
    try:
        import pdfplumber

        with pdfplumber.open(chemin) as pdf:
            for page in pdf.pages:
                pages.append(page.extract_text() or "")
    except ImportError:
        from pypdf import PdfReader

        for page in PdfReader(str(chemin)).pages:
            pages.append(page.extract_text() or "")
    texte = nettoyer("\n".join(retirer_en_tetes_repetes(pages)))
    if len(texte) < 1000:
        raise ValueError(
            "Très peu de texte extrait : le PDF est peut-être un scan. "
            "Utilisez l'OCR (pytesseract + pdf2image) ou une autre copie du texte."
        )
    return texte
