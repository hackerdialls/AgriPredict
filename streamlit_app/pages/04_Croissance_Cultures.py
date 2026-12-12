"""
Page 4 — Courbes de croissance des cultures.
Splines quadratiques C¹ + calibration Levenberg-Marquardt.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import json, math

from agripredict_core.crop.calibration import calibrer_modele_croissance
from agripredict_core.crop.growth_curve import CourbesCroissance
from agripredict_core.crop.growth_models import obtenir_parametres, PARAMETRES_REFERENCE

st.set_page_config(page_title="Croissance Cultures · AgriPredict", page_icon="📈", layout="wide")

st.title("📈 Croissance des Cultures — Splines C¹ & Levenberg-Marquardt")
st.markdown("""
Reconstruction des courbes de croissance par **splines quadratiques C¹**
et calibration des modèles sigmoïdaux par **Levenberg-Marquardt**.
""")
st.divider()

CULTURES_DISPO = {
    "🌽 Maïs":    "mais",
    "🌾 Riz":     "riz",
    "🌿 Manioc":  "manioc",
    "🥔 Igname":  "igname",
    "🍫 Cacao":   "cacao",
    "☕ Café":    "cafe",
}

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "data", "cultures")

with st.sidebar:
    st.markdown("## 📈 Paramètres Croissance")
    st.markdown("---")
    culture_label = st.selectbox("Culture", list(CULTURES_DISPO.keys()))
    culture = CULTURES_DISPO[culture_label]

    ref = obtenir_parametres(culture)

    st.markdown("**Données terrain (modifiables)**")
    st.caption("Biomasse / rendement (kg/ha) aux jours indiqués")

    # Charger les données JSON si disponibles
    json_path = os.path.join(DATA_DIR, f"{culture}.json")
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            data_culture = json.load(f)
        jours_def = data_culture["mesures_terrain_reference"]["jours"]
        bio_def = data_culture["mesures_terrain_reference"]["biomasse"]
    else:
        jours_def = [0, ref["duree_jours"] // 4, ref["duree_jours"] // 2,
                     3 * ref["duree_jours"] // 4, ref["duree_jours"]]
        bio_def = [0, ref["params_init"][0] * 0.15, ref["params_init"][0] * 0.5,
                   ref["params_init"][0] * 0.85, ref["params_init"][0]]

    n_pts = st.slider("Nombre de mesures terrain", 4, 12, len(jours_def), 1)

    jours = []
    biomasses = []
    for i in range(n_pts):
        j_def = jours_def[i] if i < len(jours_def) else int(i * ref["duree_jours"] / (n_pts - 1))
        b_def = bio_def[i] if i < len(bio_def) else ref["params_init"][0] * (i / (n_pts - 1))
        col_j, col_b = st.columns(2)
        j = col_j.number_input(f"Jour {i+1}", 0, ref["duree_jours"] + 30, j_def, key=f"j{i}")
        b = col_b.number_input(f"Masse {i+1}", 0, 50000, int(b_def), step=100, key=f"b{i}")
        jours.append(float(j))
        biomasses.append(float(b))

    st.markdown("---")
    afficher_lm = st.checkbox("Calibration Levenberg-Marquardt", value=True)
    afficher_spline = st.checkbox("Spline quadratique C¹", value=True)

# ── Calculs ───────────────────────────────────────────────────────────────────
jours_eval = [float(j) for j in range(0, ref["duree_jours"] + 1)]

# Spline
res_spline = None
if afficher_spline and len(set(jours)) >= 2:
    try:
        courbe = CourbesCroissance(culture, jours, biomasses)
        courbe.ajuster_spline()
        vals_spline = courbe.predire_spline(jours_eval)
        rapport_spl = courbe.rapport()
        res_spline = {"valeurs": vals_spline, "rapport": rapport_spl}
    except Exception as e:
        st.warning(f"Spline : {e}")

# Calibration LM
res_lm = None
if afficher_lm and len(jours) >= 3:
    try:
        res_lm = calibrer_modele_croissance(culture, jours, biomasses)
    except Exception as e:
        st.warning(f"LM : {e}")

# ── Graphique principal ───────────────────────────────────────────────────────
fig = go.Figure()

# Données terrain
fig.add_trace(go.Scatter(
    x=jours, y=biomasses,
    mode="markers",
    marker=dict(size=10, color="#F9A825", symbol="circle",
                line=dict(color="white", width=2)),
    name="📍 Mesures terrain",
    hovertemplate="Jour %{x}<br>Biomasse: %{y:.0f} kg/ha<extra></extra>",
))

# Spline quadratique C¹
if res_spline:
    fig.add_trace(go.Scatter(
        x=jours_eval, y=res_spline["valeurs"],
        mode="lines",
        line=dict(color="#29B6F6", width=2.5, dash="solid"),
        name="📐 Spline quadratique C¹",
        hovertemplate="Jour %{x}<br>Spline: %{y:.0f} kg/ha<extra></extra>",
    ))

# Modèle LM
if res_lm:
    fig.add_trace(go.Scatter(
        x=res_lm["jours_courbe"], y=res_lm["courbe_ajustee"],
        mode="lines",
        line=dict(color="#2ECC71", width=2.5, dash="dot"),
        name=f"🎯 Modèle {res_lm['modele'].capitalize()} (LM, R²={res_lm['r2']:.4f})",
        hovertemplate="Jour %{x}<br>Modèle: %{y:.0f} kg/ha<extra></extra>",
    ))

# Stades phénologiques (bandes verticales)
if os.path.exists(json_path):
    stades = data_culture.get("stades_phenologiques", {})
    couleurs_stades = {"#EF5350": 0, "#FFA726": 1, "#FFEB3B": 2, "#66BB6A": 3, "#2ECC71": 4}
    for i, (stade, info) in enumerate(stades.items()):
        j_stade = info.get("duree_j", 0)
        fig.add_vline(
            x=j_stade, line_dash="dash", line_color="#555",
            annotation_text=stade.capitalize(),
            annotation_position="top",
            annotation_font_color="#9ca3af",
            annotation_font_size=10,
        )

fig.update_layout(
    title=f"Courbe de croissance — {culture_label}",
    xaxis_title="Jours depuis la plantation",
    yaxis_title="Biomasse / Rendement (kg/ha)",
    plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
    font=dict(color="#FAFAFA", size=12),
    legend=dict(bgcolor="#1A1F2E", bordercolor="#444", borderwidth=1, x=0.02, y=0.95),
    hovermode="x unified",
    height=500,
)
fig.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
fig.update_yaxes(gridcolor="#2a2a2a", zeroline=False, rangemode="tozero")
st.plotly_chart(fig, use_container_width=True)

# ── Métriques ─────────────────────────────────────────────────────────────────
st.subheader("📊 Métriques de qualité")
col1, col2, col3, col4 = st.columns(4)

if res_lm:
    col1.metric("R² (Levenberg-Marquardt)", f"{res_lm['r2']:.4f}",
                "Excellent" if res_lm["r2"] > 0.99 else "Bon" if res_lm["r2"] > 0.95 else "À améliorer")
    col2.metric("RMSE", f"{res_lm['rmse']:.1f} kg/ha")
    col3.metric("Iterations LM", f"{res_lm['iterations_lm']}")
    col4.metric("Convergé", "✅ Oui" if res_lm["converge"] else "⚠️ Non")

if res_lm:
    st.subheader("🔬 Paramètres calibrés (Levenberg-Marquardt)")
    modele = res_lm["modele"]
    params = res_lm["params_opt"]

    if modele == "logistique":
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("L (rendement max)", f"{params[0]:.1f} kg/ha")
        col_b.metric("k (taux croissance)", f"{params[1]:.5f} j⁻¹")
        col_c.metric("t₀ (inflexion)", f"{params[2]:.1f} jours")
        st.markdown(r"""
        **Modèle logistique :** $f(t) = \frac{L}{1 + e^{-k(t - t_0)}}$
        """)
    elif modele == "gompertz":
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("a (asymptote)", f"{params[0]:.1f} kg/ha")
        col_b.metric("b (déplacement)", f"{params[1]:.4f}")
        col_c.metric("c (taux)", f"{params[2]:.5f} j⁻¹")
        st.markdown(r"""
        **Modèle de Gompertz :** $f(t) = a \cdot e^{-b \cdot e^{-ct}}$
        """)

    # Courbe RMSE pendant calibration
    if res_lm["historique_rmse"]:
        fig_lm = go.Figure(go.Scatter(
            x=list(range(len(res_lm["historique_rmse"]))),
            y=res_lm["historique_rmse"],
            mode="lines",
            line=dict(color="#2ECC71", width=2),
            fill="tozeroy",
            fillcolor="rgba(46,204,113,0.1)",
        ))
        fig_lm.update_layout(
            title="Convergence LM — Évolution du RMSE",
            xaxis_title="Itération LM",
            yaxis_title="RMSE (kg/ha)",
            plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            height=280,
        )
        fig_lm.update_xaxes(gridcolor="#2a2a2a")
        fig_lm.update_yaxes(gridcolor="#2a2a2a")
        st.plotly_chart(fig_lm, use_container_width=True)

if res_spline and res_spline["rapport"]:
    rapport = res_spline["rapport"]
    st.subheader("📐 Rapport Spline Quadratique C¹")
    col1, col2, col3 = st.columns(3)
    col1.metric("Rendement final (spline)", f"{rapport['rendement_final_kg_ha']:.0f} kg/ha")
    col2.metric("Taux croissance max", f"{rapport['taux_max_kg_ha_j']:.1f} kg/ha/j")
    col3.metric("Continuité C¹ vérifiée", "✅" if rapport["continuite_c1"] else "❌")
