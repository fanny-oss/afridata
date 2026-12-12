"""Indicateurs dérivés du contenu v2 (docs/specification-contenu.md).

Logique pure, sans Streamlit, testée dans tests/test_indicateurs_derives.py :
- barre « Sur 100 adultes » (emploi) avec contrôle de cohérence et repli « salariés » ;
- lien entre chômage et emploi sans protection (corrélation de rang, toujours avec sa force) ;
- personnes privées d'électricité ou de cuisine propre, en millions ;
- entonnoir scolaire d'enquête (daté ; refusé si l'enquête date de 2012 ou avant),
  chiffres des écoles plafonnés à 100, « savent lire à 10 ans » ;
- moyennes de groupe dans le temps (interpolation intérieure, couverture minimale) ;
- registre des ruptures de série ;
- phrases en langage courant (« mais » seulement si l'écart est réel).

Tous les seuils sont des constantes publiées dans « Comment c'est calculé ».
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date

import numpy as np
import pandas as pd

from src.collecte import serie
from src.config import BRICS, CODE_REVENU_ELEVE, PAYS_AFRICAINS

# --- Seuils publiés ---------------------------------------------------------
AGE_MAX_INFORMEL = 8          # emploi informel utilisé seulement s'il a 8 ans ou moins
TOLERANCE_COHERENCE = 0.5     # écart toléré (points) entre a − e et a × chômage / 100
COUVERTURE_MIN = 0.70         # année masquée si moins de 70 % des pays du groupe ont une valeur
DERNIERE_ANNEE_ENQUETE_REFUSEE = 2012   # entonnoir non affiché si l'enquête date de 2012 ou avant
SEUIL_LIEN_FORT = 0.4         # |corrélation de rang| ≥ 0,4 : lien fort
SEUIL_LIEN_FAIBLE = 0.2       # 0,2 ≤ |r| < 0,4 : lien faible ; en dessous : pas de lien net
SEUIL_CONTRADICTION = 20      # écart (points) pour écrire « mais »
PART_EXCLUS_STABLE = 0.75     # « mais » si les privés d'accès restent ≥ 75 % du nombre de 2000
ANNEE_REFERENCE_PRIVES = 2000

# Ruptures de série connues (changement de méthode) : (indicateur, pays) -> première année
# de la nouvelle méthode. Aucune variation n'est calculée à travers une rupture.
RUPTURES = {("SL.UEM.TOTL.ZS", "CIV"): 2013}

A, E, U = "SL.TLF.CACT.ZS", "SL.EMP.TOTL.SP.ZS", "SL.UEM.TOTL.ZS"
INF, SAL, VULN = "EMP_NIFL_SEX_RT_A", "SL.EMP.WORK.ZS", "SL.EMP.VULN.ZS"
POP = "SP.POP.TOTL"


def _derniere(donnees: pd.DataFrame, code: str, pays: str) -> tuple[float, int] | None:
    s = serie(donnees, code, pays).dropna()
    return (float(s.iloc[-1]), int(s.index[-1])) if not s.empty else None


def _annee_courante() -> int:
    return date.today().year


# ---------------------------------------------------------------------------
# Emploi : « Sur 100 adultes »
# ---------------------------------------------------------------------------
@dataclass
class Sur100:
    """Répartition de 100 adultes (15 ans et plus). `mode` = "informel" ou "salaries"."""
    pays: str
    mode: str
    segments: dict[str, float]            # cle -> part (somme = 100)
    annees: dict[str, int]                # indicateur -> année utilisée
    ecart_coherence: float                # |(a − e) − a × u / 100|
    alerte: bool = field(init=False)

    def __post_init__(self):
        self.alerte = self.ecart_coherence > TOLERANCE_COHERENCE

    @property
    def chomage(self) -> float:
        return self.segments["chomage"]

    @property
    def sans_protection(self) -> float:
        return self.segments["sans_protection"]


LIBELLES_SEGMENTS = {
    "informel": {"chomage": "Au chômage", "sans_protection": "Travail sans protection",
                 "avec_protection": "Travail avec protection", "inactifs": "Ne cherchent pas de travail"},
    "salaries": {"chomage": "Au chômage", "sans_protection": "Non salariés (souvent sans protection)",
                 "avec_protection": "Salariés", "inactifs": "Ne cherchent pas de travail"},
}


def sur_100_adultes(donnees: pd.DataFrame, pays: str, annee_ref: int | None = None) -> Sur100 | None:
    """hors activité = 100 − a ; chômage = a − e ; informel = e × inf / 100 ; formel = e − informel.
    L'informel n'est utilisé que s'il a AGE_MAX_INFORMEL ans ou moins ; sinon repli sur les salariés."""
    a, e, u = (_derniere(donnees, c, pays) for c in (A, E, U))
    if a is None or e is None:
        return None
    annee_ref = annee_ref or _annee_courante()
    va, ve = a[0], e[0]
    annees = {A: a[1], E: e[1]}
    inf = _derniere(donnees, INF, pays)
    if inf is not None and annee_ref - inf[1] <= AGE_MAX_INFORMEL:
        sans = ve * inf[0] / 100
        mode = "informel"
        annees[INF] = inf[1]
    else:
        sal = _derniere(donnees, SAL, pays)
        if sal is None:
            return None
        sans = ve - ve * sal[0] / 100
        mode = "salaries"
        annees[SAL] = sal[1]
    chomage = max(va - ve, 0.0)
    ecart_c = abs((va - ve) - va * u[0] / 100) if u is not None else 0.0
    if u is not None:
        annees[U] = u[1]
    return Sur100(pays, mode, {"chomage": chomage, "sans_protection": sans, "avec_protection": ve - sans,
                               "inactifs": 100 - va}, annees, ecart_c)


