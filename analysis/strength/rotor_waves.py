"""Rim of the generator rotor and frame of the stator going out of round together: the same pull works on both, and what counts is the sum of their give along the coils. Two and three waves round the machine; along the coils three patterns (even, tilted, bulged), which stand for any smooth shape.
python rotor_waves.py rotor NAME '{"t":.07,"out":[.45,.06]}'     give of the rotor's drum, shells as analysis/generator/stiff_drum.py, changes against its NEW; writes work/fe/rotor_NAME.json; on the farm
python rotor_waves.py both FRAME.json ROTOR.json ...              share: pull over stiffness, 1 means the magnets pull the two together. Pull 1.216e7 N/m3 as in rotor_centre.py. 
python rotor_waves.py keep         writes results_rotor_waves.json from waves_give.json (the stored give of frames and rims, so that anybody can repeat it): the machine as drawn and the shape agreed on 24 December, that one with the front ring added by ring theory
Shares are of the smallest load that lets go, straight lines. Nothing was built."""
import sys, json, pathlib; H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent/'generator'), str(H.parent)]; W_, *A = sys.argv[1:]; sys.argv = sys.argv[:1]
import numpy as np; KA = 12159800.; SH = (lambda q: 1+0*q, lambda q: q, lambda q: (3*q*q-1)/2)
def rotor(nm, k):
    import stiff_drum as D; from common import ccx; k = dict(D.NEW, **k); d = D.Drum(tag='w_'+nm, **k); a0, a1 = D.ACT; out = dict(args=k, steel_t=d.mass()); fix = sorted({v for q, v in d.id.items() if abs(q[0]-d.rc) < 1e-4 and abs(q[1]) < 1e-4})
    o = ['*NODE, NSET=ALL']+[f'{i+1}, {p[0]:.8f}, {p[1]:.8f}, {p[2]:.6f}' for i, p in enumerate(d.X)]; e = 0
    for s in d.sec: o.append(f'*ELEMENT, TYPE=S8R, ELSET={s}'); o += [f'{(e := e+1)}, '+', '.join(map(str, c)) for m, c, _, _ in d.el if m == s]
    o += ['*MATERIAL, NAME=ST', '*ELASTIC', f'{D.E}, .3']+[q for s, t in d.sec.items() for q in (f'*SHELL SECTION, ELSET={s}, MATERIAL=ST', f'{t}')]+['*NSET, NSET=HUB', ccx.lines(fix), '*BOUNDARY', 'HUB, 1, 6', '*STEP', '*STATIC', '*CLOAD']; w = {}
    for s, c, a, t in d.el:
        if s == 'RIM' and all(a0-1e-4 < d.X[i-1][2] < a1+1e-4 for i in c):
            for i, g in zip(c, [-1/12]*4+[1/3]*4): w[i] = w.get(i, 0)+g*a
    I = np.array(list(w)); g = np.array(list(w.values())); P = np.array([d.X[i-1] for i in I]); th = np.arctan2(P[:, 1], P[:, 0]); x = (P[:, 2]-(a0+a1)/2)/((a1-a0)/2)
    for n in (1, 2, 3):
        M = np.zeros((3, 3)); B = np.stack([f(x)*np.cos(n*th) for f in SH])
        for j in range(3):
            f = 1e3*g*B[j]; U = ccx.frd_fields(ccx.run(f'w_{nm}_{n}_{j}', '\n'.join(o+[q for i, v, a in zip(I, f, th) for q in (f'{i}, 1, {v*np.cos(a):.9g}', f'{i}, 2, {v*np.sin(a):.9g}')]+['*NODE FILE, OUTPUT=2D', 'U', '*END STEP'])+'\n'))[0]; u = np.array([U[i][0]*np.cos(a)+U[i][1]*np.sin(a) for i, a in zip(I, th)])/1e3
            M[:, j] = [(g*b*u).sum()/(np.pi*5.201*(a1-a0)/(2*q+1)) for q, b in enumerate(B)]
        out[f'give {n} waves'] = M.tolist(); print(nm, n, 'waves alone %.3f' % max(np.linalg.eigvals(M*D.KM).real), flush=True)
    p = H.parent/'work/fe'; p.mkdir(parents=True, exist_ok=True); (p/f'rotor_{nm}.json').write_text(json.dumps(out, indent=1)+'\n'); print('ALL DONE', round(out['steel_t'], 1), 't')
