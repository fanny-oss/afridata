"""Identité visuelle d'AfriData : « Papier et sapin ».

De la même famille que le site « Habib Fanny — Économie & Data » : papier crème,
vert sapin profond, accent terre cuite, titres Manrope serrés, mot clé en Georgia
italique, sections numérotées, bandeau de thèmes, étiquettes flottantes.

Ce module ne calcule rien : il met en forme. Il fournit
- les couleurs (clair / sombre), vérifiées pour le contraste du texte (≥ 4,5:1,
  ou ≥ 3:1 pour les très grands titres en terre cuite) ;
- la feuille de style injectée dans la page ;
- les composants HTML (en-tête, titres de section, bandeau, cartes « ce qu'on cite /
  ce que ça cache », pictogrammes « X sur 10 », étiquettes mesuré / estimé / ancien) ;
- le thème des graphiques Plotly.

Polices : Manrope (titres), DM Sans (texte), Georgia italique (accents), chargées
depuis Google Fonts avec une pile de repli système si le réseau est lent ou coupé.
"""

from __future__ import annotations

import html
import re

from src.calculs import sur_10

# ---------------------------------------------------------------------------
# Couleurs. Contrastes WCAG vérifiés (texte) :
#   clair : sapin/papier 11,2 ; gris/papier 5,5 ; gris/papier vert 5,0 ;
#           blanc/sapin 12,1 ; sauge/sapin 7,8 ; sapin/terre cuite claire 4,6 ;
#           terre cuite foncée/papier 4,7 ; grand titre terre cuite/papier 3,4 (≥ 24 px).
#   sombre : texte/fond 15,1 ; gris/fond 7,9 ; blanc/panneau 8,9 ; terre cuite/fond 6,1.
# ---------------------------------------------------------------------------
JETONS = {
    "clair": {
        "fond": "#F7F6F0", "fond2": "#EBECE4", "carte": "#FFFFFF", "bord": "#D9DDD3",
        "encre": "#183C35", "encre2": "#5C675E",
        "sapin": "#183C35", "sur_sapin": "#FFFFFF", "sapin_texte": "#C5D3CC",
        "terre": "#D5653D", "terre_texte": "#B4512C", "terre_claire": "#E8875F",
        "panneau_cite": "#EBECE4", "bord_cite": "#EBECE4",
        "plein_cite": "#5C675E", "vide_cite": "#CDD2C7",
        "plein_cache": "#E8875F", "vide_cache": "rgba(255,255,255,.16)",
        "crise": "#A8381C", "crise_fond": "rgba(168,56,28,.09)",
        "accent": "#183C35", "ancien_fond": "#F8E3D8", "ancien_texte": "#8E3B1D",
        "grille": "rgba(24,60,53,.09)", "ombre": "0 10px 30px rgba(24,60,53,.10)",
    },
    "sombre": {
        "fond": "#0F1D1A", "fond2": "#142622", "carte": "#132420", "bord": "#2B4039",
        "encre": "#EEF0E8", "encre2": "#A7B2A9",
        "sapin": "#1F5246", "sur_sapin": "#FFFFFF", "sapin_texte": "#C5D3CC",
        "terre": "#E8875F", "terre_texte": "#E57C55", "terre_claire": "#F09A74",
        "panneau_cite": "#1B2E29", "bord_cite": "#34504A",
        "plein_cite": "#C5D3CC", "vide_cite": "#3A524B",
        "plein_cache": "#F4A07C", "vide_cache": "rgba(255,255,255,.16)",
        "crise": "#F08A6B", "crise_fond": "rgba(240,138,107,.12)",
        "accent": "#8FD0B8", "ancien_fond": "#3A2A1E", "ancien_texte": "#F4B08F",
        "grille": "rgba(238,240,232,.09)", "ombre": "0 10px 30px rgba(0,0,0,.35)",
    },
}

# Couleurs des données : une couleur fixe par rôle, jamais par rang. Jeux validés avec
# scripts/validate_palette.js du skill dataviz (barres adjacentes ET toutes paires ; les
# écarts daltoniens de 6 à 8 sont permis car le nom est écrit à côté de chaque barre) :
# Les comparaisons ne montrent que trois rôles : pays choisi, BRICS, pays à revenu élevé.
#   clair  #1f8a70, #5b6fd6, #a94fa0 sur #f7f6f0 : ALL CHECKS PASS (toutes paires)
#   sombre #0aac8a, #6b8af0, #d46bc0 sur #0f1d1a : ALL CHECKS PASS (toutes paires)
SERIES = {
    "clair": {"pays": "#1f8a70", "BRICS": "#5b6fd6",
              "REVENU_ELEVE": "#a94fa0", "voisin": "#AEB4AA", "cite": "#7d877f",
              "informel": "#5b6fd6"},
    "sombre": {"pays": "#0aac8a", "BRICS": "#6b8af0",
               "REVENU_ELEVE": "#d46bc0", "voisin": "#5a6b64", "cite": "#9aa69d",
               "informel": "#6b8af0"},
}
# Rampe séquentielle verte (carte) : clair = du pâle au sapin ; sombre = l'inverse.
RAMPE = {
    "clair": [[0, "#e3efe9"], [.35, "#9cc9b7"], [.7, "#2f7d68"], [1, "#123c33"]],
    "sombre": [[0, "#1a3330"], [.4, "#2a6b5a"], [.75, "#5fb396"], [1, "#c6eadb"]],
}