def sur_100_moyenne(donnees: pd.DataFrame, membres: list[str], nom: str = "AFRIQUE") -> tuple[Sur100, int] | None:
    """Moyenne simple (« pays typique ») des répartitions des pays en mode « informel »."""
    barres = [b for p in membres if (b := sur_100_adultes(donnees, p)) is not None and b.mode == "informel"]
    if not barres:
        return None
    segs = {k: float(np.mean([b.segments[k] for b in barres])) for k in barres[0].segments}
    return Sur100(nom, "informel", segs, {}, 0.0), len(barres)


# ---------------------------------------------------------------------------
# Lien chômage / emploi sans protection entre pays africains
# ---------------------------------------------------------------------------
def nuage_chomage_informel(donnees: pd.DataFrame, age_max: int = AGE_MAX_INFORMEL,
                           annee_ref: int | None = None) -> pd.DataFrame:
    """Une ligne par pays africain : chômage (dernier), informel (≤ age_max ans), population."""
    annee_ref = annee_ref or _annee_courante()
    lignes = []
    for p in PAYS_AFRICAINS:
        u, inf, pop = _derniere(donnees, U, p), _derniere(donnees, INF, p), _derniere(donnees, POP, p)
        if u is None or inf is None or annee_ref - inf[1] > age_max:
            continue
        lignes.append({"pays": p, "chomage": u[0], "informel": inf[0], "annee_informel": inf[1],
                       "population": pop[0] if pop else float("nan")})
    return pd.DataFrame(lignes, columns=["pays", "chomage", "informel", "annee_informel", "population"])


def correlation_rang(x: pd.Series, y: pd.Series) -> float:
    """Corrélation de rang de Spearman (rangs moyens en cas d'égalité)."""
    if len(x) < 3:
        return float("nan")
    return float(np.corrcoef(x.rank(), y.rank())[0, 1])


def force_lien(r: float) -> str:
    if math.isnan(r) or abs(r) < SEUIL_LIEN_FAIBLE:
        return "pas de lien net"
    return "lien fort" if abs(r) >= SEUIL_LIEN_FORT else "lien faible"


