"""
Page 5 — Temps thermique (degrés-jours GDD).
Intégration par la règle de Simpson + données NASA POWER.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go

from agripredict_core.crop.thermal_time import TempsThermique, SEUILS_CULTURES, NOMS_STADES
from agripredict_core.data.nasa_power import NASAPowerClient, REGIONS_CI
from agripredict_core.data.cache import CacheLocal

st.set_page_config(page_title="Temps Thermique · AgriPredict", page_icon="🌡️", layout="wide")

st.title("🌡️ Temps Thermique — Degrés-jours de Croissance (GDD)")
st.markdown("""
Calcul de l'accumulation thermique par la **règle de Simpson composite**
à partir des données climatiques **NASA POWER** (données réelles depuis 1981).
""")
st.divider()

CULTURES_MAP = {
    "🌽 Maïs": "mais", "🌾 Riz": "riz", "🌿 Manioc": "manioc",
    "🥔 Igname": "igname", "🍫 Cacao": "cacao", "☕ Café": "cafe",
}

with st.sidebar:
    st.markdown("## 🌡️ Paramètres")
    st.markdown("---")
    culture_label = st.selectbox("Culture", list(CULTURES_MAP.keys()))
    culture = CULTURES_MAP[culture_label]
    region = st.selectbox("Région CI", list(REGIONS_CI.keys()), index=1)
    annee = st.slider("Année des données", 2018, 2024, 2023)
    date_plantation = st.date_input("Date de plantation simulée",
                                     value=__import__("datetime").date(annee, 3, 1))
    st.markdown("---")
    st.markdown(f"**Seuils thermiques {culture_label}**")
    seuils = SEUILS_CULTURES[culture]
    st.info(f"T_base = {seuils['t_base']}°C\n\nT_max = {seuils['t_max']}°C\n\nGDD requis = {seuils['gdd_requis']} °C·j")

# ── Chargement données ────────────────────────────────────────────────────────
if st.button("▶ Calculer avec données NASA POWER", type="primary", use_container_width=True):
    with st.spinner(f"Chargement données NASA POWER — {region} {annee}..."):
        client = NASAPowerClient(CacheLocal())
        donnees = client.recuperer(region, annee=annee, variables=["T2M_MAX", "T2M_MIN", "T2M"])

    source = donnees.get("source", "provenance inconnue (cache pré-correctif)")
    n_jours_chg = len(donnees['T2M_MAX'])
    if source == "nasa_power":
        st.success(f"✅ **Données réelles NASA POWER** — {n_jours_chg} jours chargés ({region} {annee})")
    elif source == "simulation":
        st.warning(f"⚠️ **Données simulées** (API NASA POWER indisponible) — {n_jours_chg} jours générés ({region} {annee})")
    else:
        st.info(f"ℹ️ Données chargées — {n_jours_chg} jours — {source}")

    t_min_list = donnees["T2M_MIN"]
    t_max_list = donnees["T2M_MAX"]

    # Détermination du jour de plantation dans l'année
    j_debut = date_plantation.timetuple().tm_yday - 1
    t_min_saison = t_min_list[j_debut:]
    t_max_saison = t_max_list[j_debut:]

    # Calcul GDD
    tt = TempsThermique(culture)
    tt.charger_temperatures(t_min_saison, t_max_saison)
    resultats = tt.calculer()

    gdd_j = resultats["gdd_journalier"]
    gdd_cum = resultats["gdd_cumule"]
    n_jours_dispo = len(gdd_j)
    jours_axe = list(range(1, n_jours_dispo + 1))

    # ── KPIs ─────────────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("GDD accumulé total", f"{resultats['total_gdd']:.0f} °C·j",
                f"/ {resultats['gdd_requis']} requis")
    col2.metric("Stade atteint", resultats["stade_atteint"])
    col3.metric("Progression", f"{resultats['progression_pct']:.1f}%")
    jour_mat = resultats["jour_maturite_estime"]
    col4.metric("Jour de maturité estimé",
                f"J+{jour_mat}" if jour_mat else "N/A (données insuffisantes)")

    # ── Graphique GDD cumulé + stades ────────────────────────────────────────
    st.subheader("📊 Accumulation thermique cumulée (Simpson composite)")
    fig = go.Figure()

    # Aire de remplissage
    fig.add_trace(go.Scatter(
        x=jours_axe, y=gdd_cum,
        mode="lines",
        line=dict(color="#2ECC71", width=2.5),
        fill="tozeroy",
        fillcolor="rgba(46,204,113,0.12)",
        name="GDD cumulé (Simpson)",
        hovertemplate="Jour %{x}<br>GDD cumulé: %{y:.1f} °C·j<extra></extra>",
    ))

    # Seuils des stades
    couleurs_stades = ["#EF9A9A", "#FFCC02", "#A5D6A7", "#81D4FA", "#CE93D8"]
    for i, (seuil_gdd, stade_nom) in enumerate(zip(seuils["stades"], NOMS_STADES)):
        fig.add_hline(
            y=seuil_gdd,
            line_dash="dash",
            line_color=couleurs_stades[i % len(couleurs_stades)],
            annotation_text=stade_nom,
            annotation_position="right",
            annotation_font_color=couleurs_stades[i % len(couleurs_stades)],
        )

    # Marquer le jour de maturité
    if jour_mat and jour_mat < n_jours_dispo:
        fig.add_vline(
            x=jour_mat, line_dash="solid", line_color="#F9A825",
            annotation_text=f"Maturité J+{jour_mat}",
            annotation_font_color="#F9A825",
        )

    fig.update_layout(
        title=f"Temps thermique — {culture_label} · {region} {annee}",
        xaxis_title="Jours depuis plantation",
        yaxis_title="GDD cumulé (°C·j)",
        plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        legend=dict(bgcolor="#1A1F2E"),
        height=450,
    )
    fig.update_xaxes(gridcolor="#2a2a2a")
    fig.update_yaxes(gridcolor="#2a2a2a")
    st.plotly_chart(fig, use_container_width=True)

    # ── GDD journalier ────────────────────────────────────────────────────────
    st.subheader("📅 GDD journalier")
    fig2 = go.Figure(go.Bar(
        x=jours_axe[:90],
        y=gdd_j[:90],
        marker=dict(
            color=gdd_j[:90],
            colorscale=[[0, "#1A1F2E"], [0.3, "#0D47A1"], [0.7, "#F9A825"], [1.0, "#2ECC71"]],
            showscale=True,
            colorbar=dict(title="GDD/j"),
        ),
        name="GDD journalier",
        hovertemplate="Jour %{x}<br>GDD: %{y:.2f} °C·j<extra></extra>",
    ))
    fig2.update_layout(
        title="GDD journalier (90 premiers jours) — méthode Baskerville-Emin intégrée par Simpson",
        xaxis_title="Jours depuis plantation",
        yaxis_title="GDD journalier (°C·j)",
        plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        height=320,
    )
    fig2.update_xaxes(gridcolor="#2a2a2a")
    fig2.update_yaxes(gridcolor="#2a2a2a")
    st.plotly_chart(fig2, use_container_width=True)

    # ── Températures sources ──────────────────────────────────────────────────
    st.subheader("🌡️ Températures source (NASA POWER)")
    fig3 = go.Figure()
    jours_meteo = list(range(1, min(180, n_jours_dispo) + 1))
    fig3.add_trace(go.Scatter(
        x=jours_meteo, y=t_max_saison[:180],
        name="T max", line=dict(color="#EF5350", width=1.5),
        hovertemplate="Jour %{x}<br>Tmax: %{y:.1f}°C<extra></extra>",
    ))
    fig3.add_trace(go.Scatter(
        x=jours_meteo, y=t_min_saison[:180],
        name="T min", line=dict(color="#29B6F6", width=1.5),
        fill="tonexty",
        fillcolor="rgba(46,204,113,0.08)",
        hovertemplate="Jour %{x}<br>Tmin: %{y:.1f}°C<extra></extra>",
    ))
    fig3.add_hline(y=seuils["t_base"], line_dash="dot", line_color="#F9A825",
                   annotation_text=f"T_base = {seuils['t_base']}°C")
    fig3.update_layout(
        title=f"Températures journalières — {region} (depuis plantation)",
        xaxis_title="Jours depuis plantation",
        yaxis_title="Température (°C)",
        plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        hovermode="x unified",
        height=320,
    )
    fig3.update_xaxes(gridcolor="#2a2a2a")
    fig3.update_yaxes(gridcolor="#2a2a2a")
    st.plotly_chart(fig3, use_container_width=True)

    # ── Formule Simpson ────────────────────────────────────────────────────────
    st.subheader("📐 Intégration par la règle de Simpson")
    st.latex(r"GDD_{total} = \int_0^T \max(0,\; T_{eff}(t) - T_{base})\; dt \approx \frac{h}{3}\left[f_0 + 4f_1 + 2f_2 + 4f_3 + \cdots + f_n\right]")
    st.markdown(f"""
    - Pas h = 1 jour · n = {n_jours_dispo} sous-intervalles
    - Erreur théorique : O(h⁴) = O(1) — précision maximale pour données journalières
    - Méthode Baskerville-Emin pour T_eff journalière (modèle sinusoïdal)
    """)

else:
    st.info("👆 Cliquez **▶ Calculer** pour charger les données NASA POWER et calculer les GDD.")
    st.markdown("""
    ### Qu'est-ce que le temps thermique ?

    Le **temps thermique** (ou somme thermique) est la variable de pilotage
    principale de la phénologie des cultures. Les plantes n'évoluent pas selon
    le temps calendaire mais selon la chaleur effective accumulée.

    **Modèle de Baskerville-Emin** (plus précis que la moyenne min/max) :
    - Modélise la courbe de température journalière comme une sinusoïde
    - Calcule la portion de journée au-dessus de T_base par intégration analytique
    - Intégrée sur la saison par la **règle de Simpson composite**
    """)
