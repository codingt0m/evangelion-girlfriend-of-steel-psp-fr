"""Lecture et ecriture des images GIM du jeu (4 ou 8 bits, palette RGBA8888, pixels entrelaces).

ecrire() garde l'en-tete du fichier modele : meme taille, meme format, seuls pixels et palette changent.
    python outils/gimpsp.py test        relit et refait toutes les images de travail/image
"""
import glob, os, struct, sys
import numpy as np
from PIL import Image


def _plan(d):
    """(largeur, hauteur, bits, debut pixels, debut palette, nb couleurs) ; formats du jeu seulement."""
    assert d[:11] == b'MIG.00.1PSP', "ce n'est pas un GIM"
    r, o = {}, 0x30
    while o + 16 <= len(d):
        genre, _, taille, suivant, debut = struct.unpack_from('<HHIII', d, o)
        q = o + debut
        fmt, ordre, w, h = struct.unpack_from('<4H', d, q + 4)
        r[genre] = fmt, ordre, w, h, q + struct.unpack_from('<I', d, q + 28)[0]
        o += suivant
    f, ordre, w, h, px = r[4]
    fp, _, n, _, pal = r[5]
    assert f in (4, 5) and ordre == 1 and fp == 3, 'format non gere'
    return w, h, 4 if f == 4 else 8, px, pal, n


def _blocs(w, h, bits):
    """Octets par ligne et hauteur stockee (multiple de 8)."""
    assert w * bits // 8 % 16 == 0
    return w * bits // 8, (h + 7) // 8 * 8


def lire_brut(d):
    """Indices (h, w) et palette (n, 4)."""
    w, h, bits, px, pal, n = _plan(d)
    pas, H = _blocs(w, h, bits)
    a = np.frombuffer(d, np.uint8, pas * H, px).reshape(H // 8, pas // 16, 8, 16).transpose(0, 2, 1, 3).reshape(H, pas)
    if bits == 4:
        a = np.stack([a & 15, a >> 4], -1).reshape(H, w)
    return a[:h], np.frombuffer(d, np.uint8, n * 4, pal).reshape(n, 4)


def _cachees(d, w, h, H, bits, px):
    assert bits == 8
    a = np.frombuffer(d, np.uint8, w * H, px).reshape(H // 8, w // 16, 8, 16).transpose(0, 2, 1, 3).reshape(H, w)
    return a[h:]


def lire(d):
    a, p = lire_brut(d)
    return Image.fromarray(p[a], 'RGBA')


def ecrire_brut(modele, idx, palette):
    w, h, bits, px, pal, n = _plan(modele)
    pas, H = _blocs(w, h, bits)
    a = np.asarray(idx, np.uint8)
    assert a.shape == (h, w) and len(palette) == n and a.max() < 1 << bits
    if H != h:   # lignes cachees sous l'image : celles du modele
        a = np.vstack([a, _cachees(modele, w, h, H, bits, px)])
    if bits == 4:
        a = a[:, ::2] | a[:, 1::2] << 4
    b = a.reshape(H // 8, 8, pas // 16, 16).transpose(0, 2, 1, 3).tobytes()
    r = bytearray(modele)
    r[px:px + len(b)] = b
    r[pal:pal + n * 4] = np.asarray(palette, np.uint8).tobytes()
    return bytes(r)


def ecrire(modele, im):
    """Image RGBA vers GIM. Palette exacte si l'image a assez peu de couleurs, sinon quantification."""
    n = _plan(modele)[5]
    a = np.asarray(im.convert('RGBA')).copy()
    a[a[..., 3] == 0] = 0
    c, inv = np.unique(a.reshape(-1, 4), axis=0, return_inverse=True)
    if len(c) > n:
        q = Image.fromarray(a, 'RGBA').quantize(n, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        c = np.frombuffer(q.palette.tobytes(), np.uint8).reshape(-1, 4)[:n]
        inv = np.asarray(q)
    p = np.zeros((n, 4), np.uint8)
    p[:len(c)] = c
    return ecrire_brut(modele, np.asarray(inv).reshape(a.shape[:2]), p)


def _essai(a):
    k, f = a
    d = open(f, 'rb').read()
    assert ecrire_brut(d, *lire_brut(d)) == d, f
    if k % 100 == 0 or 'mes_00' in f:   # controle croise avec le lecteur independant du depot
        import gim
        assert np.array_equal(np.asarray(gim.lire(d)), np.asarray(lire(d))), f
        e = ecrire(d, lire(d))
        assert np.array_equal(np.asarray(gim.lire(e)), np.asarray(lire(e))), f
        assert np.abs(np.asarray(lire(e)).astype(int) - np.asarray(lire(d)))[np.asarray(lire(d))[..., 3] > 0].mean() < 3, f


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if __name__ == '__main__':
    if sys.argv[1:] != ['test']:
        sys.exit(__doc__)
    from multiprocessing import Pool
    L = sorted(glob.glob('travail/image/*.gim'))
    with Pool(6) as p:
        p.map(_essai, enumerate(L), 100)
    print('OK :', len(L), "images relues et refaites a l'identique")
