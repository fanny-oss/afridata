import sys
from pathlib import Path
import pandas as pd
import pytest

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))


@pytest.fixture
def mini_donnees():
    """Petit jeu de données inventé, pour tester les calculs sans réseau."""
    lignes = []
    for annee, (chom, vuln) in zip(range(2010, 2021), [(5, 80)] * 5 + [(3, 75)] * 6):
        lignes += [("SL.UEM.TOTL.ZS", "CIV", annee, chom, "wb"),
                   ("SL.EMP.VULN.ZS", "CIV", annee, vuln, "wb")]
    lignes += [("EG.ELC.ACCS.ZS", "CIV", 2020, 72.9, "wb"), ("EG.CFT.ACCS.ZS", "CIV", 2020, 48, "wb"),
               ("AFD.SCOLARISES", "CIV", 2020, 87.4, "calcul"), ("SE.PRM.CMPT.ZS", "CIV", 2020, 80.2, "wb")]
    return pd.DataFrame(lignes, columns=["indicateur", "pays", "annee", "valeur", "source"])
