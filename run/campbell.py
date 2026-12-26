#!/usr/bin/env python3
"""Own beats of the whole coupled machine against rotor speed:  python run/campbell.py     -> run/campbell.json, run/campbell.md
The core is made linear by run/linear.mjs (17 unknowns, no air). The three blades are then seen from the ground: one motion all together, one that nods up and down and one that sways, so that the
turning rotor becomes a system that does not change with its angle (what little is left is averaged over a turn); the eigenvalues of that system are the beats. Air would add damping, and shift them little.
The core has no twisting mass, no shaft spring and a pile clamped at the sea bed, so those beats are missing (analysis/ has the blade in twist, 3.9 to 4.1 Hz, and the pile in soil: 0.165 Hz instead of 0.175)."""
import json, subprocess, pathlib, os, sys; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; RUN = pathlib.Path(os.environ.get('RUN_DIR', str(pathlib.Path.home()/'scratch/run'))); RUN.mkdir(parents=True, exist_ok=True); NB = 4
def turning(psi):
    T = np.eye(17); D = np.zeros((17, 17)); D2 = np.zeros((17, 17))
    for a in range(NB):
        for b in range(3):
            p = psi+2*np.pi*b/3; r = b*NB+a
            for c, (f, g, h) in enumerate(((1, 0, 0), (np.cos(p), -np.sin(p), -np.cos(p)), (np.sin(p), np.cos(p), -np.sin(p)))): T[r, c*NB+a] = f; D[r, c*NB+a] = g; D2[r, c*NB+a] = h
    return T, D, D2
def beats(row):
    om = row['rpm']*np.pi/30; S = np.zeros((34, 34))
    for psi, A in zip(row['az'], row['A']):
        A = np.array(A).T; K, C = A[:, :17], A[:, 17:]; T, D, D2 = turning(psi); Ti = np.linalg.inv(T)
        S[:17, 17:] += np.eye(17)/len(row['az']); S[17:, :17] += Ti@(K@T+om*C@D-om*om*D2)/len(row['az']); S[17:, 17:] += Ti@(C@T-2*om*D)/len(row['az'])
    w, v = np.linalg.eig(S); out = []
    for i in np.argsort(abs(w)):
        if w[i].imag <= 1e-3: continue
        x = v[:17, i]; f = abs(w[i])/2/np.pi; n = np.array([np.linalg.norm(x[[0, 2]]), np.linalg.norm(x[[1, 3]]), np.linalg.norm(x[4:12:2]), np.linalg.norm(x[5:12:2]), np.linalg.norm(x[12:14]), np.linalg.norm(x[14:16])]); s = x[4:8]; c = x[8:12]
        k = np.argmax(abs(s)+abs(c)); turn = np.sign((s[k]*np.conj(c[k])).imag); out.append(dict(Hz=f, damping_pct=-100*w[i].real/abs(w[i]), parts=(n/n.max()).round(3).tolist(), turns=float(turn)))
    return out
def name(m):
    n = np.array(m['parts']); tower = n[4:]; bl = n[:4]
    if max(tower) > .6*max(bl): return ('tower fore-aft' if tower[0] > tower[1] else 'tower side to side')
    return ('flap' if bl[[0, 2]].max() > bl[[1, 3]].max() else 'edge')+(', all together' if bl[:2].max() > bl[2:].max() else ', '+('forward' if m['turns'] > 0 else 'backward'))
def main():
    out = {}
    for w in ('published', 'drawn'):
        f = RUN/f'linear_{w}.json'; subprocess.run(['node', str(HERE/'linear.mjs'), w, str(f)], check=True); d = json.loads(f.read_text()); out[w] = [dict(rpm=r['rpm'], modes=[{**m, 'name': name(m)} for m in beats(r)]) for r in d['rows']]
    out['taken_out'] = {}       # the drawn machine with one thing after the other taken from the published one: tells why the beat differs
    for w in ('head', 'head-blades', 'support'):
        f = RUN/f'linear_drawn-{w}.json'; subprocess.run(['node', str(HERE/'linear.mjs'), f'drawn-{w}', str(f)], check=True); m = {name(q): q['Hz'] for q in reversed(beats(json.loads(f.read_text())['rows'][0])) if q['Hz'] > .05}; out['taken_out'][w] = {k: m[k] for k in KEYS[:2]}
    out['mark'] = json.loads(subprocess.check_output(['node', '-e', f"import('{HERE}/machine.mjs').then(m => console.log(JSON.stringify(m.mark)))"])); (HERE/'campbell.json').write_text(json.dumps(out, default=float)); show(out)
