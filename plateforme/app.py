"""Plateforme « Assistant Code du travail de Djibouti ».

Lancer (depuis la racine du projet) :   streamlit run plateforme/app.py
Mêmes réglages que l'application simple : API_URL (appelle l'API FastAPI), sinon l'assistant tourne en local.
"""
import base64
import datetime
import functools
import html
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src import config  # noqa: E402

DOSSIER = Path(__file__).resolve().parent
ASSETS = DOSSIER / "assets"
API_URL = os.environ.get("API_URL", "").rstrip("/")
DEVISE = "Connaître • Comprendre • Agir"
EQUIPE = ["Ahmed Ilmi Ahmed", "Hassan Mahamoud Hassan"]
ENCADRANT = "Pr. Engelbert Mephu Nguifo"
EXEMPLES = [
    "Quel est l'âge minimum pour travailler ?",
    "Quelle est la durée du préavis ?",
    "Combien de jours de congé acquiert-on par mois ?",
    "Combien de semaines dure le congé de maternité ?",
]
PAGES = [("accueil", "🏠", "Accueil"), ("assistant", "💬", "Assistant"), ("articles", "📖", "Articles"), ("tableau", "📊", "Tableau de bord"),
         ("historique", "🕘", "Historique"), ("apropos", "ℹ️", "À propos")]
ICONES_NAV = {"accueil": ":material/home:", "assistant": ":material/chat_bubble:", "articles": ":material/menu_book:", "tableau": ":material/bar_chart:",
              "historique": ":material/history:", "apropos": ":material/info:"}

st.set_page_config(page_title="Assistant Code du travail • Djibouti", page_icon=str(ASSETS / "logo.png"), layout="wide",
                   initial_sidebar_state="auto")  # auto : ouvert sur ordinateur, replié sur téléphone


# ---------- accès à l'assistant ----------
@st.cache_resource
def assistant_local():
    from src.pipeline import construire_assistant

    return construire_assistant()


def _api(chemin, charge=None):
    donnees = json.dumps(charge).encode() if charge is not None else None
    req = urllib.request.Request(API_URL + chemin, data=donnees, headers={"Content-Type": "application/json"},
                                 method="POST" if charge is not None else "GET")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def poser(question, k=None):
    if API_URL:
        return _api("/question", {"question": question, **({"k": k} if k else {})})
    return assistant_local().repondre(question, journaliser=True, k=k)


@st.cache_data(show_spinner=False)
def liste_articles():
    """[{id, intitule}] de tous les articles du Code chargé."""
    if API_URL:
        req = urllib.request.Request(API_URL + "/articles")
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    return assistant_local().liste_articles()


def lire_article(ref):
    if API_URL:
        req = urllib.request.Request(API_URL + "/article/" + urllib.parse.quote(str(ref)))
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    return assistant_local().article(ref)


def informations():
    return _api("/version") if API_URL else assistant_local().informations()


def retour(id_reponse, utile):
    if not id_reponse:
        return
    if API_URL:
        _api("/retour", {"id_reponse": id_reponse, "utile": utile})
    else:
        from src import journal

        journal.enregistrer_retour(id_reponse, utile)


# ---------- style ----------
@functools.lru_cache(maxsize=8)
def b64(nom):
    p = ASSETS / nom
    if not p.is_file():
        return ""
    mime = "image/png" if p.suffix == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def appliquer_style():
    css = (DOSSIER / "style.css").read_text(encoding="utf-8")
    css = css.replace(":root{", f":root{{--fond-url:url('{b64('fond_port.jpg')}');--bandeau-url:url('{b64('bandeau_travail.jpg')}');--accueil-url:url('{b64('fond_accueil.jpg')}');--source-url:url('{b64('source_accueil.jpg')}');", 1)
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def entete(titre, icone, sous_titre=""):
    st.markdown(f"<div class='titre'>{icone} {html.escape(titre)}</div><div class='soulign'></div>"
                + (f"<p style='color:#5B6B82;margin-top:-.5rem'>{html.escape(sous_titre)}</p>" if sous_titre else ""),
                unsafe_allow_html=True)


