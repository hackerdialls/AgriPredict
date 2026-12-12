"""
Page 2 — Solveurs Itératifs (Jacobi · Gauss-Seidel · SOR)
LE CŒUR ACADÉMIQUE du projet — démonstration interactive des 3 méthodes.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import math
import time

from agripredict_core.numerics.iterative_solvers import (
    jacobi, gauss_seidel, sor,
    comparer_solveurs,
    matrice_poisson_1d,
    omega_optimal_tridiagonal,
)

st.set_page_config(page_title="Solveurs Itératifs · AgriPredict", page_icon="⚙️", layout="wide")

# CSS
st.markdown("""
<style>
.metric-box {
    background:#1A1F2E; border-radius:10px; padding:14px 18px;
    border-left:4px solid; margin-bottom:10px; text-align:center;
}
.formula-box {
    background:#0D1B2A; border:1px solid #2ECC71; border-radius:8px;
    padding:14px 18px; font-family:monospace; font-size:0.9rem; color:#2ECC71;
    margin:10px 0;
}
</style>
""", unsafe_allow_html=True)

st.title("⚙️ Solveurs Itératifs — Jacobi · Gauss-Seidel · SOR")
st.markdown("""
Comparaison interactive des trois méthodes itératives pour résoudre
**Ax = b** — pilier de la modélisation numérique en agronomie.
""")

st.divider()

# ── Sidebar paramètres ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Paramètres")
    st.markdown("---")

    taille_n = st.slider("Taille du système n", min_value=5, max_value=200, value=30, step=5)
    omega = st.slider("Paramètre ω (SOR)", min_value=1.0, max_value=1.99,
                      value=float(omega_optimal_tridiagonal(taille_n)), step=0.01,
                      help="ω = 1 : équivalent Gauss-Seidel. Optimal ≈ 1.7–1.9 pour systèmes tridiagonaux.")
    tolerance = st.select_slider("Tolérance ε",
                                  options=[1e-4, 1e-6, 1e-8, 1e-10, 1e-12],
                                  value=1e-10,
                                  format_func=lambda x: f"{x:.0e}")
    max_iter = st.number_input("Iterations max", min_value=100, max_value=5000, value=2000, step=100)

    st.markdown("---")
    systeme_choisi = st.selectbox("Système prédéfini", [
        "Poisson 1D (équation de diffusion)",
        "Matrice de diffusion sol (Crank-Nicolson)",
        "Personnalisé 3×3",
    ])

    omega_auto = omega_optimal_tridiagonal(taille_n)
    st.info(f"**ω optimal théorique** = {omega_auto:.4f}\n\n"
            f"(Formule de Young : 2/(1+√(1−ρ²)))")

# ── Construction du système ───────────────────────────────────────────────────
if systeme_choisi == "Poisson 1D (équation de diffusion)":
    A, b = matrice_poisson_1d(taille_n)
    description_sys = f"Laplacien discret 1D — {taille_n}×{taille_n} · −u'' = 1 sur [0,1]"

elif systeme_choisi == "Matrice de diffusion sol (Crank-Nicolson)":
    from agripredict_core.numerics.iterative_solvers import matrice_diffusion_sol
    A, b = matrice_diffusion_sol(taille_n, D=0.5, dt=0.1, dx=0.1)
    # Remplir b avec un profil initial gaussien
    b = [math.exp(-0.5 * ((i / taille_n - 0.3) / 0.1) ** 2) * 100.0 for i in range(taille_n)]
    description_sys = f"Diffusion sol CN — {taille_n}×{taille_n} · D=0.5 cm²/j"

else:
    st.markdown("### ✏️ Système 3×3 personnalisé")
    col1, col2, col3 = st.columns(3)
    A = [
        [float(st.number_input("A[0][0]", value=4.0, key="a00")),
         float(st.number_input("A[0][1]", value=-1.0, key="a01")),
         float(st.number_input("A[0][2]", value=0.0, key="a02"))],
        [float(st.number_input("A[1][0]", value=-1.0, key="a10")),
         float(st.number_input("A[1][1]", value=4.0, key="a11")),
         float(st.number_input("A[1][2]", value=-1.0, key="a12"))],
        [float(st.number_input("A[2][0]", value=0.0, key="a20")),
         float(st.number_input("A[2][1]", value=-1.0, key="a21")),
         float(st.number_input("A[2][2]", value=4.0, key="a22"))],
    ]
    b = [
        float(st.number_input("b[0]", value=1.0, key="b0")),
        float(st.number_input("b[1]", value=2.0, key="b1")),
        float(st.number_input("b[2]", value=1.0, key="b2")),
    ]
    taille_n = 3
    description_sys = "Système personnalisé 3×3"

# ── Lancement des calculs ─────────────────────────────────────────────────────
if st.button("▶ Lancer la comparaison", type="primary", use_container_width=True):
    st.session_state["run"] = True

if st.session_state.get("run", False):
    with st.spinner("Calcul en cours..."):
        resultats = comparer_solveurs(A, b, omega=omega, tolerance=tolerance,
                                       max_iterations=max_iter)

    meta = resultats["meta"]
    res_j = resultats["Jacobi"]
    res_gs = resultats["Gauss-Seidel"]
    res_sor = resultats["SOR"]

    st.success(f"✅ Calcul terminé — Système : {description_sys}")

    # ── Tableau de comparaison ────────────────────────────────────────────────
    st.subheader("📊 Résultats comparatifs")
    col1, col2, col3 = st.columns(3)

    def afficher_carte_methode(col, res, couleur, emoji):
        with col:
            converge_txt = "✅ Convergé" if res["converge"] else "⚠️ Non convergé"
            st.markdown(f"""
            <div class="metric-box" style="border-color:{couleur}">
                <div style="font-size:1.1rem;font-weight:700;color:{couleur}">{emoji} {res['methode']}</div>
                <div style="font-size:1.8rem;font-weight:700;color:white;margin:8px 0">{res['iterations']}</div>
                <div style="color:#9ca3af;font-size:0.8rem">itérations</div>
                <div style="margin-top:8px;font-size:0.85rem">{converge_txt}</div>
                <div style="font-size:0.78rem;color:#9ca3af">Temps : {res['temps_s']*1000:.2f} ms</div>
                <div style="font-size:0.78rem;color:#9ca3af">‖Ax−b‖∞ = {res['residu_vrai']:.2e}</div>
            </div>
            """, unsafe_allow_html=True)

    afficher_carte_methode(col1, res_j, "#EF5350", "🔴")
    afficher_carte_methode(col2, res_gs, "#FFA726", "🟠")
    afficher_carte_methode(col3, res_sor, "#2ECC71", "🟢")

    # Métriques d'accélération
    st.markdown("<br>", unsafe_allow_html=True)
    cola, colb, colc, cold = st.columns(4)
    it_j = max(1, res_j["iterations"])
    it_gs = max(1, res_gs["iterations"])
    it_sor = max(1, res_sor["iterations"])

    cola.metric("GS vs Jacobi", f"{it_j/it_gs:.1f}×", "plus rapide")
    colb.metric("SOR vs Jacobi", f"{it_j/it_sor:.1f}×", "plus rapide")
    colc.metric("SOR vs GS", f"{it_gs/it_sor:.1f}×", "plus rapide")
    cold.metric("ω utilisé", f"{omega:.4f}", f"ω_opt={omega_optimal_tridiagonal(taille_n):.4f}")

    # ── Graphique de convergence principal ────────────────────────────────────
    st.subheader("📉 Courbes de convergence")
    tab1, tab2 = st.tabs(["📊 Résidu relatif (log₁₀)", "📈 Évolution comparée"])

    with tab1:
        fig = go.Figure()

        data_methodes = [
            ("Jacobi", res_j, "#EF5350", "dash"),
            ("Gauss-Seidel", res_gs, "#FFA726", "dot"),
            ("SOR", res_sor, "#2ECC71", "solid"),
        ]

        for nom, res, couleur, style in data_methodes:
            log_res = [math.log10(max(r, 1e-16)) for r in res["residus"]]
            fig.add_trace(go.Scatter(
                x=list(range(1, len(log_res) + 1)),
                y=log_res,
                name=f"{res['methode']} ({res['iterations']} it.)",
                line=dict(color=couleur, width=2.5, dash=style),
                mode="lines",
                hovertemplate=f"<b>{nom}</b><br>Itération: %{{x}}<br>log₁₀(r): %{{y:.3f}}<extra></extra>",
            ))

        fig.add_hline(
            y=math.log10(tolerance),
            line_dash="longdash",
            line_color="#9ca3af",
            annotation_text=f"ε = {tolerance:.0e}",
            annotation_position="right",
        )

        fig.update_layout(
            xaxis_title="Numéro d'itération",
            yaxis_title="log₁₀(résidu relatif)",
            plot_bgcolor="#1A1F2E",
            paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA", size=12),
            legend=dict(bgcolor="#1A1F2E", bordercolor="#444", borderwidth=1, x=0.7, y=0.95),
            hovermode="x unified",
            height=450,
        )
        fig.update_xaxes(gridcolor="#2a2a2a", zeroline=False)
        fig.update_yaxes(gridcolor="#2a2a2a", zeroline=False)
        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        # Nombre d'itérations comme histogramme comparatif
        fig2 = go.Figure()
        methodes_noms = ["Jacobi", "Gauss-Seidel", f"SOR(ω={omega:.3f})"]
        iterations_vals = [res_j["iterations"], res_gs["iterations"], res_sor["iterations"]]
        temps_vals = [res_j["temps_s"]*1000, res_gs["temps_s"]*1000, res_sor["temps_s"]*1000]
        couleurs_bar = ["#EF5350", "#FFA726", "#2ECC71"]

        fig2.add_trace(go.Bar(
            name="Itérations",
            x=methodes_noms,
            y=iterations_vals,
            marker_color=couleurs_bar,
            text=iterations_vals,
            textposition="outside",
            yaxis="y",
        ))

        fig2.update_layout(
            title="Nombre d'itérations à convergence",
            plot_bgcolor="#1A1F2E",
            paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            showlegend=False,
            height=380,
        )
        fig2.update_yaxes(gridcolor="#2a2a2a", title="Itérations")
        st.plotly_chart(fig2, use_container_width=True)

    # ── Solution visualisée ───────────────────────────────────────────────────
    st.subheader("🔍 Solution x* (SOR)")

    if taille_n <= 100:
        fig3 = go.Figure()
        x_sol = res_sor["solution"]
        fig3.add_trace(go.Scatter(
            x=list(range(taille_n)),
            y=x_sol,
            mode="lines+markers",
            line=dict(color="#2ECC71", width=2),
            marker=dict(size=5, color="#2ECC71"),
            name="Solution SOR",
        ))
        if taille_n == 30 and systeme_choisi.startswith("Poisson"):
            # Solution analytique : u(x) = x(1-x)/2
            x_norm = [i / (taille_n - 1) for i in range(taille_n)]
            u_exact = [xi * (1 - xi) / 2 for xi in x_norm]
            fig3.add_trace(go.Scatter(
                x=list(range(taille_n)), y=u_exact,
                mode="lines", line=dict(color="#FFA726", dash="dash", width=2),
                name="Solution exacte u(x) = x(1-x)/2"
            ))
        fig3.update_layout(
            xaxis_title="Indice i",
            yaxis_title="x_i*",
            plot_bgcolor="#1A1F2E", paper_bgcolor="#0E1117",
            font=dict(color="#FAFAFA"),
            legend=dict(bgcolor="#1A1F2E"),
            height=300,
        )
        fig3.update_xaxes(gridcolor="#2a2a2a")
        fig3.update_yaxes(gridcolor="#2a2a2a")
        st.plotly_chart(fig3, use_container_width=True)

    # ── Formules mathématiques ────────────────────────────────────────────────
    st.subheader("📐 Formules implémentées")
    col_f1, col_f2, col_f3 = st.columns(3)

    with col_f1:
        st.markdown("**Jacobi**")
        st.markdown(r"""
        $$x_i^{(k+1)} = \frac{b_i - \sum_{j \neq i} a_{ij} x_j^{(k)}}{a_{ii}}$$
        """)
        st.markdown('<div class="formula-box">Utilise uniquement x^(k)</div>', unsafe_allow_html=True)

    with col_f2:
        st.markdown("**Gauss-Seidel**")
        st.markdown(r"""
        $$x_i^{(k+1)} = \frac{b_i - \sum_{j<i} a_{ij} x_j^{(k+1)} - \sum_{j>i} a_{ij} x_j^{(k)}}{a_{ii}}$$
        """)
        st.markdown('<div class="formula-box">Exploite x^(k+1) dès disponible</div>', unsafe_allow_html=True)

    with col_f3:
        st.markdown("**SOR**")
        st.markdown(r"""
        $$x_i^{(k+1)} = (1-\omega) x_i^{(k)} + \omega \cdot x_i^{GS}$$
        $$\omega_{opt} = \frac{2}{1 + \sqrt{1 - \rho(B_J)^2}}$$
        """)
        st.markdown('<div class="formula-box">ω ∈ ]0,2[ pour convergence</div>', unsafe_allow_html=True)

else:
    st.info("👆 Cliquez sur **▶ Lancer la comparaison** pour démarrer.")
    st.markdown("""
    Cette page permet de comparer interactivement les trois solveurs itératifs
    implémentés **from scratch** en Python pur (sans NumPy pour les algorithmes de base).

    **Paramètres disponibles :**
    - Taille du système n (jusqu'à 200×200)
    - Paramètre ω de relaxation pour SOR
    - Tolérance de convergence
    - Choix du système prédéfini
    """)
