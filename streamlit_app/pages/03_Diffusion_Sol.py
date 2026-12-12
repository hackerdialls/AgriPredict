"""
Page 3 — Diffusion de nutriments dans le sol.
Simulation 1D par schéma Crank-Nicolson + Thomas / GS / SOR.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import math

from agripredict_core.soil.nutrient_diffusion import DiffusionNutriments

st.set_page_config(page_title="Diffusion Sol · AgriPredict", page_icon="🌱", layout="wide")

st.title("🌱 Diffusion de Nutriments dans le Sol")
st.markdown("""
Simulation de la propagation d'un engrais dans le profil vertical du sol
par l'**équation de diffusion-advection** discrétisée (Crank-Nicolson).
""")

st.divider()

# ── Sidebar paramètres ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🌱 Paramètres Sol")
    st.markdown("---")

    nutriment = st.selectbox("Nutriment", ["Azote (N)", "Phosphore (P)", "Potassium (K)"])
    profondeur = st.slider("Profondeur simulée (m)", 0.3, 2.0, 1.0, 0.1)
    n_noeuds = st.slider("Nœuds spatiaux", 20, 100, 50, 10)

    st.markdown("**Paramètres physiques**")
    D_cm2_j = st.slider("Diffusion D (cm²/j)", 0.1, 5.0, 0.5, 0.1,
                         help="Azote ≈ 0.5 | Phosphore ≈ 0.1 | Potassium ≈ 0.3")
    v_cm_j = st.slider("Advection v (cm/j)", 0.0, 2.0, 0.1, 0.05,
                        help="Vitesse de lessivage par l'eau de pluie")
    k_deg = st.slider("Dégradation k (1/j)", 0.0, 0.1, 0.02, 0.005,
                       help="Taux d'absorption par les racines + dégradation")

    st.markdown("**Simulation**")
    n_jours = st.slider("Durée (jours)", 5, 90, 30, 5)
    source_kg = st.slider("Apport engrais (kg/ha/j)", 0.0, 10.0, 0.0, 0.5)
    profil_init = st.selectbox("Profil initial", ["exponentiel", "gaussien", "uniforme"])
    conc_surface = st.slider("Concentration surface (mg/kg)", 20.0, 300.0, 100.0, 10.0)

    st.markdown("**Solveur numérique**")
    methode = st.selectbox("Méthode", ["thomas", "gauss_seidel", "sor"])
    omega_sor = 1.5
    if methode == "sor":
        omega_sor = st.slider("ω (SOR)", 1.0, 1.99, 1.5, 0.01)

# ── Lancement simulation ──────────────────────────────────────────────────────
if st.button("▶ Lancer la simulation", type="primary", use_container_width=True):

    sol = DiffusionNutriments(
        profondeur_m=profondeur,
        n_noeuds=n_noeuds,
        D=D_cm2_j,
        v=v_cm_j,
        k=k_deg,
        nutriment=nutriment,
    )

    sol.definir_conditions_initiales(
        concentration_surface=conc_surface,
        profil=profil_init,
    )

    masse_initiale = sol.masse_totale()

    with st.spinner(f"Simulation {n_jours} jours avec {methode.upper()}..."):
        resultats = sol.simuler(
            n_jours=n_jours,
            source_kg_ha_j=source_kg,
            methode=methode,
            omega=omega_sor,
        )

    masse_finale = sol.masse_totale()
    conc_racinaire = sol.concentration_zone_racinaire(profondeur_racines=0.3)

    st.success(f"✅ Simulation terminée — {n_jours} jours simulés")

    # ── KPIs ─────────────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Concentration surface initiale", f"{conc_surface:.0f} mg/kg")
    col2.metric("Concentration zone racinaire", f"{conc_racinaire:.1f} mg/kg",
                f"{conc_racinaire/conc_surface*100:.0f}% de la surface")
    col3.metric("Masse nutriment (relative)",
                f"{masse_finale:.2f}", f"Δ = {masse_finale - masse_initiale:+.2f}")
    col4.metric("Nœuds × Pas de temps", f"{n_noeuds} × {n_jours}", methode.upper())

    historique = resultats["historique"]
    x_noeuds = resultats["x_noeuds"]
    temps = resultats["temps_jours"]

    # ── Graphique principal : évolution temporelle ────────────────────────────
    st.subheader("📉 Évolution du profil de concentration")

    tab1, tab2, tab3 = st.tabs(["🕐 Profils à différents instants", "🎞️ Animation", "📊 Bilan masse"])

    with tab1:
        fig = go.Figure()
        palette = ["#2ECC71", "#FFA726", "#EF5350", "#29B6F6", "#AB47BC", "#26C6DA"]

        # Sélection d'instants représentatifs
        n_profils = min(6, len(historique))
        indices = [int(i * (len(historique) - 1) / (n_profils - 1)) for i in range(n_profils)]

        for k, idx in enumerate(indices):
            t = temps[idx]
            etiquette = "t=0 (initial)" if t == 0 else f"t = {t:.0f} j"
            fig.add_trace(go.Scatter(
                x=historique[idx],
                y=[-x for x in x_noeuds],
                mode="lines",
                name=etiquette,
                line=dict(color=palette[k % len(palette)], width=2.5),
            ))

        fig.add_vline(x=0, line_dash="dot", line_color="#9ca3af", annotation_text="Fond = 0")

        fig.update_layout(
            xaxis_title=f"Concentration {nutriment} (mg/kg sol)",
            yaxis_title="Profondeur (m)",
            plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            legend=dict(bgcolor="#1A1F2E", x=0.65, y=0.05),
            height=480,
            yaxis=dict(tickvals=[-x for x in x_noeuds[::n_noeuds//10]],
                       ticktext=[f"{x:.2f} m" for x in x_noeuds[::n_noeuds//10]]),
        )
        fig.update_xaxes(gridcolor="#2a2a2a")
        fig.update_yaxes(gridcolor="#2a2a2a")
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        # Heatmap animée
        import numpy as np
        hist_array = historique
        n_frames = min(30, len(hist_array))
        step = max(1, len(hist_array) // n_frames)
        frames_idx = list(range(0, len(hist_array), step))

        z_data = [[hist_array[idx][i] for idx in frames_idx] for i in range(len(x_noeuds))]

        fig_heat = go.Figure(go.Heatmap(
            z=z_data,
            x=[f"j={temps[idx]:.0f}" for idx in frames_idx],
            y=[f"{x:.2f}m" for x in x_noeuds],
            colorscale=[
                [0.0, "#0E1117"], [0.3, "#0D47A1"], [0.6, "#1976D2"],
                [0.8, "#F9A825"], [1.0, "#2ECC71"]
            ],
            colorbar=dict(title=f"{nutriment}<br>(mg/kg)"),
            hovertemplate="Profondeur: %{y}<br>Temps: %{x}<br>Concentration: %{z:.1f} mg/kg<extra></extra>",
        ))

        fig_heat.update_layout(
            title=f"Heatmap — Diffusion {nutriment} dans le sol ({methode.upper()})",
            xaxis_title="Temps",
            yaxis_title="Profondeur",
            plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            height=450,
        )
        st.plotly_chart(fig_heat, use_container_width=True)

    with tab3:
        # Évolution de la masse totale dans le profil
        masses = [sol.masse_totale(h) for h in historique]
        fig_masse = go.Figure(go.Scatter(
            x=temps,
            y=masses,
            mode="lines",
            line=dict(color="#2ECC71", width=2.5),
            fill="tozeroy",
            fillcolor="rgba(46,204,113,0.1)",
            name="Masse totale",
        ))
        fig_masse.update_layout(
            title="Bilan de masse — nutriment dans le profil sol",
            xaxis_title="Temps (jours)",
            yaxis_title="Masse intégrée (mg/kg·m)",
            plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            height=350,
        )
        fig_masse.update_xaxes(gridcolor="#2a2a2a")
        fig_masse.update_yaxes(gridcolor="#2a2a2a")
        st.plotly_chart(fig_masse, use_container_width=True)

    # ── Équation affichée ─────────────────────────────────────────────────────
    st.subheader("📐 Équation de diffusion-advection")
    st.latex(r"\frac{\partial C}{\partial t} = D \frac{\partial^2 C}{\partial x^2} - v \frac{\partial C}{\partial x} - k C + S(x,t)")

    col_eq1, col_eq2 = st.columns(2)
    with col_eq1:
        st.markdown(f"""
        **Paramètres utilisés :**
        - D = {D_cm2_j} cm²/j = {D_cm2_j/10000:.6f} m²/j
        - v = {v_cm_j} cm/j (lessivage)
        - k = {k_deg} j⁻¹ (absorption/dégradation)
        - Δx = {profondeur/(n_noeuds-1)*100:.2f} cm (pas spatial)
        """)
    with col_eq2:
        st.markdown(f"""
        **Schéma Crank-Nicolson (ordre 2) :**

        Matrice tridiagonale à chaque pas → résolue par **{methode.upper()}**

        Critère de stabilité : r = DΔt/Δx² = {D_cm2_j/10000 * 1.0 / (profondeur/(n_noeuds-1))**2:.3f}
        (schéma CN inconditionnellement stable)
        """)

else:
    st.info("👆 Configurez les paramètres dans la barre latérale puis cliquez **▶ Lancer la simulation**.")

    st.markdown("""
    ### 🔬 Principe de la simulation

    L'équation de diffusion-advection décrit comment un nutriment (azote, phosphore...)
    se propage dans le profil vertical du sol sous l'effet de :
    - **Diffusion** : mouvement des molécules du fort vers le faible gradient
    - **Advection** : entraînement par le flux d'eau (lessivage)
    - **Dégradation/Absorption** : consommation par les racines

    Le schéma **Crank-Nicolson** génère un système tridiagonal à chaque pas de temps,
    résolu en **O(n)** par l'algorithme de Thomas — ou par les méthodes itératives
    (Gauss-Seidel, SOR) pour la démonstration comparative.
    """)
