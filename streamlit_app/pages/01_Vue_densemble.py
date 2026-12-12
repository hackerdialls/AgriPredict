"""
Page 01 — Vue d'ensemble d'AgriPredict.

Tableau de bord global : statut des modules, pipeline numérique,
benchmark live des solveurs, propriétés mathématiques des méthodes.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import math
import time

st.set_page_config(
    page_title="Vue d'ensemble · AgriPredict",
    page_icon="📊",
    layout="wide",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.status-ok {
    background: rgba(46,204,113,0.12);
    border: 1px solid #2ECC71;
    border-radius: 8px;
    padding: 10px 14px;
    color: #2ECC71;
    font-weight: 600;
    font-size: 0.88rem;
    margin-bottom: 8px;
}
.status-err {
    background: rgba(239,83,80,0.12);
    border: 1px solid #EF5350;
    border-radius: 8px;
    padding: 10px 14px;
    color: #EF5350;
    font-weight: 600;
    font-size: 0.88rem;
    margin-bottom: 8px;
}
.pipeline-box {
    background: #1A1F2E;
    border: 1px solid #2a3352;
    border-radius: 10px;
    padding: 16px;
    text-align: center;
    height: 130px;
    display: flex;
    flex-direction: column;
    justify-content: center;
}
.pipeline-icon { font-size: 1.8rem; }
.pipeline-title { font-size: 0.88rem; font-weight: 700; color: #FAFAFA; margin: 4px 0 2px; }
.pipeline-sub { font-size: 0.75rem; color: #9ca3af; }
.method-row {
    background: #1A1F2E;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 8px;
    border-left: 4px solid;
}
.bench-card {
    background: #0D1B2A;
    border: 1px solid #2a3352;
    border-radius: 10px;
    padding: 16px;
    text-align: center;
}
.bench-val { font-size: 1.6rem; font-weight: 700; }
.bench-label { font-size: 0.78rem; color: #9ca3af; text-transform: uppercase; }
</style>
""", unsafe_allow_html=True)

# ── Titre ─────────────────────────────────────────────────────────────────────
st.markdown("# 📊 Vue d'ensemble — AgriPredict")
st.markdown(
    "Tableau de bord global du projet : état des modules, pipeline numérique "
    "et benchmark live des méthodes implémentées."
)
st.divider()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1 — Statut des modules
# ─────────────────────────────────────────────────────────────────────────────
st.subheader("🟢 Statut des modules")

modules = [
    ("agripredict_core.numerics.iterative_solvers", "Jacobi · Gauss-Seidel · SOR", "⚙️"),
    ("agripredict_core.numerics.thomas",             "Algorithme de Thomas O(n)",    "📐"),
    ("agripredict_core.numerics.splines_quadratiques", "Splines quadratiques C¹",   "📈"),
    ("agripredict_core.numerics.simpson",            "Intégration Simpson",          "∫"),
    ("agripredict_core.numerics.levenberg_marquardt","Levenberg-Marquardt",          "🎯"),
    ("agripredict_core.numerics.linear_solvers",     "Élimination de Gauss + LU",   "🔢"),
    ("agripredict_core.soil.nutrient_diffusion",     "Diffusion nutriments sol",     "🌱"),
    ("agripredict_core.crop.growth_curve",           "Courbe de croissance cultures","📏"),
    ("agripredict_core.crop.thermal_time",           "Temps thermique (GDD)",        "🌡️"),
    ("agripredict_core.rotation.dynamic_programming","Rotation optimale (DP)",       "🔄"),
    ("agripredict_core.data.nasa_power",             "Client API NASA POWER",        "📡"),
    ("agripredict_core.data.open_meteo",             "Client API Open-Meteo",        "🌤️"),
]

cols = st.columns(3)
statuts = {}
for idx, (module, label, icone) in enumerate(modules):
    col = cols[idx % 3]
    with col:
        try:
            __import__(module)
            statuts[label] = True
            st.markdown(
                f'<div class="status-ok">✅ {icone} <b>{label}</b></div>',
                unsafe_allow_html=True,
            )
        except Exception as exc:
            statuts[label] = False
            st.markdown(
                f'<div class="status-err">❌ {icone} <b>{label}</b> — {exc}</div>',
                unsafe_allow_html=True,
            )

n_ok  = sum(statuts.values())
n_tot = len(statuts)
st.caption(f"**{n_ok}/{n_tot} modules opérationnels**")

