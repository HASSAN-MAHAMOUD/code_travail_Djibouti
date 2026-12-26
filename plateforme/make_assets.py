"""Génère les images de la plateforme : logo original et illustrations lumineuses sur le thème du travail à Djibouti.

Ce sont des ILLUSTRATIONS dessinées par programme (pas de photos de tiers, pas de logo d'une institution).
Pour mettre vos vraies photos : remplacez les fichiers de plateforme/assets/ en gardant les mêmes noms.
Usage : python plateforme/make_assets.py
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent / "assets"
OUT.mkdir(exist_ok=True)
S = 2  # sur-échantillonnage

PEAUX = [(122, 80, 54), (96, 60, 42), (148, 102, 72), (110, 70, 48)]


def lerp(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def degrade(w, h, haut, bas):
    col = Image.new("RGB", (1, h))
    for y in range(h):
        col.putpixel((0, y), lerp(haut, bas, y / (h - 1)))
    return col.resize((w, h))


def nuage(d, x, y, taille):
    for dx, dy, r in [(0, 0, 1.0), (0.9, 0.15, 0.8), (-0.9, 0.2, 0.7), (0.3, -0.35, 0.8), (1.6, 0.3, 0.55)]:
        rr = taille * r
        d.ellipse((x + dx * taille - rr, y + dy * taille - rr * .7, x + dx * taille + rr, y + dy * taille + rr * .7), fill=(255, 255, 255, 215))


def personne(d, x, base, h, haut, pantalon, peau, casque=None, gilet=False, bras_leves=False):
    """Silhouette plate d'un travailleur (x = centre, base = pieds)."""
    u = h / 10.0
    d.rounded_rectangle((x - 1.35 * u, base - 4.6 * u, x - 0.1 * u, base), 0.3 * u, fill=pantalon)
    d.rounded_rectangle((x + 0.1 * u, base - 4.6 * u, x + 1.35 * u, base), 0.3 * u, fill=pantalon)
    d.rounded_rectangle((x - 1.45 * u, base - 0.35 * u, x - 0.05 * u, base + 0.1 * u), 0.2 * u, fill=(30, 30, 40))
    d.rounded_rectangle((x + 0.05 * u, base - 0.35 * u, x + 1.45 * u, base + 0.1 * u), 0.2 * u, fill=(30, 30, 40))
    d.rounded_rectangle((x - 1.7 * u, base - 8.0 * u, x + 1.7 * u, base - 4.3 * u), 0.6 * u, fill=haut)
    if gilet:
        d.rounded_rectangle((x - 1.7 * u, base - 8.0 * u, x + 1.7 * u, base - 4.3 * u), 0.6 * u, fill=(255, 140, 20))
        d.rectangle((x - 1.7 * u, base - 6.6 * u, x + 1.7 * u, base - 6.2 * u), fill=(235, 240, 245))
        d.rectangle((x - 1.7 * u, base - 5.4 * u, x + 1.7 * u, base - 5.0 * u), fill=(235, 240, 245))
    if bras_leves:
        d.polygon([(x + 1.5 * u, base - 7.8 * u), (x + 2.2 * u, base - 7.4 * u), (x + 3.4 * u, base - 9.6 * u), (x + 2.7 * u, base - 10.0 * u)], fill=haut)
        d.ellipse((x + 2.7 * u, base - 10.5 * u, x + 3.5 * u, base - 9.7 * u), fill=peau)
    else:
        d.rounded_rectangle((x - 2.35 * u, base - 7.8 * u, x - 1.65 * u, base - 4.4 * u), 0.3 * u, fill=haut)
    d.rounded_rectangle((x + 1.65 * u, base - 7.8 * u, x + 2.35 * u, base - 4.4 * u), 0.3 * u, fill=haut)
    d.ellipse((x - 2.4 * u, base - 4.7 * u, x - 1.6 * u, base - 3.9 * u), fill=peau)
    d.rectangle((x - 0.35 * u, base - 8.5 * u, x + 0.35 * u, base - 7.9 * u), fill=peau)
    d.ellipse((x - 1.05 * u, base - 10.0 * u, x + 1.05 * u, base - 8.0 * u), fill=peau)
    if casque:
        d.pieslice((x - 1.25 * u, base - 10.45 * u, x + 1.25 * u, base - 8.2 * u), 180, 360, fill=casque)
        d.rectangle((x - 1.5 * u, base - 9.25 * u, x + 1.5 * u, base - 9.0 * u), fill=casque)
    else:
        d.pieslice((x - 1.1 * u, base - 10.2 * u, x + 1.1 * u, base - 8.6 * u), 180, 360, fill=(30, 22, 18))


