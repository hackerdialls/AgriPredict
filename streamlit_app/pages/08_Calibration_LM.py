"""
Page 08 — Calibration par Levenberg-Marquardt.

Démonstration scientifique détaillée de l'algorithme LM :
    - Calibration interactive sur données terrain
    - Convergence de λ et du RMSE itération par itération
    - Comparaison logistique / Gompertz / Richards
    - Analyse des résidus et diagnostics statistiques
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import math

from agripredict_core.crop.calibration import calibrer_modele_croissance
from agripredict_core.crop.growth_models import (
    modele_logistique, modele_gompertz, modele_richards,
    obtenir_parametres, PARAMETRES_REFERENCE,
)
from agripredict_core.numerics.levenberg_marquardt import levenberg_marquardt

st.set_page_config(
    page_title="Calibration LM · AgriPredict",
    page_icon="🎯",
    layout="wide",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.formula-box {
    background: #0D1B2A;
    border: 1px solid #2ECC71;
    border-radius: 10px;
    padding: 16px 20px;
    font-family: 'Courier New', monospace;
    font-size: 0.92rem;
    color: #2ECC71;
    margin: 10px 0;
}
.param-card {
    background: #1A1F2E;
    border: 1px solid #2a3352;
    border-radius: 10px;
    padding: 14px;
    text-align: center;
}
.param-val { font-size: 1.5rem; font-weight: 700; }
.param-label { font-size: 0.75rem; color: #9ca3af; text-transform: uppercase; }
.algo-step {
    background: #1A1F2E;
    border-left: 4px solid #2ECC71;
    border-radius: 0 8px 8px 0;
    padding: 12px 16px;
    margin-bottom: 8px;
    font-size: 0.88rem;
}
.badge-ok  { background:rgba(46,204,113,0.15); color:#2ECC71;
             border:1px solid #2ECC71; border-radius:20px;
             padding:2px 10px; font-size:0.8rem; }
.badge-warn{ background:rgba(249,168,37,0.15); color:#F9A825;
             border:1px solid #F9A825; border-radius:20px;
             padding:2px 10px; font-size:0.8rem; }
</style>
""", unsafe_allow_html=True)

# ── En-tête ───────────────────────────────────────────────────────────────────
st.title("🎯 Calibration — Algorithme de Levenberg-Marquardt")
st.markdown("""
Calibration des **modèles de croissance** des cultures ivoiriennes par
l'algorithme de **Levenberg-Marquardt (LM)** — méthode des moindres carrés
non linéaires qui combine Gauss-Newton et gradient descendant.
""")
st.divider()

# ── Sidebar ───────────────────────────────────────────────────────────────────
CULTURES = {
    "🌽 Maïs":    "mais",
    "🌾 Riz":     "riz",
    "🌿 Manioc":  "manioc",
    "🥔 Igname":  "igname",
    "🍫 Cacao":   "cacao",
    "☕ Café":    "cafe",
}

with st.sidebar:
    st.markdown("## 🎯 Paramètres LM")
    st.markdown("---")

    culture_label = st.selectbox("Culture", list(CULTURES.keys()))
    culture = CULTURES[culture_label]
    ref = obtenir_parametres(culture)

    modele_choisi = st.selectbox(
        "Modèle de croissance",
        ["logistique", "gompertz", "richards"],
        index=["logistique", "gompertz", "richards"].index(ref["modele"]),
        help="Logistique : symétrique · Gompertz : inflexion précoce · Richards : flexible",
    )

    st.markdown("---")
    st.markdown("**Hyperparamètres LM**")
    lambda_init = st.select_slider(
        "λ initial",
        options=[1e-4, 1e-3, 1e-2, 1e-1, 1.0],
        value=1e-3,
        format_func=lambda x: f"{x:.0e}",
    )
    tolerance = st.select_slider(
        "Tolérance",
        options=[1e-4, 1e-6, 1e-8, 1e-10],
        value=1e-8,
        format_func=lambda x: f"{x:.0e}",
    )
    max_iter = st.number_input("Itérations max", 50, 1000, 500, step=50)

    st.markdown("---")
    st.markdown("**Données terrain**")
    n_pts = st.slider("Nombre de mesures", 4, 12, 6)

    # Données synthétiques de référence par culture
    duree = ref["duree_jours"]
    p0 = ref["params_init"]

    def _generer_donnees_demo(culture_key, n):
        """Génère des mesures réalistes avec bruit pour la démo."""
        import random
        random.seed(42)
        ref_loc = obtenir_parametres(culture_key)
        p = ref_loc["params_init"]
        duree_loc = ref_loc["duree_jours"]
        jours_base = [round(i * duree_loc / (n - 1)) for i in range(n)]
        bruit_niveau = p[0] * 0.08  # 8 % de bruit

        if ref_loc["modele"] == "logistique":
            vals = [modele_logistique(j, p) + random.gauss(0, bruit_niveau)
                    for j in jours_base]
        else:
            vals = [modele_gompertz(j, p) + random.gauss(0, bruit_niveau)
                    for j in jours_base]
        vals = [max(0.0, v) for v in vals]
        return jours_base, vals

    jours_demo, bio_demo = _generer_donnees_demo(culture, n_pts)

    jours, biomasses = [], []
    for i in range(n_pts):
        c1, c2 = st.columns(2)
        j = c1.number_input(f"Jour {i+1}", 0, duree + 30, jours_demo[i], key=f"j{i}")
        b = c2.number_input(f"kg/ha {i+1}", 0, 50000, int(bio_demo[i]), step=100, key=f"b{i}")
        jours.append(float(j))
        biomasses.append(float(b))

