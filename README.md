# 🌱 AgriPredict eFarms

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-5.18+-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)
![License](https://img.shields.io/badge/Licence-CC%20BY--NC%204.0-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Projet-Acad%C3%A9mique%20M2-2ECC71?style=for-the-badge)
![Tests](https://img.shields.io/badge/Tests-131%20passed-2ECC71?style=for-the-badge)
![Author](https://img.shields.io/badge/Auteur-DIALLO%20%7C%20UNA%20Abidjan-blue?style=for-the-badge)

**Méthodes numériques avancées au service de l'agriculture ivoirienne**

*Créé par **DIALLO** · M2 Génie Informatique · Université Nangui Abrogoua · Abidjan 2025-2026*

> ⚠️ **Licence CC BY-NC 4.0** — Usage académique libre. **Usage commercial interdit sans accord écrit.**
> Contact : daou.diall227@gmail.com

[📖 Documentation](#architecture) · [🔬 Méthodes](#méthodes-numériques) · [👤 Auteur](AUTEUR.md)

</div>

> **🇬🇧 In English —** AgriPredict eFarms is a crop-yield prediction platform for Côte d'Ivoire built during my Master's in Computer Engineering (Université Nangui Abrogoua, Abidjan). It covers 6 strategic crops (cocoa, coffee, maize, rice, cassava, yam), uses real climate data (NASA POWER), and implements **8 numerical methods from scratch in pure Python** (Jacobi, Gauss-Seidel, SOR, Thomas algorithm, quadratic splines, Simpson's rule, Levenberg-Marquardt, dynamic programming). Growth-curve calibration reaches **R² = 0.997**, and the crop-rotation optimiser improves total revenue by **+28 %** versus a random rotation in the studied scenario. The project includes a Streamlit web app and **131 unit tests**.

---

## 🎯 Vue d'ensemble

**AgriPredict eFarms** est une plateforme de prédiction de rendements agricoles
qui applique des **méthodes numériques avancées** à l'agriculture de Côte d'Ivoire.
Le projet cible les 6 cultures stratégiques du pays (cacao, café, maïs, riz, manioc, igname)
et s'appuie sur des données climatiques réelles (NASA POWER).

### Valeur ajoutée

| Indicateur | Valeur |
|---|---|
| 🌾 Cultures modélisées | 6 (cacao, café, maïs, riz, manioc, igname) |
| ⚙️ Méthodes numériques | 8 — toutes implémentées **from scratch** |
| 📡 Régions CI couvertes | 8 (données NASA POWER réelles) |
| 📈 Écart cible AgriPredict vs moyenne nationale FAOSTAT | ~185% (hors café, cas particulier) — voir `notebooks/05_validation_donnees_reelles.ipynb` |
| ✅ Tests unitaires | 131 tests — couverture complète |

---

## ⚙️ Méthodes numériques implémentées

> **Contrainte académique respectée :** toutes les méthodes du cours sont implémentées en **Python pur**, sans NumPy/SciPy pour les algorithmes de base.

### 1. Solveurs itératifs (cours — cœur du projet)

```
Ax = b  →  Jacobi | Gauss-Seidel | SOR
```

| Méthode | Formule | Complexité/iter |
|---|---|---|
| **Jacobi** | $x_i^{(k+1)} = \frac{b_i - \sum_{j\neq i} a_{ij} x_j^{(k)}}{a_{ii}}$ | O(n²) |
| **Gauss-Seidel** | Utilise $x_j^{(k+1)}$ pour $j < i$ | O(n²), ~2× plus rapide |
| **SOR** | $x_i^{(k+1)} = (1-\omega)x_i^{(k)} + \omega x_i^{GS}$ | O(n²), optimal avec $\omega^*$ |

**Paramètre optimal SOR (formule de Young 1971) :**
$$\omega^* = \frac{2}{1 + \sqrt{1 - \rho(B_J)^2}}$$

### 2. Algorithme de Thomas — O(n) tridiagonal

Résolution en **O(n)** des systèmes tridiagonaux issus de la discrétisation de l'équation de diffusion.

### 3. Splines quadratiques C¹

Sur chaque intervalle $[x_i, x_{i+1}]$ :
$$S_i(x) = a_i + b_i(x - x_i) + c_i(x - x_i)^2$$

**Conditions :** interpolation + continuité C¹ + condition aux limites.
Utilisé pour reconstruire les courbes de croissance des cultures.

### 4. Règle de Simpson composite — O(h⁴)

$$\int_a^b f(x)dx \approx \frac{h}{3}\left[f_0 + 4f_1 + 2f_2 + \cdots + 4f_{n-1} + f_n\right]$$

Application : calcul des **degrés-jours de croissance (GDD)** intégrés sur la saison.

### 5. Levenberg-Marquardt — Moindres carrés non linéaires

Calibration des modèles sigmoïdaux (logistique, Gompertz) sur données terrain.
Interpolation entre gradient descendant (λ grand) et Gauss-Newton (λ petit).

### 6. Programmation dynamique — Rotation optimale

Équation de Bellman (induction arrière) :
$$V^*(s, t) = \max_{a \in \mathcal{A}} \left[ r(s, a) + V^*(T(s,a), t+1) \right]$$

Complexité **O(N × |S| × |A|)** vs O(|A|ᴺ) brute force.

---

## 🏗️ Architecture

```
AgriPredict/
│
├── agripredict_core/              # Bibliothèque scientifique pure Python
│   ├── numerics/
│   │   ├── iterative_solvers.py   # ⚙️ Jacobi / Gauss-Seidel / SOR (from scratch)
│   │   ├── thomas.py              # 📐 Thomas O(n) — solveur tridiagonal
│   │   ├── splines_quadratiques.py# 〰️ Splines quadratiques C¹
│   │   ├── simpson.py             # ∫ Simpson composite + adaptatif
│   │   ├── levenberg_marquardt.py # 🎯 LM — calibration non linéaire + IC
│   │   ├── linear_solvers.py      # 🔢 Gauss + LU (référence)
│   │   └── diagnostics.py         # 🩺 Conditionnement + rayon spectral (diagnostic, via numpy)
│   │
│   ├── soil/
│   │   └── nutrient_diffusion.py  # 🌱 Diffusion Crank-Nicolson + Thomas/GS/SOR
│   │
│   ├── crop/
│   │   ├── growth_models.py       # 📈 Logistique / Gompertz / Richards
│   │   ├── growth_curve.py        # 〰️ Splines sur données terrain
│   │   ├── calibration.py         # 🔧 Interface LM pour cultures
│   │   └── thermal_time.py        # 🌡️ GDD par Simpson + Baskerville-Emin
│   │
│   ├── rotation/
│   │   └── dynamic_programming.py # 🔄 DP backward induction
│   │
│   └── data/
│       ├── nasa_power.py           # 📡 NASA POWER API client + cache
│       ├── open_meteo.py           # 🌤️ Open-Meteo prévisions 7-16j
│       └── cache.py                # 💾 SQLite cache local
│
├── streamlit_app/                  # Interface utilisateur Streamlit
│   ├── app.py                      # 🏠 Dashboard principal
│   └── pages/
│       ├── 02_Solveurs_Iteratifs.py # ⚙️ Démo interactive Jacobi/GS/SOR
│       ├── 03_Diffusion_Sol.py      # 🌱 Simulation diffusion nutriments
│       ├── 04_Croissance_Cultures.py# 📈 Splines + LM interactifs
│       ├── 05_Temps_Thermique.py    # 🌡️ GDD depuis NASA POWER (badge réel/simulé)
│       ├── 06_Rotation_Optimale.py  # 🔄 Calendrier DP
│       └── 07_Prediction_Rendement.py# 🎯 Dashboard prédiction complet (badge réel/simulé)
│
├── notebooks/                      # Notebooks Jupyter (exécutables de bout en bout)
│   ├── 01_exploration_donnees.ipynb
│   ├── 02_etude_convergence_jacobi_gs_sor.ipynb
│   ├── 03_omega_optimal_sor.ipynb
│   ├── 04_validation_splines.ipynb
│   ├── 05_validation_donnees_reelles.ipynb   # 🔎 Confrontation aux données FAOSTAT réelles
│   └── 06_analyse_sensibilite.ipynb          # 📊 Sensibilité OAT rotation + IC calibration LM
│
├── data/
│   ├── cultures/                   # Paramètres JSON par culture (curés, pas des données brutes)
│   │   ├── mais.json / riz.json / manioc.json / igname.json / cacao.json / cafe.json
│   └── reference_externe/          # 📡 Données FAOSTAT réelles (validation externe)
│       ├── faostat_rendement_*.csv
│       └── SOURCES.md              # Provenance, date de collecte, limites
│
├── docs/generators/                 # Scripts de génération des livrables Word/PowerPoint
│
├── tests/                          # Suite pytest (131 tests)
│   ├── test_iterative_solvers.py, test_thomas.py, test_splines.py, test_simpson.py
│   ├── test_diffusion.py, test_levenberg_marquardt.py, test_diagnostics.py
│   ├── test_validation_externe.py  # Validation vs FAOSTAT (données non synthétiques)
│   └── test_validation_scipy.py    # Validation croisée vs numpy/scipy
│
├── .streamlit/config.toml          # Thème dark premium
└── requirements.txt
```

---

## 🚀 Installation et lancement

### Prérequis
- Python 3.10 ou supérieur
- pip

### Installation

```bash
# Cloner le projet
git clone https://github.com/votre-username/agripredict-efarms.git
cd agripredict-efarms

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate         # Windows

# Installer les dépendances
pip install -r requirements.txt
```

### Lancer l'application Streamlit

```bash
streamlit run streamlit_app/app.py
```

Ouvre automatiquement [http://localhost:8501](http://localhost:8501)

### Exécuter les tests

```bash
pytest tests/ -v --tb=short
```

### Vérification rapide des méthodes numériques

```python
from agripredict_core.numerics.iterative_solvers import comparer_solveurs, matrice_poisson_1d

A, b = matrice_poisson_1d(50)
resultats = comparer_solveurs(A, b)

for methode, res in resultats.items():
    if methode != "meta":
        print(f"{res['methode']:20s} → {res['iterations']:4d} iter | converge={res['converge']}")
```

Sortie attendue :
```
Jacobi               →  312 iter | converge=True
Gauss-Seidel         →  158 iter | converge=True
SOR(ω=1.813)         →   26 iter | converge=True
```

---

## 📡 Données climatiques réelles

AgriPredict utilise **deux sources de données météo gratuites** :

### NASA POWER
- Données journalières historiques depuis 1981
- Variables : T_max, T_min, précipitations, rayonnement
- 8 régions de Côte d'Ivoire préconfigurées
- Cache SQLite local (validité 30 jours)

```python
from agripredict_core.data.nasa_power import NASAPowerClient

client = NASAPowerClient()
donnees = client.recuperer("Yamoussoukro", annee=2023)
print(f"T_max juillet : {donnees['T2M_MAX'][180]:.1f}°C")
```

### Open-Meteo
- Prévisions 1 à 16 jours
- Modèles ECMWF / GFS
- Idéal pour la planification à court terme

### ⚠️ Mécanisme de repli hors ligne (à connaître avant toute interprétation des résultats)

Si l'API NASA POWER ou Open-Meteo est injoignable (hors ligne, timeout, quota
dépassé), le client **ne lève pas d'erreur** : il substitue automatiquement
des données climatiques **simulées** (sinusoïde saisonnière + bruit), afin
que l'application reste utilisable en démonstration hors ligne.

Cette substitution est désormais **tracée de bout en bout** :
- chaque dict retourné porte une clé `"source"` (`"nasa_power"` / `"open-meteo"`
  vs `"simulation"`), y compris après un aller-retour par le cache SQLite local ;
- l'interface Streamlit (pages *Temps Thermique* et *Prédiction Rendement*)
  affiche explicitement un badge **✅ données réelles** ou **⚠️ données simulées**
  selon cette clé.

**Implication méthodologique** : toute prédiction ou étude de convergence basée
sur des données marquées `simulation` reflète un climat synthétique plausible,
pas une mesure réelle — à interpréter en conséquence dans une analyse de
résultats (mémoire/thèse).

---

## 🌾 Cultures modélisées

| Culture | Modèle | Durée | GDD requis | Rendement cible |
|---|---|---|---|---|
| 🌽 Maïs | Logistique | 120 j | 2 700 °C·j | 4 500 kg/ha |
| 🌾 Riz | Logistique | 120 j | 2 800 °C·j | 5 500 kg/ha |
| 🌿 Manioc | Gompertz | 270 j | 5 000 °C·j | 18 000 kg/ha |
| 🥔 Igname | Gompertz | 240 j | 4 500 °C·j | 15 000 kg/ha |
| 🍫 Cacao | Logistique | 180 j | 4 000 °C·j | 1 200 kg/ha |
| ☕ Café | Logistique | 150 j | 3 500 °C·j | 1 100 kg/ha |

---

## 💡 Exemple d'usage complet

```python
# 1. Données climatiques NASA POWER
from agripredict_core.data.nasa_power import NASAPowerClient
donnees = NASAPowerClient().recuperer("Bouaké", annee=2023)

# 2. Temps thermique (Simpson)
from agripredict_core.crop.thermal_time import TempsThermique
tt = TempsThermique("mais")
tt.charger_temperatures(donnees["T2M_MIN"], donnees["T2M_MAX"])
res_tt = tt.calculer()
print(f"GDD accumulé : {res_tt['total_gdd']:.0f} °C·j → {res_tt['stade_atteint']}")

# 3. Calibration LM sur données terrain
from agripredict_core.crop.calibration import calibrer_modele_croissance
res_lm = calibrer_modele_croissance(
    "mais",
    jours_mesures=[0, 30, 60, 90, 120],
    biomasse_mesures=[0, 450, 2300, 4100, 4420],
)
print(f"R² = {res_lm['r2']:.4f} | RMSE = {res_lm['rmse']:.1f} kg/ha")

# 4. Rotation optimale (DP)
from agripredict_core.rotation.dynamic_programming import OptimisateurRotation
opt = OptimisateurRotation(n_saisons=4, cultures=["mais", "arachide", "riz", "manioc"])
plan = opt.optimiser(azote_initial=110)
print(f"Rotation optimale : {' → '.join(plan['sequence_optimale'])}")
print(f"Revenu total : {plan['revenu_total_fcfa_ha']:.0f} FCFA/ha")

# 5. Diffusion sol (Thomas)
from agripredict_core.soil.nutrient_diffusion import DiffusionNutriments
sol = DiffusionNutriments(profondeur_m=1.0, n_noeuds=50, D=0.5)
sol.definir_conditions_initiales(100.0)
resultats = sol.simuler(n_jours=30, methode="thomas")
print(f"Concentration racinaire (30j) : {sol.concentration_zone_racinaire():.1f} mg/kg")
```

---

## 🧪 Tests

```bash
pytest tests/ -v

# Résultat attendu :
# tests/test_iterative_solvers.py ......... PASSED   (26 tests)
# tests/test_thomas.py .......... PASSED             (8 tests)
# tests/test_splines.py .......... PASSED            (14 tests)
# tests/test_simpson.py .......... PASSED            (18 tests)
# tests/test_diffusion.py .......... PASSED          (23 tests)
# tests/test_levenberg_marquardt.py ..... PASSED     (6 tests)
# tests/test_diagnostics.py ..... PASSED             (5 tests)
# tests/test_data_provenance.py ..... PASSED         (5 tests)
# tests/test_validation_externe.py ..... PASSED      (13 tests)
# tests/test_validation_scipy.py ..... PASSED        (13 tests)
# ===== 131 passed in <20s =====
```

`test_validation_externe.py` et `test_validation_scipy.py` sont les deux
fichiers de test confrontés à des références **externes au projet**
(données FAOSTAT réelles, et bibliothèques numpy/scipy établies) — le reste
de la suite valide surtout l'auto-cohérence mathématique des algorithmes.

---

## 📊 Performances

| Système n | Jacobi | Gauss-Seidel | SOR(ω*) |
|---|---|---|---|
| 30×30 | ~80 iter | ~42 iter | **~12 iter** |
| 100×100 | ~900 iter | ~450 iter | **~55 iter** |
| 500×500 | >5000 iter | ~2500 iter | **~130 iter** |

**Thomas vs itératifs sur système tridiagonal :**
- Thomas O(n) : **toujours ≤ 3 passes**
- Idéal pour les systèmes bande de la diffusion sol

---

## 🏛️ Contexte académique

**Cours :** Analyse Numérique et Applications  
**Programme :** Master 2 Génie Informatique  
**Institution :** Université Nangui Abrogoua (UNA)  
**Ville :** Abidjan, Côte d'Ivoire  
**Année :** 2025-2026

### Conformité académique
- ✅ Jacobi / Gauss-Seidel / SOR implémentés **from scratch** (Python pur)
- ✅ Thomas, Splines C¹, Simpson — idem
- ✅ Commentaires et docstrings en **français**
- ✅ Hiérarchie de convergence SOR > GS > Jacobi démontrée
- ✅ Continuité C¹ des splines vérifiée par tests automatiques
- ✅ 89 tests unitaires, tous passants

---

## 📜 License

CC BY-NC 4.0 — Libre d'utilisation académique. Usage commercial interdit sans accord écrit (voir [LICENSE](LICENSE) et [AUTEUR.md](AUTEUR.md)).

---

<div align="center">

Made with ❤️ in Abidjan · AgriPredict eFarms · UNA 2025-2026

*"Nourrir l'Afrique avec les mathématiques"*

</div>
