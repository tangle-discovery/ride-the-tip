"""Hub and bedplate: the load series run over the unit stresses of fe_castings.py. Largest von Mises stress and the damage of 25 years at the worst node."""
from base import *
SIZE = dict(bedplate=dict(Fs=3e6, Fy=1e6, Fz=1.2e7, Ms=2.6e7, My=1e8, Mz=6e7), towertop=dict(Fx=4e6, Fy=1.5e6, Fz=1.6e7, Mx=3e7, My=1.6e8, Mz=5e7), hub=dict(Fflap=1.4e6, Fedge=1e6, Fpull=2.5e6, Medge=3e7, Mflap=9e7, Mtwist=1e6))      # how large each load is, only to choose nodes
def vm(s): x, y, z, xy, yz, zx = np.moveaxis(s, -1, 0); return np.sqrt(.5 * ((x - y)**2 + (y - z)**2 + (z - x)**2) + 3 * (xy**2 + yz**2 + zx**2))
def history(which, d, f=1., w=1.):
    """the unit loads in time, wind x f, weight x w"""
    if which == 'bedplate':
        at = AT or json.loads((HERE / 'fe_bedplate.json').read_text())['at']; W = [*turning().values(), *standing().values()]; ct, st = np.cos(np.radians(6)), np.sin(np.radians(6)); m = sum(q for q, _ in W); Mw = sum(q * G * ct * (at - x) for q, x in W); My, Mz = hub_moments(d); one = np.ones_like(My)
        # axes of the shaft: s backwards and down, y sideways, z up. hub_moments: + My lifts the nose (top pushed back), so weight counts against it
        return np.array([d['thrust_N'] * f + m * G * st * w * SGN, 0 * one, -m * G * ct * w * one, d['torque_Nm'] * f, My * f - Mw * w, Mz * f])
    if which == 'towertop':                                             # axes of the tower, wind along x: overturning as in base.yaw_ring, the sway of the head left out of fatigue (it is in the measured thrust only in part)
        M, c = head(); hz = axis()[0][2] - TOP; My, Mz = hub_moments(d); T = d['thrust_N']; one = np.ones_like(T); a = motion().get('dlc13_U24', {}).get('both', .8) if f > 1 else 0.
        return np.array([(T + np.sign(T) * M * a) * f, 0 * one, -M * G * w * one, d['torque_Nm'] * f, (My + T * hz + M * a * (c[2] - TOP)) * f + M * G * c[0] * w * one, Mz * f])
    az = d['azimuth_rad']; om = d['omega_rad_s']; o = []; mb, cb = geo.mass('blade.*'); mb /= 3; rb = 26.2 + 3.97; turn = np.unwrap(az)      # the loads keep the edgewise moment of blade 1 only: the others get it a third and two thirds of a turn away
    for i in range(3):
        fl, ed = d[f'flap{i+1}_Nm'], np.interp(turn + 2 * np.pi * i / 3 - (2 * np.pi if i else 0), turn, d['edge1_Nm']); o += [d['thrust_N'] / 3 * f, ed / 40 * f, (mb * om**2 * rb - mb * G * np.cos(az + 2 * np.pi * i / 3)) * w, ed * f, fl * f, 0 * fl]
    return np.array(o)
SKIN = {}                                                               # base.GOOD where the drawing promises it, else the skin as cast
SGN = -1.; AT = None                                                    # AT: where along the shaft the loads enter the model, when it is not the drawn face
FARM = ROOT / 'analysis/work/fe'; STUDY = HERE / 'fe_study.json'
def loads_of(which):
    """the moments that can matter: extreme instants (load, wind x 1.35, weight x 1.1), and per fatigue run the full series"""
    H, F = [], []
    for r in series().runs:
        h = history(which, r['d'], GF, GW); k = np.unique(np.concatenate([np.argsort(-np.abs(x))[:12] for x in h] + [np.argsort(-np.hypot(h[a], h[b]))[:12] for a, b in combos(which)])); H.append(h[:, k]); F += [(r['file'], j) for j in k]
    return np.concatenate(H, 1), F
def combos(which): return [(4, 5), (3, 4), (3, 5)] if which != 'hub' else [(6 * i + 3, 6 * i + 4) for i in range(3)]
def envelope(Q, H):
    """largest von Mises stress at every node over the instants, and which one"""
    v = np.zeros(Q.shape[1]); w = np.zeros(Q.shape[1], int)
    for a in range(0, Q.shape[1], 4000):
        x = vm(np.einsum('ct,cns->tns', H, Q[:, a:a+4000], optimize=True)); w[a:a+4000] = x.argmax(0); v[a:a+4000] = x.max(0)
    return v, w
