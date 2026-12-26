"""Tower wall, its flanges and studs, transition piece, pile and sea bed weld."""
from base import *
Z0, ZF, ZR, ZT = -30., 15., 106., TOP
@functools.lru_cache(None)
def moments():
    """bending moment along the tower and pile, design values [N m]: {case: (moment at sea bed, foot, ring 106 m, top)}"""
    old = json.loads((HERE.parent / 'support/ring_moment.json').read_text())['runs']; cl = lambda n: claim('support/results_strength.json', n); st = {k: v for k, v in stops().items() if '_rate_' not in k}; k = max(st, key=lambda q: st[q]['ring']); s = st[k]
    top = lambda foot, ring: ring - (foot - ring) * (ZT - ZR) / (ZR - ZF); a = (cl('seabed_moment'), cl('base_moment'), cl('ring_moment')); f = lambda v, g: tuple(g * q for q in (*v, max(top(v[1], v[2]), 0)))
    return {'extreme turbulence x 1.35': f(a, GF), f'gust with the grid lost ({k}) x 1.1': f((s['seabed'], s['foot'], s['ring']), GF_AB)}
def M_at(z): return {k: float(np.interp(z, (Z0, ZF, ZR, ZT), v)) for k, v in moments().items()}
@functools.lru_cache(None)
def wall(z): return tuple(kept(f'wall_whole_{z:.1f}', lambda: _wall(z), geo.sig('tower.tower_shell*' if z > 15.1 else 'transition.*_can_*')))
def _wall(z):
    """measured wall at a height: outer diameter, thickness, area, section modulus. Beside the entrance door: of the whole ring just below it, for a plane through the opening gives too little wall"""
    if 16.2 < z < 19.: z = 16.1
    for dz in (0, .4, -.4, .8, -.8):                                   # beside a flange the plane would meet the flange's own neck
        try: s = geo.cut('tower.tower_shell*', (0, 0, z + dz), (0, 0, 1), (1, 0, 0)) if z > 15.1 else geo.cut(('transition.transition_piece_can_*', 'transition.pile_can_*'), (0, 0, z + dz), (0, 0, 1), (1, 0, 0)); break
        except LookupError: pass
    R = max(abs(s.lo).max(), abs(s.hi).max()); R = float(R); t = R - np.sqrt(max(R * R - s.A / np.pi, 0)); return 2 * R, float(t), float(s.A), float(s.Wv)
@functools.lru_cache(None)
def below(z):
    """transition piece, platforms and pile above a height, kg; the rock on the sea bed lies on the ground and is not counted. A part that crosses the height counts by its share"""
    if z >= 15: return 0.
    m = 0.
    for n in geo.names('transition.*', '-transition.scour_*'): lo, hi = geo._box(n); lo, hi = float(lo[2]), float(hi[2]); m += geo.mass(n)[0] * float(np.clip((hi - z) / max(hi - lo, 1e-6), 0, 1))
    return m
def weight(z):
    """weight above a height, N: drawn head, drawn tower parts by their share of height, x 1.1"""
    mt = geo.mass('tower.*')[0]; return (head()[0] + mt * np.clip((ZT - z) / (ZT - ZF), 0, 1) + below(float(z))) * G * GW
@functools.lru_cache(None)
def shell(lo, hi, step=2.6):
    S = script('support/strength'); rows = []
    for z in np.arange(lo, hi, step):
        D, t, A, W = wall(float(z)); scr, rk, al = S.ec3(D, t, 26.)
        for k, M in M_at(z).items(): s = weight(z) / A + M / W; rows.append(dict(z=float(z), D=D, t=t, case=k, s=s, util=s * GM1 / rk, resist=rk / GM1))
    return rows
def say(rows):
    w = max(rows, key=lambda r: r['util']); n = max((r for r in rows if r['case'].startswith('extreme')), key=lambda r: r['util']); return out(w['util'], 'buckling of the shell', f'{w["s"]/1e6:.0f} of {w["resist"]/1e6:.0f} MPa at {w["z"]:.0f} m in the {w["case"].split(" x ")[0]}; {n["util"]:.2f} at {n["z"]:.0f} m in extreme turbulence', stress=w['s'], z=w['z'], thickness=w['t'], normal_util=n['util'], normal_z=n['z'], thickness_needed=w['t'] * max(1, w['util'])**.65)
