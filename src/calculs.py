"""Calculs de base : dernière valeur, évolution, écart, phrases en langage courant.

Les phrases affichées en haut de l'écran sont calculées ici à partir des
données réelles : aucune n'est écrite à la main. Une phrase ne parle de
contradiction (« mais ») que si les données montrent vraiment un écart.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date

import pandas as pd

from src.collecte import serie
from src.config import INDICATEURS, PAIRES, PAYS_AFRICAINS

AGE_MAX_DONNEE = 5        # au-delà, la donnée est signalée comme ancienne
AGE_MAX_REPLI = 8         # au-delà, on passe à l'indicateur de repli
SEUIL_CONTRADICTION = 20  # écart minimal (en points) pour parler de contradiction


@dataclass
class Valeur:
    """Une valeur avec son année, sa source et sa nature (mesuré / estimé)."""
    indicateur: str
    valeur: float
    annee: int
    source: str
    nature: str

    @property
    def ancienne(self) -> bool:
        return date.today().year - self.annee > AGE_MAX_DONNEE


def derniere_valeur(donnees: pd.DataFrame, indicateur: str, pays: str) -> Valeur | None:
    """Dernière valeur connue d'un indicateur pour un pays, ou None."""
    s = serie(donnees, indicateur, pays).dropna()
    if s.empty:
        return None
    info = INDICATEURS[indicateur]
    return Valeur(indicateur, float(s.iloc[-1]), int(s.index[-1]), info["source"], info["nature"])


def valeur_cache(donnees: pd.DataFrame, cle_paire: str, pays: str) -> Valeur | None:
    """Valeur « ce que ça cache », avec repli si l'indicateur principal manque ou date trop."""
    paire = PAIRES[cle_paire]
    v = derniere_valeur(donnees, paire["cache"], pays)
    if "repli" in paire and (v is None or date.today().year - v.annee > AGE_MAX_REPLI):
        return derniere_valeur(donnees, paire["repli"], pays) or v
    return v


def evolution(donnees: pd.DataFrame, indicateur: str, pays: str, ans: int = 10,
              tolerance: int = 2) -> tuple[float, int, int] | None:
    """Variation (en points) sur environ `ans` années : (variation, début, fin) ou None."""
    s = serie(donnees, indicateur, pays).dropna()
    if len(s) < 2:
        return None
    fin = int(s.index[-1])
    candidates = [a for a in s.index if abs(a - (fin - ans)) <= tolerance]
    if not candidates:
        return None
    debut = min(candidates, key=lambda a: abs(a - (fin - ans)))
    return float(s[fin] - s[debut]), int(debut), fin


# ---------------------------------------------------------------------------
# Écriture des chiffres en langage courant
# ---------------------------------------------------------------------------
def sur_10(pourcentage: float) -> int:
    """Convertit un pourcentage en « X sur 10 » (borné entre 0 et 10)."""
    return int(min(10, max(0, math.floor(pourcentage / 10 + 0.5))))


def proportion(pourcentage: float, singulier: str, pluriel: str) -> tuple[str, bool]:
    """Écrit une proportion simplement et renvoie (texte, verbe_au_pluriel).

    - moins de 10 % : « 2 actifs sur 100 » (plus parlant qu'un pourcentage) ;
    - 95 % ou plus : « presque tous les habitants » ;
    - sinon : « 7 habitants sur 10 ».
    """
    p = max(0.0, min(pourcentage, 100.0))
    if p < 10:
        n = math.floor(p + 0.5)
        if n < 1:
            return f"moins de 1 {singulier} sur 100", False
        return f"{n} {singulier if n == 1 else pluriel} sur 100", n > 1
    if p >= 95:
        return f"presque tous les {pluriel}", True
    if 45 <= p < 50:
        return f"un peu moins de la moitié des {pluriel}", True
    if 50 <= p < 55:
        return f"la moitié des {pluriel}", True
    n = sur_10(p)
    return f"{n} {singulier if n == 1 else pluriel} sur 10", n > 1


def _verbe(pluriel: bool, sing: str, plur: str) -> str:
    return plur if pluriel else sing


def _annees(*valeurs: Valeur) -> str:
    annees = sorted({v.annee for v in valeurs})
    return f"(données {annees[0]})" if len(annees) == 1 else f"(données {annees[0]} et {annees[-1]})"