DIRS = np.array([(np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)) for b in (-.9, -.45, 0, .45, .9) for a in np.arange(0, np.pi, np.pi / 5)] + [(0, 0, 1)])
VOIGT = np.array([[x * x, y * y, z * z, 2 * x * y, 2 * y * z, 2 * z * x] for x, y, z in DIRS])
def swings(which, Q):
    """the largest swing of the normal stress over 11 minutes in any of 26 directions at every node: where fatigue is worst"""
    hs = [history(which, r['d'])[:, ::12] for r in series().fatigue[::6]]; o = np.zeros(Q.shape[1])
    for a in range(0, Q.shape[1], 3000):
        P = np.einsum('cns,ks->cnk', Q[:, a:a+3000], VOIGT, optimize=True); P = P.reshape(len(P), -1); m = np.max([np.ptp(h.T @ P, axis=0) for h in hs], 0); o[a:a+3000] = m.reshape(-1, len(DIRS)).max(1)
    return o
CAT = dict(towertop=71e6 / 1.25)                                        # weld under the flange; the castings follow base.cast_curve
STEEL = None                                                             # (curve, factor on life) for a place that is forged steel and not iron
def life(which, S6, t=.15):
    """damage of 25 years at one node, unit stresses S6[case, 6], and the factor on stress that just gives 25 years"""
    from common.loads import rainflow, sn_damage
    P = S6 @ VOIGT.T; sw = np.max([np.ptp(P.T @ history(which, r['d'])[:, ::7], axis=1) for r in series().fatigue[::4]], 0); hs = [(history(which, r['d']), r['reps']) for r in series().fatigue]; worst = (-1., 0.)
    for k in [i for i in np.argsort(-sw)[:6] if sw[i] > .75 * sw.max()] if which not in CAT else [int(np.argmax(sw))]:      # the direction with the largest swing need not be the worst: a pulling mean counts too
        worst = max(worst, _life(which, P[:, k], hs, t))
    return worst
def _life(which, p, hs, t):
    from common.loads import rainflow, sn_damage; rg = [(*rainflow(p @ h), reps) for h, reps in hs]
    a = np.concatenate([q[0] for q in rg]); n = np.concatenate([q[2] * q[3] for q in rg]); me = np.concatenate([q[1] for q in rg]); L_ = LIFE_LOAD if which in ('hub', 'bedplate') else 1.; D = (lambda f: sn_damage(f * a, n, CAT[which] * .4**(1 / 3))) if which in CAT else (lambda f: cast_damage(a, n, t, mean=me, f=f * L_, **SKIN)); D = (lambda f: damage(f * L_ * a, n, STEEL[0], t, STEEL[1])) if STEEL else D; return float(D(1.)), float(need_factor(D))
def judge(tag, field=False):
    """one result of the farm -> stress, fatigue and hottest nodes"""
    d = np.load(FARM / f'{tag}.npz'); which = tag.split('_')[0]; Q, X, far = d['Q'], d['X'], d['far']; H, files = loads_of(which)
    b = sum(vm(q.astype(float)) * h for q, h in zip(Q, np.abs(H).max(1))); k = np.arange(len(X)) if field else np.sort(np.argsort(-np.where(far, b, 0))[:6000])      # nodes that can matter; all of them for the picture
    v = np.zeros(len(X)); w = np.zeros(len(X), int); sw = np.zeros(len(X)); v[k], w[k] = envelope(Q[:, k], H); sw[k] = swings(which, Q[:, k]); vf = np.where(far, v, 0); sf = np.where(far, sw, 0); i = int(np.argmax(vf)); seen = []
    for n in np.argsort(-sf)[:4000]:
        if all(np.linalg.norm(X[n] - X[m]) > .5 for m in seen): seen.append(int(n))
        if len(seen) >= 4: break
    L = [life(which, Q[:, n].astype(float)) for n in seen]; j = int(np.argmax([a for a, _ in L])); q = dict(stress=float(v[i]), at=X[i].round(3).tolist(), file=files[w[i]][0], stress_999=float(np.sort(v[far])[-max(1, int(far.sum() * .001))]), stress_99=float(np.sort(v[far])[-max(1, int(far.sum() * .01))]), swing=float(sw[seen[j]]), damage=L[j][0], need=L[j][1], fatigue_at=X[seen[j]].round(3).tolist(), mass=float(d['mass']), nodes=int(d['nodes']), tets=int(d['tets']), size=float(d['size']), oval=float(np.max(d['oval'])) if d['oval'].size else None)
    if field: np.savez_compressed(HERE / f'field_{which}.npz', V=X.astype(np.float32), F=d['S'][:, :3].astype(np.int32), stress_MPa=(v / 1e6).astype(np.float16), swing_MPa=(sw / 1e6).astype(np.float16), edge=~far)
    return q, d, v, sw
