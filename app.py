"""AfriData – application Streamlit (contenu v2, docs/specification-contenu.md).

Pour un pays africain : ce qu'on cite souvent, ce que ça cache, et comment le pays se compare
dans le temps aux BRICS et aux pays à revenu élevé.
Lancement : streamlit run app.py
Calculs : src/indicateurs_derives.py ; mise en forme : src/design.py.
"""

from __future__ import annotations

import html
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import design
from src import indicateurs_derives as D
from src.calculs import Valeur, derniere_valeur, proportion
from src.collecte import charger_donnees, date_collecte, serie
from src.config import BRICS, INDICATEURS, PAYS_AFRICAINS, PAYS_PAR_DEFAUT, SOURCES

st.set_page_config(page_title="AfriData", page_icon="🌍", layout="centered",
                   initial_sidebar_state="collapsed")

MODE = design.mode(getattr(getattr(st.context, "theme", None), "type", None))
T = design.JETONS[MODE]
COULEURS = design.SERIES[MODE]
# Segments de la barre « Sur 100 adultes » (validés : orange / bleu / vert ; gris neutre pour le reste)
SEGMENTS = {"clair": {"chomage": "#d5653d", "sans_protection": "#5b6fd6", "avec_protection": "#1f8a70",
                      "inactifs": "#C9CEC4"},
            "sombre": {"chomage": "#e76624", "sans_protection": "#6b8af0", "avec_protection": "#0aac8a",
                       "inactifs": "#3A4A44"}}[MODE]
CONFIG_GRAPHE = {"displaylogo": False, "modeBarButtonsToRemove": ["zoom2d", "pan2d", "select2d", "lasso2d", "zoomIn2d", "zoomOut2d", "autoScale2d", "resetScale2d"], "toImageButtonOptions": {"filename": "afridata", "scale": 2}}  # garde le bouton « télécharger en image »
DOSSIER_CACHE = Path(__file__).resolve().parent / "data" / "cache"

SUJETS = {
    "emploi": {"titre": "Emploi", "icone": ":material/work:", "forme": "personne",
               "accroche": "Peu de chômage, mais beaucoup de travail sans protection",
               "temps": ["SL.UEM.TOTL.ZS", "SL.EMP.VULN.ZS", "SL.EMP.WORK.ZS"],
               "carte": "EMP_NIFL_SEX_RT_A"},
    "energie": {"titre": "Énergie", "icone": ":material/bolt:", "forme": "maison",
                "accroche": "Le pourcentage monte, les exclus restent",
                "temps": ["EG.ELC.ACCS.ZS", "EG.CFT.ACCS.ZS"], "carte": "EG.CFT.ACCS.ZS"},
    "education": {"titre": "École", "icone": ":material/school:", "forme": "enfant",
                  "accroche": "Aller à l'école ne suffit pas",
                  "temps": ["SE.PRM.CMPT.ZS", "SE.SEC.CMPT.LO.ZS"], "carte": "SE.SEC.CMPT.LO.ZS"},
}
# Projections autorisées par la spécification (les autres séries ne sont jamais prolongées)
PROJETABLES = {"SL.UEM.TOTL.ZS", "SL.EMP.VULN.ZS", "EG.ELC.ACCS.ZS", "EG.CFT.ACCS.ZS",
               "AFD.SCOLARISES", "SE.PRM.CMPT.ZS"}
NOMS_COURTS = {"SL.UEM.TOTL.ZS": "Chômage", "SL.EMP.VULN.ZS": "À son compte ou aide familiale",
               "SL.EMP.WORK.ZS": "Salariés", "EG.ELC.ACCS.ZS": "Électricité",
               "EG.CFT.ACCS.ZS": "Cuisine au gaz ou à l'électricité", "SE.PRM.CMPT.ZS": "Fin du primaire (écoles)",
               "SE.SEC.CMPT.LO.ZS": "Fin du collège (écoles)"}

st.markdown(design.css(MODE), unsafe_allow_html=True)


def _version(nom_fichier: str) -> float:
    """Date de modification d'un fichier : le cache est recalculé quand les données changent."""
    f = DOSSIER_CACHE / nom_fichier
    return f.stat().st_mtime if f.exists() else 0.0


@st.cache_data(show_spinner="Chargement des données…")
def donnees(version_fichier: float = 0.0) -> pd.DataFrame:
    return charger_donnees()


@st.cache_data
def rapport_projections(version_fichier: float = 0.0) -> pd.DataFrame | None:
    fichier = DOSSIER_CACHE / "projections_rapport.csv"
    return pd.read_csv(fichier) if fichier.exists() else None


@st.cache_data
def projections(version_fichier: float = 0.0) -> pd.DataFrame | None:
    fichier = DOSSIER_CACHE / "projections.csv"
    return pd.read_csv(fichier) if fichier.exists() else None


@st.cache_data
def moyenne_temps(code: str, groupe: str, version_fichier: float = 0.0) -> pd.DataFrame:
    return D.moyenne_groupe_temps(donnees(version_fichier), code, groupe)


@st.cache_data
def barre_brics(version_fichier: float = 0.0):
    return D.sur_100_moyenne(donnees(version_fichier), list(BRICS), "BRICS")


@st.cache_data
def nuage(version_fichier: float = 0.0) -> pd.DataFrame:
    return D.nuage_chomage_informel(donnees(version_fichier))


@st.cache_data
def sensibilite(version_fichier: float = 0.0):
    return D.sensibilite_lien(donnees(version_fichier))


def fr(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def nom(code: str) -> str:
    return PAYS_AFRICAINS.get(code) or BRICS.get(code) or code


MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre",
        "octobre", "novembre", "décembre"]


def date_fr(iso: str | None) -> str:
    if not iso:
        return "–"
    a, m, j = iso.split("-")
    return f"{int(j)} {MOIS[int(m) - 1]} {a}"


def ligne_carte(valeur: Valeur | None, libelle: str, singulier: str, pluriel: str, sur_100: bool = False) -> dict:
    """Données d'une ligne de carte (chiffre, « X sur 10 » ou « X sur 100 », libellé)."""
    if valeur is None:
        return {"valeur": None, "libelle": libelle, "proportion_txt": ""}
    texte = (f"{'moins de 1' if valeur.valeur < .5 else round(valeur.valeur)} {pluriel} sur 100" if sur_100
             else proportion(valeur.valeur, singulier, pluriel)[0])
    return {"valeur": valeur, "libelle": libelle, "proportion_txt": texte}


# ---------------------------------------------------------------------------
# Marque, choix du pays, carte
# ---------------------------------------------------------------------------
V = _version("donnees.csv")
d = donnees(V)
proj = projections(_version("projections.csv"))
rapport = rapport_projections(_version("projections_rapport.csv"))
AVEC_CRISE = set(rapport.loc[rapport["scenario_crise"], "indicateur"]) if rapport is not None else set()

