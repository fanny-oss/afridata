import math
import pandas as pd
from src.comparaisons import moyenne_groupe
from src.voisins import VOISINS, voisins
from src.config import PAYS_AFRICAINS


def _donnees(valeurs):
    return pd.DataFrame([("X", p, a, v, "wb") for (p, a), v in valeurs.items()],
                        columns=["indicateur", "pays", "annee", "valeur", "source"])


def test_moyenne_simple_et_nombre_de_pays():
    d = _donnees({("A", 2020): 10, ("B", 2020): 20, ("C", 2020): 30})
    r = moyenne_groupe(d, "X", ["A", "B", "C"])
    assert r.iloc[0]["valeur"] == 20 and r.iloc[0]["n_pays"] == 3


def test_moyenne_masquee_si_trop_de_pays_manquent():
    d = _donnees({("A", 2020): 10})
    r = moyenne_groupe(d, "X", ["A", "B", "C"])
    assert math.isnan(r.iloc[0]["valeur"]) and r.iloc[0]["n_pays"] == 1


def test_moyenne_ponderee_par_population():
    d = pd.concat([_donnees({("A", 2020): 10, ("B", 2020): 20}),
                   pd.DataFrame([("SP.POP.TOTL", "A", 2020, 1, "wb"), ("SP.POP.TOTL", "B", 2020, 3, "wb")],
                                columns=["indicateur", "pays", "annee", "valeur", "source"])])
    r = moyenne_groupe(d, "X", ["A", "B"], ponderee=True)
    assert r.iloc[0]["valeur"] == 17.5


def test_table_des_voisins_complete_et_symetrique_pour_les_frontieres():
    assert set(VOISINS) == set(PAYS_AFRICAINS)
    assert voisins("CIV") == ["LBR", "GIN", "MLI", "BFA", "GHA"]
    from src.voisins import VOISINS_PROCHES
    for pays, liste in VOISINS.items():
        assert all(v in PAYS_AFRICAINS for v in liste), pays
        if pays in VOISINS_PROCHES:
            continue
        for v in liste:
            if v not in VOISINS_PROCHES:
                assert pays in VOISINS[v], f"{pays}-{v} non symétrique"


def test_moyenne_recente_prend_la_derniere_valeur_de_chaque_pays():
    from src.comparaisons import moyenne_recente
    d = _donnees({("A", 2020): 10, ("A", 2023): 30, ("B", 2021): 50, ("C", 2010): 99})
    m = moyenne_recente(d, "X", ["A", "B", "C"], annee_ref=2024, fenetre=5)
    assert m == {"valeur": 40.0, "n_pays": 2, "n_membres": 3, "annees": (2021, 2023)}
