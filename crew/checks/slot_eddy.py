"""Extra loss in the strips of the generator's coils, because the current crowds towards the gap.     python crew/checks/slot_eddy.py     (runs anywhere, seconds)
Two roads. (1) Closed formula for m strips one above the other in a slot (Field / Dowell, FROM MEMORY). (2) The same slot solved in thin layers, complex, from Ampere and Faraday alone; it also covers strips joined in parallel at both ends of a coil, which the formula does not.
Slot as drawn in crew/stator.py: 40 strips a coil side, 16.5 wide, 9.46 high, 10.86 apart, copper of both coil sides 33 mm wide in a slot of 55 mm; 12.6 Hz; copper at 110 C. The field goes straight across the slot, iron takes no field of its own: usual, and good while teeth are not saturated. Every slot holds two coil sides; in half of the slots they belong to two phases, 60 electrical degrees apart, there the field is less.
Not in it: the field of the magnets that enters the slot at its mouth, and extra loss in the end turns."""
import json, math, cmath, pathlib, numpy as np
H = pathlib.Path(__file__).resolve(); F, MU, RHO = 12.6, 4e-7*math.pi, 1.724e-8*(1+.00393*90); HS, PITCH, WCU, WS, N, IRON, TURN = 9.4575e-3, 10.8575e-3, 33e-3, 55.1e-3, 40, 2.1695, 4.687
def formula(m=N, h=HS):
    x = h*math.sqrt(math.pi*F*MU/RHO*WCU/WS); a = x*(math.sinh(2*x)+math.sin(2*x))/(math.cosh(2*x)-math.cos(2*x)); b = 2*x*(math.sinh(x)-math.sin(x))/(math.cosh(x)+math.cos(x)); return a+(m*m-1)/3*b
def layers(par=1, n=10, h=HS, pitch=PITCH, m=N, shift=0.):
    """par: strips next to each other in height joined at both ends to one turn. shift: phase of the second coil side against the first, degrees. Both sides solved together. Loss over the loss at even current, in the iron length only"""
    dy = h/n; y = np.concatenate([i*pitch+dy*(np.arange(n)+.5) for i in range(m)]); K = len(y); jw = 2j*math.pi*F; w1 = WCU/2; ph = cmath.exp(1j*math.radians(shift)); g = np.repeat(np.arange(m)//par, n); t = g.max()+1
    M = -jw*MU/WS*np.maximum.outer(y, y)*dy*w1                     # a constant falls out with the free voltage of every turn
    C = np.zeros((K, t)); C[np.arange(K), g] = 1.; Z = np.zeros((K, t)); I = np.eye(K)*RHO; o = np.zeros((t, t))
    S = np.block([[M+I, M, -C, Z], [M, M+I, Z, -C], [C.T*dy*w1, Z.T, o, o], [Z.T, C.T*dy*w1, o, o]]); b = np.r_[np.zeros(2*K), np.full(t, par), np.full(t, par*ph)]; J = np.linalg.solve(S, b)[:2*K]
    return float((abs(J)**2).sum()*dy*w1/(2*m/(h*w1)))
def main():
    o = {}; a, b, c = formula(), layers(), layers(n=20); print('one phase in the slot, 40 strips one after another: formula %.3f, layers %.3f, finer %.3f' % (a, b, c)); o['check'] = dict(formula=round(a, 3), layers=round(b, 3), finer=round(c, 3)); s_ = 2*IRON/TURN
    cases = {'as drawn: two strips a turn, one above the other, joined at the ends of the coil': dict(par=2), 'all forty strips one after another, forty turns': dict(), 'eighty turns of one strip 16.5 x 4.8, 0.6 between them': dict(h=PITCH/2-.6e-3, pitch=PITCH/2, m=80, n=6)}
    for nm, k in cases.items(): s, x = layers(**k), layers(shift=60., **k); o[nm] = dict(one_phase=round(s, 2), two_phases=round(x, 2), whole_coil=round(1+((s+x)/2-1)*s_, 2)); print(nm, o[nm], flush=True)
    H.with_suffix('.json').write_text(json.dumps(o, indent=1)+'\n')
if __name__ == '__main__': main()
