"""Screws of the generator rotor that hold magnets and brake disc: loads, what is drawn, what is needed. Hand sums; N, mm.
python crew/checks/rotor_screws.py     Factors from memory of EN 1990/1993: loads 1.35, bolts 1.25. The attraction of the magnets to the rim is NOT counted: seated, it about balances the pull of the gap, but nobody has computed it.
Short circuit: 2 x rated torque is an assumption (rated before it, and about 0.8 more from the steady short-circuit current of 0.66 rated); to be replaced by a real run."""
import json, math, pathlib, sys
A = pathlib.Path(__file__).resolve().parents[2]/'analysis/generator'; pi = math.pi
def claim(f, k): return next(c['value'] for c in json.loads((A/f'results_{f}.json').read_text())['claims'] if c['id'].endswith('.'+k))
GF, GM, G = 1.35, 1.25, 9.81; AS = {10: 58., 16: 157., 20: 245., 24: 353., 36: 817.}
Ft = lambda d, fu: .9*fu*AS[d]/GM; Fv = lambda d, fu: (.6 if fu < 1000 else .5)*fu*AS[d]/GM
strip = lambda d, t, fu: .6*pi*d*t*fu/3**.5/GM                                   # thread stripped out of a plate, engaged over t
def poles():
    p = claim('machine', 'pull_mean'); grad = claim('pull', 'pull_gradient'); T = claim('magnetics', 'torque_target'); n = 400; L, rg, rm, seat = 1083.75, 5073.7, 5078.7, 5141.4
    area = 2*pi*rg/200*L; pull = (p+grad*.003)*area/1e6*GF                        # a place where the gap is 3 mm narrower
    mass = 7796e-6*7500+1107e-6*7850+349e-6*7900; weight = mass*G*GF; turn = mass*(7.56*pi/30)**2*5.11
    tang = T/(rg/1000)/n*2*GF; tilt = tang*(seat-rm)/55                           # the groove takes the push, the plate tilts about its edge
    N = pull+weight+tilt
    print(f'one module of 400: pull {pull/1e3:.1f} kN, weight {weight/1e3:.1f} ({mass:.0f} kg), turning helps {turn/1e3:.2f} (not counted), push round the shaft in a short circuit {tang/1e3:.1f} and with it {tilt/1e3:.1f} more pull: {N/1e3:.0f} kN')
    print(f'groove wall under that push: {tang/L/7.5:.1f} N/mm2')
    q = pull/area*L*0+pull/(L*129)*129                                           # N per mm of length on the base plate, 7.8 thick
    W = 129*7.8**2/6
    print(f'drawn: 516 M20 on 172 front modules, 3 each at 108, 325, 542 of 1084 mm; 28 front and all 200 rear modules have none. {N/3/1e3:.0f} kN a bolt, thread {N/3/strip(20, 6.3, 470):.2f}; base plate over the free 542 mm: {pull/L*542**2/2/W:.0f} N/mm2 of 355')
    for k in (4, 5, 6):
        s = L/k; f = N/k; print(f'{k} M16 8.8 a module ({400*k} in all), {s:.0f} apart: {f/1e3:.1f} kN, bolt {f/Ft(16, 800):.2f}, thread in the base plate (6.3 of 7.8 mm) {f/strip(16, 6.3, 470):.2f}, plate between bolts {pull/L*s*s/10/W/355:.2f}, round one bolt (yield lines) {f/(4*pi*7.8**2/4*355):.2f}')
    N3 = pull+weight+1.5*tilt; f = N3/5; print(f'the same at 3 x rated torque: {N3/1e3:.0f} kN a module, 5 M16: bolt {f/Ft(16, 800):.2f}, thread {f/strip(16, 6.3, 470):.2f}; groove wall {1.5*tang/L/7.5:.1f} N/mm2')
    f = (pull+weight)/5; print(f'keeper screws, second line if the glue of a module lets go: 5 M10 8.8 a bar, {f/1e3:.1f} kN each, screw {f/Ft(10, 800):.2f}, thread 16 mm in the rim {f/strip(10, 16, 470):.2f}; the cover of 1.2 mm on their way is not proved')
    h = p*1.35/1e6*5200/119; print(f'rim: five holes of 17.5 in 1084 mm take {5*17.5/L:.0%} of a section and {400*5*pi/4*17.5**2*119/(2*pi*5200*127*2170):.1%} of the iron; ring stress of the pull {h:.0f} N/mm2, at a hole x 3 {3*h:.0f}')
