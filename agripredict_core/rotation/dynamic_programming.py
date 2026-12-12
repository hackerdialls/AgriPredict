"""
Optimisation de la rotation des cultures par programmation dynamique.

Problème :
    Sur N saisons, choisir la culture à planter chaque saison pour maximiser
    le rendement cumulé total, en tenant compte :
    - Des effets précédents (légumineuses enrichissent l'azote du sol)
    - Des contraintes agronomiques (pas deux fois la même famille)
    - De l'état du sol (teneur en azote discrétisée)

Formulation DP :
    État      : s = (saison, niveau_azote)
    Décision  : culture choisie cette saison
    Valeur    : V(saison, azote) = max_{culture} [rendement(culture, azote) + V(saison+1, azote')]
    Retour    : V*(0, azote_initial) par induction arrière (backward induction)

Complexité : O(N × |S_azote| × |Cultures|) — polynomiale
"""


# ─────────────────────────────────────────────────────────────────────────────
# Paramètres agronomiques des cultures (Côte d'Ivoire)
# ─────────────────────────────────────────────────────────────────────────────

# Saisons agricoles en Côte d'Ivoire (zone forêt / centre)
# Grande saison : semis mars-avril, récolte juillet-août
# Petite saison  : semis septembre, récolte novembre-décembre
# Manioc / Igname : cycle de 12 mois (occupe les 2 saisons)
SAISONS_CI = {
    1: "Grande saison (Mars - Juillet)",
    2: "Petite saison (Sept. - Nov.)",
    3: "Grande saison (Mars - Juillet)",
    4: "Petite saison (Sept. - Nov.)",
    5: "Grande saison (Mars - Juillet)",
    6: "Petite saison (Sept. - Nov.)",
    7: "Grande saison (Mars - Juillet)",
    8: "Petite saison (Sept. - Nov.)",
}

PARAMETRES_ROTATION = {
    "mais": {
        "rendement_base": 3500.0,    # kg/ha en conditions moyennes
        "besoin_azote": 120.0,       # kg N/ha requis
        "apport_azote": -80.0,       # effet sur stock N sol (négatif = consomme)
        "famille": "graminees",
        "prix_kg": 160.0,            # FCFA/kg (prix bord champ CI 2025)
        "cout_intrant": 60_000.0,    # FCFA/ha (semences + engrais + traitements)
        "saisons_plantables": [1, 2],  # Grande et Petite saison
    },
    "riz": {
        "rendement_base": 4200.0,
        "besoin_azote": 100.0,
        "apport_azote": -60.0,
        "famille": "graminees",
        "prix_kg": 200.0,            # FCFA/kg
        "cout_intrant": 80_000.0,    # FCFA/ha
        "saisons_plantables": [1, 2],
    },
    "manioc": {
        "rendement_base": 12000.0,
        "besoin_azote": 60.0,
        "apport_azote": -40.0,
        "famille": "euforbiaces",
        "prix_kg": 80.0,             # FCFA/kg
        "cout_intrant": 30_000.0,    # FCFA/ha
        "saisons_plantables": [1],   # Grande saison uniquement (cycle 12 mois)
    },
    "igname": {
        "rendement_base": 10000.0,
        "besoin_azote": 80.0,
        "apport_azote": -50.0,
        "famille": "dioscorees",
        "prix_kg": 250.0,            # FCFA/kg
        "cout_intrant": 50_000.0,    # FCFA/ha
        "saisons_plantables": [1],   # Grande saison (cycle 12 mois)
    },
    "arachide": {
        "rendement_base": 1800.0,
        "besoin_azote": 30.0,
        "apport_azote": 60.0,        # légumineuse : fixe l'azote atmosphérique !
        "famille": "legumineuses",
        "prix_kg": 350.0,            # FCFA/kg
        "cout_intrant": 35_000.0,    # FCFA/ha
        "saisons_plantables": [1, 2],
    },
    "soja": {
        "rendement_base": 2200.0,
        "besoin_azote": 20.0,
        "apport_azote": 80.0,        # légumineuse
        "famille": "legumineuses",
        "prix_kg": 300.0,            # FCFA/kg
        "cout_intrant": 40_000.0,    # FCFA/ha
        "saisons_plantables": [1, 2],
    },
}