st.markdown('<div class="marque" id="choisir"><b>AfriData<sup>✳</sup></b>'
            "<span>Les chiffres du développement en Afrique, et ce qu'ils ne disent pas.</span></div>",
            unsafe_allow_html=True)


def choisir_sur_carte() -> None:
    """Appelée seulement quand on touche la carte (avant le réaffichage)."""
    points = st.session_state.get("carte", {}).get("selection", {}).get("points", [])
    if not points:
        return
    point = points[0]
    clique = point.get("location")
    if clique is None and point.get("point_index") is not None:
        clique = st.session_state.get("_ordre_carte", [None] * 99)[point["point_index"]]
    if clique in PAYS_AFRICAINS:
        st.session_state.pays = clique


codes = sorted(PAYS_AFRICAINS, key=lambda c: PAYS_AFRICAINS[c])
if "pays" not in st.session_state:
    st.session_state.pays = PAYS_PAR_DEFAUT
pays = st.selectbox("Choisir un pays", codes, key="pays", format_func=nom)

with st.expander("Ou touchez ici pour choisir le pays sur une carte", icon=":material/map:"):
    cle_carte = st.pills("Colorer la carte selon", list(SUJETS), default="emploi", key="carte_sujet",
                         format_func=lambda k: SUJETS[k]["titre"]) or "emploi"
    ind_carte = SUJETS[cle_carte]["carte"]
    derniers = (d[(d["indicateur"] == ind_carte) & d["pays"].isin(PAYS_AFRICAINS)]
                .sort_values("annee").groupby("pays").tail(1))
    st.session_state["_ordre_carte"] = list(derniers["pays"])
    carte = go.Figure(go.Choropleth(
        locations=derniers["pays"], z=derniers["valeur"].clip(upper=100), colorscale=design.RAMPE[MODE],
        zmin=0, zmax=100,
        text=[f"{nom(p)} : {v:.0f} % ({a})" for p, v, a in zip(derniers.pays, derniers.valeur, derniers.annee)],
        hoverinfo="text", marker_line_color=T["fond"], marker_line_width=.6,
        colorbar=dict(title="%", orientation="h", thickness=10, len=.7, x=.5, y=-.02,
                      tickfont=dict(color=T["encre2"]))))
    carte.add_trace(go.Choropleth(locations=[pays], z=[0], colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
                                  showscale=False, marker_line_color=T["encre"], marker_line_width=2.4,
                                  hoverinfo="skip"))
    carte.update_geos(scope="africa", showframe=False, showcoastlines=False, projection_type="mercator",
                      bgcolor="rgba(0,0,0,0)", showland=True, landcolor=T["fond2"])
    design.theme_graphique(carte, MODE, 420, legende=False)
    carte.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(carte, width="stretch", on_select=choisir_sur_carte, theme=None,
                    selection_mode="points", key="carte", config={"displayModeBar": False})
    st.caption(f"Touchez un pays pour l'afficher (le pays choisi est entouré). Couleur : "
               f"{INDICATEURS[ind_carte]['libelle'].lower()}, du plus clair (peu) au plus foncé (beaucoup).")

# ---------------------------------------------------------------------------
# Chiffres de tête : phrases calculées, valeurs des cartes
# ---------------------------------------------------------------------------
phrases = {cle: D.PHRASES[cle](d, pays) for cle in SUJETS}
barre_pays = D.sur_100_adultes(d, pays)
chom = derniere_valeur(d, "SL.UEM.TOTL.ZS", pays)


def _v(code: str, valeur: float, annee: int, nature: str, source: str = "calcul") -> Valeur:
    return Valeur(code, float(valeur), int(annee), source, nature)


def lignes_sujet(cle: str) -> tuple[dict, dict]:
    """(ce qu'on cite souvent, ce que ça cache) pour la carte d'un sujet."""
    if cle == "emploi":
        if barre_pays is None:
            return ligne_carte(None, "Au chômage", "", ""), ligne_carte(None, "Sans protection", "", "")
        an = max(barre_pays.annees.values())
        an_sp = barre_pays.annees.get(D.INF, barre_pays.annees.get(D.SAL, an))
        lib = ("Sans protection sociale" if barre_pays.mode == "informel"
               else "À son compte ou aide familiale")
        return (ligne_carte(_v("AFD.CHOMAGE100", barre_pays.chomage, an, "estimé"),
                            "Au chômage (sur 100 adultes)", "adulte", "adultes", sur_100=True),
                ligne_carte(_v("AFD.SANSPROT100", barre_pays.sans_protection, an_sp,
                               "mesuré" if barre_pays.mode == "informel" else "estimé"),
                            f"{lib} (sur 100 adultes)", "adulte", "adultes", sur_100=True))
    if cle == "energie":
        # Même population des deux côtés : les habitants des campagnes
        elec = derniere_valeur(d, "EG.ELC.ACCS.RU.ZS", pays)
        cft_r = derniere_valeur(d, "EG.CFT.ACCS.RU.ZS", pays)
        cite = ligne_carte(elec, "Ont l'électricité (campagne)", "habitant", "habitants", sur_100=True)
        cache = ligne_carte(cft_r, "Cuisinent au gaz ou à l'électricité (campagne) ; les autres, au bois ou au charbon",
                            "habitant", "habitants", sur_100=True)
        if cft_r is not None and elec is not None and elec.valeur - cft_r.valeur >= D.SEUIL_CONTRADICTION:
            cache["proportion_txt"] = "seulement " + cache["proportion_txt"]
        return cite, cache
    scol = derniere_valeur(d, "AFD.SCOLARISES", pays)
    lire = D.savent_lire(d, pays)
    if lire:
        # Même période récente des deux côtés (l'entonnoir d'enquête porte sur une génération plus ancienne)
        col = _v("SE.LPV.PRIM", lire["valeur"], lire["annee"], "mesuré", "wb")
        lib, sur100 = "Savent lire à 10 ans", True
    else:
        c = D.chiffre_ecole(d, "SE.SEC.CMPT.LO.ZS", pays)
        col = _v("SE.SEC.CMPT.LO.ZS", c["valeur"], c["annee"], "mesuré", "wb") if c else None
        lib, sur100 = "Arrivent en fin de collège (chiffres des écoles)", True
    return (ligne_carte(scol, "Vont à l'école primaire", "enfant", "enfants"),
            ligne_carte(col, lib, "enfant" if lire else "jeune", "enfants" if lire else "jeunes", sur_100=sur100))


