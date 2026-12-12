"""Collecte des données : API de la Banque mondiale et API ILOSTAT.

Toutes les séries sont rangées dans un même tableau « long » :
    indicateur | pays | annee | valeur | source

Les données sont mises en cache dans data/cache/ pour que l'application
n'interroge pas les API à chaque visite (exigence de performance).
"""

from __future__ import annotations

import logging
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from src.config import (
    ANNEE_DEBUT, BRICS, CODE_REVENU_ELEVE, INDICATEURS, PAYS_AFRICAINS,
)

log = logging.getLogger(__name__)

URL_WB = "https://api.worldbank.org/v2/country/{pays}/indicator/{indicateur}"
URL_ILO = "https://rplumber.ilo.org/data/indicator/"
DOSSIER_CACHE = Path(__file__).resolve().parent.parent / "data" / "cache"
FICHIER_DONNEES = DOSSIER_CACHE / "donnees.csv"
COLONNES = ["indicateur", "pays", "annee", "valeur", "source"]

# Tous les pays et groupes dont on a besoin
PAYS_UTILES = sorted(set(PAYS_AFRICAINS) | set(BRICS))
GROUPES_WB = [CODE_REVENU_ELEVE]


DERNIERS_ECHECS: list[str] = []   # indicateurs non récupérés lors de la dernière collecte


class ErreurCollecte(RuntimeError):
    """Erreur levée quand une API ne répond pas correctement."""


def _get(url: str, params: dict, essais: int = 3, pause: float = 2.0):
    """Requête GET avec plusieurs essais (les API publiques sont parfois lentes)."""
    derniere_erreur = None
    for essai in range(1, essais + 1):
        try:
            reponse = requests.get(url, params=params, timeout=60)
            reponse.raise_for_status()
            return reponse.json()
        except (requests.RequestException, ValueError) as erreur:
            derniere_erreur = erreur
            log.warning("Essai %s/%s échoué pour %s : %s", essai, essais, url, erreur)
            if essai < essais:
                time.sleep(pause * essai)
    raise ErreurCollecte(f"Impossible de joindre {url} : {derniere_erreur}")


# ---------------------------------------------------------------------------
# Banque mondiale
# ---------------------------------------------------------------------------
def lire_reponse_wb(json_wb, indicateur: str) -> pd.DataFrame:
    """Transforme la réponse JSON de la Banque mondiale en tableau long.

    La réponse est une liste [métadonnées, observations]. Les agrégats comme
    « revenu élevé » ont un code ISO vide : on utilise alors l'identifiant du pays.
    """
    if isinstance(json_wb, list) and json_wb and isinstance(json_wb[0], dict) and "message" in json_wb[0]:
        raise ErreurCollecte(f"La Banque mondiale a renvoyé une erreur pour {indicateur} : {json_wb[0]['message']}")
    if not isinstance(json_wb, list) or len(json_wb) < 2 or json_wb[1] is None:
        return pd.DataFrame(columns=COLONNES)
    lignes = []
    for obs in json_wb[1]:
        if obs.get("value") is None:
            continue
        code = obs.get("countryiso3code") or obs.get("country", {}).get("id", "")
        if code == "XD":  # identifiant court de l'agrégat « revenu élevé »
            code = CODE_REVENU_ELEVE
        lignes.append({
            "indicateur": indicateur, "pays": code,
            "annee": int(obs["date"]), "valeur": float(obs["value"]), "source": "wb",
        })
    return pd.DataFrame(lignes, columns=COLONNES)


def telecharger_wb(indicateur: str, pays: list[str], source_wb: int | None = None) -> pd.DataFrame:
    """Télécharge un indicateur de la Banque mondiale pour une liste de pays.
    `source_wb` : base de la Banque mondiale (ex. 12 = statistiques de l'éducation)."""
    url = URL_WB.format(pays=";".join(pays), indicateur=indicateur)
    params = {"format": "json", "per_page": 20000, "date": f"{ANNEE_DEBUT}:{date.today().year}"}
    if source_wb:
        params["source"] = source_wb
    return lire_reponse_wb(_get(url, params), indicateur)


# ---------------------------------------------------------------------------
# ILOSTAT (Organisation internationale du Travail)
# ---------------------------------------------------------------------------
def lire_reponse_ilo(json_ilo, indicateur: str) -> pd.DataFrame:
    """Transforme la réponse JSON d'ILOSTAT en tableau long (total hommes+femmes)."""
    if not isinstance(json_ilo, list):
        return pd.DataFrame(columns=COLONNES)
    lignes = []
    for obs in json_ilo:
        if obs.get("sex") not in (None, "SEX_T") or obs.get("obs_value") is None:
            continue
        classif = obs.get("classif1") or ""
        # Pour la pauvreté au travail, on garde la tranche « 15 ans et plus »
        if classif and not (classif.endswith("TOTAL") or classif == "AGE_YTHADULT_YGE15"):
            continue
        lignes.append({
            "indicateur": indicateur, "pays": obs["ref_area"],
            "annee": int(str(obs["time"])[:4]), "valeur": float(obs["obs_value"]),
            "source": "ilo",
        })
    tableau = pd.DataFrame(lignes, columns=COLONNES)
    # Une même année peut venir de plusieurs enquêtes : on garde la moyenne
    return tableau.groupby(["indicateur", "pays", "annee", "source"], as_index=False)["valeur"].mean()[COLONNES]


