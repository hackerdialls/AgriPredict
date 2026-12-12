# Sources des données de référence externes

Ce dossier contient des données **mesurées/publiées**, distinctes des paramètres
de modèle curés dans `data/cultures/*.json`. Objectif : permettre une
validation externe des cibles de rendement et des modèles de croissance
d'AgriPredict, en s'appuyant sur autre chose que les données synthétiques
auto-générées par le projet lui-même.

## Rendements nationaux (FAOSTAT) — `faostat_rendement_*.csv`

| Fichier | Culture | Période | Confiance |
|---|---|---|---|
| `faostat_rendement_mais.csv` | Maïs | 2000–2024 | Série complète |
| `faostat_rendement_riz.csv` | Riz (paddy) | 2000–2023 | Série complète |
| `faostat_rendement_manioc.csv` | Manioc | 2000–2023 | Série complète |
| `faostat_rendement_cacao.csv` | Cacao (fèves) | 2000–2024 | Série complète |
| `faostat_rendement_cafe.csv` | Café (vert) | 2000–2023 | Série complète |
| `faostat_rendement_igname.csv` | Igname | 2019, 2023 seulement | **Faible** — voir note |

**Provenance** : FAOSTAT (Food and Agriculture Organization of the United
Nations, domaine *Crops and livestock products*), zone = Côte d'Ivoire,
via les jeux de données dérivés d'Our World in Data (`ourworldindata.org/grapher/
maize-yields`, `rice-yields`, `cassava-yields`, `cocoa-bean-yields`,
`coffee-yields`), qui republient directement les séries FAOSTAT.

**Date de récupération** : 2026-07-11 (via requêtes CSV directes sur les
endpoints `ourworldindata.org/grapher/<indicateur>.csv?country=CIV`).

**Unité** : tonnes/hectare (t/ha) — diviser par 1 pour obtenir kg/ha ×1000,
c.-à-d. `rendement_kg_ha = rendement_t_ha * 1000`.

**Note sur l'igname** : aucune série temporelle FAOSTAT complète n'a pu être
récupérée pour l'igname dans le temps imparti (l'endpoint OWID dédié n'existe
pas pour cette culture, et l'API FAOSTAT brute était indisponible — erreur
serveur 521 — au moment de la collecte). Les deux points fournis sont des
**estimations dérivées** (production totale ÷ superficie récoltée) trouvées
dans la littérature secondaire (2019 : 7 450 467 t / 1 349 681 ha ; 2023 :
~8 000 000 t / ~1 350 000 ha, cf. littérature CGIAR/CIRAD sur la filière
igname en Côte d'Ivoire). À traiter avec prudence — un ordre de grandeur
plausible, pas une série validée. Une régénération future de ce fichier
avec la véritable série FAOSTAT (une fois l'API accessible) est recommandée
avant toute publication académique s'appuyant fortement sur ce point.

## Repère de température de base (littérature)

Le seuil `t_base = 10°C` utilisé pour le maïs dans
`agripredict_core/crop/growth_models.py` / `SEUILS_CULTURES` est cohérent
avec la valeur de référence agronomique standard citée dans la littérature
sur les degrés-jours de croissance (GDD) du maïs (10°C est le seuil le plus
communément utilisé pour cette culture, y compris en zone tropicale).
Voir par ex. la synthèse de la page Wikipédia "Growing degree-day" et les
articles cités dans le notebook `05_validation_donnees_reelles.ipynb`.
Aucune courbe de biomasse journalière digitalisée depuis un article publié
n'a pu être intégrée dans le temps imparti (accès restreint aux articles
académiques pertinents, ex. Kouakou et al. 2025, *Plants People Planet*,
payant) — piste explicitement laissée pour un travail de mémoire/thèse
ultérieur (voir README, section « Limites et perspectives »).

## Comment régénérer / étendre ces données

```
GET https://ourworldindata.org/grapher/<indicateur>.csv?country=CIV&time=2000..2024
```
où `<indicateur>` ∈ {`maize-yields`, `rice-yields`, `cassava-yields`,
`cocoa-bean-yields`, `coffee-yields`}. Ces indicateurs republient FAOSTAT
(domaine QCL) ; en cas de doute, recouper avec https://www.fao.org/faostat/en/#data/QCL.
