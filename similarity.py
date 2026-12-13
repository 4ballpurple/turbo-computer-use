"""
similarity.py: how close a Paint drawing is to its reference image, in %.

  python -I similarity.py drawing.png reference.png [--offset 252] [--size 648] [--top 0]

The square of the Paint canvas (x = offset .. offset+size, y = top .. top+size) is compared with the
reference, both cropped by the same margin (3%) to ignore rounded corners. Two measures, on 128x128 px:
  - match: % of pixels whose color is close (RGB distance under 50), the main measure;
  - color: 100 x (1 - mean difference / 255).
"""
import argparse, json
import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument('drawing'); p.add_argument('ref')
p.add_argument('--offset', type=int, default=252, help='left edge of the drawing square on the canvas, in px')
p.add_argument('--size', type=int, default=648, help='side of the drawing square, in px')
p.add_argument('--inset', type=float, default=0.03, help='margin cropped on each edge (rounded corners)')
p.add_argument('--top', type=int, default=0, help='top edge of the canvas in the drawing image, in px')
a = p.parse_args()

N = 128
def prep(im, box):
    return np.asarray(im.convert('RGB').crop(box).resize((N, N), Image.LANCZOS)).astype(float)

d = Image.open(a.drawing); r = Image.open(a.ref)
c, o, t = a.size, a.offset, a.inset
y = a.top
A = prep(d, (o + int(c * t), y + int(c * t), o + int(c * (1 - t)), y + int(c * (1 - t))))
w, h = r.size
B = prep(r, (int(w * t), int(h * t), int(w * (1 - t)), int(h * (1 - t))))
dist = np.linalg.norm(A - B, axis=2)
match = 100 * (dist < 50).mean()
color = 100 * (1 - np.abs(A - B).mean() / 255)
print(json.dumps({'match': round(match, 1), 'color': round(color, 1)}))