def phrase_lien(r: float, n: int) -> str:
    """Toujours affichée, avec la force du lien (pas de sélection selon le résultat)."""
    force = force_lien(r)
    chiffre = f"corrélation de rang {r:+.2f}".replace(".", ",") if not math.isnan(r) else "calcul impossible"
    if force == "pas de lien net":
        texte = "Pas de lien net : d'un pays africain à l'autre, le chômage ne dit pas grand-chose du travail sans protection"
    elif r < 0:
        texte = (f"{force.capitalize()} : les pays où le chômage est le plus bas sont "
                 f"{'ceux' if force == 'lien fort' else 'un peu plus souvent ceux'} où le travail est le plus souvent sans protection")
    else:
        texte = (f"{force.capitalize()}, dans l'autre sens : les pays où le chômage est le plus haut ont "
                 "aussi plus de travail sans protection")
    return f"{texte} ({chiffre}, {n} pays)."


# ---------------------------------------------------------------------------
# Énergie : personnes privées d'accès
# ---------------------------------------------------------------------------
def personnes_privees(donnees: pd.DataFrame, code_acces: str, pays: str,
                      debut: int = ANNEE_REFERENCE_PRIVES) -> dict | None:
    """Population × (100 − accès) / 100, en millions, en `debut` (ou la 1re année après) et
    la dernière année où accès et population existent tous les deux."""
    acces = serie(donnees, code_acces, pays).dropna()
    pop = serie(donnees, POP, pays).dropna()
    communs = sorted(set(acces.index) & set(pop.index))
    if not communs:
        return None
    a0 = next((y for y in communs if y >= debut), None)
    a1 = communs[-1]
    if a0 is None or a0 == a1:
        return None

    def calc(y):
        return pop[y] * (100 - min(acces[y], 100)) / 100 / 1e6

    return {"annee_debut": int(a0), "acces_debut": float(acces[a0]), "millions_debut": float(calc(a0)),
            "annee_fin": int(a1), "acces_fin": float(acces[a1]), "millions_fin": float(calc(a1))}


def _millions(x: float) -> str:
    if x >= 10:
        return f"{x:.0f}"
    if x >= 1:
        return f"{x:.1f}".replace(".", ",")
    return f"{x:.2f}".replace(".", ",")


def phrase_prives(p: dict, quoi: str = "l'électricité") -> str:
    stable = p["millions_fin"] >= PART_EXCLUS_STABLE * p["millions_debut"]
    debut = (f"L'accès à {quoi} est passé de {p['acces_debut']:.0f} % à {p['acces_fin']:.0f} % "
             f"({p['annee_debut']}-{p['annee_fin']})")
    if stable:
        return (f"{debut}, mais {_millions(p['millions_fin'])} millions de personnes en sont encore privées "
                f"(contre {_millions(p['millions_debut'])} millions en {p['annee_debut']}).")
    return (f"{debut}, et le nombre de personnes privées est passé de {_millions(p['millions_debut'])} "
            f"à {_millions(p['millions_fin'])} millions.")


# ---------------------------------------------------------------------------
# École : entonnoir d'enquête, chiffres des écoles, lecture
# ---------------------------------------------------------------------------
NIVEAUX = [("UIS.CR.1", "le primaire"), ("UIS.CR.2", "le collège"), ("UIS.CR.3", "le lycée")]


def entonnoir(donnees: pd.DataFrame, pays: str) -> dict | None:
    """Dernière enquête où les trois niveaux sont mesurés la même année (même génération).
    None si aucune enquête, ou si la dernière date de 2012 ou avant."""
    series = [serie(donnees, c, pays).dropna() for c, _ in NIVEAUX]
    communs = sorted(set(series[0].index) & set(series[1].index) & set(series[2].index))
    if not communs:
        return None
    annee = communs[-1]
    if annee <= DERNIERE_ANNEE_ENQUETE_REFUSEE:
        return None
    return {"annee": int(annee), "niveaux": [(nom, float(s[annee])) for (_, nom), s in zip(NIVEAUX, series)]}


