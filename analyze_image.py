"""
analyze_image.py: turns a flat image (flat colors, icon style) into a list of shapes to draw in Paint.

  python -I analyze_image.py reference.png spec.json [--preview preview.png] [--size 648] [--offset 252]

Output (spec.json), in Paint canvas pixels (a square of `size` px, shifted `offset` px to the right):
  {"background": "#RRGGBB", "shapes": [{"type": "rect|oval|triangle", "color": "#..", "box": [x0,y0,x1,y1]}, ...]}
Irregular shapes (cloud, bush) become a few circles: {"type": "ovals", "boxes": [...]}.
Shapes that no model (rectangle, oval, triangle) fits well are cut into bands of rectangles:
{"type": "bands", "bands": [...]}.
"""
import argparse, json
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
from scipy import ndimage

p = argparse.ArgumentParser()
p.add_argument('src'); p.add_argument('out')
p.add_argument('--preview', help='also render the shapes to this PNG, to check them before drawing')
p.add_argument('--size', type=int, default=648, help='side of the drawing square on the Paint canvas, in px')
p.add_argument('--offset', type=int, default=252, help='left edge of that square on the 1152 px wide canvas')
p.add_argument('--inset', type=float, default=0.03, help='margin cropped on each edge (rounded corners)')
p.add_argument('--colors', type=int, default=40, help='number of colors after quantization')
p.add_argument('--min-area', type=float, default=0.0012, help='minimum area of a shape, as a fraction of the image')
p.add_argument('--band', type=int, default=6, help='height of the fallback bands, in canvas px')
p.add_argument('--median', type=int, default=3, help='median filter size (5 rounds off small squares)')
p.add_argument('--threshold', type=float, default=0.84, help='minimum match (IoU) to use a shape model')
a = p.parse_args()

W = 216  # working resolution
img = Image.open(a.src).convert('RGB')
w, h = img.size
r = a.inset
img = img.crop((int(w * r), int(h * r), int(w * (1 - r)), int(h * (1 - r))))
img = img.resize((W, W), Image.LANCZOS).filter(ImageFilter.MedianFilter(a.median))
arr = np.asarray(img).astype(int)

# Hide Gemini's "Edit / ..." button in the top right corner (replace it with the dominant nearby color)
y0, y1, x0, x1 = 0, int(0.075 * W), int(0.74 * W), W
band = arr[y0:y1, int(0.6 * W):x0].reshape(-1, 3)
vals, cnt = np.unique(band, axis=0, return_counts=True)
arr[y0:y1, x0:x1] = vals[cnt.argmax()]

