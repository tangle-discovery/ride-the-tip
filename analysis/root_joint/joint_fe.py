#!/usr/bin/env python3
"""One blade-root stud in CalculiX (axisymmetric): stud, bearing ring, insert, bond, laminate. Gives the share of an outside
load that the stud feels while the joint stays closed, and when it opens. Two joints: the first one (V1), which fatigue rejected, and the final one (V2)."""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np; from common import *; from common import ccx
WALL, ROD, RING, PCD = 100., 5200., 320., 5100.                           # published root; ring height from cad/hub.py
E_ST, E_LAM = 205e3, 28.7e3
V1 = dict(n=168, d=42., shank=38., setback=120., engage=140., sleeve=0., insert_od=68., insert_len=620.)            # first joint, now rejected
THREAD_PITCH = {36: 4., 42: 4.5, 48: 5.}
def props(q):
    ds = q['d'] - .9382 * THREAD_PITCH[int(q['d'])]; As = np.pi / 4 * ds**2; Aw = np.pi / 4 * q['shank']**2; pitch = np.pi * PCD / q['n']
    return dict(As=As, Aw=Aw, Fp=.70 * 940 * min(As, Aw), pitch=pitch, RC=np.sqrt(pitch * WALL / np.pi), ligament=pitch - q['insert_od'])   # preload 70 % of yield (Rp0.2 940 MPa, grade 10.9) in the weaker of thread and waist