POLICE_TEXTE = "'DM Sans', Inter, system-ui, -apple-system, 'Segoe UI', Roboto, 'Noto Sans', sans-serif"
POLICE_TITRE = "Manrope, Inter, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
POLICE_ITALIQUE = "Georgia, 'Times New Roman', serif"


def mode(theme_type: str | None) -> str:
    return "sombre" if theme_type == "dark" else "clair"


# ---------------------------------------------------------------------------
# Feuille de style
# ---------------------------------------------------------------------------
def css(m: str) -> str:
    t = JETONS[m]
    variables = ";".join(f"--{k.replace('_', '-')}: {v}" for k, v in t.items())
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=Manrope:wght@500;600;700&display=swap');
:root {{ {variables}; --titre: {POLICE_TITRE}; --texte: {POLICE_TEXTE}; --italique: {POLICE_ITALIQUE}; }}
.block-container {{ padding-top: 1rem; padding-bottom: 2rem; max-width: 1040px; }}
[data-testid="stHeaderActionElements"] {{ display: none !important; }}
h2, h3, .marque, .hero-titre, .val, .sec-titre {{ font-family: var(--titre) !important; }}
h3 {{ font-weight: 600 !important; font-size: 1.15rem !important; letter-spacing: -.02em; color: var(--encre); }}
.it {{ font-family: var(--italique); font-style: italic; font-weight: 400; color: var(--terre); letter-spacing: -.01em; }}

/* Marque */
.marque {{ display: flex; align-items: baseline; gap: .75rem; flex-wrap: wrap; margin: 0; }}
.marque b {{ font-weight: 700; font-size: 1.35rem; letter-spacing: -.04em; color: var(--encre); }}
.marque b sup {{ color: var(--terre); font-size: .7em; margin-left: 1px; }}
.marque span {{ color: var(--encre2); font-size: .9rem; font-family: var(--texte); }}

/* Sourcils numérotés : « 01 — L'ESSENTIEL » */
.sourcil {{ display: flex; align-items: center; gap: .55rem; font-family: var(--texte); font-size: .72rem; font-weight: 600;
            text-transform: uppercase; letter-spacing: .14em; color: var(--encre2); margin: 0 0 .9rem; }}
.sourcil::before {{ content: ""; width: 7px; height: 7px; border-radius: 50%; background: var(--terre); flex: none; }}
.sec-titre {{ font-weight: 500; font-size: clamp(2rem, 7.5vw, 2.9rem); line-height: 1.02; letter-spacing: -.045em;
              color: var(--encre); margin: 0 0 .9rem; }}
.sec-titre .it {{ display: block; letter-spacing: -.02em; }}

/* Sections pleine largeur sur fond vert-gris */
div[class*="st-key-sec_alt"] {{ background: var(--fond2); box-shadow: 0 0 0 100vmax var(--fond2); clip-path: inset(0 -100vmax);
     padding: 2.6rem 0 2rem; margin: 2rem 0 0; }}
div[class*="st-key-sec_plain"] {{ padding: 2.6rem 0 1rem; }}

/* En-tête du pays */
.hero {{ display: grid; gap: 1.6rem; align-items: center; padding: 1.4rem 0 1.6rem; }}
@media (min-width: 760px) {{ .hero {{ grid-template-columns: 1.25fr 1fr; }} }}
.hero-titre {{ font-weight: 500; font-size: clamp(2.6rem, 11vw, 4.3rem); line-height: .98; letter-spacing: -.055em;
               color: var(--encre); margin: 0 0 1.1rem; animation: lever .6s ease-out both; }}
.hero-titre .it {{ display: block; font-size: .95em; letter-spacing: -.03em; }}
.hero-choc {{ font-family: var(--texte); font-size: 1.18rem; line-height: 1.5; color: var(--encre); margin: 0 0 .5rem; max-width: 46ch; }}
.hero-choc strong {{ font-weight: 700; }}
.hero-cite {{ font-size: 1rem; line-height: 1.5; color: var(--encre2); margin: 0 0 .5rem; max-width: 50ch; }}
.hero-note {{ font-size: .72rem; font-weight: 600; letter-spacing: .12em; text-transform: uppercase; color: var(--encre2); margin: 1.1rem 0 0; }}
.actions {{ display: flex; flex-wrap: wrap; gap: .9rem 1.4rem; align-items: center; margin: 1.3rem 0 0; }}
.actions a {{ text-decoration: none !important; font-family: var(--texte); font-weight: 600; font-size: .95rem; }}
.btn-plein {{ background: var(--sapin); color: var(--sur-sapin) !important; padding: .85rem 1.35rem; border-radius: 10px;
              min-height: 48px; display: inline-flex; align-items: center; gap: .7rem; }}