q = Image.fromarray(arr.astype(np.uint8)).quantize(colors=a.colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
lab = np.asarray(q)
pal = np.array(q.getpalette()[:a.colors * 3]).reshape(-1, 3)

# Merge very close colors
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

# 2nd pass: merge the groups whose median colors are almost identical
# (otherwise slightly textured grass gives two greens and dozens of useless bands)
merged = True
while merged:
    merged = False
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            if np.linalg.norm(cols[i] - cols[j]) < 20:
                lab2[lab2 == j] = i
                lab2[lab2 > j] -= 1
                cols[i] = np.median(arr[lab2 == i], axis=0)
                cols = np.delete(cols, j, axis=0)
                merged = True
                break
        if merged:
            break

def to_hex(c):
    return '#%02X%02X%02X' % tuple(int(round(v)) for v in c)

counts = np.bincount(lab2.ravel(), minlength=len(cols))
bg = int(counts.argmax())
S = a.size / W  # working -> canvas scale

yy, xx = np.mgrid[0:W, 0:W]
def models(bx0, by0, bx1, by1):
    rect = (xx >= bx0) & (xx <= bx1) & (yy >= by0) & (yy <= by1)
    cx, cy, rx, ry = (bx0 + bx1) / 2, (by0 + by1) / 2, max((bx1 - bx0 + 1) / 2, .5), max((by1 - by0 + 1) / 2, .5)
    ov = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    t = np.clip((yy - by0) / max(by1 - by0, 1), 0, 1)
    tri = rect & (np.abs(xx - cx) <= t * (bx1 - bx0 + 1) / 2)
    return {'rect': rect, 'oval': ov, 'triangle': tri}

def iou(m1, m2):
    return (m1 & m2).sum() / max((m1 | m2).sum(), 1)

def free_triangle(m, ok, bx0, by0, bx1, by1):
    """Isosceles triangle pointing up, with a free apex and width: handles mountains cut by the edge
    of the image or partly hidden (a house in front). The box may go past the image."""
    top = np.nonzero(m[by0:by0 + 3].any(axis=0))[0]
    ax0 = top.mean() if len(top) else (bx0 + bx1) / 2
    hh = max(by1 - by0, 1)
    t = np.clip((yy - by0) / hh, 0, 1)
    inside = (yy >= by0) & (yy <= by1)
    target = m & ok
    best = (0, None)
    for ax in np.arange(ax0 - 4, ax0 + 4.5, 1):
        for h in np.arange(max(2, 0.25 * hh), 2.5 * hh, 1):
            tri = inside & (np.abs(xx - ax) <= t * h)
            sc = iou(target, tri & ok)
            if sc > best[0]:
                best = (sc, [ax - h, by0, ax + h, by1 + 1])
    return best

# 1) every component (one flat color, in one piece), sorted from largest to smallest
comps = []
for ci in range(len(cols)):
    if ci == bg:
        continue
    comp, n = ndimage.label(lab2 == ci)
    for k in range(1, n + 1):
        m = comp == k
        if m.sum() >= a.min_area * W * W:
            comps.append((ci, ndimage.binary_fill_holes(m)))
comps.sort(key=lambda c: -c[1].sum())

def circle_union(m, ok, max_circles=8, goal=0.92):
    """Breaks an irregular shape (cloud, bush...) into a few inscribed circles, each chosen to
    cover the most new pixels. Returns their boxes, or None if they cover it badly."""
    global circles_score
    dt = ndimage.distance_transform_edt(m)
    ys, xs = np.nonzero(dt >= 3)
    if len(ys) == 0:
        return None
    step = max(1, int(np.sqrt(len(ys) / 400)))
    cand = list(zip(ys[::step], xs[::step]))
    covered = np.zeros_like(m)
    boxes = []
    target = (m & ok).sum()
    for _ in range(max_circles):
        best, gain = None, 0
        for (cy, cx) in cand:
            r = dt[cy, cx] + 0.5
            y0, y1, x0, x1 = int(max(cy - r, 0)), int(min(cy + r + 1, W)), int(max(cx - r, 0)), int(min(cx + r + 1, W))
            disk = (yy[y0:y1, x0:x1] - cy) ** 2 + (xx[y0:y1, x0:x1] - cx) ** 2 <= r * r
            g = (disk & m[y0:y1, x0:x1] & ~covered[y0:y1, x0:x1]).sum()
            if g > gain:
                best, gain = (cy, cx, r), g
        if not best or gain < 0.01 * target:
            break
        cy, cx, r = best
        covered |= ((yy - cy) ** 2 + (xx - cx) ** 2 <= r * r)
        boxes.append([cx - r, cy - r, cx + r, cy + r])
        circles_score = iou(covered & ok, m & ok)
        if circles_score >= goal:
            break
    return boxes if boxes and circles_score >= 0.86 else None

# 2) each shape is compared with the models; pixels covered by a shape drawn AFTER it
#    (a smaller one) don't count, since they will be painted over
circles_score = 0
shapes = []
for i, (ci, m) in enumerate(comps):
    later = np.zeros_like(m)
    for _, m2 in comps[i + 1:]:
        later |= m2
    ys, xs = np.nonzero(m)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    if min(bx1 - bx0, by1 - by0) < 3:
        continue  # too thin: an edge between two colors
    ok = ~later | m
    scores = {t: iou(m & ok, mm & ok) for t, mm in models(bx0, by0, bx1, by1).items()}
    tri_score, tri_box = free_triangle(m, ok, bx0, by0, bx1, by1)
    if tri_score > scores['triangle']:
        scores['triangle'] = tri_score
    best = max(scores, key=scores.get)
    # small squares: the filter rounds their corners, prefer the rectangle if it is almost as good
    if best == 'oval' and scores['rect'] >= a.threshold and scores['rect'] >= scores['oval'] - 0.04:
        best = 'rect'
    if scores[best] < 0.35:
        continue  # anti-aliasing edge between two colors, not a real shape
    f = {'color': to_hex(cols[ci]), 'area': int(m.sum()), 'score': round(float(scores[best]), 3)}
    circles = None
    if scores[best] < a.threshold:
        circles = circle_union(m, ok)
    if scores[best] >= a.threshold and best == 'triangle' and tri_score >= scores['triangle']:
        f.update(type=best, box=tri_box, free=True)
    elif scores[best] >= a.threshold:
        f.update(type=best, box=[bx0, by0, bx1 + 1, by1 + 1])
    elif circles:
        f.update(type='ovals', boxes=circles, score=round(circles_score, 3))
    else:
        bh = max(1, int(round(a.band / S)))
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
        f.update(type='bands', bands=runs)
    shapes.append(f)

shapes.sort(key=lambda f: -f['area'])

# Group colors: a shape can be moved up right after a shape of the same color
# if it overlaps none of the shapes it "jumps" over (otherwise the stacking order would change).
def bbox(f):
    if 'box' in f: return f['box']
    b = f['bands'] if 'bands' in f else f['boxes']; return [min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b)]
