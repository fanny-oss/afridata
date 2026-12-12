from src.collecte import lire_reponse_ilo, lire_reponse_wb

REPONSE_WB = [
    {"page": 1, "pages": 1, "total": 3},
    [
        {"countryiso3code": "CIV", "country": {"id": "CI"}, "date": "2023", "value": 72.4},
        {"countryiso3code": "", "country": {"id": "XD"}, "date": "2023", "value": 99.99},
        {"countryiso3code": "GHA", "country": {"id": "GH"}, "date": "2023", "value": None},
    ],
]

REPONSE_ILO = [
    {"ref_area": "CIV", "indicator": "EMP_NIFL_SEX_RT", "sex": "SEX_T", "time": "2022", "obs_value": 92.125},
    {"ref_area": "CIV", "indicator": "EMP_NIFL_SEX_RT", "sex": "SEX_M", "time": "2022", "obs_value": 89.2},
    {"ref_area": "CIV", "indicator": "EMP_NIFL_SEX_RT", "sex": "SEX_T", "time": "2019", "obs_value": 91.0},
    {"ref_area": "CIV", "indicator": "EMP_NIFL_SEX_RT", "sex": "SEX_T", "time": "2019", "obs_value": 92.0},
]


def test_lecture_banque_mondiale():
    t = lire_reponse_wb(REPONSE_WB, "EG.ELC.ACCS.ZS")
    assert list(t["pays"]) == ["CIV", "HIC"]  # valeur vide ignorée, agrégat renommé
    assert t["annee"].tolist() == [2023, 2023]


def test_lecture_banque_mondiale_reponse_vide():
    assert lire_reponse_wb([{"page": 1}, None], "X").empty


def test_lecture_ilostat_total_et_doublons():
    t = lire_reponse_ilo(REPONSE_ILO, "EMP_NIFL_SEX_RT_A")
    assert len(t) == 2
    assert t.set_index("annee").loc[2019, "valeur"] == 91.5


def test_erreur_banque_mondiale_levee():
    import pytest
    from src.collecte import ErreurCollecte
    with pytest.raises(ErreurCollecte):
        lire_reponse_wb([{"message": [{"id": "120", "value": "Invalid value"}]}], "X")


def test_indicateur_calcule_scolarises():
    import pandas as pd
    from src.collecte import ajouter_indicateurs_calcules
    d = pd.DataFrame([("SE.PRM.UNER.ZS", "CIV", 2024, 12.6, "wb")],
                     columns=["indicateur", "pays", "annee", "valeur", "source"])
    r = ajouter_indicateurs_calcules(d)
    assert r[r.indicateur == "AFD.SCOLARISES"].valeur.iloc[0] == 87.4
