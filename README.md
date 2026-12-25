# Evangelion: Girlfriend of Steel Portable (PSP) – Traduction française

Patch de traduction française, non officiel et gratuit, pour *Shinseiki Evangelion: Koutetsu no Girlfriend Tokubetsu-hen Portable* (PSP, `ULJM-05456`). Il fonctionne sur PSP, sur PS Vita avec Adrenaline et dans PPSSPP.

**Version 1.0** : tout le jeu est traduit. Il a été testé par extraits dans PPSSPP, pas encore du début à la fin sur console. Si vous voyez un défaut, signalez-le.

| | |
|---|---|
| ![Écran titre, menu en français](docs/captures/titre.png) | ![Mana se présente à la classe : « Enchantée. »](docs/captures/mana.png) |
| ![Shinji à Mana : « Avec toutes ces expériences et ces entraînements, elle est à cran. »](docs/captures/shinji-et-mana.png) | ![Exploration : Observer, Parler, Se déplacer](docs/captures/exploration.png) |

*Captures faites dans PPSSPP. Images du jeu © GAINAX, CYBERFRONT.*

## Ce qui est traduit
- Toutes les répliques, traduites depuis le texte japonais.
- Les menus, les choix, les cartes, les messages système et le générique.
- Croix pour valider, rond pour annuler.
- Les pensées de Shinji restent affichées assez longtemps pour être lues.

Les voix restent en japonais. Quelques textes peints dans les décors (enseignes, livres, panneaux) ne sont pas traduits.

## Installation
**Aucune ISO n'est fournie.** Il faut votre propre copie du jeu japonais, version 1.01, non modifiée.

1. Vérifiez votre ISO : elle doit faire 333 283 328 octets, avec le CRC32 `4488CCC5`. 7-Zip l'affiche avec un clic droit, « CRC SHA ».
2. Téléchargez le fichier `.xdelta` dans les [Releases](../../releases).
3. Appliquez-le avec [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) : choisissez l'ISO japonaise, puis le patch. Gardez une copie de l'ISO d'origine.

   Ou en ligne de commande, avec xdelta3 :
   ```
   xdelta3 -d -s "jeu-japonais.iso" evangelion-gos1-fr-v1.0.xdelta "Evangelion - Girlfriend of Steel (Francais).iso"
   ```
4. Vérifiez le résultat : CRC32 `8E312A46`.
5. Copiez la nouvelle ISO :
   - **PS Vita** (avec Adrenaline) : dans `ux0:/pspemu/ISO/` ;
   - **PSP** (avec un custom firmware) : dans le dossier `ISO` de la Memory Stick ;
   - **PPSSPP** : ouvrez simplement le fichier.

Le patch s'applique sur le jeu japonais, **pas** sur une ISO déjà traduite en anglais.

## Signaler une erreur
Ouvrez une [issue](../../issues) avec la phrase affichée à l'écran : elle suffit à retrouver la ligne.

## Crédits
Cette traduction est construite à partir du **patch anglais 1.01 de Mugi et xyz** :
- **Mugi** : graphismes, technique, traduction anglaise ;
- **xyz** : technique.

Leur travail est ici : [tehmugi/patches_release](https://github.com/tehmugi/patches_release). Notre version reprend leurs images remises en qualité et leurs modifications du programme. Le texte français est traduit du japonais, avec l'aide d'une IA (Claude).

Une scène garde les images du jeu japonais, sans la modification apportée par le patch anglais.

Polices : [Zen Kaku Gothic New](https://github.com/googlefonts/zen-kakugothic) et M PLUS Rounded 1c, sous licence SIL Open Font License (voir `police/`).

## Pour les curieux
- `texte/` : les répliques françaises ;
- `docs/` : glossaire, guide de style et notes techniques ;
- `outils/` : les scripts qui fabriquent la version française (voir [docs/technique.md](docs/technique.md)).

## Avertissement
Projet de fans, sans lien avec les ayants droit d'Evangelion ni avec les éditeurs du jeu. Ce patch est gratuit et ne doit pas être vendu. Merci de ne pas distribuer d'ISO déjà patchée.
