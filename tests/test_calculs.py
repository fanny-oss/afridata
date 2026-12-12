import pandas as pd
from src.calculs import (derniere_valeur, ecart, evolution, phrase_paire, proportion,
                         sur_10, valeur_cache)


def _d(lignes):
    return pd.DataFrame(lignes, columns=["indicateur", "pays", "annee", "valeur", "source"])


def test_sur_10_arrondi_et_bornes():
    assert (sur_10(69.4), sur_10(65), sur_10(64.9), sur_10(-3), sur_10(130)) == (7, 7, 6, 0, 10)


def test_proportion_formats_et_accords():
    assert proportion(2.3, "actif", "actifs") == ("2 actifs sur 100", True)
    assert proportion(48, "habitant", "habitants") == ("un peu moins de la moitié des habitants", True)
    assert proportion(1.2, "habitant", "habitants") == ("1 habitant sur 100", False)
    assert proportion(0.3, "habitant", "habitants") == ("moins de 1 habitant sur 100", False)
    assert proportion(12, "travailleur", "travailleurs") == ("1 travailleur sur 10", False)
    assert proportion(97.5, "enfant", "enfants") == ("presque tous les enfants", True)


def test_derniere_valeur(mini_donnees):
    v = derniere_valeur(mini_donnees, "SL.UEM.TOTL.ZS", "CIV")
    assert (v.annee, v.valeur, v.nature) == (2020, 3, "estimé")
    assert derniere_valeur(mini_donnees, "SL.UEM.TOTL.ZS", "GHA") is None


def test_evolution_10_ans(mini_donnees):
    assert evolution(mini_donnees, "SL.EMP.VULN.ZS", "CIV") == (-5.0, 2010, 2020)


def test_repli_sur_emploi_vulnerable_si_informel_absent(mini_donnees):
    assert valeur_cache(mini_donnees, "emploi", "CIV").indicateur == "SL.EMP.VULN.ZS"


def test_informel_prioritaire_quand_recent(mini_donnees):
    d = pd.concat([mini_donnees, _d([("EMP_NIFL_SEX_RT_A", "CIV", 2022, 92.1, "ilo")])])
    assert valeur_cache(d, "emploi", "CIV").indicateur == "EMP_NIFL_SEX_RT_A"
    assert "9 travailleurs sur 10 ont un emploi informel" in phrase_paire(d, "emploi", "CIV")


def test_phrases_avec_contradiction(mini_donnees):
    emploi = phrase_paire(mini_donnees, "emploi", "CIV")
    assert emploi.startswith("Côte d'Ivoire : 3 personnes sur 100 qui veulent travailler sont au chômage, mais 8 travailleurs")
    energie = phrase_paire(mini_donnees, "energie", "CIV")
    assert "mais un peu moins de la moitié des habitants cuisinent" in energie and "bois" in energie


def test_pas_de_mais_sans_contradiction():
    # Cas réel de l'Afrique du Sud : chômage élevé, peu de travail indépendant
    d = _d([("SL.UEM.TOTL.ZS", "ZAF", 2025, 32.4, "wb"), ("SL.EMP.VULN.ZS", "ZAF", 2025, 11.7, "wb")])
    texte = phrase_paire(d, "emploi", "ZAF")
    assert ", et 1 travailleur sur 10 travaille à son compte" in texte
    assert ecart(d, "emploi", "ZAF") < 0
    # Cas réel du Ghana : presque tous scolarisés et presque tous terminent
    d = _d([("AFD.SCOLARISES", "GHA", 2024, 95.2, "calcul"), ("SE.PRM.CMPT.ZS", "GHA", 2024, 97.5, "wb")])
    assert "presque tous les enfants vont à l'école primaire, et presque tous" in phrase_paire(d, "education", "GHA")


def test_phrase_absente_si_donnee_manquante(mini_donnees):
    assert phrase_paire(mini_donnees, "emploi", "GHA") is None
