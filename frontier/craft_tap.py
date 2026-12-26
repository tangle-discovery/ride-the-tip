#!/usr/bin/env python3
"""Row the-dull-spot: how much longer does a hammer rest on the shell where the glue behind it is missing, and under how thick a laminate can that still be told?   usage: python frontier/craft_tap.py
Prediction: old-joints.md. A 100 g steel hammer with a 10 mm round nose at 1 m/s (assumed) meets the laminate through a Hertz contact.
glued:   behind the contact stands a wide plate that carries the blow away as bending waves (force = 8 sqrt(D m) x speed). Its thickness is laminate, 8 mm of glue (assumed) and as much laminate again.
         A first version let the glued skin float as a single thin plate; that made sound places read slower than bad ones, which is the wrong comparison, and it was put right before any result was used.
missing: behind it stands a strip of single laminate 2 m long, held along both edges of the unglued line; all its bending modes up to 60 kHz, 1 % damping each (assumed). Held edges are had by narrowing a hinged strip to .664 of the width,
         which gives the held strip its first note exactly (22.37 / (2 pi w^2) sqrt(D / m)) and its give under a steady push within 3 % (.00725 P w^2 / D).
Thicknesses and stiffnesses: published layup, through analysis/blade/section.py. The ear is not modelled: 'can be told' is set at half as long again, which is our choice."""
import sys, json; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H.parent / 'analysis/blade'), str(H.parent / 'analysis')]
import numpy as np; M, RN, V0 = .1, .01, 1.
def modes(h, Ex, Ey, rho, w, L=2., top=6e4):
    """frequencies and moving mass of the modes that a blow at the middle can wake"""
    Dx, Dy = Ex * h**3 / 12 / .91, Ey * h**3 / 12 / .91; we = .6643 * w; n, m = np.meshgrid(np.arange(1, 200, 2) * np.pi / we, np.arange(1, 1200, 2) * np.pi / L); om = np.sqrt((Dx * m**4 + 2 * np.sqrt(Dx * Dy) * m**2 * n**2 + Dy * n**4) / rho / h).ravel(); om.sort(); return om[om < 2 * np.pi * top], rho * h * L * we / 4
def blow(h, Ex, Ey, rho, w=0., E3=10e9, dt=2.5e-7, T=5e-3):
    """w = width of the unglued line in m, 0 = sound. Returns how long the hammer lies on the shell (first touch to last), largest force, frequency under which nine tenths of the blow's strength lies, and the strip's own first note"""
    kh = 4 / 3 * E3 / .91 * np.sqrt(RN); n = int(T / dt); x = p = 0.; v = V0; F = np.zeros(n); z = 8 * np.sqrt(np.sqrt(Ex * Ey) * h**3 / 12 / .91 * rho * h); note = 0.
    if w: om, mm = modes(h, Ex, Ey, rho, w); note = om[0] / 2 / np.pi if len(om) else 22.37 / 2 / np.pi / w**2 * np.sqrt(Ey * h * h / 12 / .91 / rho); q, u = np.zeros(len(om)), np.zeros(len(om)); o2, c = om**2 * dt, 1 - .02 * om * dt
    for i in range(n):
        d = x - p; f = kh * d**1.5 if d > 0 else 0.; F[i] = f; v -= f / M * dt; x += v * dt
        if w: u = u * c - o2 * q + f / mm * dt; q += u * dt; p = q.sum()
        else: p += f / z * dt
        if v < 0 and x < -1.5e-3: break
    S = np.abs(np.fft.rfft(F, 4 * n))**2; cu = np.cumsum(S) / S.sum(); on = (F > .02 * F.max()).nonzero()[0]; return dict(rest_ms=(on.max() - on.min()) * dt * 1e3, force_N=float(F.max()), ninety_pct_below_Hz=float(np.fft.rfftfreq(4 * n, dt)[np.searchsorted(cu, .9)]), note_Hz=float(note), touches=int(np.diff(np.r_[0, F > 0].astype(int)).clip(0).sum()))
if __name__ == '__main__':
    from section import _load, gv; g = _load(); mat = {m['name']: m for m in __import__('common').ontology()['materials']}; L = {l['name']: l for l in g['layers']}; th = lambda n, e: gv(L[n]['thickness'], e) if n in L else 0.
    print({k: round(1e3 * gv(v['thickness'], .5), 1) for k, v in L.items()}); q = mat['glass_triax']; c = mat['CarbonUD']; E = lambda m, i: m['E'][i] if isinstance(m['E'], list) else m['E']; out = dict(hammer=dict(kg=M, nose_m=RN, speed=V0), places=[], widths={}, checks={})
    u = mat['glass_uni']; sound = lambda h, *m, **k: blow(2 * h + .008, *m, **k)
    for e in (.3, .6, .85):
        skin = th('Shell_skin', e) + th('Shell_skin_inner', e); G = E(q, 0), E(q, 1), q['rho']; C = E(c, 0), E(c, 1), c['rho']; U = E(u, 0), E(u, 1), u['rho']
        for nm, h, m in (('front edge', skin + th('LE_reinforcement', e), G), ('spar cap over the web', th('Spar_Cap_SS', e) + skin, C), ('rear edge', th('TE_reinforcement_SS', e) + skin, U)):
            s = sound(h, *m); o = dict(eta=e, place=nm, thick_mm=h * 1e3, sound=s)
            for w in (50, 100, 200): r = blow(h, *m, w / 1e3); o[f'unglued_{w}mm'] = r; o[f'longer_{w}mm'] = r['rest_ms'] / s['rest_ms']
            out['places'].append(o); print(nm, e, 'thick %.1f mm' % (h * 1e3), 'sound %.2f ms, 90%% under %.0f Hz' % (s['rest_ms'], s['ninety_pct_below_Hz']), '| width, times longer, own note, 90% under:', [(w, round(float(o[f'longer_{w}mm']), 2), round(o[f'unglued_{w}mm']['note_Hz']), round(o[f'unglued_{w}mm']['ninety_pct_below_Hz'])) for w in (50, 100, 200)], flush=True)
    hs = np.array([.003, .005, .007, .009, .012, .016, .022, .03])                 # the widest line there can be: single laminate with nothing behind it at all. Up to what thickness is the blow half as long again?
    for kg in (.1, .5):
        M = kg; r = [blow(h, *G, T=2e-2 if kg > .1 else 1e-2)['rest_ms'] / sound(h, *G)['rest_ms'] for h in hs]; out['widths'][f'{kg} kg'] = dict(thick_mm=(hs * 1e3).tolist(), longer=r, told_up_to_mm=float(np.interp(-1.5, -np.array(r), hs) * 1e3)); print(kg, 'kg hammer, nothing behind:', [(round(h * 1e3), round(x, 2)) for h, x in zip(hs, r)], 'told up to %.0f mm' % out['widths'][f'{kg} kg']['told_up_to_mm'], flush=True)
    M = .1
    k = 10e9 / .91; out['checks'] = dict(hertz_by_hand_ms=2.943 * (15 * M / (16 * k * np.sqrt(RN)))**.4 / V0**.2 * 1e3, model_on_a_block_ms=blow(5., 3e10, 3e10, 1900.)['rest_ms'], wide_strip_ms=blow(.0064, 2e10, 2e10, 1940., 1.)['rest_ms'], endless_thin_plate_ms=blow(.0064, 2e10, 2e10, 1940.)['rest_ms']); print(out['checks'])
    (H / 'craft_tap.json').write_text(json.dumps(out, indent=1, default=float))