def chiffre_ecole(donnees: pd.DataFrame, code: str, pays: str) -> dict | None:
    """Chiffre des écoles (dernière année), plafonné à 100, avec l'indication du dépassement."""
    v = _derniere(donnees, code, pays)
    if v is None:
        return None
    return {"valeur": min(v[0], 100.0), "brut": v[0], "depasse_100": v[0] > 100, "annee": v[1]}


def savent_lire(donnees: pd.DataFrame, pays: str) -> dict | None:
    v = _derniere(donnees, "SE.LPV.PRIM", pays)
    return {"valeur": 100 - v[0], "annee": v[1]} if v else None


# ---------------------------------------------------------------------------
# Moyennes de groupe dans le temps
# ---------------------------------------------------------------------------
def interpoler_interieur(s: pd.Series) -> pd.Series:
    """Interpolation linéaire seulement entre la première et la dernière valeur connue."""
    s = s.dropna().sort_index()
    if s.empty:
        return s
    annees = range(int(s.index.min()), int(s.index.max()) + 1)
    return s.reindex(annees).interpolate(method="index", limit_area="inside")


def moyenne_groupe_temps(donnees: pd.DataFrame, code: str, groupe: str, ponderee: bool = False,
                         couverture_min: float = COUVERTURE_MIN, depuis: int = 2000) -> pd.DataFrame:
    """Série annuelle d'un groupe : annee | valeur | n_pays | n_membres.

    AFRIQUE : moyenne simple (« pays africain typique ») ou pondérée par la population
    (« habitant typique ») ; BRICS : moyenne simple ; REVENU_ELEVE : agrégat publié.
    Une année est masquée (NaN) si moins de `couverture_min` des pays ont une valeur.
    """
    colonnes = ["annee", "valeur", "n_pays", "n_membres"]
    if groupe == "REVENU_ELEVE":
        s = serie(donnees, code, CODE_REVENU_ELEVE).dropna()
        s = s[s.index >= depuis]
        return pd.DataFrame({"annee": s.index.astype(int), "valeur": s.values, "n_pays": np.nan,
                             "n_membres": np.nan}, columns=colonnes)
    membres = list(PAYS_AFRICAINS) if groupe == "AFRIQUE" else list(BRICS)
    sel = donnees[(donnees["indicateur"] == code) & donnees["pays"].isin(membres)]
    if sel.empty:
        return pd.DataFrame(columns=colonnes)
    valeurs = {p: interpoler_interieur(g.set_index("annee")["valeur"]) for p, g in sel.groupby("pays")}
    tableau = pd.DataFrame(valeurs)
    tableau = tableau[tableau.index >= depuis]
    if ponderee:
        pop = donnees[(donnees["indicateur"] == POP) & donnees["pays"].isin(membres)]
        poids = pop.pivot_table(index="annee", columns="pays", values="valeur").reindex(
            index=tableau.index, columns=tableau.columns)
        masque = tableau.notna() & poids.notna()
        valeur = (tableau.where(masque) * poids.where(masque)).sum(axis=1) / poids.where(masque).sum(axis=1)
        n = masque.sum(axis=1)
    else:
        valeur = tableau.mean(axis=1)
        n = tableau.notna().sum(axis=1)
    n_membres = len(set(membres))
    valeur[n < couverture_min * n_membres] = np.nan
    return pd.DataFrame({"annee": tableau.index.astype(int), "valeur": valeur.values, "n_pays": n.values,
                         "n_membres": n_membres}, columns=colonnes)


def variation_sans_rupture(donnees: pd.DataFrame, code: str, pays: str, ans: int = 10) -> tuple[float, int, int] | None:
    """Variation sur environ `ans` années, sans traverser une rupture de série."""
    s = serie(donnees, code, pays).dropna()
    if (code, pays) in RUPTURES:
        s = s[s.index >= RUPTURES[(code, pays)]]
    if len(s) < 2:
        return None
    fin = int(s.index[-1])
    debut = int(min(s.index, key=lambda a: abs(a - (fin - ans))))
    if debut == fin:
        return None
    return float(s[fin] - s[debut]), debut, fin


