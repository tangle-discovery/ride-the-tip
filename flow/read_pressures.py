"""Reads the MEASURED surface pressures of the Phase VI blade (open black circles) out of figures 8 and 9 of report ECP-Q2-FY19 (osti.gov 1762093, PDF pages 26 and 27): 7 and 10 m/s, five stations.
The page is a scan: axes from the printed grid (an affine fit, so a tilted page is allowed), circles by matching a ring. Pressure coefficients are over the stagnation pressure of the section, as in the experiment.
python -I flow/read_pressures.py 1762093.pdf [picture_prefix] -> flow/data/phase6_pressures.json"""
import sys, json, pathlib, io, numpy as np, pymupdf
from PIL import Image, ImageDraw
from scipy import ndimage as nd, signal
F = 300/170   # panel frames below were read off a 170-dot rendering: left, right, top, bottom; then the labelled grid lines from top to bottom
P = {7: (25, {'0.30': (257, 705, 248, 582, [-2.5, -2, -1.5, -1, -.5, 0, .5, 1]), '0.47': (784, 1243, 239, 581, [-3, -2, -1, 0, 1]), '0.63': (257, 705, 686, 1020, [-2.5, -2, -1.5, -1, -.5, 0, .5, 1]),
             '0.80': (794, 1243, 686, 1020, [-2, -1.5, -1, -.5, 0, .5, 1]), '0.95': (526, 974, 1122, 1456, [-1, -.5, 0, .5, 1])}),
    10: (26, {'0.30': (244, 703, 235, 577, [-8, -6, -4, -2, 0]), '0.47': (783, 1241, 234, 576, [-8, -6, -4, -2, 0]), '0.63': (246, 705, 682, 1024, [-6, -5, -4, -3, -2, -1, 0, 1]),
              '0.80': (784, 1243, 680, 1022, [-5, -4, -3, -2, -1, 0, 1]), '0.95': (527, 975, 1127, 1461, [-3, -2.5, -2, -1.5, -1, -.5, 0, .5, 1])})}
def peaks(v, n, edge):   # the n strongest thin lines of a darkness profile, away from the frame
    v = v-nd.median_filter(v, 25); v[:edge] = v[-edge:] = 0; out = []
    while len(out) < n:
        i = int(v.argmax()); w = slice(max(i-2, 0), i+3); out.append(float((np.arange(len(v))[w]*np.clip(v[w], 0, None)).sum()/np.clip(v[w], 0, None).sum())); v[max(i-12, 0):i+13] = 0
    return np.sort(out)
d = pymupdf.open(sys.argv[1]); out = {}
yy, xx = np.mgrid[-11:12, -11:12]
for U, (page, panels) in P.items():
    im = Image.open(io.BytesIO(d.extract_image(d[page].get_images()[0][0])['image'])).convert('RGB'); A = np.array(im).astype(float); dark = 255-A.max(2); D = ImageDraw.Draw(im); out[str(U)] = {}
    for s, (l, r, t, b, lab) in panels.items():
        l, r, t, b = (int(round(q*F)) for q in (l, r, t, b)); G = np.clip(dark[t:b, l:r], 0, 110); h, w = G.shape; X, Y = [], []
        for a, c in ((.0, .5), (.5, 1.)):          # each half apart, for the tilt of the scan
            m = slice(int(a*w), int(c*w)); n = slice(int(a*h), int(c*h)); Y.append(peaks(np.median(G[:, m], 1), len(lab), 7)); X.append(peaks(np.median(G[n], 0), 6, 7))
        px, py, u, v = [], [], [], []
        for q, (hx, hy) in enumerate(((.25*w, .25*h), (.75*w, .75*h))):
            px += list(X[q])+[None]*0; py += [hy]*6; u += list(np.arange(6)*.2)
        ax = np.linalg.lstsq(np.c_[px, py, np.ones(12)], u, rcond=None)[0]; ex = abs(np.c_[px, py, np.ones(12)]@ax-u).max(); ok = abs(Y[1]-Y[0]) < 14; M = np.r_[np.c_[np.full(len(lab), .25*w), Y[0], np.ones(len(lab))], np.c_[np.full(ok.sum(), .75*w), Y[1][ok], np.ones(ok.sum())]]; val = np.r_[lab, np.array(lab)[ok]]; ay = np.linalg.lstsq(M, val, rcond=None)[0]; ey = abs(M@ay-val).max()   # the legend hides a line in the right half
        assert ex < .006 and ey < .012*(lab[-1]-lab[0]), (U, s, ex, ey, X, Y)
        H = (dark[t:b, l:r] > 150).astype(float); best = None
        for R in (6.5, 7., 7.5, 8.):
            q = np.hypot(xx, yy); T = np.exp(-((q-R)/1.2)**2); K = T/T.sum()-(q < R-2.6)/(q < R-2.6).sum()*.5; C = signal.fftconvolve(H, K[::-1, ::-1], 'same')
            if best is None or np.sort(C.ravel())[-300:].mean() > best[0]: best = (np.sort(C.ravel())[-300:].mean(), R, C)
        _, R, C = best; C[:int(48*F*1.0), int(.70*w):] = 0; pts = []
        while C.max() > .50 and len(pts) < 40:
            j, i = np.unravel_index(C.argmax(), C.shape); n = C[j-2:j+3, i-2:i+3].clip(0) if 2 <= j < h-2 and 2 <= i < w-2 else None
            if n is not None: gy, gx = np.mgrid[-2:3, -2:3]; pts.append((i+(gx*n**4).sum()/(n**4).sum(), j+(gy*n**4).sum()/(n**4).sum(), float(C[j, i])))
            yj, xi = np.ogrid[:h, :w]; C[np.hypot(yj-j, xi-i) < 4] = 0
        xy = sorted((float(ax@[i, j, 1]), float(ay@[i, j, 1]), c) for i, j, c in pts); out[str(U)][s] = dict(xc=[round(p[0], 3) for p in xy], cp=[round(p[1], 3) for p in xy]); print(U, s, 'ring', R, 'grid fit', round(ex, 4), round(ey, 4), len(xy), [(round(p[0], 3), round(p[1], 2), round(p[2], 2)) for p in xy])
        for i, j, c in pts: D.ellipse((l+i-13, t+j-13, l+i+13, t+j+13), outline=(230, 0, 0), width=2)
    if len(sys.argv) > 2: im.crop((300, 380, 2250, 2650)).save(f'{sys.argv[2]}{U}.png')
json.dump(dict(what=__doc__.split('\n')[0], reading_error=dict(xc=.004, cp='about 1 % of the axis: .04 at 7 m/s, .1 at 10 m/s'), pressures=out), open(pathlib.Path(__file__).resolve().parent/'data/phase6_pressures.json', 'w'))
