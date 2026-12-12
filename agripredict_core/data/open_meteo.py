"""
Client Open-Meteo API — prévisions météo 7 à 16 jours.

Open-Meteo est une API météo gratuite, sans clé, basée sur des modèles
numériques de prévision du temps (ECMWF, GFS, etc.).

Documentation : https://open-meteo.com/
"""

import urllib.request
import urllib.parse
import json
from .cache import CacheLocal
from .nasa_power import REGIONS_CI


BASE_URL_FORECAST = "https://api.open-meteo.com/v1/forecast"
BASE_URL_HISTORICAL = "https://archive-api.open-meteo.com/v1/archive"


class OpenMeteoClient:
    """
    Client Open-Meteo pour les prévisions à court terme (7-16 jours).

    Usage :
        client = OpenMeteoClient()
        previsions = client.previsions("Abidjan", n_jours=14)
    """

    def __init__(self, cache: CacheLocal | None = None):
        self.cache = cache or CacheLocal()

    def previsions(
        self,
        region: str = "Yamoussoukro",
        n_jours: int = 14,
    ) -> dict:
        """
        Récupère les prévisions météo journalières pour une région CI.

        Args:
            region  : Nom de la région (cf. REGIONS_CI).
            n_jours : Nombre de jours de prévision (max 16).

        Returns:
            dict avec 'dates', 'T_max', 'T_min', 'precipitations', 'rayonnement'.
        """
        if region not in REGIONS_CI:
            raise ValueError(f"Région '{region}' inconnue.")

        n_jours = min(16, max(1, n_jours))
        coords = REGIONS_CI[region]
        params_cache = {"source": "open_meteo_forecast", "region": region, "n_jours": n_jours}

        cached = self.cache.lire(params_cache, duree_validite_h=6)
        if cached:
            return cached

        query = urllib.parse.urlencode({
            "latitude": coords["lat"],
            "longitude": coords["lon"],
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,shortwave_radiation_sum",
            "timezone": "Africa/Abidjan",
            "forecast_days": n_jours,
        })

        url = f"{BASE_URL_FORECAST}?{query}"

        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.loads(resp.read().decode())

            result = {
                "region": region,
                "dates": data["daily"]["time"],
                "T_max": data["daily"]["temperature_2m_max"],
                "T_min": data["daily"]["temperature_2m_min"],
                "precipitations": data["daily"]["precipitation_sum"],
                "rayonnement": data["daily"].get("shortwave_radiation_sum", [None] * n_jours),
                "source": "open-meteo",
                "n_jours": len(data["daily"]["time"]),
            }

        except Exception:
            result = self._previsions_simulees(region, n_jours)

        self.cache.ecrire(params_cache, result, source=result["source"])
        return result

    def _previsions_simulees(self, region: str, n_jours: int) -> dict:
        """Prévisions simulées réalistes (fallback hors ligne)."""
        import math
        from datetime import date, timedelta

        aujourd_hui = date.today()
        dates = [(aujourd_hui + timedelta(days=i)).isoformat() for i in range(n_jours)]
        j_annee = aujourd_hui.timetuple().tm_yday

        t_max = [
            round(33.0 + 3.5 * math.sin(2 * math.pi * (j_annee + i - 90) / 365), 1)
            for i in range(n_jours)
        ]
        t_min = [
            round(22.0 + 2.5 * math.sin(2 * math.pi * (j_annee + i - 90) / 365), 1)
            for i in range(n_jours)
        ]
        pluies = [
            round(max(0, 4.0 + 3.0 * math.sin(2 * math.pi * (j_annee + i + 90) / 365)), 1)
            for i in range(n_jours)
        ]

        return {
            "region": region,
            "dates": dates,
            "T_max": t_max,
            "T_min": t_min,
            "precipitations": pluies,
            "rayonnement": [18.0] * n_jours,
            "source": "simulation",
            "n_jours": n_jours,
        }