def overlaps(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]
i = 0
while i < len(shapes):
    j = i + 1
    while j < len(shapes):
        if shapes[j]['color'] == shapes[i]['color'] and all(not overlaps(bbox(shapes[j]), bbox(shapes[k])) for k in range(i + 1, j)):
            shapes.insert(i + 1, shapes.pop(j)); i += 1
        j += 1
    i += 1

def to_canvas(b):
    x0, y0, x1, y1 = b
    X0, Y0, X1, Y1 = [int(round(v * S)) for v in (x0, y0, x1, y1)]
    # A shape that touches a side edge extends to the edge of the canvas (1152 px wide)
    X0 = 0 if x0 <= 1 else X0 + a.offset
    X1 = 1152 if x1 >= W - 1 else X1 + a.offset
    return [X0, Y0, X1, Y1]

spec = {'background': to_hex(cols[bg]), 'shapes': []}
for f in shapes:
    g = {'type': f['type'], 'color': f['color'], 'score': f['score']}
    if f['type'] == 'bands':
        g['bands'] = [to_canvas(b) for b in f['bands']]
    elif f['type'] == 'ovals':
        g['boxes'] = [to_canvas(b) for b in f['boxes']]
    elif f.get('free'):
        g['box'] = [int(round(f['box'][0] * S)) + a.offset, int(round(f['box'][1] * S)),
                    int(round(f['box'][2] * S)) + a.offset, int(round(f['box'][3] * S))]
        g['box'][0] = max(g['box'][0], 0); g['box'][2] = min(g['box'][2], 1152)
    else:
        g['box'] = to_canvas(f['box'])
    spec['shapes'].append(g)

with open(a.out, 'w', encoding='utf-8') as f:
    json.dump(spec, f, indent=1)

if a.preview:
    im = Image.new('RGB', (1152, 648), spec['background'])
    d = ImageDraw.Draw(im)
    for f in spec['shapes']:
        if f['type'] == 'bands':
            for b in f['bands']:
                d.rectangle([b[0], b[1], b[2] - 1, b[3] - 1], fill=f['color'])
        elif f['type'] == 'ovals':
            for b in f['boxes']:
                d.ellipse([b[0], b[1], b[2] - 1, b[3] - 1], fill=f['color'])
        else:
            x0, y0, x1, y1 = f['box']
            if f['type'] == 'rect':
                d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=f['color'])
            elif f['type'] == 'oval':
                d.ellipse([x0, y0, x1 - 1, y1 - 1], fill=f['color'])
            else:
                d.polygon([((x0 + x1) / 2, y0), (x1, y1), (x0, y1)], fill=f['color'])
    im.save(a.preview)

nb = len(spec['shapes'])
nbands = sum(len(f.get('bands', [])) for f in spec['shapes'])
print(f"background {spec['background']} | {nb} shapes | " + ', '.join(f"{f['type']}{'(' + str(len(f.get('bands', f.get('boxes', [])))) + ')' if f['type'] in ('bands', 'ovals') else ''} {f['color']} {f['score']}" for f in spec['shapes']))
print(f"strokes to draw: {sum(len(f['bands']) if f['type'] == 'bands' else len(f['boxes']) if f['type'] == 'ovals' else 1 for f in spec['shapes'])} (including {nbands} bands)")
