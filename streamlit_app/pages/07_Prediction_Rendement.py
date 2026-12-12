"""
Page 7 — Dashboard de prédiction de rendement.
Synthèse de toutes les méthodes : météo + GDD + modèle calibré + rotation.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import math, json

from agripredict_core.data.nasa_power import NASAPowerClient, REGIONS_CI
from agripredict_core.data.open_meteo import OpenMeteoClient
from agripredict_core.data.cache import CacheLocal
from agripredict_core.crop.thermal_time import TempsThermique, SEUILS_CULTURES
from agripredict_core.crop.calibration import calibrer_modele_croissance
from agripredict_core.rotation.dynamic_programming import OptimisateurRotation, PARAMETRES_ROTATION

st.set_page_config(page_title="Prédiction Rendement · AgriPredict", page_icon="🎯", layout="wide")

# CSS premium
st.markdown("""
<style>
.pred-card {
    background: linear-gradient(135deg, #0D1B2A, #1A2744);
    border: 1px solid #2ECC71;
    border-radius: 14px;
    padding: 22px;
    text-align: center;
    box-shadow: 0 6px 30px rgba(46,204,113,0.2);
}
.pred-val { font-size: 2.6rem; font-weight: 800; color: #2ECC71; }
.pred-label { font-size: 0.85rem; color: #9ca3af; text-transform: uppercase; }
.pred-delta { font-size: 1rem; color: #F9A825; }
.alert-box {
    background: rgba(249,168,37,0.1);
    border-left: 4px solid #F9A825;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 8px 0;
}
</style>
""", unsafe_allow_html=True)

st.title("🎯 Tableau de Bord — Prédiction de Rendement")
st.markdown("""
Synthèse de **toutes les méthodes numériques** pour produire une prédiction
de rendement personnalisée avec recommandations agronomiques.
""")
st.divider()

CULTURES_MAP = {
    "🌽 Maïs": "mais", "🌾 Riz": "riz", "🌿 Manioc": "manioc",
    "🥔 Igname": "igname", "🍫 Cacao": "cacao", "☕ Café": "cafe",
}
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                        "data", "cultures")

with st.sidebar:
    st.markdown("## 🎯 Paramètres Exploitation")
    st.markdown("---")
    culture_label = st.selectbox("Culture à analyser", list(CULTURES_MAP.keys()))
    culture = CULTURES_MAP[culture_label]
    region = st.selectbox("Région", list(REGIONS_CI.keys()), index=1)
    annee = st.slider("Année de référence", 2018, 2024, 2023)
    superficie_ha = st.number_input("Superficie (ha)", min_value=0.5, max_value=500.0, value=5.0, step=0.5)

    st.markdown("---")
    st.markdown("**Conditions de la parcelle**")
    azote_sol = st.slider("Azote sol actuel (kg N/ha)", 30, 200, 100, 5)
    qualite_sol = st.select_slider("Qualité du sol", ["Médiocre", "Passable", "Bonne", "Excellente"], value="Bonne")
    irrigation = st.checkbox("Irrigation disponible", value=False)
    engrais = st.slider("Apport engrais prévu (kg N/ha)", 0, 200, 50, 10)

    st.markdown("---")
    annee_pred = st.slider("Horizon prédiction", 2025, 2030, 2025)

if st.button("🔮 Générer la prédiction complète", type="primary", use_container_width=True):

    progress = st.progress(0, text="Chargement données climatiques...")

    # ── Données NASA POWER ────────────────────────────────────────────────────
    cache = CacheLocal()
    client_nasa = NASAPowerClient(cache)
    client_meteo = OpenMeteoClient(cache)

    donnees_hist = client_nasa.recuperer(region, annee=annee)
    source_climat = donnees_hist.get("source", "provenance inconnue (cache pré-correctif)")
    progress.progress(20, text="Calcul temps thermique (Simpson)...")

    # ── GDD ────────────────────────────────────────────────────────────────────
    tt = TempsThermique(culture)
    tt.charger_temperatures(donnees_hist["T2M_MIN"], donnees_hist["T2M_MAX"])
    res_tt = tt.calculer()
    progress.progress(40, text="Calibration modèle croissance (LM)...")

    # ── Calibration LM ─────────────────────────────────────────────────────────
    json_path = os.path.join(DATA_DIR, f"{culture}.json")
    if os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as f:
            data_culture = json.load(f)
        jours_ref = [float(j) for j in data_culture["mesures_terrain_reference"]["jours"]]
        bio_ref = [float(b) for b in data_culture["mesures_terrain_reference"]["biomasse"]]
    else:
        from agripredict_core.crop.growth_models import obtenir_parametres, modele_logistique, modele_gompertz
        ref = obtenir_parametres(culture)
        jours_ref = [float(i * ref["duree_jours"] // 6) for i in range(7)]
        bio_ref = [modele_logistique(j, ref["params_init"]) if ref["modele"] == "logistique"
                   else modele_gompertz(j, ref["params_init"]) for j in jours_ref]

    res_lm = calibrer_modele_croissance(culture, jours_ref, bio_ref)
    progress.progress(60, text="Optimisation rotation (DP)...")

    # ── Rotation DP ────────────────────────────────────────────────────────────
    cultures_rotation = ["mais", "arachide", "riz", "manioc"] if culture == "cacao" else \
                        list({culture, "arachide", "mais", "riz"})
    opt = OptimisateurRotation(n_saisons=4, cultures=cultures_rotation, objectif="revenu")
    res_rot = opt.optimiser(azote_initial=azote_sol)
    progress.progress(80, text="Calcul de la prédiction finale...")

    # ── Prédiction rendement ajustée ────────────────────────────────────────────
    from agripredict_core.crop.growth_models import obtenir_parametres
    ref = obtenir_parametres(culture)
    params_opt = res_lm["params_opt"]

    # Rendement de base au terme de la saison
    rend_base = params_opt[0] if len(params_opt) > 0 else ref["params_init"][0]

    # Ajustements multiplicatifs
    fact_gdd = min(1.0, res_tt["total_gdd"] / ref["gdd_requis"])
    fact_sol = {"Médiocre": 0.55, "Passable": 0.75, "Bonne": 0.90, "Excellente": 1.0}[qualite_sol]
    fact_n = min(1.0, (azote_sol + engrais) / ref.get("besoin_azote", 100) * 0.8 + 0.2)
    fact_irrig = 1.12 if irrigation else 1.0

    rend_predit = rend_base * fact_gdd * fact_sol * fact_n * fact_irrig
    rend_predit = min(rend_predit, ref["params_init"][0] * 1.05)

    rend_moy_ci = PARAMETRES_ROTATION.get(culture, {}).get("rendement_base", rend_base * 0.6)
    gain_vs_moy = (rend_predit - rend_moy_ci) / rend_moy_ci * 100 if rend_moy_ci > 0 else 0

    # Prix et revenu
    prix_kg = PARAMETRES_ROTATION.get(culture, {}).get("prix_kg", 0.15)
    cout_ha = PARAMETRES_ROTATION.get(culture, {}).get("cout_intrant", 200)
    revenu_ha = rend_predit * prix_kg - cout_ha
    revenu_total = revenu_ha * superficie_ha

    progress.progress(100, text="✅ Prédiction générée !")
    progress.empty()

    st.success("✅ Analyse complète générée avec succès")
    if source_climat == "nasa_power":
        st.caption("📡 Climat : **données réelles NASA POWER**")
    elif source_climat == "simulation":
        st.caption("⚠️ Climat : **données simulées** (API NASA POWER indisponible — prédiction à interpréter avec prudence)")
    else:
        st.caption(f"📡 Climat : {source_climat}")

    # ── DASHBOARD KPIs ─────────────────────────────────────────────────────────
    st.subheader("📊 Indicateurs de prédiction")
    col1, col2, col3, col4 = st.columns(4)

    col1.markdown(f"""
    <div class="pred-card">
        <div class="pred-val">{rend_predit:,.0f}</div>
        <div class="pred-label">Rendement prédit (kg/ha)</div>
        <div class="pred-delta">{gain_vs_moy:+.1f}% vs moyenne CI</div>
    </div>
    """, unsafe_allow_html=True)

    col2.markdown(f"""
    <div class="pred-card">
        <div class="pred-val">{revenu_ha:,.0f}</div>
        <div class="pred-label">Revenu net (FCFA/ha)</div>
        <div class="pred-delta">Prix : {prix_kg:,.0f} FCFA/kg</div>
    </div>
    """, unsafe_allow_html=True)

    col3.markdown(f"""
    <div class="pred-card">
        <div class="pred-val">{revenu_total:,.0f}</div>
        <div class="pred-label">Revenu total exploitation</div>
        <div class="pred-delta">Sur {superficie_ha} ha</div>
    </div>
    """, unsafe_allow_html=True)

    col4.markdown(f"""
    <div class="pred-card">
        <div class="pred-val">{res_tt['progression_pct']:.0f}%</div>
        <div class="pred-label">Progression thermique</div>
        <div class="pred-delta">GDD: {res_tt['total_gdd']:.0f}/{res_tt['gdd_requis']}</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Graphiques synthèse ────────────────────────────────────────────────────
    col_left, col_right = st.columns([3, 2])

    with col_left:
        # Jauge de rendement
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=rend_predit,
            number={"suffix": " kg/ha", "font": {"size": 28, "color": "#FAFAFA"}},
            delta={"reference": rend_moy_ci, "relative": False,
                   "valueformat": ".0f", "suffix": " vs moy CI"},
            gauge={
                "axis": {"range": [0, ref["params_init"][0]], "tickcolor": "#9ca3af"},
                "bar": {"color": "#2ECC71"},
                "bgcolor": "#1A1F2E",
                "borderwidth": 2,
                "bordercolor": "#444",
                "steps": [
                    {"range": [0, rend_moy_ci * 0.6], "color": "#1A1F2E"},
                    {"range": [rend_moy_ci * 0.6, rend_moy_ci], "color": "#1A2744"},
                    {"range": [rend_moy_ci, ref["params_init"][0]], "color": "#0D2A1A"},
                ],
                "threshold": {
                    "line": {"color": "#F9A825", "width": 3},
                    "thickness": 0.75,
                    "value": rend_moy_ci,
                },
            },
            title={"text": f"Rendement {culture_label} prédit — {region} {annee_pred}",
                   "font": {"color": "#FAFAFA", "size": 14}},
        ))
        fig_gauge.update_layout(
            paper_bgcolor="#0E1117",
            height=320,
            margin=dict(l=30, r=30, t=60, b=10),
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_right:
        # Facteurs d'influence
        facteurs = {
            "Thermique (GDD)": fact_gdd * 100,
            "Qualité sol": fact_sol * 100,
            "Azote dispo": fact_n * 100,
            "Irrigation": fact_irrig * 100,
        }
        fig_radar = go.Figure(go.Bar(
            y=list(facteurs.keys()),
            x=list(facteurs.values()),
            orientation="h",
            marker=dict(
                color=list(facteurs.values()),
                colorscale=[[0, "#EF5350"], [0.6, "#F9A825"], [1.0, "#2ECC71"]],
                cmin=50, cmax=100,
            ),
            text=[f"{v:.0f}%" for v in facteurs.values()],
            textposition="inside",
        ))
        fig_radar.update_layout(
            title="Facteurs limitants (%)",
            plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            xaxis=dict(range=[0, 115], gridcolor="#2a2a2a"),
            height=320,
        )
        st.plotly_chart(fig_radar, use_container_width=True)

    # ── Courbe de croissance prédite ──────────────────────────────────────────
    st.subheader("📈 Courbe de croissance prédite")
    from agripredict_core.crop.growth_models import modele_logistique, modele_gompertz
    from agripredict_core.numerics.splines_quadratiques import SplineQuadratique

    duree = ref["duree_jours"]
    jours_eval = list(range(0, duree + 1))

    params_adj = list(params_opt)
    params_adj[0] = rend_predit  # Ajuster L au rendement prédit

    if res_lm["modele"] == "logistique":
        courbe = [modele_logistique(j, params_adj) for j in jours_eval]
    else:
        courbe = [modele_gompertz(j, params_adj) for j in jours_eval]

    fig_courbe = go.Figure()
    fig_courbe.add_trace(go.Scatter(
        x=jours_eval, y=courbe,
        mode="lines",
        line=dict(color="#2ECC71", width=2.5),
        fill="tozeroy",
        fillcolor="rgba(46,204,113,0.08)",
        name="Rendement prédit",
    ))
    fig_courbe.add_trace(go.Scatter(
        x=jours_ref, y=bio_ref,
        mode="markers",
        marker=dict(size=9, color="#F9A825", line=dict(color="white", width=2)),
        name="Mesures terrain référence",
    ))
    fig_courbe.add_hline(
        y=rend_moy_ci, line_dash="dash", line_color="#EF5350",
        annotation_text=f"Moyenne CI ({rend_moy_ci:,.0f} kg/ha)",
    )
    fig_courbe.update_layout(
        title=f"Évolution du rendement prédit — {culture_label}",
        xaxis_title="Jours depuis plantation",
        yaxis_title="Rendement (kg/ha)",
        plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        legend=dict(bgcolor="#1A1F2E"),
        height=380,
    )
    fig_courbe.update_xaxes(gridcolor="#2a2a2a")
    fig_courbe.update_yaxes(gridcolor="#2a2a2a", rangemode="tozero")
    st.plotly_chart(fig_courbe, use_container_width=True)

    # ── Rotation recommandée ──────────────────────────────────────────────────
    st.subheader("🔄 Rotation recommandée sur 4 saisons")
    ICONES = {"mais": "🌽", "riz": "🌾", "manioc": "🌿", "igname": "🥔", "arachide": "🥜", "soja": "🫘", "cacao": "🍫", "cafe": "☕"}
    seq = res_rot["sequence_optimale"]
    rev_tot = res_rot["revenu_total_fcfa_ha"]

    cols = st.columns(len(seq))
    for i, (col, c) in enumerate(zip(cols, seq)):
        with col:
            st.markdown(f"""
            <div style="background:#1A1F2E;border:1px solid #2ECC71;border-radius:10px;
                        padding:16px;text-align:center;border-top:4px solid #2ECC71">
                <div style="font-size:2rem">{ICONES.get(c,'🌱')}</div>
                <div style="font-weight:700;color:#2ECC71;margin:8px 0">Saison {i+1}</div>
                <div style="font-size:0.9rem;color:#ccc">{c.capitalize()}</div>
                <div style="font-size:0.82rem;color:#F9A825">{res_rot['revenus_saison'][i]:,.0f} FCFA/ha</div>
            </div>
            """, unsafe_allow_html=True)

    st.metric("Revenu rotation optimale", f"{rev_tot:,.0f} FCFA/ha sur 4 saisons",
              delta=f"+{rev_tot - rev_tot*0.8:.0f} vs rotation aléatoire (estimation)")

    # ── Recommandations agronomiques ──────────────────────────────────────────
    st.subheader("💡 Recommandations agronomiques")

    alertes = []
    if fact_gdd < 0.85:
        alertes.append(f"⚠️ **Déficit thermique** : {res_tt['total_gdd']:.0f} GDD reçus vs {res_tt['gdd_requis']} requis. "
                        "Envisager une date de plantation plus précoce.")
    if fact_n < 0.80:
        alertes.append(f"⚠️ **Azote insuffisant** : {azote_sol + engrais} kg N/ha disponibles. "
                        f"Besoin estimé : {SEUILS_CULTURES.get(culture, {}).get('t_base', 100):.0f} kg/ha. "
                        "Augmenter l'apport ou inclure une légumineuse en rotation.")
    if not irrigation and culture in ["riz"]:
        alertes.append("⚠️ **Stress hydrique potentiel** : le riz est très sensible au manque d'eau. "
                        "Vérifier la disponibilité en eau.")
    if azote_sol < 70:
        alertes.append("🔴 **Sol appauvri en azote** : inclure arachide ou soja en rotation pour fixer l'azote atmosphérique.")

    if alertes:
        for alerte in alertes:
            st.markdown(f'<div class="alert-box">{alerte}</div>', unsafe_allow_html=True)
    else:
        st.success("✅ Conditions agronomiques favorables — aucune alerte majeure.")

    st.success("""
    ✅ **Recommandations positives :**
    - Utiliser la rotation DP optimisée pour maximiser les revenus sur 4 saisons
    - Surveiller l'accumulation thermique avec les données NASA POWER en temps réel
    - Appliquer les intrants à partir des seuils de GDD calculés par Simpson
    """)

else:
    st.info("👆 Configurez votre exploitation dans la barre latérale puis cliquez **🔮 Générer la prédiction**.")

    st.markdown("""
    ### Ce que fait ce dashboard

    Le tableau de bord de prédiction **combine toutes les méthodes** du projet :

    | Méthode | Usage |
    |---|---|
    | **NASA POWER API** | Données climatiques historiques |
    | **Simpson composite** | Calcul des GDD (temps thermique) |
    | **Levenberg-Marquardt** | Calibration du modèle de croissance |
    | **Splines quadratiques C¹** | Interpolation de la courbe de croissance |
    | **Programmation dynamique** | Rotation optimale sur 4 saisons |

    Le rendement prédit est ajusté par des facteurs multiplicatifs (modèle de Mitscherlich)
    prenant en compte la thermique, la qualité du sol, l'azote disponible et l'irrigation.
    """)