.btn-lien {{ color: var(--encre) !important; border-bottom: 1px solid var(--bord); padding: .3rem 0; }}
.btn-plein:focus-visible, .btn-lien:focus-visible {{ outline: 2px solid var(--terre); outline-offset: 3px; }}

/* Visuel de l'en-tête : cercle fin + étiquettes flottantes */
.visuel {{ position: relative; min-height: 300px; display: grid; place-items: center; }}
.cercle {{ width: min(280px, 74vw); aspect-ratio: 1; border-radius: 50%; border: 1px solid var(--bord);
           display: grid; place-content: center; text-align: center; position: relative; background: var(--carte); }}
.cercle::after {{ content: ""; position: absolute; inset: -16px; border-radius: 50%; border: 1px solid var(--bord); opacity: .7; }}
.cercle .grand {{ font-family: var(--italique); font-style: italic; font-size: 4.2rem; line-height: 1; color: var(--terre); }}
.cercle .grand small {{ font-size: .38em; color: var(--encre); margin-left: .2rem; }}
.cercle .petit {{ font-size: .95rem; line-height: 1.35; color: var(--encre); max-width: 13rem; margin: .5rem auto 0; }}
.flottante {{ position: absolute; display: inline-flex; align-items: center; gap: .5rem; background: var(--carte); color: var(--encre);
              border: 1px solid var(--bord); border-radius: 8px; padding: .5rem .75rem; font-size: .82rem; line-height: 1.25;
              box-shadow: var(--ombre); max-width: 15rem; }}
.flottante b {{ font-family: var(--titre); font-weight: 700; font-size: 1rem; }}
.flottante svg {{ width: 18px; height: 18px; flex: none; fill: none; stroke: var(--terre); stroke-width: 2.2; }}
.flottante.f1 {{ top: 4%; left: 0; transform: rotate(-4deg); }}
.flottante.f2 {{ bottom: 4%; right: 0; transform: rotate(3deg); background: var(--sapin); color: var(--sur-sapin); border-color: var(--sapin); }}
.flottante.f2 svg {{ stroke: var(--plein-cache); }}
.main-note {{ position: absolute; top: -6px; right: 2%; font-family: var(--italique); font-style: italic; font-size: 1.05rem;
              color: var(--encre); transform: rotate(-6deg); max-width: 9rem; line-height: 1.15; text-align: right; }}

/* Bandeau des thèmes */
.bandeau {{ background: var(--sapin); box-shadow: 0 0 0 100vmax var(--sapin); clip-path: inset(0 -100vmax); color: var(--sur-sapin);
            display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: .7rem 1rem; padding: 1.25rem 0;
            font-size: .74rem; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; }}
.bandeau .etoile {{ color: var(--terre-claire); font-size: 1.15rem; line-height: 1; }}

/* Carte d'une paire */
div[class*="st-key-paire_"] {{ background: var(--carte); border: 1px solid var(--bord); border-radius: 18px; padding: 1.15rem 1rem 1rem; gap: .2rem; }}
.sujet {{ display: inline-flex; align-items: center; gap: .5rem; font-family: var(--titre); font-weight: 600;
          font-size: 1.35rem; letter-spacing: -.03em; color: var(--encre); margin-bottom: .45rem; }}
