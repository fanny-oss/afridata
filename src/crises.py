"""Repérage des années de crise (récession ou forte hausse des prix)."""

import pandas as pd

from src.config import PAYS_AFRICAINS

SEUIL_RECESSION = 0.0      # croissance du PIB en dessous : récession
SEUIL_INFLATION = 20.0     # hausse des prix au-dessus : forte inflation


def annees_de_crise(donnees: pd.DataFrame) -> pd.DataFrame:
    """Années de crise : récession (croissance < 0) ou hausse des prix > 20 %."""
    pib = donnees[donnees["indicateur"] == "NY.GDP.MKTP.KD.ZG"][["pays", "annee", "valeur"]]
    prix = donnees[donnees["indicateur"] == "FP.CPI.TOTL.ZG"][["pays", "annee", "valeur"]]
    t = pib.merge(prix, on=["pays", "annee"], how="outer", suffixes=("_pib", "_prix"))
    t["recession"] = t["valeur_pib"] < SEUIL_RECESSION
    t["inflation"] = t["valeur_prix"] > SEUIL_INFLATION
    t = t[(t["recession"] | t["inflation"]) & t["pays"].isin(PAYS_AFRICAINS)]
    return t[["pays", "annee", "recession", "inflation"]].sort_values(["pays", "annee"])