CASES = 'largest moment of extreme turbulence x 1.35 and of the gust with the grid lost x 1.1, weight of the drawn head x 1.1'; SRC = 'analysis/support (series, ring_moment.json), analysis/strength/stops.json'; EC = 'EN 1993-1-6 meridional buckling, class B, S355, material factor 1.1 (formula from memory)'
@kind('tower_wall', 'Tower wall', 'tower.tower_shell* tower.tower_weld_long*', 'tower', CASES, SRC, EC)
def _(): return say(shell(15.4, 144., 2.55))
@kind('tp_wall', 'Wall of the transition piece', 'transition.transition_piece_can_*', 'transition piece', CASES, SRC, EC)
def _(): return say(shell(5.5, 14.5, 1.5))
@kind('pile_wall', 'Pile wall down to the sea bed', 'transition.pile_can_* transition.seam_weld_*', 'pile', CASES, SRC, EC)
def _(): return say(shell(-30., 4.5, 3.2))
def bend_z(z):
    """moment history at a height: straight line between the foot and the top (tilting moment of the rotor)"""
    f = (z - ZF) / (ZT - ZF)
    def m(d): My, Mz = hub_moments(d); return d['tower_fa_Nm'] * (1 - f) + My * f, d['tower_ss_Nm'] * (1 - f) + d['torque_Nm'] * f, 0.
    return m
def weld_life(z, rg, H, curve, dff, t=None, D=None):
    D_, t_, A, W = wall(z); t = t or t_; W = W if t == t_ else np.pi / 32 * (D_**4 - (D_ - 2 * t)**4) / D_; f = lambda k, c=curve: max(damage(k * rg / W, n, c, t, dff) for n in H); return f, t
def fat(z, curve='D air', dff=3.): rg, H = spectrum(f'tower_{z:.0f}', bend_z(z), 4); return weld_life(z, rg, H, curve, dff)
@kind('tower_holes', 'Holes drilled through the tower wall for cables of lamps and camera', 'tower.wall_pass', 'tower', '25 years of tower bending', 'analysis/loads', 'member with a drilled hole, class 90 on the net section of EN 1993-1-9 (from memory; the class holds the hole already), the same as curve D in air; design factor 3')
def _():
    b = {}
    for z in sorted({round(float(c[2]), 1) for c in geo.centres('tower.wall_pass')}): rg, H = spectrum(f'tower_{z:.0f}', bend_z(z), 4); f, t = weld_life(z, rg, H, 'D air', 3.); g, _ = weld_life(z, 3 * rg, H, 'C1 air', 3.); b[z] = (1 / need_factor(f), 25 / f(1.), t, 1 / need_factor(g), 25 / g(1.))
    z = max(b, key=lambda q: b[q][0]); u, L, t, u3, L3 = b[z]; return out(u, 'fatigue, share of the stress for 25 years', f'life {L:.3g} years with factor 3, hole at {z:.0f} m; {geo.copies("tower.wall_pass")} holes of 17 mm', life=L, z=z, others={str(k): float(f'{v[1]:.3g}') for k, v in b.items()}, harsh_util=u3, harsh_life=L3, note_='the verdict rests on the class: 3 x the plain stress on curve C1 instead, a harsher reading, gives harsh_util and harsh_life')
@kind('tower_welds', 'Ring welds of the tower', 'tower.tower_weld_outside* tower.tower_weld_inside*', 'tower', '25 years of tower bending, straight line between the moment at the foot and that of the hub', 'analysis/loads', 'curve D in air of DNV-RP-C203 as printed in open papers (strathprints 90630, 92837), design factor 3; ground flush: curve C1')
def _():
    Z = sorted({round(float(c[2]), 2) for c in geo.centres('tower.tower_weld_outside*')}); Z = [z for z in Z if z > 15.5]; pick = sorted({min(Z, key=lambda q: abs(q - w)) for w in (*np.arange(17.6, 130, 10.4), 85.2, 93., 105.8, 106.2, 119., 130., 132., 134.5, 137., 139.4, 141.9, 144.2)}); b = {}
    for z in pick: rg, H = spectrum(f'tower_{z:.0f}', bend_z(z), 4); f, t = weld_life(z, rg, H, 'D air', 3.); g, _ = weld_life(z, rg, H, 'C1 air', 3.); b[z] = (1 / need_factor(f), 25 / f(1.), t, 1 / need_factor(g))
    z = max(b, key=lambda q: b[q][0]); u, L, t, u1 = b[z]; return out(u, 'fatigue, share of the stress for 25 years', f'life {L:.3g} years with factor 3, at {z:.0f} m; ground flush {u1:.2f}; {sum(v[0] > 1 for v in b.values())} of {len(b)} welds tried are over', life=L, z=z, thickness=t, ground_flush=u1, others={str(k): dict(as_welded=round(v[0], 2), ground=round(v[3], 2), wall_mm=round(v[2] * 1e3, 1), wall_needed_mm=round(v[2] * 1e3 * v[0], 1)) for k, v in b.items()})