NIVEAUX_AZOTE = [50, 80, 110, 140, 170, 200]  # kg N/ha — états discrets


class OptimisateurRotation:
    """
    Optimise la séquence de cultures sur plusieurs saisons par DP.

    Usage :
        opt = OptimisateurRotation(n_saisons=4, cultures=["mais","arachide","riz","manioc"])
        resultats = opt.optimiser(azote_initial=100)
        opt.afficher_plan(resultats)
    """

    def __init__(
        self,
        n_saisons: int = 4,
        cultures: list[str] | None = None,
        objectif: str = "revenu",
    ):
        """
        Args:
            n_saisons  : Nombre de saisons de culture à planifier.
            cultures   : Liste des cultures autorisées (toutes si None).
            objectif   : 'revenu' (FCFA/ha cumulé) | 'rendement' (kg/ha cumulé).
        """
        self.n_saisons = n_saisons
        if cultures is None:
            self.cultures = list(PARAMETRES_ROTATION.keys())
        else:
            self.cultures = [c for c in cultures if c in PARAMETRES_ROTATION]
        self.objectif = objectif
        self._niveaux = NIVEAUX_AZOTE
        # Noms des saisons ivoiriennes (Grande / Petite saison alternées)
        self.noms_saisons = [
            SAISONS_CI.get((i % 2) + 1, f"Saison {i+1}") for i in range(n_saisons)
        ]

    def _niveau_azote_vers_idx(self, azote: float) -> int:
        """Discrétise la teneur en azote sur la grille d'états."""
        idx = min(
            range(len(self._niveaux)),
            key=lambda i: abs(self._niveaux[i] - azote)
        )
        return idx

    def _rendement_effectif(self, culture: str, azote_kg_ha: float) -> float:
        """
        Rendement ajusté selon la teneur en azote disponible.

        Modèle de Mitscherlich :
            Y = Y_max · (1 - exp(-c · N))  avec c ≈ 0.02
        Normalisé par rapport au N de référence (besoin de la culture).
        """
        params = PARAMETRES_ROTATION[culture]
        y_base = params["rendement_base"]
        n_besoin = params["besoin_azote"]
        c = 0.025
        facteur = min(1.0, (1.0 - __import__("math").exp(-c * azote_kg_ha)) /
                           (1.0 - __import__("math").exp(-c * n_besoin)))
        return max(0.0, y_base * facteur)

    def _valeur_culture(self, culture: str, azote_kg_ha: float) -> float:
        """Calcule la valeur (revenu ou rendement) pour une culture dans un état donné."""
        params = PARAMETRES_ROTATION[culture]
        rendement = self._rendement_effectif(culture, azote_kg_ha)

        if self.objectif == "revenu":
            return rendement * params["prix_kg"] - params["cout_intrant"]
        else:
            return rendement

    def _transition_azote(self, culture: str, azote_actuel: float) -> float:
        """Calcule le nouvel état d'azote après la culture."""
        apport = PARAMETRES_ROTATION[culture]["apport_azote"]
        azote_nouveau = azote_actuel + apport
        # Clamp sur les niveaux min/max
        return max(self._niveaux[0], min(self._niveaux[-1], azote_nouveau))

    def _verifier_contrainte_rotation(
        self,
        culture: str,
        culture_precedente: str | None,
        culture_avant_precedente: str | None = None,
    ) -> bool:
        """
        Vérifie les contraintes agronomiques de rotation.
        Règle principale : pas 2 cultures de la même famille consécutives.
        """
        if culture_precedente is None:
            return True
        famille_actuelle = PARAMETRES_ROTATION[culture]["famille"]
        famille_prec = PARAMETRES_ROTATION[culture_precedente]["famille"]
        # Pas deux graminees consécutives
        if famille_actuelle == "graminees" and famille_prec == "graminees":
            return False
        # Pas la même culture deux saisons de suite
        if culture == culture_precedente:
            return False
        return True

    def optimiser(
        self,
        azote_initial: float = 100.0,
        culture_precedente: str | None = None,
    ) -> dict:
        """
        Résout le problème de rotation par induction arrière (DP backward).

        Returns:
            dict avec 'sequence_optimale', 'valeur_totale', 'table_dp',
                      'azote_evolution', 'rendements_saison', 'revenus_saison'.
        """
        n = self.n_saisons
        idx_az_init = self._niveau_azote_vers_idx(azote_initial)

        # Table DP : V[saison][idx_azote] = (valeur_optimale, culture_choisie)
        INF = float("-inf")
        V = [[INF] * len(self._niveaux) for _ in range(n + 1)]
        choix = [[None] * len(self._niveaux) for _ in range(n)]

        # Valeur terminale = 0 (pas de récompense après la dernière saison)
        for idx_az in range(len(self._niveaux)):
            V[n][idx_az] = 0.0

        # Induction arrière
        for saison in range(n - 1, -1, -1):
            for idx_az, azote_act in enumerate(self._niveaux):
                meilleure_valeur = INF
                meilleure_culture = None

                for culture in self.cultures:
                    # Contrainte de rotation (utilise la culture précédente si saison 0)
                    culture_prec = culture_precedente if saison == 0 else None
                    if not self._verifier_contrainte_rotation(culture, culture_prec):
                        continue

                    valeur_imm = self._valeur_culture(culture, azote_act)
                    azote_suiv = self._transition_azote(culture, azote_act)
                    idx_az_suiv = self._niveau_azote_vers_idx(azote_suiv)

                    valeur_totale = valeur_imm + V[saison + 1][idx_az_suiv]

                    if valeur_totale > meilleure_valeur:
                        meilleure_valeur = valeur_totale
                        meilleure_culture = culture

                V[saison][idx_az] = meilleure_valeur
                choix[saison][idx_az] = meilleure_culture

        # Reconstruction de la séquence optimale
        sequence: list[str] = []
        azote_evolution: list[float] = [self._niveaux[idx_az_init]]
        rendements: list[float] = []
        revenus: list[float] = []
        idx_az_courant = idx_az_init

        for saison in range(n):
            culture = choix[saison][idx_az_courant]
            if culture is None:
                culture = self.cultures[0]  # fallback
            sequence.append(culture)
            rendement = self._rendement_effectif(culture, self._niveaux[idx_az_courant])
            revenu = self._valeur_culture(culture, self._niveaux[idx_az_courant])
            rendements.append(rendement)
            revenus.append(revenu)

            azote_suiv = self._transition_azote(culture, self._niveaux[idx_az_courant])
            idx_az_courant = self._niveau_azote_vers_idx(azote_suiv)
            azote_evolution.append(self._niveaux[idx_az_courant])

        return {
            "sequence_optimale": sequence,
            "valeur_totale": V[0][idx_az_init],
            "azote_evolution": azote_evolution,
            "rendements_saison": rendements,
            "revenus_saison": revenus,
            "revenu_total_fcfa_ha": sum(revenus),
            "revenu_total_usd_ha": sum(revenus),  # alias conservé pour compatibilité
            "rendement_total_kg_ha": sum(rendements),
            "n_saisons": n,
            "objectif": self.objectif,
            "noms_saisons": self.noms_saisons,
            "table_dp": V,
        }

    def toutes_sequences(self, azote_initial: float = 100.0) -> list[dict]:
        """Énumère et évalue toutes les séquences valides (pour comparaison)."""
        from itertools import product as iterproduct

        sequences_valides = []
        for seq in iterproduct(self.cultures, repeat=self.n_saisons):
            # Vérifier les contraintes de rotation
            valide = True
            for i in range(1, len(seq)):
                if not self._verifier_contrainte_rotation(seq[i], seq[i - 1]):
                    valide = False
                    break
            if not valide:
                continue

            # Calculer la valeur
            azote = azote_initial
            valeur = 0.0
            for culture in seq:
                valeur += self._valeur_culture(culture, azote)
                azote = self._transition_azote(culture, azote)

            sequences_valides.append({
                "sequence": list(seq),
                "valeur": valeur,
            })

        sequences_valides.sort(key=lambda x: x["valeur"], reverse=True)
        return sequences_valides
