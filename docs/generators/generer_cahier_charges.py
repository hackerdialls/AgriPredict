"""
Génère le cahier des charges AgriPredict (Word .docx).
Usage : python generer_cahier_charges.py
"""

from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from datetime import date

VERT       = RGBColor(0x27, 0xAE, 0x60)
VERT_FONCE = RGBColor(0x1A, 0x7A, 0x3C)
BLEU_NUIT  = RGBColor(0x1A, 0x27, 0x44)
JAUNE      = RGBColor(0xD4, 0x8A, 0x00)
ROUGE      = RGBColor(0xC0, 0x39, 0x2B)
GRIS       = RGBColor(0x55, 0x55, 0x55)
BLANC      = RGBColor(0xFF, 0xFF, 0xFF)


def set_cell_bg(cell, rgb):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), f'{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}')
    tcPr.append(shd)


def hline(doc, couleur='27AE60', ep=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    b = OxmlElement('w:bottom')
    b.set(qn('w:val'), 'single')
    b.set(qn('w:sz'), str(ep))
    b.set(qn('w:space'), '1')
    b.set(qn('w:color'), couleur)
    pBdr.append(b)
    pPr.append(pBdr)


def h(doc, texte, niv=1, coul=VERT_FONCE):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if niv == 1 else 10)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(texte)
    r.bold = True
    r.font.color.rgb = coul
    r.font.size = Pt(15 if niv == 1 else 12 if niv == 2 else 11)


def p(doc, texte, taille=11, gras=False, coul=None,
      align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    par = doc.add_paragraph()
    par.alignment = align
    par.paragraph_format.space_before = Pt(2)
    par.paragraph_format.space_after = Pt(4)
    r = par.add_run(texte)
    r.font.size = Pt(taille)
    r.bold = gras
    if coul:
        r.font.color.rgb = coul


def bl(doc, items, taille=11, coul_puce=VERT):
    for item in items:
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.8)
        par.paragraph_format.space_before = Pt(2)
        par.paragraph_format.space_after = Pt(3)
        rp = par.add_run("▸  ")
        rp.font.color.rgb = coul_puce
        rp.font.size = Pt(taille)
        rp.bold = True
        rt = par.add_run(item)
        rt.font.size = Pt(taille)


def encadre(doc, titre, texte, coul=(0x27, 0xAE, 0x60)):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = 'Table Grid'
    cell = tbl.cell(0, 0)
    set_cell_bg(cell, (0xF0, 0xFB, 0xF4))
    par = cell.paragraphs[0]
    par.paragraph_format.left_indent = Cm(0.3)
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(4)
    if titre:
        r1 = par.add_run(titre + "\n")
        r1.bold = True
        r1.font.color.rgb = RGBColor(*coul)
        r1.font.size = Pt(11)
    r2 = par.add_run(texte)
    r2.font.size = Pt(10.5)
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcB = OxmlElement('w:tcBorders')
    for s in ['top', 'left', 'bottom', 'right']:
        b = OxmlElement(f'w:{s}')
        b.set(qn('w:val'), 'single')
        b.set(qn('w:sz'), '18')
        b.set(qn('w:color'), f'{coul[0]:02X}{coul[1]:02X}{coul[2]:02X}')
        tcB.append(b)
    tcPr.append(tcB)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def tableau(doc, donnees, entetes, largeurs=None):
    tbl = doc.add_table(rows=len(donnees) + 1, cols=len(entetes))
    tbl.style = 'Table Grid'
    for j, e in enumerate(entetes):
        cell = tbl.cell(0, j)
        set_cell_bg(cell, (0x1A, 0x7A, 0x3C))
        par = cell.paragraphs[0]
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = par.add_run(e)
        r.bold = True
        r.font.color.rgb = BLANC
        r.font.size = Pt(10)
    for i, row in enumerate(donnees):
        for j, val in enumerate(row):
            cell = tbl.cell(i + 1, j)
            if i % 2 == 0:
                set_cell_bg(cell, (0xF5, 0xFD, 0xF7))
            par = cell.paragraphs[0]
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = par.add_run(str(val))
            r.font.size = Pt(10)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


# ═════════════════════════════════════════════════════════════════════════════

