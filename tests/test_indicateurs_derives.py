import math

import pandas as pd
import pytest

from src import indicateurs_derives as D
from src.collecte import FICHIER_DONNEES


def _d(lignes):
    return pd.DataFrame(lignes, columns=["indicateur", "pays", "annee", "valeur", "source"])


# --- Barre « Sur 100 adultes » ------------------------------------------------
def test_sur_100_formules_et_somme():
    d = _d([(D.A, "XXX", 2025, 60, "wb"), (D.E, "XXX", 2025, 54, "wb"), (D.U, "XXX", 2025, 10, "wb"),
            (D.INF, "XXX", 2022, 80, "ilo")])
    b = D.sur_100_adultes(d, "XXX", annee_ref=2026)
    assert b.mode == "informel"
    assert b.segments == pytest.approx({"chomage": 6, "sans_protection": 43.2, "avec_protection": 10.8,
                                        "inactifs": 40})
    assert sum(b.segments.values()) == pytest.approx(100)
    assert not b.alerte                      # 60 − 54 = 6 = 60 × 10 / 100


def test_sur_100_alerte_de_coherence():
    d = _d([(D.A, "XXX", 2025, 60, "wb"), (D.E, "XXX", 2025, 54, "wb"), (D.U, "XXX", 2025, 8, "wb"),
            (D.INF, "XXX", 2022, 80, "ilo")])
    b = D.sur_100_adultes(d, "XXX", annee_ref=2026)
    assert b.ecart_coherence == pytest.approx(1.2) and b.alerte


def test_sur_100_repli_salaries_si_informel_trop_ancien():
    d = _d([(D.A, "XXX", 2025, 60, "wb"), (D.E, "XXX", 2025, 50, "wb"),
            (D.INF, "XXX", 2015, 90, "ilo"), (D.SAL, "XXX", 2025, 30, "wb")])
    b = D.sur_100_adultes(d, "XXX", annee_ref=2026)     # 11 ans > 8 ans
    assert b.mode == "salaries"
    assert b.segments["avec_protection"] == pytest.approx(15)
    assert b.segments["sans_protection"] == pytest.approx(35)
    assert D.sur_100_adultes(_d([(D.A, "XXX", 2025, 60, "wb")]), "XXX") is None


# --- Lien chômage / informel ---------------------------------------------------
def test_correlation_de_rang_et_force():
    x = pd.Series([1, 2, 3, 4, 5])
    assert D.correlation_rang(x, pd.Series([50, 40, 30, 20, 10])) == pytest.approx(-1)
    assert D.force_lien(-0.7) == "lien fort"
    assert D.force_lien(0.3) == "lien faible"
    assert D.force_lien(-0.1) == D.force_lien(float("nan")) == "pas de lien net"


def test_phrase_lien_toujours_affichee_avec_sa_force():
    assert D.phrase_lien(-0.71, 39).startswith("Lien fort : les pays où le chômage est le plus bas")
    assert "-0,71, 39 pays" in D.phrase_lien(-0.71, 39)
    assert D.phrase_lien(-0.05, 30).startswith("Pas de lien net")
    assert D.phrase_lien(-0.3, 30).startswith("Lien faible")


# --- Énergie -------------------------------------------------------------------
def test_personnes_privees_en_millions_et_phrase():
    d = _d([("EG.ELC.ACCS.ZS", "XXX", 2000, 50, "wb"), ("EG.ELC.ACCS.ZS", "XXX", 2024, 75, "wb"),
            ("SP.POP.TOTL", "XXX", 2000, 10e6, "wb"), ("SP.POP.TOTL", "XXX", 2024, 20e6, "wb")])
    p = D.personnes_privees(d, "EG.ELC.ACCS.ZS", "XXX")
    assert (p["millions_debut"], p["millions_fin"]) == pytest.approx((5, 5))
    assert ", mais 5,0 millions de personnes en sont encore privées (contre 5,0 millions en 2000)" in D.phrase_prives(p)
    d2 = d.copy()
    d2.loc[(d2.indicateur == "EG.ELC.ACCS.ZS") & (d2.annee == 2024), "valeur"] = 95
    assert ", et le nombre de personnes privées est passé de 5,0 à 1,0 millions" in \
        D.phrase_prives(D.personnes_privees(d2, "EG.ELC.ACCS.ZS", "XXX"))


