"""Allonge l'affichage des pensees sans voix (identifiants g...), regle dans les scripts en dixiemes de seconde.

python outils/durees.py   -> travail/fr/iso/PSP_GAME/USRDIR/SCRIPT.THFS

Dans un script, une pensee est suivie de sa duree : 」20 = 2 s ; sans nombre, 1,5 s. C'est trop court pour lire
une phrase francaise. On vise 17 caracteres par seconde, sans jamais raccourcir.
Le jeu saute dans les scripts par position : la longueur de chaque ligne doit rester la meme. Pour ajouter un nombre
absent, on retire donc le dernier caractere japonais de la pensee (jamais affiche : l'image le remplace).
"""
import glob, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thfs

FR = {}
for f in glob.glob('texte/*.tsv'):
    for l in open(f, encoding='utf8'):
        if '\t' in l:
            k, v = l.rstrip('\n').split('\t')
            FR[k] = v.replace('|', ' ')
PENSEE = re.compile(rb'(\$(g[0-9a-z]+) ?(?:[\x81-\x9f\xe0-\xfc][\x40-\xfc]|[\x20-\x7e\xa1-\xdf])*?)([\x81-\x9f\xe0-\xfc][\x40-\xfc])\x81\x76(\d\d)?(?=\n\xfe*[\x9b\x18\xc3])')


def main():
    os.makedirs('travail/fr/scripts', exist_ok=True)
    os.makedirs('travail/fr/iso/PSP_GAME/USRDIR', exist_ok=True)
    n = [0, 0]

    def neuf(m):
        avant = int(m[4] or 15)
        apres = max(avant, min(60, 3 + math.ceil(len(FR[m[2].decode()]) / 17 * 10)))
        n[0] += 1
        n[1] += apres > avant
        return m[0] if apres == avant else m[1] + (m[3] if m[4] else b'') + b'\x81\x76%d' % apres

    for f in glob.glob('travail/scripts/*'):
        b = open(f, 'rb').read()
        c = PENSEE.sub(neuf, b)
        assert len(b) == len(c) and [m.start() for m in PENSEE.finditer(b)] == [m.start() for m in PENSEE.finditer(c)], f
        open('travail/fr/scripts/' + os.path.basename(f), 'wb').write(c)
    d = open('original/SCRIPT.THFS', 'rb').read()
    a = thfs.refaire(d, 'travail/fr/scripts')
    assert len(thfs.table(a)) == len(thfs.table(d))
    open('travail/fr/iso/PSP_GAME/USRDIR/SCRIPT.THFS', 'wb').write(a)
    print(n[0], 'pensees,', n[1], 'allongees ; archive', len(d), '->', len(a), 'octets')


if __name__ == '__main__':
    main()