# ---------------------------------------------------------------------------
# Phrases : texte complet (citable), phrase-choc et contexte pour l'en-tête
# ---------------------------------------------------------------------------
@dataclass
class Phrase:
    texte: str          # « Pays : … (données …) »
    choc: str           # ce que ça cache, en grand
    contexte: str       # le chiffre qu'on cite souvent
    ecart: float        # points d'écart qui justifient « mais »

    @property
    def contradiction(self) -> bool:
        return self.ecart >= SEUIL_CONTRADICTION


def _n(x: float) -> str:
    return "moins de 1" if x < 0.5 else f"{x:.0f}"


def _annees(*annees: int) -> str:
    a = sorted(set(annees))
    return f"données {a[0]}" if len(a) == 1 else f"données {a[0]} et {a[-1]}"


def phrase_emploi(donnees: pd.DataFrame, pays: str) -> Phrase | None:
    b = sur_100_adultes(donnees, pays)
    if b is None:
        return None
    nom = PAYS_AFRICAINS.get(pays, pays)
    x, y = b.chomage, b.sans_protection
    verbe_x = "est" if round(x) <= 1 else "sont"
    ecart = y - x
    lien = "mais" if ecart >= SEUIL_CONTRADICTION else "et"
    if b.mode == "informel":
        fin = f"{_n(y)} travaillent sans protection sociale"
    else:
        fin = f"{_n(y)} travaillent à leur compte ou aident leur famille, souvent sans protection"
    texte = (f"{nom} : sur 100 adultes, {_n(x)} {verbe_x} au chômage, {lien} {fin} "
             f"({_annees(*b.annees.values())}).")
    u = _derniere(donnees, U, pays)
    contexte = (f"Le chiffre qu'on cite souvent : {u[0]:.0f} % de chômage ({u[1]})." if u
                else f"Sur 100 adultes, {_n(x)} {verbe_x} au chômage.")
    return Phrase(texte, f"Sur 100 adultes, {fin}.", contexte, ecart)


POLLUANTS = "des combustibles polluants (bois, charbon…)"


def phrase_energie(donnees: pd.DataFrame, pays: str) -> Phrase | None:
    """Compare des populations identiques : la campagne avec la campagne (puis la ville avec la ville)."""
    codes = ["EG.ELC.ACCS.RU.ZS", "EG.CFT.ACCS.RU.ZS", "EG.ELC.ACCS.UR.ZS", "EG.CFT.ACCS.UR.ZS"]
    v = [_derniere(donnees, c, pays) for c in codes]
    if any(x is None for x in v[:2]):
        return None
    elec_r, cft_r = v[0][0], v[1][0]
    nom = PAYS_AFRICAINS.get(pays, pays)
    # Même sens partout : deux parts d'accès (électricité, cuisine au gaz ou à l'électricité)
    ecart = elec_r - cft_r          # au moins cette part a l'électricité mais cuisine encore avec des polluants
    lien = "mais" if ecart >= SEUIL_CONTRADICTION else "et"
    seulement = "seulement " if lien == "mais" else ""
    texte = (f"{nom} : à la campagne, {elec_r:.0f} % des habitants ont l'électricité, {lien} {seulement}"
             f"{cft_r:.0f} % cuisinent au gaz ou à l'électricité, les autres avec {POLLUANTS}")
    annees = [v[0][1], v[1][1]]
    if v[2] and v[3]:
        texte += f" ; en ville, {v[2][0]:.0f} % et {v[3][0]:.0f} %"
        annees += [v[2][1], v[3][1]]
    texte += f" ({_annees(*annees)})."
    elec = _derniere(donnees, "EG.ELC.ACCS.ZS", pays)
    contexte = (f"Le chiffre qu'on cite souvent : {elec[0]:.0f} % des habitants ont l'électricité ; "
                f"à la campagne, {elec_r:.0f} %." if elec else f"À la campagne, {elec_r:.0f} % ont l'électricité.")
    choc = (f"À la campagne, {seulement}{_n(cft_r)} habitants sur 100 cuisinent au gaz ou à l'électricité "
            f"({v[1][1]}).")
    return Phrase(texte, choc[:1].upper() + choc[1:], contexte, ecart)