def kpi(col, icone, couleur, valeur, libelle, detail):
    col.markdown(f"<div class='kpi'><div class='ico' style='background:{couleur}22'>{icone}</div><div class='val'>{valeur}</div>"
                 f"<div class='lib'>{html.escape(libelle)}</div><div class='det'>{html.escape(detail)}</div></div>", unsafe_allow_html=True)


# ---------- état ----------
if "page" not in st.session_state:
    demande = st.query_params.get("p", "accueil")
    st.session_state.page = demande if demande in {c for c, _, _ in PAGES} else "accueil"
if "messages" not in st.session_state:
    st.session_state.messages = []

appliquer_style()

try:
    INFOS = informations()
except Exception as _erreur:
    from src import journal as _journal

    _journal.signaler_exception("plateforme : démarrage", _erreur)
    st.error("L'assistant n'est pas disponible pour le moment. Réessayez dans un instant.")
    st.stop()

# ---------- barre latérale ----------
with st.sidebar:
    st.markdown(f"<div class='marque'><img src='{b64('logo_blanc.png')}'/><div class='nom'>Code du travail<br>de Djibouti</div>"
                "<div class='sous'>Assistant Intelligent</div></div>", unsafe_allow_html=True)
    for cle, ico, nom in PAGES:
        if st.button(nom, key=f"nav_{cle}", icon=ICONES_NAV[cle], type="primary" if st.session_state.page == cle else "secondary"):
            st.session_state.page = cle
            st.session_state.fermer_menu = True
            st.rerun()
    st.markdown(f"<div class='skyline'></div><div class='devise'>Comprendre vos droits,<br>Connaître vos obligations</div>", unsafe_allow_html=True)
    st.markdown(f"<div style='text-align:center;color:#ffffffaa;font-size:.75rem;margin-top:.6rem'>Version {html.escape(str(INFOS.get('version_application', '?')))}</div>",
                unsafe_allow_html=True)


if st.session_state.pop("fermer_menu", False):
    # Sur téléphone, le menu recouvre l'écran : on le replie après le choix d'une page.
    import streamlit.components.v1 as _composants

    _composants.html(
        "<script>(function(){var n=0,t=setInterval(function(){try{var p=window.parent;"
        "if(p.innerWidth>768){clearInterval(t);return;}"
        "var b=p.document.querySelector('[data-testid=\"stSidebarCollapseButton\"] button');"
        "if(b){b.click();clearInterval(t);}}catch(e){clearInterval(t);}if(++n>20)clearInterval(t);},150);})();</script>",
        height=0,
    )


def _rendre_installable():
    """Permet d'installer la plateforme comme application sur téléphone (icône, nom, plein écran).

    Le manifeste et les icônes sont dans le dossier static/ (service statique activé dans .streamlit/config.toml).
    Si le dossier est absent (lancement local depuis plateforme/), la plateforme fonctionne normalement.
    """
    import streamlit.components.v1 as _composants

    _composants.html(
        "<script>(function(){try{var d=window.parent.document,h=d.head;"
        "function ajouter(rel,href,extra){var l=d.createElement('link');l.rel=rel;l.href=href;"
        "if(extra){for(var k in extra){l.setAttribute(k,extra[k]);}}h.appendChild(l);}"
        "function meta(n,c){var m=d.createElement('meta');m.name=n;m.content=c;h.appendChild(m);}"
        "if(!d.querySelector('link[rel=manifest]')){"
        "ajouter('manifest','/app/static/manifest.webmanifest');"
        "ajouter('apple-touch-icon','/app/static/apple-touch-icon.png');"
        "meta('theme-color','#15395B');meta('mobile-web-app-capable','yes');"
        "meta('apple-mobile-web-app-capable','yes');meta('apple-mobile-web-app-title','Code du travail');}"
        "}catch(e){}})();</script>",
        height=0,
    )