.sujet svg {{ width: 20px; height: 20px; fill: var(--terre); }}
.phrase {{ font-size: 1.05rem; line-height: 1.55; margin: 0 0 .9rem; color: var(--encre); }}
.phrase small {{ color: var(--encre2); font-size: .82rem; white-space: nowrap; }}
.duo {{ display: grid; gap: .6rem; }}
@media (min-width: 640px) {{ .duo {{ grid-template-columns: 1fr 1fr; }} }}
.ligne {{ border-radius: 14px; padding: .85rem .9rem .8rem; margin: 0; }}
.ligne-cite {{ background: var(--panneau-cite); box-shadow: inset 0 0 0 1px var(--bord-cite); }}
.ligne-cache {{ background: var(--sapin); color: var(--sur-sapin); }}
.ligne-titre {{ font-size: .7rem; font-weight: 600; letter-spacing: .13em; text-transform: uppercase; margin-bottom: .3rem; }}
.ligne-cite .ligne-titre {{ color: var(--encre2); }}
.ligne-cache .ligne-titre {{ color: var(--sapin-texte); }}
.ligne-chiffres {{ display: flex; flex-direction: column; gap: .1rem; margin-bottom: .5rem; }}
.val {{ font-weight: 600; font-size: 2.3rem; line-height: 1.02; letter-spacing: -.045em; font-variant-numeric: tabular-nums; }}
.prop {{ font-size: 1.02rem; font-weight: 700; min-height: 1.45em; }}
.pictos {{ display: block; width: 100%; max-width: 330px; height: auto; margin: .1rem 0 .5rem; }}
.pictos .rempli {{ animation: remplir .45s ease-out both; }}
.ligne-pied {{ font-size: .86rem; display: flex; flex-wrap: wrap; align-items: center; gap: .35rem; }}
.ligne-cite .ligne-pied {{ color: var(--encre2); }}
.ligne-cache .ligne-pied {{ color: var(--sapin-texte); }}
.vide {{ font-size: .95rem; opacity: .9; margin: .2rem 0 .3rem; }}
div[class*="st-key-paire_"] [data-testid="stButton"] {{ margin-top: .7rem; }}
div[class*="st-key-paire_"] button {{ min-height: 48px; border-radius: 10px; border: 1px solid var(--encre); color: var(--encre);
     background: transparent; font-weight: 600; }}
div[class*="st-key-paire_"] button:hover {{ background: var(--sapin); color: var(--sur-sapin); border-color: var(--sapin); }}

/* Étiquettes qu'on touche pour les comprendre */
details.etiq {{ display: inline-block; position: relative; }}
details.etiq summary {{ list-style: none; cursor: pointer; font-size: .74rem; font-weight: 600; padding: 1px 9px;
     border-radius: 99px; border: 1px solid currentColor; line-height: 1.55; }}
details.etiq summary::-webkit-details-marker {{ display: none; }}
details.etiq.estime summary {{ border-style: dashed; }}
details.etiq.ancien summary {{ background: var(--ancien-fond); color: var(--ancien-texte); border-color: transparent; }}
details.etiq[open] summary {{ background: var(--encre); color: var(--fond); border-color: var(--encre); }}
details.etiq .bulle {{ display: block; position: absolute; z-index: 5; left: 0; top: calc(100% + 6px); width: 15rem;
     max-width: 70vw; background: var(--encre); color: var(--fond); padding: .55rem .7rem; border-radius: 10px;
     font-size: .84rem; line-height: 1.4; box-shadow: var(--ombre); }}
summary:focus-visible {{ outline: 2px solid var(--terre); outline-offset: 2px; }}