def phrase_ecole(donnees: pd.DataFrame, pays: str) -> Phrase | None:
    """Scolarisation actuelle contre lecture à 10 ans : deux mesures de la même période récente.
    (L'entonnoir d'enquête, qui porte sur une génération plus ancienne, reste dans le détail.)"""
    scol = _derniere(donnees, "AFD.SCOLARISES", pays)
    lire = savent_lire(donnees, pays)
    nom = PAYS_AFRICAINS.get(pays, pays)
    if lire is not None:
        cache, annee_c = lire["valeur"], lire["annee"]
        resultat = f"{_n(cache)} sur 100 savent lire à 10 ans"
        choc = f"Sur 100 enfants de 10 ans, {_n(cache)} savent lire un texte simple ({annee_c})."
    else:
        col = chiffre_ecole(donnees, "SE.SEC.CMPT.LO.ZS", pays)
        if col is None:
            return None
        cache, annee_c = col["valeur"], col["annee"]
        resultat = (f"{_n(cache)} élèves sur 100 arrivent en fin de collège "
                    "(chiffres des écoles, élèves en retard compris)")
        choc = f"{_n(cache)} élèves sur 100 arrivent en fin de collège ({annee_c})."
    if scol is None:
        return Phrase(f"{nom} : {resultat} ({_annees(annee_c)}).", choc, "", 0.0)
    ecart = min(scol[0], 100) - cache
    lien = "mais" if ecart >= SEUIL_CONTRADICTION else "et"
    debut = f"{_n(scol[0])} enfants sur 100 vont à l'école primaire"
    texte = f"{nom} : {debut}, {lien} {resultat} ({_annees(scol[1], annee_c)})."
    return Phrase(texte, choc, f"Le chiffre qu'on cite souvent : {debut} ({scol[1]}).", ecart)


# Définition UIS / Unesco (ODD 4.1.2) : taux d'achèvement mesuré chez les jeunes qui ont 3 à 5 ans
# de plus que l'âge prévu pour la dernière classe du niveau.
ECART_AGE_ENQUETE = (3, 5)
AGE_ENTREE_PRIMAIRE = 6
AGE_DERNIERE_CLASSE = {"le primaire": 11, "le collège": 15, "le lycée": 18}   # cas courant (6 + 6 + 4 + 3 ans)


def generation_enquetee(annee_enquete: int) -> dict:
    """Années approximatives de scolarité des jeunes enquêtés (cas courant ; varie selon les pays)."""
    fin = (annee_enquete - ECART_AGE_ENQUETE[1], annee_enquete - ECART_AGE_ENQUETE[0])
    entree_min = annee_enquete - (AGE_DERNIERE_CLASSE["le lycée"] + ECART_AGE_ENQUETE[1] - AGE_ENTREE_PRIMAIRE)
    entree_max = annee_enquete - (AGE_DERNIERE_CLASSE["le primaire"] + ECART_AGE_ENQUETE[0] - AGE_ENTREE_PRIMAIRE)
    return {"fin": fin, "entree": (entree_min, entree_max)}


def scolarisation_epoque(donnees: pd.DataFrame, pays: str, debut: int, fin: int) -> dict | None:
    """Scolarisation moyenne en primaire sur une période (séries complétées entre deux mesures)."""
    s = interpoler_interieur(serie(donnees, "AFD.SCOLARISES", pays))
    s = s[(s.index >= debut) & (s.index <= fin)].dropna()
    return {"valeur": float(s.mean()), "n_annees": len(s)} if len(s) >= 3 else None


