# Particules Organiques — Audio Reactif

Visualiseur audio reactif en Pygame avec 30 algorithmes de mouvement, detection de drop, palettes dynamiques et export MP4 vertical (TikTok).

## Fonctionnalites

- Analyse spectrale (sub/bass/mid/air) et detection de drop
- Directeur automatique qui change d'algorithme selon la musique
- 30 modes visuels + pilotage manuel
- Export MP4 vertical 1080x1920 sans HUD
- Capture PNG a la volée

## Prerequis

- Python 3.9+
- ffmpeg dans le PATH
- Packages Python : `numpy`, `scipy`, `pygame`

## Installation

```bash
pip install numpy scipy pygame
```

Assure-toi que `ffmpeg` est installe et accessible via la commande `ffmpeg`.

## Lancer

```bash
python partikul.py chemin/vers/son.mp3
```

Le programme charge le fichier audio, demarre la lecture et synchronise les particules.

## Controles

- `E` : Exporter en MP4 vertical (1080x1920, sans HUD)
- `A` : Activer / desactiver le changement AUTO d'algorithme
- `0 - 9` : Forcer manuellement un algorithme (1-10)
- `A - P` : Forcer manuellement un algorithme (11-26)
- `Q/W/X/C` : Forcer manuellement un algorithme (27-30)
- `ESPACE` : Pause / reprendre
- `S` : Capture PNG
- `+/-` : Nombre de particules
- `ESC` : Quitter

## Notes

- L'export video utilise `ffmpeg` pour generer puis fusionner l'audio.
- Si le mixer audio ne charge pas le fichier, la simulation continue en mode visuel.