def attached():
    """what is welded to the tower wall between its flanges: (name, height, length along the tower), m"""
    o = []
    for n in geo.names('tower.tower_ladder_lug*', 'tower.tower_bond_boss*', 'tower.lifting_pad*', 'tower.tower_beam_shoe*'):
        for i in range(geo.copies(n)):
            m = np.array(geo.table()[n]['matrices'][i], float)
            for V, _ in geo.split(n):
                if len(V): z = (V @ m[:3, :3].T + m[:3, 3])[:, 2]; o.append((n, float(z.max() + z.min()) / 2, round(float(np.ptp(z)), 3)))
    return o
@kind('tower_attachments', 'What is welded to the inside of the tower wall: ladder lugs, bosses, beam shoes, lifting pads', 'tower.tower_ladder_lug* tower.tower_bond_boss* tower.lifting_pad* tower.tower_beam_shoe*', 'tower', '25 years of tower bending', 'analysis/loads', 'attachment welded across the stress, by its length along the tower: class 80 to 50 mm, 71 to 80, 63 to 100, 56 beyond (EN 1993-1-9 table 8.4, from memory), laid on curve D (class 90) by the ratio of the classes; design factor 3')
def _():
    cls = lambda L: 80 if L <= .05 else 71 if L <= .08 else 63 if L <= .1 else 56; grid = (17.6, 28., 38.4, 48.8, 59.2, 69.6, 80., 93., 105.8, 106.2, 119., 130., 134.5, 141.9); b = {}
    @functools.lru_cache(None)
    def plain(z): rg, H = spectrum(f'tower_{z:.0f}', bend_z(z), 4); f, t = weld_life(z, rg, H, 'D air', 3.); return 1 / need_factor(f)
    for n, z, L in attached():
        u = float(np.interp(z, grid, [plain(q) for q in grid])) * 90 / cls(L); k = n.replace('_front', '').split('.')[1]
        if z > 15.5 and (k not in b or u > b[k][0]): b[k] = (u, z, L, cls(L))
    k = max(b, key=lambda q: b[q][0]); u, z, L, c = b[k]; return out(u, 'fatigue, share of the stress for 25 years', f'{k} at {z:.0f} m, {L*1e3:.0f} mm long, class {c}', z=z, all={q: dict(util=round(v[0], 2), z=round(v[1], 1), length_mm=round(v[2] * 1e3), cls=v[3]) for q, v in b.items()}, along={str(z_): round(plain(z_) * 90 / 71, 2) for z_ in grid}, note_='worst bearing round the tower taken for every piece; toes not ground; along: a lug of class 71 at each height')
@kind('tower_door', 'Door opening and its frame', 'tower.door_frame tower.door_weld', 'tower', CASES + '; 25 years of tower bending', SRC, 'nominal stress of the wall x 1.15 for the lost buckling strength (as EN 1993-1-6 / DIBt give for framed doors, from memory); fatigue: hot spot at the frame from solids (doors_fe.py), curve D')
def _():
    r = [q for q in shell(15.4, 144., 2.55) if q['z'] < 19.5]; w = max(r, key=lambda q: q['util']); rg, H = spectrum('tower_16', bend_z(15.6), 4); D_, t, A, W = wall(17.5); hot = json.loads((HERE / 'results_door.json').read_text())['drawn']['hot']; f = lambda k: max(damage(k * hot * rg / W, n, 'D air', t, 3) for n in H); u = 1 / need_factor(f); door = json.loads((HERE / 'results_door.json').read_text())['drawn']; assert abs(door['t'] / 1e3 - t) < 5e-4, 'the wall beside the door has changed: run doors_fe.py again'; g = lambda k: max(damage(k * hot * rg / W, n, 'C1 air', t, 3) for n in H); e_ = lambda k: max(damage(k * door['inner_edge'] * rg / W, n, 'C1 air', t, 3) for n in H); b = geo.own('tower.door_frame'); q_ = geo.cut('tower.door_frame', (0, 0, 17.6), (0, 0, 1), (1, 0, 0)); fr = q_.A; cut = t * (float(q_.hi[0] - q_.lo[0]) - fr / b[0])      # the two sides of the frame as cut at mid height
    return out(max(w['util'] * 1.15, u), 'fatigue at the frame, share of the stress for 25 years' if u > w['util'] * 1.15 else 'buckling beside the door', f'life {25/f(1.):.2g} years with factor 3 if the door faces the wind; the frame replaces {fr/cut:.0%} of the steel cut out', life=25 / f(1.), static_util=w['util'] * 1.15, replaced=fr / cut, hot_spot=hot, toes_ground=1 / need_factor(g), inner_edge=1 / need_factor(e_), note_='factor 1.15 on buckling is assumed; door taken in line with the wind')
