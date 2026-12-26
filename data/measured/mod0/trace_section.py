# Traces the NACA 23024 half-rough lift and drag curves (NASA CP-2185, OSTI 6296674, PDF pages 23 and 24, Figs 5 and 6).
# usage: python -I trace_section.py 6296674.pdf out.json      axis pixels were read off the tick marks at 400 dpi
import pymupdf, numpy as np, sys, json
pymupdf.TOOLS.mupdf_display_errors(False); d = pymupdf.open(sys.argv[1])
def img(p, x0, y0, x1, y1):
    r = d[p].rect; pm = d[p].get_pixmap(dpi=400, clip=pymupdf.Rect(x0 * r.width, y0 * r.height, x1 * r.width, y1 * r.height), colorspace=pymupdf.csGRAY)
    return np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.stride)[:, :pm.w]
def follow(a, x0, x1, y, reach=9):  # darkest-weighted centre of the line, column by column, staying near the last one
    out, dy, miss = [], 0.0, 0
    for x in range(x0, x1):
        c = y + dy; lo = max(0, int(round(c)) - reach - miss); col = 255.0 - a[lo:int(round(c)) + reach + miss + 1, x]; col[col < 70] = 0
        if col.sum() == 0: miss = min(miss + 1, 6); y = c; continue
        k = int(np.argmax(col)); s = slice(max(0, k - 3), k + 4); n = lo + (np.arange(len(col))[s] * col[s]).sum() / col[s].sum(); dy = 0.8 * dy + 0.2 * (n - y) / (1 + miss); y, miss = n, 0; out.append((x, y))
    return np.array(out)
L, G = img(22, .25, .6, .8, .9), img(23, .22, .13, .8, .45)
xl = lambda x: (x - 478) / 19.97; yl = lambda y: (771 - y) / 488.3                                    # 0,15,30,45 deg at 478,778.5,1079,1376; 0,.4,.8,1.2 at 771,576,380,185
la, lb = follow(L, 300, 786, 1053), follow(L, 797, 1560, 451)
def drag(q):  # the frame leans: bottom edge falls from y=992 at x=207 to 980 at x=1697, left edge from x=207 at the bottom to 194 at the top
    x, y = q[:, 0], q[:, 1]; X = x + 0.0133 * (986 - y); return np.c_[(X - 424) / 22.06, (964 - 0.0081 * (x - 207) - y) / 815]   # 0,18,36,54 deg at 424,818,1219,1615; 0,.4,.8 at 964,635,312
dr = drag(follow(G, 212, 1400, 872, 14))
lift = np.r_[np.c_[xl(la[:, 0]), yl(la[:, 1])], np.c_[xl(lb[:, 0]), yl(lb[:, 1])]]
grid = np.r_[np.arange(-9, 15.6, .5), np.arange(16, 54.1, 1)]; o = [[float(g), round(float(np.interp(g, lift[:, 0], lift[:, 1])), 4), round(float(np.interp(g, dr[:, 0], dr[:, 1])), 4)] for g in grid]
json.dump(o, open(sys.argv[2], 'w')); flat = dr[(dr[:, 0] > -4) & (dr[:, 0] < 8)]; s = lift[(lift[:, 0] > -3) & (lift[:, 0] < 5)]
print('flat drag', flat[:, 1].mean().round(4), '+-', flat[:, 1].std().round(4), ' lift slope per deg', np.polyfit(s[:, 0], s[:, 1], 1).round(4), ' peak', lift[lift[:, 0] < 15.4][:, 1].max().round(3), 'last', lift[-1].round(3), dr[-1].round(3))
for q in o[::4]: print(q)