# ---------------------------------------------------------------------------
# En-tête du pays : la phrase la plus parlante
# ---------------------------------------------------------------------------
avec_phrase = [c for c in SUJETS if phrases[c]]
contradictions = [c for c in avec_phrase if phrases[c].contradiction]
# Ordre de priorité (message principal de la spécification) : emploi, puis énergie, puis école
a_la_une = (contradictions[0] if contradictions else (avec_phrase[0] if avec_phrase else None))
if a_la_une:
    ph = phrases[a_la_une]
    l_cite, l_cache = lignes_sujet(a_la_une)
    vc = l_cache["valeur"]
    grand, unite, petit = "", "", ""
    if vc is not None:
        if a_la_une == "energie":
            grand, unite, petit = f"{vc.valeur:.0f}", " sur 100", "habitants des campagnes cuisinent au gaz ou à l'électricité"
        elif a_la_une == "emploi":
            grand, unite, petit = f"{vc.valeur:.0f}", " sur 100", "adultes travaillent sans protection"
        else:
            grand, unite, petit = f"{vc.valeur:.0f}", " sur 100", "enfants de 10 ans savent lire"
    def etiq(nom_e: str, l: dict, annees: str | None = None):
        """Étiquette flottante dans la même unité que le grand chiffre (« X sur 100 … »)."""
        v_ = l["valeur"]
        if v_ is None:
            return None
        return (nom_e, f"{'moins de 1' if v_.valeur < .5 else round(v_.valeur)} sur 100 {unite_etiq}",
                annees or str(v_.annee))
    if a_la_une == "emploi":
        unite_etiq = "adultes"
        an_b = sorted(set(barre_pays.annees.values())) if barre_pays else []
        an_txt = f"{an_b[0]}-{an_b[-1]}" if len(an_b) > 1 else (str(an_b[0]) if an_b else None)
        e_cite = etiq("Chômage", l_cite, str(max(barre_pays.annees[D.A], barre_pays.annees[D.E])) if barre_pays else None)
        e_cache = etiq("Sans protection" if barre_pays and barre_pays.mode == "informel" else "Non salariés",
                       l_cache, an_txt)
    elif a_la_une == "energie":
        unite_etiq = "à la campagne"
        e_cite, e_cache = etiq("Électricité", l_cite), etiq("Cuisine au gaz ou à l'électricité", l_cache)
    else:
        unite_etiq = "enfants"
        e_cite, e_cache = etiq("Vont à l'école primaire", l_cite), etiq("Savent lire à 10 ans", l_cache)
    annees_txt = ph.texte[ph.texte.rfind("(") + 1:-2] if ph.texte.endswith(").") else ""
    st.markdown(design.hero(nom(pays), ph.choc, ph.contexte, f"{SUJETS[a_la_une]['titre']}, {annees_txt}",
                            grand, unite, petit, e_cite, e_cache), unsafe_allow_html=True)
else:
    st.markdown(design.hero(nom(pays), None), unsafe_allow_html=True)
st.markdown(design.bandeau(["Emploi", "École", "Énergie", "54 pays africains", "Sources publiques"]),
            unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 01 L'essentiel : une carte par sujet
# ---------------------------------------------------------------------------
if "sujet" not in st.session_state:
    st.session_state.sujet = "emploi"


def aller_au_sujet(cle: str) -> None:
    st.session_state.sujet = cle
    st.session_state._defiler = True


LEXIQUE = [
    ("Chômage", "Personnes sans travail qui en cherchent un. Une heure de travail payé dans la semaine suffit pour ne pas être compté comme chômeur."),
    ("Travail sans protection (emploi informel)", "Emploi sans contrat déclaré, sans cotisation retraite, sans congés payés ni assurance maladie. Ce n'est ni illégal, ni forcément pauvre."),
    ("Ne cherchent pas de travail", "Adultes qui n'ont pas de travail et n'en cherchent pas : élèves et étudiants, personnes au foyer, retraités, malades…"),
    ("Salariés", "Travailleurs payés par un employeur (salaire ou traitement)."),
    ("Cuisine propre / combustibles polluants", "Cuisine propre : au gaz ou à l'électricité. Combustibles polluants : bois, charbon, pétrole lampant, dont la fumée est dangereuse pour la santé."),
    ("Enquête auprès des ménages", "On interroge des familles : on sait combien de jeunes ont vraiment fini chaque niveau."),
    ("Chiffres des écoles", "Élèves arrivés en dernière année, comptés par les écoles. Les élèves en retard sont comptés en plus : le chiffre peut dépasser 100."),
    ("Mesuré / estimé / ancien", "Mesuré : enquête ou recensement. Estimé : calculé par un modèle quand la mesure manque. Ancien : mesure de plus de 5 ans."),
    ("BRICS", "Brésil, Russie, Inde, Chine, Afrique du Sud, et depuis 2024 Égypte, Éthiopie, Iran, Émirats arabes unis, Indonésie. Moyenne simple : chaque pays compte autant."),
]

with st.container(key="sec_plain_essentiel"):
    st.markdown(design.titre_section("01", "L'essentiel", "Trois chiffres.", "Et leur revers."),
                unsafe_allow_html=True)
    guide, lexique = st.columns([3, 2], vertical_alignment="center")
    with lexique.popover("Lexique : les mots expliqués", icon=":material/menu_book:", width="stretch"):
        for mot, definition in LEXIQUE:
            st.markdown(f"**{mot}** : {definition}")
    guide.markdown('<p class="guide">Touchez un sujet pour en savoir plus (bouton sous chaque carte). '
                   "Touchez « mesuré », « estimé » ou « ancien » "
                   "pour comprendre ces mots.</p>", unsafe_allow_html=True)
    for cle, sujet in SUJETS.items():
        cite, cache = lignes_sujet(cle)
        texte = phrases[cle].texte if phrases[cle] else None
        with st.container(key=f"paire_{cle}"):
            st.markdown(design.carte_paire(cle, sujet["titre"], texte, nom(pays), cite, cache, MODE,
                                           deja_en_tete=(cle == a_la_une)), unsafe_allow_html=True)
            st.button(f"Touchez ici : {sujet['titre'].lower()}, en détail", key=f"voir_{cle}",
                      width="stretch", icon=":material/insights:", on_click=aller_au_sujet, args=(cle,))


# ---------------------------------------------------------------------------
# Graphiques
# ---------------------------------------------------------------------------
def graphique_sur_100() -> go.Figure | None:
    """Barre empilée horizontale « Sur 100 adultes » : pays choisi, BRICS, pays à revenu élevé."""
    lignes = []
    if barre_pays:
        lignes.append((f"<b>{nom(pays)}</b>", barre_pays))
    moy = barre_brics(V)
    if moy:
        lignes.append((f"BRICS<br>({moy[1]} des {len(set(BRICS))} pays ont un chiffre)", moy[0]))
    if (b := D.sur_100_adultes(d, "HIC")) is not None:
        lignes.append(("Pays à revenu élevé", b))
    if not lignes:
        return None
    lignes = lignes[::-1]
    noms = [n + ("*" if b.mode == "salaries" else "") for n, b in lignes]
    fig = go.Figure()
    for seg in ["chomage", "sans_protection", "avec_protection", "inactifs"]:
        valeurs = [b.segments[seg] for _, b in lignes]
        clair = seg == "inactifs"
        fig.add_trace(go.Bar(
            y=noms, x=valeurs, orientation="h", name=D.LIBELLES_SEGMENTS["informel"][seg],
            marker=dict(color=SEGMENTS[seg], line=dict(color=T["fond"], width=1.5),
                        opacity=[1 if n.startswith("<b>") else .62 for n, _ in lignes]),
            text=[f"{v:.0f}" if v >= 4 else "" for v in valeurs], textposition="inside",
            insidetextanchor="middle", textfont=dict(color=T["encre"] if clair else "#FFFFFF", size=13),
            hovertemplate="%{y} : %{x:.0f} sur 100<extra>" + D.LIBELLES_SEGMENTS["informel"][seg] + "</extra>"))
    design.theme_graphique(fig, MODE, 90 + 44 * len(lignes))
    fig.update_layout(barmode="stack", bargap=.28, uniformtext=dict(minsize=11, mode="hide"), legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0,
                                                                traceorder="normal"),
                      margin=dict(l=6, r=8, t=40, b=6),
                      xaxis=dict(range=[0, 100], showticklabels=False, showgrid=False, showline=False),
                      yaxis=dict(tickfont=dict(color=T["encre"], size=13)))
    return fig


