"""Lit un ISO PSP (lecture seule).

python outils/iso.py lister   <iso>
python outils/iso.py extraire <iso> <nom dans l'ISO> <fichier de sortie>
"""
import struct, sys


def lire(iso, debut, n):
    with open(iso, 'rb') as h:
        h.seek(debut)
        return h.read(n)


def fichiers(iso):
    """Liste (chemin, position en octets, taille)."""
    pvd = lire(iso, 16 * 2048, 2048)
    if pvd[1:6] != b'CD001':
        raise ValueError("ce n'est pas un ISO")
    u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]
    pile, r = [('', u32(pvd, 158), u32(pvd, 166))], []
    while pile:
        nom, secteur, taille = pile.pop()
        b, i = lire(iso, secteur * 2048, taille), 0
        while i < len(b):
            k = b[i]
            if not k:  # fin de secteur
                i = (i // 2048 + 1) * 2048
                continue
            e, i = b[i:i + k], i + k
            m = e[33:33 + e[32]]
            if m in (b'\0', b'\1'):
                continue
            q = nom + '/' + m.decode('latin1').split(';')[0]
            if e[25] & 2:
                pile.append((q, u32(e, 2), u32(e, 10)))
            else:
                r.append((q, u32(e, 2) * 2048, u32(e, 10)))
    return sorted(r)


if __name__ == '__main__':
    if len(sys.argv) < 3 or (sys.argv[1], len(sys.argv)) not in (('lister', 3), ('extraire', 5)):
        sys.exit(__doc__)
    L = fichiers(sys.argv[2])
    if sys.argv[1] == 'lister':
        for n, _, t in L:
            print('%12d  %s' % (t, n))
    else:
        c = [x for x in L if x[0].endswith(sys.argv[3])]
        if len(c) != 1:
            sys.exit('%d fichiers correspondent : %s' % (len(c), [x[0] for x in c]))
        open(sys.argv[4], 'wb').write(lire(sys.argv[2], c[0][1], c[0][2]))
        print(c[0][0], c[0][2], 'octets')
