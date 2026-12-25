# Notes techniques

Chaque réplique affichée est une **image**, pas du texte.

## Refaire la version française
Il faut Windows (certains menus utilisent des polices de Windows), Python 3 et `pip install pillow numpy`.

1. Mettre dans `original/` :
   - `ULJM-05456.iso` : le jeu japonais (CRC32 `4488CCC5`) ;
   - `gfos.eng.v1.01.iso` : le même, après le [patch anglais 1.01](https://github.com/tehmugi/patches_release) (CRC32 `09DD70D0`).
2. Lancer `python -X utf8 outils/fabriquer.py` (environ deux minutes). Le résultat est `travail/evagos_fr.iso`.
3. Fabriquer le patch :
   ```
   xdelta3 -e -9 -S djw -B 400000000 -A= -s original/ULJM-05456.iso travail/evagos_fr.iso evangelion-gos1-fr.xdelta
   ```

## Corriger une réplique
Modifier sa ligne dans `texte/<script>.tsv` : `identifiant<tab>français`, avec `|` pour imposer un retour à la ligne. Puis relancer `outils/fabriquer.py`, qui contrôle aussi les lignes manquantes, la longueur et les caractères.

## Fonctionnement du jeu
- `SCRIPT.THFS` : 52 scripts binaires, texte japonais en Shift-JIS. `$a21b004` affiche `a21b004.gim`, rangé dans `IMAGE.THFS`.
- 3 340 identifiants. Seul a39085 n'a pas d'image dans le jeu.
- **Les scripts sautent par position : leur longueur doit rester identique**, sinon le jeu boucle.
- Commandes : `17 xxxx` et `1A xxxx` = attente en centièmes, `1D nom` = voix.
- Image d'une réplique : GIM 256x128, 4 bits, deux bandes de 256x54 mises bout à bout. Fonds : paires A (0 à 256) et B (256 à 480).
- Feuilles `txt_*` : la couleur n° 0 et l'opacité 255 ne sont pas dessinées. Rester à 254 au plus.
- EBOOT.BIN = BOOT.BIN, non chiffré. Adresse mémoire = position dans le fichier - 0x54 + 0x8804000.
- Tables de l'EBOOT : premier script 0x6c0e8, choix et lieux 0x6d0d4 à 0x6e450, cartes 0x6e4cc, chapitres 0x70b18, réglages 0x7175c, messages 0x71ff8, menu 0x72380, sous-menu 0x72864.
- Durée des pensées : le jeu imposait 90 images. Le code à 0x26ac8 est réécrit à la même place (`pensees()` dans `menus.py`) pour lire la durée écrite dans le script, en dixièmes.
- Boutons : croix = valider, rond = annuler. L'échange est fait à la lecture de la manette (appel en 0x88390e0), par du code placé dans une fonction inutilisée (0x88115d8). Boîtes système et menu Home : langue 2 (français), bouton 1 (croix). Voir `boutons()` dans `menus.py`. Les légendes « CHOIX OK RETOUR » sont échangées par `aide()`.

## Images reprises du jeu japonais
Une scène garde les images du jeu japonais au lieu de celles du patch anglais. `outils/construire.py` les reprend sans les modifier : le patch ne les contient pas.