def graphique_nuage() -> tuple[go.Figure, float, int]:
    """Nuage des pays africains : chômage / travail sans protection ; seul le pays choisi est nommé."""
    t = nuage(V)
    r = D.correlation_rang(t["chomage"], t["informel"])
    taille = 8 + 32 * np.sqrt(t["population"].fillna(t["population"].median()) / t["population"].max())
    autres = t[t["pays"] != pays]
    fig = go.Figure(go.Scatter(
        x=autres["chomage"], y=autres["informel"], mode="markers", name="Autres pays africains",
        marker=dict(size=taille[autres.index], color=COULEURS["voisin"], opacity=.55, line=dict(color=T["fond"], width=1)),
        text=[nom(p) for p in autres["pays"]], customdata=autres["annee_informel"],
        hovertemplate="%{text} : chômage %{x:.0f} %, sans protection %{y:.0f} % (%{customdata})<extra></extra>"))
    p = t[t["pays"] == pays]
    if not p.empty:
        fig.add_trace(go.Scatter(
            x=p["chomage"], y=p["informel"], mode="markers+text", name=nom(pays),
            marker=dict(size=taille[p.index], color=COULEURS["pays"], line=dict(color=T["fond"], width=2)),
            text=[f"<b>{nom(pays)}</b>"], textposition="middle right", textfont=dict(size=13, color=T["encre"]),
            hovertemplate=f"{nom(pays)} : chômage %{{x:.0f}} %, sans protection %{{y:.0f}} %<extra></extra>"))
    design.theme_graphique(fig, MODE, 380)
    fig.update_layout(legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0), margin=dict(l=6, r=12, t=30, b=8),
                      xaxis=dict(title="Chômage", ticksuffix=" %",
                                 rangemode="tozero", showgrid=True, gridcolor=T["grille"]),
                      yaxis=dict(title="Sans protection", ticksuffix=" %",
                                 range=[0, 105]))
    return fig, r, len(t)


def dernier_groupe(code: str, groupe: str) -> tuple[float, int] | None:
    """Dernière valeur disponible de la moyenne d'un groupe (BRICS simple, revenu élevé publié)."""
    m = moyenne_temps(code, groupe, V).dropna(subset=["valeur"])
    if m.empty:
        return None
    return float(m["valeur"].iloc[-1]), int(m["annee"].iloc[-1])


def graphique_halteres(code_v: str, code_c: str, titre: str) -> go.Figure | None:
    lignes = []
    vv, vc = derniere_valeur(d, code_v, pays), derniere_valeur(d, code_c, pays)
    if vv and vc:
        lignes.append((nom(pays), True, vc.valeur, vv.valeur, max(vv.annee, vc.annee)))
    for groupe, nom_g in (("BRICS", "BRICS (moyenne)"), ("REVENU_ELEVE", "Pays à revenu élevé")):
        gv, gc = dernier_groupe(code_v, groupe), dernier_groupe(code_c, groupe)
        if gv and gc:
            lignes.append((nom_g, False, gc[0], gv[0], max(gv[1], gc[1])))
    if not lignes:
        return None
    lignes = lignes[::-1]
    fig = go.Figure()
    noms = [f"<b>{n}</b>" if pr else n for n, pr, *_ in lignes]
    couleur = {nom(pays): COULEURS["pays"], "BRICS (moyenne)": COULEURS["BRICS"],
               "Pays à revenu élevé": COULEURS["REVENU_ELEVE"]}
    couleurs = [couleur.get(l[0], COULEURS["pays"]) for l in lignes]
    for (n, pr, c, v, a), y, col_ in zip(lignes, noms, couleurs):
        fig.add_trace(go.Scatter(x=[c, v], y=[y, y], mode="lines", showlegend=False, hoverinfo="skip",
                                 line=dict(color=col_, width=4 if pr else 3)))
    for idx, (nom_point, symbole) in enumerate((("Campagne", "circle-open"), ("Ville", "circle"))):
        xs = [l[2] if idx == 0 else l[3] for l in lignes]
        fig.add_trace(go.Scatter(
            x=xs, y=noms, mode="markers+text", name=nom_point,
            marker=dict(size=[15 if l[1] else 12 for l in lignes], symbol=symbole, color=couleurs,
                        line=dict(width=2.5, color=couleurs)),
            text=[f"{x:.0f}" if l[1] else "" for x, l in zip(xs, lignes)], showlegend=False,
            textposition="bottom center", textfont=dict(color=T["encre"], size=12),
            customdata=[l[4] for l in lignes],
            hovertemplate="%{y} – " + nom_point.lower() + " : %{x:.0f} % (%{customdata})<extra></extra>"))
    design.theme_graphique(fig, MODE, 70 + 46 * len(lignes))
    fig.update_layout(title=dict(text=titre, font=dict(size=14, color=T["encre"]), x=0, y=.98),
                      legend=dict(orientation="h", y=1.0, yanchor="bottom", x=1, xanchor="right"),
                      margin=dict(l=6, r=12, t=46, b=6),
                      xaxis=dict(range=[-3, 105], ticksuffix=" %", tickvals=[0, 25, 50, 75, 100], showgrid=True,
                                 gridcolor=T["grille"]),
                      yaxis=dict(tickfont=dict(color=T["encre"], size=13)))
    return fig


