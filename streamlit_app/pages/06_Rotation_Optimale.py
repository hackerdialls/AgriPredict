"""
Page 6 — Rotation optimale des cultures.
Programmation dynamique — maximisation du revenu sur N saisons.
"""

import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

import agripredict_core.rotation.dynamic_programming as _dp_module
importlib.reload(_dp_module)
from agripredict_core.rotation.dynamic_programming import OptimisateurRotation, PARAMETRES_ROTATION

st.set_page_config(page_title="Rotation Optimale · AgriPredict", page_icon="🔄", layout="wide")

st.title("🔄 Rotation Optimale des Cultures — Programmation Dynamique")
st.markdown("""
Planification optimale de la séquence de cultures sur **N saisons agricoles**
par **induction arrière (backward induction)** — maximisation du revenu ou du rendement cumulé.
""")
st.info(
    "📅 **Calendrier agricole ivoirien** — 2 saisons par an :\n"
    "**Grande saison** (Mars - Juillet) · **Petite saison** (Septembre - Novembre)\n"
    "Manioc et Igname occupent une Grande saison complete (cycle 12 mois).",
    icon=None,
)
st.divider()

CULTURES_DISPONIBLES = list(PARAMETRES_ROTATION.keys())
ICONES = {"mais": "🌽", "riz": "🌾", "manioc": "🌿", "igname": "🥔", "arachide": "🥜", "soja": "🫘"}

with st.sidebar:
    st.markdown("## 🔄 Paramètres DP")
    st.markdown("---")
    n_saisons = st.slider("Nombre de saisons", 2, 8, 4)
    azote_initial = st.slider("Azote initial du sol (kg N/ha)", 50, 200, 100, 10)
    objectif = st.radio("Objectif", ["revenu", "rendement"],
                        format_func=lambda x: "💰 Revenu (FCFA/ha)" if x == "revenu" else "🌾 Rendement (kg/ha)")

    cultures_choisies = st.multiselect(
        "Cultures autorisées",
        CULTURES_DISPONIBLES,
        default=["mais", "arachide", "riz", "manioc"],
        format_func=lambda c: f"{ICONES.get(c,'')} {c.capitalize()}",
    )

    culture_prec = st.selectbox(
        "Culture précédente (saison 0)",
        ["Aucune"] + CULTURES_DISPONIBLES,
        format_func=lambda c: "Aucune" if c == "Aucune" else f"{ICONES.get(c,'')} {c.capitalize()}",
    )
    culture_prec_val = None if culture_prec == "Aucune" else culture_prec

    st.markdown("---")
    st.markdown("**Paramètres économiques (référence CI)**")
    for c in cultures_choisies[:3]:
        p = PARAMETRES_ROTATION[c]
        st.caption(f"{ICONES.get(c,'')} {c} : {p['rendement_base']:,} kg/ha · {p['prix_kg']:,.0f} FCFA/kg")

if len(cultures_choisies) < 2:
    st.warning("Veuillez sélectionner au moins 2 cultures.")
    st.stop()

# ── Calcul DP ─────────────────────────────────────────────────────────────────
opt = OptimisateurRotation(
    n_saisons=n_saisons,
    cultures=cultures_choisies,
    objectif=objectif,
)
resultats = opt.optimiser(azote_initial=azote_initial, culture_precedente=culture_prec_val)

seq = resultats["sequence_optimale"]
revs = resultats["revenus_saison"]
rends = resultats["rendements_saison"]
az = resultats["azote_evolution"]

# ── KPIs ──────────────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

revenu_fcfa = resultats.get("revenu_total_fcfa_ha", resultats.get("revenu_total_usd_ha", 0))
col1.metric("Revenu total optimal",
            f"{revenu_fcfa:,.0f} FCFA/ha",
            f"sur {n_saisons} saisons")
col2.metric("Rendement cumulé",
            f"{resultats['rendement_total_kg_ha']:,.0f} kg/ha")
col3.metric("Azote initial → final",
            f"{az[0]} → {az[-1]} kg N/ha",
            f"{az[-1]-az[0]:+.0f} kg")
col4.metric("Meilleure séquence",
            " → ".join([ICONES.get(c, "") for c in seq]))

st.markdown("<br>", unsafe_allow_html=True)

# ── Séquence optimale (Gantt visuel) ─────────────────────────────────────────
st.subheader("🗓️ Calendrier cultural optimal")

couleurs_cultures = {
    "mais": "#F9A825", "riz": "#A5D6A7", "manioc": "#8D6E63",
    "igname": "#FF8F00", "arachide": "#CE93D8", "soja": "#80CBC4",
}

fig_gantt = go.Figure()

noms_saisons = resultats.get("noms_saisons", [f"Saison {i+1}" for i in range(n_saisons)])

for i, culture in enumerate(seq):
    revenu = revs[i]
    rendement = rends[i]
    couleur = couleurs_cultures.get(culture, "#2ECC71")
    nom_saison = noms_saisons[i] if i < len(noms_saisons) else f"Saison {i+1}"

    fig_gantt.add_trace(go.Bar(
        y=[nom_saison],
        x=[1],
        orientation="h",
        marker=dict(
            color=couleur,
            line=dict(color="white", width=2),
        ),
        name=culture.capitalize(),
        showlegend=i == seq.index(culture),
        customdata=[[culture, revenu, rendement, az[i], az[i+1]]],
        hovertemplate=(
            f"<b>{nom_saison} — {ICONES.get(culture,'')} {culture.capitalize()}</b><br>"
            f"Revenu : {revenu:,.0f} FCFA/ha<br>"
            f"Rendement : {rendement:,.0f} kg/ha<br>"
            f"Azote : {az[i]} → {az[i+1]} kg N/ha"
            "<extra></extra>"
        ),
        text=f"{ICONES.get(culture,'')} {culture.capitalize()}<br>{revenu:,.0f} FCFA",
        textposition="inside",
        insidetextanchor="middle",
    ))