def page_garde(doc):
    for _ in range(2):
        doc.add_paragraph()

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("UNIVERSITÉ NANGUI ABROGOUA")
    r.bold = True; r.font.size = Pt(14); r.font.color.rgb = BLEU_NUIT

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("UFR des Sciences et Technologies de l'Information et de la Communication")
    r.font.size = Pt(11); r.font.color.rgb = GRIS

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("Master 2 — Génie Informatique")
    r.font.size = Pt(11); r.font.color.rgb = GRIS

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("Module : Analyse Numérique et Applications")
    r.font.size = Pt(11); r.font.color.rgb = GRIS

    doc.add_paragraph()
    hline(doc, '27AE60', 20)
    doc.add_paragraph()

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("CAHIER DES CHARGES")
    r.bold = True; r.font.size = Pt(14); r.font.color.rgb = GRIS

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run("AgriPredict")
    r.bold = True; r.font.size = Pt(36); r.font.color.rgb = VERT_FONCE

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run(
        "Outil Web de Prédiction de Rendement Agricole\n"
        "et d'Optimisation des Rotations de Cultures\n"
        "en Côte d'Ivoire"
    )
    r.bold = True; r.font.size = Pt(14); r.font.color.rgb = BLEU_NUIT

    doc.add_paragraph()
    hline(doc, '27AE60', 20)

    for _ in range(5):
        doc.add_paragraph()

    # Fiche identité
    tbl = doc.add_table(rows=7, cols=2)
    tbl.style = 'Table Grid'
    infos = [
        ("Projet",         "AgriPredict"),
        ("Nature",         "Application web de prédiction agricole — projet académique"),
        ("Module",         "Analyse Numérique et Applications"),
        ("Niveau",         "Master 2 — Génie Informatique"),
        ("Institution",    "Université Nangui Abrogoua, Abidjan, Côte d'Ivoire"),
        ("Année",          "2025-2026"),
        ("Date du document", date.today().strftime("%d/%m/%Y")),
    ]
    for i, (lab, val) in enumerate(infos):
        c0 = tbl.cell(i, 0)
        c1 = tbl.cell(i, 1)
        set_cell_bg(c0, (0xE8, 0xF8, 0xEE))
        par0 = c0.paragraphs[0]
        r0 = par0.add_run(lab)
        r0.bold = True; r0.font.size = Pt(10); r0.font.color.rgb = VERT_FONCE
        par1 = c1.paragraphs[0]
        r1 = par1.add_run(val)
        r1.font.size = Pt(10)

    doc.add_page_break()


def section_identification(doc):
    h(doc, "1.  IDENTIFICATION DU PROJET", 1)
    hline(doc)

    h(doc, "1.1  Présentation générale", 2)
    p(doc,
      "AgriPredict est une application web scientifique autonome, développée en Python avec "
      "le framework Streamlit. Elle est destinée à modéliser les phénomènes agricoles par des "
      "méthodes numériques rigoureuses et à fournir des recommandations concrètes aux agriculteurs, "
      "conseillers agricoles et techniciens opérant en Côte d'Ivoire.")

    h(doc, "1.2  Périmètre du projet", 2)
    bl(doc, [
        "AgriPredict est un projet académique autonome et indépendant.",
        "Il n'est pas intégré à une autre plateforme — il fonctionne en tant qu'application standalone.",
        "Les méthodes numériques sont implémentées depuis zéro (sans librairies de calcul prêtes à l'emploi).",
        "Le projet couvre 6 cultures : cacao, café, maïs, riz, manioc, igname.",
        "Les données climatiques proviennent de sources réelles (NASA POWER, Open-Meteo).",
    ])

    h(doc, "1.3  Ce que le projet n'est PAS", 2)
    bl(doc, [
        "AgriPredict n'est pas un système de vente de produits agricoles.",
        "AgriPredict n'est pas une application mobile (c'est une application web).",
        "AgriPredict n'est pas intégré à eFarms (eFarms est une plateforme commerciale distincte).",
        "AgriPredict ne remplace pas l'expertise agronomique — il la complète avec des outils scientifiques.",
    ], coul_puce=ROUGE)

    doc.add_paragraph()