_rendre_installable()


def aller(page, question=None):
    st.session_state.page = page
    if question:
        st.session_state.a_poser = question


def bandeaux():
    for a in INFOS.get("avertissements", []):
        st.markdown(f"<div class='avert jaune'>⚠️ {html.escape(a)}</div>", unsafe_allow_html=True)


# ---------- pages ----------
def page_accueil():
    st.markdown("<style>.block-container{max-width:none!important;padding-top:0!important}</style>", unsafe_allow_html=True)
    st.markdown(
        "<div class='hero-home'>"
        "<div class='texte'><h1>Code du travail<br>de Djibouti</h1><div class='trait'></div>"
        "<p>Votre assistant intelligent pour comprendre<br>le Code du travail de la République de Djibouti</p></div></div>",
        unsafe_allow_html=True)
    with st.form("recherche", clear_on_submit=True, border=False):
        c1, c2 = st.columns([5, 1.4])
        q = c1.text_input("Votre question", placeholder="Posez votre question juridique…", max_chars=500, label_visibility="collapsed")
        envoyer = c2.form_submit_button("Envoyer", icon=":material/send:", type="primary", use_container_width=True)
    if envoyer and q.strip():
        aller("assistant", q.strip())
        st.rerun()
    st.write("")
    cartes = [("#1F5FA8", "⚖️", "Réponses fiables", "Des informations basées sur le Code du travail en vigueur."),
              ("#12A04B", "⚡", "Accès rapide", "Trouvez vos réponses en quelques secondes."),
              ("#1F5FA8", "🛡️", "Conseils éclairés", "Comprenez vos droits et obligations."),
              ("#6B4FC8", "📄", "Sources officielles", "Références légales et fiables.")]
    cols = st.columns(4)
    for col, (couleur, ico, titre, txt) in zip(cols, cartes):
        col.markdown(f"<div class='fiche'><div class='pastille' style='background:{couleur}'><span>{ico}</span></div>"
                     f"<div><b>{titre}</b><br><span>{txt}</span></div></div>", unsafe_allow_html=True)
    bandeaux()
    st.markdown("<div class='info-bas'><span class='i'>i</span>Cet assistant fournit des informations à titre indicatif. Pour toute décision "
                "importante, veuillez consulter le texte officiel du Code du travail.</div>", unsafe_allow_html=True)


