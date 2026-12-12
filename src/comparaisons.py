"""Points de comparaison : voisins, moyenne africaine, BRICS, pays à revenu élevé.

Les moyennes africaine et BRICS sont calculées par nous, année par année.
Pour éviter les faux sauts quand des pays manquent, une moyenne n'est publiée
que si au moins COUVERTURE_MIN des pays du groupe ont une valeur cette année-là,
et le nombre de pays pris en compte est toujours renvoyé.
"""

from __future__ import annotations

import pandas as pd

from src.config import BRICS, CODE_REVENU_ELEVE, PAYS_AFRICAINS
from src.voisins import voisins

COUVERTURE_MIN = 2 / 3


def moyenne_groupe(donnees: pd.DataFrame, indicateur: str, membres: list[str],
                   ponderee: bool = False, couverture_min: float = COUVERTURE_MIN) -> pd.DataFrame:
    """Moyenne annuelle d'un indicateur sur un groupe de pays.

    Renvoie un tableau : annee | valeur | n_pays.
    `ponderee=True` donne à chaque pays un poids égal à sa population.
    """
    valeurs = donnees[(donnees["indicateur"] == indicateur) & (donnees["pays"].isin(membres))]
    if valeurs.empty:
        return pd.DataFrame(columns=["annee", "valeur", "n_pays"])
    valeurs = valeurs[["pays", "annee", "valeur"]]

    if ponderee:
        pop = donnees[(donnees["indicateur"] == "SP.POP.TOTL") & (donnees["pays"].isin(membres))]
        valeurs = valeurs.merge(pop[["pays", "annee", "valeur"]].rename(columns={"valeur": "poids"}),
                                on=["pays", "annee"], how="inner")
    else:
        valeurs = valeurs.assign(poids=1.0)

    resultat = (valeurs.assign(produit=valeurs["valeur"] * valeurs["poids"])
                .groupby("annee")
                .agg(somme=("produit", "sum"), poids=("poids", "sum"), n_pays=("pays", "nunique"))
                .reset_index())
    resultat["valeur"] = resultat["somme"] / resultat["poids"]
    seuil = couverture_min * len(set(membres))
    resultat.loc[resultat["n_pays"] < seuil, "valeur"] = float("nan")
    return resultat[["annee", "valeur", "n_pays"]]


def points_de_comparaison(donnees: pd.DataFrame, indicateur: str, pays: str) -> dict[str, pd.DataFrame]:
    """Toutes les séries de comparaison pour un pays et un indicateur.

    Clés : code de chaque voisin, « AFRIQUE », « BRICS », « REVENU_ELEVE ».
    Chaque valeur est un tableau annee | valeur (| n_pays pour les moyennes).
    """
    sel = donnees[donnees["indicateur"] == indicateur]
    series = {}
    for voisin in voisins(pays):
        s = sel[sel["pays"] == voisin][["annee", "valeur"]]
        if not s.empty:
            series[voisin] = s.sort_values("annee").reset_index(drop=True)
    series["AFRIQUE"] = moyenne_groupe(donnees, indicateur, list(PAYS_AFRICAINS))
    series["BRICS"] = moyenne_groupe(donnees, indicateur, list(BRICS))
    eleve = sel[sel["pays"] == CODE_REVENU_ELEVE][["annee", "valeur"]]
    series["REVENU_ELEVE"] = eleve.sort_values("annee").reset_index(drop=True)
    return series


NOMS_GROUPES = {
    "AFRIQUE": "Moyenne des pays africains",
    "BRICS": "Grands pays émergents (BRICS)",
    "REVENU_ELEVE": "Pays à revenu élevé",
}


def moyenne_recente(donnees: pd.DataFrame, indicateur: str, membres: list[str],
                    annee_ref: int, fenetre: int = 5, ponderee: bool = False) -> dict | None:
    """Moyenne d'un groupe à partir de la dernière valeur de chaque pays,
    prise dans les `fenetre` années qui précèdent `annee_ref` (incluse).

    Évite qu'une moyenne disparaisse ou saute parce que les pays ne publient
    pas tous la même année. Renvoie valeur, n_pays, n_membres, annees (min, max).
    """
    sel = donnees[(donnees["indicateur"] == indicateur) & (donnees["pays"].isin(membres))
                  & (donnees["annee"] <= annee_ref) & (donnees["annee"] > annee_ref - fenetre)]
    if sel.empty:
        return None
    dernieres = sel.sort_values("annee").groupby("pays").tail(1)
    if ponderee:
        pop = donnees[donnees["indicateur"] == "SP.POP.TOTL"].sort_values("annee").groupby("pays").tail(1)
        dernieres = dernieres.merge(pop[["pays", "valeur"]].rename(columns={"valeur": "poids"}), on="pays")
        valeur = (dernieres["valeur"] * dernieres["poids"]).sum() / dernieres["poids"].sum()
    else:
        valeur = dernieres["valeur"].mean()
    return {"valeur": float(valeur), "n_pays": int(len(dernieres)), "n_membres": len(set(membres)),
            "annees": (int(dernieres["annee"].min()), int(dernieres["annee"].max()))}


def resume_comparaison(donnees: pd.DataFrame, indicateur: str, pays: str, annee_ref: int | None = None,
                       fenetre: int = 5) -> pd.DataFrame:
    """Les 4 points de comparaison pour un pays, alignés sur la même période.

    Une ligne par élément : le pays, chaque voisin (« pas de donnée » s'il manque),
    la moyenne africaine, la moyenne des BRICS, les pays à revenu élevé.
    """
    from src.config import PAYS_AFRICAINS as NOMS
    sel = donnees[donnees["indicateur"] == indicateur]
    if annee_ref is None:
        annees_pays = sel[sel["pays"] == pays]["annee"]
        annee_ref = int(annees_pays.max()) if not annees_pays.empty else int(sel["annee"].max())
    lignes = []
    for code, nom, groupe in ([(pays, NOMS.get(pays, pays), "pays")]
                              + [(v, NOMS.get(v, v), "voisin") for v in voisins(pays)]):
        m = moyenne_recente(donnees, indicateur, [code], annee_ref, fenetre)
        lignes.append({"element": nom, "type": groupe, "valeur": m["valeur"] if m else None,
                       "annee": m["annees"][1] if m else None, "n_pays": None,
                       "note": "" if m else "pas de donnée récente"})
    for cle, membres in (("AFRIQUE", list(PAYS_AFRICAINS)), ("BRICS", list(BRICS))):
        m = moyenne_recente(donnees, indicateur, membres, annee_ref, fenetre)
        lignes.append({"element": NOMS_GROUPES[cle], "type": "groupe",
                       "valeur": m["valeur"] if m else None,
                       "annee": f"{m['annees'][0]}-{m['annees'][1]}" if m else None,
                       "n_pays": f"{m['n_pays']}/{m['n_membres']}" if m else None,
                       "note": "moyenne simple" if m else "pas de donnée récente"})
    m = moyenne_recente(donnees, indicateur, [CODE_REVENU_ELEVE], annee_ref, fenetre)
    lignes.append({"element": NOMS_GROUPES["REVENU_ELEVE"], "type": "groupe",
                   "valeur": m["valeur"] if m else None, "annee": m["annees"][1] if m else None,
                   "n_pays": None, "note": "moyenne pondérée publiée par la Banque mondiale"})
    return pd.DataFrame(lignes)