# --- École ---------------------------------------------------------------------
def test_entonnoir_refuse_si_enquete_2012_ou_avant():
    lignes = [(c, "XXX", 2012, v, "wb") for c, v in (("UIS.CR.1", 60), ("UIS.CR.2", 30), ("UIS.CR.3", 15))]
    assert D.entonnoir(_d(lignes), "XXX") is None
    lignes += [(c, "XXX", 2018, v, "wb") for c, v in (("UIS.CR.1", 70), ("UIS.CR.2", 40))]
    assert D.entonnoir(_d(lignes), "XXX") is None       # lycée manquant en 2018 : même génération exigée
    lignes += [("UIS.CR.3", "XXX", 2018, 20, "wb")]
    assert D.entonnoir(_d(lignes), "XXX")["annee"] == 2018


def test_chiffre_des_ecoles_plafonne_a_100():
    c = D.chiffre_ecole(_d([("SE.PRM.CMPT.ZS", "XXX", 2024, 112.4, "wb")]), "SE.PRM.CMPT.ZS", "XXX")
    assert (c["valeur"], c["depasse_100"], c["brut"]) == (100, True, 112.4)


# --- Moyennes de groupe ----------------------------------------------------------
def test_interpolation_seulement_a_l_interieur():
    s = D.interpoler_interieur(pd.Series({2001: 10.0, 2004: 40.0}))
    assert list(s.index) == [2001, 2002, 2003, 2004] and s[2002] == pytest.approx(20)


def test_annee_masquee_sous_70_pour_cent_des_pays():
    pays = list(D.PAYS_AFRICAINS)
    lignes = [("X", p, 2010, 10.0, "wb") for p in pays]
    lignes += [("X", p, 2011, 20.0, "wb") for p in pays[:30]]          # 30 / 54 < 70 %
    m = D.moyenne_groupe_temps(_d(lignes), "X", "AFRIQUE").set_index("annee")
    assert m.loc[2010, "valeur"] == pytest.approx(10) and m.loc[2010, "n_pays"] == 54
    assert math.isnan(m.loc[2011, "valeur"]) and m.loc[2011, "n_pays"] == 30


def test_moyenne_ponderee_par_la_population():
    pays = list(D.PAYS_AFRICAINS)
    lignes = [("X", p, 2010, 10.0 if i else 100.0, "wb") for i, p in enumerate(pays)]
    lignes += [("SP.POP.TOTL", p, 2010, 1e6 if i else 53e6, "wb") for i, p in enumerate(pays)]
    d = _d(lignes)
    simple = D.moyenne_groupe_temps(d, "X", "AFRIQUE")["valeur"].iloc[0]
    pond = D.moyenne_groupe_temps(d, "X", "AFRIQUE", ponderee=True)["valeur"].iloc[0]
    assert simple == pytest.approx((100 + 53 * 10) / 54)
    assert pond == pytest.approx((100 * 53 + 10 * 53) / 106)


def test_pas_de_variation_a_travers_une_rupture():
    lignes = [(D.U, "CIV", a, 7.0, "wb") for a in range(2005, 2013)]
    lignes += [(D.U, "CIV", a, 3.0, "wb") for a in range(2013, 2026)]
    var, debut, fin = D.variation_sans_rupture(_d(lignes), D.U, "CIV")
    assert debut >= 2013 and var == 0


# --- Phrases --------------------------------------------------------------------
def test_phrase_emploi_mais_seulement_si_ecart_reel():
    d = _d([(D.A, "ZAF", 2025, 55.6, "wb"), (D.E, "ZAF", 2025, 37.6, "wb"), (D.U, "ZAF", 2025, 32.4, "wb"),
            (D.INF, "ZAF", 2025, 42.3, "ilo")])
    ph = D.phrase_emploi(d, "ZAF")
    assert "sur 100 adultes, 18 sont au chômage, et 16 travaillent sans protection sociale" in ph.texte
    assert not ph.contradiction


# --- Vraies données : Côte d'Ivoire ------------------------------------------------
@pytest.fixture(scope="module")
def vraies():
    if not FICHIER_DONNEES.exists():
        pytest.skip("données en cache absentes")
    return pd.read_csv(FICHIER_DONNEES)