def ciel(w, h, hor):
    im = degrade(w, h, (58, 150, 232), (196, 232, 250)).convert("RGBA")
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(3, 7):
        nuage(d, random.randint(0, w), random.randint(int(h * .04), int(hor * .55)), random.randint(int(w * .03), int(w * .06)))
    d.ellipse((w * .78, hor * .12, w * .78 + w * .07, hor * .12 + w * .07), fill=(255, 247, 210, 255))
    return im


def collines(d, w, hor, hauteur, couleur):
    pts = [(0, hor)]
    for i in range(0, 41):
        x = w * i / 40
        pts.append((x, hor - hauteur * (0.5 + 0.5 * math.sin(i * 0.55 + 1)) * (0.6 + 0.4 * math.sin(i * 0.21))))
    pts.append((w, hor))
    d.polygon(pts, fill=couleur)


def portique(d, x, qy, haut, c=(31, 95, 168), c2=(240, 244, 250)):
    d.line((x, qy, x + 60, qy - haut), fill=c, width=int(haut * .045))
    d.line((x + 210, qy, x + 150, qy - haut), fill=c, width=int(haut * .045))
    d.line((x + 30, qy - haut * .5, x + 180, qy - haut * .5), fill=c, width=int(haut * .02))
    d.rectangle((x + 30, qy - haut - 24, x + 180, qy - haut + 22), fill=c2, outline=c, width=4)
    d.line((x - 320, qy - haut + 10, x + 520, qy - haut + 10), fill=c, width=int(haut * .05))
    d.line((x + 105, qy - haut - 24, x + 500, qy - haut + 10), fill=c, width=5)
    d.line((x + 105, qy - haut - 24, x - 300, qy - haut + 10), fill=c, width=5)
    d.line((x + 330, qy - haut + 18, x + 330, qy - haut + haut * .35), fill=(70, 70, 80), width=3)
    d.rectangle((x + 305, qy - haut + haut * .35, x + 355, qy - haut + haut * .35 + 30), fill=(214, 60, 52))


def conteneurs(d, w, qy, couleurs, zone=(0, 1)):
    x = int(w * zone[0]) - 20
    while x < w * zone[1]:
        cw = random.randint(150, 210)
        for lvl in range(random.randint(1, 4)):
            col = random.choice(couleurs)
            y1 = qy - (lvl + 1) * 56
            d.rectangle((x, y1, x + cw, y1 + 54), fill=col, outline=lerp(col, (0, 0, 0), .45), width=3)
            for g in range(x + 16, x + cw - 6, 20):
                d.line((g, y1 + 6, g, y1 + 48), fill=lerp(col, (0, 0, 0), .25), width=2)
        x += cw + random.randint(8, 50)


def mer(d, w, hor, bas):
    for y in range(hor, bas):
        t = (y - hor) / max(1, bas - hor)
        d.line((0, y, w, y), fill=lerp((86, 202, 214), (20, 128, 176), t))
    for _ in range(300):
        x, y = random.randint(0, w), random.randint(hor + 4, bas - 4)
        d.line((x, y, x + random.randint(20, 80), y), fill=(255, 255, 255, 120), width=2)


COUL_CONT = [(214, 74, 56), (44, 118, 186), (52, 160, 108), (240, 168, 46), (150, 96, 190), (226, 232, 238)]


