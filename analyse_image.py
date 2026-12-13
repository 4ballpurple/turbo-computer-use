"""
analyse_image.py : transforme une image (dessin plat, style icône) en liste de formes à dessiner dans Paint.

  python analyse_image.py reference.png spec.json [--apercu apercu.png] [--cote 648] [--decalage 252]

Sortie (spec.json), en pixels du canevas Paint (carré de `cote` px, décalé de `decalage` px vers la droite) :
  {"fond": "#RRGGBB", "formes": [{"type": "rect|ovale|triangle", "couleur": "#..", "boite": [x0,y0,x1,y1]}, ...]}
Les formes qu'aucun modèle (rectangle, ovale, triangle) ne couvre bien sont découpées en bandes de rectangles.
"""
import argparse, json
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage

p = argparse.ArgumentParser()
p.add_argument('src'); p.add_argument('out')
p.add_argument('--apercu'); p.add_argument('--cote', type=int, default=648)
p.add_argument('--decalage', type=int, default=252)
p.add_argument('--retrait', type=float, default=0.03, help='marge rognée sur chaque bord (coins arrondis)')
p.add_argument('--couleurs', type=int, default=40)
p.add_argument('--aire_min', type=float, default=0.0012, help='aire minimale d\'une forme, en fraction de l\'image')
p.add_argument('--bande', type=int, default=6, help='hauteur des bandes de secours, en px canevas')
p.add_argument('--median', type=int, default=3, help='taille du filtre médian (5 arrondit les petits carrés)')
p.add_argument('--seuil', type=float, default=0.84, help='ressemblance minimale (IoU) pour utiliser un modèle de forme')
a = p.parse_args()

W = 216  # résolution de travail
img = Image.open(a.src).convert('RGB')
w, h = img.size
r = a.retrait
img = img.crop((int(w * r), int(h * r), int(w * (1 - r)), int(h * (1 - r))))
img = img.resize((W, W), Image.LANCZOS).filter(ImageFilter.MedianFilter(a.median))
arr = np.asarray(img).astype(int)

# Masquer le bouton « Modifier / ... » de Gemini en haut à droite (le remplacer par la couleur dominante voisine)
y0, y1, x0, x1 = 0, int(0.075 * W), int(0.74 * W), W
band = arr[y0:y1, int(0.6 * W):x0].reshape(-1, 3)
vals, cnt = np.unique(band, axis=0, return_counts=True)
arr[y0:y1, x0:x1] = vals[cnt.argmax()]

