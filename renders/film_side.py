"""Works beside Blender while a film is drawn: makes the water of the coming frames and develops the finished ones.
    python renders/film_side.py FOLDER NAME LAST        started by renders/film.py; FOLDER/plan.json says which frames, FOLDER/sea/N.npz are waters, FOLDER/light/N.npy finished light, FOLDER/N.png pictures"""
import json, os, pathlib, sys, time
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import common, lens
D = pathlib.Path(sys.argv[1]); P = json.loads(pathlib.Path(sys.argv[2]).read_text()); S = None
def sea(i):
    global S
    f = D/'sea'/f'{i}.npz'
    if f.exists(): return
    if S is None: S = common.film_sea(*P['sea'], P['U']); S.move(0.); g = np.random.default_rng(1); x, y = g.uniform(0, 900, (2, 400000)); S.lim = float(np.quantile(S.at(x, y, np.full(len(x), .45))[1], P['caps']))      # the same share of white in every frame
    S.move(P['time'][str(i)]); C = P['cam'][str(i)]; q = common.sea_points(S, np.array(C['matrix']), C['lens'], C['sensor'], C['shift'], P['res'], step=P['step'], graze=C.get('graze', .35), far=C.get('far'), rows=1.6); V = q['V'].astype(float); near = np.hypot(V[:, 0]-C['matrix'][0][3], V[:, 1]-C['matrix'][1][3]) < 900; q['fold'][:] = .7; q['fold'][near] = .66-.28*common.froth(S, P['time'][str(i)], V[near, 0], V[near, 1], S.lim); t = D/'sea'/f'{i}.part.npz'; np.savez(t, **{k: v for k, v in q.items() if v is not None and k != 'foot'}); os.replace(t, f)
def finish(i):
    from PIL import Image, ImageDraw, ImageFont
    f = D/'light'/f'{i}.npy'; x = lens.develop(np.load(f), seed=i, **P.get('lens', {})); no = lens.dim(x, P.get('least', .15))
    if no: sys.exit(f'REFUSED frame {i}: {no}')
    im = Image.fromarray(np.uint8(np.clip(x*255+.5, 0, 255))); W, H = im.size; text = P['text'].get(str(i))
    if text:                                             # one line to be read on a phone, the figures under it, a note above
        d = ImageDraw.Draw(im, 'RGBA'); F = lambda s: ImageFont.truetype(P['font'], s) if P.get('font') else ImageFont.load_default(s); m = H//22
        def put(x, y, l, s, a=255):
            while s > 9 and d.textlength(l, font=F(s)) > W-m-x: s -= 1      # a long line gets smaller letters, it is never cut
            d.text((x, y), l, font=F(s), fill=(255, 255, 255, a), stroke_width=max(1, s//14), stroke_fill=(10, 20, 30, a//2))
        y = H-m-(H//19 if len(text) < 2 else H//19+int(H/36*1.45)*(len(text)-1)); put(m, y, text[0], H//19); y += int(H/19*1.25)
        for l in text[1:]: put(m, y, l, H//34); y += int(H/36*1.45)
        y = m*.7
        for l in (P.get('note') or {}).get(str(i), ()): put(m, y, l, H//36, 240); y += int(H/36*1.4)
        T = P.get('trace')
        if T:
            x0, x1, y0, y1 = m, m+W*.24, H*.36, H*.56; X = np.array(T['x']); Y = np.array(T['y']); t = P['now'][str(i)]; lo, hi = min(0., Y.min()), Y.max()*1.08; px = lambda v: x0+(v-X[0])/(X[-1]-X[0])*(x1-x0); py = lambda v: y1-(v-lo)/(hi-lo)*(y1-y0); w = max(2, H//360); v = float(np.interp(t, X, Y))
            d.line([(x0, y1), (x1, y1)], fill=(255, 255, 255, 120), width=1); d.line([(px(a), py(b)) for a, b in zip(X, Y)], fill=(255, 255, 255, 80), width=w); k = X <= t; d.line([*[(px(a), py(b)) for a, b in zip(X[k], Y[k])], (px(t), py(v))], fill=(255, 255, 255, 255), width=w+1); r = H//130; d.ellipse([px(t)-r, py(v)-r, px(t)+r, py(v)+r], fill=(255, 190, 40, 255))
            if T.get('mark') and t >= T['mark']: q = px(T['mark']); d.line([(q, y0), (q, y1)], fill=(255, 90, 60, 255), width=w)
            put(x0, y0-H/34*2.9, T['label'], H//38); put(x0, y0-H/34*1.5, f"{v:.{0 if hi > 50 else 1}f} {T['unit']}", H//30)
    im.save(D/f'{i:05d}.part.png', compress_level=2); os.replace(D/f'{i:05d}.part.png', D/f'{i:05d}.png'); f.unlink()
if __name__ == '__main__':
    todo = P['frames']; parent = os.getppid(); n = max(2, int(os.environ.get('FARM_CPUS', 8))-2); waiting = set()
    with ProcessPoolExecutor(n) as ex:
        F = {}; k = 0; done = {}; mine = set(todo)
        while os.getppid() == parent:
            drawn = {int(p.stem) for p in D.glob('[0-9]*.png') if p.stem.isdigit()}; ahead = [i for i in todo if i not in drawn][:3*n]
            if P.get('sea'):
                for i in ahead:
                    if i not in F: F[i] = ex.submit(sea, i)
            for p in (D/'light').glob('[0-9]*.npy'):
                if p.stem.isdigit() and int(p.stem) in mine and int(p.stem) not in done: done[int(p.stem)] = ex.submit(finish, int(p.stem))
            for i, r in list(F.items())+list(done.items()):
                if r.done() and r.exception(): print('side:', i, repr(r.exception())[:200], flush=True); (F if i in F and F[i] is r else done).pop(i); k += 1
            if k > 20 or all(i in drawn for i in todo): break
            time.sleep(.25)
