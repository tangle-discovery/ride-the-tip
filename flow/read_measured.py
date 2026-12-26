"""Reads the MEASURED line of the Phase VI upwind, unyawed, 72 rpm cases out of the vector drawings of NREL/TP-500-29494
(Simms, Schreck, Hand, Fingersh 2001; osti.gov 783409). Nothing is read by eye: the measured line is the one drawn 1.32 pt thick, its corners are the points.
Each figure shows the same line in four panels; the spread between panels is the reading error.
Use: python -I flow/read_measured.py 783409.pdf  ->  flow/data/phase6_measured.json"""
import sys, json, pathlib, numpy as np, pymupdf
FIG = {27: ('torque', 'N m', 8), 28: ('root_flap_moment', 'N m', 9), 29: ('cn_0.95', '-', 10), 30: ('ct_0.95', '-', 11), 33: ('cn_0.30', '-', 14), 34: ('ct_0.30', '-', 15), 37: ('cn_0.63', '-', 18), 38: ('ct_0.63', '-', 19)}
doc = pymupdf.open(sys.argv[1]); out = {}
for p, (name, unit, fig) in FIG.items():
    pg = doc[p-1]; W = []
    for x0, y0, x1, y1, t, *_ in pg.get_text('words'):
        try: W.append(((x0+x1)/2, (y0+y1)/2, y0, float(t.replace(',', '').replace('−', '-'))))
        except ValueError: pass
    panels = []
    for d in pg.get_drawings():
        if d['type'] == 'f' or (d.get('width') or 0) < 1.2 or len(d['items']) != 5: continue
        P = np.array([d['items'][0][1]]+[i[2] for i in d['items']], float)      # the page is turned: value along -x, wind along -y
        # wind labels: the nearest row of five numbers 5..25 below; value labels: the column just beyond the wind-5 end
        lab = {}
        for v in (5, 10, 15, 20, 25):
            c = [w for w in W if w[3] == v and -20 < w[1]-(P[:, 1].max()+0) < 60 or w[3] == v and P[:, 1].min()-20 < w[1] < P[:, 1].max()+60]; lab[v] = c
        best = None
        for a in lab[25]:
            row = [min(lab[v], key=lambda w: abs(w[0]-a[0])) for v in (5, 10, 15, 20, 25)]
            if max(abs(r[0]-a[0]) for r in row) < 1.5 and np.all(np.diff([r[1] for r in row]) < 0):
                if a[0] > P[:, 0].max()-25 and (best is None or a[0] < best[0][0]): best = row       # a few points lie below zero
        fx = np.polyfit([r[1] for r in best], [5, 10, 15, 20, 25], 1)
        y5 = best[0][1]; col = sorted(w for w in W if 0 < w[2]-y5 < 14); edge = min(w[2] for w in col); col = [w for w in col if w[2]-edge < 1.5]      # the value labels stand left of the axis and start at one line
        runs = [[col[0]]]
        for w in col[1:]: runs[-1].append(w) if w[3] < runs[-1][-1][3] else runs.append([w])          # downwards the values fall; where they jump up the next panel begins
        col = min((r for r in runs if len(r) > 3), key=lambda r: abs(np.mean([r[0][0], r[-1][0]])-P[:, 0].mean()))
        fy = np.polyfit([w[0] for w in col], [w[3] for w in col], 1); res = np.abs(np.polyval(fy, [w[0] for w in col])-[w[3] for w in col]).max()
        panels.append((np.polyval(fx, P[:, 1]), np.polyval(fy, P[:, 0]), res))
    U = np.mean([q[0] for q in panels], 0); V = np.array([q[1] for q in panels]); m = V.mean(0)
    out[name] = dict(unit=unit, figure=fig, pdf_page=p, wind=[7, 10, 13, 15, 20, 25], value=[float(f'{v:.4g}') for v in m], spread_between_panels=[float(f'{v:.2g}') for v in np.ptp(V, 0)], label_fit_residual=float(f'{max(q[2] for q in panels):.2g}'))
    print(name, 'panels', len(panels), np.round(U, 2), np.round(m, 4), 'spread', np.round(np.ptp(V, 0), 4), 'fit', max(q[2] for q in panels))
q = np.r_[out['torque']['value'][0], out['torque']['value'][3]]
out['_check'] = dict(what='torque at 7 and 15 m/s against the benchmark repository (data/measured/phase6/measured.csv)', here=q.tolist(), there=[800.74, 1163.84])
out['_source'] = 'NREL/TP-500-29494, osti.gov 783409, vector figures; coefficients are integrated from the pressure taps, normalised with the measured local dynamic pressure. Mean values only: the figures carry no bars.'
json.dump(out, open(pathlib.Path(__file__).resolve().parent/'data/phase6_measured.json', 'w'), indent=1)