fig_gantt.update_layout(
    barmode="stack",
    plot_bgcolor="#1A1F2E",
    paper_bgcolor="#0E1117",
    font=dict(color="#FAFAFA", size=12),
    showlegend=True,
    legend=dict(bgcolor="#1A1F2E", bordercolor="#444"),
    height=max(250, n_saisons * 60 + 80),
    xaxis=dict(visible=False),
    margin=dict(l=100),
)
st.plotly_chart(fig_gantt, use_container_width=True)

# ── Graphiques détaillés ──────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["💰 Revenus par saison", "🌱 Évolution azote", "📊 Comparaison séquences"])

with tab1:
    saisons_noms = [
        f"{noms_saisons[i] if i < len(noms_saisons) else f'S{i+1}'}: "
        f"{ICONES.get(seq[i],'')} {seq[i].capitalize()}"
        for i in range(n_saisons)
    ]
    fig_rev = go.Figure(go.Bar(
        x=saisons_noms,
        y=revs,
        marker=dict(
            color=[couleurs_cultures.get(c, "#2ECC71") for c in seq],
            line=dict(color="white", width=1.5),
        ),
        text=[f"{r:,.0f} FCFA" for r in revs],
        textposition="outside",
    ))
    fig_rev.update_layout(
        title="Revenu net par saison (FCFA/ha)",
        plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        showlegend=False,
        height=350,
        yaxis=dict(gridcolor="#2a2a2a"),
    )
    st.plotly_chart(fig_rev, use_container_width=True)

with tab2:
    fig_az = go.Figure()
    fig_az.add_trace(go.Scatter(
        x=list(range(n_saisons + 1)),
        y=az,
        mode="lines+markers+text",
        text=[f"{v} kg" for v in az],
        textposition="top center",
        line=dict(color="#2ECC71", width=2.5),
        marker=dict(size=12, color="#2ECC71", line=dict(color="white", width=2)),
        fill="tozeroy",
        fillcolor="rgba(46,204,113,0.1)",
    ))
    # Zone critique
    fig_az.add_hrect(y0=0, y1=80, fillcolor="rgba(239,83,80,0.08)",
                     line_width=0, annotation_text="Zone de carence N", annotation_position="top right")
    fig_az.add_hrect(y0=140, y1=200, fillcolor="rgba(46,204,113,0.08)",
                     line_width=0, annotation_text="Zone idéale N", annotation_position="top right")
    fig_az.update_layout(
        title="Évolution de la teneur en azote du sol (kg N/ha)",
        xaxis=dict(tickvals=list(range(n_saisons+1)),
                   ticktext=["Initial"]+[f"Après S{i+1}" for i in range(n_saisons)],
                   gridcolor="#2a2a2a"),
        yaxis=dict(gridcolor="#2a2a2a", range=[0, 220]),
        plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA"),
        height=350,
    )
    st.plotly_chart(fig_az, use_container_width=True)

with tab3:
    # Quelques séquences alternatives pour comparaison
    try:
        if len(cultures_choisies) <= 4 and n_saisons <= 3:
            with st.spinner("Évaluation de toutes les séquences valides..."):
                toutes = opt.toutes_sequences(azote_initial)[:10]  # top 10

            noms_seq = [" → ".join([f"{ICONES.get(c,'')} {c}" for c in t["sequence"]]) for t in toutes]
            valeurs = [t["valeur"] for t in toutes]
            couleurs_bar = ["#2ECC71" if i == 0 else "#444" for i in range(len(valeurs))]

            fig_comp = go.Figure(go.Bar(
                y=noms_seq[::-1],
                x=valeurs[::-1],
                orientation="h",
                marker=dict(color=couleurs_bar[::-1]),
                text=[f"{v:.0f}" for v in valeurs[::-1]],
                textposition="inside",
            ))
            fig_comp.update_layout(
                title=f"Top {len(valeurs)} séquences — {'Revenu FCFA/ha' if objectif=='revenu' else 'Rendement kg/ha'}",
                plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
                font=dict(color="#FAFAFA"),
                height=max(300, len(valeurs) * 40),
                xaxis=dict(gridcolor="#2a2a2a"),
            )
            st.plotly_chart(fig_comp, use_container_width=True)
        else:
            st.info("Comparaison complète disponible pour ≤4 cultures et ≤3 saisons (espace de recherche limité à 10).")
    except Exception as e:
        st.warning(f"Comparaison impossible : {e}")

# ── Principe DP ────────────────────────────────────────────────────────────────
st.subheader("📐 Principe de la Programmation Dynamique")

col_dp1, col_dp2 = st.columns(2)
with col_dp1:
    st.markdown("""
    **Formulation de Bellman :**
    """)
    st.latex(r"V^*(s, t) = \max_{a \in \mathcal{A}} \left[ r(s, a) + V^*(s', t+1) \right]")
    st.markdown(r"""
    - $s$ = état du sol (teneur en azote discrétisée)
    - $a$ = culture choisie cette saison
    - $r(s,a)$ = revenu immédiat (modèle de Mitscherlich)
    - $s' = s + \Delta N(a)$ : transition selon la culture
    """)

with col_dp2:
    st.markdown("""
    **Complexité :**

    | | DP (notre méthode) | Brute Force |
    |---|---|---|
    | Complexité | O(N·|S|·|A|) | O(|A|ᴺ) |
    | 4 cultures, 4 saisons | **96 calculs** | 256 calculs |
    | 6 cultures, 8 saisons | **288 calculs** | 1,679,616 calculs |

    La DP est **exponentiellement plus efficace** pour les grands horizons.
    """)