def ecart(donnees: pd.DataFrame, cle_paire: str, pays: str) -> float | None:
    """Écart en points : positif quand la situation est plus difficile que ne le
    laisse penser le chiffre souvent cité. Pour l'emploi, les deux chiffres n'ont
    pas la même base (actifs / personnes en emploi) : l'écart sert seulement à
    décider s'il y a contradiction, il n'est pas affiché."""
    cite = derniere_valeur(donnees, PAIRES[cle_paire]["cite"], pays)
    cache = valeur_cache(donnees, cle_paire, pays)
    if cite is None or cache is None:
        return None
    if cle_paire == "emploi":
        return cache.valeur - cite.valeur
    return min(cite.valeur, 100) - min(cache.valeur, 100)


def phrase_paire(donnees: pd.DataFrame, cle_paire: str, pays: str) -> str | None:
    """Phrase d'introduction d'une paire. None si une des deux valeurs manque."""
    cite = derniere_valeur(donnees, PAIRES[cle_paire]["cite"], pays)
    cache = valeur_cache(donnees, cle_paire, pays)
    if cite is None or cache is None:
        return None
    nom = PAYS_AFRICAINS.get(pays, pays)
    contradiction = (ecart(donnees, cle_paire, pays) or 0) >= SEUIL_CONTRADICTION
    lien = "mais" if contradiction else "et"

    if cle_paire == "emploi":
        a, pa = proportion(cite.valeur, "personne", "personnes")
        b, pb = proportion(cache.valeur, "travailleur", "travailleurs")
        if cache.indicateur == "EMP_NIFL_SEX_RT_A":
            fin = f"{b} {_verbe(pb, 'a', 'ont')} un emploi informel (non déclaré, sans protection)"
        else:
            fin = f"{b} " + _verbe(pb, "travaille à son compte ou aide sa famille",
                                   "travaillent à leur compte ou aident leur famille")
        texte = (f"{nom} : {a} qui veulent travailler {_verbe(pa, 'est', 'sont')} au chômage, "
                 f"{lien} {fin}.").replace("personne qui veulent", "personne qui veut")
    elif cle_paire == "education":
        a, pa = proportion(cite.valeur, "enfant", "enfants")
        b, pb = proportion(cache.valeur, "enfant", "enfants")
        texte = (f"{nom} : {a} {_verbe(pa, 'va', 'vont')} à l'école primaire, {lien} "
                 f"{b} {_verbe(pb, 'va', 'vont')} jusqu'à la dernière année.")
    elif cle_paire == "energie":
        a, pa = proportion(cite.valeur, "habitant", "habitants")
        b, pb = proportion(cache.valeur, "habitant", "habitants")
        texte = (f"{nom} : {a} {_verbe(pa, 'a', 'ont')} l'électricité, {lien} "
                 f"{b} {_verbe(pb, 'cuisine', 'cuisinent')} au gaz ou à l'électricité"
                 + (" ; la plupart des autres utilisent le bois ou le charbon." if contradiction else "."))
    else:
        return None
    return f"{texte} {_annees(cite, cache)}"


def tableau_resultats(donnees: pd.DataFrame, pays_liste: list[str] | None = None) -> pd.DataFrame:
    """Résultats par paire et par pays (critère d'acceptation de l'étape 4)."""
    lignes = []
    for pays in pays_liste or list(PAYS_AFRICAINS):
        for cle, paire in PAIRES.items():
            cite = derniere_valeur(donnees, paire["cite"], pays)
            cache = valeur_cache(donnees, cle, pays)
            evo_cite = evolution(donnees, paire["cite"], pays)
            evo_cache = evolution(donnees, cache.indicateur, pays) if cache else None
            lignes.append({
                "pays": pays, "paire": cle,
                "cite": cite.valeur if cite else None,
                "annee_cite": cite.annee if cite else None,
                "nature_cite": cite.nature if cite else None,
                "cite_ancienne": cite.ancienne if cite else None,
                "indicateur_cache": cache.indicateur if cache else None,
                "cache": cache.valeur if cache else None,
                "annee_cache": cache.annee if cache else None,
                "nature_cache": cache.nature if cache else None,
                "cache_ancienne": cache.ancienne if cache else None,
                "ecart": ecart(donnees, cle, pays),
                "evolution_10_ans_cite": evo_cite[0] if evo_cite else None,
                "evolution_10_ans_cache": evo_cache[0] if evo_cache else None,
                "phrase": phrase_paire(donnees, cle, pays),
            })
    return pd.DataFrame(lignes)