def brake():
    c = 2*.4*3*pi/4*87**2*16*GF; print(f'brake: one caliper {c/1e3:.0f} kN; one M36 of ten a segment {c/10/1e3:.0f} kN of {Fv(36, 1000)/1e3:.0f} in shear')
    f = c/2/2; print(f'joint plate: half a caliper crosses it, {f/1e3:.0f} kN on each of two M24 8.8, {f/Fv(24, 800):.2f} in shear; drawn 30 long through a plate of 36')
    Q = 3.69e6
    for seg, n in (('drawn, 10 M36 a segment', 10), ('planned, 9 a segment', 9)): print(f'lock pin {Q/1e6:.2f} MN on one segment ({seg}): shear of the M36 {Q/n/Fv(36, 1000):.2f}, friction {Q/n/(.3*.7*1000*817/GM):.2f}, neighbours not counted')
    # fitted dowels carry all of it, the bolts only clamp. Segment from 5 to 35 degrees, lock holes at 10, 20, 30, dowels midway between M36 every 3.33 degrees at r 5201
    for d, A_ in ((80, (11.667, 21.667, 28.333)), (70, (8.333, 15., 25., 31.667)), (80, (8.333, 15., 25., 31.667))):
        P = [(5201*math.sin(math.radians(a)), 5201*math.cos(math.radians(a))) for a in A_]; cx, cy = (sum(q[k] for q in P)/len(P) for k in (0, 1)); J = sum((x-cx)**2+(y-cy)**2 for x, y in P); w = 0
        for h in (10., 20., 30.):
            a = math.radians(h); hx, hy = 5044*math.sin(a), 5044*math.cos(a); fx, fy = Q*math.cos(a), -Q*math.sin(a); M = (hx-cx)*fy-(hy-cy)*fx
            w = max(w, max(math.hypot(fx/len(P)-M*(y-cy)/J, fy/len(P)+M*(x-cx)/J) for x, y in P))
        print(f'{len(A_)} dowels of {d} mm at {A_}: worst {w/1e6:.2f} MN, shear {w/(.6*900*pi/4*d*d/GM):.2f}, pressure over 85 mm {w/d/85:.0f} N/mm2; iron left beside the dowel in the rim {min(5201-5145.3, 5264.6-5201)-d/2:.0f} mm')
def chain(r=5044., e1=1.):
    """two lock pins with one hole e out of place. Factors for people's work: weight x 1.35, wind x 1.5 (as in analysis/strength/turning_line.py); 27.2 MN m is the same moment with 1.1 only"""
    S = (21.55*1.35+3.2*1.5)*1e9/r; soft, housing = .749e-6, .513e-6            # mm per N: pin on elastic beds (lock_pin there, 1 MN); housing as drawn, a beam from its foot (crew/turner.py)
    dowel = lambda F: 1.3*F*.94/3.69/(.6*900*pi/4*70**2/GM); pin = lambda F: F/3.69e6*.98
    print(f'two pins hold {S/1e6:.2f} MN together')
    for nm, k in (('housing without any give', 1/soft), ('housing as drawn', 1/(soft+housing))):
        for e in (.5, .2, .1, 0): F = S/2+k*e/2; print(f'  {nm}, {k/1e6:.2f} MN/mm a pin, e {e} mm: {F/1e6:.2f} + {(S-F)/1e6:.2f} MN; pin {pin(F):.2f}, dowel {dowel(F):.2f}')
    print(f'  one pin alone {S/1e6:.2f} MN: pin {pin(S):.2f}, dowel {dowel(S):.2f}; three blades on, wind only, x 1.5: {4.8e9/r/1e6:.2f} MN, pin {pin(4.8e9/r):.2f}')
    F = S/2+.1/soft/2; print(f'eccentric bush, {e1} mm out of centre: the pin turns it back with at most {F*e1/1e6:.1f} kN m; friction at 0.05 on r 96 holds {F*.05*96/1e6:.0f} kN m; teeth on r 130 would see {F*e1/130/1e3:.0f} kN without any friction')