def graphique_temps(code: str, scenario: str) -> tuple[go.Figure, str | None]:
    """Petit graphique en lignes depuis 2000 : pays choisi, BRICS, pays à revenu élevé."""
    fig = go.Figure()
    for groupe, couleur, nom_g in (("REVENU_ELEVE", COULEURS["REVENU_ELEVE"], "Pays à revenu élevé"),
                                   ("BRICS", COULEURS["BRICS"], "BRICS (moyenne simple)")):
        m = moyenne_temps(code, groupe, V)
        if m.empty or m["valeur"].notna().sum() == 0:
            continue
        n_txt = [f"{int(n)} pays sur {int(t)}" if pd.notna(n) else "agrégat publié par la Banque mondiale"
                 for n, t in zip(m["n_pays"], m["n_membres"])]
        fig.add_trace(go.Scatter(x=m["annee"], y=m["valeur"], mode="lines", showlegend=False,
                                 line=dict(color=couleur, width=2), customdata=n_txt,
                                 hovertemplate=f"{nom_g} : %{{y:.0f}} % (%{{x}}, %{{customdata}})<extra></extra>"))
    s = serie(d, code, pays).dropna()
    s = s[s.index >= 2000]
    note_rupture = None
    if not s.empty:
        x, y = list(s.index), list(s.values)
        rupture = D.RUPTURES.get((code, pays))
        if rupture and s.index.min() < rupture <= s.index.max():
            i = next(k for k, a in enumerate(x) if a >= rupture)
            x.insert(i, None)
            y.insert(i, None)
            fig.add_vline(x=rupture - .5, line=dict(color=T["encre2"], width=1, dash="dot"))
            fig.add_annotation(x=rupture - .5, y=1, yref="paper", text="changement de méthode", showarrow=False,
                               xanchor="left", yanchor="top", font=dict(size=11, color=T["encre2"]))
            note_rupture = (f"Changement de méthode en {rupture} : les chiffres d'avant et d'après ne se comparent "
                            "pas ; aucune évolution n'est calculée à travers cette rupture.")
        fig.add_trace(go.Scatter(x=x, y=y, mode="lines", showlegend=False, connectgaps=False,
                                 line=dict(color=COULEURS["pays"], width=3.5),
                                 hovertemplate=f"{nom(pays)} : %{{y:.0f}} % (%{{x}})<extra></extra>"))
        fig.add_trace(go.Scatter(x=[s.index[-1]], y=[s.values[-1]], mode="markers", showlegend=False,
                                 marker=dict(size=10, color=COULEURS["pays"], line=dict(color=T["fond"], width=2)),
                                 hoverinfo="skip"))
        # Étiquette sous le point, sur fond plein : elle ne chevauche plus les courbes
        a_proj = proj is not None and code in PROJETABLES and not proj[
            (proj["pays"] == pays) & (proj["indicateur"] == code)].empty
        fig.add_annotation(x=s.index[-1], y=s.values[-1], text=f"<b>{s.values[-1]:.0f} %</b>", showarrow=False,
                           yshift=-17 if a_proj else 0, xshift=0 if a_proj else 9,
                           xanchor="center" if a_proj else "left", font=dict(color=T["encre"], size=12),
                           bgcolor=T["fond"], borderpad=2)
        if proj is not None and code in PROJETABLES:
            p = proj[(proj["pays"] == pays) & (proj["indicateur"] == code)].sort_values("annee")
            if not p.empty:
                col, bas, haut = (("crise", "crise_bas", "crise_haut") if scenario == "avec" and code in AVEC_CRISE
                                  else ("central", "bas", "haut"))
                r, g, b = (int(COULEURS["pays"][i:i + 2], 16) for i in (1, 3, 5))
                fig.add_trace(go.Scatter(x=[*p["annee"], *p["annee"][::-1]], y=[*p[haut], *p[bas][::-1]],
                                         fill="toself", mode="lines", fillcolor=f"rgba({r},{g},{b},.16)",
                                         line=dict(width=0), hoverinfo="skip", showlegend=False))
                fig.add_trace(go.Scatter(x=[s.index[-1], *p["annee"]], y=[s.values[-1], *p[col]], mode="lines",
                                         line=dict(color=COULEURS["pays"], width=2.5, dash="dash"), showlegend=False,
                                         customdata=[[s.values[-1], s.values[-1]], *zip(p[bas], p[haut])],
                                         hovertemplate="%{x} : entre %{customdata[0]:.0f} et %{customdata[1]:.0f} %"
                                                       "<extra>projection</extra>"))
    design.theme_graphique(fig, MODE, 250, legende=False)
    toutes = [float(v) for tr in fig.data if tr.y is not None for v in tr.y
              if v is not None and np.isfinite(float(v))]
    # Axe à partir de 0, resserré au-dessus des valeurs (jamais au-delà de 100, sauf valeur > 100)
    haut = min(max(toutes, default=100) * 1.15 + 2, max(100.0, max(toutes, default=100) + 4))
    fig.update_layout(hovermode="closest", margin=dict(l=4, r=8, t=8, b=4),
                      yaxis=dict(ticksuffix=" %", range=[0, haut], nticks=5),
                      xaxis=dict(range=[1999.5, 2030.5], tickvals=[2000, 2010, 2020, 2030]))
    return fig, note_rupture


# ---------------------------------------------------------------------------
# 02 Comprendre : le contenu de chaque sujet
# ---------------------------------------------------------------------------
RANGS = {"emploi": [("chômage", "SL.UEM.TOTL.ZS", "bas"), ("travail sans protection", "EMP_NIFL_SEX_RT_A", "haut")],
         "energie": [("électricité à la campagne", "EG.ELC.ACCS.RU.ZS", "haut"),
                     ("cuisine au gaz ou à l'électricité à la campagne", "EG.CFT.ACCS.RU.ZS", "haut")],
         "education": [("enfants à l'école primaire", "AFD.SCOLARISES", "haut"),
                       ("fin du collège (chiffres des écoles)", "SE.SEC.CMPT.LO.ZS", "haut")]}


def ligne_rangs(cle_: str) -> None:
    texte = D.phrase_rangs([(lib, D.rang_africain(d, code, pays, sens)) for lib, code, sens in RANGS[cle_]])
    if texte:
        st.markdown(f'<p class="rangs">{html.escape(texte)}</p>', unsafe_allow_html=True)


