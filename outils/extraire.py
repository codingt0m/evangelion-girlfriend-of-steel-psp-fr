"""Sort des scripts le tableau de travail travail/repliques.tsv (ignore par git : contient le japonais).

Colonnes : script, ordre, identifiant, personnage, duree a l'ecran (s), scene (voix), japonais.
Duree : les commandes 17 xxxx et 1A xxxx attendent le temps xxxx (centiemes) depuis le debut de la voix (commande 1D nom),
C8 attend la fin de la voix. FE en tete de commande = imbrication dans une condition.
"""
import collections, glob, os, re, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iso
R = re.compile(rb'\xff\xff([^\n]*?)\x81\x75\$(\w+)[ ]?([^\n]*)\n')


EV = re.compile(rb'\n\xfe*[\x17\x1a](..)(?=\n)|\n\xfe*\x1d([\w ]+)(?=\n)|(?P<fin>\n\xfe*\xc8)(?=\n)|\xff\xff[^\n]*?\x81\x75\$(\w+)', re.S)


def voix():
    """Duree de chaque fichier AT3 de VOICE.THFS, en centiemes."""
    I = 'original/gfos.eng.v1.01.iso'
    p = [p for n, p, _ in iso.fichiers(I) if n.endswith('VOICE.THFS')][0]
    r = {}
    with open(I, 'rb') as h:
        h.seek(p)
        n = struct.unpack('<4I', h.read(16))[2]
        T = h.read(64 * n)
        for i in range(n):
            nom = T[i * 64 + 8:i * 64 + 48].split(b'\0')[0].decode('latin1').lower()
            pos, taille = struct.unpack_from('<2I', T, i * 64 + 48)
            h.seek(p + pos)
            r[nom.rsplit('.', 1)[0]] = taille * 100 // struct.unpack_from('<I', h.read(32), 28)[0]
    return r


VOIX = voix()


def durees(d):
    """{position de la replique: (duree, voix)}"""
    r, t, voix, att = {}, 0, '', []
    for m in EV.finditer(d):
        if m[2]:
            t, voix = 0, m[2].decode()
        elif m[1] or m['fin']:
            n = int.from_bytes(m[1], 'big') if m[1] else VOIX.get(voix.lower(), 0)
            for p, t0 in att:
                r[p] = (round((n - t0) / 100, 1) if n > t0 else 0, r[p][1])
            att, t = [], n
        else:
            r[m.start()] = 0, voix
            att.append((m.start(), t))
    return r


def repliques(f):
    d = open(f, 'rb').read()
    D = durees(d)
    # une ligne : FF FF, nom, guillemet, $identifiant, texte, guillemet, chiffres
    for k, m in enumerate(R.finditer(d)):
        t = m[3].decode('cp932', 'replace')
        t = re.sub(r'」?[\d\s]*$', '', t) if '」' in t else t
        yield k, D.get(m.start(), (0, '')), m[2].decode(), m[1].decode('cp932', 'replace'), t


if __name__ == '__main__':
    L, vus, conf = [], {}, []
    for f in sorted(glob.glob('travail/scripts/*.txt')):
        n = os.path.basename(f)[:-4]
        d = open(f, 'rb').read()
        R1 = list(repliques(f))
        brut = d.count(b'\x81\x75$')
        if brut != len(R1):
            print('ecart', n, brut, len(R1))
        for k, (du, vo), i, p, t in R1:
            if not t:   # liste de prechargement, sans texte
                continue
            if i.lower() in vus and vus[i.lower()][1:] != (p, t):
                conf.append((n, i, p, t, vus[i.lower()]))
            vus.setdefault(i.lower(), (n, p, t))
            L.append((n, k, i, p, du, vo, t))
    open('travail/repliques.tsv', 'w', encoding='utf8').write(''.join('\t'.join(map(str, x)) + '\n' for x in L))
    ims = {os.path.basename(f)[:-4].lower() for f in glob.glob('travail/image/*.gim') if os.path.getsize(f) == 16656}
    print(len(L), 'repliques,', len(vus), 'identifiants')
    print('sans image :', sorted(set(vus) - ims))
    print('images sans replique :', sorted(ims - set(vus)))
    print('identifiants a deux textes :', len(conf))
    for c in conf: print('  ', c)
    print(collections.Counter(x[3] for x in L))
    print(sum(len(x[6]) for x in L), 'caracteres')
    for n, c in collections.Counter(x[0] for x in L).items(): print(n, c, end=' | ')