def both(fr, ro):
    a, b = (json.loads(pathlib.Path(q).read_text()) for q in (fr, ro)); return {n: round(float(max(np.linalg.eigvals((np.array(a[f'give {n} waves'])*KA+np.array(b[f'give {n} waves'])*1.19e7*5.0789/5.201)).real)), 3) for n in (2, 3)}
def ring(M, new, old, q=-1., n=2):
    """give M with a ring of rectangles (r0, r1, width) at place q along the coils in place of an old one: bending in its own plane, no stretch. Tried on a hoop 250 deep: 0.878 against 0.865 in the solid"""
    def k(L): A = sum((b-a)*w for a, b, w in L); c = sum((b-a)*w*(a+b)/2 for a, b, w in L)/A; return 2.1e11*(n*n-1)**2/c**4*sum(w*(b-a)**3/12+(b-a)*w*((a+b)/2-c)**2 for a, b, w in L)
    v = np.array([f(q) for f in SH]); return np.linalg.inv(np.linalg.inv(np.array(M))+np.diag((2*np.arange(3)+1)/2.1695)@np.outer(v, v)*(k(new)-k(old)))
def keep():
    d = json.loads((H/'waves_give.json').read_text()); F, Q = d['frames'], d['rims']; f = lambda M, r, less=1.: round(float(max(np.linalg.eigvals((np.array(M)*KA+np.array(r)*1.19e7*5.0789/5.201)*less).real)), 3)
    drum = (4.475, 4.52, .3); old = [drum, (4.385, 4.475, .026), (4.369, 4.385, .084)]; new = [drum, (3.975, 4.475, .03), (3.935, 3.975, .2)]; o = {}
    def put(nm, two, three=None): o[nm] = dict(two_waves=two, grows=round(1/(1-two), 1) if two < 1 else None, **({'three_waves': three} if three else {})); print(nm, o[nm])
    A = F['drawn']; put('as drawn, eight loose pieces of the rim end flange counted as nothing', f(A['2'], Q['no flange']['2']), f(A['3'], Q['no flange']['3'])); put('as drawn, if that flange were one ring', f(A['2'], Q['flange whole']['2']), f(A['3'], Q['flange whole']['3']))
    put('tube 110, foot 110, flange one ring, no front ring', f(F['tube 110 foot 110']['2'], Q['flange whole']['2']), f(F['tube 110 foot 110']['3'], Q['flange whole']['3']))
    for gap, less in ((10, 1.), (12, .91)):
        for fr, t in (('tube 110 foot 110', 'iron at half the stiffness of steel'), ('tube 110 foot 110, no iron', 'no iron')):
            for ri, u in (('flange whole', 'joints bridged'), ('no flange', 'joints open')): put(f'agreed: gap {gap}, ring 500 deep, {u}, {t}', f(ring(F[fr]['2'], new, old), Q[ri]['2'], less))
    (H/'results_rotor_waves.json').write_text(json.dumps(dict(what='rim of the generator rotor and frame of the stator going out of round together: pull of the magnets over stiffness, and how many times a small out-of-round grows, 1/(1 - share). Ring in the agreed shape by ring theory, the last solid run follows. The drum stands 18 mm further in there and 20 mm behind the iron: not in it. Straight lines, no load current, nothing built', shares=o), indent=1)+'\n')
if __name__ == '__main__':
    if W_ == 'keep': keep()
    elif W_ == 'rotor': rotor(A[0], json.loads(A[1]) if len(A) > 1 and A[1][0] == '{' else {})
    else:
        for f in [a for a in A if 'frame_' in a]:
            for r in [a for a in A if 'rotor_' in a]: print(pathlib.Path(f).stem, pathlib.Path(r).stem, both(f, r))
