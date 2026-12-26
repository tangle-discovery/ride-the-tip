# Reads the measured points off NASA TM-81588 (OSTI 6779875): Fig. 7 (PDF page 23), Fig. 9 (24), Fig. 10 (25).
# usage: python -I trace_loads.py 6779875.pdf OUT_DIR     A marker is an enclosed white hole; its bar is the ink joined to it.
import pymupdf, numpy as np, sys, csv
from scipy import ndimage as nd
pymupdf.TOOLS.mupdf_display_errors(False); d = pymupdf.open(sys.argv[1]); s, DPI = 72 / 130, 420
def crop(p, *b):
    pm = d[p].get_pixmap(dpi=DPI, clip=pymupdf.Rect(*[v * s for v in b]), colorspace=pymupdf.csGRAY); return np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.stride)[:, :pm.w] < 128
def axes(ys, yv, xs, xv, label):  # straight-line fit through the printed ticks; the misfit is the drawing's own unevenness
    fy, fx = np.polyfit(ys, yv, 1), np.polyfit(xs, xv, 1); print(f'{label}: ticks off the line by up to {np.abs(np.polyval(fy, ys) - yv).max():.1f} (kN m or kW) and {np.abs(np.polyval(fx, xs) - xv).max():.2f} m/s; one pixel is {abs(fy[0]):.2f} and {fx[0]:.3f}'); return fx, fy
def marks(k, box, least, area=(60, 420)):
    x0, y0, x1, y1 = box; hl, n = nd.label(~k); ink, _ = nd.label(k, np.ones((3, 3))); out = []
    for i, o in enumerate(nd.find_objects(hl)):
        m = hl[o] == i + 1; a = m.sum(); h, w = m.shape; cy, cx = nd.center_of_mass(m); cy += o[0].start; cx += o[1].start
        if not (area[0] < a < area[1] and x0 < cx < x1 and y0 < cy < y1 and .6 < h / w < 1.7): continue
        c = ink[o[0].start - 1 if o[0].start else 0, int(cx)] or ink[max(0, o[0].start - 2), int(cx)]; col = np.where((ink == c)[:, int(cx) - 1:int(cx) + 2].any(1))[0]; col.max() - col.min() > least and out.append((cx, cy, col.min() + 2, col.max() - 2))
    return [q + ('stiff' if i < 27 and i % 2 == 0 else 'firm',) for i, q in enumerate(sorted(out))]  # by eye: square and round alternate up to 13.4 m/s, round beyond (that one point is drawn round in Fig. 9a, square in the other three)
def write(name, head, rows): csv.writer(open(f'{sys.argv[2]}/{name}', 'w'), lineterminator='\n').writerows([head] + rows); print(name, len(rows))
X9, X10, W = [173, 330, 480, 635.5, 781, 939, 1087.5, 1236.5, 1387.5], [184.5, 337.5, 488.5, 642.5, 788, 949, 1098, 1251.5, 1403.5], [2, 4, 6, 8, 10, 12, 14, 16, 18]
P = {'flatwise_steady': (23, (385, 390, 820, 585), X9, {40: 62, 20: 150.5, 0: 249, -20: 336.5, -40: 427, -60: 515.5}, (30, 70, 1400, 600)), 'flatwise_cyclic': (23, (385, 600, 820, 800), X9, {125: 62, 100: 177, 75: 288, 50: 398, 25: 511, 0: 623}, (30, 100, 1400, 560)),
     'edgewise_steady': (24, (390, 400, 835, 528), X10, {20: 56, 0: 122, -20: 190, -40: 257, -60: 327, -80: 393}, (40, 130, 1400, 330)), 'edgewise_cyclic': (24, (390, 555, 835, 690), X10, {150: 67, 125: 156, 100: 241, 75: 327, 50: 410}, (40, 200, 1400, 330))}
for n, (p, b, xs, y, box) in P.items():
    fx, fy = axes(list(y.values()), list(y), xs, W, n)
    write(n + '.csv', ['nacelle_wind_m_s', 'moment_kNm', 'p16_kNm', 'p84_kNm', 'tower'], [[round(float(np.polyval(fx, x)), 2)] + [round(float(np.polyval(fy, v)), 1) for v in (y0, hi, lo)] + [t] for x, y0, lo, hi, t in marks(crop(p, *b), box, 40 if n == 'flatwise_steady' else 0)])  # 40 px: leaves out letters of the legend
# Fig. 7: markers read by eye at 420 dpi (centre of circle; middle of triangle height), up to rated. The figure shows no bars.
fx, fy = axes([42, 130, 218, 307, 397, 490, 575, 665, 757, 848, 940], [200, 180, 160, 140, 120, 100, 80, 60, 40, 20, 0], [182, 330, 484, 630, 785, 932, 1080, 1231, 1380], W, 'power')
pts = [(268, 926, 'stiff'), (311, 911, 'firm'), (330, 859, 'stiff'), (379, 852, 'firm'), (398, 799, 'stiff'), (445, 747, 'firm'), (463, 710, 'stiff'), (510, 661, 'firm'), (528, 619, 'stiff'), (576, 517, 'firm'), (602, 518, 'stiff'), (645, 494, 'firm'), (675, 493, 'stiff')]
write('power.csv', ['nacelle_wind_m_s', 'power_kW', 'tower'], [[round(float(np.polyval(fx, x)), 2), round(float(np.polyval(fy, y)), 1), t] for x, y, t in pts])