def afficher_message(m, i):
    st.markdown(f"<div class='q'><div class='bulle'>{html.escape(m['question'])}<div class='heure'>{m['heure']}</div></div></div>",
                unsafe_allow_html=True)
    r = m["resultat"]
    refus = r["statut"] != "ok"
    with st.container(border=True):
        direct = r.get("mode") == "article_direct" and not refus
        if r.get("mode") == "article_inconnu":
            badge = "<span class='badge b-refus'>Article introuvable</span>"
        elif refus:
            badge = "<span class='badge b-refus'>Aucune réponse fiable</span>"
        elif direct:
            badge = "<span class='badge b-ok'>Article du Code — accès direct</span>"
        elif r.get("mode") == "llm":
            badge = "<span class='badge b-ok'>Réponse rédigée par IA d'après le Code — à vérifier</span>"
        else:
            badge = "<span class='badge b-ok'>Réponse extraite du Code</span>"
        st.markdown(f"{badge} &nbsp;<span style='color:#5B6B82;font-size:.8rem'>{m['heure']} • {r.get('duree_s', 0):.2f} s</span>", unsafe_allow_html=True)
        extractif = (r.get("mode") == "extractif") and r.get("articles") and not refus
        if direct:
            for a in r["articles"]:
                st.markdown(f"<div class='reponse'><b>Article {html.escape(str(a['id']))}</b> "
                            f"<span style='color:#5B6B82'>— {html.escape(a.get('version', ''))}</span><br>"
                            f"<span style='color:#5B6B82;font-size:.85rem'>{html.escape(a.get('intitule', ''))}</span><br><br>"
                            f"{html.escape(a['texte']).replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)
        elif extractif:
            a0 = r["articles"][0]
            st.markdown(f"<div class='reponse'><b>Article {html.escape(str(a0['id']))}</b> "
                        f"<span style='color:#5B6B82'>— {html.escape(a0.get('version', ''))}</span><br><br>{html.escape(a0['texte'])}</div>",
                        unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='reponse {'refus' if refus else ''}'>{html.escape(r['reponse'])}</div>", unsafe_allow_html=True)
        if r.get("statut") == "ok" and not direct:
            pct = int(max(0, min(1, r.get("confiance", 0))) * 100)
            st.markdown(f"Confiance de la recherche : <span class='barre'><span style='width:{pct}%'></span></span> <b>{pct} %</b>",
                        unsafe_allow_html=True)
        if r.get("question_reformulee"):
            st.caption(f"Recherche effectuée avec : « {r['question_reformulee']} »")
        for a in r.get("alertes", []):
            st.markdown(f"<div class='avert jaune'>⚠️ {html.escape(str(a))}</div>", unsafe_allow_html=True)
        if r.get("articles") and not refus and not direct:
            reste = r["articles"][1:] if extractif else r["articles"]
            if reste:
                st.markdown(f"**📚 {'Autres articles trouvés, classés du plus au moins pertinent' if extractif else 'Articles trouvés, classés par pertinence'} "
                            f"({len(reste)})** — Top {len(r['articles'])} au total")
            for j, a in enumerate(reste):
                pert = f" • pertinence {int(a['score'] * 100)} %" if a.get("score") is not None else ""
                with st.expander(f"Article {a['id']}{pert}", expanded=(j == 0 and not extractif)):
                    st.caption(a.get("intitule", ""))
                    st.write(a["texte"])
        if refus and r.get("mode") != "article_inconnu":
            st.markdown("<div class='avert'>💡 Reformulez avec d'autres mots, ou contactez l'inspection du travail.</div>", unsafe_allow_html=True)
        b1, b2, _ = st.columns([1, 1, 4])
        if m.get("avis") is None:
            if b1.button("👍 Utile", key=f"u{i}"):
                m["avis"] = True
                retour(r.get("id_reponse"), True)
                st.rerun()
            if b2.button("👎 Pas utile", key=f"n{i}"):
                m["avis"] = False
                retour(r.get("id_reponse"), False)
                st.rerun()
        else:
            st.caption("Merci pour votre avis." if m["avis"] else "Merci, nous améliorerons la recherche.")


def page_assistant():
    entete("Assistant", "💬")
    bandeaux()
    st.markdown("<div class='avert'>ℹ️ Information générale tirée du Code du travail • pas un conseil juridique • votre question est "
                "enregistrée de façon anonyme pour améliorer l'assistant : n'y mettez ni nom ni données personnelles.</div>", unsafe_allow_html=True)
    question = st.session_state.pop("a_poser", None)
    k_defaut = int(INFOS.get("k_par_defaut", 5))
    k_max = int(INFOS.get("k_max", 30))
    options_k = sorted({1, 3, 5, 10, k_max, k_defaut})
    choix_k = st.segmented_control("Nombre d'articles affichés (K)", options_k, default=k_defaut, key="k_affiche",
                                   format_func=lambda x: f"Tous ({x} max)" if x == k_max else f"Top {x}",
                                   help="K = combien d'articles, classés par pertinence, sont renvoyés pour chaque question. "
                                        "Astuce : écrivez « article 8 » pour obtenir directement le texte complet de l'article 8.")
    k_choisi = int(choix_k or k_defaut)
    saisie = st.chat_input("Posez votre question sur le Code du travail…", max_chars=500)
    question = saisie or question
    if question:
        with st.spinner("Recherche dans le Code du travail…"):
            try:
                res = poser(question, k_choisi)
            except Exception as erreur:
                from src import journal as _journal

                _journal.signaler_exception("plateforme : question", erreur)
                res = {"statut": "invalide", "reponse": "Le service est momentanément indisponible. Réessayez.", "articles": [], "alertes": []}
        st.session_state.messages.append({"question": question, "resultat": res, "heure": datetime.datetime.now().strftime("%H:%M"), "avis": None})
    if not st.session_state.messages:
        st.markdown("<div class='carte'><b>Commencez par une question…</b><br><span style='color:#5B6B82'>ou choisissez un exemple :</span></div>",
                    unsafe_allow_html=True)
        cols = st.columns(2)
        for i, ex in enumerate(EXEMPLES):
            if cols[i % 2].button(ex, key=f"exa{i}", use_container_width=True):
                aller("assistant", ex)
                st.rerun()
    else:
        if st.button("➕ Nouvelle conversation"):
            st.session_state.messages = []
            st.rerun()
        for i, m in enumerate(st.session_state.messages):
            afficher_message(m, i)


def page_articles():
    entete("Articles du Code", "📖", "Lisez le texte complet de n'importe quel article.")
    bandeaux()
    liste = liste_articles()
    ids = [a["id"] for a in liste]
    if st.session_state.get("article_courant") not in ids:
        st.session_state.article_courant = ids[0]

    def _pas(delta):
        i = ids.index(st.session_state.article_courant) + delta
        st.session_state.article_courant = ids[max(0, min(len(ids) - 1, i))]

    c1, c2, c3 = st.columns([4, 1, 1], vertical_alignment="bottom")
    c1.selectbox("Numéro de l'article (tapez le numéro pour filtrer)", ids, key="article_courant", format_func=lambda i: f"Article {i}")
    c2.button("◀ Précédent", on_click=_pas, args=(-1,), use_container_width=True)
    c3.button("Suivant ▶", on_click=_pas, args=(1,), use_container_width=True)
    a = lire_article(st.session_state.article_courant)
    if not a:
        st.warning("Article introuvable.")
        return
    st.markdown(f"<div class='reponse'><b>Article {html.escape(str(a['id']))}</b> <span style='color:#5B6B82'>— {html.escape(a.get('version', ''))}</span><br>"
                f"<span style='color:#5B6B82;font-size:.85rem'>{html.escape(a.get('intitule', ''))}</span><br><br>"
                f"{html.escape(a['texte']).replace(chr(10), '<br>')}</div>", unsafe_allow_html=True)
    st.caption(f"{len(ids)} articles dans le Code chargé. Texte issu de copies non officielles : pour une décision importante, vérifiez le texte officiel.")


def lire_benchmark():
    pour_reel = config.RESULTATS / "comparaison_test.csv"
    meta = config.GAGNANT
    if pour_reel.exists() and meta.exists() and json.loads(meta.read_text(encoding="utf-8")).get("origine_donnees") != "echantillon":
        return pd.read_csv(pour_reel), True
    exemple = RACINE / "docs" / "exemple_resultats_echantillon" / "comparaison_test.csv"
    return (pd.read_csv(exemple), False) if exemple.exists() else (None, False)


@st.cache_data(show_spinner="Calcul des matrices…", ttl=300)
def matrices_du_gagnant(jeu: str):
    """Détail par question du moteur en production. Priorité au fichier écrit par `python -m src.matrices`
    (qui peut inclure un modèle de langue) ; sinon calcul direct en réponse extractive."""
    from src import matrices as mx
    from src.evaluation import charger_questions
    from src.pipeline import Assistant

    a = assistant_local()
    fichier = config.RESULTATS / "matrice_detail.csv"
    if fichier.exists():
        d = pd.read_csv(fichier, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        d["confiance"] = d["confiance"].astype(float)
        source = "fichier resultats/matrice_detail.csv"
    else:
        chemin = config.QUESTIONS if config.QUESTIONS.exists() else config.QUESTIONS_EXEMPLE
        if chemin == config.QUESTIONS_EXEMPLE and a.origine_donnees != "echantillon":
            return None, "questions manquantes"
        sans_modele = Assistant(a.articles, a.moteur, a.seuil, "aucun", a.k, a.origine_donnees)
        d = mx.classer_questions(sans_modele, charger_questions(chemin))
        source = "calcul direct, réponse extractive"
    if jeu != "tous":
        d = d[d["jeu"] == jeu]
    return d, source


def grille_matrice(m, bons, largeur_premiere="30%"):
    """Matrice de comptes en HTML : vert = comportement souhaité, rouge = erreur, intensité = part de la ligne."""
    t = ["<table class='matrice'><thead><tr><th></th>" + "".join(f"<th>{html.escape(str(c))}</th>" for c in m.columns) + "</tr></thead><tbody>"]
    for i, (nom, ligne) in enumerate(m.iterrows()):
        total = int(ligne.sum())
        cases = []
        for j, v in enumerate(ligne):
            v = int(v)
            if v == 0:
                cases.append("<td class='vide'></td>")
                continue
            part = v / total if total else 0
            fond = f"rgba(18,160,75,{0.18 + 0.45 * part:.2f})" if (i, j) in bons else f"rgba(215,38,61,{0.15 + 0.4 * part:.2f})"
            cases.append(f"<td style='background:{fond}'><b>{v}</b><span>{part:.0%}</span></td>")
        t.append(f"<tr><th class='lig'>{html.escape(str(nom))}</th>{''.join(cases)}</tr>")
    t.append("</tbody></table>")
    return "".join(t)


def section_matrices():
    from src import matrices as mx

    st.markdown("### Matrices du moteur en production")
    jeu = st.radio("Questions évaluées", ["test", "reglage", "tous"], horizontal=True, key="jeu_matrices",
                   format_func={"test": "Jeu de test (juge)", "reglage": "Jeu de réglage", "tous": "Tous"}.get)
    d, source = matrices_du_gagnant(jeu)
    if d is None or d.empty:
        st.info("Matrices indisponibles : créez `tests/questions.csv` puis lancez `python -m src.matrices`.")
        return
    st.caption(f"Moteur : **{INFOS.get('moteur', '?')}** • {len(d)} questions • source : {source}")
    with st.container(border=True):
        st.markdown("**Matrice de confusion**<br><span style='color:#5B6B82;font-size:.85rem'>Lignes : type de question • colonnes : ce que fait le système</span>", unsafe_allow_html=True)
        st.markdown(grille_matrice(mx.matrice_confusion(d), {(0, 0), (1, 0), (2, 2)}), unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("**Matrice des erreurs : recherche × lecture**<br><span style='color:#5B6B82;font-size:.85rem'>"
                    "Lignes : issue de la recherche • colonnes : issue de la lecture (rédaction de la réponse)</span>", unsafe_allow_html=True)
        st.markdown(grille_matrice(mx.matrice_erreurs(d), {(0, 0), (5, 5)}), unsafe_allow_html=True)
        if not d["mode"].isin(["llm", "repli_extractif", "llm_non_trouve"]).any():
            st.markdown("<div class='avert'>ℹ️ Réponses évaluées <b>sans modèle de langue</b> : le texte est copié de l'article, "
                        "les erreurs de lecture sont donc impossibles ici.</div>", unsafe_allow_html=True)


def page_tableau():
    import altair as alt

    from src import surveillance

    entete("Tableau de bord", "📊", "Qualité de la recherche (benchmark) et usage de la plateforme (journal).")
    df, reel = lire_benchmark()
    if df is not None and not reel:
        st.markdown("<div class='avert jaune'>⚠️ Chiffres du benchmark calculés sur l'<b>échantillon de démonstration</b> : "
                    "ils ne mesurent pas le vrai Code. Lancez <code>python -m src.evaluation</code> sur les données officielles.</div>",
                    unsafe_allow_html=True)
    s = surveillance.resumer()
    c = st.columns(5)
    kpi(c[0], "❓", "#1F5FA8", s["questions"], "Questions posées", "enregistrées dans le journal")
    kpi(c[1], "🛑", "#D7263D", f"{s['taux_refus']:.0%}" if s["taux_refus"] is not None else "—", "Taux de refus", "questions sans réponse fiable")
    kpi(c[2], "🎯", "#6AB2E7", f"{s['confiance_moyenne']:.2f}" if s["confiance_moyenne"] is not None else "—", "Confiance moyenne", "score du 1er article")
    kpi(c[3], "👍", "#12A04B", f"{s['taux_utile']:.0%}" if s["taux_utile"] is not None else "—", "Retours « utile »", f"{s['retours']} avis reçus")
    kpi(c[4], "📚", "#D98A1E", INFOS.get("nombre_articles", "—"),
        "Articles indexés", INFOS.get("origine_donnees", ""))
    st.write("")
    if df is None:
        st.info("Aucun résultat de benchmark disponible : lancez `python -m src.evaluation`.")
        return
    g1, g2 = st.columns(2)
    d = df.copy()
    d["moteur"] = d["moteur"].astype(str)
    with g1.container(border=True):
        st.markdown("<div><b>Rappel@3 par méthode</b><br><span style='color:#5B6B82;font-size:.85rem'>Le bon article est-il parmi les 3 premiers ? (jeu de test)</span>", unsafe_allow_html=True)
        ch = alt.Chart(d).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5, color="#1F5FA8").encode(
            x=alt.X("moteur:N", sort=None, title=None, axis=alt.Axis(labelAngle=-35, labelOverlap=False, labelLimit=120)),
            y=alt.Y("rappel@3:Q", scale=alt.Scale(domain=[0, 1]), title=None), tooltip=["moteur", "rappel@3", "rappel@1", "MRR"]).properties(height=280)
        st.altair_chart(ch, use_container_width=True)
    with g2.container(border=True):
        st.markdown("<div><b>Fiabilité du refus</b><br><span style='color:#5B6B82;font-size:.85rem'>Refus corrects (hors sujet) et faux refus</span>", unsafe_allow_html=True)
        long = d.melt(id_vars="moteur", value_vars=["refus_correct", "faux_refus"], var_name="mesure", value_name="valeur")
        ch2 = alt.Chart(long).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("moteur:N", sort=None, title=None, axis=alt.Axis(labelAngle=-35, labelOverlap=False, labelLimit=120)), xOffset="mesure:N",
            y=alt.Y("valeur:Q", scale=alt.Scale(domain=[0, 1]), title=None),
            color=alt.Color("mesure:N", scale=alt.Scale(domain=["refus_correct", "faux_refus"], range=["#12A04B", "#D7263D"]), legend=alt.Legend(orient="bottom", title=None)),
            tooltip=["moteur", "mesure", "valeur"]).properties(height=280)
        st.altair_chart(ch2, use_container_width=True)
    st.markdown("**Tableau complet (jeu de test)**")
    st.dataframe(d, hide_index=True, use_container_width=True)
    st.write("")
    section_matrices()
    if s["questions_refusees_frequentes"]:
        st.markdown("**Questions refusées les plus fréquentes** (à transformer en nouvelles questions de test)")
        st.table(pd.DataFrame(s["questions_refusees_frequentes"], columns=["Question", "Fois"]))


def page_historique():
    entete("Historique", "🕘", "Les questions de cette session.")
    if not st.session_state.messages:
        st.info("Aucune question pour l'instant. Rendez-vous dans l'Assistant.")
        return
    lignes = [{"Heure": m["heure"], "Question": m["question"], "Statut": m["resultat"]["statut"],
               "Article": (m["resultat"]["articles"][0]["id"] if m["resultat"].get("articles") and m["resultat"]["statut"] == "ok" else "—"),
               "Confiance": m["resultat"].get("confiance")} for m in st.session_state.messages]
    df = pd.DataFrame(lignes)
    st.dataframe(df, hide_index=True, use_container_width=True)
    st.download_button("⬇️ Télécharger en CSV", df.to_csv(index=False).encode("utf-8"), "historique.csv", "text/csv")


def page_apropos():
    entete("À propos", "ℹ️")
    st.markdown("<div class='hero' style='padding:1.6rem 2rem'><h1 style='font-size:1.7rem'>Un assistant qui préfère se taire plutôt que d'inventer</h1>"
                "<p>Projet du module <b>Déploiement du Modèle IA</b>, Master 2 IAMD.</p></div>", unsafe_allow_html=True)
    a, b = st.columns(2)
    with a.container(border=True):
        st.markdown("<b>Comment ça marche</b>", unsafe_allow_html=True)
        for n, t in enumerate(["Vous posez une question en français.", "La recherche classe les articles du Code (méthode choisie par un benchmark équitable).",
                               "Si la confiance est sous le seuil, l'assistant refuse.", "Sinon il affiche l'article, sa version et son texte."], 1):
            st.markdown(f"<div class='etape'><div class='n'>{n}</div><div>{t}</div></div>", unsafe_allow_html=True)
    with a:
        st.markdown(f"<div class='carte'><b>Équipe</b><br>{html.escape(EQUIPE[0])}<br>{html.escape(EQUIPE[1])}<br>"
                    f"<span style='color:#5B6B82'>Sous la direction de {html.escape(ENCADRANT)}</span></div>", unsafe_allow_html=True)
    with b:
        st.markdown("<div class='carte'><b>Limites à connaître</b><ul>"
                    "<li>Information générale, <b>pas un conseil juridique</b>.</li>"
                    "<li>Texte issu de copies non officielles du Code (loi n° 133/AN/05/5ème L du 28 janvier 2006).</li>"
                    "<li>Le Code est en cours de révision : vérifiez la version affichée.</li>"
                    "<li>Français uniquement ; zones franches hors périmètre.</li></ul></div>", unsafe_allow_html=True)
        st.markdown("<div class='carte'><b>Version technique</b><br>"
                    f"Moteur : <code>{html.escape(str(INFOS.get('moteur', '—')))}</code> • seuil : <code>{html.escape(str(INFOS.get('seuil', '—')))}</code><br>"
                    f"Données : <code>{html.escape(str(INFOS.get('origine_donnees', '—')))}</code></div>", unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown("<b>Versions</b>", unsafe_allow_html=True)
        st.dataframe(pd.DataFrame([
            ("Plateforme", INFOS.get("version_application", "—")),
            ("Texte du Code", f"{INFOS.get('version_code', '—')} — {INFOS.get('version_donnees', '—')}"),
            ("Moteur de recherche @ seuil de refus", INFOS.get("version_moteur", "—")),
            ("K par défaut (articles renvoyés)", f"{INFOS.get('k_par_defaut', '—')} (maximum {INFOS.get('k_max', '—')})"),
            ("Modèle de langue", INFOS.get("fournisseur", "—") if INFOS.get("fournisseur") != "aucun" else "aucun (réponse extraite du Code)"),
        ], columns=["Élément", "Version"]), hide_index=True, use_container_width=True)
        journal_versions = config.RACINE / "CHANGELOG.md"
        if journal_versions.exists():
            with st.expander("Historique des versions (CHANGELOG)"):
                st.markdown(journal_versions.read_text(encoding="utf-8"))
    st.caption("Logo et illustrations créés pour ce projet.")


{"accueil": page_accueil, "assistant": page_assistant, "articles": page_articles, "tableau": page_tableau, "historique": page_historique, "apropos": page_apropos}[st.session_state.page]()