def section_contexte(doc):
    h(doc, "2.  CONTEXTE ET PROBLÉMATIQUE", 1)
    hline(doc)

    h(doc, "2.1  Contexte agricole ivoirien", 2)
    p(doc,
      "La Côte d'Ivoire est le premier producteur mondial de cacao et un acteur majeur du café. "
      "L'agriculture emploie plus de 60 % de la population active. Pourtant, les rendements des "
      "petits producteurs restent très en deçà de leur potentiel.")

    encadre(doc,
            "Problème central",
            "Les rendements réels sont inférieurs de 50 à 70 % aux rendements potentiels. "
            "La cause principale : absence d'outils scientifiques adaptés aux réalités locales.",
            coul=(0xC0, 0x39, 0x2B))

    h(doc, "2.2  Problèmes identifiés", 2)
    tableau(doc,
            [
                ["P1", "Diffusion des nutriments inconnue", "L'agriculteur ne sait pas comment l'azote se répartit dans son sol"],
                ["P2", "Croissance non modélisée", "Impossible de prédire la date de récolte avec précision"],
                ["P3", "Rotation sous-optimale", "Même culture répétée → épuisement du sol, baisse de rendement"],
                ["P4", "Cumul thermique ignoré", "Récoltes trop précoces ou trop tardives par méconnaissance des GDD"],
                ["P5", "Rendement imprévisible", "Planification financière impossible sans estimation de production"],
            ],
            ["ID", "Problème", "Conséquence"])

    doc.add_paragraph()


def section_objectifs(doc):
    h(doc, "3.  OBJECTIFS DU PROJET", 1)
    hline(doc)

    h(doc, "3.1  Objectif général", 2)
    p(doc,
      "Développer une application web scientifique qui modélise les principaux phénomènes agricoles "
      "par des méthodes numériques avancées, afin d'aider les producteurs ivoiriens à optimiser "
      "leurs rendements et leurs revenus.")

    h(doc, "3.2  Objectifs spécifiques", 2)
    tableau(doc,
            [
                ["O1", "Modéliser la diffusion des nutriments dans le sol", "Méthodes itératives : Jacobi, Gauss-Seidel, SOR"],
                ["O2", "Reconstruire les courbes de croissance des cultures", "Splines quadratiques C¹ + algorithme de Thomas"],
                ["O3", "Calculer le cumul thermique (degrés-jours)", "Intégration numérique de Simpson composite"],
                ["O4", "Optimiser la rotation des cultures sur plusieurs saisons", "Programmation dynamique (principe de Bellman)"],
                ["O5", "Calibrer les modèles de croissance sur données terrain", "Méthode de Levenberg-Marquardt (MCNL)"],
                ["O6", "Prédire le rendement en kg/ha avec intervalle de confiance", "Combinaison de tous les modules"],
                ["O7", "Exposer une interface web interactive de démonstration", "Streamlit + Plotly — 7 pages"],
            ],
            ["ID", "Objectif", "Méthode utilisée"])

    doc.add_paragraph()