def lflange(z, studs, flange, wz, spectrum_z=None, axis=(0., 0.)):
    """Schmidt and Neuper's bolt force in an L-flange, from the measured ring"""
    S = script('support/strength'); n = geo.count(*studs); d = geo.size_of(geo.names(studs[0])[0]); X = geo.centres(*studs); R = float(np.hypot(X[:, 0] - axis[0], X[:, 1] - axis[1]).mean()); V = np.concatenate([geo.world(k)[0] for k in geo.names(*flange)]); V = V[np.abs(V[:, 2] - z) < .05]; ri = float(np.hypot(V[:, 0], V[:, 1]).min()); D, t, A, W = wall(wz); rm = (D - t) / 2; b = rm - R; a = R - ri; Fv = preload(d); mm = M_at(z); N = weight(z) / GW * .9
    pull = {k: (4 * m / (2 * rm) - N) / n for k, m in mm.items()}; k = max(pull, key=pull.get); Z = pull[k]; F, Z1, Z2 = S.bolt(Z, Fv, a, b, .15); lam = (.7 * a + b) / (.7 * a); u = {'tension of the stud': float(F) / ft(d), 'plastic flange, prying': Z * lam / ft(d)}
    zz = spectrum_z or z; m = bend_z(zz) if zz >= 15 else (lambda q: (q['mudline_Nm'] * 0 + q['tower_fa_Nm'] * 1.08, q['tower_ss_Nm'] * 1.08, 0.)); fz = script('support/strength')
    def go():
        from common.loads import rainflow, sn_damage; sc = 50e6 * (30 / d)**.25 / 1.15 * .4**(1 / 3); h = []; best = 0
        for an in (0, .785, 1.571, 2.356):
            rr = []
            for r in series().fatigue: q = m(r['d']); x = q[0] * np.cos(an) + q[1] * np.sin(an); Fs = fz.bolt((4 * x / (2 * rm) - N) / n, Fv, a, b, .15)[0]; g, _, c = rainflow(Fs / (AS[d] * 1e-6)); rr.append((g, c * r['reps']))
            g, c = np.concatenate([q[0] for q in rr]), np.concatenate([q[1] for q in rr]); D = sn_damage(g, c, sc)
            if D > best: best = D; nd = need_factor(lambda k: sn_damage(k * g, c, sc))
        return dict(D=float(best), need=float(nd) if best else 20.)
    q = kept(f'flange_{z:.0f}', go, n, d, round(a, 3), round(b, 3), round(N, -5)); u['fatigue, share of the stress for 25 years'] = 1 / q['need']; w, nm = worst(u); return out(w, nm, f'{n} M{d}: stud {float(F)/1e3:.0f} of {ft(d)/1e3:.0f} kN in the {k.split(" x ")[0]}; life {25/max(q["D"],1e-9):.3g} years', pull=Z, stud=float(F), opens=float(Z1), a=a, b=b, life=25 / max(q['D'], 1e-9), studs=n, tension_util=u['tension of the stud'], prying_util=u['plastic flange, prying'], fatigue_util=u['fatigue, share of the stress for 25 years'])
STD = 'Schmidt and Neuper for L-flanges, EN 1993-1-8 stud 10.9, prestress 0.7 fub; fatigue EN 1993-1-9 category 50 with size factor (formulas from memory)'
for i, z in enumerate((15., 41., 67., 106.)):
    @kind(f'tower_flange_{z:.0f}', f'Ring flange at {z:.0f} m and its studs', f'tower.tower_stud_{i} tower.tower_stud_{i}_front tower.tower_nut_{i}_* tower.tower_washer_{i}_* tower.tower_flange_{i}_* tower.tower_flange_shim_{i}* ' + ('transition.tp_flange_head' if i == 0 else ''), 'tower' if i else 'tower to transition piece', CASES, SRC, STD)
    def _(i=i, z=z): return lflange(z, [f'tower.tower_stud_{i}*'], [f'tower.tower_flange_{i}_upper'], z + 1.)