# ─────────────────────────────────────────────────────────────────────────────
# Calcul principal
# ─────────────────────────────────────────────────────────────────────────────

@st.cache_data(show_spinner=False)
def _calibrer(culture_key, modele, jours_t, biomasses_t, lam, tol, max_it):
    return calibrer_modele_croissance(
        culture=culture_key,
        jours_mesures=list(jours_t),
        biomasse_mesures=list(biomasses_t),
        modele=modele,
    )

@st.cache_data(show_spinner=False)
def _calibrer_tous_modeles(culture_key, jours_t, biomasses_t):
    resultats = {}
    for m in ["logistique", "gompertz", "richards"]:
        try:
            resultats[m] = calibrer_modele_croissance(
                culture=culture_key,
                jours_mesures=list(jours_t),
                biomasse_mesures=list(biomasses_t),
                modele=m,
            )
        except Exception as e:
            resultats[m] = {"erreur": str(e)}
    return resultats

# Vérification compatibilité Richards (4 paramètres) avec la culture
_ref_n_params = len(ref["params_init"])
if modele_choisi == "richards" and _ref_n_params < 4:
    st.warning(
        f"Le modèle **Richards** nécessite 4 paramètres. "
        f"La culture **{culture_label}** est configurée pour le modèle "
        f"**{ref['modele']}** ({_ref_n_params} paramètres). "
        f"Utilisez Richards avec **Manioc** ou **Igname**, ou choisissez "
        f"un autre modèle."
    )
    calibration_ok = False
else:
    with st.spinner("Calibration en cours…"):
        try:
            res = _calibrer(
                culture, modele_choisi,
                tuple(jours), tuple(biomasses),
                lambda_init, tolerance, max_iter,
            )
            calibration_ok = True
        except Exception as exc:
            st.error(f"Erreur de calibration : {exc}")
            calibration_ok = False

