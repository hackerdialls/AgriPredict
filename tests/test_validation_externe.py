"""
Tests de validation externe — comparaison des cibles AgriPredict à des
données réelles (FAOSTAT, via data/reference_externe/).

Contrairement au reste de la suite (qui valide surtout des propriétés
mathématiques ou une auto-cohérence sur données synthétiques), ces tests
sont les seuls du projet confrontés à des données non générées par
AgriPredict lui-même. Les bornes sont volontairement larges (ordre de
grandeur plausible) car la variance agronomique réelle est élevée et
la cible AgriPredict représente un potentiel optimisé, pas une moyenne
nationale : ce ne sont pas des tests de reproduction exacte.
"""

import sys, os, csv, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.crop.growth_models import PARAMETRES_REFERENCE

REFERENCE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "reference_externe",
)


def _charger_rendements_faostat(culture: str) -> list[float]:
    """Charge la série de rendements FAOSTAT (t/ha) pour une culture."""
    chemin = os.path.join(REFERENCE_DIR, f"faostat_rendement_{culture}.csv")
    valeurs = []
    with open(chemin, encoding="utf-8") as f:
        for ligne in csv.DictReader(f):
            valeurs.append(float(ligne["rendement_t_ha"]))
    return valeurs


CULTURES_AVEC_SERIE_FAOSTAT = ["mais", "riz", "manioc", "cacao", "cafe"]


class TestFichiersReferenceExterne:
    def test_fichier_existe_pour_chaque_culture(self):
        for culture in PARAMETRES_REFERENCE:
            chemin = os.path.join(REFERENCE_DIR, f"faostat_rendement_{culture}.csv")
            assert os.path.exists(chemin), f"Fichier de référence manquant pour {culture}"

    def test_series_faostat_non_vides(self):
        for culture in CULTURES_AVEC_SERIE_FAOSTAT:
            valeurs = _charger_rendements_faostat(culture)
            assert len(valeurs) >= 20, f"Série FAOSTAT trop courte pour {culture}"
            assert all(v > 0 for v in valeurs), f"Rendement négatif ou nul détecté pour {culture}"


class TestCoherenceCibleVsRendementNational:
    """
    Vérifie que la cible de rendement AgriPredict (potentiel optimisé) reste
    dans un ordre de grandeur plausible par rapport à la moyenne nationale
    FAOSTAT récente — ni inférieure (ce serait absurde pour un "potentiel"),
    ni délirante (un facteur >6 signalerait une cible mal calibrée).
    """

    @pytest.mark.parametrize("culture", CULTURES_AVEC_SERIE_FAOSTAT)
    def test_cible_superieure_a_la_moyenne_nationale(self, culture):
        rendement_national_kg_ha = _charger_rendements_faostat(culture)[-1] * 1000.0
        cible_agripredict_kg_ha = PARAMETRES_REFERENCE[culture]["params_init"][0]
        assert cible_agripredict_kg_ha >= rendement_national_kg_ha, (
            f"{culture} : la cible AgriPredict ({cible_agripredict_kg_ha:.0f} kg/ha) "
            f"est inférieure à la moyenne nationale FAOSTAT récente "
            f"({rendement_national_kg_ha:.0f} kg/ha) — incohérent pour un potentiel optimisé."
        )

    # Plafond par défaut ; le café a son propre plafond car son rendement
    # national FAOSTAT s'est effondré (0.46 t/ha en 2000 → 0.14 t/ha en 2023,
    # vergers vieillissants/faible replantation) alors que la cible AgriPredict
    # représente un potentiel de verger réhabilité, pas la moyenne dégradée
    # actuelle — un écart plus grand y est attendu et documenté (cf. SOURCES.md).
    FACTEUR_MAX = {"cafe": 10.0}
    FACTEUR_MAX_DEFAUT = 6.0

    @pytest.mark.parametrize("culture", CULTURES_AVEC_SERIE_FAOSTAT)
    def test_cible_pas_deraisonnablement_eloignee(self, culture):
        rendement_national_kg_ha = _charger_rendements_faostat(culture)[-1] * 1000.0
        cible_agripredict_kg_ha = PARAMETRES_REFERENCE[culture]["params_init"][0]
        facteur = cible_agripredict_kg_ha / rendement_national_kg_ha
        plafond = self.FACTEUR_MAX.get(culture, self.FACTEUR_MAX_DEFAUT)
        assert facteur <= plafond, (
            f"{culture} : la cible AgriPredict est {facteur:.1f}× la moyenne nationale "
            f"FAOSTAT (plafond {plafond}×) — écart suspect, à revalider."
        )


class TestTemperatureBaseMais:
    def test_t_base_mais_coherente_avec_litterature(self):
        """10°C est la valeur de référence agronomique standard pour le maïs
        (cf. data/reference_externe/SOURCES.md)."""
        from agripredict_core.crop.thermal_time import SEUILS_CULTURES
        assert SEUILS_CULTURES["mais"]["t_base"] == pytest.approx(10.0)
