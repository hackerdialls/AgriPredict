"""
Tests unitaires — Traçabilité de la provenance des données climatiques
(réel NASA POWER / Open-Meteo vs simulation de repli hors ligne).
"""

import sys, os, tempfile, uuid, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agripredict_core.data.cache import CacheLocal
from agripredict_core.data.nasa_power import NASAPowerClient
from agripredict_core.data.open_meteo import OpenMeteoClient


def _cache_temporaire() -> CacheLocal:
    chemin = os.path.join(tempfile.gettempdir(), f"agripredict_test_cache_{uuid.uuid4().hex}.db")
    return CacheLocal(chemin_db=chemin)


class TestSourceSimulation:
    def test_nasa_power_simulation_marque_source(self):
        client = NASAPowerClient(cache=_cache_temporaire())
        donnees = client._donnees_simulees("Abidjan", 2023, ["T2M_MAX", "T2M_MIN"])
        assert donnees["source"] == "simulation"

    def test_open_meteo_simulation_marque_source(self):
        client = OpenMeteoClient(cache=_cache_temporaire())
        donnees = client._previsions_simulees("Abidjan", 7)
        assert donnees["source"] == "simulation"


class TestCacheProvenance:
    def test_source_survit_a_un_aller_retour_cache(self):
        cache = _cache_temporaire()
        params = {"region": "Abidjan", "annee": 2023}
        cache.ecrire(params, {"T2M_MAX": [30.0]}, source="nasa_power")

        relu = cache.lire(params, duree_validite_h=24)
        assert relu is not None
        assert relu["source"] == "nasa_power"

    def test_source_colonne_comble_dict_sans_source(self):
        """Un blob mis en cache sans clé 'source' embarquée doit hériter
        de la colonne 'source' de la table au moment de la lecture."""
        cache = _cache_temporaire()
        params = {"region": "Bouaké", "annee": 2022}
        cache.ecrire(params, {"T2M_MAX": [31.0]}, source="simulation")

        relu = cache.lire(params, duree_validite_h=24)
        assert relu is not None
        assert relu["source"] == "simulation"

    def test_cache_expire_retourne_none(self):
        cache = _cache_temporaire()
        params = {"region": "Man", "annee": 2021}
        cache.ecrire(params, {"T2M_MAX": [29.0]}, source="nasa_power")

        # Durée de validité nulle → toute entrée est considérée expirée
        assert cache.lire(params, duree_validite_h=0) is None