PICTURE = dict(hub='hub_200', bedplate='bedplate_260', towertop='towertop_250')        # coarse meshes, light enough for a page
FINAL = dict(hub='hub_130', bedplate='bedplate_190', towertop='towertop_150')
def take():
    """judges everything the farm brought back, writes fe_study.json, and for the drawn parts the hottest nodes (fe_*.json) and the field for the page (field_*.npz)"""
    s = json.loads(STUDY.read_text()) if STUDY.exists() else {}; M = json.loads((HERE / 'fe_meta.json').read_text())
    for p in sorted((q for q in FARM.glob('*.npz') if not q.name.startswith('ring')), key=lambda p: (p.stem in PICTURE.values(), p.stem)):
        t = p.stem; which = t.split('_')[0]; final = FINAL[which] == t
        if s.get(t, {}).get('of') == [p.stat().st_mtime, 3 if which != 'hub' else 2] and not final: continue
        q, d, v, sw = judge(t, PICTURE[which] == t); q['of'] = [p.stat().st_mtime, 3 if which != 'hub' else 2]; s[t] = q; print(f"{t:28s} {q['mass']/1e3:6.1f} t {q['nodes']:7d} nodes | {q['stress']/1e6:6.0f} MPa at {q['at']} ({q['stress_999']/1e6:.0f} at one node in 1000, {q['stress_99']/1e6:.0f} in 100) | swing {q['swing']/1e6:.0f} MPa, stress may be {q['need']:.2f} of it, at {q['fatigue_at']}", flush=True); STUDY.write_text(json.dumps(s, indent=1))
        if final:
            far = d['far']; hot = np.unique(np.r_[np.argsort(-np.where(far, v, 0))[:250], np.argsort(-np.where(far, sw, 0))[:250]]); json.dump(dict(part=dict(hub='hub.hub_casting', bedplate='yaw.bedplate', towertop='tower.tower_top_flange')[which], at=float(d['at']), names=[str(n) for n in d['names']], mass_drawn=M['part'][which]['mass'], box=M['part'][which]['box'], mass=float(d['mass']), size_mm=float(d['size']), nodes=int(d['nodes']), tets=int(d['tets']), xyz=d['X'][hot].round(4).tolist(), stress=[[[float(f'{x:.4g}') for x in n] for n in c] for c in d['Q'][:, hot]]), open(HERE / f'fe_{which}.json', 'w'))
    STUDY.write_text(json.dumps(s, indent=1))
def run(which):
    """the drawn part again from its hottest nodes: a few seconds"""
    fe = json.loads((HERE / f'fe_{which}.json').read_text()); m = geo.mass_cg(fe['part'])[0]; b = geo.own(fe['part'])
    if abs(m / fe['mass_drawn'] - 1) > .005 or np.abs(b - fe['box']).max() > .005: raise RuntimeError(f'{fe["part"]} is drawn differently now ({m/1e3:.1f} t against {fe["mass_drawn"]/1e3:.1f} t): run analysis/strength/farm_fe.sh again')
    Q = np.array(fe['stress']); X = np.array(fe['xyz'])
    def go():
        H, files = loads_of(which); v, w = envelope(Q, H); i = int(np.argmax(v)); sw = swings(which, Q); j = int(np.argmax(sw)); d, need = life(which, Q[:, j]); return dict(top=[float(v[i]), i, files[w[i]][0], H[:, w[i]].tolist()], damage=d, need=need, at=X[j].tolist(), swing=float(sw[j]))
    r = kept('fe_' + which, go, 3, round(still(), -3), round(sum(m for m, _ in turning().values()), -2), round(head()[0], -3), fe['size_mm'], fe['nodes'], round(float(Q[0, 0, 0]), 9)); return r, X[r['top'][1]], fe
