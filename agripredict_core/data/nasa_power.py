"""
Client NASA POWER API — données climatiques historiques.

NASA POWER fournit des données météo quotidiennes depuis 1981 pour n'importe
quel point du globe, sans clé API, gratuitement.

Documentation : https://power.larc.nasa.gov/
"""

import urllib.request
import urllib.parse
import json
from datetime import datetime, timedelta
from .cache import CacheLocal


VARIABLES_NASA = {
    "T2M": "Température moyenne (°C)",
    "T2M_MAX": "Température maximale (°C)",
    "T2M_MIN": "Température minimale (°C)",
    "PRECTOTCORR": "Précipitations (mm/jour)",
    "ALLSKY_SFC_SW_DWN": "Rayonnement solaire (MJ/m²/jour)",
    "RH2M": "Humidité relative (%)",
    "WS2M": "Vitesse du vent à 2m (m/s)",
}

REGIONS_CI = {
    "Abidjan":       {"lat": 5.35,  "lon": -4.00},
    "Yamoussoukro":  {"lat": 6.82,  "lon": -5.28},
    "Bouaké":        {"lat": 7.69,  "lon": -5.03},
    "Korhogo":       {"lat": 9.45,  "lon": -5.63},
    "Man":           {"lat": 7.40,  "lon": -7.55},
    "San Pedro":     {"lat": 4.75,  "lon": -6.64},
    "Daloa":         {"lat": 6.87,  "lon": -6.45},
    "Gagnoa":        {"lat": 6.13,  "lon": -5.95},
}

BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"


class NASAPowerClient:
    """
    Client pour récupérer les données climatiques de NASA POWER.

    Usage :
        client = NASAPowerClient()
        donnees = client.recuperer("Yamoussoukro", annee=2023)
        t_min = donnees["T2M_MIN"]
        t_max = donnees["T2M_MAX"]
    """

    def __init__(self, cache: CacheLocal | None = None):
        self.cache = cache or CacheLocal()
        self.timeout_s = 30

    def recuperer(
        self,
        region: str = "Yamoussoukro",
        annee: int = 2023,
        variables: list[str] | None = None,
    ) -> dict:
        """
        Récupère les données journalières NASA POWER pour une région et une année.

        Args:
            region    : Nom d'une ville de Côte d'Ivoire (voir REGIONS_CI).
            annee     : Année des données (ex : 2023).
            variables : Liste de variables NASA (défaut : T2M_MAX, T2M_MIN, PRECTOTCORR).

        Returns:
            dict avec une clé par variable, chaque valeur étant une list[float] de 365/366 jours.
        """
        if variables is None:
            variables = ["T2M_MAX", "T2M_MIN", "PRECTOTCORR", "ALLSKY_SFC_SW_DWN", "T2M"]

        if region not in REGIONS_CI:
            raise ValueError(
                f"Région '{region}' inconnue. Régions disponibles : {list(REGIONS_CI.keys())}"
            )

        coords = REGIONS_CI[region]
        params_cache = {"region": region, "annee": annee, "variables": sorted(variables)}

        # Lecture depuis le cache
        cached = self.cache.lire(params_cache, duree_validite_h=720)  # 30 jours
        if cached is not None:
            return cached

        # Requête API
        date_debut = f"{annee}0101"
        date_fin = f"{annee}1231"

        query = urllib.parse.urlencode({
            "parameters": ",".join(variables),
            "community": "AG",
            "longitude": coords["lon"],
            "latitude": coords["lat"],
            "start": date_debut,
            "end": date_fin,
            "format": "JSON",
        })

        url = f"{BASE_URL}?{query}"

        try:
            with urllib.request.urlopen(url, timeout=self.timeout_s) as reponse:
                data_brute = json.loads(reponse.read().decode())

            donnees_parsees = self._parser_reponse(data_brute, variables, annee)
            donnees_parsees["source"] = "nasa_power"
            self.cache.ecrire(params_cache, donnees_parsees, source="nasa_power")
            return donnees_parsees

        except Exception as e:
            # En cas d'échec (hors ligne, rate-limit), retourner des données simulées
            # (mises en cache elles aussi, pour que la provenance reste traçable
            # au prochain accès via le cache).
            donnees_simulees = self._donnees_simulees(region, annee, variables)
            self.cache.ecrire(params_cache, donnees_simulees, source="simulation")
            return donnees_simulees

    def _parser_reponse(self, data_brute: dict, variables: list[str], annee: int) -> dict:
        """Parse la réponse JSON de NASA POWER."""
        parametres = data_brute.get("properties", {}).get("parameter", {})
        result = {"annee": annee, "n_jours": 365}

        for var in variables:
            if var in parametres:
                jours = parametres[var]
                # Filtrer les valeurs invalides (-999)
                valeurs = [
                    v if v > -990 else None
                    for v in jours.values()
                ]
                # Interpolation linéaire des valeurs manquantes
                valeurs = self._interpoler_manquants(valeurs)
                result[var] = valeurs
            else:
                result[var] = self._serie_simulee(var, annee)

        return result

    def _interpoler_manquants(self, valeurs: list) -> list[float]:
        """Remplace les None par interpolation linéaire."""
        n = len(valeurs)
        for i in range(n):
            if valeurs[i] is None:
                # Chercher la valeur précédente et suivante valides
                gauche = next((valeurs[j] for j in range(i - 1, -1, -1) if valeurs[j] is not None), 20.0)
                droite = next((valeurs[j] for j in range(i + 1, n) if valeurs[j] is not None), 20.0)
                valeurs[i] = (gauche + droite) / 2.0
        return [float(v) for v in valeurs]

    def _donnees_simulees(self, region: str, annee: int, variables: list[str]) -> dict:
        """Génère des données climatiques réalistes pour CI (fallback hors ligne)."""
        import math
        n_jours = 366 if annee % 4 == 0 else 365
        result = {"annee": annee, "n_jours": n_jours, "source": "simulation"}

        for var in variables:
            result[var] = self._serie_simulee(var, annee, n_jours)
        return result

    def _serie_simulee(self, variable: str, annee: int, n_jours: int = 365) -> list[float]:
        """Génère une série temporelle simulée réaliste pour CI."""
        import math
        valeurs = []

        # Paramètres climatiques moyens CI (selon variable)
        params_ci = {
            "T2M_MAX": (33.0, 3.5, -90),    # moy, amplitude, phase
            "T2M_MIN": (22.0, 2.5, -90),
            "T2M":     (27.5, 3.0, -90),
            "PRECTOTCORR": (4.0, 3.0, 90),   # max en juin (~saison pluies)
            "ALLSKY_SFC_SW_DWN": (18.0, 3.0, 0),
            "RH2M": (75.0, 10.0, 90),
            "WS2M": (2.0, 0.5, 0),
        }

        p = params_ci.get(variable, (20.0, 2.0, 0))
        moy, amp, phase_j = p

        for j in range(n_jours):
            saisonnier = amp * math.sin(2 * math.pi * (j + phase_j) / 365.0)
            bruit = (hash((annee * 1000 + j) % 99991) % 100 - 50) / 500.0 * amp
            valeurs.append(round(moy + saisonnier + bruit, 2))

        # Précipitations : toujours >= 0
        if variable == "PRECTOTCORR":
            valeurs = [max(0.0, v) for v in valeurs]

        return valeurs

    def lister_regions(self) -> dict:
        """Retourne la liste des régions disponibles avec leurs coordonnées."""
        return REGIONS_CI
