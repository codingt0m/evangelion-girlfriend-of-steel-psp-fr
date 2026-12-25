"""Archives THFS des deux Evangelion: Girlfriend of Steel (PSP).

python outils/thfs.py extraire <archive> <dossier>
python outils/thfs.py refaire  <archive d'origine> <dossier> <nouvelle archive>
python outils/thfs.py test     <archive>

Format : "THFS", taille totale, nombre, 0, puis 64 octets par fichier :
empreinte (8), nom (40), position, taille stockee, 1 si zlib, taille reelle.
"""
import os, struct, sys, tempfile, zlib


def table(d):
    if d[:4] != b'THFS':
        raise ValueError("ce n'est pas une archive THFS")
    r = []
    for i in range(struct.unpack_from('<I', d, 8)[0]):
        e = d[16 + i * 64:80 + i * 64]
        r.append((e[:8], e[8:48].split(b'\0')[0].decode('latin1')) + struct.unpack('<4I', e[48:]))
    return r


def contenu(d, e):
    b = d[e[2]:e[2] + e[3]]
    b = zlib.decompress(b) if e[4] else b
    if len(b) != e[5]:
        raise ValueError('taille inattendue : ' + e[1])
    return b


def extraire(d, dossier):
    os.makedirs(dossier, exist_ok=True)
    for e in table(d):
        if os.path.basename(e[1]) != e[1]:
            raise ValueError('nom refuse : ' + e[1])
        with open(os.path.join(dossier, e[1]), 'wb') as h:
            h.write(contenu(d, e))


def refaire(d, dossier):
    """Ne recompresse que les fichiers modifies ; les empreintes sont gardees telles quelles."""
    T = table(d)
    pos, entetes, corps = 16 + 64 * len(T), [], []
    for e in T:
        n = open(os.path.join(dossier, e[1]), 'rb').read()
        b = d[e[2]:e[2] + e[3]] if n == contenu(d, e) else zlib.compress(n, 9) if e[4] else n
        entetes.append(e[0] + e[1].encode('latin1').ljust(40, b'\0') + struct.pack('<4I', pos, len(b), e[4], len(n)))
        corps.append(b)
        pos += len(b)
    return b'THFS' + struct.pack('<3I', pos, len(T), 0) + b''.join(entetes) + b''.join(corps)


def test(d):
    with tempfile.TemporaryDirectory() as t:
        extraire(d, t)
        assert refaire(d, t) == d, "l'archive refaite sans changement differe de l'original"
        p = os.path.join(t, table(d)[0][1])
        n = open(p, 'rb').read() + b'essai' * 500
        open(p, 'wb').write(n)
        d2 = refaire(d, t)
        assert contenu(d2, table(d2)[0]) == n
        assert all(contenu(d2, a) == contenu(d, b) for a, b in zip(table(d2)[1:], table(d)[1:]))
    print('OK :', len(table(d)), 'fichiers, archive refaite a l\'identique, modification relue')


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or (a[0], len(a)) not in (('extraire', 3), ('refaire', 4), ('test', 2)):
        sys.exit(__doc__)
    d = open(a[1], 'rb').read()
    if a[0] == 'extraire':
        extraire(d, a[2])
    elif a[0] == 'refaire':
        open(a[3], 'wb').write(refaire(d, a[2]))
    else:
        test(d)