st.divider()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2 — Pipeline numérique
# ─────────────────────────────────────────────────────────────────────────────
st.subheader("🏗️ Pipeline numérique")

etapes = [
    ("📡", "Données brutes",       "NASA POWER\nOpen-Meteo\nDonnées terrain"),
    ("∫",  "Temps thermique",      "Simpson composite\nAccumulation GDD\nCumul Tmax/Tmin"),
    ("🌱", "Diffusion sol",        "Système Ax = b\nJacobi / GS / SOR\nProfil [N] sol"),
    ("📈", "Courbe de croissance", "Splines C¹\nCalibration LM\nInterpolation H(t)"),
    ("🔄", "Rotation optimale",    "Programmation\ndynamique\nÉquation de Bellman"),
    ("🎯", "Prédiction rendement", "Rendement kg/ha\nIntervalle de confiance\nRecommandations"),
]

cols_p = st.columns(len(etapes))
for col, (icone, titre, desc) in zip(cols_p, etapes):
    with col:
        st.markdown(f"""
        <div class="pipeline-box">
            <div class="pipeline-icon">{icone}</div>
            <div class="pipeline-title">{titre}</div>
            <div class="pipeline-sub">{desc}</div>
        </div>
        """, unsafe_allow_html=True)

# Flèches entre les boîtes (texte simple)
fleche_cols = st.columns(len(etapes))
for i, col in enumerate(fleche_cols):
    with col:
        if i < len(etapes) - 1:
            st.markdown(
                '<div style="text-align:right;color:#2ECC71;font-size:1.3rem;'
                'margin-top:-8px;padding-right:4px;">→</div>',
                unsafe_allow_html=True,
            )

st.divider()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3 — Benchmark live
# ─────────────────────────────────────────────────────────────────────────────
st.subheader("⚡ Benchmark live — Solveurs itératifs")