poles(); brake(); chain()
def thicker():
    """the lock pin, 0.5 mm out of place, housing without give: which size, free length or steel brings it to 0.9. lock_pin is the strength owner's own function"""
    import numpy as np
    s = (A.parents[0]/'strength/turning_line.py').read_text(); ns = {'np': np}; exec(s[s.index('def lock_pin'):s.index("@kind('rotor_lock'")], ns); S = (21.55*1.35+3.2*1.5)*1e6/5.044
    for D, gap, L, fy, fu, nm in ((160, 34, 204, 650, 900, 'today'), (160, 20, 204, 650, 900, 'gap 20'), (160, 20, 218, 650, 900, 'gap 20, bush 14 longer'), (165, 34, 204, 650, 900, ''), (170, 34, 204, 650, 900, ''), (170, 20, 218, 650, 900, ''), (160, 34, 204, 550, 800, '42CrMo4 as 100 to 160'), (160, 34, 204, 700, 900, '34CrNiMo6 as 100 to 160'), (160, 34, 204, 600, 800, '34CrNiMo6 as 160 to 250'), (160, 20, 204, 700, 900, '34CrNiMo6, gap 20'), (160, 20, 218, 700, 900, '34CrNiMo6, gap 20'), (160, 20, 218, 600, 800, '34CrNiMo6 as 160 to 250, gap 20'), (160, 34, 204, 800, 1000, '30CrNiMo8 as 100 to 160, unchecked'), (160, 34, 204, 700, 900, '30CrNiMo8 as 160 to 250, unchecked')):
        go, M, pd, ph = ns['lock_pin'](1e6, D/1e3, gap=gap/1e3, L=L/1e3); F = S/2+1e6/go*.5e-3/2; W = pi*(D/1e3)**3/32
        print(f'  pin {D}, free {gap}, bush {L}, {fy}/{fu} {nm}: {F/1e6:.2f} MN, used {math.hypot(F/1e6*M/(1.5*W*fy*1e6/GM), F/(.6*fu*1e6/GM*pi/4*(D/1e3)**2)):.2f}, still elastic {F/1e6*M/W/(fy*1e6):.2f}; pressure disc {pd*F/1e12:.0f}, housing {ph*F/1e12:.0f} N/mm2')
print('lock pin, both in, one hole 0.5 mm out of place:'); thicker()
def low():
    """a rotor that hangs d lower than the housings shifts the hole at 90 one way round and the one at 270 the other: it counts twice"""
    for e in (.5, 1., 1.5, 2.): F = 3.36+2*(3.69-3.36)*e; print(f'  pin 160 of 34CrNiMo6 700/900, free 34, e {e} mm in all: {F:.2f} MN, pin {.98*650/700*F/3.69:.2f} (by yield alone), dowel {.74*F/3.69:.2f}')
low()
def edge(D=.160, t=.100, gap=.034, L=.204, bed=1e11, n=169, clear=None):
    """lock_pin of the strength owner once more, with a shape: clear(x) in m is what is ground off pin or bush at x (0 at the front face of the disc); returns a function of the force: slip of the disc, moment, pressures. Beds push only"""
    import numpy as np
    E, G_ = 2.1e11, 8.1e10; h = (t+gap+L)/n; x = np.arange(n+1)*h; N = 2*(n+1); I = pi*D**4/64; f = 12*E*I/(G_*.9*pi/4*D**2*h*h); c = E*I/h**3/(1+f)
    k = c*np.array([[12, 6*h, -12, 6*h], [6*h, (4+f)*h*h, -6*h, (2-f)*h*h], [-12, -6*h, 12, -6*h], [6*h, (2-f)*h*h, -6*h, (4+f)*h*h]]); K = np.zeros((N+1, N+1))
    for i in range(n): K[2*i:2*i+4, 2*i:2*i+4] += k
    disc, hs = x <= t+1e-9, x >= t+gap-1e-9; g = np.zeros(n+1) if clear is None else np.array([clear(v) for v in x])
    def run(F):
        on = disc.copy(); up = hs & (x < t+gap+L/2); dn = hs & ~up; side = np.where(hs, np.where(up, 1., -1.), 0.)
        for _ in range(60):
            Q = K.copy(); R = np.zeros(N+1); R[N] = F; a = 2*np.nonzero(on)[0]; Q[a, a] += bed*h; Q[a, N] -= bed*h; Q[N, a] -= bed*h; Q[N, N] += len(a)*bed*h; R[a] -= bed*h*g[on]; R[N] += bed*h*g[on].sum()
            s = np.nonzero(side)[0]; Q[2*s, 2*s] += bed*h; R[2*s] += bed*h*g[s]*side[s]; u = np.linalg.solve(Q+np.eye(N+1)*1e-3, R); w = u[0:N:2]
            new = disc & (u[N]-w-g > 0); ns = np.where(hs & (w > g), 1., np.where(hs & (w < -g), -1., 0.))
            if (new == on).all() and (ns == side).all(): break
            on, side = new, ns
        else: print('    contact did not settle: do not use the next line')
        q = np.where(on, bed*(u[N]-w-g), 0)-np.where(side != 0, bed*(w-g*side), 0); pd = bed*(u[N]-w-g)[on].max()/D; hp = np.abs(bed*(w-g*side))*(side != 0)/D
        return float(u[N]), float(np.abs(np.cumsum(np.cumsum(q))).max()*h*h), float(pd), float(hp.max()), float(q.sum()*h/F)
    return run