def scene_port(w=1920, h=1080, travailleurs=True, graine=3):
    random.seed(graine)
    W, H = w * S, h * S
    hor = int(H * .50)
    im = ciel(W, H, hor)
    d = ImageDraw.Draw(im, "RGBA")
    collines(d, W, hor, H * .09, (214, 184, 140, 255))
    collines(d, W, hor, H * .05, (190, 156, 110, 255))
    mer(d, W, hor, int(H * .74))
    # navire
    d.polygon([(W * .08, hor + 10), (W * .36, hor + 10), (W * .33, hor + 70), (W * .11, hor + 70)], fill=(40, 60, 96))
    d.rectangle((W * .08, hor + 10, W * .36, hor + 24), fill=(214, 60, 52))
    for k in range(10):
        d.rectangle((W * .10 + k * 62, hor - 58, W * .10 + k * 62 + 52, hor + 10), fill=random.choice(COUL_CONT), outline=(30, 40, 60), width=2)
    qy = int(H * .76)
    d.rectangle((0, qy, W, H), fill=(214, 206, 192))
    d.rectangle((0, qy, W, qy + 16), fill=(150, 146, 140))
    d.rectangle((0, qy + 16, W, H), fill=lerp((214, 206, 192), (170, 162, 150), .6))
    for x in range(0, W, 220):
        d.line((x, qy + 20, x - 140, H), fill=(180, 172, 160), width=3)
    conteneurs(d, W, qy, COUL_CONT, zone=(.42, 1.1))
    for x in (int(W * .30), int(W * .62)):
        portique(d, x, qy, int(H * .36))
    if travailleurs:
        base = int(H * .97)
        for x, hh, haut, pant, peau, cas, gil, lev in [
            (W * .70, H * .30, (240, 244, 250), (40, 60, 104), PEAUX[0], (250, 250, 250), True, False),
            (W * .78, H * .33, (31, 95, 168), (50, 56, 70), PEAUX[1], (255, 196, 20), True, True),
            (W * .86, H * .29, (255, 255, 255), (44, 70, 120), PEAUX[2], (255, 120, 20), True, False),
            (W * .93, H * .31, (18, 160, 75), (50, 56, 70), PEAUX[3], (255, 255, 255), False, False)]:
            personne(d, int(x), base, int(hh), haut, pant, peau, cas, gil, lev)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


def scene_groupe(w=1600, h=520):
    random.seed(11)
    W, H = w * S, h * S
    hor = int(H * .62)
    im = ciel(W, H, hor)
    d = ImageDraw.Draw(im, "RGBA")
    collines(d, W, hor, H * .16, (214, 184, 140, 255))
    mer(d, W, hor, int(H * .78))
    qy = int(H * .80)
    d.rectangle((0, qy, W, H), fill=(214, 206, 192))
    conteneurs(d, W, qy, COUL_CONT, zone=(0, 1.1))
    portique(d, int(W * .55), qy, int(H * .6))
    base = int(H * .99)
    for k, x in enumerate([.12, .24, .36, .62, .74, .86]):
        personne(d, int(W * x), base, int(H * .62), [(240, 244, 250), (31, 95, 168), (255, 255, 255), (18, 160, 75), (240, 244, 250), (31, 95, 168)][k],
                 (44, 60, 100), PEAUX[k % 4], [(255, 255, 255), (255, 196, 20), (255, 120, 20)][k % 3], gilet=(k % 2 == 0), bras_leves=(k == 2))
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