@kind('tp_flange', 'Studs between transition piece and pile', 'transition.tp_stud* transition.tp_nut_* transition.tp_washer* transition.tp_flange_foot transition.pile_flange', 'transition piece to pile', CASES, SRC, STD)
def _(): return lflange(5., ['transition.tp_stud', 'transition.tp_stud_window'], ['transition.tp_flange_foot'], 6.)
@kind('pile_weld', 'Ring weld of the pile at the sea bed', 'transition.girth_weld_*', 'pile in the sea bed', '25 years of bending at the sea bed, wind and waves', 'analysis/loads', 'curve D in sea water with anodes, DNV-RP-C203 as printed in open papers (strathprints 90630 tables 2 to 7, 92837 table 1), design factor 3')
def _():
    rg, H = spectrum('mudline', lambda d: (d['mudline_Nm'], 0 * d['mudline_Nm'], 0.), 1); flush = not any(float(geo.box(n)[0][2]) < -25 for n in geo.names('transition.girth_weld*'));     # a weld ground flush has no bead in the drawing
    f, t = weld_life(-30. + .4, rg, H, 'C1 sea, protected' if flush else 'D sea, protected', 3.); u = 1 / need_factor(f); L = 25 / f(1.); D, _, A, W = wall(-29.6)
    te = min(14 + .66 * (15.98 + .51 * t * 1e3 - 14) / .66, t * 1e3) / 1e3; Lt = 25 / max(damage(rg / W, n, 'D sea, protected', te, 3.) for n in H); c1 = lambda tt: 25 / weld_life(-29.6, rg, H, 'C1 sea, protected', 3., tt)[0](1.); d_ = lambda tt: 25 / weld_life(-29.6, rg, H, 'D sea, protected', 3., tt)[0](1.); need = lambda fn: next((q for q in np.arange(.05, .2, .001) if fn(q) >= 25), np.nan)
    return out(u, 'fatigue, share of the stress for 25 years', f'life {L:.2g} years with factor 3{", weld ground flush as drawn" if flush else ""}; ground flush {c1(t):.2g}; plate for 25 years {need(d_)*1e3:.0f} mm as welded, {need(c1)*1e3:.0f} mm ground flush', life=L, thickness=t, life_effective_thickness=Lt, life_ground=c1(t), life_bare=25 / weld_life(-29.6, rg, H, 'D sea, bare', 3.)[0](1.), life_factor_1=L * 3, need_welded=need(d_), need_ground=need(c1), biggest_swing=float(rg[np.nonzero(H.sum(0))[0].max()] / W))
@kind('pile_soil', 'Pile held by the ground, sideways and down', 'transition.pile_can_*', 'pile in the sea bed', CASES, SRC, 'sideways: beam on springs of the published soil (analysis/support), tilt 0.5 degrees; down: shaft friction of dense sand after API, 0.37 of the overburden and 115 kPa at most (from memory)')
def _():
    m = moments(); k = max(m, key=lambda q: m[q][0]); q = claim('support/results_strength.json', 'pile_rot') * m[k][0] / (GF * claim('support/results_strength.json', 'seabed_moment')); lo = geo.box('transition.pile_can_*')[0][2]; L = -30 - lo; zz = np.linspace(0, L, 200); fs = np.minimum(.37 * 1e4 * zz, 115e3); R = np.pi * 10 * np.trapezoid(fs, zz) * 1.; N = weight(-30) + geo.mass('transition.pile_can_*')[0] * G * GW; return out(max(q / .5, N / (R / 1.25)), 'tilt of the pile', f'{q:.2f} of 0.5 degrees; {N/1e6:.0f} MN on {R/1.25/1e6:.0f} MN of outside friction', tilt=q, weight=N, friction=R / 1.25, length=L, sand_tilt=.2, note_='tilt scaled with the moment from the straight-line springs; soil is published, not of a real place')
@kind('tower_top', 'Top flange of the tower with the wall below it', 'tower.tower_top_flange', 'tower', 'wind series of analysis/loads x 1.35, weight of the drawn head x 1.1, sway of the head', 'analysis/loads', 'finite elements of the last 10 m, loads on the flange face; S355; category 71 for the weld under the flange, assumed')
def _():
    import castings; r, X, fe = castings.run('towertop'); t = .021; st, u = r['top'][0] / fy(.04), 1 / r['need']; return out(max(st, u), 'von Mises stress' if st > u else 'fatigue, share of the stress for 25 years', f'{r["top"][0]/1e6:.0f} MPa in {r["top"][2].split(".")[0]}; fatigue life {25/max(r["damage"],1e-9):.3g} years', stress=r['top'][0], yield_util=st, fatigue_util=u, at=X.round(2).tolist(), file='analysis/strength/castings.py', note_=f'{fe["nodes"]} nodes; the yaw ring that stiffens the flange is left out')
