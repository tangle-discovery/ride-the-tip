"""Sums by hand: lifting brackets of a tower section, magnets on the wall, the free length of the sea cable, the lift of the whole tower, and a cure tried for the cable. Closed formulas, a second on one processor.
python hand_sums.py             uses the drawn weights kept in results_hand_sums.json
python hand_sums.py DRAWN       weighs the sections anew from the folder of the drawn tower (the one with parts.json)
Every input is written as (value, unit, kind, source). kind: drawn, computed (elsewhere here), published (source named), extract (read only from the listing of a search, page refused), memory, assumed."""
import json, math, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(H.parents[1]/'cad'), str(H.parents[1]/'crew')]
import params, support
G = 9.81; OUT = H/'results_hand_sums.json'; R = {}; INP = {}; P = params.make(); TRY = [float(x) for x in sys.argv[sys.argv.index('walls')+1].split(',')] if 'walls' in sys.argv else None; Z, OD, T = P.tower_z, P.tower_od, TRY or P.tower_t          # python hand_sums.py walls 45.5,42.4,... : looks ahead with other walls, writes nothing
def I(k, v, unit, kind, src): INP[k] = [v, unit, kind, src]; return v
def say(k, v, unit='', limit=None): R[k] = round(float(v), 4); print(f'  {k:66s} {v:10.3g} {unit:7s}'+(f' of {limit:8.4g}  {v/limit:6.2f}' if limit else '')); return v
STA = (0, 2, 4, 7, 10)          # breakpoints of the wall where a section ends
def weigh(d):
    """kg in each section: wall from the released table, everything else from the drawn solids by the height of their middle; the studs of the lower joint are left out, they go in after the lift"""
    import numpy as np, lib, layout; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    d = pathlib.Path(d); J = [Z[i]/1e3 for i in STA]; m = [0.]*4
    for i in range(10): m[next(s for s in range(4) if i < STA[s+1])] += sum(math.pi*(D-T[i])*T[i] for D in OD[i:i+2])/2*(Z[i+1]-Z[i])*7.85e-6
    wall = list(m)
    for p in json.loads((d/'parts.json').read_text()):
        if p['name'].startswith(('tower_shell', 'tower_stud', 'tower_nut', 'tower_washer', 'stair_')): continue
        z = np.load(d/(p['name']+'.npz')); V, F = z['V'].astype(float), z['F'].astype(int); u, i = np.unique(np.round(V, 5), axis=0, return_inverse=True); g = i.ravel()[F]
        k, l = connected_components(coo_matrix((np.ones(2*len(g)), (np.r_[g[:, 0], g[:, 0]], np.r_[g[:, 1], g[:, 2]])), shape=(len(u),)*2)); q = V[F]; v = np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2]))/6; l = l[g[:, 0]]
        w = np.bincount(l, v, k); C = np.stack([np.bincount(l, v*q.sum(1)[:, a]/4, k) for a in range(3)], 1)/np.where(abs(w) > 1e-15, w, 1)[:, None]
        for M in np.array(p['matrices'], float).reshape(-1, 4, 4):
            for h, b in zip((C@M[:3, :3].T+M[:3, 3])[:, 2], w): m[min(3, max(0, int(np.searchsorted(J, h))-1))] += b*lib.MATERIALS[p['material']][0]*p['fill']
    return dict(wall=wall, all=m)
AS = {48: 1473., 64: 2676., 72: 3460.}          # stress area of the thread, mm2: M72 with pitch 6
def row(n, p, EJ, GA, kb):
    """shares of n bolts in a row, p apart, under a plate that is pulled in its middle: beam on springs; and the bending in the middle for a pull of 1"""
    import numpy as np; m = n//2; x = [i*p for i in range(1, m+1)]; f = lambda a, b: min(a, b)**2*(3*max(a, b)-min(a, b))/6/EJ+min(a, b)/GA          # half the plate, held in the middle, forces at a and b
    A = np.zeros((m+2, m+2)); r = np.zeros(m+2)          # unknown: forces of the bolts on one side, force of the middle bolt, lift of the middle
    for i in range(m): A[i, :m] = [f(x[i], q) for q in x]; A[i, i] += 1/kb; A[i, m+1] = -1
    A[m, m] = 1/kb; A[m, m+1] = -1; A[m+1, :m] = 2; A[m+1, m] = 1; r[m+1] = 1; q = np.linalg.solve(A, r); return q[m], q[:m], float(sum(a*c for a, c in zip(q[:m], x)))