def scene_bureau(w=1200, h=700):
    random.seed(5)
    W, H = w * S, h * S
    im = Image.new("RGBA", (W, H), (236, 244, 252, 255))
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, int(H * .72), W, H), fill=(196, 150, 104))                       # sol/bois
    fx, fy, fw, fh = int(W * .08), int(H * .08), int(W * .46), int(H * .52)           # fenêtre sur le port
    fen = scene_port(1200, 700, travailleurs=False, graine=9).resize((fw // S * S // S * 1, fh // S * 1))
    fen = fen.resize((fw, fh))
    im.paste(fen, (fx, fy))
    d.rectangle((fx, fy, fx + fw, fy + fh), outline=(255, 255, 255), width=18)
    d.line((fx + fw // 2, fy, fx + fw // 2, fy + fh), fill=(255, 255, 255), width=14)
    d.rounded_rectangle((int(W * .04), int(H * .60), int(W * .96), int(H * .66)), 10, fill=(140, 96, 60))   # bureau
    d.rectangle((int(W * .08), int(H * .66), int(W * .11), int(H * .96)), fill=(110, 74, 46))
    d.rectangle((int(W * .89), int(H * .66), int(W * .92), int(H * .96)), fill=(110, 74, 46))
    lx, ly = int(W * .22), int(H * .60)                                                  # ordinateur portable
    d.polygon([(lx, ly), (lx + 460, ly), (lx + 400, ly - 330), (lx + 60, ly - 330)], fill=(60, 70, 90))
    d.polygon([(lx + 24, ly - 8), (lx + 436, ly - 8), (lx + 386, ly - 314), (lx + 74, ly - 314)], fill=(220, 236, 252))
    for k in range(5):
        d.rounded_rectangle((lx + 100 + k * 6, ly - 280 + k * 50, lx + 330 - k * 12, ly - 250 + k * 50), 8, fill=(31, 95, 168) if k % 2 == 0 else (18, 160, 75))
    d.rounded_rectangle((lx - 40, ly, lx + 500, ly + 30), 8, fill=(90, 100, 120))
    for k, c in enumerate([(240, 244, 250), (214, 226, 244), (255, 255, 255)]):          # dossiers
        d.rounded_rectangle((int(W * .66), int(H * .60) - 40 - k * 36, int(W * .86), int(H * .60) - k * 36), 6, fill=c, outline=(150, 165, 190), width=3)
    d.rectangle((int(W * .70), int(H * .60) - 150, int(W * .84), int(H * .60) - 116), fill=(18, 160, 75))
    d.ellipse((int(W * .58), int(H * .60) - 130, int(W * .64), int(H * .60) - 40), fill=(60, 140, 80))   # plante
    d.rectangle((int(W * .595), int(H * .60) - 50, int(W * .625), int(H * .60)), fill=(214, 74, 56))
    d.polygon([(int(W * .56), int(H * .60) - 100), (int(W * .60), int(H * .60) - 200), (int(W * .63), int(H * .60) - 100)], fill=(40, 150, 80))
    d.rounded_rectangle((int(W * .06), int(H * .74), int(W * .13), int(H * .84)), 14, fill=(240, 200, 60))   # tasse
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


def scene_justice(w=1200, h=700):
    random.seed(8)
    W, H = w * S, h * S
    hor = int(H * .62)
    im = ciel(W, H, hor)
    d = ImageDraw.Draw(im, "RGBA")
    collines(d, W, hor, H * .1, (214, 184, 140, 255))
    d.rectangle((0, hor, W, H), fill=(226, 214, 190))
    bx0, bx1, by = int(W * .50), int(W * .96), int(H * .80)                            # bâtiment à colonnes
    d.polygon([(bx0 - 30, int(H * .36)), ((bx0 + bx1) // 2, int(H * .18)), (bx1 + 30, int(H * .36))], fill=(246, 240, 228), outline=(190, 178, 150))
    d.rectangle((bx0 - 30, int(H * .36), bx1 + 30, int(H * .42)), fill=(240, 232, 216))
    n = 6
    for k in range(n):
        cx = bx0 + (bx1 - bx0) * (k + .5) / n
        d.rectangle((cx - 22, int(H * .42), cx + 22, by), fill=(250, 246, 236), outline=(200, 188, 160), width=3)
    d.rectangle((bx0 - 50, by, bx1 + 50, by + 40), fill=(236, 226, 204))
    d.rectangle((bx0 - 80, by + 40, bx1 + 80, by + 90), fill=(226, 214, 190))
    c, cx, top = (31, 95, 168), int(W * .24), int(H * .26)                              # grande balance
    d.line((cx, top, cx, int(H * .80)), fill=c, width=26)
    d.line((cx - 330, top + 40, cx + 330, top + 40), fill=c, width=22)
    d.ellipse((cx - 34, top - 24, cx + 34, top + 44), fill=c)
    for sx in (-1, 1):
        x = cx + sx * 330
        d.line((x, top + 40, x - 110, top + 330), fill=c, width=8)
        d.line((x, top + 40, x + 110, top + 330), fill=c, width=8)
        d.pieslice((x - 140, top + 280, x + 140, top + 420), 0, 180, fill=(18, 160, 75) if sx > 0 else c)
    d.rounded_rectangle((cx - 180, int(H * .80), cx + 180, int(H * .80) + 40), 12, fill=c)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


# ---------- logo original : balance + lauriers + étoile ----------
def feuille(d, x, y, ang, L, c):
    pts = []
    for t in range(0, 21):
        a = t / 20 * math.pi
        r = math.sin(a) * L * .28
        pts.append((x + math.cos(ang) * (t / 20 * L) - math.sin(ang) * r * (1 if t < 21 else 1),
                    y + math.sin(ang) * (t / 20 * L) + math.cos(ang) * r))
    for t in range(20, -1, -1):
        a = t / 20 * math.pi
        r = -math.sin(a) * L * .28
        pts.append((x + math.cos(ang) * (t / 20 * L) - math.sin(ang) * r, y + math.sin(ang) * (t / 20 * L) + math.cos(ang) * r))
    d.polygon(pts, fill=c)


def logo(c_anneau, c_balance, c_laurier, c_etoile, nom):
    n = 512 * 4
    s = 4
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = cy = n // 2
    d.ellipse((20 * s, 20 * s, n - 20 * s, n - 20 * s), outline=c_anneau, width=10 * s)
    R = 212 * s
    for side in (-1, 1):                                                              # couronne de lauriers
        for k in range(9):
            phi = math.radians(38 + k * 15)                                           # angle depuis le haut
            x, y = cx + side * R * math.sin(phi), cy - R * math.cos(phi)
            ang = math.atan2(-math.sin(phi), -side * math.cos(phi)) + side * 0.38
            feuille(d, x, y, ang, 58 * s, c_laurier)
    d.line((cx, 150 * s, cx, 372 * s), fill=c_balance, width=13 * s)                  # balance
    d.line((cx - 112 * s, 190 * s, cx + 112 * s, 190 * s), fill=c_balance, width=12 * s)
    d.ellipse((cx - 14 * s, 136 * s, cx + 14 * s, 164 * s), fill=c_balance)
    for sx in (-1, 1):
        x = cx + sx * 112 * s
        d.line((x, 190 * s, x - 46 * s, 276 * s), fill=c_balance, width=5 * s)
        d.line((x, 190 * s, x + 46 * s, 276 * s), fill=c_balance, width=5 * s)
        d.pieslice((x - 56 * s, 244 * s, x + 56 * s, 308 * s), 0, 180, fill=c_balance)
    d.rounded_rectangle((cx - 70 * s, 370 * s, cx + 70 * s, 392 * s), 8 * s, fill=c_balance)
    pts = []                                                                           # étoile
    for k in range(10):
        r = (30 if k % 2 == 0 else 12) * s
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + math.cos(a) * r, 104 * s + math.sin(a) * r))
    d.polygon(pts, fill=c_etoile)
    im.resize((512, 512), Image.LANCZOS).save(OUT / nom)


def depuis_photo(chemin):
    """Prépare toutes les images de fond à partir d'UNE photo (recadrages)."""
    im = Image.open(chemin).convert("RGB")
    W, H = im.size

    def rec(x0, y0, x1, y1, taille, nom):
        im.crop((int(W * x0), int(H * y0), int(W * x1), int(H * y1))).resize(taille, Image.LANCZOS).save(OUT / nom, quality=90)

    im.resize((1920, int(1920 * H / W)), Image.LANCZOS).save(OUT / "fond_accueil.jpg", quality=90)   # accueil + fond de l'app
    im.resize((1920, int(1920 * H / W)), Image.LANCZOS).save(OUT / "fond_port.jpg", quality=86)
    rec(0.0, 0.12, 0.40, 0.66, (800, 600), "bureau.jpg")             # balance
    rec(0.0, 0.58, 0.55, 1.00, (800, 460), "justice.jpg")            # Code du travail + marteau
    rec(0.38, 0.30, 1.00, 0.80, (1600, 520), "bandeau_travail.jpg")  # ville, mer et drapeau


if __name__ == "__main__":
    import sys

    logo((255, 255, 255, 255), (255, 255, 255, 255), (120, 220, 150, 255), (255, 90, 90, 255), "logo_blanc.png")
    logo((31, 95, 168, 255), (31, 95, 168, 255), (18, 160, 75, 255), (214, 40, 57, 255), "logo.png")
    photo = OUT / "source_accueil.jpg"
    if "--illustrations" in sys.argv or not photo.exists():
        scene_port().save(OUT / "fond_accueil.jpg", quality=88)
        scene_port(travailleurs=False, graine=5).save(OUT / "fond_port.jpg", quality=86)
        scene_groupe().save(OUT / "bandeau_travail.jpg", quality=88)
        scene_bureau().save(OUT / "bureau.jpg", quality=88)
        scene_justice().save(OUT / "justice.jpg", quality=88)
    else:
        depuis_photo(photo)   # par défaut : votre photo plateforme/assets/source_accueil.jpg
    print("Images écrites dans", OUT)
