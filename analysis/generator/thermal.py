#!/usr/bin/env python3
"""How hot the windings get: heat conduction in one stator slot pitch (NGSolve) with the losses of machine.py, cooled by air on the tooth
tips and on the inside of the yoke. The reference gives no cooling system, so the answer is a curve against the air-side film coefficient."""
from magnetics import *
KFE, KSLOT, KINS, TINS, TAIR = 28., .8, .2, 2e-3, 40.                    # W/mK lamination in plane; impregnated winding across the wires; slot liner; 40 C air. All assumed, handbook values
def pitch(h, qcu, qt, qy, film, liner=True):
    st = sector(R['yi'], R['st'], 0, SP); sl = sector(R['si'], R['so'], *SLOTA); op = sector(R['so'], R['st'], *OPENA); st = st - sl - op; st.faces.name = 'fe'; sl.faces.name = 'cu'
    G = Glue([st, sl])
    for e in G.edges:
        r1, r2 = np.hypot(e.start.x, e.start.y), np.hypot(e.end.x, e.end.y)
        if abs(r1 - r2) < 1e-6 and (abs(r1 - R['yi']) < 1e-6 or abs(r1 - R['st']) < 1e-6): e.name = 'film'
    m = Mesh(OCCGeometry(G, dim=2).GenerateMesh(maxh=.02 * h)); V = H1(m, order=3); u, v = V.TnT(); a = BilinearForm(V); f = LinearForm(V)
    w = (SLOTA[1] - SLOTA[0]) * D2R * 4.84; ks = 1 / (1 / KSLOT + (3 * TINS / KINS / (w / 2) if liner else 0))      # liner smeared into the winding: same centre-to-wall temperature drop
    a += m.MaterialCF({'fe': KFE, 'cu': ks}) * grad(u) * grad(v) * dx; a += film * u * v * ds('film'); r = sqrt(x * x + y * y); f += m.MaterialCF({'cu': qcu, 'fe': 0}, 0) * v * dx; f += IfPos(r - R['si'], qt, qy) * m.MaterialCF({'fe': 1.}, 0) * v * dx
    a.Assemble(); f.Assemble(); T = GridFunction(V); T.vec.data = a.mat.Inverse(V.FreeDofs()) * f.vec; am = (SLOTA[0] + SLOTA[1]) / 2 * D2R; rr = np.linspace(R['si'] + .005, R['so'] - .005, 60)
    return max(T(m(q * np.cos(am), q * np.sin(am))) for q in rr), Integrate(T, m, definedon=m.Materials('cu')) / Integrate(1, m, definedon=m.Materials('cu')), Integrate(film * T, m, definedon=m.Boundaries('film')), m.ne
if __name__ == '__main__':
    Rz = Results('generator', 'thermal.py'); d = json.loads((AN / 'generator/results_machine.json').read_text())['data']; L = d['losses']; Pcu, Pfe = L['copper'], L['iron'] + L['stray']; Pmin = d['Pcu_min']
    Asl = np.pi * (R['so']**2 - R['si']**2) * (SLOTA[1] - SLOTA[0]) / 360; At = np.pi * (R['so']**2 - R['si']**2) / SLOTS - Asl; Ay = np.pi * (R['si']**2 - R['yi']**2) / SLOTS; Vt, Vy = At * SLOTS * LEN, Ay * SLOTS * LEN
    ft = 1.64**2 * Vt / (1.64**2 * Vt + .87**2 * Vy); qcu, qt, qy = Pcu / (Asl * SLOTS * LEN), Pfe * ft / Vt, Pfe * (1 - ft) / Vy; S = 2 * np.pi * (R['st'] + R['yi']) * LEN * .93; out = {}
    # hand: film + along the tooth + half slot width with liner
    w = Asl / (R['so'] - R['si']); tw = At / (R['so'] - R['si']); H = R['so'] - R['yi']; per = (Pcu + Pfe) / SLOTS / LEN / H; hand = lambda h, k=1.: (Pcu * k + Pfe) / S / h + per * (H / 2)**2 / 2 / KFE / tw + qcu * k * ((w / 2)**2 / 2 / KSLOT + w / 2 * TINS / KINS)
    for h in (30, 50, 80, 120, 200):
        a = pitch(1, qcu, qt, qy, h); out[h] = dict(hot=TAIR + a[0], mean=TAIR + a[1], hand=TAIR + hand(h), small_copper=TAIR + pitch(1, qcu * Pmin / Pcu, qt, qy, h)[0]); print(h, {k: round(float(v), 1) for k, v in out[h].items()}, 'heat out / in', a[2] * SLOTS * LEN / (Pcu + Pfe))
    c, g = pitch(1, qcu, qt, qy, 50), pitch(.35, qcu, qt, qy, 50); print('mesh', c[3], c[0], g[3], g[0]); need = float(np.interp(-130, [-out[h]['hot'] for h in out], list(out)))
    Rz.computed('winding_T', 'Hottest winding point with 50 W/m2K of air cooling, 40 C air', out[50]['hot'], 'C', f'hand {out[50]["hand"]:.0f}; {out[30]["hot"]:.0f} at 30 and {out[120]["hot"]:.0f} at 120 W/m2K; finer mesh {TAIR+g[0]:.1f}. Class F insulation allows 155 C. The cooling is not in the reference: film coefficient assumed')
    Rz.computed('film_needed', 'Air-side film coefficient that keeps the winding at 130 C', need, 'W/m2K', 'still air gives about 5 to 10, so fans or ducts are not optional'); Rz.computed('winding_T_small', 'The same winding if the slot held only the copper of the published optimiser', out[50]['small_copper'], 'C', f'{Pmin/1e6:.2f} MW of copper loss at 6 A/mm2, spread over the same slot; so more copper in the slot means less heat. It does not show that this machine stays cool: crowding of the current in the slot and the coolers as drawn are not in this sum, and with them the machine as drawn overheats (crew/checks/heat_road.py, slot_eddy.py)')
    Rz.data.update(out=out, mesh=[c[3], g[3]], q=[qcu, qt, qy]); Rz.save()