try:
    from agripredict_core.numerics.iterative_solvers import (
        comparer_solveurs,
        matrice_poisson_1d,
        omega_optimal_tridiagonal,
    )

    col_ctrl, col_res = st.columns([1, 3])

    with col_ctrl:
        n_bench = st.slider("Taille du système n", 10, 150, 40, step=5,
                            key="bench_n")
        tol_bench = st.select_slider(
            "Tolérance",
            options=[1e-4, 1e-6, 1e-8, 1e-10],
            value=1e-8,
            format_func=lambda x: f"{x:.0e}",
            key="bench_tol",
        )
        omega_auto = omega_optimal_tridiagonal(n_bench)
        st.info(f"ω optimal calculé : **{omega_auto:.4f}**")

    with col_res:
        A, b = matrice_poisson_1d(n_bench)
        t0 = time.perf_counter()
        resultats = comparer_solveurs(A, b, omega=omega_auto, tolerance=tol_bench)
        t_total = time.perf_counter() - t0

        # Métriques synthétiques
        m1, m2, m3, m4 = st.columns(4)
        iter_j  = resultats["Jacobi"]["iterations"]
        iter_gs = resultats["Gauss-Seidel"]["iterations"]
        iter_sor= resultats["SOR"]["iterations"]

        with m1:
            st.markdown(f"""
            <div class="bench-card">
                <div class="bench-val" style="color:#EF5350">{iter_j}</div>
                <div class="bench-label">Jacobi (iter.)</div>
            </div>""", unsafe_allow_html=True)
        with m2:
            st.markdown(f"""
            <div class="bench-card">
                <div class="bench-val" style="color:#FFA726">{iter_gs}</div>
                <div class="bench-label">Gauss-Seidel (iter.)</div>
            </div>""", unsafe_allow_html=True)
        with m3:
            st.markdown(f"""
            <div class="bench-card">
                <div class="bench-val" style="color:#2ECC71">{iter_sor}</div>
                <div class="bench-label">SOR ω={omega_auto:.2f} (iter.)</div>
            </div>""", unsafe_allow_html=True)
        with m4:
            acc = iter_j / max(1, iter_sor)
            st.markdown(f"""
            <div class="bench-card">
                <div class="bench-val" style="color:#29B6F6">{acc:.1f}×</div>
                <div class="bench-label">Gain SOR / Jacobi</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Graphe convergence
        fig = go.Figure()
        styles = {
            "Jacobi":       ("#EF5350", "dash"),
            "Gauss-Seidel": ("#FFA726", "dot"),
            "SOR":          ("#2ECC71", "solid"),
        }
        for methode, (couleur, tiret) in styles.items():
            if methode not in resultats:
                continue
            residus = resultats[methode]["residus"]
            log_r = [math.log10(max(r, 1e-15)) for r in residus]
            fig.add_trace(go.Scatter(
                x=list(range(1, len(log_r) + 1)),
                y=log_r,
                name=f"{methode} ({resultats[methode]['iterations']} iter.)",
                line=dict(color=couleur, width=2.5, dash=tiret),
                mode="lines",
            ))

        fig.update_layout(
            title=f"Convergence — Poisson 1D (n={n_bench}, tol={tol_bench:.0e})",
            xaxis_title="Itération",
            yaxis_title="log₁₀(résidu relatif)",
            plot_bgcolor="#1A1F2E",
            paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA", size=12),
            legend=dict(bgcolor="#1A1F2E", bordercolor="#2ECC71", borderwidth=1),
            hovermode="x unified",
            height=320,
            margin=dict(t=40, b=30),
        )
        fig.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
        fig.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Benchmark exécuté en {t_total*1000:.1f} ms")

except Exception as e:
    st.error(f"Benchmark indisponible : {e}")

st.divider()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4 — Tableau des méthodes numériques
# ─────────────────────────────────────────────────────────────────────────────
st.subheader("📋 Propriétés des méthodes implémentées")

methodes_data = {
    "Méthode": [
        "Jacobi",
        "Gauss-Seidel",
        "SOR (ω optimal)",
        "Algorithme de Thomas",
        "Spline quadratique",
        "Simpson composite",
        "Levenberg-Marquardt",
        "Programmation dynamique",
    ],
    "Type": [
        "Itérative", "Itérative", "Itérative",
        "Directe", "Interpolation", "Quadrature",
        "Optimisation NL", "Optimisation combinatoire",
    ],
    "Complexité": [
        "O(n² · k)", "O(n² · k)", "O(n² · k)",
        "O(n)", "O(n)", "O(n)",
        "O(n · m · k)", "O(N · |S| · |C|)",
    ],
    "Convergence": [
        "Linéaire", "Linéaire (~2× Jacobi)", "Linéaire (ρ < ρ_GS)",
        "Exacte (arithmétique finie)", "C¹ garantie", "O(h⁴)",
        "Super-linéaire", "Optimale (Bellman)",
    ],
    "Application dans AgriPredict": [
        "Diffusion nutriments — régime permanent",
        "Diffusion nutriments — convergence rapide",
        "Diffusion nutriments — paramètre ω optimal",
        "Résolution systèmes tridiagonaux (splines)",
        "Interpolation courbes de croissance",
        "Accumulation thermique (GDD)",
        "Calibration modèles logistique/Gompertz",
        "Séquence optimale de cultures sur N saisons",
    ],
}

import pandas as pd
df = pd.DataFrame(methodes_data)

# Coloration par type
def colorier_type(val):
    couleurs = {
        "Itérative":               "background-color:#1a2f1a; color:#2ECC71",
        "Directe":                 "background-color:#1a2530; color:#29B6F6",
        "Interpolation":           "background-color:#2a2010; color:#FFA726",
        "Quadrature":              "background-color:#2a1a2a; color:#CE93D8",
        "Optimisation NL":         "background-color:#2a1a1a; color:#EF5350",
        "Optimisation combinatoire":"background-color:#1a1a2a; color:#F48FB1",
    }
    return couleurs.get(val, "")

st.dataframe(
    df.style.map(colorier_type, subset=["Type"]),
    use_container_width=True,
    height=320,
)

st.divider()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5 — Radar des performances
# ─────────────────────────────────────────────────────────────────────────────
st.subheader("🕸️ Profil des solveurs — Radar comparatif")

col_rad, col_exp = st.columns([2, 1])

with col_rad:
    categories = ["Vitesse", "Précision", "Mémoire", "Simplicité", "Parallélisme"]

    # Scores subjectifs normalisés sur 10
    scores = {
        "Jacobi":       [5, 8, 9, 10, 10],
        "Gauss-Seidel": [7, 9, 9,  8,  4],
        "SOR":          [9, 9, 9,  6,  4],
    }
    couleurs_rad = {
        "Jacobi": "rgba(239,83,80,0.3)",
        "Gauss-Seidel": "rgba(255,167,38,0.3)",
        "SOR": "rgba(46,204,113,0.3)",
    }
    lignes_rad = {
        "Jacobi": "#EF5350",
        "Gauss-Seidel": "#FFA726",
        "SOR": "#2ECC71",
    }

    fig_rad = go.Figure()
    for methode, vals in scores.items():
        vals_boucle = vals + [vals[0]]
        cats_boucle = categories + [categories[0]]
        fig_rad.add_trace(go.Scatterpolar(
            r=vals_boucle,
            theta=cats_boucle,
            fill="toself",
            name=methode,
            fillcolor=couleurs_rad[methode],
            line=dict(color=lignes_rad[methode], width=2),
        ))

    fig_rad.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 10],
                            gridcolor="#2a2a2a", tickfont=dict(color="#9ca3af")),
            angularaxis=dict(gridcolor="#2a2a2a", tickfont=dict(color="#FAFAFA")),
            bgcolor="#1A1F2E",
        ),
        paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        legend=dict(bgcolor="#1A1F2E", bordercolor="#2a3352", borderwidth=1),
        height=380,
        margin=dict(t=20, b=20),
    )
    st.plotly_chart(fig_rad, use_container_width=True)

with col_exp:
    st.markdown('<div style="margin-top:24px"></div>', unsafe_allow_html=True)
    st.markdown("**Lecture du radar :**")
    st.markdown("""
    | Axe | Définition |
    |-----|-----------|
    | **Vitesse** | Nombre d'itérations pour converger |
    | **Précision** | Précision à convergence |
    | **Mémoire** | Faible empreinte = score élevé |
    | **Simplicité** | Facilité d'implémentation |
    | **Parallélisme** | Aptitude au calcul parallèle |
    """)
    st.markdown("---")
    st.markdown("""
    **Conclusion** :
    - **Jacobi** est le plus simple et parallélisable,
      mais le plus lent.
    - **Gauss-Seidel** améliore la vitesse
      sans complexifier le code.
    - **SOR** est le plus rapide mais nécessite
      le calcul de **ω optimal**.

    Pour la diffusion des nutriments (matrice
    tridiagonale), SOR avec ω optimal est
    systématiquement le meilleur choix.
    """)

st.divider()

# ─────────────────────────────────────────────────────────────────────────────
# SECTION 6 — Cultures modélisées
# ─────────────────────────────────────────────────────────────────────────────
st.subheader("🌾 Cultures modélisées — Côte d'Ivoire")

cultures = [
    ("🌽", "Maïs",   "Zea mays",          "90–120 j", "3 500 kg/ha", "Graminees",   "#FFA726"),
    ("🌾", "Riz",    "Oryza sativa",       "100–130 j","2 800 kg/ha", "Graminees",   "#29B6F6"),
    ("🍫", "Cacao",  "Theobroma cacao",    "Pérenne",  "600 kg/ha",   "Malvacees",   "#795548"),
    ("☕", "Café",   "Coffea robusta",     "Pérenne",  "800 kg/ha",   "Rubiacees",   "#5D4037"),
    ("🥔", "Manioc", "Manihot esculenta",  "8–12 mois","12 000 kg/ha","Euphorbiacees","#8BC34A"),
    ("🌿", "Igname", "Dioscorea spp.",     "6–9 mois", "10 000 kg/ha","Dioscoreacees","#FF8A65"),
]

cols_c = st.columns(len(cultures))
for col, (icone, nom, latin, duree, rendement, famille, couleur) in zip(cols_c, cultures):
    with col:
        st.markdown(f"""
        <div style="
            background:#1A1F2E;
            border:1px solid {couleur};
            border-top:4px solid {couleur};
            border-radius:10px;
            padding:14px;
            text-align:center;
        ">
            <div style="font-size:2rem">{icone}</div>
            <div style="font-weight:700;color:#FAFAFA;margin:6px 0 2px">{nom}</div>
            <div style="font-size:0.72rem;color:#9ca3af;font-style:italic;margin-bottom:8px">{latin}</div>
            <div style="font-size:0.78rem;color:{couleur}">⏱ {duree}</div>
            <div style="font-size:0.78rem;color:#FAFAFA">📦 {rendement}</div>
            <div style="font-size:0.72rem;color:#9ca3af;margin-top:4px">{famille}</div>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
st.caption(
    "AgriPredict · M2 Génie Informatique · "
    "Université Nangui Abrogoua · Abidjan, Côte d'Ivoire · 2025-2026"
)
