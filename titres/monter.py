#!/usr/bin/env python3
"""Monte le film : ordre des plans, titres, son.
Usage : monter.py LARGEUR HAUTEUR son.wav sortie.mp4 lot-*.mkv
        monter.py --essai image.png seconde sortie.png   (une image avec son titre)"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FPS, DUREE = 24, 49.5
# Images rendues, dans l'ordre du montage : l'oued (960-1079) passe après le saut.
PLANS = [(0, 552), (960, 1080), (552, 960)]
BLANC = (246, 238, 226)
# début, fin, texte, seconde ligne
TITRES = [(1.4, 5.7, "800 km de dunes", None),
          (7.3, 12.2, "Camion n° 58", "10 tonnes, 1 000 chevaux"),
          (23.3, 25.3, "Un oued", None),
          (29.6, 34.0, "L'arrivée avant la nuit", None)]
FIN = 45.45  # un coup de la musique tombe ici


def doux(a, b, x):
    x = min(max((x - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


def police(taille, graisse, largeur):
    f = ImageFont.truetype(str(Path(__file__).with_name("polices") / "Archivo.ttf"), round(taille))
    f.set_variation_by_axes([graisse, largeur])
    return f


def ecrire(im, x, y, texte, f, alpha, ancre="ls", leve=0.0):
    """Le texte monte derrière sa ligne de base, comme un volet."""
    if alpha <= 0:
        return
    masque = Image.new("L", im.size, 0)
    ImageDraw.Draw(masque).text((x, y + leve), texte, font=f, fill=round(255 * alpha), anchor=ancre)
    if leve > 0.5:
        bas = round(y + f.size * 0.26)
        masque.paste(0, (0, bas, im.width, im.height))
    im.paste(Image.new("RGB", im.size, BLANC), (0, 0), masque)


def titrer(im, t):
    w, h = im.size
    u = h / 1080
    for a, b, grand, petit in TITRES:
        if a <= t <= b:
            # Le bas de l'image s'assombrit un peu pour que le texte reste lisible.
            voile = doux(a, a + 0.6, t) * (1 - doux(b - 0.35, b, t))
            pente = Image.linear_gradient("L").resize((w, h)).point(lambda p: round(max(p - 128, 0) * 1.15 * voile))
            im.paste(Image.new("RGB", im.size, (10, 7, 5)), (0, 0), pente)
            sort = 1 - doux(b - 0.35, b, t)
            f = police(74 * u, 700, 118)
            y = h - (150 if petit else 104) * u
            ecrire(im, 110 * u, y, grand, f, sort, leve=f.size * 1.2 * (1 - doux(a, a + 0.7, t)))
            if petit:
                f = police(36 * u, 500, 108)
                ecrire(im, 113 * u, y + 60 * u, petit, f, sort, leve=f.size * 1.2 * (1 - doux(a + 0.25, a + 0.95, t)))
    if t >= FIN:
        # Plein d'un coup sur la frappe, puis une avance à peine visible.
        v = 1 - doux(DUREE - 0.6, DUREE - 0.05, t)
        f = police(290 * u * (1 + 0.006 * (t - FIN)), 800, 125)
        ecrire(im, w / 2, h * 0.56, "ERG 58", f, v, "ms")
        p = v * doux(FIN + 0.9, FIN + 1.5, t)
        ecrire(im, w / 2, h * 0.56 + 96 * u, "Rallye-raid, dernière étape", police(40 * u, 500, 112), p, "ms")
        ecrire(im, w / 2, h - 74 * u, "Musique : « Achilles », Kevin MacLeod (incompetech.com), licence CC BY 4.0",
               police(23 * u, 400, 105), p * 0.8, "ms")
    return im


def rang(lot):
    """Place du morceau dans le film. Lus dans cet ordre, rien ne s'accumule en mémoire."""
    n = int(Path(lot).stem.split("-")[1])
    return next(i for i, (a, b) in enumerate(PLANS) if a <= n < b), n


def monter(w, h, son, sortie, lots):
    liste = Path(sortie).with_suffix(".txt")
    liste.write_text("".join(f"file '{Path(l).resolve()}'\n" for l in sorted(lots, key=rang)))
    lit = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", liste, "-fps_mode", "passthrough",
                            "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    ecrit = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS),
                              "-i", "-", "-i", son, "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                              "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:v", "libx264",
                              "-preset", "medium", "-crf", "16", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", sortie],
                             stdin=subprocess.PIPE)
    total, lues = round(DUREE * FPS), 0
    for i in range(total):
        brut = lit.stdout.read(w * h * 3)
        lues += len(brut) == w * h * 3
        im = Image.frombytes("RGB", (w, h), brut) if len(brut) == w * h * 3 else Image.new("RGB", (w, h))
        ecrit.stdin.write(titrer(im, i / FPS).tobytes())
    ecrit.stdin.close()
    liste.unlink()
    attendu = sum(b - a for a, b in PLANS)
    if lit.wait() or ecrit.wait() or lues != attendu:
        sys.exit(f"montage incomplet : {lues} images sur {attendu}")
    print(f"{sortie} : {total} images")


if sys.argv[1] == "--essai":
    titrer(Image.open(sys.argv[2]).convert("RGB"), float(sys.argv[3])).save(sys.argv[4])
else:
    monter(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:])
