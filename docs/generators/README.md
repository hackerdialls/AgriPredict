# Générateurs de documents AgriPredict

Ces trois scripts régénèrent programmatiquement (via `python-docx`/`python-pptx`)
les livrables Word/PowerPoint du projet. Les fichiers `.docx`/`.pdf`/`.pptx`
eux-mêmes sont des **artefacts de build** : ils ne doivent pas être modifiés
à la main, mais régénérés à partir de ces scripts.

| Script | Livrable produit | Sortie |
|---|---|---|
| `generer_cahier_charges.py` | Cahier des charges | `AgriPredict_CahierDesCharges.docx` (à la racine du projet) |
| `generer_doc_presentation.py` | Document de présentation détaillé | `AgriPredict_Presentation_Document.docx` (à la racine du projet) |
| `generer_presentation.py` | Diaporama de présentation | `AgriPredict_Presentation.pptx` (à la racine du projet) |

## Régénérer un livrable

Les scripts écrivent dans le dossier courant : ils doivent donc être lancés
**depuis la racine du projet** (le chemin de sortie est relatif) :

```bash
python docs/generators/generer_cahier_charges.py
python docs/generators/generer_doc_presentation.py
python docs/generators/generer_presentation.py
```

Convertir ensuite en PDF si besoin (ex. via LibreOffice en ligne de commande
ou Word > Enregistrer sous PDF).