def solve(q, h, loads, tag, hold='back', pre=1.):
    """axisymmetric mesh by blocks: radii (0, DR/2, D/2, INS/2, RC), axial zones; ring at z<0, blade at z>0. Contact only at the root face."""
    D, DR, INS, LINS, setback, sleeve = q['d'], q['shank'], q['insert_od'], q['insert_len'], q['setback'], q['sleeve']; P_ = props(q); RC, FP = P_['RC'], P_['Fp'] * pre
    rn = .86 * D; e1 = setback + q['engage']; zt = max(e1 + 20, .55 * LINS)      # nut as a disc; solid tail of the insert starts at zt
    r = [0, DR / 2, D / 2, INS / 2, rn, RC]; ez = (setback, e1)
    ZN = -RING - sleeve                                                                    # nut seat; the sleeve is a 72 x 46 mm tube between nut and ring
    zs = sorted({ZN - 34, ZN, -RING, 0., *ez, zt, LINS, LINS + 280., -100., -220.}); f = lambda a, b, hh: list(np.linspace(a, b, max(1, round((b - a) / hh)) + 1))
    R = sorted(set(np.round(sum([f(a, b, h) for a, b in zip(r, r[1:])], []), 6))); Z = sorted(set(np.round(sum([f(a, b, 1.6 * h) for a, b in zip(zs, zs[1:])], []), 6)))
    node = {}; X = []; els = {k: [] for k in ('STUD', 'RING', 'INS', 'LAM')}
    def nd(k, x):
        if (k, x) not in node: X.append((x[0], x[1] + (2e-4 if k == 'low' and abs(x[1]) < 1e-6 else 0))); node[k, x] = len(X)     # a hair of overlap so contact starts closed
        return node[k, x]
    for i in range(len(R) - 1):
        for j in range(len(Z) - 1):
            a, b, c, d = R[i], R[i+1], Z[j], Z[j+1]; rm, zm = (a + b) / 2, (c + d) / 2
            if zm < ZN: k = 'STUD' if rm < rn else None                               # nut: across flats 65, taken as a 72 mm disc
            elif zm < 0: k = 'STUD' if rm < DR / 2 else ('RING' if R[i] >= D / 2 - 1e-6 and (zm > -RING or rm < rn) else None)
            elif rm < D / 2: k = 'STUD' if (rm < DR / 2 and zm < ez[1]) or ez[0] < zm < ez[1] else ('INS' if zm > zt and zm < LINS and rm > .45 * D / 2 and not q.get('hollow') else 'FOAM' if e1 < zm < LINS and q.get('hollow') else 'LAM' if zm > LINS else None)
            elif rm < INS / 2: k = 'INS' if zm < zt or (q.get('hollow') and zm < LINS) or (zm < LINS and rm < INS / 2 - (zm - zt) / (LINS - zt) * (INS / 2 - 10)) else 'LAM'
            else: k = 'LAM'
            if k in (None, 'FOAM'): continue                                         # hollow: the later insert with an open bore (insert_tip.py), its thin end not drawn here
            # ring and blade nodes are doubled at z=0 so that the face can open; the stud is tied to the insert along the thread and to the ring under the nut
            side = lambda z: 'low' if (k == 'RING') else 'up' if k in ('INS', 'LAM') else 'st'
            def key(rr, zz):
                if k == 'STUD':
                    if abs(zz - ZN) < 1e-6 and rr >= D / 2 - 1e-6: return 'low'
                    if ez[0] - 1e-6 <= zz <= ez[1] + 1e-6 and rr > D / 2 - 1e-6: return 'up'
                    return 'st'
                return 'low' if k == 'RING' else 'up'
            els[k].append([nd(key(rr, zz), (rr, zz)) for rr, zz in ((a, c), (b, c), (b, d), (a, d))])
    P = np.array(X); o = ['*NODE, NSET=ALL'] + [f'{i+1}, {p[0]}, {p[1]}, 0' for i, p in enumerate(P)]; e = 0; face = []; cut = []
    zc = Z[np.argmin(np.abs(np.array(Z) + RING / 2))]                                    # pre-tension section in the middle of the ring
    for k, L in els.items():
        o.append(f'*ELEMENT, TYPE=CAX4, ELSET={k}')
        for q in L:
            e += 1; o.append(f'{e}, ' + ', '.join(map(str, q)))
            if k in ('INS', 'LAM') and P[q[0] - 1][1] < 1e-6: face.append((e, 'U'))
            if k == 'RING' and abs(P[q[3] - 1][1]) < 1e-3: face.append((e, 'L'))
            if k == 'STUD' and abs(P[q[0] - 1][1] - zc) < 1e-6 and P[q[1] - 1][0] <= DR / 2 + 1e-6: cut.append(e)
    n0 = len(X) + 1; o += ['*NODE', f'{n0}, 0, 0, 0']
    o += ['*MATERIAL, NAME=ST', '*ELASTIC', f'{E_ST}, .3', '*MATERIAL, NAME=LAM', '*ELASTIC, TYPE=ENGINEERING CONSTANTS', '16700., 28700., 16600., .13, .3, .3, 3490., 3490.', '8400.']
    for k in els: o += [f'*SOLID SECTION, ELSET={k}, MATERIAL=' + ('LAM' if k == 'LAM' else 'ST')]
    o += ['*SURFACE, NAME=CUT, TYPE=ELEMENT'] + [f'{i}, S1' for i in cut] + [f'*PRE-TENSION SECTION, SURFACE=CUT, NODE={n0}', '0., -1., 0.']
    o += ['*SURFACE, NAME=UPF, TYPE=ELEMENT'] + [f'{i}, S1' for i, s in face if s == 'U'] + ['*SURFACE, NAME=LOF, TYPE=ELEMENT'] + [f'{i}, S3' for i, s in face if s == 'L']
    o += ['*SURFACE INTERACTION, NAME=C', '*SURFACE BEHAVIOR, PRESSURE-OVERCLOSURE=LINEAR', '1.E6', '*CONTACT PAIR, INTERACTION=C, TYPE=SURFACE TO SURFACE', 'UPF, LOF']
    axis = [i + 1 for i, p in enumerate(P) if p[0] < 1e-9]; top = [i + 1 for i, p in enumerate(P) if p[1] > LINS + 279.99]; outr = [i + 1 for i, p in enumerate(P) if p[0] > RC - 1e-6]
    base = [node[k_] for k_ in node if k_[0] == 'low' and abs(k_[1][1] + RING) < 1e-6 and k_[1][0] > rn + .5]                                       
    if hold == 'raceway': base = [v for (k1, x_), v in node.items() if k1 == 'low' and x_[0] > RC - 1e-6 and min(abs(x_[1] + 100), abs(x_[1] + 220)) < 25]     # the two ball rows
    lead = top[0]; o += ['*NSET, NSET=AX', ccx.lines(axis), '*NSET, NSET=TOP', ccx.lines(top), '*NSET, NSET=BASE', ccx.lines(base), '*NSET, NSET=OUT', ccx.lines(outr)]
    o += ['*EQUATION'] + sum([['2', f'{t}, 2, 1., {lead}, 2, -1.'] for t in top[1:]], []) + ['*BOUNDARY', 'AX, 1, 1', 'OUT, 1, 1', 'BASE, 2, 2']
    for i, F in enumerate([0.] + list(loads)):
        o += ['*STEP, INC=100', '*STATIC', '.5, 1., 1e-4, 1.']
        if i == 0: o += ['*CLOAD', f'{n0}, 1, {FP}']
        else: o += ['*BOUNDARY, FIXED', f'{n0}, 1, 1'] if i == 1 else []; o += ['*CLOAD', f'{lead}, 2, {F}']
        o += ['*NODE PRINT, NSET=PT', 'RF', '*EL PRINT, ELSET=CUTE, TOTALS=ONLY', 'EVOL', '*NODE FILE', 'U', '*EL FILE', 'S', '*END STEP']
    i0 = o.index('*SURFACE, NAME=CUT, TYPE=ELEMENT'); o[i0:i0] = ['*NSET, NSET=PT', str(n0), '*ELSET, ELSET=CUTE', ccx.lines(cut)]
    b = ccx.run(f'stud_{tag}', '\n'.join(o) + '\n'); S = ccx.frd_fields(b, 'STRESS')
    # stud force from the axial stress at the cut section, integrated over the shank
    rs = sorted({p[0] for k_, p in node if k_ == 'st' and p[0] <= DR / 2 + 1e-6}); zq = Z[Z.index(zc) + 3]; res = []
    for s in S: v = np.array([s[node['st', (rr, zq)]][1] for rr in rs]); res.append(float(np.trapezoid(v * 2 * np.pi * np.array(rs), rs)))
    S, res = S[1::2], res[1::2]; assert len(res) == len(loads) + 1, 'two increments per step expected'
    lam = [min(v[1] for (k1, x_), n1 in node.items() if k1 == 'up' and x_[0] > rn + 1 and abs(x_[1]) < 1e-6 for v in [s[n1]]) for s in S]      # axial stress of the laminate at the root face
    fine_z = [z for z in Z if 0 <= z <= LINS]; ri = min(R, key=lambda q_: abs(q_ - INS / 2)); tau = [max(abs(s[node['up', (ri, z)]][3]) for z in fine_z[2:]) for s in S]
    return dict(stud=res, bond=tau, laminate=lam, phi=(res[1] - res[0]) / loads[0], ne=e)
