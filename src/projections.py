"""Étapes 5 à 7 – Projections à 5 ans, avec et sans crise.

Principes (cahier des charges, section 7, et relectures techniques) :
- on parle de « projections » et de « scénarios », jamais de certitudes ;
- trois méthodes comparées : référence naïve (la valeur reste stable), tendance
  amortie (équivalent simple d'un lissage exponentiel amorti), modèle « panel »
  entraîné sur tous les pays africains à la fois ;
- validation historique à origine glissante (2010 à 2019) : à chaque origine, les
  séries sont coupées AVANT d'être interpolées (aucune donnée future), et l'erreur
  n'est mesurée que sur des valeurs réellement observées ;
- une méthode ne remplace la référence naïve que si elle fait au moins 5 % mieux ;
- les fourchettes (8 chances sur 10) viennent des erreurs passées, mises à
  l'échelle de la volatilité propre à chaque pays ;
- toutes les projections visent les mêmes années (les 5 années qui suivent la
  dernière année publiée pour l'indicateur) ; les séries trop anciennes sont exclues ;
- les pourcentages restent entre 0 et 100 ;
- le scénario « avec crise » n'est proposé que si l'effet des crises passées est
  mesurable (effets pays et année retirés, incertitude par rééchantillonnage des
  pays) ; il n'est jamais calculé pour le chômage, déjà estimé par l'OIT à partir
  de la croissance (raisonnement circulaire).
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor

from src.config import PAYS_AFRICAINS
from src.crises import annees_de_crise  # noqa: F401 (utilisé plus bas)

HORIZON = 5
HORIZON_MAX = 8                      # séries qui finissent jusqu'à 3 ans plus tôt
ORIGINES_VALIDATION = list(range(2010, 2020))
MIN_POINTS = 10                      # valeurs réelles minimum depuis 2000
AMORTI = 0.8
GAIN_MIN = 0.05                      # amélioration minimale exigée face au naïf
INDICATEURS_PROJETES = ["SL.UEM.TOTL.ZS", "SL.EMP.VULN.ZS", "AFD.SCOLARISES",
                        "SE.PRM.CMPT.ZS", "EG.ELC.ACCS.ZS", "EG.CFT.ACCS.ZS"]
SANS_SCENARIO_CRISE = {"SL.UEM.TOTL.ZS"}


# ---------------------------------------------------------------------------
# Étape 5 – préparation des données
# ---------------------------------------------------------------------------
def _brutes(donnees: pd.DataFrame, indicateur: str) -> dict[str, pd.Series]:
    sel = donnees[(donnees["indicateur"] == indicateur) & donnees["pays"].isin(PAYS_AFRICAINS)
                  & (donnees["annee"] >= 2000)]
    return {p: g.set_index("annee")["valeur"].sort_index() for p, g in sel.groupby("pays")}


def _interpoler(s: pd.Series) -> pd.Series:
    """Comble les trous intérieurs (jamais au-delà de la dernière valeur réelle)."""
    return s.reindex(range(int(s.index.min()), int(s.index.max()) + 1)).interpolate()


def series_annuelles(donnees: pd.DataFrame, indicateur: str, fin: int | None = None) -> dict[str, pd.Series]:
    """Séries par pays, coupées à `fin` PUIS interpolées. Gardées seulement si elles
    ont au moins MIN_POINTS valeurs réelles."""
    resultat = {}
    for pays, s in _brutes(donnees, indicateur).items():
        if fin is not None:
            s = s[s.index <= fin]
        if s.notna().sum() >= MIN_POINTS:
            resultat[pays] = _interpoler(s)
    return resultat


def volatilite(s: pd.Series) -> float:
    """Écart-type des variations annuelles des 10 dernières années (plancher 0,3 point)."""
    ecart = s.iloc[-11:].diff().std(ddof=1)
    return max(float(0.0 if pd.isna(ecart) else ecart), 0.3)


# ---------------------------------------------------------------------------
# Méthodes
# ---------------------------------------------------------------------------
def prevoir_naif(s: pd.Series, h: int) -> np.ndarray:
    return np.repeat(float(s.iloc[-1]), h)


def prevoir_tendance_amortie(s: pd.Series, h: int, fenetre: int = 10) -> np.ndarray:
    recent = s.iloc[-fenetre:]
    pente = np.polyfit(recent.index.astype(float), recent.values, 1)[0] if len(recent) >= 3 else 0.0
    return float(s.iloc[-1]) + pente * np.cumsum(AMORTI ** np.arange(1, h + 1))


def _caracteristiques(s: pd.Series) -> list[float]:
    v = s.values
    pente5 = np.polyfit(np.arange(min(5, len(v))), v[-5:], 1)[0] if len(v) >= 3 else 0.0
    pente10 = np.polyfit(np.arange(min(10, len(v))), v[-10:], 1)[0] if len(v) >= 3 else 0.0
    return [v[-1], v[-1] - v[-2] if len(v) > 1 else 0.0, pente5, pente10]


class ModelePanel:
    """Modèles (un par horizon) entraînés sur tous les pays : ils apprennent la variation
    habituelle après une situation donnée. La trajectoire finale est rendue cohérente
    (pas d'aller-retour) en suivant le sens de la variation à l'horizon le plus lointain."""

    def __init__(self, horizon_max: int = HORIZON):
        self.horizon_max = horizon_max
        self.modeles: dict[int, GradientBoostingRegressor] = {}

    def entrainer(self, series: dict[str, pd.Series], fin: int) -> "ModelePanel":
        for h in range(1, self.horizon_max + 1):
            X, y = [], []
            for s in series.values():
                s = s[s.index <= fin]
                for t in s.index:
                    if t - s.index.min() < 5 or (t + h) not in s.index:
                        continue
                    X.append(_caracteristiques(s[s.index <= t]))
                    y.append(s[t + h] - s[t])
            if len(X) >= 30:
                self.modeles[h] = GradientBoostingRegressor(
                    n_estimators=150, max_depth=2, learning_rate=0.05, subsample=0.8,
                    random_state=0).fit(np.array(X), np.array(y))
        return self

    def prevoir(self, s: pd.Series, h: int) -> np.ndarray:
        x = np.array([_caracteristiques(s)])
        dernier, variations = 0.0, []
        for k in range(1, h + 1):
            if k in self.modeles:
                dernier = self.modeles[k].predict(x)[0]
            variations.append(dernier)
        variations = np.array(variations)
        if variations[-1] >= 0:
            variations = np.maximum.accumulate(np.maximum(variations, 0))
        else:
            variations = np.minimum.accumulate(np.minimum(variations, 0))
        return float(s.iloc[-1]) + variations


def _borner(valeurs) -> np.ndarray:
    return np.clip(np.asarray(valeurs, dtype=float), 0, 100)


# ---------------------------------------------------------------------------
# Étape 6 – validation historique
# ---------------------------------------------------------------------------
def valider(donnees: pd.DataFrame, indicateur: str) -> pd.DataFrame:
    """Erreurs (prévu - observé) par méthode, origine, pays et horizon, mesurées
    uniquement sur des valeurs réellement observées. L'erreur « reduite » est
    divisée par la volatilité du pays (pour les fourchettes)."""
    brutes = _brutes(donnees, indicateur)
    lignes = []
    for origine in ORIGINES_VALIDATION:
        passees = series_annuelles(donnees, indicateur, fin=origine)
        passees = {p: s for p, s in passees.items() if s.index.max() == origine}
        if len(passees) < 10:
            continue
        panel = ModelePanel().entrainer(passees, origine)
        for pays, s in passees.items():
            if not (2 < s.iloc[-1] < 98):   # pays bloqués près de 0 ou 100 : peu informatifs
                continue
            reel = brutes[pays]
            vol = volatilite(s)
            prev = {"naif": prevoir_naif(s, HORIZON), "tendance": prevoir_tendance_amortie(s, HORIZON),
                    "panel": panel.prevoir(s, HORIZON)}
            for methode, valeurs in prev.items():
                for h, v in enumerate(_borner(valeurs), start=1):
                    cible = origine + h
                    if cible in reel.index and not np.isnan(reel[cible]):
                        e = v - reel[cible]
                        lignes.append({"methode": methode, "origine": origine, "pays": pays,
                                       "horizon": h, "erreur": e, "reduite": e / vol})
    return pd.DataFrame(lignes)


def resume_validation(erreurs: pd.DataFrame) -> pd.DataFrame:
    t = (erreurs.assign(abs=erreurs["erreur"].abs())
         .pivot_table(index="methode", columns="horizon", values="abs", aggfunc="mean"))
    t["moyenne"] = t.mean(axis=1)
    return t.round(2).sort_values("moyenne")


def choisir_methode(resume: pd.DataFrame) -> str:
    """La méthode doit faire au moins GAIN_MIN mieux que le naïf en moyenne ET
    ne pas être pire que lui à l'horizon 5 ; sinon on garde le naïf."""
    naif = resume.loc["naif"]
    candidates = [m for m in resume.index if m != "naif"
                  and resume.loc[m, "moyenne"] <= (1 - GAIN_MIN) * naif["moyenne"]
                  and resume.loc[m, HORIZON] <= naif[HORIZON]]
    return min(candidates, key=lambda m: resume.loc[m, "moyenne"]) if candidates else "naif"


# ---------------------------------------------------------------------------
# Étape 7 – effet des crises, projections finales
# ---------------------------------------------------------------------------
def effet_crise(donnees: pd.DataFrame, indicateur: str, n_tirages: int = 300) -> dict:
    """Effet des crises sur la variation annuelle, l'année de la crise (t) et les deux
    suivantes (t+1, t+2), après avoir retiré la tendance propre à chaque pays et le
    contexte de chaque année (effets pays et année). Incertitude : on rééchantillonne
    les pays et on garde l'intervalle à 90 %."""
    if indicateur in SANS_SCENARIO_CRISE:
        return {"applicable": False, "raison": "estimation déjà calculée à partir de la croissance"}
    crises = set(map(tuple, annees_de_crise(donnees)[["pays", "annee"]].values))
    lignes = []
    for pays, s in _brutes(donnees, indicateur).items():
        annees = list(s.index)
        for a0, a1 in zip(annees, annees[1:]):
            if a1 - a0 != 1:          # seulement entre deux années réellement observées
                continue
            lignes.append({"pays": pays, "annee": a1, "v": s[a1] - s[a0],
                           **{f"c{k}": int((pays, a1 - k) in crises) for k in range(3)}})
    t = pd.DataFrame(lignes)
    if t.empty or t[["c0", "c1", "c2"]].sum().sum() < 30:
        return {"applicable": False, "raison": "trop peu de crises observées"}
    for col in ["v", "c0", "c1", "c2"]:   # effets pays et année retirés (double centrage)
        t[col] = (t[col] - t.groupby("pays")[col].transform("mean")
                  - t.groupby("annee")[col].transform("mean") + t[col].mean())
    cols = ["c0", "c1", "c2"]
    coef = np.linalg.lstsq(t[cols].values, t["v"].values, rcond=None)[0]
    rng = np.random.default_rng(0)
    groupes = {p: g for p, g in t.groupby("pays")}
    noms = list(groupes)
    tirages = []
    for _ in range(n_tirages):
        e = pd.concat([groupes[p] for p in rng.choice(noms, len(noms))])
        tirages.append(np.linalg.lstsq(e[cols].values, e["v"].values, rcond=None)[0])
    total = np.array(tirages).sum(axis=1)
    bas_t, haut_t = np.percentile(total, [5, 95])
    significatif = bool(bas_t > 0 or haut_t < 0)
    return {"applicable": significatif, "effets": coef.tolist(),
            "effet_total": float(coef.sum()), "effet_total_bas": float(bas_t),
            "effet_total_haut": float(haut_t),
            "raison": "" if significatif else "pas d'effet mesurable des crises passées"}


def projeter_indicateur(donnees: pd.DataFrame, indicateur: str,
                        erreurs: pd.DataFrame | None = None) -> tuple[pd.DataFrame, dict]:
    """Projections pour les 5 années suivant la dernière année publiée, tous pays.

    Tableau : pays | annee | horizon | central | bas | haut | crise | crise_bas | crise_haut
    """
    if erreurs is None:
        erreurs = valider(donnees, indicateur)
    resume = resume_validation(erreurs)
    methode = choisir_methode(resume)
    red = erreurs[erreurs["methode"] == methode]
    q_bas = red.groupby("horizon")["reduite"].quantile(0.10)
    q_haut = red.groupby("horizon")["reduite"].quantile(0.90)
    choc = effet_crise(donnees, indicateur)

    series = series_annuelles(donnees, indicateur)
    annee_ref = max(int(s.index.max()) for s in series.values())
    series = {p: s for p, s in series.items() if s.index.max() >= annee_ref - (HORIZON_MAX - HORIZON)}
    panel = ModelePanel(HORIZON_MAX).entrainer(series, annee_ref) if methode == "panel" else None

    lignes = []
    for pays, s in series.items():
        retard = annee_ref - int(s.index.max())
        h_total = retard + HORIZON
        if methode == "panel":
            valeurs = panel.prevoir(s, h_total)
        elif methode == "tendance":
            valeurs = prevoir_tendance_amortie(s, h_total)
        else:
            valeurs = prevoir_naif(s, h_total)
        vol = volatilite(s)
        choc_cumule = np.zeros(h_total)
        if choc.get("applicable"):        # crise la première année projetée
            for k, e in enumerate(choc["effets"]):
                if retard + k < h_total:
                    choc_cumule[retard + k:] += e
        for k in range(retard, h_total):
            hq = min(k + 1, HORIZON)
            c, cr = valeurs[k], valeurs[k] + choc_cumule[k]
            bas, haut = c - q_haut.get(hq, 0) * vol, c - q_bas.get(hq, 0) * vol
            cbas, chaut = cr - q_haut.get(hq, 0) * vol, cr - q_bas.get(hq, 0) * vol
            if choc.get("applicable"):    # incertitude sur l'effet de la crise
                cbas += min(0.0, choc["effet_total_bas"] - choc["effet_total"])
                chaut += max(0.0, choc["effet_total_haut"] - choc["effet_total"])
            lignes.append({"pays": pays, "annee": annee_ref + (k - retard) + 1, "horizon": k + 1,
                           "central": c, "bas": bas, "haut": haut,
                           "crise": cr, "crise_bas": cbas, "crise_haut": chaut})
    tableau = pd.DataFrame(lignes)
    for col in ["central", "bas", "haut", "crise", "crise_bas", "crise_haut"]:
        tableau[col] = _borner(tableau[col])
    infos = {"indicateur": indicateur, "methode": methode, "validation": resume, "choc": choc,
             "n_pays": len(series), "annee_ref": annee_ref}
    return tableau, infos


def tout_projeter(donnees: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Projections de tous les indicateurs + tableau de synthèse (méthode, erreurs, crises)."""
    morceaux, rapport = [], []
    for code in INDICATEURS_PROJETES:
        tableau, infos = projeter_indicateur(donnees, code)
        morceaux.append(tableau.assign(indicateur=code))
        v, choc = infos["validation"], infos["choc"]
        rapport.append({
            "indicateur": code, "methode": infos["methode"], "n_pays": infos["n_pays"],
            "annees": f"{infos['annee_ref'] + 1}-{infos['annee_ref'] + HORIZON}",
            **{f"erreur_{m}": v.loc[m, "moyenne"] for m in ("naif", "tendance", "panel") if m in v.index},
            "scenario_crise": choc.get("applicable", False),
            "effet_crise_3_ans": round(choc["effet_total"], 2) if "effet_total" in choc else None,
            "note_crise": choc.get("raison", ""),
        })
    return pd.concat(morceaux, ignore_index=True), pd.DataFrame(rapport)


if __name__ == "__main__":
    from pathlib import Path

    from src.collecte import charger_donnees

    warnings.filterwarnings("ignore")
    sortie = Path(__file__).resolve().parent.parent / "data" / "cache"
    projections, rapport = tout_projeter(charger_donnees())
    projections.to_csv(sortie / "projections.csv", index=False)
    rapport.to_csv(sortie / "projections_rapport.csv", index=False)
    print(rapport.to_string(index=False))