def section_exigences_fonctionnelles(doc):
    h(doc, "4.  EXIGENCES FONCTIONNELLES", 1)
    hline(doc)

    modules = [
        ("EF-01", "Module Diffusion Sol",
         "Résoudre Ax = b (diffusion azote) par Jacobi, Gauss-Seidel et SOR. "
         "Comparer les vitesses de convergence. Trouver le ω optimal de SOR. "
         "Afficher le profil de concentration par zone.",
         "agripredict_core/soil/, agripredict_core/numerics/iterative_solvers.py"),
        ("EF-02", "Module Croissance Cultures",
         "Interpoler les mesures de hauteur par splines quadratiques C¹. "
         "Résoudre le système de splines via l'algorithme de Thomas O(n). "
         "Prédire la date de récolte par extrapolation.",
         "agripredict_core/crop/growth_curve.py, agripredict_core/numerics/splines_quadratiques.py, thomas.py"),
        ("EF-03", "Module Temps Thermique",
         "Calculer les GDD (degrés-jours de croissance) par la formule de Simpson composite. "
         "Utiliser les données NASA POWER réelles. "
         "Comparer Simpson vs trapèze.",
         "agripredict_core/crop/thermal_time.py, agripredict_core/numerics/simpson.py"),
        ("EF-04", "Module Rotation Optimale",
         "Trouver la séquence de cultures sur N saisons (3 à 5) par programmation dynamique. "
         "Respecter les contraintes agronomiques (familles botaniques, jachère). "
         "Maximiser le revenu total.",
         "agripredict_core/rotation/dynamic_programming.py"),
        ("EF-05", "Module Calibration",
         "Calibrer les paramètres des modèles logistique et Gompertz par Levenberg-Marquardt. "
         "Fournir les paramètres optimaux + courbe ajustée + R².",
         "agripredict_core/crop/calibration.py, agripredict_core/numerics/levenberg_marquardt.py"),
        ("EF-06", "Module Prédiction Rendement",
         "Combiner GDD, profil sol, courbe de croissance pour estimer le rendement en kg/ha. "
         "Produire un intervalle de confiance à 95 %.",
         "streamlit_app/pages/07_Prediction_Rendement.py"),
        ("EF-07", "Interface Streamlit",
         "7 pages interactives avec sliders, graphiques Plotly, onglets. "
         "Accessible depuis tout navigateur web. "
         "Réponse temps réel (< 3 secondes par calcul).",
         "streamlit_app/"),
    ]

    for eid, titre, desc, composant in modules:
        par = doc.add_paragraph()
        par.paragraph_format.space_before = Pt(8)
        par.paragraph_format.space_after = Pt(2)
        r1 = par.add_run(f"[{eid}]  ")
        r1.bold = True; r1.font.color.rgb = VERT_FONCE; r1.font.size = Pt(11)
        r2 = par.add_run(titre)
        r2.bold = True; r2.font.size = Pt(11)
        p(doc, desc)
        par2 = doc.add_paragraph()
        par2.paragraph_format.left_indent = Cm(0.8)
        par2.paragraph_format.space_after = Pt(2)
        rc = par2.add_run(f"Composant : {composant}")
        rc.font.size = Pt(9.5); rc.italic = True; rc.font.color.rgb = GRIS

    doc.add_paragraph()


def section_exigences_non_fonctionnelles(doc):
    h(doc, "5.  EXIGENCES NON FONCTIONNELLES", 1)
    hline(doc)

    tableau(doc,
            [
                ["ENF-01", "Performance",    "Calcul et affichage en < 3 secondes pour n ≤ 200 zones"],
                ["ENF-02", "Fiabilité",      "86 tests unitaires — 100 % verts avant tout déploiement"],
                ["ENF-03", "Précision",      "Tolérance numérique ≤ 10⁻⁸ sur les méthodes itératives"],
                ["ENF-04", "Portabilité",    "Application web — compatible Chrome, Firefox, Edge (tout OS)"],
                ["ENF-05", "Hors-ligne",     "Cache SQLite local — données NASA fonctionnelles sans internet"],
                ["ENF-06", "Maintenabilité", "Code Python PEP-8, commentaires en français, type hints"],
                ["ENF-07", "Indépendance",   "agripredict_core ne doit jamais importer Streamlit"],
                ["ENF-08", "Encodage",       "UTF-8 explicite sur tous les fichiers — compatibilité Windows"],
            ],
            ["ID", "Exigence", "Critère de validation"])

    doc.add_paragraph()


def section_architecture(doc):
    h(doc, "6.  ARCHITECTURE TECHNIQUE", 1)
    hline(doc)

    h(doc, "6.1  Structure du projet", 2)
    tableau(doc,
            [
                ["agripredict_core/", "Bibliothèque Python pure — 8 méthodes numériques — aucune dépendance UI"],
                ["agripredict_core/numerics/", "Solveurs itératifs, Thomas, Splines, Simpson, Levenberg-Marquardt"],
                ["agripredict_core/soil/", "Modèle de diffusion des nutriments"],
                ["agripredict_core/crop/", "Croissance, temps thermique, calibration"],
                ["agripredict_core/rotation/", "Programmation dynamique — rotation optimale"],
                ["agripredict_core/data/", "Clients API NASA POWER et Open-Meteo + cache SQLite"],
                ["streamlit_app/", "Interface web — app.py + 7 pages dans pages/"],
                ["data/cultures/", "Paramètres biologiques JSON pour chaque culture"],
                ["tests/", "86 tests unitaires pytest"],
            ],
            ["Répertoire / Fichier", "Rôle"])

    h(doc, "6.2  Stack technologique", 2)
    tableau(doc,
            [
                ["Python 3.10+",         "Langage de développement principal"],
                ["Streamlit >= 1.31",    "Framework web pour l'interface utilisateur"],
                ["Plotly >= 5.18",       "Visualisations interactives (graphes, cartes)"],
                ["NumPy >= 1.26",        "Opérations sur tableaux (couche application uniquement)"],
                ["SciPy >= 1.11",        "Levenberg-Marquardt (scipy.optimize.least_squares)"],
                ["pytest >= 7.4",        "Framework de tests unitaires"],
                ["NASA POWER API",       "Données climatiques réelles — REST API gratuite"],
                ["Open-Meteo API",       "Prévisions météo 16 jours — REST API gratuite"],
            ],
            ["Technologie", "Usage"])

    doc.add_paragraph()