def lifting(W):
    print('1. LIFTING A TOWER SECTION, four brackets on its upper flange, for tilting two more on the lower one; a tool, not drawn. The earlier sketch had three bolts 8.8 a bracket and failed, 1.93 in tilting')
    more = I('weld, paint, gear not drawn or drawn hollow', 1.03, '-', 'assumed', 'three parts in a hundred on the drawn weight'); dyn = I('dynamic factor of the lift', 1.3, '-', 'assumed', 'on the high side for this weight, as far as rules are known from memory'); cog = I('middle of the weight off the middle', 1.1, '-', 'assumed', 'cabinets, door and floors stand to one side')
    sk = I('uneven sharing of the brackets, usual', 1.25, '-', 'memory', 'DNV rules for lifting, slings of slightly unequal length; not checked in the text'); gf = I('partial factor on the load', 1.35, '-', 'memory', 'EN 1990'); gl = I('extra factor for lifting points', 1.3, '-', 'extract', 'DNV rules of 1996, consequence factor for lifting gear')
    NB = I('bolts in a bracket, sections from below', [5, 5, 5, 7], '-', 'assumed', 'chosen here; seven on the top section, whose holes are only for M48'); hb = I('foot plate of the bracket, thick', 120., 'mm', 'assumed', 'chosen here; 2.5 bolt diameters wide'); hr = I('two ribs along it, one on each side of the nuts, high', 200., 'mm', 'assumed', 'chosen here; each 0.4 bolt diameters thick')
    fy = I('yield, bracket S355 of 100 to 150 mm', 295., 'MPa', 'memory', 'EN 10025-2'); ff = I('yield, forged flange', 295., 'MPa', 'memory', 'S355 forging of that thickness'); fub = I('bolt 10.9, tensile', 1000., 'MPa', 'memory', 'ISO 898-1; not preloaded'); g2 = 1.25; pr = I('prying of the plate', 1.1, '-', 'assumed', 'pull stands over the row of bolts'); eye = I('eye above the flange', 220., 'mm', 'assumed', 'chosen here'); worst = {}
    for s in range(4):
        m = W['all'][s]*more; f = support.flange_dims(P, OD[STA[s+1]], T[STA[s+1]-1], Z[STA[s+1]])
        if s == 3: f = dict(f, rb=3150., ri=OD[-1]/2-420, h=170.)          # the top flange as drawn in crew/tower.py
        nb = NB[s]; d, n, rb, h, t = f['d'], f['n'], f['rb'], f['h'], f['neck']; p = 2*math.pi*rb/n; pull = m*G*dyn*cog/4; Ft, Fv = .9*fub*AS[d]/g2, .5*fub*AS[d]/g2
        w, r2 = 2.5*d, .8*d; hole = d+6; A1, A2 = (w-hole)*hb, r2*hr; yc = (A1*hb/2+A2*(hb+hr/2))/(A1+A2); J = (w-hole)*hb**3/12+A1*(yc-hb/2)**2+r2*hr**3/12+A2*(hb+hr/2-yc)**2; Wm = J/max(yc, hb+hr-yc)
        mid, side_, mo = row(nb, p, 210e3*J, 81e3*(w*hb+r2*hr)/1.2, 210e3*AS[d]/(h+hb+.8*d)); print(f' section {s+1}, {Z[STA[s]]/1e3:.0f} to {Z[STA[s+1]]/1e3:.0f} m: {m/1e3:.0f} t (wall {W["wall"][s]/1e3:.0f}); holes for M{d}, {p:.0f} mm apart, bracket {nb*p:.0f} long and {w:.0f} wide')
        for nm, F1, nl in (('usual sharing', pull*sk, 4), ('two of four carry all', pull*2, 2)):
            F = F1*gf*gl; q = f'{s+1}, {nm}: '; say(q+'pull on a bracket, no safety factor', F1/1e3, 'kN'); a = say(q+f'middle bolt M{d} 10.9, takes {mid:.2f} of it', F*mid*pr/1e3, 'kN', Ft/1e3)/(Ft/1e3); b = say(q+'foot plate with ribs, bending', F*mo/Wm, 'MPa', fy)/fy
            e = OD[STA[s+1]]/2-t/2-rb; Tq = F*e; wf = OD[STA[s+1]]/2-f['ri']-hole; x, y = max(wf, h), min(wf, h); bw, tw = Tq/(wf*h*h/6), Tq/2/(.21*x*y*y); far = .5/math.sin(math.pi/nl); at = .5/math.tan(math.pi/nl)          # ring pulled by nl equal couples: bending mid way and at the couple, twist half a couple; the wall's help left out
            c = say(q+'flange ring alone, bending mid way', far*bw, 'MPa', ff)/ff; v = say(q+'flange ring alone, bending and twist at the bracket', math.sqrt((at*bw)**2+3*tw*tw), 'MPa', ff)/ff; say(q+'wall under the bracket, pull', F/(t*(nb*p+2*h)), 'MPa', 345.); worst[nm] = max(worst.get(nm, 0), a, b, c, v)
        # tilting up: the section lies, half its weight at each end on the two brackets at the sides, the pull goes along the row of bolts
        V = pull*sk*gf*gl; end = V*eye*(nb//2)/(2*p*sum(i*i for i in range(1, nb//2+1))); fa = say(f'{s+1}, tilting: end bolt, pull and shear together', end/(1.4*Ft)+V/nb/Fv, '-', 1.); worst['tilting'] = max(worst.get('tilting', 0), fa)
    for k, v in worst.items(): say(f'highest share, {k}', v, '-', 1.)
def magnets():
    print('2. MAGNETS ON THE WALL, 40 mm across, 9.8 high, two to a box')
    pull = I('pull of one, bare thick plate', 510., 'N', 'extract', 'supermagnete CSN-40, 40 x 8 mm, 52 kg'); side = I('sideways force of one', 101., 'N', 'extract', 'same page, about 10 kg'); gap = I('paint and dirt under it', .4, 'mm', 'assumed', 'coat inside the tower'); at2 = I('pull left at 2 mm', 10/52, '-', 'extract', 'same page, about 10 kg')
    k = at2**(gap/2); N, S = pull*k, side*k; a = I('sway of the tower top', 2.02*1.1, 'm/s2', 'computed', 'top_motion.json, hardest case, a tenth more'); dep = .05; say('left through the paint', k, '-'); say('pull of one', N, 'N'); say('sideways force of one', S, 'N')
    def use(m, n, h, a=a): w = m*math.hypot(G, a)/n; o = m*a/n+m*math.hypot(G, a)*dep/h*(1 if n > 1 else 2); return w/S+o/N          # sliding and pulling off added; the middle of the box stands 50 mm from the wall
    B = dict(telephone=(3., .172), emergency_light=(4., .212), junction_box=(2.5, .112), socket_box=(2.3, .132), loudspeaker=(3., .132), light_control_box=(1.5, .09), remote_box=(5., .272))          # kg assumed, higher than drawn or like a bought one; magnets apart, m, drawn
    for b, (m, h) in B.items(): I('weight of '+b, m, 'kg', 'assumed', 'like a bought one'); say(f'{b}, {m} kg: both hold', use(m, 2, h), '-', 1.); say(f'{b}: one has let go', use(m, 1, h), '-', 1.)
    say('heaviest box that two hold with a factor of 2', next(m/100 for m in range(2000, 0, -1) if use(m/100, 2, .13) <= .5), 'kg'); say('a box of 15.3 kg (the loudspeaker as once drawn, solid)', use(15.3, 2, .132), '-', 1.)
    m = 4.; w = m*G; A = math.pi/4*9; f = I('stainless wire, tensile', 500., 'MPa', 'memory', '1.4401, soft'); say('both let go: box swings on its wire 3 mm, three times its weight', 3*w, 'N', f*A); sl = I('slack of the wire', .05, 'm', 'assumed', 'drawn taut'); say('  a jerk after that slack: work to take', w*sl, 'J', .1*f*A*.5)          # wire 0.5 m, stretched by a tenth
    say('ladder foot, four magnets: a person leaning sideways with 300 N', 300., 'N', 4*S)
def cable():
    print('3. SEA CABLE, free from the sleeve in the pile to the rock')
    D = .16; w_air = I('weight of the cable in air', 36.2, 'kg/m', 'extract', 'Prysmian leaflet of 66 kV array cables, wet design, 800 mm2 aluminium, 163 mm; dry design 183 mm 57.9 kg/m'); rho = 1025.; w = (w_air-rho*math.pi/4*D*D)*G; dep = P.water_depth/1e3 if hasattr(P, 'water_depth') else 30.
    y0, y1 = -25., -29.42; Rb = 4.; c = (y0-y1)/math.sin(math.pi/4); L = c-Rb*math.tan(math.pi/8)+Rb*math.pi/4-1.4; I('free length', L, 'm', 'drawn', 'crew/transition.py: hole at -25 m, 45 degrees, bend of 4 m onto the rock, less 1.4 m of sleeve'); say('free length', L, 'm'); say('weight in water', w, 'N/m')
    rmin = I('tightest bend allowed', 15*D, 'm', 'memory', '15 times the diameter, common for armoured cables; a maker must say'); EIs = [I('bending stiffness, soft', 5e3, 'N m2', 'assumed', 'no measured value found; armour slipping'), I('bending stiffness, stiff', 20e3, 'N m2', 'assumed', 'armour sticking')]
    cd, cm = I('drag', 1.2, '-', 'memory', 'rough cylinder'), I('inertia', 2., '-', 'memory', 'cylinder far from a wall'); r = [5., 5.+L*.7]; amp = 1+sum((5./(5.+x*(r[1]-5)/20))**2 for x in range(21))/21; I('faster beside the pile, mean over the length', amp, '-', 'computed', 'smooth flow round a cylinder, waves square to the cable; ceiling')
    seas = dict(design=(1.86*10.1, 13.), ceiling=(.78*dep, 14.4)); I('highest wave, design storm', 1.86*10.1, 'm', 'computed', 'sea of 10.1 m, analysis/CHANGES.md; 1.86 times'); I('highest wave, ceiling', .78*dep, 'm', 'computed', 'sea of 16.5 m cannot stand in 30 m of water: highest single wave 0.78 times the depth'); cur = I('current near the bed in a storm', .5, 'm/s', 'assumed', 'no site')
    per = (w_air+rho*math.pi/4*D*D)          # with the water that swings along
    def u(Hw, Tw):
        om = 2*math.pi/Tw; k = om*om/G
        for _ in range(200): k = .5*(k+om*om/G/math.tanh(k*dep))
        return math.pi*Hw/Tw*math.cosh(k*(dep-27.2))/math.sinh(k*dep)
    for nm, (Hw, Tw) in seas.items():
        for am in (1., amp):
            v = u(Hw, Tw)*am+cur; q = max(.5*rho*cd*D*v*v, rho*cm*math.pi/4*D*D*u(Hw, Tw)*am*2*math.pi/Tw); t = f'{nm} storm, {"beside the pile" if am > 1 else "open water"}: '; say(t+'water', v, 'm/s'); say(t+'push', q, 'N/m')
            for EI in EIs: M = q*L*L/8; say(t+f'bend radius as a beam, stiffness {EI/1e3:.0f} kN m2; {rmin:.1f} m needed', EI/M, 'm')          # one end held in the sleeve, the other lying on rock
            say(t+'cable on bare rock: push against friction 0.6 of its weight', q, 'N/m', .6*w)
    print('  shaking by eddies, every day'); f = [2.454*math.sqrt(EI/(per*L**4)) for EI in EIs]
    for EI, x in zip(EIs, f): say(f'own beat, stiffness {EI/1e3:.0f} kN m2', x, 'Hz'); say('  water speed at which eddies beat with it: from', 4*x*D, 'm/s'); say('  to about', 8*x*D, 'm/s')
    for EI in EIs: say(f'its own weight alone, stiffness {EI/1e3:.0f} kN m2: bend radius', EI/(w*math.cos(math.pi/4)*L*L/8), 'm')
def whole_tower(W):
    print('4. THE WHOLE TOWER IN ONE LIFT onto the transition piece: held at the top flange')
    I('the four sections and their three joints', sum(W['all'])*1.03+9.6e3, 'kg', 'drawn', 'as in sum 1, studs of three joints about 9.6 t added'); m = INP['the four sections and their three joints'][0]; F = m*G*1.3*1.1; U = F*1.35*1.3; Ft = .9*1000*AS[48]/1.25; say('whole tower: weight', m/1e3, 't')
    say('whole tower: four brackets of five M48 10.9, a bolt', U*1.25/4*row5()*1.1/1e3, 'kN', Ft/1e3); un = I('uneven sharing between the bolts of a clamp ring', 1.5, '-', 'assumed', 'ring stiff against the flange'); say('whole tower: clamp ring on all 144 holes, a bolt M48 10.9', U/144*un*1.1/1e3, 'kN', Ft/1e3)
    e = OD[-1]/2-T[-1]/2-3150.; w = 420.-54; say('whole tower: top flange with a clamp ring, bending', U*e/(2*math.pi)/(w*170**2/6), 'MPa', 295.); say('whole tower: wall under the top flange, pull', U/(math.pi*OD[-1]*T[-1]), 'MPa', 345.)
    # the clamp ring itself, a tool: a closed ring on ne eyes, pulled down evenly along its middle line; eyes and bolts stand on the same radius
    m2 = I('whole tower with the thicker walls proposed', 1.22e6, 'kg', 'computed', 'this file, walls 45.5,42.4,40,38,38,38,38,37,34,33'); ne = I('eyes of the clamp ring', 8, '-', 'assumed', 'chosen here; slings in pairs over rockers'); wr, hr = I('clamp ring, wide', 380., 'mm', 'assumed', 'chosen here, radius 2,960 to 3,340'), I('clamp ring, high', 300., 'mm', 'assumed', 'chosen here')
    fr = I('yield, ring S355 of 250 mm or more', 265., 'MPa', 'memory', 'EN 10025-2, falls with thickness'); own = 2*math.pi*3150*wr*hr*7.85e-6; U2 = (m2+own)*G*1.3*1.1*1.35*1.3*1.25; q = U2*3150/(2*math.pi); a_ = math.pi/ne; Ms, Mm = q*(1-a_/math.tan(a_)), q*(a_/math.sin(a_)-1); Tw = max(q*abs(a_*i/100-a_*math.sin(a_*i/100)/math.sin(a_)) for i in range(101)); wn_ = wr-54
    say('clamp ring: weight without eyes', own/1e3, 't'); sg = say('clamp ring: bending at an eye', Ms/(wn_*hr**2/6), 'MPa', fr); say('clamp ring: bending mid way', Mm/(wn_*hr**2/6), 'MPa', fr); tt = say('clamp ring: twist, highest', Tw/(.21*max(wn_, hr)*min(wn_, hr)**2), 'MPa', fr/math.sqrt(3)); sh = say('clamp ring: shear beside an eye', 1.5*U2/ne/2/(wn_*hr), 'MPa', fr/math.sqrt(3)); say('clamp ring: all three at once, as if at one place', math.sqrt(sg**2+3*(tt+sh)**2), 'MPa', fr)
    q4 = U2/1.25*3150/(2*math.pi)*(1-math.pi/4); say('clamp ring: if only four of the eight eyes carry', q4/(wn_*hr**2/6), 'MPa', fr); say('clamp ring: pull on an eye, no safety factor', U2/ne/1.35/1.3/1e3, 'kN')
    # raised from lying, held at both ends: a beam with the weight of each section spread evenly
    z = [Z[i]/1e3 for i in STA]; g = [W['all'][i]*1.03*G/(z[i+1]-z[i]) for i in range(4)]; L = z[4]-z[0]; top = sum(q*(b-a)*((a+b)/2-z[0]) for q, a, b in zip(g, z, z[1:]))/L; best = (0, 0, 0)
    for i in range(1, 200):
        x = z[4]-L*i/200; M = top*(z[4]-x)-sum(q*max(0, b-max(a, x))*((b+max(a, x))/2-x) for q, a, b in zip(g, z, z[1:])); k = max(j for j in range(10) if Z[j]/1e3 <= x); D = OD[k]+(OD[k+1]-OD[k])*(x*1e3-Z[k])/(Z[k+1]-Z[k]); best = max(best, (M*1.3*1.35*1e3/(math.pi*(D/2-T[k]/2)**2*T[k]), x, M/1e6))
    lim = I('stress at which the wall buckled in our run, 106 m', 183e9/(math.pi*(6909/2-16)**2*32), 'MPa', 'computed', 'top_motion.json: 183 MN m at 106 m; other heights are taken alike, which is rough'); say(f'whole tower: raised from lying at its two ends (not planned, it stands from the quay on), worst at {best[1]:.0f} m', best[0], 'MPa', lim)
def row5():
    d = 48.; p = 2*math.pi*3150/144; w, r2 = 2.5*d, .8*d; A1, A2 = (w-54)*120, r2*200; yc = (A1*60+A2*220)/(A1+A2); J = (w-54)*120**3/12+A1*(yc-60)**2+r2*200**3/12+A2*(220-yc)**2; return row(5, p, 210e3*J, 81e3*(w*120+r2*200)/1.2, 210e3*AS[48]/(170+120+.8*d))[0]
def cure():
    print('5. CURE TRIED FOR THE SEA CABLE: rock heaped up to over the hole, a hose of cast half shells')
    rho = 1025.; dl = I('rock against water, less one', 2650/rho-1, '-', 'memory', 'rock 2,650 kg/m3'); a, b = R['design storm, open water: water'], R['design storm, beside the pile: water']; I('largest stone of the drawn scour bed, edge of a cube', .69, 'm', 'drawn', 'scour_stone_4, 0.87 t'); have = .69
    for nm, v in (('open water', a), ('beside the pile', b)):
        for C, w in ((1.2, 'stones wedged in'), (.86, 'stones lying loose')): d = v*v/(2*G*dl*C*C); say(f'heap, {nm}, Isbash, {w}: stone', d, 'm', have); say(f'heap, {nm}, Isbash, {w}: weight of it', 2.65*math.pi/6*d**3, 't')
        # Shields with the wave friction of Soulsby: tau = rho/2 fw u2, fw = 0.237 (A/ks)^-0.52 but at most 0.3 (rough bed, large stones), ks = 2.5 d; still when tau < 0.045 (rock-water) g d; on a slope of 1 in 2 that is less
        A = a*13/2/math.pi; d = .5
        for _ in range(300): d = .5*(d+.5*rho*min(.3, .237*(A/(2.5*d))**-.52)*v*v/(.045*rho*dl*G))
        say(f'heap, {nm}, Shields and Soulsby, flat bed: stone', d, 'm', have); k = math.cos(math.atan(.5))*(1-.5/math.tan(math.radians(42)))
        for _ in range(300): d = .5*(d+.5*rho*min(.3, .237*(A/(2.5*d))**-.52)*v*v/(.045*k*rho*dl*G))
        say(f'heap, {nm}, Shields and Soulsby, side of 1 in 2: stone', d, 'm', have)
    I('formulas for the stones', 0, '-', 'memory', 'Isbash, constants 1.20 and 0.86, steady flow; Shields 0.045 with the wave friction of Soulsby; rule of De Vos for stones that may move a little holds for flat layers, not for a heap, and its figures were not at hand')
    Do, Di, L = .36, .28, INP['free length'][0]; rb = I('bend at which the shells lock', 3., 'm', 'assumed', 'chosen here, over the 2.4 m needed'); I('shells, outside and inside', Do, 'm', 'assumed', 'chosen here: 0.36 and 0.28, cast iron 40 thick, 0.3 m long'); say('hose: turn of one shell on the next when locked', math.degrees(.3/rb), 'deg')
    fe = I('cast iron of the shells, allowed', 200., 'MPa', 'assumed', 'ductile iron, yield about 320, factor 1.6'); Wm = math.pi/32*(Do**4-Di**4)/Do; own = math.pi/4*(Do**2-Di**2)*(7100-rho)*G+R['weight in water']
    for nm, v in (('design storm', b), ('ceiling storm', R['ceiling storm, beside the pile: water'])):
        q = .5*rho*1.2*Do*v*v; M = q*L*L/2; say(f'hose, {nm}: push', q, 'N/m'); say(f'hose, {nm}: shells, one end free, bending', M/Wm/1e6, 'MPa', fe); lip = M/(.8*Do); say(f'hose, {nm}: lips of a joint, shear', lip/(.25*math.pi*Do*.025)/1e6, 'MPa', .58*fe)
        say(f'hose, {nm}: moment that the hole in the pile must take', M/1e3, 'kN m'); say(f'hose, {nm}: force on the edge of the hole, two points 0.4 m apart', M/.4/1e3, 'kN'); say(f'hose, {nm}: on bare rock, push against friction 0.6 of its weight', q, 'N/m', .6*own)
    say('cable drawn in: hole 416 wide, sleeve 260, air on each side', (416-260)/2, 'mm'); say('cable drawn in: a hose of 360 stays outside, air it would have', (416-360)/2, 'mm')
if __name__ == '__main__':
    W = weigh(sys.argv[1]) if len(sys.argv) > 1 and not TRY else json.loads(OUT.read_text())['weights_kg']
    if TRY:
        for s_ in range(4): w = sum(sum(math.pi*(D-T[i])*T[i] for D in OD[i:i+2])/2*(Z[i+1]-Z[i])*7.85e-6 for i in range(STA[s_], STA[s_+1])); W['all'][s_] += w-W['wall'][s_]; W['wall'][s_] = w
    lifting(W); magnets(); cable(); whole_tower(W); cure(); TRY or OUT.write_text(json.dumps(dict(weights_kg=W, inputs=INP, results=R), indent=1)+'\n'); print('INPUTS'); [print(f'  {k:46s} {str(v[0])[:9]:>9s} {v[1]:6s} {v[2]:9s} {v[3]}') for k, v in INP.items()]
