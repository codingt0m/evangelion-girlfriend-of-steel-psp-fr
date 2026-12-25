"""Fabrique l'ISO francaise de bout en bout : python -X utf8 outils/fabriquer.py

Entrees : original/ULJM-05456.iso (ISO japonaise) et original/gfos.eng.v1.01.iso (la meme, avec le patch anglais 1.01).
Sortie : travail/evagos_fr.iso
"""
import os, subprocess, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iso, thfs

ENTREE = 'original/gfos.eng.v1.01.iso'
CRC = {'original/ULJM-05456.iso': 0x4488CCC5, ENTREE: 0x09DD70D0}


def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    for f, attendu in CRC.items():
        if not os.path.exists(f):
            sys.exit('Fichier absent : ' + f)
        c = zlib.crc32(open(f, 'rb').read())
        if c != attendu:
            sys.exit('Mauvaise ISO : %s, CRC32 %08X au lieu de %08X' % (f, c, attendu))
    F = {n: iso.lire(ENTREE, p, t) for n, p, t in iso.fichiers(ENTREE)
         if n.endswith(('/SYSDIR/EBOOT.BIN', '/SCRIPT.THFS', '/IMAGE.THFS'))}
    for n, d in F.items():
        if n.endswith('.THFS'):
            thfs.extraire(d, 'travail/scripts' if 'SCRIPT' in n else 'travail/image')
        if not n.endswith('IMAGE.THFS'):
            open('original/' + os.path.basename(n), 'wb').write(d)
    for s in ('extraire', 'controle', 'rendre', 'menus', 'generique', 'durees', 'construire'):
        print('==', s, flush=True)
        subprocess.run([sys.executable, '-X', 'utf8', 'outils/%s.py' % s], check=True)


if __name__ == '__main__':
    main()