q = Image.fromarray(arr.astype(np.uint8)).quantize(colors=a.couleurs, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
lab = np.asarray(q)
pal = np.array(q.getpalette()[:a.couleurs * 3]).reshape(-1, 3)

# Fusionner les couleurs très proches
used = np.unique(lab)
groups = {}
for c in used:
    for g in list(groups):
        if np.linalg.norm(pal[c] - pal[g]) < 28:
            groups[g].append(c); break
    else:
        groups[c] = [c]
lab2 = np.zeros_like(lab)
cols = []
for i, (g, members) in enumerate(groups.items()):
    m = np.isin(lab, members)
    lab2[m] = i
    cols.append(np.median(arr[m], axis=0))
cols = np.array(cols)

# 2e passe : fusionner les groupes dont les couleurs médianes sont presque identiques
# (sinon une herbe légèrement texturée donne deux verts et des dizaines de bandes inutiles)
fusion = True
while fusion:
    fusion = False
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            if np.linalg.norm(cols[i] - cols[j]) < 20:
                lab2[lab2 == j] = i
                lab2[lab2 > j] -= 1
                cols[i] = np.median(arr[lab2 == i], axis=0)
                cols = np.delete(cols, j, axis=0)
                fusion = True
                break
        if fusion:
            break

def hexa(c):
    return '#%02X%02X%02X' % tuple(int(round(v)) for v in c)

counts = np.bincount(lab2.ravel(), minlength=len(cols))
fond = int(counts.argmax())
S = a.cote / W  # échelle travail -> canevas

yy, xx = np.mgrid[0:W, 0:W]
def modeles(bx0, by0, bx1, by1):
    rect = (xx >= bx0) & (xx <= bx1) & (yy >= by0) & (yy <= by1)
    cx, cy, rx, ry = (bx0 + bx1) / 2, (by0 + by1) / 2, max((bx1 - bx0 + 1) / 2, .5), max((by1 - by0 + 1) / 2, .5)
    ov = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    t = np.clip((yy - by0) / max(by1 - by0, 1), 0, 1)
    tri = rect & (np.abs(xx - cx) <= t * (bx1 - bx0 + 1) / 2)
    return {'rect': rect, 'ovale': ov, 'triangle': tri}

def iou(m1, m2):
    return (m1 & m2).sum() / max((m1 | m2).sum(), 1)

def triangle_libre(m, ok, bx0, by0, bx1, by1):
    """Triangle isocèle pointe en haut, sommet et largeur libres : gère les montagnes coupées par le bord
    de l'image ou cachées en partie (maison devant). La boîte peut dépasser l'image."""
    haut = np.nonzero(m[by0:by0 + 3].any(axis=0))[0]
    ax0 = haut.mean() if len(haut) else (bx0 + bx1) / 2
    hh = max(by1 - by0, 1)
    t = np.clip((yy - by0) / hh, 0, 1)
    dans = (yy >= by0) & (yy <= by1)
    cible = m & ok
    meilleur = (0, None)
    for ax in np.arange(ax0 - 4, ax0 + 4.5, 1):
        for h in np.arange(max(2, 0.25 * hh), 2.5 * hh, 1):
            tri = dans & (np.abs(xx - ax) <= t * h)
            sc = iou(cible, tri & ok)
            if sc > meilleur[0]:
                meilleur = (sc, [ax - h, by0, ax + h, by1 + 1])
    return meilleur

# 1) toutes les composantes (couleur unie, d'un seul tenant), triées de la plus grande à la plus petite
comps = []
for ci in range(len(cols)):
    if ci == fond:
        continue
    comp, n = ndimage.label(lab2 == ci)
    for k in range(1, n + 1):
        m = comp == k
        if m.sum() >= a.aire_min * W * W:
            comps.append((ci, ndimage.binary_fill_holes(m)))
comps.sort(key=lambda c: -c[1].sum())

def union_cercles(m, ok, max_cercles=8, but=0.92):
    """Décompose une forme irrégulière (nuage, buisson...) en quelques cercles inscrits, choisis
    pour couvrir le plus de pixels nouveaux à chaque fois. Renvoie les boîtes, ou None si ça couvre mal."""
    global cercles_score
    dt = ndimage.distance_transform_edt(m)
    ys, xs = np.nonzero(dt >= 3)
    if len(ys) == 0:
        return None
    pas = max(1, int(np.sqrt(len(ys) / 400)))
    cand = list(zip(ys[::pas], xs[::pas]))
    couvert = np.zeros_like(m)
    boites = []
    cible = (m & ok).sum()
    for _ in range(max_cercles):
        meilleur, gain = None, 0
        for (cy, cx) in cand:
            r = dt[cy, cx] + 0.5
            y0, y1, x0, x1 = int(max(cy - r, 0)), int(min(cy + r + 1, W)), int(max(cx - r, 0)), int(min(cx + r + 1, W))
            disque = (yy[y0:y1, x0:x1] - cy) ** 2 + (xx[y0:y1, x0:x1] - cx) ** 2 <= r * r
            g = (disque & m[y0:y1, x0:x1] & ~couvert[y0:y1, x0:x1]).sum()
            if g > gain:
                meilleur, gain = (cy, cx, r), g
        if not meilleur or gain < 0.01 * cible:
            break
        cy, cx, r = meilleur
        couvert |= ((yy - cy) ** 2 + (xx - cx) ** 2 <= r * r)
        boites.append([cx - r, cy - r, cx + r, cy + r])
        cercles_score = iou(couvert & ok, m & ok)
        if cercles_score >= but:
            break
    return boites if boites and cercles_score >= 0.86 else None

# 2) chaque forme est comparée aux modèles ; les pixels couverts par une forme dessinée APRÈS elle
#    (plus petite) ne comptent pas, puisqu'ils seront recouverts
cercles_score = 0
formes = []
for i, (ci, m) in enumerate(comps):
    plus_tard = np.zeros_like(m)
    for _, m2 in comps[i + 1:]:
        plus_tard |= m2
    ys, xs = np.nonzero(m)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    if min(bx1 - bx0, by1 - by0) < 3:
        continue  # trait trop fin : liseré entre deux couleurs
    ok = ~plus_tard | m
    scores = {t: iou(m & ok, mm & ok) for t, mm in modeles(bx0, by0, bx1, by1).items()}
    tri_sc, tri_boite = triangle_libre(m, ok, bx0, by0, bx1, by1)
    if tri_sc > scores['triangle']:
        scores['triangle'] = tri_sc
    best = max(scores, key=scores.get)
    # petits carrés : le filtre arrondit les coins, préférer le rectangle s'il est presque aussi bon
    if best == 'ovale' and scores['rect'] >= a.seuil and scores['rect'] >= scores['ovale'] - 0.04:
        best = 'rect'
    if scores[best] < 0.35:
        continue  # liseré d'anticrénelage entre deux couleurs, pas une vraie forme
    f = {'couleur': hexa(cols[ci]), 'aire': int(m.sum()), 'score': round(float(scores[best]), 3)}
    cercles = None
    if scores[best] < a.seuil:
        cercles = union_cercles(m, ok)
    if scores[best] >= a.seuil and best == 'triangle' and tri_sc >= scores['triangle']:
        f.update(type=best, boite=tri_boite, libre=True)
    elif scores[best] >= a.seuil:
        f.update(type=best, boite=[bx0, by0, bx1 + 1, by1 + 1])
    elif cercles:
        f.update(type='ovales', boites=cercles, score=round(cercles_score, 3))
    else:
        bh = max(1, int(round(a.bande / S)))
        runs = []
        for y in range(by0, by1 + 1, bh):
            row = m[y:y + bh].mean(axis=0) >= 0.5
            x = 0
            while x < W:
                if row[x]:
                    s0 = x
                    while x < W and row[x]:
                        x += 1
                    runs.append([s0, y, x, min(y + bh, by1 + 1)])
                else:
                    x += 1
        f.update(type='bandes', bandes=runs)
    formes.append(f)

formes.sort(key=lambda f: -f['aire'])

# Regrouper les couleurs : une forme peut être avancée juste après une forme de même couleur
# si elle ne chevauche aucune des formes qu'elle « saute » (sinon l'ordre de recouvrement changerait).
def boite_de(f):
    if 'boite' in f: return f['boite']
    b = f['bandes'] if 'bandes' in f else f['boites']; return [min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)]
