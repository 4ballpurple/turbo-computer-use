"""
ressemblance.py : % de ressemblance entre le dessin Paint et l'image de référence.

  python ressemblance.py dessin_paint.png reference.png [--decalage 252] [--cote 648]

Le carré du canevas Paint (x = decalage .. decalage+cote, y = 0 .. cote) est comparé à la référence,
rognée de la même marge (3 %) pour ignorer les coins arrondis. Deux mesures, sur 128×128 px :
  - zones : % de pixels dont la couleur est proche (distance RVB < 50) — la mesure principale ;
  - couleur : 100 × (1 − écart moyen / 255).
"""
import argparse, json
import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument('dessin'); p.add_argument('ref')
p.add_argument('--decalage', type=int, default=252); p.add_argument('--cote', type=int, default=648)
p.add_argument('--retrait', type=float, default=0.03)
p.add_argument('--haut', type=int, default=0)
a = p.parse_args()

N = 128
def prep(im, box):
    return np.asarray(im.convert('RGB').crop(box).resize((N, N), Image.LANCZOS)).astype(float)

d = Image.open(a.dessin); r = Image.open(a.ref)
c, o, t = a.cote, a.decalage, a.retrait
y = a.haut
A = prep(d, (o + int(c * t), y + int(c * t), o + int(c * (1 - t)), y + int(c * (1 - t))))
w, h = r.size
B = prep(r, (int(w * t), int(h * t), int(w * (1 - t)), int(h * (1 - t))))
dist = np.linalg.norm(A - B, axis=2)
zones = 100 * (dist < 50).mean()
couleur = 100 * (1 - np.abs(A - B).mean() / 255)
print(json.dumps({'zones': round(zones, 1), 'couleur': round(couleur, 1)}))