def telecharger_ilo(indicateur: str, pays: list[str]) -> pd.DataFrame:
    """Télécharge un indicateur d'ILOSTAT pour une liste de pays."""
    params = {"id": indicateur, "ref_area": "+".join(pays), "sex": "SEX_T", "format": ".json"}
    return lire_reponse_ilo(_get(URL_ILO, params), indicateur)


# ---------------------------------------------------------------------------
# Collecte complète et cache
# ---------------------------------------------------------------------------
def collecter_tout() -> pd.DataFrame:
    """Télécharge tous les indicateurs de la configuration et les enregistre."""
    morceaux, echecs = [], []
    for code, info in INDICATEURS.items():
        if info["source"] == "calcul":
            continue
        log.info("Téléchargement de %s (%s)", code, info["source"])
        try:
            if info["source"] == "wb":
                pays = PAYS_UTILES + (GROUPES_WB if info.get("groupes", True) else [])
                morceau = telecharger_wb(code, pays, info.get("source_wb"))
            else:
                morceau = telecharger_ilo(code, PAYS_UTILES)
        except ErreurCollecte as erreur:      # une panne n'arrête pas tout
            log.error("%s", erreur)
            echecs.append(code)
            continue
        if morceau.empty:
            echecs.append(code)
        morceaux.append(morceau)
    global DERNIERS_ECHECS
    DERNIERS_ECHECS = echecs
    if echecs:
        log.error("Indicateurs non récupérés : %s", ", ".join(echecs))
        if FICHIER_DONNEES.exists():  # pour ceux-là, on garde les valeurs de l'ancien cache
            ancien = pd.read_csv(FICHIER_DONNEES)
            morceaux.append(ancien[ancien["indicateur"].isin(echecs)])
            log.error("Valeurs précédentes conservées pour : %s", ", ".join(echecs))
    donnees = ajouter_indicateurs_calcules(pd.concat(morceaux, ignore_index=True))
    donnees = donnees.sort_values(COLONNES[:3])
    DOSSIER_CACHE.mkdir(parents=True, exist_ok=True)
    donnees.to_csv(FICHIER_DONNEES, index=False)
    (DOSSIER_CACHE / "date_collecte.txt").write_text(date.today().isoformat(), encoding="utf-8")
    return donnees


def ajouter_indicateurs_calcules(donnees: pd.DataFrame) -> pd.DataFrame:
    """Ajoute les indicateurs calculés (ex. enfants scolarisés = 100 - non scolarisés)."""
    ajouts = []
    for code, info in INDICATEURS.items():
        if info["source"] != "calcul":
            continue
        operation, base = info["calcul"]
        s = donnees[donnees["indicateur"] == base].copy()
        if operation == "100 -":
            s["valeur"] = 100 - s["valeur"]
        s["indicateur"], s["source"] = code, "calcul"
        ajouts.append(s)
    return pd.concat([donnees, *ajouts], ignore_index=True)


def charger_donnees() -> pd.DataFrame:
    """Lit les données en cache ; les télécharge si le cache n'existe pas."""
    if FICHIER_DONNEES.exists():
        return pd.read_csv(FICHIER_DONNEES)
    return collecter_tout()


def date_collecte() -> str | None:
    """Date de la dernière collecte (pour l'afficher à l'écran)."""
    fichier = DOSSIER_CACHE / "date_collecte.txt"
    return fichier.read_text(encoding="utf-8").strip() if fichier.exists() else None


def serie(donnees: pd.DataFrame, indicateur: str, pays: str) -> pd.Series:
    """Série annuelle d'un indicateur pour un pays (index = année)."""
    filtre = (donnees["indicateur"] == indicateur) & (donnees["pays"] == pays)
    return donnees.loc[filtre].set_index("annee")["valeur"].sort_index()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    import sys
    tableau = collecter_tout()
    if DERNIERS_ECHECS:
        print(f"ÉCHEC : indicateurs non récupérés : {', '.join(DERNIERS_ECHECS)}", file=sys.stderr)
        sys.exit(1)
    print(f"{len(tableau)} valeurs enregistrées dans {FICHIER_DONNEES}")