def hand(q):
    """springs in series: returns the share with the outside load entering at the ends (n=1)"""
    P_ = props(q); D, INS = q['d'], q['insert_od']; Ls = RING + q['sleeve'] + q['setback'] + .4 * D; ks = 1 / (Ls / (E_ST * P_['Aw']) + .4 * D / (E_ST * P_['As'])); hole = np.pi / 4 * (D + 4)**2
    kc = 1 / (RING / (E_ST * (P_['pitch'] * WALL - hole)) + q['sleeve'] / (E_ST * (np.pi * (.86 * D)**2 - hole)) + (q['setback'] + .4 * D) / (E_ST * (np.pi / 4 * INS**2 - hole) + E_LAM * (P_['pitch'] * WALL - np.pi / 4 * INS**2))); return ks / (ks + kc)
V2 = dict(n=200, d=42., shank=36., setback=40., engage=120., sleeve=250., insert_od=68., insert_len=620.)            # the joint we use; cad/params.py carries the same numbers
if __name__ == '__main__':
    if len(sys.argv) > 1:                                                # try your own: joint_fe.py '{"name": {"n":200,"d":42,"shank":36,"setback":40,"engage":120,"sleeve":250,"insert_od":68,"insert_len":620}}'
        for nm, q in json.loads(sys.argv[1]).items():
            P_ = props(q); k = {hd: solve(q, 5., [1e5], f'scan_{nm}_{hd}', hd)['phi'] for hd in ('back', 'raceway')}
            print(nm, 'pitch %.1f, laminate between inserts %.1f mm, preload %.0f kN, share' % (P_['pitch'], P_['ligament'], P_['Fp'] / 1e3), k, 'thread stress against the first joint', {h: v / (P_['As'] * q['n']) / (42 / q['d'])**.25 / (.1445 / (props(V1)['As'] * 168)) for h, v in k.items()}, flush=True)
        raise SystemExit
    R = Results('root_joint', 'joint_fe.py'); L = [1e5, 3e5, 5e5, 6e5]; out = {}
    for nm, q, hd, pre, h in (('v1_back', V1, 'back', 1, 5.), ('v1_raceway', V1, 'raceway', 1, 5.), ('v2_back', V2, 'back', 1, 5.), ('v2_raceway', V2, 'raceway', 1, 5.), ('v2_loose', V2, 'back', .9, 5.), ('v2_fine', V2, 'back', 1, 3.)):
        r = solve(q, h, L if h > 4 else L[:1], nm, hd, pre); out[nm] = dict(r, loads=[0] + L); print(nm, r['ne'], 'elements; stud kN', [round(v / 1e3) for v in r['stud']], 'share %.4f' % r['phi'], 'hand (all load at the ends) %.3f' % hand(q), 'laminate MPa', [round(v) for v in r['laminate']], 'bond MPa', [round(v, 1) for v in r['bond']], flush=True)
    a, b, P1, P2 = out['v1_back'], out['v2_back'], props(V1), props(V2)
    R.computed('share_v1', 'Share of an outside load felt by the stud, first joint', a['phi'], '-', f'{out["v1_raceway"]["phi"]:.3f} with the ring held at its two ball rows instead of its hub face'); R.computed('share_v2', 'Share of an outside load felt by the stud, final joint', b['phi'], '-', f'{out["v2_raceway"]["phi"]:.3f} held at the ball rows; finer mesh {out["v2_fine"]["phi"]:.4f}; springs-in-series hand value {hand(V2):.3f} assumes the load enters at the very ends of the clamped stack, FE shows most enters beside the joint face')
    R.computed('preload', 'Stud preload, final joint, 70 % of yield in the 36 mm waist', P2['Fp'], 'N', '200 x M42 grade 10.9'); R.computed('laminate_bearing', 'Laminate pressure at the root face under preload', -b['laminate'][0] * 1e6, 'Pa', 'published compressive strength of the triax is 449 MPa along the blade'); R.computed('bond_peak', 'Bond shear beside the insert, peak in the FE', b['bond'][0] * 1e6, 'Pa', 'from preload, linear bond, no plasticity')
    R.claim('joint', 'Blade root joint', '200 x M42 10.9', '-', 'assumed', 'analysis/root_joint/joint_fe.py V2', 'our design, the reference gives none; a root element test would settle it')
    R.data.update(cases=out, v1=V1, v2=V2, props=dict(v1=P1, v2=P2)); R.save()