KEYS = ['tower fore-aft', 'tower side to side', 'flap, backward', 'flap, all together', 'flap, forward', 'edge, backward', 'edge, forward', 'edge, all together']
def track(R):
    """first beat of each name at every speed; below 0.05 Hz it is the rotor turning freely, no beat"""
    out = {k: [] for k in KEYS}
    for r in R:
        seen = {}
        for m in sorted(r['modes'], key=lambda m: m['Hz']):
            if m['Hz'] > .05: seen.setdefault(m['name'], m['Hz'])
        for k in KEYS: out[k].append(seen.get(k))
    return out
def crossings(rpm, y, n):
    """speeds between 5 and 7.56 rpm at which a beat meets n knocks a turn"""
    f = np.array([np.nan if v is None else v for v in y])-n*np.array(rpm)/60; return [rpm[i]+(rpm[i+1]-rpm[i])*f[i]/(f[i]-f[i+1]) for i in range(len(f)-1) if f[i]*f[i+1] <= 0 and rpm[i] >= 5-1e-9 and rpm[i+1] <= 7.561]
def show(out):
    out = {k: v for k, v in out.items() if k not in ('mark', 'taken_out')}
    L = ['# Beats of the whole machine against rotor speed', '', 'Written by `python run/campbell.py`; how, stands at the top of that file. Computed, without air, pile clamped at the sea bed. Hz. Working range 5 to 7.56 rpm.', '']; far = {}
    for w, R in reversed(out.items()):
        rpm = [r['rpm'] for r in R]; t = track(R); far[w] = t; L += [f'## {"The machine in the pictures" if w == "drawn" else "The published machine"}', '', '| rpm | '+' | '.join(f'{v:g}' for v in rpm)+' |', '|---|'+'---|'*len(rpm), '| **one a turn** | '+' | '.join(f'{v/60:.3f}' for v in rpm)+' |', '| **three a turn** | '+' | '.join(f'{v/20:.3f}' for v in rpm)+' |', '| **six a turn** | '+' | '.join(f'{v/10:.3f}' for v in rpm)+' |']
        L += [f'| {k} | '+' | '.join('' if v is None else f'{v:.3f}' for v in y)+' |' for k, y in t.items()]+['']
        X = [(k, n, x) for k, y in t.items() for n in (1, 3, 6) for x in crossings(rpm, y, n)]; L += ['Meetings inside the working range: '+('; '.join(f'{k} with {n} a turn at {x:.2f} rpm' for k, n, x in X) or 'none')+'.', '']
    i = rpm.index(7.56); a, b = (far[w]['tower fore-aft'][i] for w in ('drawn', 'published')); L += ['## What it says', '', f'- The machine in the pictures is heavier on top, and its tower beats at {a:.3f} Hz instead of {b:.3f}. One turn at full speed is {7.56/60:.3f} Hz: the room between them shrinks from {100*(b/.126-1):.0f} to **{100*(a/.126-1):.0f} %**. The usual rule asks for 5 to 10 % (from memory, no standard opened).',
        f'- Soil that gives lowers the beat by 5.7 % (analysis/support: 0.1746 to 0.1646 Hz on the published machine). Taken over to this one: {a*.1646/.1746:.3f} Hz, **{100*(a*.1646/.1746/.126-1):.0f} %** above one turn. '+('That is too little to be calm about: lose weight on top (`mass.md` says where) or stiffen the pile.' if a*.1646/.1746/.126 < 1.1 else 'That is enough.'),
        '- Flapping beats meet three knocks a turn near full speed in the machine in the pictures. What that does to the loads was not tested by taking it away; the running cases have it in them. The edgewise beats meet only six knocks a turn, on the way up.', '- Missing, because the core has no such parts: twist of the blade, twist of the shaft, yaw, soil.']
    (HERE/'campbell.md').write_text('\n'.join(L)+'\n'); print('\n'.join(L))
if __name__ == '__main__': main() if '--show' not in sys.argv else show(json.loads((HERE/'campbell.json').read_text()))
