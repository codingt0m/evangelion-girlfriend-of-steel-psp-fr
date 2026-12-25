"""Construit l'ISO francaise a partir de l'ISO d'origine et des GIM modifies.

python outils/construire.py [sortie.iso]      par defaut travail/evagos_fr.iso

Prend tout ce qui se trouve dans travail/fr/image/*.gim (images) et travail/fr/iso/ (fichiers entiers,
meme arborescence que l'ISO). L'ISO d'origine n'est jamais ouverte en ecriture.
"""
import glob, os, shutil, struct, sys, zlib
from multiprocessing import Pool
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import iso, thfs

ORIG = 'original/gfos.eng.v1.01.iso'     # ISO japonaise + patch anglais 1.01
JAPON = 'original/ULJM-05456.iso'
# Images reprises telles quelles du jeu japonais : le patch anglais en avait retire la censure.
D_ORIGINE = ['P_CB10LA.gim', 'P_CB10LB.gim', 'P_CB10L_2A.gim', 'P_CB10L_2B.gim', 'P_CB10L_3A.gim', 'P_CB10L_3B.gim']
S = 2048


def _z(f):
    b = open(f, 'rb').read()
    return os.path.basename(f), len(b), zlib.compress(b, 9)


def archive(d, nouveaux):
    """THFS refaite : nouveaux = {nom: (taille, contenu compresse)} ; le reste est recopie tel quel."""
    T = thfs.table(d)
    absents = set(nouveaux) - {e[1] for e in T}
    assert not absents, absents
    pos, ent, corps = 16 + 64 * len(T), [], []
    for e in T:
        if e[1] in nouveaux:
            assert e[4] == 1
            n, b = nouveaux[e[1]]
            assert n == e[5] or e[1] in D_ORIGINE, 'taille changee : ' + e[1]
        else:
            n, b = e[5], d[e[2]:e[2] + e[3]]
        ent.append(e[0] + e[1].encode('latin1').ljust(40, b'\0') + struct.pack('<4I', pos, len(b), e[4], n))
        corps.append(b)
        pos += len(b)
    return b'THFS' + struct.pack('<3I', pos, len(T), 0) + b''.join(ent) + b''.join(corps)


def entree(b, chemin):
    """Position dans l'ISO de l'entree de repertoire du fichier."""
    u = lambda o: struct.unpack_from('<I', b, o)[0]
    sect, taille = u(16 * S + 158), u(16 * S + 166)
    for part in chemin.strip('/').split('/'):
        o, fin = sect * S, sect * S + taille
        while o < fin:
            k = b[o]
            if not k:
                o = (o // S + 1) * S
                continue
            if b[o + 33:o + 33 + b[o + 32]].split(b';')[0].decode('latin1') == part:
                break
            o += k
        else:
            raise KeyError(chemin)
        sect, taille = u(o + 2), u(o + 10)
    return o


def remplacer(b, chemin, contenu):
    """Sur place si le fichier tient dans ses secteurs, sinon a la fin de l'ISO."""
    o = entree(b, chemin)
    sect, taille = struct.unpack_from('<I', b, o + 2)[0], struct.unpack_from('<I', b, o + 10)[0]
    place = (taille + S - 1) // S * S
    if len(contenu) > place:
        b.extend(b'\0' * (-len(b) % S))
        sect = len(b) // S
        b.extend(contenu + b'\0' * (-len(contenu) % S))
        n = len(b) // S
        b[16 * S + 80:16 * S + 88] = struct.pack('<I', n) + struct.pack('>I', n)
    else:
        b[sect * S:sect * S + place] = contenu.ljust(place, b'\0')
    for q, v in ((o + 2, sect), (o + 10, len(contenu))):
        b[q:q + 8] = struct.pack('<I', v) + struct.pack('>I', v)


def main(sortie):
    b = bytearray(open(ORIG, 'rb').read())
    F = {n: (p, t) for n, p, t in iso.fichiers(ORIG)}
    gims = glob.glob('travail/fr/image/*.gim')
    if gims:
        p, t = F['/PSP_GAME/USRDIR/IMAGE.THFS']
        d = bytes(b[p:p + t])
        assert archive(d, {}) == d
        with Pool(6) as pool:
            neuf = {n: (k, z) for n, k, z in pool.map(_z, gims, 50)}
        q, u = [(q, u) for n, q, u in iso.fichiers(JAPON) if n.endswith('/IMAGE.THFS')][0]
        j = iso.lire(JAPON, q, u)
        T = {e[1]: e for e in thfs.table(j)}
        origine = {n: (T[n][5], j[T[n][2]:T[n][2] + T[n][3]]) for n in D_ORIGINE}
        a = archive(d, {**neuf, **origine})
        remplacer(b, '/PSP_GAME/USRDIR/IMAGE.THFS', a)
        print(len(gims), 'images,', t, '->', len(a), 'octets')
    for r, _, fs in os.walk('travail/fr/iso'):
        for f in fs:
            q = os.path.join(r, f)
            chemin = '/' + os.path.relpath(q, 'travail/fr/iso').replace(os.sep, '/')
            remplacer(b, chemin, open(q, 'rb').read())
            print(chemin)
    open(sortie + '.partiel', 'wb').write(b)
    os.replace(sortie + '.partiel', sortie)
    # relecture : chaque fichier de l'ISO produite est soit identique, soit celui qu'on a mis
    N = {n: (p, t) for n, p, t in iso.fichiers(sortie)}
    assert set(N) == set(F)
    if gims:
        p, t = N['/PSP_GAME/USRDIR/IMAGE.THFS']
        d2 = bytes(b[p:p + t])
        for e in thfs.table(d2):
            f = 'travail/fr/image/' + e[1]
            if e[1] in neuf:
                assert thfs.contenu(d2, e) == open(f, 'rb').read(), f
            if e[1] in origine:
                assert thfs.contenu(d2, e) == thfs.contenu(j, T[e[1]]), e[1]
    print('OK :', sortie, len(b), 'octets')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) == 2 else 'travail/evagos_fr.iso')
