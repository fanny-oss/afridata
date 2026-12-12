"""Étape 1 – Exploration automatique des API (Banque mondiale et ILOSTAT).

Interroge les API pour tous les indicateurs de la configuration et les 54 pays
africains, puis écrit un rapport de disponibilité :
    docs/disponibilite.csv : pour chaque indicateur et chaque pays,
        dernière année, nombre d'années depuis 2000, première année.
et affiche un résumé par indicateur.

Lancement (depuis le dossier du projet) :
    python -m scripts.explorer_api
"""

from datetime import date
from pathlib import Path

import pandas as pd

from src.collecte import telecharger_ilo, telecharger_wb
from src.config import INDICATEURS, PAYS_AFRICAINS

# Indicateurs testés mais écartés (pour reproduire le rapport de l'étape 1)
EXPLORES_EN_PLUS = {
    "SE.PRM.NENR": "Inscrits en primaire (taux net)",
    "SL.ISV.IFRM.ZS": "Emploi informel (Banque mondiale)",
    "SL.UEM.NEET.ZS": "Jeunes sans emploi ni formation",
    "VC.BTL.DETH": "Décès liés aux conflits",
}

SORTIE = Path(__file__).resolve().parent.parent / "docs" / "disponibilite.csv"


def explorer() -> tuple[pd.DataFrame, pd.DataFrame]:
    pays = list(PAYS_AFRICAINS)
    a_explorer = {c: i for c, i in INDICATEURS.items() if i["source"] != "calcul"}
    a_explorer.update({c: {"source": "wb", "libelle": l} for c, l in EXPLORES_EN_PLUS.items()})
    lignes = []
    for code, info in a_explorer.items():
        print(f"  … {code}")
        donnees = (telecharger_wb(code, pays, info.get("source_wb")) if info["source"] == "wb"
                   else telecharger_ilo(code, pays))
        for p in pays:
            s = donnees[donnees["pays"] == p]
            lignes.append({
                "indicateur": code, "libelle": info["libelle"], "source": info["source"], "pays": p,
                "premiere_annee": int(s["annee"].min()) if not s.empty else None,
                "derniere_annee": int(s["annee"].max()) if not s.empty else None,
                "annees_depuis_2000": int((s["annee"] >= 2000).sum()),
                # trous : années sans donnée parmi les 10 dernières années
                "trous_10_dernieres_annees": 10 - int((s["annee"] > date.today().year - 11).sum()),
            })
    detail = pd.DataFrame(lignes)

    annee = date.today().year
    resume = (detail.groupby(["indicateur", "libelle"])
              .agg(pays_avec_donnees=("derniere_annee", "count"),
                   derniere_annee_mediane=("derniere_annee", "median"),
                   pays_a_jour_2022=("derniere_annee", lambda x: int((x >= 2022).sum())),
                   trous_moyens_10_ans=("trous_10_dernieres_annees", "mean"),
                   annees_moyennes=("annees_depuis_2000", "mean"))
              .round(1).reset_index())
    return detail, resume


if __name__ == "__main__":
    print("Exploration des API…")
    detail, resume = explorer()
    SORTIE.parent.mkdir(exist_ok=True)
    detail.to_csv(SORTIE, index=False)
    print(resume.to_string(index=False))
    print(f"\nDétail par pays enregistré dans {SORTIE}")
