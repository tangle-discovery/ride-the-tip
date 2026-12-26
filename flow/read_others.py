"""Reads two curves by colour out of figure 1 (right) of Boorsma and others 2026, doi 10.1088/1742-6596/3224/4/042046, CC-BY 4.0 (osti.gov 17273318, PDF page 5): normal force on the IEA 15 MW blade
at 7.5 m/s, 5.33 rpm, pitch 0, rigid, no tilt, no cone, over the pressure of wind and spin and the chord. Other groups' CALCULATIONS, not measurements: mean of their blade-resolved solvers, and of blade-element codes.
python -I flow/read_others.py 17273318.pdf -> flow/data/others_7p5.json"""
import sys, json, pathlib, io, numpy as np, pymupdf
from PIL import Image
d = pymupdf.open(sys.argv[1]); x = d.extract_image(d[4].get_images()[1][0]); A = np.array(Image.open(io.BytesIO(x['image'])).convert('RGB')).astype(int); R, G, B = A[..., 0], A[..., 1], A[..., 2]
grey = (abs(R-G) < 6) & (abs(G-B) < 6) & (R > 195) & (R < 225); top, bot, left, right = 65, 1765, 235, 2000
col = grey[top:bot, left:right].mean(0); row = grey[top:bot, left:right].mean(1)
def centres(v, lo): i = np.flatnonzero(v > lo); g = np.split(i, np.flatnonzero(np.diff(i) > 3)+1); return [float(q.mean()) for q in g]
cx, cy = np.array(centres(col, .35))+left, np.array(centres(row, .35))+top; print('grid lines', cx, cy); assert len(cx) == 7 and len(cy) == 3
fx, fy = np.polyfit(cx, np.arange(0, 121, 20), 1), np.polyfit(cy, [1.5, 1., .5], 1); print('grid fit errors', abs(np.polyval(fx, cx)-np.arange(0, 121, 20)).max(), abs(np.polyval(fy, cy)-[1.5, 1, .5]).max())
def curve(mask):
    y, x = np.nonzero(mask[top:bot, left:right]); x, y = x+left, y+top; r, v = np.polyval(fx, x), np.polyval(fy, y); at = np.arange(20, 118, 2.); out = []
    for a in at: m = abs(r-a) < .9; out.append(float(np.median(v[m])) if m.sum() > 5 else None)
    return at.tolist(), out
at, cfd = curve((B > 200) & (R < 60) & (G < 60)); _, bem = curve((R > 200) & (G < 60) & (B < 60))
json.dump(dict(what=__doc__.split('\n')[0], r=at, solvers_mean=[v and round(v, 4) for v in cfd], blade_element_mean=[v and round(v, 4) for v in bem], reading_error=.01), open(pathlib.Path(__file__).resolve().parent/'data/others_7p5.json', 'w')); print([(a, round(c, 3) if c else c, round(b, 3) if b else b) for a, c, b in zip(at, cfd, bem)][::4])
