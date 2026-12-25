"""Dessine les repliques francaises : texte/*.tsv -> travail/fr/image/<identifiant>.gim

python outils/rendre.py [identifiant...]      sans argument : tout

Une ligne de texte/ : identifiant <tab> francais. « | » impose le retour a la ligne, sinon il est choisi
automatiquement (deux lignes au plus, equilibrees, coupees de preference apres une ponctuation).
Les pensees de Shinji (personnage 独り言) et les passages entre *asterisques* sont en italique.
"""
import functools, glob, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gimpsp

POLICE, CORPS = 'police/ZenKakuGothicNew-Medium.ttf', 15   # la plus proche des images d'origine, une fois elargie
ETIRE = 1.12                        # elargissement des lettres
LARGEUR, CENTRE = 452, 240          # ecran de 480 points, marge de 14 de chaque cote
LIGNES = (13, 29)                   # lignes de base
FINE = 3.0                          # espace fine insecable (U+202F)
K = 8                               # surechantillonnage
MAX_LIGNES = 2


@functools.lru_cache(None)
def police(k=1):
    return ImageFont.truetype(POLICE, CORPS * k, layout_engine=ImageFont.Layout.BASIC)


def typo(t):
    """Espaces fines, apostrophe et points de suspension : la saisie reste simple dans texte/."""
    t = t.replace('...', '…').replace("'", '’')
    t = re.sub(r'[ \u00a0\u202f]*([?!;]+|»)', '\u202f\\1', t)
    t = re.sub(r'«[ \u00a0\u202f]*', '«\u202f', t)
    t = re.sub(r'[ \u00a0]+:', '\u00a0:', t)
    t = re.sub(r'^\u202f(?=[?!])', '', t)
    return t


def morceaux(t):
    """Texte tel que dessine : la police a des points de suspension centres, on les remplace par trois points."""
    return re.split('(\u202f)', t.replace('…', '...').replace('\u00a0', ' '))


def largeur(t):
    return sum(FINE if m == '\u202f' else police(8).getlength(m) / 8 * ETIRE for m in morceaux(t.replace('*', '')))


def couper(t):
    """Liste des lignes d'une replique deja passee par typo()."""
    if '|' in t:
        return [x.strip() for x in t.split('|')]
    if largeur(t) <= LARGEUR:
        return [t]
    mots, mieux = t.split(' '), None
    for i in range(1, len(mots)):
        a, b = ' '.join(mots[:i]), ' '.join(mots[i:])
        la, lb = largeur(a), largeur(b)
        if max(la, lb) > LARGEUR:
            continue
        cout = abs(la - lb)
        if a[-1] in ',.…?!;:': cout -= 90
        if len(re.sub(r'\W', '', mots[i - 1])) <= 3 and a[-1] not in ',.…?!;:': cout += 60   # pas de petit mot en fin de ligne
        if la > lb: cout += 10
        if mieux is None or cout < mieux[0]:
            mieux = cout, [a, b]
    return mieux[1] if mieux else [t]


def dessiner(lignes, italique=False):
    """Image L de 512x54, dessinee en grand puis reduite : espacement exact et accents nets."""
    im = np.zeros((54, 512), np.uint8)
    for t, y in zip(lignes, LIGNES):
        x, ital, haut = CENTRE - largeur(t) / 2, italique, y - LIGNES[0]
        for bout in re.split(r'(\*)', t):
            if bout == '*':
                ital = not ital
                continue
            g = Image.new('L', (round(512 * K / ETIRE), 20 * K))
            for m in morceaux(bout):
                if m == '\u202f':
                    x += FINE
                elif m:
                    ImageDraw.Draw(g).text((x * K / ETIRE, LIGNES[0] * K), m, 255, police(K), anchor='ls', stroke_width=1)
                    x += police(K).getlength(m) / K * ETIRE
            if ital:
                g = g.transform(g.size, Image.Transform.AFFINE, (1, .2 / ETIRE, -.2 / ETIRE * (LIGNES[0] - 4) * K, 0, 1, 0), Image.Resampling.BILINEAR)
            g = g.resize((512, 20), Image.Resampling.BOX).point(lambda v: min(255, int(v * 1.2)))
            im[haut:haut + 20] = np.maximum(im[haut:haut + 20], np.asarray(g))
    return Image.fromarray(im)


PALETTE = np.array([[v * 17] * 3 + [255] for v in range(16)], np.uint8)


def gim(modele, im):
    """Bande 512x54 vers GIM 256x128 : 16 gris opaques, du noir au blanc, comme les images du jeu."""
    a = (np.asarray(im).astype(int) + 8) // 17
    b = np.zeros((128, 256), np.uint8)
    b[:54], b[54:108] = a[:, :256], a[:, 256:]
    return gimpsp.ecrire_brut(modele, b, PALETTE)


def textes():
    r = {}
    for f in sorted(glob.glob('texte/*.tsv')):
        for n, l in enumerate(open(f, encoding='utf8'), 1):
            l = l.rstrip('\n')
            if not l or l[0] == '#':
                continue
            i, t = l.split('\t')
            assert i not in r, f'{f}:{n} {i} en double'
            r[i] = t
    return r


def personnages():
    r = {}
    for l in open('travail/repliques.tsv', encoding='utf8'):
        c = l.rstrip('\n').split('\t')
        r.setdefault(c[2].lower(), c[3])
    return r


def _un(a):
    i, t, ital, f = a
    L = couper(typo(t))
    assert len(L) <= MAX_LIGNES and max(map(largeur, L)) <= 476, (i, L)
    open('travail/fr/image/' + os.path.basename(f), 'wb').write(gim(open(f, 'rb').read(), dessiner(L, ital)))


if __name__ == '__main__':
    os.makedirs('travail/fr/image', exist_ok=True)
    F = {os.path.basename(f)[:-4].lower(): f for f in glob.glob('travail/image/*.gim')}
    T, P = textes(), personnages()
    L = [(i, t, P.get(i.lower()) == '独り言', F[i.lower()]) for i, t in T.items() if i.lower() in F and (not sys.argv[1:] or i in sys.argv[1:])]
    from multiprocessing import Pool
    with Pool(6) as p:
        p.map(_un, L, 50)
    print(len(L), 'images')