/* Pastilles (sujets, scénario, couleur de la carte) : active = sapin plein */
[data-testid="stButtonGroup"] button {{ border-radius: 99px !important; min-height: 44px; font-weight: 600; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] {{ background: var(--sapin) !important; color: var(--sur-sapin) !important;
     border-color: var(--sapin) !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] * {{ color: var(--sur-sapin) !important; }}
div[class*="st-key-sujet"] [role="radiogroup"] {{ gap: .5rem; }}

/* Guidage */
p.guide {{ font-size: 1rem; line-height: 1.5; color: var(--encre); margin: 0 0 1rem; max-width: 62ch; }}
p.guide::before {{ content: "✳"; color: var(--terre); margin-right: .45rem; }}

/* Phrase à citer */
div[class*="st-key-citer_"] {{ background: var(--sapin); border-radius: 18px; padding: 1.2rem 1.1rem 1rem; gap: .35rem; margin-top: .6rem; }}
div[class*="st-key-citer_"] .titre-citer {{ color: var(--sapin-texte); font-size: .72rem; font-weight: 600; letter-spacing: .14em;
     text-transform: uppercase; margin: 0; display: flex; align-items: center; gap: .5rem; }}
div[class*="st-key-citer_"] .titre-citer::before {{ content: "“"; font-family: var(--italique); font-size: 2.8rem; line-height: .4;
     color: var(--plein-cache); transform: translateY(.45rem); letter-spacing: 0; }}
div[class*="st-key-citer_"] pre, div[class*="st-key-citer_"] code {{ background: transparent !important; color: var(--sur-sapin) !important;
     font-family: var(--texte) !important; font-size: 1.06rem !important; line-height: 1.55 !important; }}
div[class*="st-key-citer_"] [data-testid="stCode"] > div, div[class*="st-key-citer_"] pre {{ background: transparent !important; padding-left: 0 !important; }}
div[class*="st-key-citer_"] .aide-citer {{ color: var(--sapin-texte); font-size: .84rem; margin: 0 0 .2rem; }}
[data-testid="stCode"] [data-testid="stElementToolbarButton"], [data-testid="stCode"] > div:last-child,
[data-testid="stCode"] > div:last-child > div {{ opacity: 1 !important; visibility: visible !important; }}
div[class*="st-key-citer_"] [data-testid="stCode"] > div:last-child,
div[class*="st-key-citer_"] [data-testid="stCode"] > div:last-child > div {{ position: static !important; display: flex; width: 100% !important;
     justify-content: flex-start; padding: 0 !important; margin: .5rem 0 0; transform: none !important;
     background: transparent !important; box-shadow: none !important; border: 0 !important; }}
div[class*="st-key-citer_"] [data-testid="stElementToolbarButton"],
div[class*="st-key-citer_"] [data-testid="stElementToolbarButton"] .stTooltipHoverTarget {{ width: 100% !important;
     background: transparent !important; box-shadow: none !important; border: 0 !important; }}
div[class*="st-key-citer_"] button[aria-label="Copy to clipboard"] {{ width: 100% !important; min-height: 48px !important; height: 48px !important;
     justify-content: center; padding: .45rem .9rem !important; border-radius: 10px !important; gap: .45rem; display: inline-flex;
     align-items: center; background: var(--terre-claire) !important; color: #183C35 !important; font-weight: 700; font-family: var(--texte); }}
div[class*="st-key-citer_"] button[aria-label="Copy to clipboard"]::after {{ content: "Copier la phrase"; font-size: 1.02rem; }}
.sources-citer {{ color: var(--sapin-texte); font-size: .86rem; margin: 0; }}

/* Entonnoir, tuiles, encadrés, légende, FAQ */
.entonnoir {{ background: var(--carte); border: 1px solid var(--bord); border-radius: 16px; padding: 1rem 1rem .9rem; margin: .4rem 0 .8rem; }}
.ent-tete {{ font-family: var(--titre); font-weight: 600; font-size: 1.15rem; letter-spacing: -.02em; margin-bottom: .6rem; }}
.ent-ligne {{ display: flex; align-items: center; gap: .6rem; margin: .45rem 0; font-size: .98rem; }}
.ent-ligne span {{ white-space: nowrap; }}
.ent-barre {{ background: var(--sapin); color: var(--sur-sapin); border-radius: 6px; min-height: 40px; display: flex;
              align-items: center; justify-content: flex-end; padding: 0 .6rem; flex: none; max-width: 62%; }}
.ent-barre b {{ font-family: var(--titre); font-size: 1.2rem; }}
.ent-bandeau {{ margin-top: .7rem; font-size: .82rem; color: var(--encre2); border-top: 1px solid var(--bord); padding-top: .5rem; }}
.tuiles {{ display: grid; gap: .6rem; margin: .4rem 0 .8rem; }}
@media (min-width: 640px) {{ .tuiles {{ grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }} }}
.tuile {{ background: var(--carte); border: 1px solid var(--bord); border-radius: 14px; padding: .8rem .9rem; }}
.tuile.legere {{ background: transparent; border-style: dashed; }}
.tuile-titre {{ font-size: .7rem; font-weight: 600; letter-spacing: .13em; text-transform: uppercase; color: var(--encre2); }}
.tuile-val {{ font-family: var(--titre); font-weight: 600; font-size: 1.9rem; letter-spacing: -.04em; line-height: 1.15; margin: .2rem 0; }}
.tuile-val .fl {{ color: var(--terre-texte); font-size: .8em; margin: 0 .25rem; }}
.tuile-detail {{ font-size: .88rem; color: var(--encre2); line-height: 1.45; }}
.encadre {{ border: 1px solid var(--bord); border-left: 3px solid var(--terre); background: var(--carte); border-radius: 0 14px 14px 0;
            padding: .85rem 1rem; margin: .6rem 0 1rem; }}
.encadre-titre {{ font-family: var(--titre); font-weight: 600; font-size: 1.1rem; letter-spacing: -.02em; margin-bottom: .3rem; }}
.encadre ul {{ margin: 0; padding-left: 1.1rem; }} .encadre li {{ margin: .25rem 0; line-height: 1.5; }}
.legende {{ display: flex; flex-wrap: wrap; gap: .4rem 1rem; font-size: .86rem; margin: .2rem 0 .6rem; color: var(--encre); }}
.legende span {{ display: inline-flex; align-items: center; gap: .4rem; }}
.legende i {{ display: inline-block; width: 18px; height: 4px; border-radius: 2px; }}
.legende i.fin {{ height: 2px; }}
.lien-phrase {{ font-size: 1.02rem; line-height: 1.5; margin: .2rem 0 .4rem; }}
.sante {{ font-size: .92rem; color: var(--encre); background: var(--crise-fond); border-radius: 10px; padding: .6rem .8rem; margin: .4rem 0 .8rem; }}
.rangs {{ font-size: .95rem; color: var(--encre); background: var(--carte); border: 1px solid var(--bord);
          border-radius: 10px; padding: .5rem .75rem; margin: .1rem 0 .8rem; }}
.rupture {{ font-size: .86rem; color: var(--encre2); }}
h4.petit-titre {{ font-family: var(--titre) !important; font-weight: 600 !important; font-size: 1rem !important; margin: .4rem 0 0 !important;
     letter-spacing: -.01em; color: var(--encre); padding: 0 !important; }}

/* Petites phrases et légendes */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: var(--encre2) !important; opacity: 1 !important; }}
.avertissement {{ font-size: .88rem; color: var(--encre2); line-height: 1.5; }}
.avertissement b {{ color: var(--encre); }}
.tendance {{ font-size: 1.05rem; margin: .1rem 0 .5rem; }}
.tendance b {{ font-weight: 700; }}
.avis-crise {{ border-left: 3px solid var(--crise); background: var(--crise-fond); border-radius: 0 12px 12px 0;
     padding: .7rem .9rem; font-size: .93rem; line-height: 1.5; margin: .2rem 0 .8rem; }}
.complement {{ background: var(--carte); border: 1px solid var(--bord); border-radius: 12px; padding: .7rem .9rem; margin: .4rem 0; font-size: .96rem; }}
.complement .def {{ color: var(--encre2); font-size: .88rem; }}
.pied {{ color: var(--encre2); font-size: .84rem; line-height: 1.55; border-top: 1px solid var(--bord); padding-top: .9rem; margin-top: 1.2rem; }}
[data-testid="stExpander"] details {{ border-radius: 12px; border-color: var(--bord); background: var(--carte); }}

@keyframes lever {{ from {{ opacity: 0; transform: translateY(8px); }} }}
@keyframes remplir {{ from {{ opacity: .15; }} }}
@media (prefers-reduced-motion: reduce) {{
  .hero-titre, .pictos .rempli {{ animation: none !important; }}
}}
@media (max-width: 640px) {{
  .block-container {{ padding-left: 1.1rem; padding-right: 1.1rem; }}
  div[class*="st-key-paire_"] {{ padding: 1rem .85rem .85rem; }}
  .val {{ font-size: 2.1rem; }}
  .visuel {{ min-height: 300px; }}
  .main-note {{ top: -18px; font-size: .95rem; }}
  .flottante.f1 {{ top: 12%; }}
  .cercle {{ width: min(230px, 62vw); }}
  .cercle .grand {{ font-size: 3.6rem; }}
  .bandeau {{ justify-content: flex-start; }}
}}
</style>
"""


# ---------------------------------------------------------------------------
# Pictogrammes « X sur 10 »
# ---------------------------------------------------------------------------
FORMES = {
    # silhouette d'adulte
    "personne": '<circle cx="12" cy="5.2" r="4"/><path d="M4 24v-6.2C4 13.5 7.6 11 12 11s8 2.5 8 6.8V24z"/>',
    # silhouette d'enfant avec cartable
    "enfant": '<circle cx="11" cy="8.6" r="3.4"/><path d="M5.5 24v-5c0-3.3 2.4-5.3 5.5-5.3s5.5 2 5.5 5.3v5z"/>'
              '<rect x="16.2" y="15" width="3.6" height="6.4" rx="1.2"/>',
    # maison
    "maison": '<path d="M12 2.5 1.5 11.3H4.2V24h5.9v-6.6h3.8V24h5.9V11.3h2.7z"/>',
}
ICONES_SUJET = {"emploi": "personne", "education": "enfant", "energie": "maison"}


def pictos(pourcentage: float, forme: str, plein: str, vide: str, etiquette: str) -> str:
    """Rangée de 10 pictogrammes, remplis par silhouettes entières (arrondi au plus proche,
    comme « X sur 10 »). Sous 5 %, aucune n'est remplie : le texte dit « 2 sur 100 »."""
    p = max(0.0, min(float(pourcentage), 100.0))
    n = sur_10(p)
    taille, pas = 24, 28
    dessin = FORMES[forme]
    icones = "".join(
        f'<g transform="translate({i * pas} 0)" fill="{plein if i < n else vide}"'
        + (f' class="rempli" style="animation-delay:{.04 * i:.2f}s"' if i < n else "") + f">{dessin}</g>"
        for i in range(10))
    return (f'<svg class="pictos" viewBox="0 0 {9 * pas + taille} 24" role="img" aria-label="{html.escape(etiquette)}">'
            f"{icones}</svg>")


def icone_sujet(cle: str) -> str:
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{FORMES[ICONES_SUJET[cle]]}</svg>'


# ---------------------------------------------------------------------------
# Étiquettes mesuré / estimé / ancien (on les touche pour lire l'explication)
# ---------------------------------------------------------------------------
def etiquette(valeur) -> str:
    if valeur is None:
        return ""
    if valeur.nature == "mesuré":
        h = ('<details class="etiq mesure"><summary>mesuré</summary>'
             '<span class="bulle">Chiffre issu d\'une enquête ou d\'un recensement.</span></details>')
    else:
        h = ('<details class="etiq estime"><summary>estimé</summary>'
             '<span class="bulle">Chiffre calculé par un modèle quand la mesure manque.</span></details>')
    if valeur.ancienne:
        h += ('<details class="etiq ancien"><summary>ancien</summary>'
              f'<span class="bulle">Mesure de {valeur.annee} : elle a plus de 5 ans, la situation a pu changer.</span></details>')
    return h


# ---------------------------------------------------------------------------
# Titres de section, bandeau
# ---------------------------------------------------------------------------
def titre_section(numero: str, sourcil: str, titre: str, italique: str) -> str:
    """« 01 — L'ESSENTIEL » puis un titre en deux temps, le second en italique terre cuite."""
    return (f'<div class="sourcil">{numero} — {html.escape(sourcil)}</div>'
            f'<h2 class="sec-titre">{html.escape(titre)} <span class="it">{html.escape(italique)}</span></h2>')


def bandeau(elements: list[str]) -> str:
    etoile = '<span class="etoile" aria-hidden="true">✳</span>'
    return '<div class="bandeau">' + etoile.join(f"<span>{html.escape(e)}</span>" for e in elements) + "</div>"


# ---------------------------------------------------------------------------
# En-tête et cartes
# ---------------------------------------------------------------------------
_ANNEES = re.compile(r"\s*\(((?:données|enquête)[^()]*)\)\.?\s*$")
_FLECHE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 18 18 6M9 6h9v9"/></svg>'
_BARRES = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 20V12M12 20V5M19 20v-9"/></svg>'


def decouper_phrase(phrase: str, pays: str) -> tuple[str, str]:
    """Sépare « Pays : texte (données …) » en (texte, « données … »). Mise en forme seulement."""
    texte = phrase.split(" : ", 1)[1] if phrase.startswith(f"{pays} : ") else phrase
    m = _ANNEES.search(texte)
    annees = m.group(1) if m else ""
    texte = _ANNEES.sub("", texte)
    if annees and not texte.endswith("."):
        texte += "."
    return texte[:1].upper() + texte[1:], annees


def hero(nom_pays: str, choc: str | None, contexte: str = "", note: str = "", grand: str = "",
         grand_unite: str = "", petit: str = "", etiq_cite: tuple | None = None,
         etiq_cache: tuple | None = None) -> str:
    """En-tête : « Pays. Ce qu'on cite. Ce que ça cache. », la phrase-choc calculée
    (src/indicateurs_derives.py) et un visuel avec les deux chiffres-clés.
    etiq_* = (libellé, valeur affichée, année)."""
    titre = (f'<h1 class="hero-titre">{html.escape(nom_pays)}.<br>Ce qu\'on cite.'
             f'<span class="it">Ce que ça cache.</span></h1>')
    if choc:
        corps = (f'<p class="hero-choc"><strong>{html.escape(choc)}</strong></p>'
                 + (f'<p class="hero-cite">{html.escape(contexte)}</p>' if contexte else ""))
    else:
        corps = '<p class="hero-choc">Pas assez de données récentes pour résumer ce pays en une phrase.</p>'
    actions = ('<div class="actions"><a class="btn-plein" href="#detail">Comprendre en détail'
               ' <span aria-hidden="true">↘</span></a>'
               '<a class="btn-lien" href="#evolution">Voir l\'évolution depuis 2000 ↓</a>'
               '<a class="btn-lien" href="#choisir">Choisir un autre pays ↑</a></div>')
    sourcil = f'<div class="sourcil">{html.escape(note) if note else "AfriData"}</div>'
    gauche = f"<div>{sourcil}{titre}{corps}{actions}</div>"
    visuel = ""
    if grand:
        def etiq(classe, icone, e):
            return (f'<span class="flottante {classe}">{icone}<span>{html.escape(e[0])}<br><b>{html.escape(e[1])}</b>'
                    f' en {e[2]}</span></span>') if e else ""
        visuel = (f'<div class="visuel" aria-hidden="true"><span class="main-note">Derrière chaque chiffre, des gens.</span>'
                  f'<div class="cercle"><div class="grand">{html.escape(grand)}<small>{html.escape(grand_unite)}</small></div>'
                  f'<div class="petit">{html.escape(petit)}</div></div>'
                  + etiq("f1", _BARRES, etiq_cite) + etiq("f2", _FLECHE, etiq_cache) + "</div>")
    return f'<section class="hero">{gauche}{visuel}</section>'


def entonnoir_html(niveaux: list[tuple[str, float]], annee: int) -> str:
    """Entonnoir « Sur 100 jeunes » : une barre par niveau, largeur = part des jeunes."""
    lignes = "".join(
        f'<div class="ent-ligne"><div class="ent-barre" style="width:{max(v, 3):.1f}%"><b>{v:.0f}</b></div>'
        f'<span>ont fini {html.escape(nom)}</span></div>' for nom, v in niveaux)
    return ('<div class="entonnoir" role="img" aria-label="Sur 100 jeunes : '
            + ", ".join(f"{v:.0f} ont fini {n}" for n, v in niveaux) + f' (enquête {annee})">'
            f'<div class="ent-tete">Sur 100 jeunes</div>{lignes}'
            f'<div class="ent-bandeau">Mesuré en {annee} par une enquête auprès des ménages, '
            f'dernière enquête disponible.</div></div>')


def tuile(titre: str, valeur: str, detail: str, classe: str = "") -> str:
    return (f'<div class="tuile {classe}"><div class="tuile-titre">{html.escape(titre)}</div>'
            f'<div class="tuile-val">{valeur}</div><div class="tuile-detail">{detail}</div></div>')


def encadre(titre: str, points: list[str]) -> str:
    return (f'<div class="encadre"><div class="encadre-titre">{html.escape(titre)}</div><ul>'
            + "".join(f"<li>{p}</li>" for p in points) + "</ul></div>")


def legende(elements: list[tuple[str, str, str]]) -> str:
    """Légende commune aux petits graphiques : (couleur, nom, style « plein » / « fin »)."""
    return '<div class="legende">' + "".join(
        f'<span><i class="{style}" style="background:{c}"></i>{html.escape(n)}</span>' for c, n, style in elements
    ) + "</div>"


def ligne(classe: str, titre: str, valeur, libelle: str, proportion_txt: str, forme: str,
          plein: str, vide: str) -> str:
    if valeur is None:
        return (f'<div class="ligne {classe}"><div class="ligne-titre">{titre}</div>'
                f'<div class="ligne-chiffres"><span class="val">–</span></div>'
                f'<p class="vide">Pas de donnée pour ce chiffre.</p></div>')
    return (f'<div class="ligne {classe}"><div class="ligne-titre">{titre}</div>'
            f'<div class="ligne-chiffres"><span class="val">{valeur.valeur:.0f}&nbsp;{"sur&nbsp;100" if "sur 100" in proportion_txt else "%"}</span>'
            f'<span class="prop">{html.escape(proportion_txt)}</span></div>'
            + pictos(valeur.valeur, forme, plein, vide, f"{proportion_txt} ({valeur.valeur:.0f} %)")
            + f'<div class="ligne-pied"><span>{html.escape(libelle)}, {valeur.annee}</span>{etiquette(valeur)}</div></div>')


def carte_paire(cle: str, titre: str, phrase: str | None, nom_pays: str, cite: dict, cache: dict,
                m: str, deja_en_tete: bool = False) -> str:
    t = JETONS[m]
    forme = ICONES_SUJET[cle]
    if deja_en_tete:   # la phrase est déjà en grand en haut de page : on ne la répète pas
        phrase_html = ""
    elif phrase:
        texte, annees = decouper_phrase(phrase, nom_pays)
        phrase_html = (f'<p class="phrase">{html.escape(texte)}'
                       + (f' <small>({html.escape(annees)})</small>' if annees else "") + "</p>")
    else:
        phrase_html = '<p class="phrase">Pas assez de données récentes pour ce pays.</p>'
    return (f'<div class="paire"><div class="sujet">{icone_sujet(cle)}{html.escape(titre)}</div>{phrase_html}'
            + '<div class="duo">'
            + ligne("ligne-cite", "Ce qu'on cite souvent", forme=forme, plein=t["plein_cite"],
                    vide=t["vide_cite"], **cite)
            + ligne("ligne-cache", "Ce que ça cache", forme=forme, plein=t["plein_cache"], vide=t["vide_cache"], **cache)
            + "</div></div>")


# ---------------------------------------------------------------------------
# Thème Plotly
# ---------------------------------------------------------------------------
def theme_graphique(fig, m: str, hauteur: int, legende: bool = True):
    t = JETONS[m]
    fig.update_layout(
        height=hauteur, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=POLICE_TEXTE, size=13, color=t["encre2"]),
        hoverlabel=dict(bgcolor=t["encre"], font=dict(color=t["fond"], family=POLICE_TEXTE, size=13),
                        bordercolor=t["encre"]),
        showlegend=legende, legend=dict(orientation="h", y=-0.14, x=0, font=dict(size=12, color=t["encre"])),
        margin=dict(l=6, r=12, t=14, b=8), dragmode=False,
    )
    fig.update_xaxes(automargin=True, fixedrange=True, showgrid=False, zeroline=False, linecolor=t["bord"],
                     tickfont=dict(color=t["encre2"]))
    fig.update_yaxes(automargin=True, fixedrange=True, gridcolor=t["grille"], zeroline=False,
                     tickfont=dict(color=t["encre2"]))
    return fig
