"""
Cache local SQLite pour les données météo.
Évite les requêtes API répétées et permet un fonctionnement hors ligne.
"""

import sqlite3
import json
import os
import hashlib
from datetime import datetime, timedelta


class CacheLocal:
    """Cache SQLite léger pour les réponses API météo."""

    def __init__(self, chemin_db: str = "data/cache_meteo.db"):
        self.chemin_db = chemin_db
        os.makedirs(os.path.dirname(chemin_db), exist_ok=True)
        self._initialiser()

    def _initialiser(self) -> None:
        with sqlite3.connect(self.chemin_db) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_api (
                    cle TEXT PRIMARY KEY,
                    donnees TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    source TEXT NOT NULL
                )
            """)
            conn.commit()

    def _cle(self, params: dict) -> str:
        serialise = json.dumps(params, sort_keys=True)
        return hashlib.md5(serialise.encode()).hexdigest()

    def lire(self, params: dict, duree_validite_h: int = 24) -> dict | None:
        """Lit depuis le cache si l'entrée existe et n'est pas expirée."""
        cle = self._cle(params)
        try:
            with sqlite3.connect(self.chemin_db) as conn:
                row = conn.execute(
                    "SELECT donnees, timestamp, source FROM cache_api WHERE cle = ?", (cle,)
                ).fetchone()
                if row is None:
                    return None
                timestamp = datetime.fromisoformat(row[1])
                if datetime.now() - timestamp > timedelta(hours=duree_validite_h):
                    return None
                donnees = json.loads(row[0])
                # La colonne 'source' de la table fait foi : elle garantit que la
                # provenance (réel vs simulé) survit à un aller-retour cache même
                # si le dict d'origine ne l'avait pas embarquée lui-même.
                donnees.setdefault("source", row[2])
                return donnees
        except Exception:
            return None

    def ecrire(self, params: dict, donnees: dict, source: str = "api") -> None:
        """Sauvegarde une réponse dans le cache."""
        cle = self._cle(params)
        try:
            with sqlite3.connect(self.chemin_db) as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO cache_api (cle, donnees, timestamp, source) VALUES (?,?,?,?)",
                    (cle, json.dumps(donnees), datetime.now().isoformat(), source)
                )
                conn.commit()
        except Exception:
            pass

    def vider(self) -> None:
        """Vide entièrement le cache."""
        with sqlite3.connect(self.chemin_db) as conn:
            conn.execute("DELETE FROM cache_api")
            conn.commit()