def test_cote_d_ivoire_sur_100_adultes(vraies):
    b = D.sur_100_adultes(vraies, "CIV", annee_ref=2026)
    assert b.mode == "informel" and not b.alerte
    assert round(b.chomage) == 2 and round(b.sans_protection) == 60
    assert round(b.segments["inactifs"]) == 33 and round(b.segments["avec_protection"]) == 5
    ph = D.phrase_emploi(vraies, "CIV")
    assert ph.texte.startswith("Côte d'Ivoire : sur 100 adultes, 2 sont au chômage, mais 60 travaillent sans protection sociale")


def test_cote_d_ivoire_energie_et_ecole(vraies):
    ph = D.phrase_energie(vraies, "CIV")
    # Population identique : la campagne avec la campagne, puis la ville avec la ville
    # Même sens partout (deux parts d'accès), population identique : la campagne avec la campagne
    assert ("à la campagne, 48 % des habitants ont l'électricité, mais seulement 11 % cuisinent au gaz ou à "
            "l'électricité") in ph.texte
    assert "en ville, 94 % et 79 %" in ph.texte
    assert ph.choc == "À la campagne, seulement 11 habitants sur 100 cuisinent au gaz ou à l'électricité (2024)."
    ecole = D.phrase_ecole(vraies, "CIV")
    assert ecole.texte.startswith("Côte d'Ivoire : 87 enfants sur 100 vont à l'école primaire, mais 20 sur 100 "
                                  "savent lire à 10 ans (données 2019 et 2024)")
    assert "2016" not in ecole.texte                    # l'enquête (autre génération) n'est plus opposée à 2024
    assert "entre 1999 et 2008" in D.phrase_entonnoir(vraies, "CIV")
    cuisine = D.personnes_privees(vraies, "EG.CFT.ACCS.ZS", "CIV")
    assert cuisine["millions_fin"] > cuisine["millions_debut"]          # le pourcentage monte, les exclus restent
    ent = D.entonnoir(vraies, "CIV")
    assert ent["annee"] == 2016 and [round(v) for _, v in ent["niveaux"]] == [57, 28, 16]
    assert round(D.savent_lire(vraies, "CIV")["valeur"]) == 20


def test_lien_chomage_informel_sur_les_vraies_donnees(vraies):
    t = D.nuage_chomage_informel(vraies, annee_ref=2026)
    r = D.correlation_rang(t["chomage"], t["informel"])
    assert len(t) >= 30 and D.force_lien(r) == "lien fort" and r < 0


def test_generation_enquetee_selon_la_definition_unesco():
    g = D.generation_enquetee(2016)        # âge de fin + 3 à 5 ans
    assert g["fin"] == (2011, 2013) and g["entree"] == (1999, 2008)


def test_rang_africain_sens_ex_aequo_et_age():
    lignes = [("X", p, 2024, v, "wb") for p, v in zip(["CIV", "GHA", "SEN", "MLI"], [5, 2, 5, 9])]
    lignes += [("X", "NER", 2015, 1, "wb")]                 # trop ancien : exclu
    d = _d(lignes)
    bas = D.rang_africain(d, "X", "CIV", "bas", annee_ref=2026)
    assert (bas["rang"], bas["n"]) == (2, 4)                # ex aequo avec SEN, après GHA
    assert D.rang_africain(d, "X", "CIV", "haut", annee_ref=2026)["rang"] == 2   # après MLI
    assert D.rang_africain(d, "X", "NER", "bas", annee_ref=2026) is None
    texte = D.phrase_rangs([("chômage", bas), ("autre", None)])
    assert texte == "Parmi les pays africains (chiffres de moins de 5 ans) : chômage : 2e plus bas sur 4."
    assert D.ordinal(1) == "1er"


def test_rang_africain_cote_d_ivoire(vraies):
    r = D.rang_africain(vraies, "SL.UEM.TOTL.ZS", "CIV", "bas", annee_ref=2026)
    assert r["n"] >= 50 and 1 <= r["rang"] <= 15
    inf = D.rang_africain(vraies, "EMP_NIFL_SEX_RT_A", "CIV", "haut", annee_ref=2026)
    assert inf is not None and inf["rang"] <= inf["n"]