def phrase_entonnoir(donnees: pd.DataFrame, pays: str) -> str | None:
    ent = entonnoir(donnees, pays)
    if ent is None:
        return None
    p, c, l = (v for _, v in ent["niveaux"])
    g = generation_enquetee(ent["annee"])
    texte = (f"Sur 100 jeunes, {_n(p)} ont fini le primaire, {_n(c)} le collège et {_n(l)} le lycée "
             f"(enquête {ent['annee']}). Ces jeunes avaient 3 à 5 ans de plus que l'âge de la dernière classe "
             f"(définition de l'Unesco) : ils sont entrés à l'école entre {g['entree'][0]} et {g['entree'][1]} "
             f"environ et ont fini, ou auraient dû finir, vers {g['fin'][0]}-{g['fin'][1]}.")
    ep = scolarisation_epoque(donnees, pays, g["entree"][0], g["fin"][1])
    if ep:
        texte += (f" À cette époque, environ {ep['valeur']:.0f} % des enfants allaient à l'école primaire "
                  f"({g['entree'][0]}-{g['fin'][1]}, moyenne).")
    return texte


PHRASES = {"emploi": phrase_emploi, "energie": phrase_energie, "education": phrase_ecole}


def sensibilite_lien(donnees: pd.DataFrame, ages=(5, 8, 12)) -> list[tuple[int, float, int]]:
    """Test de sensibilité publié : corrélation selon l'âge maximal accepté pour l'informel."""
    sortie = []
    for age in ages:
        t = nuage_chomage_informel(donnees, age_max=age)
        sortie.append((age, correlation_rang(t["chomage"], t["informel"]), len(t)))
    return sortie


# ---------------------------------------------------------------------------
# Rang africain (en texte seulement, jamais dans les graphiques)
# ---------------------------------------------------------------------------
AGE_MAX_RANG = 5      # chiffre de moins de 5 ans


def rang_africain(donnees: pd.DataFrame, code: str, pays: str, sens: str,
                  annee_ref: int | None = None, age_max: int = AGE_MAX_RANG) -> dict | None:
    """Rang du pays parmi les pays africains qui ont un chiffre de moins de `age_max` ans.

    sens = "bas" : 1er = la valeur la plus basse ; sens = "haut" : 1er = la plus élevée.
    Les ex aequo partagent le même rang. None si le pays n'a pas de chiffre récent.
    """
    annee_ref = annee_ref or _annee_courante()
    sel = donnees[(donnees["indicateur"] == code) & donnees["pays"].isin(PAYS_AFRICAINS)].dropna(subset=["valeur"])
    dernieres = sel.sort_values("annee").groupby("pays").tail(1)
    dernieres = dernieres[annee_ref - dernieres["annee"] < age_max]
    ligne = dernieres[dernieres["pays"] == pays]
    if ligne.empty:
        return None
    v = float(ligne["valeur"].iloc[0])
    mieux = (dernieres["valeur"] < v) if sens == "bas" else (dernieres["valeur"] > v)
    return {"rang": int(mieux.sum()) + 1, "n": int(len(dernieres)), "valeur": v,
            "annee": int(ligne["annee"].iloc[0]), "sens": sens}


def ordinal(n: int) -> str:
    return "1er" if n == 1 else f"{n}e"


def phrase_rangs(elements: list[tuple[str, dict | None]]) -> str | None:
    """« Parmi les pays africains (chiffres de moins de 5 ans) : chômage : 7e plus bas sur 53 ; … »."""
    morceaux = [f"{libelle} : {ordinal(r['rang'])} plus {'bas' if r['sens'] == 'bas' else 'élevé'} sur {r['n']}"
                for libelle, r in elements if r]
    if not morceaux:
        return None
    return f"Parmi les pays africains (chiffres de moins de {AGE_MAX_RANG} ans) : " + " ; ".join(morceaux) + "."