# ─────────────────────────────────────────────────────────────────────────────
# Onglets
# ─────────────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Courbe ajustée",
    "⚙️ Convergence LM",
    "🔬 Comparaison des modèles",
    "📊 Analyse des résidus",
])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — Courbe ajustée
# ═════════════════════════════════════════════════════════════════════════════
with tab1:
    if not calibration_ok:
        st.stop()

    col_metrics, col_chart = st.columns([1, 3])

    with col_metrics:
        st.markdown("**Qualité d'ajustement**")

        badge_r2 = "badge-ok" if res["r2"] >= 0.95 else "badge-warn"
        badge_cv = "badge-ok" if res["converge"] else "badge-warn"
        st.markdown(f"""
        <div class="param-card" style="margin-bottom:10px">
            <div class="param-val" style="color:#2ECC71">{res['r2']:.4f}</div>
            <div class="param-label">R² — coefficient de détermination</div>
        </div>
        <div class="param-card" style="margin-bottom:10px">
            <div class="param-val" style="color:#FFA726">{res['rmse']:.1f}</div>
            <div class="param-label">RMSE (kg/ha)</div>
        </div>
        <div class="param-card" style="margin-bottom:10px">
            <div class="param-val" style="color:#29B6F6">{res['iterations_lm']}</div>
            <div class="param-label">Itérations LM</div>
        </div>
        """, unsafe_allow_html=True)

        etat = "✅ Convergé" if res["converge"] else "⚠️ Non convergé"
        couleur_etat = "#2ECC71" if res["converge"] else "#F9A825"
        st.markdown(f'<div style="color:{couleur_etat};font-weight:700;font-size:1rem;'
                    f'text-align:center;margin-top:6px">{etat}</div>', unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("**Paramètres optimaux**")

        if modele_choisi == "logistique":
            noms_params = ["L (rendement max)", "k (taux)", "t₀ (inflexion)"]
            unites = ["kg/ha", "1/j", "j"]
        elif modele_choisi == "gompertz":
            noms_params = ["a (asymptote)", "b (dépl.)", "c (taux)"]
            unites = ["kg/ha", "—", "1/j"]
        else:
            noms_params = ["L (max)", "k (taux)", "t₀ (inflexion)", "ν (asymétrie)"]
            unites = ["kg/ha", "1/j", "j", "—"]

        for nom, val, unite in zip(noms_params, res["params_opt"], unites):
            st.markdown(f"""
            <div style="display:flex;justify-content:space-between;
                        background:#1A1F2E;border-radius:6px;
                        padding:6px 10px;margin-bottom:6px;font-size:0.85rem">
                <span style="color:#9ca3af">{nom}</span>
                <span style="color:#FAFAFA;font-weight:600">{val:.3f} <small style="color:#9ca3af">{unite}</small></span>
            </div>
            """, unsafe_allow_html=True)

    with col_chart:
        fig = go.Figure()

        # Courbe ajustée
        fig.add_trace(go.Scatter(
            x=res["jours_courbe"],
            y=res["courbe_ajustee"],
            name=f"Modèle {modele_choisi} (LM)",
            line=dict(color="#2ECC71", width=2.5),
            mode="lines",
        ))

        # Points de mesure
        fig.add_trace(go.Scatter(
            x=res["jours_mesures"],
            y=res["biomasse_mesures"],
            name="Mesures terrain",
            mode="markers",
            marker=dict(color="#F9A825", size=10, symbol="circle",
                        line=dict(color="#FAFAFA", width=1.5)),
        ))

        # Bande d'erreur ±RMSE
        rmse = res["rmse"]
        sup = [v + rmse for v in res["courbe_ajustee"]]
        inf = [max(0, v - rmse) for v in res["courbe_ajustee"]]
        fig.add_trace(go.Scatter(
            x=res["jours_courbe"] + res["jours_courbe"][::-1],
            y=sup + inf[::-1],
            fill="toself",
            fillcolor="rgba(46,204,113,0.08)",
            line=dict(color="rgba(255,255,255,0)"),
            name=f"±RMSE ({rmse:.0f} kg/ha)",
            hoverinfo="skip",
        ))

        fig.update_layout(
            title=f"Ajustement {modele_choisi.capitalize()} — {culture_label} "
                  f"(R²={res['r2']:.4f})",
            xaxis_title="Jours depuis la plantation",
            yaxis_title=f"Biomasse ({ref['unite']})",
            plot_bgcolor="#1A1F2E",
            paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA", size=12),
            legend=dict(bgcolor="#1A1F2E", bordercolor="#2ECC71", borderwidth=1),
            hovermode="x unified",
            height=420,
        )
        fig.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
        fig.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
        st.plotly_chart(fig, use_container_width=True)

    # Formule mathématique
    st.markdown("**Formule du modèle**")
    if modele_choisi == "logistique":
        p = res["params_opt"]
        st.markdown(f"""
        <div class="formula-box">
        Modèle logistique (Verhulst 1838) :<br><br>
        &nbsp;&nbsp;&nbsp;f(t) = L / (1 + exp(-k·(t - t₀)))<br><br>
        Paramètres calibrés :<br>
        &nbsp;&nbsp;&nbsp;L  = {p[0]:.2f} kg/ha &nbsp;(capacité limite)<br>
        &nbsp;&nbsp;&nbsp;k  = {p[1]:.5f} j⁻¹ &nbsp;(taux de croissance)<br>
        &nbsp;&nbsp;&nbsp;t₀ = {p[2]:.2f} j &nbsp;&nbsp;(point d'inflexion)
        </div>
        """, unsafe_allow_html=True)
    elif modele_choisi == "gompertz":
        p = res["params_opt"]
        t_inf = math.log(p[1]) / p[2] if p[1] > 0 and p[2] > 0 else float("nan")
        st.markdown(f"""
        <div class="formula-box">
        Modèle de Gompertz (1825) :<br><br>
        &nbsp;&nbsp;&nbsp;f(t) = a · exp(-b · exp(-c·t))<br><br>
        Paramètres calibrés :<br>
        &nbsp;&nbsp;&nbsp;a = {p[0]:.2f} kg/ha &nbsp;(asymptote)<br>
        &nbsp;&nbsp;&nbsp;b = {p[1]:.4f} &nbsp;&nbsp;&nbsp;(déplacement horizontal)<br>
        &nbsp;&nbsp;&nbsp;c = {p[2]:.5f} j⁻¹ &nbsp;(taux de croissance)<br><br>
        t* = ln(b)/c = {t_inf:.1f} j &nbsp;(point d'inflexion)
        </div>
        """, unsafe_allow_html=True)
    else:
        p = res["params_opt"]
        st.markdown(f"""
        <div class="formula-box">
        Modèle de Richards (Von Bertalanffy généralisé) :<br><br>
        &nbsp;&nbsp;&nbsp;f(t) = L / (1 + ν·exp(-k·(t - t₀)))^(1/ν)<br><br>
        Paramètres calibrés :<br>
        &nbsp;&nbsp;&nbsp;L  = {p[0]:.2f} kg/ha &nbsp;(rendement max)<br>
        &nbsp;&nbsp;&nbsp;k  = {p[1]:.5f} j⁻¹ &nbsp;(taux de croissance)<br>
        &nbsp;&nbsp;&nbsp;t₀ = {p[2]:.2f} j &nbsp;&nbsp;(inflexion)<br>
        &nbsp;&nbsp;&nbsp;ν  = {p[3]:.4f} &nbsp;&nbsp;&nbsp;(asymétrie, ν=1 → logistique)
        </div>
        """, unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — Convergence LM
# ═════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("Convergence de l'algorithme Levenberg-Marquardt")

    col_desc, col_conv = st.columns([1, 2])

    with col_desc:
        st.markdown("**Principe de l'algorithme**")
        for num, (titre, detail) in enumerate([
            ("Calcul du Jacobien J",
             "Différences finies centrées : J[i][j] = ∂f(xᵢ; p)/∂pⱼ"),
            ("Mise à jour augmentée",
             "(JᵀJ + λ·diag(JᵀJ))·Δp = Jᵀ·r"),
            ("Test d'acceptation",
             "Si F(p+Δp) < F(p) : accepter, λ ÷ 10"),
            ("Rejet prudent",
             "Sinon : rejeter Δp, λ × 10"),
            ("Convergence",
             "‖gradient‖ < tolérance → arrêt"),
        ], 1):
            st.markdown(f"""
            <div class="algo-step">
                <span style="color:#2ECC71;font-weight:700">Étape {num}.</span>
                <span style="color:#FAFAFA;font-weight:600"> {titre}</span><br>
                <span style="color:#9ca3af;font-size:0.82rem">{detail}</span>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("**Rôle de λ**")
        st.markdown("""
        | λ grand | λ petit |
        |---------|---------|
        | ≈ gradient descendant | ≈ Gauss-Newton |
        | Robuste, lent | Rapide, sensible |
        | Loin de la solution | Près de la solution |
        """)

    with col_conv:
        hist = res.get("historique_rmse", [])
        if len(hist) > 1:
            fig_conv = go.Figure()
            fig_conv.add_trace(go.Scatter(
                x=list(range(1, len(hist) + 1)),
                y=hist,
                mode="lines+markers",
                line=dict(color="#2ECC71", width=2),
                marker=dict(size=5, color="#2ECC71"),
                name="RMSE",
            ))
            fig_conv.update_layout(
                title="Évolution du RMSE au fil des itérations LM",
                xaxis_title="Itération acceptée",
                yaxis_title="RMSE (kg/ha)",
                plot_bgcolor="#1A1F2E",
                paper_bgcolor="#0E1117",
                font=dict(color="#FAFAFA", size=12),
                height=300,
                margin=dict(t=40, b=30),
            )
            fig_conv.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
            fig_conv.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
            st.plotly_chart(fig_conv, use_container_width=True)

            # Taux de réduction
            if hist[0] > 0:
                reduction = (1 - hist[-1] / hist[0]) * 100
                col_a, col_b, col_c = st.columns(3)
                col_a.metric("RMSE initial", f"{hist[0]:.1f} kg/ha")
                col_b.metric("RMSE final", f"{hist[-1]:.1f} kg/ha")
                col_c.metric("Réduction", f"{reduction:.1f} %")
        else:
            st.info("Historique RMSE indisponible (convergence immédiate ou échec).")

    # Formule de mise à jour LM
    st.markdown("---")
    st.markdown("**Formule de mise à jour**")
    st.markdown("""
    <div class="formula-box">
    Minimisation de F(p) = ½ ‖r(p)‖²  &nbsp;où&nbsp; r_i = y_i − f(x_i ; p)<br><br>
    À chaque itération :<br>
    &nbsp;&nbsp;&nbsp;(JᵀJ + λ · diag(JᵀJ)) · Δp = Jᵀ · r<br><br>
    Mise à jour (si acceptée) :<br>
    &nbsp;&nbsp;&nbsp;p ← p + Δp &nbsp;,&nbsp; λ ← λ / 10<br><br>
    Rejet :<br>
    &nbsp;&nbsp;&nbsp;λ ← λ × 10 &nbsp;(pas de mise à jour de p)
    </div>
    """, unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — Comparaison des modèles
# ═════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("Comparaison Logistique · Gompertz · Richards")

    with st.spinner("Calibration des 3 modèles…"):
        tous = _calibrer_tous_modeles(culture, tuple(jours), tuple(biomasses))

    # Tableau récapitulatif
    lignes = []
    for m, r in tous.items():
        if "erreur" in r:
            lignes.append({
                "Modèle": m.capitalize(),
                "R²": "—",
                "RMSE (kg/ha)": "—",
                "Itérations": "—",
                "Convergé": "❌",
                "Nb paramètres": "—",
            })
        else:
            lignes.append({
                "Modèle": m.capitalize(),
                "R²": f"{r['r2']:.4f}",
                "RMSE (kg/ha)": f"{r['rmse']:.1f}",
                "Itérations": r["iterations_lm"],
                "Convergé": "✅" if r["converge"] else "⚠️",
                "Nb paramètres": len(r["params_opt"]),
            })

    import pandas as pd
    df_comp = pd.DataFrame(lignes)
    st.dataframe(df_comp, use_container_width=True, hide_index=True)

    # Graphe comparatif des courbes
    fig_cmp = go.Figure()

    couleurs_modeles = {
        "logistique": "#2ECC71",
        "gompertz":   "#FFA726",
        "richards":   "#29B6F6",
    }
    tirets_modeles = {
        "logistique": "solid",
        "gompertz":   "dot",
        "richards":   "dash",
    }

    for m, r in tous.items():
        if "erreur" in r:
            continue
        r2_str = f"R²={r['r2']:.4f}"
        fig_cmp.add_trace(go.Scatter(
            x=r["jours_courbe"],
            y=r["courbe_ajustee"],
            name=f"{m.capitalize()} ({r2_str})",
            line=dict(color=couleurs_modeles[m], width=2.5,
                      dash=tirets_modeles[m]),
            mode="lines",
        ))

    # Points terrain
    fig_cmp.add_trace(go.Scatter(
        x=jours,
        y=biomasses,
        name="Mesures terrain",
        mode="markers",
        marker=dict(color="#FAFAFA", size=10, symbol="circle-open",
                    line=dict(width=2)),
    ))

    fig_cmp.update_layout(
        title=f"Ajustement comparatif — {culture_label}",
        xaxis_title="Jours depuis la plantation",
        yaxis_title=f"Biomasse ({ref['unite']})",
        plot_bgcolor="#1A1F2E",
        paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA", size=12),
        legend=dict(bgcolor="#1A1F2E", bordercolor="#2a3352", borderwidth=1),
        hovermode="x unified",
        height=400,
    )
    fig_cmp.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
    fig_cmp.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
    st.plotly_chart(fig_cmp, use_container_width=True)

    # Note si Richards a échoué
    if "erreur" in tous.get("richards", {}):
        st.info(
            "ℹ️ **Richards** indisponible pour cette culture "
            f"({_ref_n_params} paramètres de référence, Richards en requiert 4). "
            "Essayez avec Manioc ou Igname."
        )

    # Quel modèle recommander ?
    modeles_ok = {m: r for m, r in tous.items() if "erreur" not in r}
    if modeles_ok:
        meilleur = max(modeles_ok, key=lambda m: modeles_ok[m]["r2"])
        st.success(
            f"**Modèle recommandé pour {culture_label} :** "
            f"**{meilleur.capitalize()}** "
            f"(R²={modeles_ok[meilleur]['r2']:.4f}, "
            f"RMSE={modeles_ok[meilleur]['rmse']:.1f} kg/ha)"
        )
        st.caption(
            "Critère : R² maximal. Pour des données bruitées ou peu nombreuses, "
            "préférer le modèle à moins de paramètres (principe de parcimonie)."
        )

    # Explication des différences
    st.markdown("---")
    st.markdown("**Propriétés comparées**")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div style="background:#1A1F2E;border-top:4px solid #2ECC71;
                    border-radius:8px;padding:14px">
        <b style="color:#2ECC71">Logistique</b><br><br>
        • 3 paramètres<br>
        • Symétrique autour de t₀<br>
        • Valeur à l'inflexion = L/2<br>
        • Simple, robuste<br>
        • Bon pour : maïs, riz, cacao
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div style="background:#1A1F2E;border-top:4px solid #FFA726;
                    border-radius:8px;padding:14px">
        <b style="color:#FFA726">Gompertz</b><br><br>
        • 3 paramètres<br>
        • Inflexion précoce (~37 % du max)<br>
        • Décélération plus lente<br>
        • Asymétrique naturellement<br>
        • Bon pour : manioc, igname
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div style="background:#1A1F2E;border-top:4px solid #29B6F6;
                    border-radius:8px;padding:14px">
        <b style="color:#29B6F6">Richards</b><br><br>
        • 4 paramètres<br>
        • Généralise logistique + Gompertz<br>
        • ν = 1 → logistique<br>
        • ν → 0 → Gompertz<br>
        • Flexible mais sur-ajustement possible
        </div>""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 4 — Analyse des résidus
# ═════════════════════════════════════════════════════════════════════════════
with tab4:
    st.subheader("Analyse des résidus — Diagnostics statistiques")

    y_ajuste = [
        (modele_logistique if modele_choisi == "logistique"
         else modele_gompertz if modele_choisi == "gompertz"
         else modele_richards)(j, res["params_opt"])
        for j in jours
    ]
    residus = [biomasses[i] - y_ajuste[i] for i in range(len(jours))]
    residus_rel = [
        r / max(abs(biomasses[i]), 1) * 100
        for i, r in enumerate(residus)
    ]

    # Métriques
    rmse_val = math.sqrt(sum(r**2 for r in residus) / len(residus))
    mae_val  = sum(abs(r) for r in residus) / len(residus)
    max_err  = max(abs(r) for r in residus)
    moy_err  = sum(residus) / len(residus)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("RMSE", f"{rmse_val:.1f} kg/ha")
    c2.metric("MAE", f"{mae_val:.1f} kg/ha")
    c3.metric("Erreur max", f"{max_err:.1f} kg/ha")
    c4.metric("Biais moyen", f"{moy_err:.1f} kg/ha",
              help="Biais proche de 0 = modèle non biaisé")

    col_g1, col_g2 = st.columns(2)

    with col_g1:
        # Résidus vs jours
        fig_res = go.Figure()
        couleurs_pts = ["#2ECC71" if r >= 0 else "#EF5350" for r in residus]
        fig_res.add_hline(y=0, line_dash="dash", line_color="#9ca3af")
        fig_res.add_trace(go.Bar(
            x=jours,
            y=residus,
            marker_color=couleurs_pts,
            name="Résidu",
        ))
        fig_res.update_layout(
            title="Résidus bruts (yᵢ − ŷᵢ)",
            xaxis_title="Jours",
            yaxis_title="Résidu (kg/ha)",
            plot_bgcolor="#1A1F2E",
            paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA", size=11),
            height=300,
            margin=dict(t=40, b=30),
            showlegend=False,
        )
        fig_res.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
        fig_res.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
        st.plotly_chart(fig_res, use_container_width=True)

    with col_g2:
        # Résidus relatifs (%)
        fig_rel = go.Figure()
        couleurs_rel = ["#2ECC71" if r >= 0 else "#EF5350" for r in residus_rel]
        fig_rel.add_hline(y=0, line_dash="dash", line_color="#9ca3af")
        fig_rel.add_trace(go.Bar(
            x=jours,
            y=residus_rel,
            marker_color=couleurs_rel,
            name="Résidu %",
        ))
        fig_rel.update_layout(
            title="Résidus relatifs (%)",
            xaxis_title="Jours",
            yaxis_title="Résidu relatif (%)",
            plot_bgcolor="#1A1F2E",
            paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA", size=11),
            height=300,
            margin=dict(t=40, b=30),
            showlegend=False,
        )
        fig_rel.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
        fig_rel.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
        st.plotly_chart(fig_rel, use_container_width=True)

    # Valeurs ajustées vs observées
    fig_vv = go.Figure()
    val_min = min(min(biomasses), min(y_ajuste))
    val_max = max(max(biomasses), max(y_ajuste))
    fig_vv.add_trace(go.Scatter(
        x=[val_min, val_max],
        y=[val_min, val_max],
        mode="lines",
        line=dict(color="#9ca3af", dash="dash"),
        name="y = ŷ (parfait)",
    ))
    fig_vv.add_trace(go.Scatter(
        x=biomasses,
        y=y_ajuste,
        mode="markers",
        marker=dict(color="#2ECC71", size=11,
                    line=dict(color="#FAFAFA", width=1)),
        name="Points terrain",
        text=[f"Jour {int(j)}" for j in jours],
        hovertemplate="Observé : %{x:.0f}<br>Ajusté : %{y:.0f}<br>%{text}<extra></extra>",
    ))
    fig_vv.update_layout(
        title=f"Observé vs Ajusté — R²={res['r2']:.4f}",
        xaxis_title="Valeurs observées (kg/ha)",
        yaxis_title="Valeurs ajustées (kg/ha)",
        plot_bgcolor="#1A1F2E",
        paper_bgcolor="#0E1117",
        font=dict(color="#FAFAFA", size=12),
        legend=dict(bgcolor="#1A1F2E", bordercolor="#2a3352", borderwidth=1),
        height=350,
    )
    fig_vv.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
    fig_vv.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
    st.plotly_chart(fig_vv, use_container_width=True)

    # Interprétation
    st.markdown("---")
    st.markdown("**Interprétation des diagnostics**")
    interpretations = []
    if res["r2"] >= 0.98:
        interpretations.append(("✅", "R² ≥ 0.98", "Excellent ajustement — le modèle explique presque toute la variance."))
    elif res["r2"] >= 0.95:
        interpretations.append(("✅", "0.95 ≤ R² < 0.98", "Bon ajustement — acceptable pour données terrain."))
    else:
        interpretations.append(("⚠️", f"R² = {res['r2']:.3f}", "Ajustement moyen — vérifier les données ou changer de modèle."))

    if abs(moy_err) < 0.05 * rmse_val:
        interpretations.append(("✅", "Biais ≈ 0", "Modèle non biaisé systématiquement."))
    else:
        signe = "sous-estime" if moy_err < 0 else "sur-estime"
        interpretations.append(("⚠️", f"Biais = {moy_err:.1f}", f"Le modèle {signe} légèrement les observations."))

    if res["converge"]:
        interpretations.append(("✅", "Convergence", f"LM a convergé en {res['iterations_lm']} itérations."))
    else:
        interpretations.append(("⚠️", "Non convergé", "Augmenter max_iter ou ajuster les paramètres initiaux."))

    for icone, titre, msg in interpretations:
        st.markdown(f"**{icone} {titre}** — {msg}")

st.divider()
st.caption(
    "AgriPredict · M2 Génie Informatique · "
    "Université Nangui Abrogoua · Abidjan, Côte d'Ivoire · 2025-2026"
)