st.markdown('<div id="detail"></div>', unsafe_allow_html=True)
with st.container(key="sec_alt_comprendre"):
    st.markdown(design.titre_section("02", "Comprendre", "Ce que les chiffres", "racontent vraiment."),
                unsafe_allow_html=True)
    st.markdown('<p class="guide">Touchez un sujet. Les courbes depuis 2000 sont en partie 03.</p>',
                unsafe_allow_html=True)
    cle = st.segmented_control("Sujet", list(SUJETS), key="sujet", label_visibility="collapsed",
                               format_func=lambda k: f"{SUJETS[k]['icone']} {SUJETS[k]['titre']}",
                               width="stretch") or "emploi"
    sujet = SUJETS[cle]
    st.markdown(f"### {sujet['accroche']}")
    if phrases[cle]:
        st.markdown(f'<p class="lien-phrase">{html.escape(phrases[cle].texte)}</p>', unsafe_allow_html=True)
    ligne_rangs(cle)
    details = []   # notes en petits caractères, réunies dans « Détails et sources »

    if cle == "emploi":
        fig = graphique_sur_100()
        if fig:
            st.markdown('<h4 class="petit-titre">Sur 100 adultes de 15 ans et plus</h4>', unsafe_allow_html=True)
            st.plotly_chart(fig, width="stretch", theme=None, config=CONFIG_GRAPHE, key="sur100")
            u_ = derniere_valeur(d, "SL.UEM.TOTL.ZS", pays)
            exemple = (f" {nom(pays)} : {fr(u_.valeur)} % de chômage = {barre_pays.chomage:.0f} adultes sur 100."
                       if barre_pays and u_ else "")
            st.markdown('<p class="lien-phrase">Pourquoi deux chiffres différents ? Le taux de chômage publié se '
                        "calcule sur les personnes qui veulent travailler ; la barre compte tous les adultes."
                        f"{exemple}</p>", unsafe_allow_html=True)
            details.append("Barre « Sur 100 adultes » : chaque personne est comptée une fois, selon son emploi principal.")
            if barre_pays and barre_pays.mode == "salaries":
                details.append(f"Pour {nom(pays)}, l'emploi sans protection n'a pas été mesuré depuis plus de "
                               f"{D.AGE_MAX_INFORMEL} ans : on montre les non-salariés à la place.")
            if any(n.endswith("*") for n in fig.data[0].y):
                details.append("* Pas de mesure récente du travail sans protection : bleu = non-salariés, vert = salariés.")
            if barre_pays and barre_pays.alerte:
                details.append(f"Attention : pour {nom(pays)}, chômage et emploi ne sont pas tout à fait cohérents "
                               f"(écart de {fr(barre_pays.ecart_coherence)} point).")
            if barre_pays:
                an = ", ".join(f"{INDICATEURS[c]['libelle'].lower()} {a}" for c, a in barre_pays.annees.items())
                details.append(f"Années utilisées pour {nom(pays)} : {an}. Valeurs estimées par l'OIT et la "
                               "Banque mondiale ; l'emploi sans protection est mesuré par enquête.")
        fig_n, r, n = graphique_nuage()
        st.markdown(f'<p class="lien-phrase">{html.escape(D.phrase_lien(r, n))}</p>', unsafe_allow_html=True)
        with st.expander("Voir les pays africains : chômage et travail sans protection", icon=":material/scatter_plot:"):
            st.plotly_chart(fig_n, width="stretch", theme=None, config=CONFIG_GRAPHE, key="nuage")
        details.append("Nuage de points : une bulle par pays (taille = population). Chômage : en % de ceux qui "
                       "travaillent ou cherchent. Sans protection : en % des travailleurs, mesuré par enquête, "
                       f"{D.AGE_MAX_INFORMEL} ans au plus. Un lien n'est pas une cause.")
        points = ["Il n'existe presque pas d'allocation chômage : peu de gens peuvent se permettre de ne pas travailler.",
                  "Une heure de travail payé dans la semaine suffit pour ne pas être compté comme chômeur "
                  "(définition de l'Organisation internationale du Travail).",
                  "Le chômage mesure surtout ceux qui peuvent se permettre d'attendre un emploi."]
        if ("SL.UEM.TOTL.ZS", pays) in D.RUPTURES:
            points.append(f"Pour {nom(pays)}, le chômage a été mesuré autrement à partir de "
                          f"{D.RUPTURES[('SL.UEM.TOTL.ZS', pays)]} (changement de méthode) : les chiffres d'avant "
                          "ne sont pas faux, mais ils ne se comparent pas à ceux d'après.")
        st.markdown(design.encadre("Pourquoi le chômage est bas ?", points), unsafe_allow_html=True)

    elif cle == "energie":
        for code_v, code_c, titre, k in (("EG.ELC.ACCS.UR.ZS", "EG.ELC.ACCS.RU.ZS", "Ont l'électricité", "h1"),
                                         ("EG.CFT.ACCS.UR.ZS", "EG.CFT.ACCS.RU.ZS",
                                          "Cuisinent au gaz ou à l'électricité", "h2")):
            fig = graphique_halteres(code_v, code_c, titre)
            if fig:
                st.plotly_chart(fig, width="stretch", theme=None, config=CONFIG_GRAPHE, key=k)
        st.caption("Point plein : en ville ; rond vide : à la campagne. Plus le trait est long, plus l'écart est grand.")
        details.append("Ville et campagne : valeurs estimées par la Banque mondiale à partir d'enquêtes. BRICS : "
                       "moyenne simple ; pays à revenu élevé : moyenne publiée par la Banque mondiale.")
        tuiles = []
        for code, quoi, court in (("EG.ELC.ACCS.ZS", "l'électricité", "Sans électricité"),
                                  ("EG.CFT.ACCS.ZS", "une cuisine au gaz ou à l'électricité",
                                   "Sans cuisine au gaz ou à l'électricité")):
            p = D.personnes_privees(d, code, pays)
            if p:
                tuiles.append((court, p, D.phrase_prives(p, quoi)))
        if tuiles:
            st.markdown('<h4 class="petit-titre">Le pourcentage monte, mais combien de personnes restent privées ?</h4>',
                        unsafe_allow_html=True)
            st.markdown('<div class="tuiles">' + "".join(design.tuile(
                court, f'{D._millions(p["millions_debut"])}<span class="fl">→</span>{D._millions(p["millions_fin"])} M',
                html.escape(ph_)) for court, p, ph_ in tuiles) + "</div>", unsafe_allow_html=True)
            details.append("Personnes privées : calcul AfriData, population × part sans accès (estimations de la "
                           "Banque mondiale).")
        st.markdown('<p class="sante">Santé : la fumée des combustibles polluants de cuisine (bois, charbon, pétrole lampant) cause environ '
                    "2,9 millions de décès par an dans le monde, dont plus de 300 000 enfants de moins de 5 ans "
                    "(Organisation mondiale de la santé, estimation 2021).</p>", unsafe_allow_html=True)

    else:
        ent = D.entonnoir(d, pays)
        if ent:
            st.markdown('<h4 class="petit-titre">L\'entonnoir : une génération plus ancienne</h4>',
                        unsafe_allow_html=True)
            st.markdown(design.entonnoir_html(ent["niveaux"], ent["annee"]), unsafe_allow_html=True)
            st.markdown(f'<p class="lien-phrase">{html.escape(D.phrase_entonnoir(d, pays))}</p>',
                        unsafe_allow_html=True)
            details.append("Entonnoir : les âges d'entrée et la durée de chaque niveau varient selon les pays ; les "
                           "années sont un ordre de grandeur (cas courant : entrée à 6 ans, 6 ans de primaire, 4 de "
                           "collège, 3 de lycée). Taux d'achèvement selon la définition de l'Unesco (jeunes ayant 3 à "
                           "5 ans de plus que l'âge de la dernière classe).")
        else:
            st.info("Pas d'enquête auprès des ménages après 2012 pour ce pays : l'entonnoir n'est pas affiché, "
                    "pour ne pas présenter une situation trop ancienne comme actuelle.")
        prim, coll = (D.chiffre_ecole(d, c, pays) for c in ("SE.PRM.CMPT.ZS", "SE.SEC.CMPT.LO.ZS"))
        lire = D.savent_lire(d, pays)
        t_ = []
        for titre, c in (("Fin du primaire", prim), ("Fin du collège", coll)):
            if c:
                t_.append(design.tuile(f"{titre} (chiffres des écoles)", f"{c['valeur']:.0f}<small> sur 100</small>",
                                       f"{c['annee']}. Compte les élèves en retard"
                                       + (f" (chiffre brut : {c['brut']:.0f}, plafonné à 100)." if c["depasse_100"] else "."),
                                       "legere"))
        if lire:
            t_.append(design.tuile("Savent lire à 10 ans", f"{lire['valeur']:.0f}<small> sur 100</small>",
                                   f"Mesuré en {lire['annee']}. Lire et comprendre un court texte."))
            details.append("Savent lire à 10 ans : lire et comprendre un court texte dans la langue d'enseignement "
                           "(évaluations de type PASEC) ; les enfants non scolarisés sont comptés comme ne sachant pas lire.")
        st.markdown('<h4 class="petit-titre">À côté : les chiffres des écoles, plus récents</h4>'
                    '<div class="tuiles">' + "".join(t_) + "</div>", unsafe_allow_html=True)
        details.append("Fin du lycée : chiffre des écoles non publié. L'enquête dit combien de jeunes ont réellement "
                       "fini ; les chiffres des écoles montrent la tendance récente. Les deux ne se soustraient pas.")

    with st.expander("Détails et sources", icon=":material/info:"):
        for n_ in details:
            st.markdown(f"- {n_}")

    phrase = phrases[cle]
    if phrase:
        sources = {"emploi": "Banque mondiale et Organisation internationale du Travail",
                   "energie": "Banque mondiale", "education": "Banque mondiale et Unesco"}[cle]
        # Toujours avec le nom du pays, même quand on prend la version courte
        texte_cite = (phrase.texte if len(phrase.texte) < 200
                      else f"{nom(pays)} : {phrase.choc[:1].lower()}{phrase.choc[1:]}")
        with st.container(key=f"citer_{cle}"):
            st.markdown('<p class="titre-citer">Phrase à citer</p>', unsafe_allow_html=True)
            st.code(f"{texte_cite}\nSources : {sources}, via AfriData.", language=None, wrap_lines=True)
            st.markdown('<p class="aide-citer">Touchez le bouton « Copier la phrase », puis collez-la dans '
                        "un message (WhatsApp, SMS…).</p>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# 03 Comparer dans le temps
# ---------------------------------------------------------------------------
st.markdown('<div id="evolution"></div>', unsafe_allow_html=True)
with st.container(key="sec_plain_comparer"):
    st.markdown(design.titre_section("03", "Comparer", f"{nom(pays)} et les autres,",
                                     "depuis 2000."), unsafe_allow_html=True)
    codes_temps = sujet["temps"]
    if set(codes_temps) & AVEC_CRISE:
        scenario = st.segmented_control(
            "Scénario", ["sans", "avec"], default="sans", key=f"scen_{cle}",
            format_func=lambda s: "Projection sans crise" if s == "sans" else "Si une crise arrive",
            label_visibility="collapsed",
            help="Montre ce qui se passerait si une crise comme celles du passé arrivait l'an prochain.") or "sans"
    else:
        scenario = "sans"
    ligne_rangs(cle)
    st.markdown(design.legende([(COULEURS["pays"], nom(pays), "plein"),
                                (COULEURS["BRICS"], "BRICS (grands pays émergents : Brésil, Russie, Inde, Chine…)",
                                 "plein"),
                                (COULEURS["REVENU_ELEVE"], "Pays à revenu élevé", "plein")]), unsafe_allow_html=True)
    if scenario == "avec":
        st.markdown('<div class="avis-crise"><b>Scénario « si une crise arrive »</b> : on suppose une crise '
                    "l'an prochain, avec l'effet moyen des crises passées en Afrique. C'est un ordre de grandeur, "
                    "pas une prévision. Seules les séries où cet effet a été mesuré changent.</div>",
                    unsafe_allow_html=True)
    colonnes = st.columns(len(codes_temps))
    ruptures = []
    for col, code in zip(colonnes, codes_temps):
        with col:
            st.markdown(f'<h4 class="petit-titre">{NOMS_COURTS[code]}</h4>', unsafe_allow_html=True)
            fig, note = graphique_temps(code, scenario)
            st.plotly_chart(fig, width="stretch", theme=None, config=CONFIG_GRAPHE, key=f"t_{code}")
            var = D.variation_sans_rupture(d, code, pays)
            if var:
                sens = "en hausse" if var[0] > 1 else "en baisse" if var[0] < -1 else "presque stable"
                pts = f"{var[0]:+.0f} points" if abs(var[0]) >= .5 else "moins d'un point"
                st.caption(f"{nom(pays)} : {sens} de {var[1]} à {var[2]} ({pts})."
                           + (" Tirets : projection, pas une certitude." if code in PROJETABLES else
                              " Pas de projection pour cette série."))
            if note:
                ruptures.append(note)
    st.markdown('<p class="avertissement">Trait épais : le pays choisi. Tirets : <b>projection, pas une '
                "certitude</b>.</p>", unsafe_allow_html=True)
    with st.expander("Détails et sources", icon=":material/info:"):
        for n_ in ruptures:
            st.markdown(f"- {n_}")
        st.markdown(
            "- BRICS : composition de 2024 (10 membres) appliquée à toutes les années, même avant leur adhésion ; "
            "moyenne simple (chaque pays compte autant).\n"
            "- Pays à revenu élevé : moyenne publiée par la Banque mondiale, pondérée par la population.\n"
            "- Zone claire autour des tirets : 8 chances sur 10 que la réalité soit dedans.\n"
            f"- Une année est masquée quand moins de {D.COUVERTURE_MIN * 100:.0f} % des pays d'un groupe ont un "
            "chiffre ; touchez une courbe pour voir combien de pays sont comptés.\n"
            "- Les chiffres des écoles peuvent dépasser 100 % (élèves en retard comptés).\n"
            f"- Rang africain : dernière valeur de moins de {D.AGE_MAX_RANG} ans de chaque pays africain ; seuls les "
            "pays qui ont un chiffre sont classés.")

    with st.expander("Citer ou télécharger ces chiffres", icon=":material/download:"):
        codes_export = {"emploi": ["SL.TLF.CACT.ZS", "SL.EMP.TOTL.SP.ZS", "SL.UEM.TOTL.ZS", "EMP_NIFL_SEX_RT_A",
                                   "SL.EMP.WORK.ZS", "SL.EMP.VULN.ZS"],
                        "energie": ["EG.ELC.ACCS.ZS", "EG.ELC.ACCS.UR.ZS", "EG.ELC.ACCS.RU.ZS", "EG.CFT.ACCS.ZS",
                                    "EG.CFT.ACCS.UR.ZS", "EG.CFT.ACCS.RU.ZS", "SP.POP.TOTL"],
                        "education": ["AFD.SCOLARISES", "UIS.CR.1", "UIS.CR.2", "UIS.CR.3", "SE.PRM.CMPT.ZS",
                                      "SE.SEC.CMPT.LO.ZS", "SE.LPV.PRIM"]}[cle]
        for code in codes_export[:3]:
            v = derniere_valeur(d, code, pays)
            if v:
                st.code(f"Selon {SOURCES[v.source]} ({v.annee}), {INDICATEURS[code]['libelle'].lower()} : "
                        f"{v.valeur:.1f} % en {nom(pays)} ({v.nature}). Via AfriData, consulté le "
                        f"{date_fr(date_collecte())}.", language=None, wrap_lines=True)
        export = d[(d["pays"] == pays) & d["indicateur"].isin(codes_export)]
        st.download_button("Télécharger les données (CSV)", export.to_csv(index=False).encode("utf-8"),
                           file_name=f"afridata_{pays}_{cle}.csv", mime="text/csv", key=f"dl_{cle}",
                           icon=":material/table_view:")
        st.caption("Pour partager un graphique en image (WhatsApp…), touchez-le puis l'icône appareil photo.")

if st.session_state.pop("_defiler", False):
    # Après « en détail » dans une carte : on descend jusqu'au détail (script local, pas externe).
    st.html("<script>setTimeout(function(){var e=document.getElementById('detail');if(e){e.scrollIntoView("
            "{behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'});}},250);"
            "</script>", unsafe_allow_javascript=True)

# ---------------------------------------------------------------------------
# 04 Questions du public  /  05 Méthode
# ---------------------------------------------------------------------------
FAQ = [
    ("Emploi informel, ça veut dire illégal ?", "Non : c'est un travail sans cotisation retraite, sans congés payés ni assurance maladie. La plupart des commerçants, agriculteurs et artisans sont dans ce cas."),
    ("Informel veut dire pauvre ?", "Pas forcément : on peut bien gagner sa vie dans l'informel. Mais on n'est pas protégé en cas de maladie, d'accident ou de vieillesse."),
    ("Pourquoi certains chiffres dépassent 100 % ?", "Les élèves en retard ou redoublants sont comptés en plus des enfants qui ont l'âge normal. Ce n'est donc pas un vrai pourcentage d'enfants."),
    ("Une projection, c'est une prévision ?", "Non : c'est la tendance passée prolongée, avec une fourchette. Environ une fois sur cinq, la réalité en sort."),
    ("Pourquoi des chiffres anciens ?", "Certaines mesures viennent d'enquêtes réalisées tous les 5 à 10 ans. Nous affichons toujours l'année, plutôt que d'inventer un chiffre récent."),
    ("Pourquoi comparer aux BRICS et aux pays à revenu élevé ?", "Les BRICS sont de grands pays émergents : ils montrent où peut mener un développement rapide. Les pays à revenu élevé montrent l'horizon. La moyenne des BRICS donne le même poids à chaque pays ; celle des pays à revenu élevé est publiée par la Banque mondiale et pèse selon la population."),
    ("D'où viennent les chiffres ?", "De la Banque mondiale et de l'Organisation internationale du Travail. Touchez un chiffre pour voir sa source et son année."),
]

with st.container(key="sec_alt_questions"):
    st.markdown(design.titre_section("04", "Questions du public", "Vous nous avez demandé.", "Nos réponses."),
                unsafe_allow_html=True)
    for q, rep in FAQ:
        with st.expander(q):
            st.markdown(rep)

with st.container(key="sec_plain_methode"):
    st.markdown(design.titre_section("05", "Méthode", "Comment c'est calculé.", "Et d'où ça vient."),
                unsafe_allow_html=True)
    with st.expander("Lire la méthode en détail", icon=":material/search:"):
        sens_txt = " ; ".join(f"{age} ans : {r:+.2f} ({n} pays)".replace(".", ",") for age, r, n in sensibilite(V))
        st.markdown(
            "- **Sur 100 adultes** : ne cherchent pas de travail = 100 − part des adultes qui travaillent ou "
            "cherchent ; au chômage = cette part − part des adultes qui travaillent ; sans protection = adultes "
            "qui travaillent × part d'emploi informel. Contrôle : l'écart avec le taux de chômage publié est "
            f"signalé au-delà de {fr(D.TOLERANCE_COHERENCE)} point.\n"
            f"- **Emploi informel** utilisé seulement s'il a {D.AGE_MAX_INFORMEL} ans ou moins ; sinon, on "
            "montre les salariés et non-salariés.\n"
            f"- **Lien chômage / sans protection** : corrélation de rang entre pays africains, toujours affichée. "
            f"Lien fort si sa valeur atteint {fr(D.SEUIL_LIEN_FORT)} (en plus ou en moins), faible à partir de "
            f"{fr(D.SEUIL_LIEN_FAIBLE)}, sinon pas de lien net. Test de sensibilité selon l'âge maximal de la "
            f"mesure de l'informel : {sens_txt}.\n"
            f"- **Moyennes dans le temps** : chaque série est complétée seulement entre deux mesures connues ; une "
            f"année est masquée si moins de {D.COUVERTURE_MIN * 100:.0f} % des pays du groupe ont une valeur. Pays à "
            "revenu élevé : moyenne pondérée publiée par la Banque mondiale.\n"
            f"- **Entonnoir** : même enquête et même année pour les trois niveaux ; pas affiché si l'enquête date "
            f"de {D.DERNIERE_ANNEE_ENQUETE_REFUSEE} ou avant. Chiffres des écoles plafonnés à 100.\n"
            f"- **« Mais »** n'apparaît que si l'écart entre les deux chiffres atteint {D.SEUIL_CONTRADICTION} "
            f"points. Pour les personnes privées d'accès, « mais » si leur nombre reste au moins à "
            f"{D.PART_EXCLUS_STABLE * 100:.0f} % de celui de 2000.\n"
            "- **Ruptures de série** (ex. chômage ivoirien en 2013) : aucune évolution calculée à travers.\n"
            "- **Projections** seulement pour le chômage, le travail à son compte, l'électricité, la cuisine "
            "propre, la scolarisation et la fin du primaire : trois méthodes testées sur 2010-2019, on garde la "
            "plus juste. Pas de projection pour les séries rares (enquêtes) ou déjà modélisées.")
    st.markdown(f'<div class="pied">Sources : {SOURCES["wb"]} ; {SOURCES["ilo"]} ; Organisation mondiale de la '
                f"santé (fumée de cuisine). Données collectées le {date_fr(date_collecte())}. AfriData n'est ni "
                "affilié ni soutenu par la Banque mondiale, l'OIT ou l'OMS. Code ouvert, licence MIT.</div>",
                unsafe_allow_html=True)