def section_methodes(doc):
    h(doc, "7.  MÉTHODES NUMÉRIQUES", 1)
    hline(doc)

    p(doc,
      "Toutes les méthodes du cœur sont implémentées from scratch en Python pur, sans utiliser "
      "scipy.linalg ou numpy.linalg pour les résolutions. Cela démontre la maîtrise des algorithmes "
      "vus en cours.")

    h(doc, "7.1  Méthodes du cours", 2)
    tableau(doc,
            [
                ["Jacobi",
                 "x_i^(k+1) = (b_i − Σ_{j≠i} a_ij·x_j^k) / a_ii",
                 "Parallélisable, convergence lente, référence de base"],
                ["Gauss-Seidel",
                 "Réutilise x_j^(k+1) dès disponible",
                 "Séquentiel, ~2× plus rapide que Jacobi"],
                ["SOR (Relaxation)",
                 "x_i = (1−ω)·x_i^k + ω·x_GS^(k+1), ω ∈ (0,2)",
                 "Généralise GS, accélère avec ω optimal"],
                ["Thomas O(n)",
                 "LU optimisé pour matrices tridiagonales",
                 "O(n) au lieu de O(n³) — splines, diffusion"],
                ["Splines quadratiques C¹",
                 "S_i(t) = a_i + b_i(t−t_i) + c_i(t−t_i)², continuité C¹",
                 "Courbes de croissance, interpolation"],
                ["Simpson composite",
                 "∫f ≈ h/3·[f_0 + 4f_1 + 2f_2 + … + f_n], erreur O(h⁴)",
                 "Accumulation thermique GDD"],
            ],
            ["Méthode", "Formule / Principe", "Application dans AgriPredict"])

    h(doc, "7.2  Extensions justifiées", 2)
    tableau(doc,
            [
                ["Levenberg-Marquardt",
                 "min||r(p)||² par hybride Gauss-Newton + gradient",
                 "Calibration modèles logistique/Gompertz — MCNL",
                 "scipy.optimize.least_squares(method='lm')"],
                ["Programmation dynamique",
                 "V*(s,c) = max[r(c') + V*(s+1,c')] — Bellman",
                 "Rotation optimale sur N saisons",
                 "Implémentation from scratch"],
            ],
            ["Méthode", "Principe", "Application", "Implémentation"])

    doc.add_paragraph()


def section_planning(doc):
    h(doc, "8.  PLANNING ET PHASES", 1)
    hline(doc)

    tableau(doc,
            [
                ["Phase 1 — Sem. 1-2",  "Fondations",
                 "Architecture du projet, solveurs directs (Gauss, LU), algorithme de Thomas, tests"],
                ["Phase 2 — Sem. 3-4",  "Cœur académique ⭐",
                 "Jacobi, Gauss-Seidel, SOR from scratch, find_omega_optimal(), 23 tests itératifs, page Streamlit 2"],
                ["Phase 3 — Sem. 5-6",  "Splines & calibration",
                 "Splines quadratiques C¹, Levenberg-Marquardt, Simpson, pages Streamlit 3-4-7"],
                ["Phase 4 — Sem. 7-8",  "Données & prédiction",
                 "Client NASA POWER, Open-Meteo, cache SQLite, modèle prédictif, page 6"],
                ["Phase 5 — Sem. 9",    "Rotation",
                 "Programmation dynamique, contraintes agronomiques, page Streamlit 5"],
                ["Phase 6 — Sem. 10-12","Finalisation",
                 "Tests complets, documentation, rapport, présentation soutenance"],
            ],
            ["Phase", "Nom", "Livrables"])

    doc.add_paragraph()


