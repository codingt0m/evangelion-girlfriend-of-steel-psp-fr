"""Controle de texte/*.tsv : lignes manquantes ou en trop, caracteres absents de la police, japonais,
largeur, nombre de lignes, vitesse de lecture, espaces et ponctuation.

python outils/controle.py [vitesse max en caracteres par seconde, 22 par defaut]
"""
import re, struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rendre as R


def caracteres(f):
    """Caracteres presents dans la police (table cmap, formats 4 et 12)."""
    d = open(f, 'rb').read()
    n = struct.unpack_from('>H', d, 4)[0]
    t = {d[12 + 16 * i:16 + 16 * i]: struct.unpack_from('>I', d, 20 + 16 * i)[0] for i in range(n)}
    c, r = t[b'cmap'], set()
    for i in range(struct.unpack_from('>H', d, c + 2)[0]):
        o = c + struct.unpack_from('>I', d, c + 8 + 8 * i)[0]
        fmt = struct.unpack_from('>H', d, o)[0]
        if fmt == 4:
            s = struct.unpack_from('>H', d, o + 6)[0]
            fins, debs = struct.unpack_from('>%dH' % (s // 2), d, o + 14), struct.unpack_from('>%dH' % (s // 2), d, o + 16 + s)
            for a, b in zip(debs, fins): r.update(range(a, b + 1))
        elif fmt == 12:
            for k in range(struct.unpack_from('>I', d, o + 12)[0]):
                a, b = struct.unpack_from('>2I', d, o + 16 + 12 * k)
                r.update(range(a, b + 1))
    return {chr(x) for x in r}


T, vmax = R.textes(), float(sys.argv[1]) if len(sys.argv) > 1 else 22
S = {}
for l in open('travail/repliques.tsv', encoding='utf8'):
    s, k, i, p, d, vo, t = l.rstrip('\n').split('\t')
    if i not in S or (float(d) and vo.upper() not in ('MAYORU', 'MAASA', 'ROAD', '')):   # la liste de prechargement n'a pas de vraie duree
        S[i] = s, p, float(d), t
HORS = {'g01024', 'a21b062'}   # images du jeu qu'aucun script n'affiche
ok, C = 0, caracteres(R.POLICE)
manque = [i for i in S if i not in T]
print('manquantes :', len(manque), ' '.join(manque[:40]))
print('en trop :', [i for i in T if i not in S and i not in HORS])
for i, t in T.items():
    L = R.couper(R.typo(t))
    pb = []
    x = {c for c in ''.join(L) if c not in C and c not in '\u202f*'}
    if x: pb.append('absent de la police %s' % x)
    if re.search('[\u3040-\u30ff\u4e00-\u9fff]', t): pb.append('japonais')
    if len(L) > 2: pb.append('%d lignes' % len(L))
    m = max(map(R.largeur, L))
    if m > R.LARGEUR: pb.append('largeur %d' % m)
    if re.search(r'  | $|^ |\.\.\.\.|,\.|[^ ?!][?!](?=\w)|(?<![\d .])\.(?=[A-ZÀ-Ü])', t.replace('L.C.L.', '')) : pb.append('espaces')
    if t.count('*') % 2: pb.append('asterisque')
    s, p, d, _ = S.get(i, ('', '', 0, ''))
    n = len(re.sub(r'[ .|*?!,]', '', t)) + t.count(' ')
    if p != '独り言' and d >= .5 and n / d > vmax: pb.append('%.0f car/s (%.1f s)' % (n / d, d))
    if pb: print(s, i, '|', t, '|', ', '.join(pb))
    else: ok += 1
print(ok, 'repliques sans remarque sur', len(T))
