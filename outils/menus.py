"""Redessine les menus, cartes et panneaux en francais, et corrige leurs cases dans l'EBOOT.

python outils/menus.py       -> travail/fr/image/*.gim et travail/fr/iso/PSP_GAME/SYSDIR/{EBOOT,BOOT}.BIN

Les cases de l'EBOOT sont des entiers 32 bits : nombre de morceaux, puis (dx, dy, x, y, largeur, hauteur, image).
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gimpsp, pixels, rendre

W = 'C:/Windows/Fonts/'
ROND, GRAS, SERIF, NOIR, ARIAL, MAIN = 'police/MPLUSRounded1c-Medium.ttf', W + 'tahomabd.ttf', W + 'georgiab.ttf', W + 'ariblk.ttf', W + 'arialbd.ttf', W + 'segoeprb.ttf'
K = 8


class Feuille:
    """Une image du jeu (ou deux moities cote a cote). Les points inchanges gardent leur couleur exacte."""
    def __init__(s, *noms):
        s.noms = noms
        s.gims = [open(f'travail/image/{n}.gim', 'rb').read() for n in noms]
        s.brut = [gimpsp.lire_brut(g) for g in s.gims]
        s.a = np.hstack([p[i] for i, p in s.brut]).astype(float)
        s.orig = s.a.copy()

    def vider(s, x0, y0, x1, y1, ref=None):
        """Remplit de la couleur ref, ou, ligne par ligne, de celle du point a gauche de la boite."""
        for y in range(y0, y1):
            s.a[y, x0:x1] = ref if ref is not None else s.a[y, x0 - 1].copy()

    def couleur(s, x0, y0, x1, y1):
        """Couleur du texte present : la plus eloignee du fond."""
        z = s.orig[y0:y1, x0:x1].reshape(-1, 4)
        f = z[0]
        return z[np.abs((z[:, :3] - f[:3]) * 1.0).sum(1).argmax()].copy()

    def poser(s, m, coul):
        """Superpose la couleur avec la couverture m (0 a 1, taille de la feuille)."""
        c, m = np.asarray(coul, float), m[..., None]
        ab = s.a[..., 3:] / 255
        ao = m + ab * (1 - m)
        s.a[..., :3] = np.where(ao > 0, (c[:3] * m + s.a[..., :3] * ab * (1 - m)) / np.maximum(ao, 1e-6), 0)
        s.a[..., 3:] = ao * 255

    def texte(s, boite, t, police, corps, coul, align='c', halo=0, contour=None, pas=None, etire=1.0, angle=0):
        """Texte dans la boite (x0, y0, x1, y1) ; le corps baisse si une ligne est trop large. « | » = ligne suivante."""
        x0, y0, x1, y1 = boite
        L = [rendre.typo(l).replace('\u202f', '\u2009' if police != ROND else '\u202f') for l in t.split('|')]
        while True:
            f = ImageFont.truetype(police, int(corps * K), layout_engine=ImageFont.Layout.BASIC)
            lg = [sum(corps * .2 if m in '\u202f\u2009' else f.getlength(m) / K * etire for m in _bouts(l)) for l in L]
            if max(lg) <= x1 - x0:
                break
            corps -= .25
            assert corps > 7, t
        h, w = s.a.shape[:2]
        im = Image.new('L', (w * 4, h * 4))
        f = ImageFont.truetype(police, round(corps * 4 * 4), layout_engine=ImageFont.Layout.BASIC)
        cap = -f.getbbox('H', anchor='ls')[1] / 16
        pas = pas or corps * 1.15
        y = (y0 + y1 + cap - pas * (len(L) - 1)) / 2
        for l, g in zip(L, lg):
            x = x0 if align == 'g' else x1 - g if align == 'd' else (x0 + x1 - g) / 2
            for m in _bouts(l):
                if m in '\u202f\u2009':
                    x += corps * .2
                    continue
                n = Image.new('L', (int(f.getlength(m)) + 64, int(corps * 16 * 2)))
                ImageDraw.Draw(n).text((32, corps * 16 * 1.4), m, 255, f, anchor='ls')
                n = n.resize((max(1, round(n.width * etire / 4)), n.height // 4), Image.Resampling.BOX)
                im.paste(255, (round((x * 16 - 32 * etire) / 4), round(y * 4 - corps * 16 * 1.4 / 4)), n)
                x += f.getlength(m) / 16 * etire
            y += pas
        if angle:
            im = im.rotate(angle, Image.Resampling.BICUBIC, center=((x0 + x1) * 2, (y0 + y1) * 2))
        m = im.resize((w, h), Image.Resampling.BOX)
        if contour is not None:
            c = Image.fromarray(np.asarray(im)).filter(ImageFilter.MaxFilter(9)).resize((w, h), Image.Resampling.BOX)
            s.poser(np.asarray(c) / 255, contour)
        if halo:
            s.poser(np.clip(np.asarray(m.filter(ImageFilter.GaussianBlur(1.6))) / 255 * halo, 0, 1), coul)
        s.poser(np.clip(np.asarray(m) / 255 * 1.1, 0, 1), coul)
        return lg

    def petit(s, cx, y, t, coul, align='c', contour=None):
        """Petites capitales ; y = haut de la premiere ligne."""
        for l in t.split('|'):
            w, P = pixels.points(l)
            x = cx - w // 2 if align == 'c' else cx
            if contour is not None:
                for a, b in P:
                    s.a[y + b - 1:y + b + 2, x + a - 1:x + a + 2] = contour
            for a, b in P:
                s.a[y + b, x + a] = coul
            y += 7
        return w

    def ecrire(s):
        x = 0
        for n, g, (idx, pal) in zip(s.noms, s.gims, s.brut):
            w = idx.shape[1]
            a, o = np.clip(s.a[:, x:x + w].round(), 0, 255), s.orig[:, x:x + w]
            x += w
            a[a[..., 3] == 0] = 0
            chg = (a != o).any(-1) & ~((a[..., 3] == 0) & (o[..., 3] == 0))
            if not chg.any():
                continue
            pal, idx = pal.copy(), idx.copy()
            libres = sorted(set(range(1, len(pal))) - set(np.unique(idx[~chg]).tolist()))
            prem = lambda c: np.concatenate([c[..., :3] * c[..., 3:] / 255, c[..., 3:]], -1)
            neuves = a[chg]
            if libres:   # les entrees liberees par l'ancien texte servent aux nouvelles couleurs
                u, nb = np.unique(neuves, axis=0, return_counts=True)
                fixes = pal[[i for i in range(len(pal)) if i not in libres]].astype(float)
                for i in libres:
                    d = ((prem(u)[:, None] - prem(fixes)[None]) ** 2).sum(-1).min(1) if len(fixes) else np.full(len(u), 1e9)
                    k = (d * np.sqrt(nb)).argmax()
                    if d[k] == 0:
                        break
                    pal[i] = u[k]
                    fixes = np.vstack([fixes, u[k]])
            p = prem(pal.astype(float))
            if 0 not in idx[~chg]:
                p[0] = 1e6      # couleur 0 inutilisee dans l'original : le jeu ne la dessine pas
            idx[chg] = [((p - v) ** 2).sum(-1).argmin() for v in prem(neuves)]
            os.makedirs('travail/fr/image', exist_ok=True)
            open(f'travail/fr/image/{n}.gim', 'wb').write(gimpsp.ecrire_brut(g, idx, pal))


def _bouts(l):
    import re
    return [b for b in re.split('([\u202f\u2009])', l.replace('…', '...').replace('\u00a0', ' ')) if b]


BLANC, NOIRC, VIDE = (255, 255, 255, 255), (0, 0, 0, 255), (0, 0, 0, 0)
E = bytearray(open('original/EBOOT.BIN', 'rb').read())


def case(pos, x, y, w, h, tex):
    """Case d'un seul morceau, a l'adresse pos du fichier."""
    assert struct.unpack_from('<I', E, pos)[0] in (1, 2) and 0 <= x and x + w <= 256 and y + h <= 256
    struct.pack_into('<8I', E, pos, 1, 0, 0, x, y, w, h, tex)


def ranger(L, rangs):
    """L = [(cle, largeur)] ; rangs = [(feuille, y, largeur libre)] -> {cle: (feuille, x, y)}"""
    libre, r = [[f, y, 0, w] for f, y, w in rangs], {}
    for cle, w in sorted(L, key=lambda c: -c[1]):
        for q in libre:
            if q[2] + w <= q[3]:
                r[cle] = q[0], q[2], q[1]
                q[2] += w + 2
                break
        else:
            raise ValueError('plus de place : %s' % cle)
    return r


def largeur(t, police, corps):
    f = ImageFont.truetype(police, int(corps * K), layout_engine=ImageFont.Layout.BASIC)
    return sum(corps * .2 if m in '\u202f\u2009' else f.getlength(m) / K for m in _bouts(rendre.typo(t)))


def choix():
    """Reponses proposees au joueur et questions (txt_move1, txt_sel1, txt_sel2A)."""
    T = {'txt_move1': (4, [
            ('続ける', 'Continuer'), ('やっぱりセーブしてから', "Sauvegarder d'abord"), ('ミサトさんに相談', 'En parler à Misato'),
            ('リツコさんに相談', 'En parler à Ritsuko'), ('加持さんに相談', 'En parler à Kaji'), ('アスカに相談', 'En parler à Asuka'),
            ('Ｌー１', 'Niveau L-1'), ('Ｌー２', 'Niveau L-2'), ('Ｌー３', 'Niveau L-3'), ('Ｌー４', 'Niveau L-4')]),
         'txt_sel1': (6, [
            ('加持リョウジさ～ん', 'Ryoji Kaji !'), ('青葉シゲルさ～ん', 'Shigeru Aoba !'), ('碇シンジく～ん', 'Shinji Ikari !'),
            ('初めはおとぎの国の海賊船', "D'abord, le bateau pirate"), ('初めは駒ヶ岳山頂', "D'abord, le mont Komagatake"),
            ('初めは湯本温泉街', "D'abord, Yumoto"), ('おとぎの国の海賊船', 'Le bateau pirate'), ('湯本温泉街', 'Yumoto'),
            ('駒ヶ岳山頂', 'Le mont Komagatake'), ('湯本温泉街のあと、最後は、', 'Et pour finir, Yumoto'),
            ('駒ヶ岳山頂ときて、最後は、', 'Et pour finir, le Komagatake'), ('湯本温泉街とくれば、最後は、', 'Et pour finir, Yumoto'),
            ('おとぎの国の海賊船、最後は', 'Et pour finir, le bateau pirate')]),
         'txt_sel2A': (7, [
            ('ミサトさんやアスカの事を考えると', 'Quand je pense à Misato et à Asuka'), ('いや、霧島さんの気持ちも考えないと', 'Non, je dois penser à Kirishima'),
            ('加持さんに相談してみようか・・・', "Et si j'en parlais à Kaji ?"), ('アスカのことが気になる', "Je m'inquiète pour Asuka"),
            ('マナのことが・・・', 'Je pense à Mana...'), ('たとえば、外へ出るか？', 'Par exemple, sortir ?'),
            ('あるいは、屋上へ行くか？', 'Ou monter sur le toit ?'), ('はたまた、トイレに隠れる？', 'Ou me cacher aux toilettes ?'),
            ('僕はもうダメだ・・・', "Je n'en peux plus...")])}
    for n, (tex, L) in T.items():
        f = Feuille(n)
        f.a[:] = 0
        l = {t: int(largeur(t, ROND, 14)) + 7 for _, t in L}
        P = ranger(list(l.items()), [(0, y, 256) for y in range(0, 252, 21)])
        for t, (_, x, y) in P.items():
            f.texte((x + 3, y, x + l[t], y + 21), t, ROND, 14, BLANC, 'g', contour=(0, 0, 0, 90))
        for ja, t in L:
            adr = E.find(b'\0' + ja.encode('cp932') + b'\0') + 1
            p = struct.pack('<I', adr - 0x54 + 0x8804000)
            i = E.find(p, 0x6d0d4)
            assert adr and 0 < i < 0x6e450 and E.find(p, i + 4, 0x6e450) < 0, ja
            assert struct.unpack_from('<I', E, i + 4 + 28)[0] == tex, (ja, struct.unpack_from('<9I', E, i))
            case(i + 4, P[t][1], P[t][2], l[t], 21, tex)
        f.a[..., 3] = np.minimum(f.a[..., 3], 254)      # comme l'original : a 255, le jeu ne dessine pas le point
        f.ecrire()


CHAPITRES = ['00 Neo Tokyo-3', '01 Sur le chemin du collège', '02 Le collège', '03 Ligne circulaire 7', '04 Le vestiaire', '05 Nouveau Kichijoji',
    "06 L'élu d'Asuka", '07 Le coin des distributeurs', '08 La banane', '09 Derrière le court de tennis', '10 La bibliothèque', '11 La nuit en ville',
    '12A Le bateau pirate', '13 Les chutes de Shiraito', '14 Le labo de Ritsuko', "15 L'hôpital militaire", "16 Le toit de l'hôpital",
    '17 Le lac Ashinoko', '18 Objet mobile non identifié', '19 Les hommes en noir', '20 Véhicule de combat polyvalent', "21 L'école militaire",
    '22 Le belvédère du mont Fuji', "23 Une nuit à l'appartement", '24 La maison du lac', '25 Le camion', '26 La salle de commandement',
    '27 En ordre de bataille', '28 Le couteau progressif', '29 Gotemba', '30 Trois dans la prairie', '31 Les aveux de Mana', '32 Le départ',
    '33 La photo', '34 Le dernier choix', "35 J'aime Asuka", "36 Mana m'attend", '37 Les conseils de Kaji', '38 Partir avec Mana',
    '12B Les sources chaudes', '12C Le mont Komagatake', ' [ Scène non vue ]']


def chapitres():
    F = {t: Feuille(f'omk_p{t}') for t in (5, 6, 7)}
    F[5].a[:] = F[6].a[:] = NOIRC
    F[7].vider(0, 0, 256, 110, NOIRC)
    l = {c: max(58, int(largeur(c.split(' ', 1)[1], ROND, 14.5)) + 5) for c in CHAPITRES}
    P = ranger(list(l.items()), [(5, y, 256) for y in range(0, 242, 22)] + [(6, y, 256) for y in range(0, 242, 22)] + [(7, y, 256) for y in range(0, 88, 22)])
    for k, c in enumerate(CHAPITRES):
        t, x, y = P[c]
        num, nom = c.split(' ', 1)
        if num:
            F[t].petit(x + 10, y, f'CHAPITRE {num}:', (190, 190, 190, 255), 'g')
        F[t].texte((x + 1, y + 6, x + l[c], y + 22), nom, ROND, 14.5, BLANC, 'g')
        case(0x70b18 + 32 * k, x, y, l[c], 22, t)
    for f in F.values():
        f.ecrire()
    f = Feuille('omk_p4')
    c = f.couleur(172, 70, 238, 82)
    f.vider(172, 66, 240, 86, NOIRC)
    f.texte((170, 60, 244, 92), 'NON VUE', GRAS, 12, c)
    f.ecrire()


def cadres():
    """Reglages et choix des scenes : titres, aide des boutons."""
    for n, titre, xt in (('cfg_p0', 'RÉGLAGES', 116), ('omk_p0', 'CHOIX DES SCÈNES', 192)):
        f = Feuille(n)
        f.vider(14, 9, xt, 31, NOIRC)
        f.texte((15, 14, xt, 29), titre, NOIR, 17, BLANC, 'g', etire=.95)
        f.ecrire()
    for n, x0, y in (('cfg_p1', 45, 47), ('omk_p1', 46, 48)):
        aide(n, x0, y, 145)


def aide(n, x0, y, fin, f=None):
    """« MOVE  OK  RETURN » a droite des symboles : le texte est orange, les symboles gris."""
    f = f or Feuille(n)
    z = f.orig[y - 1:y + 7]
    org = (z[..., 0] > 180) & (z[..., 2] < 90) & (z[..., 1] > 90) & (z[..., 1] < 200)
    cols = [x for x in np.where(org.any(0))[0] if x0 <= x < fin]
    g, d = [], None     # groupes de colonnes = mots
    for x in cols:
        if d is None or x - d > 6:
            g.append([x, x])
        g[-1][1] = d = x
    coul = f.couleur(g[0][0] - 1, y, g[0][1] + 1, y + 5)
    assert len(g) == 3, (n, g)
    # La croix valide : on echange les dessins du rond et de la croix (gris, juste a gauche de OK et de RETOUR).
    r, c = [f.orig[y - 3:y + 9, g[k][0] - 14:g[k][0] - 2].copy() for k in (1, 2)]
    f.a[y - 3:y + 9, g[1][0] - 14:g[1][0] - 2], f.a[y - 3:y + 9, g[2][0] - 14:g[2][0] - 2] = c, r
    for (a, b), t in zip(g, ('CHOIX', 'OK', 'RETOUR')):
        f.vider(a, y - 1, b + 1, y + 7, NOIRC)
        ys = np.where(org[:, a:b + 1].any(1))[0]
        f.petit(a, y - 1 + ys[0], t, coul, 'g')
    f.ecrire()


def reglages():
    N = ['Volume musique', 'Volume voix', 'Voix système', 'Sauvegarde auto', 'Retour']
    for n, xs, y0 in (('cfg_p2', (1, 105), 111), ('cfg_p3', (1,), 1)):
        f = Feuille(n)
        for x in xs:
            for k, t in enumerate(N):
                y = y0 + 21 * k
                c = f.couleur(x + 12, y + 3, x + 90, y + 15)
                f.vider(x + 6, y + 3, x + 94, y + 16)
                f.texte((x + 3, y, x + 97, y + 18), t, GRAS, 11, c)
        if n == 'cfg_p3':
            for y in (3, 27):
                for x, t in ((109, 'Activée'), (182, 'Désactivée')):
                    c = f.couleur(x + 8, y + 5, x + 60, y + 18)
                    f.vider(x + 6, y + 4, x + 63, y + 18)
                    f.texte((x + 6, y, x + 63, y + 22), t, GRAS, 11, c)
            for y, t in ((105, 'Règle le volume de la musique.'), (143, 'Règle le volume des dialogues.'), (181, 'Choisit la voix du système.'),
                         (219, 'Enregistre les réglages et revient|au menu.')):
                aide_texte(f, y, t)
        f.ecrire()
    f = Feuille('cfg_p4')
    aide_texte(f, 0, 'Active ou désactive|la sauvegarde automatique.')
    f.ecrire()


def aide_texte(f, y, t):
    f.vider(0, y, 256, y + 37, NOIRC)
    n = t.count('|') + 1
    f.texte((3, y, 254, y + (18 if n == 1 else 36)), t, ROND, 14, BLANC, 'g', pas=18)


def messages():
    f = Feuille('mes_00')
    for y0, y1 in ((11, 51), (119, 157)):
        for x, t in ((10, 'OUI'), (119, 'NON')):
            c = f.couleur(x + 5, y0, x + 95, y1)
            f.vider(x + 1, y0, x + 98, y1, NOIRC)
            f.texte((x, y0 - 1, x + 99, y1 + 2), t, ARIAL, 31, c, halo=.8)
    for x, t in ((1, 'En débat'), (70, 'Adopté'), (139, 'Rejeté')):
        c = f.couleur(x + 5, 93, x + 62, 105)
        f.vider(x + 4, 92, x + 63, 105)
        f.texte((x + 3, 89, x + 64, 107), t, GRAS, 11, c)
    f.ecrire()
    f = Feuille('mes_02A', 'mes_02B')
    fond = f.orig[40, 200].copy()
    for y, t in ((0, 'Les réglages sont terminés.'), (62, 'Les réglages sont terminés.|Revenir au menu précédent ?'), (124, 'Jouer cette scène ?')):
        f.vider(0, y, 291, y + 57, fond)
        f.texte((4, y, 288, y + (18 if '|' not in t else 36)), t, ROND, 14, BLANC, 'g', pas=17)
    f.ecrire()


def menus():
    for n, y0, L in (('m_menu', 131, ('Sauvegarder', 'Charger', 'Effacer', 'Réglages', 'Retour')),
                     ('m_menu2', 0, ('Nouvelle partie', 'Continuer', 'Réglages', 'Choix des scènes'))):
        f = Feuille(n)
        for k, t in enumerate(L):
            for x in (0, 105):
                y = y0 + 21 * k
                c = f.couleur(x + 8, y + 4, x + 97, y + 16)
                f.vider(x + 5, y + 4, x + 100, y + 17)
                f.texte((x + 3, y, x + 102, y + 20), t, GRAS, 11, c)
        if n == 'm_menu2':
            c = f.couleur(24, 94, 170, 109)
            f.vider(20, 92, 178, 112, VIDE)
            f.texte((24, 93, 172, 110), 'Appuyez sur START', GRAS, 12.5, c, contour=(20, 15, 5, 200))
        f.ecrire()
    f = Feuille('save_p0')
    for k, t in enumerate(('Sauvegarde de la partie', 'Chargement de la partie', 'Sauvegarde du système', 'Chargement du système')):
        y = 1 + 25 * k
        f.vider(48, y, 249, y + 24, NOIRC)
        f.texte((48, y, 241, y + 24), t, GRAS, 15.5, BLANC if k < 2 else (255, 153, 0, 255), 'd')
    f.ecrire()
    f = Feuille('save_p1')
    f.vider(0, 92, 256, 164, NOIRC)
    f.texte((4, 92, 252, 164), "Sauvegarde du système...|Ne retirez pas la Memory Stick™|et n'éteignez pas la console.", GRAS, 11, BLANC, pas=13.5)
    f.ecrire()


def systeme():
    f = Feuille('sys_p01')
    for y in (10, 52, 94, 138, 180, 222):
        for x, t in ((0, 'Observer' if y < 130 else 'Parler'), (93, 'Se déplacer' if y < 130 else 'Réfléchir')):
            c = f.couleur(x + 16, y + 8, x + 74, y + 24)
            f.vider(x + 10, y + 7, x + 78, y + 25, f.orig[y + 8, x + 12].copy())
            f.texte((x + 6, y - 1, x + 82, y + 31), t, SERIF, 12, c, halo=.35)
    f.ecrire()
    f = Feuille('sys_p03')
    f.vider(175, 109, 202, 129, VIDE)
    f.petit(177, 112, 'SCÈNE|SUIV.', BLANC, 'g', contour=NOIRC)
    c = f.couleur(47, 174, 165, 190)
    f.vider(40, 168, 175, 196, VIDE)
    f.texte((42, 170, 170, 192), 'Scène suivante', GRAS, 14.5, c, halo=.5)
    f.ecrire()
    f = Feuille('sys_p04')
    f.vider(46, 201, 204, 235, NOIRC)
    f.texte((48, 200, 202, 236), 'Chargement...', W + 'times.ttf', 25, BLANC)
    f.ecrire()


LIEUX0 = ['DERRIÈRE LE TENNIS', 'CASIERS', 'COULOIR', 'SALLE DE CLASSE', 'TOIT', 'BIBLIOTHÈQUE', 'SALLE DE CUISINE', 'SOINS INTENSIFS', 'HALL',
          'TOILETTES', "SALLE D'ATTENTE", 'CAGE EVA-00', 'CAGE EVA-01', 'CAGE EVA-02', 'SALLE DE COMMANDE', 'KABUKICHO', 'DISTRIBUTEURS',
          'VESTIAIRE HOMMES', 'PORTE DU GEOFRONT', 'ESCALATOR E-1', 'ASCENSEUR V-1', 'COULOIR A-1', 'COULOIR B-1', 'COULOIR B-2']
LIEUX1 = ['COULOIR C-1', 'COULOIR C-2', 'SECTION D-5', 'COULOIR G-4', 'L-1', 'L-2', 'L-3', 'L-4', 'ASCENSEURS L-1', 'ASCENSEURS L-2', 'ASCENSEURS L-3',
          'ASCENSEURS L-4', 'EST', 'OUEST', 'SUD', 'NORD', 'ENTRÉE']
BOITES = ['COURT DE|TENNIS', 'CASIERS', 'COULOIR', 'CLASSE', 'TOIT', 'BIBLIOTHÈQUE', 'SALLE DE|CUISINE', 'ENTRÉE', 'SOINS|INTENSIFS', 'HALL', 'TOILETTES', 'EST']


def cartes():
    f = Feuille('move_p0')
    f.a[:168, :211] = 0
    for k, t in enumerate(LIEUX0):
        assert f.petit(k // 12 * 106 + 52, k % 12 * 14 + 5, t, BLANC) <= 104, t
    f.ecrire()
    f = Feuille('move_p1')
    f.a[:, :105] = 0
    for k, t in enumerate(LIEUX1):
        assert f.petit(52, k * 14 + 5, t, BLANC) <= 104, t
    for (x0, y0, x1, y1), t in (((134, 7, 248, 20), 'Choix du lieu'), ((139, 35, 242, 47), 'Position'), ((139, 118, 242, 130), 'Destination')):
        c = f.couleur(x0 + 2, y0, x1 - 2, y1)
        f.vider(x0, y0, x1, y1)
        f.texte((x0, y0 - 1, x1, y1 + 1), t, GRAS, 11.5, c)
    aide('move_p1', 149, 173, 247, f)
    f = Feuille('move_p2')
    for X, L in ((0, BOITES), (132, ['OUEST', 'SUD', 'NORD'])):
        for k, t in enumerate(L):
            for x in (X, X + 62):
                y = 20 * k
                c = f.couleur(x + 6, y + 3, x + 56, y + 14)
                f.vider(x + 3, y + 2, x + 59, y + 16, NOIRC)
                f.petit(x + 31, y + (3 if '|' in t else 7), t, c)
    for x, y in ((127, 62), (181, 60)):
        r = f.orig[y + 7, x + 3].copy()
        f.vider(x + 4, y + 2, x + 44, y + 13, r)
        f.petit(x + 24, y + 2, 'POSITION|ACTUELLE', BLANC)
    f.ecrire()


# etiquettes des plans : x0, y0, x1 du texte anglais, cote du trait (d = trait a droite du texte), francais
PLANS = {3: [(39, 31, 100, 'g', 'PORTE DU GEOFRONT'), (194, 31, 241, 'g', 'SECTION D-5'), (147, 57, 195, 'g', 'COULOIR B-1'),
             (147, 67, 197, 'g', 'COULOIR B-2'), (257, 65, 306, 'g', 'COULOIR C-2'), (152, 98, 206, 'g', 'ESCALATOR E-1'),
             (236, 98, 286, 'd', 'ASC. V-1'), (18, 124, 66, 'd', 'COULOIR A-1'), (112, 124, 159, 'd', 'COULOIR C-1'),
             (235, 124, 306, 'g', 'ASCENSEURS L-1')],
         4: [(108, 21, 184, 'g', 'VESTIAIRE HOMMES'), (155, 31, 255, 'g', 'DISTRIBUTEURS'), (107, 57, 180, 'd', 'ASCENSEURS L-2'),
             (177, 67, 227, 'd', 'ASCENSEUR V-1')],
         5: [(89, 21, 179, 'g', 'LABO DU PR AKAGI'), (106, 31, 179, 'd', 'ASCENSEURS L-3'), (57, 57, 107, 'd', 'COULOIR G-4'),
             (176, 57, 226, 'd', 'ASC. V-1'), (128, 130, 243, 'g', 'SALLE DE COMMANDEMENT')],
         6: [(102, 31, 175, 'd', 'ASCENSEURS L-4'), (44, 44, 100, 'd', "SALLE D'ATTENTE"), (170, 57, 220, 'd', 'ASCENSEUR V-1'),
             (38, 65, 90, 'd', 'CAGE EVA-00'), (30, 86, 80, 'd', 'CAGE EVA-01'), (17, 106, 69, 'd', 'CAGE EVA-02')]}
TITRES = [(119, 'Collège'), (220, "Hôpital de la Force d'Autodéfense"), (98, 'Nouveau Kabukicho')] + [(121, 'QG de la NERV')] * 4
BLOCS = [(54, 69, 93), (50, 107, 92), (119, 70, 159), (125, 110, 165), (177, 91, 217), (102, 150, 143)]


def plans():
    """Fonds des cartes : nom du lieu en bas a gauche, etiquettes des salles."""
    for n, (x1, titre) in enumerate(TITRES):
        f = Feuille(*(f'move_map{n}{c}' for c in ('AB' if n < 4 else 'ab')))
        y0, y1 = (213, 231) if n in (0, 2, 3, 4, 5, 6) else (214, 232)
        for x in range(9, x1 - 3):      # cadre noir a bord blanc : on efface l'interieur, puis on le raccourcit
            f.a[y0 - 1:y1 + 2, x] = f.orig[y0 - 1:y1 + 2, 9]
            f.a[y0 + 2:y1 - 1, x] = NOIRC
        fin = x1
        l = ImageFont.truetype(GRAS, 11 * K).getlength(titre) / K + 12
        if l < x1 - 5:
            fin = round(5 + l)
            bout = f.orig[y0 - 1:y1 + 2, x1 - 4:x1 + 3].copy()
            bout[3:-3, :3] = NOIRC
            f.a[y0 - 1:y1 + 2, fin - 4:x1 + 3] = 0
            f.a[y0 - 1:y1 + 2, fin - 4:fin + 3] = bout
        f.texte((7, y0, fin - 2, y1), titre, GRAS, 11, BLANC)
        if n == 2:
            for k, (a, y, b) in enumerate(BLOCS):
                z = f.a[y - 5:y + 10, a - 4:b + 6]
                gris = np.ptp(z[..., :3], axis=-1) < 30     # lettres et contour, pas les traits verts
                z[gris] = 0
                f.texte((a - 6, y - 4, b + 8, y + 9), f'Bloc {k + 1}', GRAS, 10.5, BLANC, contour=NOIRC)
        for a, y, b, cote, t in PLANS.get(n, []) + ([(27, 179, 97, 'g', 'POSITION ACTUELLE'), (27, 194, 75, 'g', 'DESTINATION')] if n > 2 else []):
            z = f.a[y - 1:y + 6, a:b + 1]
            z[z[..., :3].min(-1) > 60] = 0
            l = pixels.points(t)[0]
            f.petit(a if cote == 'g' else b + 1 - l, y - 1, t, BLANC, 'g')
        f.ecrire()


def panneaux():
    """Textes dessines dans les decors."""
    for n, L in (('P_kyukei', [((0, 110, 480, 150), 'Entracte', 'c')]), ('P_TUDUKU', [((250, 215, 458, 245), 'À suivre...', 'd')]),
                 ('P_C106', [((0, 105, 480, 155), 'Et, le dimanche matin...', 'c')])):
        f = Feuille(_reel(n + 'A'), _reel(n + 'B'))
        f.a[:, :480] = NOIRC
        for b, t, al in L:
            f.texte(b, t, NOIR, 21, BLANC, al, etire=1.05)
        f.ecrire()
    f, g = Feuille('P_C143TA', 'P_C143TB'), Feuille('P_C143A', 'P_C143B')
    f.a[225:252, :480] = g.a[225:252, :480]
    f.texte((6, 228, 474, 250), 'NOUVELLE ARME : ATTRAPE-ANGE VERTICAL', ROND, 17, BLANC, contour=NOIRC)
    f.ecrire()
    f = Feuille('P_C054A', 'P_C054B')     # le mot de Mana sur le casier
    papier = f.orig[215, 140].copy()
    for x0, y0, x1, y1 in ((131, 80, 211, 168), (211, 80, 230, 172), (226, 124, 247, 170), (129, 166, 206, 212)):
        f.a[y0:y1, x0:x1] = papier
    f.a[165:172, 226:260] = np.where((f.orig[165:172, 226:260, :1] > 200) & (f.orig[165:172, 226:260, 1:2] < 90), f.orig[165:172, 226:260], papier)
    for x0, y0, x1, y1 in ((255, 130, 285, 170),):
        f.a[y0:y1, x0:x1] = f.orig[y0:y1, x0:x1]
    f.texte((132, 82, 226, 166), 'Je suis|déjà|rentrée', MAIN, 19, (20, 20, 20, 255), pas=26, angle=4)
    f.texte((131, 170, 228, 206), 'Pardon !', MAIN, 19, (224, 130, 20, 255), angle=8)
    f.ecrire()
    f = Feuille('P_SCHOOL04A')
    c, fond = f.couleur(20, 38, 84, 84), f.orig[37, 60].copy()
    for y in range(36, 86):
        z = f.a[y, 0:114]
        z[np.abs(z - fond).sum(1) > 40] = fond
    f.texte((2, 36, 108, 84), 'SALLE DE|CUISINE', W + 'ARIALNB.TTF', 18, c, pas=21)
    f.ecrire()


def _reel(n):
    return next(x[:-4] for x in os.listdir('travail/image') if x.lower() == n.lower() + '.gim')


def programme():
    """Messages affiches par la console et titres de sauvegarde, ecrits a la meme place (fin de zone a zero comprise)."""
    M = [(b'No Memory Stick', "Pas de Memory Stick™.\nPour sauvegarder, il faut environ\n640 Ko d'espace libre.\n\nCommencer quand même ?"),
         (b'This game features', "Ce jeu sauvegarde automatiquement.\nLe voyant de la Memory Stick™ clignote\npendant la sauvegarde. Ne la retirez pas\net n'éteignez pas la console."),
         (b'Process was interrupted.', 'Opération annulée.'), (b'Failed to load System Data.', "Échec du chargement du système.\nAnnuler le chargement ?"),
         (b'Junior High School', 'Collège'), (b'NERV Headquarters', 'QG de la NERV'), (b'New Kabukicho', 'Kabukicho'), (b'SSDF Hospital', 'Hôpital'),
         (b'Intermission', 'Entracte'), (b'System Data\0', 'Système'), (b'Girlfriend of Steel System data', 'Girlfriend of Steel, système'),
         (b'Game Data', 'Partie'), (b'No Data\0', 'Vide')]
    for a, t in M:
        L = []
        o = E.find(a)
        while o >= 0:
            k = o
            while E[k - 1] == 32: k -= 1
            if E[k - 1] in (0, 8): L.append(k)      # 8 : fin du pointeur qui precede
            o = E.find(a, o + 1)
        assert len(L) == 1, (a, L)
        o, t = L[0], t.encode()
        fin = E.index(0, o) + 1
        zero = fin
        while E[zero] == 0 and zero - fin < 64: zero += 1
        place = (zero if zero - fin >= 32 else fin) - o     # sans reserve visible, on reste dans la longueur anglaise
        assert len(t) < place, (a, len(t), place)
        E[o:fin] = bytes(fin - o)
        E[o:o + len(t)] = t


def pensees():
    """Duree des pensees. Le jeu imposait 90 images (1,5 s) et ignorait le nombre place en fin de ligne dans le script.
    Le code qui reconnait un identifiant ($...) est reecrit a la meme place pour lire ce nombre, en dixiemes de seconde
    (sans nombre : toujours 90 images). Voir durees.py."""
    a0, a1, v0, v1, t0, t1, t2, t3, s4, sp = 4, 5, 2, 3, 8, 9, 10, 11, 20, 29
    I = lambda op, rs, rt, im: op << 26 | rs << 21 | rt << 16 | im & 0xffff
    R = lambda rs, rt, rd, sa, fn: rs << 21 | rt << 16 | rd << 11 | sa << 6 | fn
    addu, sll, addiu = (lambda d, s, t: R(s, t, d, 0, 0x21)), (lambda d, t, n: R(0, t, d, n, 0)), (lambda t, s, n: I(9, s, t, n))
    ici, fin, suite = 0x26ac8, 0x26b4c, 0x26b6c
    C = [addu(v0, v0, sp), I(0x28, v0, 0, 0x124),                       # zero final de la ligne copiee en sp+0x124
         I(0x24, v0, t0, 0x123), I(0x24, v0, t1, 0x122),                # deux derniers caracteres
         addiu(t0, t0, -48), addiu(t1, t1, -48), I(11, t1, t2, 10),     # t2 = le premier est un chiffre
         sll(t3, t1, 3), sll(t1, t1, 1), addu(t1, t1, t3), addu(t0, t0, t1),
         sll(t1, t0, 1), sll(t0, t0, 2), addu(t0, t0, t1),              # dixiemes x 6 = images
         addiu(t1, 0, 90), R(t1, t2, t0, 0, 0x0a),                      # movz : pas de nombre -> 90
         addiu(a1, sp, 0x124), addiu(v1, 0, 0x24)]
    b = len(C)                                                          # cherche « $ » dans la ligne
    C += [I(0x20, a1, v0, 0), I(4, v0, 0, (suite - ici) // 4 - b - 2), addiu(a1, a1, 1), I(5, v0, v1, -4), 0]
    C += [I(0x23, s4, t1, 0xc90), addiu(t2, 0, -1), I(0x14, t1, t2, 1), I(0x2b, s4, t0, 0xc90)]     # beql : si duree = -1
    C += [3 << 26 | 0x8825384 >> 2, 0, addu(a0, v0, 0), 3 << 26 | 0x883229c - 0x154 >> 2, addiu(a1, sp, 0x124)]
    assert struct.unpack_from('<I', E, 0x26b1c)[0] == C[-2]             # meme appel que dans l'original
    C += [0] * ((fin - ici) // 4 - len(C))
    assert len(C) == (fin - ici) // 4
    struct.pack_into(f'<{len(C)}I', E, ici, *C)


def boutons():
    """La croix valide, le rond annule ; boites du systeme et menu Home en francais.
    Echange fait juste apres l'unique lecture de la manette utile au jeu (0x88390e0). Le code ajoute occupe une fonction
    de bibliotheque que rien n'appelle (0x88115d8, 28 mots) et la petite routine de langue du patch de Mugi (0x883ec90)."""
    B = 0x8804000 - 0x54
    zero, v0, v1, a0, a1, t0, s0, sp, ra = 0, 2, 3, 4, 5, 8, 16, 29, 31
    I = lambda op, rs, rt, im: op << 26 | rs << 21 | rt << 16 | im & 0xffff
    R = lambda rs, rt, rd, sa, fn: rs << 21 | rt << 16 | rd << 11 | sa << 6 | fn
    J = lambda op, a: op << 26 | (a & 0xfffffff) >> 2
    li, lw, sw = (lambda t, n: I(9, zero, t, n)), (lambda t, n, b: I(35, b, t, n)), (lambda t, n, b: I(43, b, t, n))
    jr = R(ra, 0, 0, 0, 8)

    def poser(a, avant, code):
        assert [struct.unpack_from('<I', E, a - B + 4 * k)[0] for k in range(len(avant))] == avant, hex(a)
        struct.pack_into(f'<{len(code)}I', E, a - B, *code)
    trou, lecture = 0x88115d8, 0x883afc8
    touches = [I(9, sp, sp, -16), sw(ra, 12, sp), sw(a0, 8, sp), J(3, lecture), 0, lw(a0, 8, sp), lw(v1, 4, a0),
               R(0, v1, t0, 1, 2), R(t0, v1, t0, 0, 0x26), I(12, t0, t0, 0x2000),      # t0 = rond different de croix
               R(v1, t0, v1, 0, 0x26), R(0, t0, t0, 1, 0), R(v1, t0, v1, 0, 0x26),     # si oui, inverser les deux
               sw(v1, 4, a0), lw(ra, 12, sp), jr, I(9, sp, sp, 16)]
    sauvegarde = [li(v1, 2), sw(v1, 4, a1), li(v1, 1), J(2, 0x881d2bc), sw(v1, 8, a1)]  # langue 2 = francais, bouton 1 = croix
    assert len(touches + sauvegarde) <= 28
    poser(trou, [0x27bdff70, 0x27ad007c], touches + sauvegarde)
    poser(0x88390e0, [J(3, lecture)], [J(3, trou)])
    poser(0x881d2b4, [J(2, 0x883ec9c)], [J(2, trou + 4 * len(touches))])
    poser(0x883ec90, [0x34020001, jr, 0xae020004, 0x34030001, J(2, 0x881d2bc), 0xaca30004], [li(v0, 2), sw(v0, 4, s0), li(v0, 1), jr, sw(v0, 8, s0), 0])
    poser(0x8838d1c, [li(a0, 1), J(3, 0x883b148), li(a1, 0)], [li(a0, 2), J(3, 0x883b148), li(a1, 1)])


if __name__ == '__main__':
    for g in (choix, chapitres, cadres, reglages, messages, menus, systeme, cartes, plans, panneaux, programme, pensees, boutons):
        g()
    assert len(E) == os.path.getsize('original/EBOOT.BIN')
    os.makedirs('travail/fr/iso/PSP_GAME/SYSDIR', exist_ok=True)
    for n in ('EBOOT.BIN', 'BOOT.BIN'):
        open('travail/fr/iso/PSP_GAME/SYSDIR/' + n, 'wb').write(E)
    print('menus faits')