def section_criteres(doc):
    h(doc, "9.  CRITÈRES D'ACCEPTATION", 1)
    hline(doc)

    h(doc, "9.1  Critères techniques (tests automatisés)", 2)
    tableau(doc,
            [
                ["CA-01", "pytest tests/ -v → 100 % de tests verts (≥ 86 tests)"],
                ["CA-02", "Jacobi converge vers la solution exacte (rtol ≤ 10⁻⁷)"],
                ["CA-03", "Gauss-Seidel converge en < 70 % des itérations de Jacobi"],
                ["CA-04", "SOR avec ω_opt converge en ≤ nb iter. de Gauss-Seidel"],
                ["CA-05", "Spline quadratique passe par tous les nœuds (atol ≤ 10⁻¹²)"],
                ["CA-06", "Spline est C¹ aux nœuds intérieurs (atol ≤ 10⁻³)"],
                ["CA-07", "Simpson atteint précision d'ordre 4 sur fonctions tests"],
                ["CA-08", "Thomas résout un système tridiagonal 100×100 correctement"],
            ],
            ["ID", "Critère"])

    h(doc, "9.2  Critères fonctionnels (démonstration)", 2)
    tableau(doc,
            [
                ["CA-09",  "streamlit run streamlit_app/app.py → application accessible sur localhost"],
                ["CA-10",  "Page 2 (Solveurs) : hiérarchie de convergence SOR < GS < Jacobi visible"],
                ["CA-11",  "Page 2 : ω optimal interactif calculé et affiché en temps réel"],
                ["CA-12",  "Page 3 (Diffusion) : profil azote calculé et affiché correctement"],
                ["CA-13",  "Page 4 (Croissance) : spline interpolant les points de mesure"],
                ["CA-14",  "Page 5 (Temps thermique) : GDD calculé depuis données NASA réelles"],
                ["CA-15",  "Page 6 (Rotation) : séquence optimale calculée et revenu affiché"],
                ["CA-16",  "Page 7 (Prédiction) : estimation rendement avec intervalle de confiance"],
            ],
            ["ID", "Critère"])

    doc.add_paragraph()


def section_livrables(doc):
    h(doc, "10.  LIVRABLES DU PROJET", 1)
    hline(doc)

    tableau(doc,
            [
                ["L1", "Cahier des charges",        "Ce document",                                           "✓ Livré"],
                ["L2", "Code source",               "ZIP — agripredict_core/ + streamlit_app/ + tests/",     "✓ Livré"],
                ["L3", "Document de présentation",  "Document Word/PDF — contexte, solution, résultats",     "✓ Livré"],
                ["L4", "Application Streamlit",     "7 pages interactives, lancées par streamlit run ...",   "✓ Livré"],
                ["L5", "Tests unitaires",           "86 tests pytest — 100 % verts",                        "✓ Livré"],
            ],
            ["ID", "Livrable", "Description", "Statut"])

    doc.add_paragraph()
    hline(doc, 'D48A00', 8)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = par.add_run(
        f"AgriPredict · Cahier des charges · M2 Génie Informatique · "
        f"Université Nangui Abrogoua · 2025-2026 · {date.today().strftime('%d/%m/%Y')}"
    )
    r.font.size = Pt(9); r.italic = True; r.font.color.rgb = GRIS


# ═════════════════════════════════════════════════════════════════════════════

def generer():
    doc = Document()
    for section in doc.sections:
        section.top_margin    = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin   = Cm(3.0)
        section.right_margin  = Cm(2.5)
    style = doc.styles['Normal']
    style.font.name = 'Calibri'
    style.font.size = Pt(11)

    page_garde(doc)
    section_identification(doc)
    section_contexte(doc)
    section_objectifs(doc)
    section_exigences_fonctionnelles(doc)
    section_exigences_non_fonctionnelles(doc)
    section_architecture(doc)
    section_methodes(doc)
    section_planning(doc)
    section_criteres(doc)
    section_livrables(doc)

    out = "AgriPredict_CahierDesCharges.docx"
    doc.save(out)
    print(f"[OK] Cahier des charges créé : {out}")
    return out


if __name__ == "__main__":
    generer()