def chevauche(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
i = 0
while i < len(formes):
    j = i + 1
    while j < len(formes):
        if formes[j]['couleur'] == formes[i]['couleur'] and all(not chevauche(boite_de(formes[j]), boite_de(formes[k])) for k in range(i + 1, j)):
            formes.insert(i + 1, formes.pop(j)); i += 1
        j += 1
    i += 1

def vers_canevas(b):
    x0, y0, x1, y1 = b
    X0, Y0, X1, Y1 = [int(round(v * S)) for v in (x0, y0, x1, y1)]
    # Une forme qui touche un bord latéral s'étend jusqu'au bord du canevas (1152 px de large)
    X0 = 0 if x0 <= 1 else X0 + a.decalage
    X1 = 1152 if x1 >= W - 1 else X1 + a.decalage
    return [X0, Y0, X1, Y1]

sortie = {'fond': hexa(cols[fond]), 'formes': []}
for f in formes:
    g = {'type': f['type'], 'couleur': f['couleur'], 'score': f['score']}
    if f['type'] == 'bandes':
        g['bandes'] = [vers_canevas(b) for b in f['bandes']]
    elif f['type'] == 'ovales':
        g['boites'] = [vers_canevas(b) for b in f['boites']]
    elif f.get('libre'):
        g['boite'] = [int(round(f['boite'][0] * S)) + a.decalage, int(round(f['boite'][1] * S)),
                      int(round(f['boite'][2] * S)) + a.decalage, int(round(f['boite'][3] * S))]
        g['boite'][0] = max(g['boite'][0], 0); g['boite'][2] = min(g['boite'][2], 1152)
    else:
        g['boite'] = vers_canevas(f['boite'])
    sortie['formes'].append(g)

with open(a.out, 'w', encoding='utf-8') as f:
    json.dump(sortie, f, indent=1)

if a.apercu:
    im = Image.new('RGB', (1152, 648), sortie['fond'])
    d = ImageDraw.Draw(im)
    for f in sortie['formes']:
        if f['type'] == 'bandes':
            for b in f['bandes']:
                d.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=f['couleur'])
        elif f['type'] == 'ovales':
            for b in f['boites']:
                d.ellipse([b[0], b[1], b[2] - 1, b[3] - 1], fill=f['couleur'])
        else:
            x0, y0, x1, y1 = f['boite']
            if f['type'] == 'rect':
                d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=f['couleur'])
            elif f['type'] == 'ovale':
                d.ellipse([x0, y0, x1 - 1, y1 - 1], fill=f['couleur'])
            else:
                d.polygon([((x0 + x1) / 2, y0), (x1, y1), (x0, y1)], fill=f['couleur'])
    im.save(a.apercu)

nb = len(sortie['formes'])
nbb = sum(len(f.get('bandes', [])) for f in sortie['formes'])
print(f"fond {sortie['fond']} | {nb} formes | " + ', '.join(f"{f['type']}{'(' + str(len(f.get('bandes', f.get('boites', [])))) + ')' if f['type'] in ('bandes', 'ovales') else ''} {f['couleur']} {f['score']}" for f in sortie['formes']))
print(f"tracés à faire : {sum(len(f['bandes']) if f['type'] == 'bandes' else len(f['boites']) if f['type'] == 'ovales' else 1 for f in sortie['formes'])} (dont {nbb} bandes)")