def crowned():
    """edge pressure of the lock pin at 3.69 MN on a pin. own: relief of the disc's bush at its edge towards the housing; hb: the same at the housing's front edge (depth, length in m)"""
    W = pi*.16**3/32
    for gap, L, own, hb in ((.034, .204, (.2e-3, .03), (.2e-3, .03)), (.034, .204, (.3e-3, .03), (.2e-3, .03)), (.034, .204, (.3e-3, .04), (.2e-3, .03)), (.020, .218, (.2e-3, .03), (.2e-3, .03)), (.020, .218, (.3e-3, .04), (.2e-3, .03))):
        b = .1+gap
        def g(x):
            if own and .1-own[1] < x <= .1+1e-9: return own[0]*((x-.1+own[1])/own[1])**2
            if hb and b-1e-9 <= x < b+hb[1]: return hb[0]*((b+hb[1]-x)/hb[1])**2
            return 0.
        r = edge(gap=gap, L=L, clear=g)(3.69e6); sh = lambda fy, fu: math.hypot(r[1]/(1.5*W*fy*1e6/GM), 3.69e6/(.6*fu*1e6/GM*pi/4*.16**2)); pd, ph = r[2]/1e6, r[3]/1e6
        print(f'  free {gap*1e3:.0f}, bush {L*1e3:.0f}, relief disc {own[0]*1e3:.1f} over {own[1]*1e3:.0f}, housing {hb[0]*1e3:.1f} over {hb[1]*1e3:.0f}: at the pin disc {pd:.0f}, housing {ph:.0f}; plate behind a disc bush of 11.5 wall {pd*160/184/472:.2f}, of 20 wall {pd*160/201/472:.2f} of 1.5 x 315; behind the sleeve (d 192) housing {ph*160/192:.0f} N/mm2; pin 30CrNiMo8 700/900 {sh(700, 900):.2f}, 700/850 {sh(700, 850):.2f}')
if 'edge' in sys.argv: crowned()
def iron(rb=100.5):
    """iron left round a bush of the lock hole with 20 mm of wall, in the planned disc: M36 every 3.333 degrees and dowels midway, both on r 5201, first lock hole at 10"""
    P = lambda r, a: (r*math.sin(math.radians(a)), r*math.cos(math.radians(a))); d = lambda p, q: math.hypot(p[0]-q[0], p[1]-q[1]); h = P(5044, 10)
    m = [6.667+3.333*i for i in range(4)]
    print(f'round a lock bush of d {2*rb:.0f}: to the nearest dowel {min(d(h, P(5201, a)) for a in (8.333, 11.667, 15))-rb-35:.0f}, to an M36 hole {min(d(h, P(5201, a)) for a in m)-rb-19.5:.0f}, to its counterbore {min(d(h, P(5201, a)) for a in m)-rb-29:.0f}, to the inside of the rim {5145.3-5044-rb:.1f}, to the outer edge of the disc {5264.6-5044-rb:.0f} at least, to a dust hole at r 4930 on the same radius {114-rb-8.5:.0f}, to the lining (outer corner r 4932.3) {5044-4932.3-rb:.0f}, to the inner brushes (from r 5154) {5154-5044-rb:.0f} mm')
iron(92.); iron()
