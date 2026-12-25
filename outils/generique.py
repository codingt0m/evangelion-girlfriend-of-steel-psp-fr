"""Traduit les fonctions du generique (P_STAFCAST1 a 26, bandes de 480x256 qui defilent). Les noms restent tels quels.

python outils/generique.py   -> travail/fr/image/P_STAFCAST*.gim

Chaque ligne de L suit l'ordre des lignes trouvees dans la colonne de gauche. « = » : ligne centree. « ~ » : ne pas toucher.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import menus
from menus import BLANC, NOIRC, VIDE, Feuille

POLICE = menus.W + 'constanb.ttf'
N = 26
L = """=Distribution
Shinji Ikari
Mana Kirishima
Misato Katsuragi
Rei Ayanami
Asuka Langley Soryu
Ritsuko Akagi
Gendo Ikari
Kozo Fuyutsuki
Ryoji Kaji
Makoto Hyuga
Maya Ibuki
Shigeru Aoba
Toji Suzuhara
Kensuke Aida
Hikari Horaki
Musashi Lee Strasberg
Keita Asari
Toku, du Big Apple Diner
Toku (nouvelles scènes)
Capitaine des chars
Équipier de char
Homme en noir A
Homme en noir B
Soldats
Agent de la police ferroviaire
Pêcheur
Homme à la télévision
Femme à la télévision
Conception des personnages
Conception des machines
=Girlfriend of Steel, édition spéciale
=Équipe de la version PSP
Coordination
Programmation
Graphismes
Débogage
Chef de produit
Producteur
=Girlfriend of Steel, édition spéciale
=Équipe
Direction de l'animation
Animation clé
Contrôle vidéo
Mise en couleurs
Post-production
Direction artistique
Suivi de production
Production de l'animation
Production audio
Mixage audio
Studio
Aide à la distribution
Production du son
Ingénieur du son, effets sonores
Mise en scène, storyboard, supervision 3D
Production de l'animation 3D
Direction 3D
Modélisation 3D
Suivi de production 3D
Graphismes
Réalisation
Scénario et réalisation
Conception et production
=Girlfriend of Steel
=Équipe principale
Direction de l'animation
et des graphismes
Décors
Animation clé
Animation
Conception mécanique
Storyboard
Coordination financière
Infographie
Coordination des couleurs
Conception des cadres
Photographie des paysages
Numérisation des photos
Administration
Musique
=- Prémonition -
Paroles
Composition et arrangements
Chant
Direction de l'enregistrement
Effets sonores
Son
Mixage de l'enregistrement
Studio
Distribution des rôles
Suivi de production
Production
Coordination de production
Tests du logiciel
Conception de la boîte
Relations publiques
Réalisation de la série TV
Producteur
Scénario et réalisation
=Girlfriend of Steel, édition spéciale
=Équipe de la version anglaise PSP
Restauration des images
Traitement des images
Traduction principale
Rétro-ingénierie
Programmation en assembleur
Programmation des outils
=- Avertissement -
=Ce patch de traduction amateur
=vous est offert gratuitement.
=Ne payez en aucun cas pour une copie traduite du jeu.
=C'est un travail amateur, il ne doit pas être vendu.
=Ce patch s'applique à votre propre copie légale du jeu.
=Il ne doit pas être distribué
=déjà appliqué au jeu.
=Ce projet n'est ni affilié à GAINAX/Project Eva
=ni approuvé par eux, ni par aucun des développeurs
=d'origine du jeu.
=Conception, œuvre originale et production
~
~""".split('\n')
# page 25, vide dans l'original : notre version (y dans la bande entiere)
AJOUT = [(6222, 12, 'Version française'), (6246, 8, "Traduction amateur d'après le texte japonais,"), (6260, 8, 'réalisée sur la base du patch anglais de Mugi et xyz.')]


def lignes(a):
    """Lignes de texte de la colonne de gauche : (haut, bas, centree)."""
    clair = (a[..., 3] > 120) & (a[..., :3].min(-1) > 150)
    r, R, d = list(clair[:, :232].any(1)) + [False], [], None
    for y, v in enumerate(r):
        if v and d is None: d = y
        if not v and d is not None:
            if y - d > 3: R.append((d, y, bool(clair[d:y, 224:256].any())))
            d = None
    return R


def main():
    P = [Feuille(f'P_STAFCAST{k + 1}A', f'P_STAFCAST{k + 1}B') for k in range(N)]
    R = lignes(np.vstack([f.orig for f in P]))
    assert len(R) == len(L), (len(R), len(L))
    T = []
    for (y0, y1, c), t in zip(R, L):
        if t == '~': continue
        assert c == (t[0] == '='), (y0, t)
        T.append((y0, y1, 11 if c and y1 - y0 >= 11 and 'Ne pay' not in t and y0 < 5600 or y0 > 6400 else 8, t))
    for k, f in enumerate(P):
        h = k * 256
        for y0, y1, cap, t in T:
            a, b = max(0, y0 - 3 - h), min(256, y1 + 3 - h)
            if a < b: f.vider(0, a, 480 if t[0] == '=' else 232, b, VIDE)
        for y0, y1, cap, t in T + [(y, y + c, c, '=' + t) for y, c, t in AJOUT]:
            if y0 - 5 < h + 256 and y0 + cap + 6 > h:
                f.texte((20, y0 - h, 460, y0 - h + cap) if t[0] == '=' else (8, y0 - h, 220, y0 - h + cap), t.lstrip('='), POLICE,
                        16.5 if cap > 8 else 12.5, BLANC, 'c' if t[0] == '=' else 'd', contour=NOIRC)
        f.ecrire()
    print('generique fait')


if __name__ == '__main__':
    main()
