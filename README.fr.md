# Magna Carta Hiena — Suite de gestion des clés USB et cartes SD

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**Une utilité de bureau pour le cycle de vie complet des clés USB et cartes SD : diagnostic, réparation au niveau du firmware, récupération de données et effacement sécurisé.**

> Windows 10/11 uniquement · Python 3.11+ · interface CustomTkinter · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2. Les opérations disque de bas niveau nécessitent les droits administrateur.

## Fonctionnalités

- **Détection de fausse capacité** — identifie les lecteurs qui déclarent faussement leur capacité
- **Test de vitesse** — mesure du débit séquentiel en lecture/écriture
- **Analyse d'erreurs et outils CRC** — détection des blocs défectueux, CHKDSK, formatage, remplissage par zéros
- **Lecture des descripteurs USB** — énumération complète des appareils (remplacement gratuit de ChipGenius)
- **Réparation et programmation du firmware** pour contrôleurs populaires : Phison (PS2251, PS2303), Alcor Micro (AU6987–AU6989), Silicon Motion/SMI (SM3257, SM3267, SM328x), Chipsbank (CBM2096, CBM2098, CBM2198) ; téléchargement des outils de production de masse (MP) : Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool
- **Verrouillage de la capacité réelle des cartes SD** — partition limitée à la capacité réelle
- **Récupération de données** — récupération de fichiers supprimés ou perdus
- **Effacement sécurisé** — destruction irréversible des données
- **Interface multilingue** — 10 langues, thème sombre/clair, export de rapports en PDF / HTML / JSON

## Installation et démarrage rapide

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

Vous pouvez aussi lancer `install.bat` (installer les dépendances) ou `run.bat` (créer un environnement virtuel et démarrer). Compilez un exe portable avec `python build.py --all`.

## Utilisation

1. Lancez l'application **en tant qu'administrateur**.
2. Insérez une clé USB ou une carte SD.
3. Sélectionnez le périphérique dans la barre latérale.
4. Naviguez entre les onglets : Infos · Test de capacité · Vitesse · Erreurs · CRC · Réparation · Récupération · Effacement · Rapport · Paramètres.

## Avertissements

Cet outil effectue des opérations disque de bas niveau. **L'effacement, la réparation et le firmware peuvent détruire les données de façon permanente.** Utilisez-le uniquement sur vos propres lecteurs et **sauvegardez toujours vos données** au préalable. Utilisation à vos risques et périls.

## Licence

MIT — voir [LICENSE](LICENSE).
