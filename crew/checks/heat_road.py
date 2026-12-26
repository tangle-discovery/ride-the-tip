"""The results in heat_road.json are withdrawn; this file now writes heat_road_2.json, not agreed yet, not for the page.
NEEDS WHAT IS NOT DRAWN: a closed space for the warm air between the drum's windows and the coolers. In the drawing the fans only stir the air inside the stator and nothing drives it through the ducts. Also bars of the blocks open for the air on half their length.
Heat of the generator at rated load and its road out, by hand, with everything the drawing has.     python crew/checks/heat_road.py     (runs anywhere, seconds)
LOSSES. Copper: ampere-turns of the field model (analysis/generator/results_magnetics.json) plus 3.2 percent for our wedges (results_wedges.json), the drawn strips, resistance at the temperature found here, crowding of the current from slot_eddy.json. Iron, magnets: analysis/generator/results_machine.json (loss figures of the sheet from the published optimiser, building factor 1.7; stray loss there is 20 percent of the iron, put into the teeth here).
ROAD. One tooth with half a slot on either side, cut in slices along the radius. Copper to tooth: tape 2.6 mm, liner 1.2, resin 0.3; along the tooth through the sheets; to the air in the ducts (24 of 8 mm, faces of the packets, heat crosses half a packet along the shaft first) and at the tooth tip; to the water tube in the yoke, one behind every tooth, r 4560, 18 x 1.5.
AIR. 24 fans of 450 mm blow the air to the front, it goes into the gap from the front and the rear end, through the ducts inwards, through the windows of the drum (six a segment as drawn, so only every fourth duct has one; the others end at the slit of 1.8 mm between iron and drum), through the coolers. Flow from fan curve against the sum of the losses of pressure.
WATER. Two pump skids, water 9 kg/s each, glycol on the roof; the generator is taken as the only load on its water, converter and transformer raise the glycol. ASSUMED, all of these: material values of tape 0.25, liner 0.14, sheets 28 along and 1.5 across, contact between tube and sheets 1000 W/m2K; fan 250 Pa standing and 1.8 m3/s free at 1,450 turns; loss factors of the air's road; water 9 kg/s a skid from pipe size at 2 m/s; wind through the roof coolers 4.5 m/s, less than half of the rated wind; 5 K in the plate exchanger; 300 kW a side from converter or transformer; outside air 40 C. Roof coolers: two a side, fins from crew/cooling.py cooler_fin: 700 strips a cooler, folded 14 times over 184 mm.
MAGNETS. As warm as the air in the gap plus their own 17 kW; they lose 0.12 percent of their strength for every K above 20 and the current grows by as much. If the published remanence is already meant for warm magnets, this counts it twice (safe side). Heat through the end turns left out (safe side). Nothing here has been built."""
import json, math, pathlib, numpy as np
H = pathlib.Path(__file__).resolve(); A = H.parents[2]/'analysis/generator'; J = lambda f: json.loads((A/f).read_text())['data']; MG, MA, W_ = J('results_magnetics.json'), J('results_machine.json'), J('results_wedges.json')['out']; ED = json.loads(H.with_name('slot_eddy.json').read_text())
R0, RS, RI, RT, LEN, N = 4.5201, 4.6132, 5.0598, 5.0687, 2.1695, 240; PK, DU, ND = .0791, .008, 24; SW = .652*math.pi/180; TURN = 4.687; NIR = MG['NI']/2**.5*W_['published']['torque']/W_['mu3']['torque']; RHO20 = 1.724e-8
CASES = {'as drawn': dict(ed=0, cu=6242., win=6, slit=1.8, fold=14), 'as drawn, coil of 80 turns': dict(ed=2, cu=80*16.5*4.83, win=6, slit=1.8, fold=14), 'the same, fins of the roof coolers 2.6 mm apart': dict(ed=2, cu=80*16.5*4.83, win=6, slit=1.8), '80 turns, slit 20 mm behind the iron': dict(ed=2, cu=80*16.5*4.83, win=6, slit=20.), '80 turns, slit 20 mm, fans twice as fast': dict(ed=2, cu=80*16.5*4.83, win=6, slit=20., fan=(1000., 3.6))}
UQ = {'cooler film': 1., 'roof wind': 1., 'other heat': 1., 'air loss': 1., 'iron loss': 1.}                   # turned one at a time to see what each assumed value does
GAP = [12.]                                                       # air gap, mm. Wave formula: at 12 the same current gives 4 percent less torque than at 10, at 11 2 percent
more = lambda: 1/(1-.02*(GAP[0]-10)); mouth = lambda: 2*(math.pi*2*5.074*(GAP[0]+.1)/1e3+.5*200*.032*.06)
def roof(heat, fold=14, rows=1, out_air=40.):
    """mean temperature of the glycol of one side, C"""
    p = 184./fold; sheet = (fold*22.7+184.)/1e3*.084*2*700*2*rows; tube = 71*1.968*.2*2*rows; dh = 2*p*21.5/(p+21.5)/1e3; w0 = 4.5*UQ['roof wind']; v = w0/.78; re = v*dh/1.8e-5; nu = max(7.5, .023*re**.8*.88)*1.25; h = nu*.028/dh; UA = h*(sheet*.85+tube); C = w0*2*2.8*1.97*1.1*1007; return out_air+heat/(C*(1-math.exp(-UA/C)))+2., UA, sheet+tube
def cooler(q, pitch, thick):
    """the twelve air coolers inside the stator: fins 1197 x 293 as in crew/stator.py, 374 mm of them a cooler, the drawn flat water passages taken as a fifth of the way. Heat passed per K, W/K; loss factor on the open area; open area m2"""
    dh = 2*(pitch-thick)/1e3; a = 12*.366*1.197*.8*(1-thick/pitch); fin = 12*(374/pitch)*2*1.197*.293*.8; v = q/a; re = v*dh/1.8e-5; nu, fr = (7.5, 96/re) if re < 2300 else (.023*re**.8*.88, .316/re**.25); return UQ['cooler film']*nu*.028/dh*fin*.8, 1.5+fr*.293/dh, a
def air2(q, slit, win=6, notch=.52, gap=None, pitch=9.6, thick=1.2):
    """the other way to the pressure the air needs, Pa: the stream is followed duct by duct from both ends of the gap, wall friction, what a slowing stream gives back, the bars of the blocks standing in the slit, each part with its own loss"""
    from scipy.optimize import brentq
    rho = 1.1; g = (gap or mouth()/2); dg = 2*(GAP[0]+.1)/1e3*1.25; ad = N*(2*math.pi*5.0/N-.0551-.0044)*DU; fw = lambda v, d: .316/max(v*d/1.8e-5, 500)**.25*1.3; h = lambda k, v: k*.5*rho*v*v; side = 2*24*4*(PK+DU)*slit*1e-3; win_ = 24*.12*.18
    zone_loss = lambda qz: h(1.5, qz/side)+h(1.5, .5*qz/(side*notch))+h(1.5, qz/win_); duct = lambda x, sink: 0. if x <= sink else ad*math.sqrt((x-sink)/(.5*rho*(3.2+.03*.45/.0147)))
    def taken(qh, p_end):                                            # what the ducts of one half take when qh enters its gap end and the space behind the windows is at p_end
        p, left = -h(1.5, qh/g), qh
        for z in range(3):
            def zone(qz):
                pp, l = p, left
                for _ in range(4): v1 = l/g; pp -= h(fw(v1, dg)*(PK+DU)/dg, v1); l2 = max(l-duct(pp, p_end+zone_loss(qz)), 0.); pp += .8*rho*(v1*v1-(l2/g)**2); l = l2
                return left-l, pp, l
            x = brentq(lambda y: zone(y)[0]-y, 0., 200.); _, p, left = zone(x)
        return qh-left
    pe = brentq(lambda x: taken(q/2, -x)-q/2+1e-4*q, 1., 1e6); UA, kc, ac = cooler(q, pitch, thick); return pe+h(kc, q/ac)+h(1.5, q/(24*math.pi*.216**2))
def air(win, slit, fan=(250., 1.8), pitch=9.6, thick=1.2):
    """flow m3/s, share of ducts that carry it. Loss factors times half rho v squared, areas in m2"""
    p0, q0 = fan; gap = mouth(); wn = win*24; tooth = lambda n: n*N*(2*math.pi*5.0/N-.0551-.0044)*DU; yoke = 2*(RS-R0)*DU+.18*DU; around = .6*slit*1e-3
    if slit < 5: n = win; coll = wn*(yoke+around)                  # only the ducts over a window, and what creeps to it through the slit
    else: n = ND; coll = wn*around
    par = [(1.8, gap), (2.2, tooth(n)), (1.8, coll), (1.8, wn*.12*.18), (3., 12*.366*1.197*.8), (1.5, 24*math.pi*.216**2)]; q = 10.
    for _ in range(30): UA, kc, ac = cooler(q, pitch, thick); par[4] = (kc, ac); k = sum(c/a**2 for c, a in par)*.5*1.1*UQ['air loss']; q = .5*q+.5*math.sqrt(p0/(k+p0/(24*q0)**2)); return q, n, tooth(n), dict(flow_m3_s=round(q, 1), pressure_Pa=round(k*q*q), fan_kW=round(k*q**3/.55/1e3), UA=UA, ducts=n, **{f'speed_{nm}': round(q/a, 1) for nm, (c, a) in zip(('gap', 'duct', 'behind the iron', 'window'), par)})
def solve(ed, cu, win, slit, fan=(250., 1.8), fold=71, rows=1, water=9., contact=1000., out_air=40., share=1., raw=False, pitch=9.6, thick=1.2, speed=1., M=60):
    f = [v['whole_coil'] for k, v in ED.items() if k != 'check'][ed]; q, n, a, info = air(win, slit, fan, pitch, thick); UAc = info['UA']; Qf = info['fan_kW']*1e3; v = q/a; dh = 2*DU*.92; hd = .023*(v*dh/1.8e-5)**.8*.7**.4*1.25*.028/dh; hd = 1/(1/hd+PK/2/3/1.5); mc = q*1.1*1007/N
    edge = np.linspace(R0, RT, M+1); r = (edge[1:]+edge[:-1])/2; dr = edge[1]-edge[0]; pit = 2*math.pi*r/N; slot = (r > RS) & (r < RI); wt = np.where(slot, pit-SW*r, pit); wt = np.where(r >= RI, pit*.75, wt); area = wt*LEN*.96*ND*PK/LEN
    fs = .21*speed; sp = (4*fs+fs**2)/(4*.21+.21**2); fe = MA['losses']['iron']*UQ['iron loss']*sp; st = MA['losses']['stray']*sp; vt = (area*dr)[r > RS].sum(); vy = (area*dr)[r <= RS].sum(); ft = 1.64**2*vt/(1.64**2*vt+.87**2*vy); qi = np.where(r > RS, (fe*ft+st)/N*area*dr/vt, fe*(1-ft)/N*area*dr/vy); ns = slot.sum(); Uc = 1/(2.6e-3/.25+1.2e-3/.14+.3e-3/.2); gl = Uc*2*LEN*dr
    hot, tw, tair = 110., 55., 60.; tb = int(np.argmin(abs(r-4.560)))
    for _ in range(60):
        rho = RHO20*(1+.00393*(hot-20)); dc = NIR**2*rho*TURN/(cu*1e-6); ext = speed**2*(f-1)*dc*(RHO20*(1+.00393*90)/rho)**2; pc = dc+ext; qc = pc*(2*LEN/TURN)            # what arises in the end turns leaves there, copper there about as warm
        tm = tair+MA['losses']['magnets']/(200*.127*LEN*45.); ni = NIR*more()*share/(1-.0012*(tm-20)); dc = dc*(ni/NIR)**2; ext = ext*(ni/NIR)**2; pc = dc+ext; qc = pc*(2*LEN/TURN); vel = 2*water/(N/2)/(985*math.pi*.0075**2); hw = .023*(vel*985*.015/5e-4)**.8*3.2**.4*.64/.015; Rw = 1/(hw*math.pi*.015)+math.log(18/15)/(2*math.pi*15)+1/(contact*math.pi*.018)+math.log(45/9)/(2*math.pi*28); gw = LEN/Rw
        K = np.zeros((2*M, 2*M)); b = np.zeros(2*M); ad = 2*n*wt*dr                                             # tooth i, copper M+i
        for i in range(M):
            K[i, i] += 1e-9; b[i] += qi[i]
            if i: g = 28.*(area[i]+area[i-1])/2/dr; K[i, i] += g; K[i-1, i-1] += g; K[i, i-1] -= g; K[i-1, i] -= g
            if slot[i]: K[i, i] += gl; K[M+i, M+i] += gl; K[i, M+i] -= gl; K[M+i, i] -= gl; b[M+i] += qc/ns
            else: K[M+i, M+i] = 1.
        for i in range(M-1):
            if slot[i] and slot[i+1]: g = 2*.0165*LEN/(dr/.25*.12+1e-9); K[M+i, M+i] += g; K[M+i+1, M+i+1] += g; K[M+i, M+i+1] -= g; K[M+i+1, M+i] -= g
        Ta = np.full(M, tair)
        for __ in range(25):
            K2, b2 = K.copy(), b.copy(); gd = hd*ad; K2[range(M), range(M)] += gd; b2[:M] += gd*Ta; K2[M-1, M-1] += 40.*pit[-1]*LEN; b2[M-1] += 40.*pit[-1]*LEN*Ta[-1]; K2[tb, tb] += gw; b2[tb] += gw*tw; T = np.linalg.solve(K2, b2); qa = gd*(T[:M]-Ta); new = np.empty(M); t = tair
            for i in range(M-1, -1, -1): t = t+qa[i]/mc/2; new[i] = t; t += qa[i]/mc/2
            if abs(new-Ta).max() < .02: break
            Ta = .5*Ta+.5*new
        Qw = gw*(T[tb]-tw)*N; Qa = (qa.sum()+40.*pit[-1]*LEN*(T[M-1]-Ta[-1]))*N; Qe = (pc-qc)*N; Qk = Qa+Qe+Qf; tot = Qw+Qk; side = tot/2+3e5*share*speed*UQ['other heat']; gly, UA, fa = roof(side, fold, rows, out_air); cold = gly-side/9/3700/2+5; tw_n = cold+Qw/2/(2*water)/4180+Qk/(2*water)/4180; ta_n = cold+2+Qk/(2*water)/4180/2+Qk/(q*1.1*1007)*(1/(1-math.exp(-UAc/(q*1.1*1007)))-1); hn = float(T[M:][slot].max())
        if abs(hn-hot)+abs(tw_n-tw)+abs(ta_n-tair) < .05: break
        hot += .4*(min(hn, 2500)-hot); tw += .5*(tw_n-tw); tair += .5*(ta_n-tair)
    if raw: return dict(r=r, T=T, Ta=Ta, hd=hd, n=n, tw=tw, contact=contact, hw=hw, qt=qi[-20]/(area[-20]*dr), qi=qi, area=area, dr=dr, qc=qc, tair=tair, M=M)
    return dict(kW=dict(copper_plain=round(dc*N/1e3), copper_crowding=round(ext*N/1e3), iron=round(fe/1e3), stray=round(st/1e3)), air=info, film_duct=round(hd), kW_to_water_in_iron=round(Qw/1e3), kW_to_air_coolers=round(Qk/1e3), glycol_C=round(gly), roof_fins_m2_a_side=round(fa), water_C=round(tw), magnets_C=round(tm), current_more=round(ni/(MG['NI']/2**.5), 3), air_into_the_gap_C=round(tair), air_leaving_the_iron_C=round(float(Ta[0])), hottest_copper_C=round(hot), copper_mean_C=round(float(T[M:][slot].mean())), tooth_tip_C=round(float(T[M-2])), yoke_C=round(float(T[tb])))
def field(k, h=.012):
    """the other road: the same tooth, slots, insulation and tube as a plane field (NGSolve), copper strips conducting across and hardly along the radius; air temperature, water temperature and losses taken from the slices"""
    import ngsolve as ng; from netgen.occ import WorkPlane, OCCGeometry, Glue
    q = solve(raw=True, **k); p = lambda r_, a: (r_*math.sin(a), r_*math.cos(a)); ha = math.pi/N; se = SW/2
    def poly(P, nm, mh):
        if sum(a_[0]*b_[1]-b_[0]*a_[1] for a_, b_ in zip(P, P[1:]+P[:1])) < 0: P = P[::-1]
        w_ = WorkPlane().MoveTo(*P[0]); [w_.LineTo(*x_) for x_ in P[1:]]; f = w_.Close().Face(); f.faces.name = nm; f.faces.maxh = mh; return f
    t0 = ha-se; body = poly([p(R0, -ha), p(RT, -ha), p(RT, ha), p(R0, ha)], 'iron', h); parts = []
    for s_ in (1, -1):
        w = lambda d, r_: s_*(t0+d/r_); st = lambda d0, d1, nm, mh: poly([p(RS, w(d0, RS)), p(RI, w(d0, RI)), p(RI, w(d1, RI)), p(RS, w(d1, RS))], nm, mh)
        parts += [st(0., .004, 'ins', .004), st(.004, .0205, 'cu', .006), poly([p(RS, w(.0205, RS)), p(RI, w(.0205, RI)), p(RI, s_*ha), p(RS, s_*ha)], 'rest', h)]
    tube = WorkPlane().MoveTo(0, 4.560).Circle(.009).Face()
    for e in tube.edges: e.name = 'tube'
    body = body-tube
    for f in parts: body = body-f
    body.faces.name = 'iron'; m = ng.Mesh(OCCGeometry(Glue([body]+parts), dim=2).GenerateMesh(maxh=h)); V = ng.H1(m, order=3); u, v = V.TnT(); fill = .96*ND*PK/LEN; rr = ng.sqrt(ng.x**2+ng.y**2); iron = m.Materials('iron'); cu = m.Materials('cu')
    er = ng.CF((ng.x, ng.y))/rr; et = ng.CF((ng.y, -ng.x))/rr; gu, gv = ng.grad(u), ng.grad(v); a = ng.BilinearForm(V); f = ng.LinearForm(V); a += 28*fill*gu*gv*ng.dx(definedon=iron); a += .195*gu*gv*ng.dx(definedon=m.Materials('ins')); a += .2*gu*gv*ng.dx(definedon=m.Materials('rest')); a += (2.2*(gu*er)*(gv*er)+300*(gu*et)*(gv*et))*ng.dx(definedon=cu)
    sp = np.polynomial.Polynomial.fit(q['r'], q['Ta'], 7).convert(domain=[-1, 1]); c = np.polynomial.Polynomial.fit(q['r']-4.8, q['Ta'], 7).convert().coef; Ta = sum(float(c_)*(rr-4.8)**i for i, c_ in enumerate(c)); s_ = q['hd']*2*q['n']/LEN; a += s_*u*v*ng.dx(definedon=iron); f += s_*Ta*v*ng.dx(definedon=iron)
    Rt = 1/(q['hw']*math.pi*.015)+math.log(18/15)/(2*math.pi*15)+1/(q['contact']*math.pi*.018); ht = 1/Rt/(2*math.pi*.009); a += ht*u*v*ng.ds('tube'); f += ht*q['tw']*v*ng.ds('tube'); Ac = ng.Integrate(1, m, definedon=cu); f += q['qc']/LEN/Ac*v*ng.dx(definedon=cu)
    tooth = q['r'] > RS; At = ng.Integrate(ng.IfPos(rr-RS, 1, 0), m, definedon=iron, order=8); Ay = ng.Integrate(ng.IfPos(rr-RS, 0, 1), m, definedon=iron, order=8); f += ng.IfPos(rr-RS, float(q['qi'][tooth].sum()/LEN/At), float(q['qi'][~tooth].sum()/LEN/Ay))*v*ng.dx(definedon=iron, bonus_intorder=4)
    a.Assemble(); f.Assemble(); T = ng.GridFunction(V); T.vec.data = a.mat.Inverse(V.FreeDofs())*f.vec; hot = max(T(m(*p(r_, t0+.012/r_))) for r_ in np.linspace(RS+.004, RI-.004, 80)); return round(float(hot)), round(float(q['T'][q['M']:].max())), m.ne
def main():
    j = dict(ed=2, cu=80*16.5*4.83, win=6, slit=20., rows=2, pitch=3.2, thick=.5); o = {}; WORK = '80 turns, 20 mm, closed air space, radial fans, fine fins, roof two deep'
    L = {WORK+' (fans 1100 Pa, 2.2 m3/s)': dict(j, fan=(1100., 2.2)), 'the same, fans 1500 Pa, 2.6 m3/s': dict(j, fan=(1500., 2.6)), 'the same, air coolers as drawn': dict(j, fan=(1100., 2.2), pitch=9.6, thick=1.2), 'the same, roof coolers one deep, fins 2.6 apart': dict(j, fan=(1100., 2.2), rows=1), 'the same, water 14 kg/s a side': dict(j, fan=(1100., 2.2), water=14.)}; CASES.clear(); CASES.update(L); main_ = list(L)[0]
    def limits(k, add_):
        lo, hi, l2, h2 = .2, 1.2, -30., 45.
        for _ in range(9): x = (lo+hi)/2; lo, hi = (x, hi) if 0 < solve(**{**k, 'share': x})['hottest_copper_C'] < 140-add_ else (lo, x); y = (l2+h2)/2; l2, h2 = (y, h2) if 0 < solve(**{**k, 'out_air': y})['hottest_copper_C'] < 140-add_ else (l2, y)
        return dict(torque_share_at_40_C=round(lo, 2), full_torque_up_to_outside_C=round(l2))
    GAP[0] = 10.; q10 = solve(**L[main_]); c10 = field(L[main_])[:2]; o['for comparison, gap 10'] = {**q10, 'current_more': float(q10['current_more']), 'second_sum_hottest_copper_C': c10[0], **limits(L[main_], c10[0]-c10[1])}; GAP[0] = 12.
    for nm, k in CASES.items():
        q = solve(**k); q['current_more'] = float(q['current_more']); a_ = q['air']; a_['UA'] = round(a_['UA']/1e3, 1); c = field(k)[:2]; q['second_sum_hottest_copper_C'] = c[0]
        a_['pressure_by_the_second_way_Pa'] = {f'open share of the bars {n_}': round(air2(a_['flow_m3_s'], k['slit'], notch=n_, pitch=k['pitch'], thick=k['thick'])) for n_ in (.52, .1)}; q.update(limits(k, c[0]-c[1])); q['add'] = c[0]-c[1]; o[nm] = q; print(nm, json.dumps(q), flush=True)
    P0 = 15e6/.957; pw = {}
    for out in (o[main_]['full_torque_up_to_outside_C'], 20, 10, 0):
        q = solve(**{**CASES[main_], 'out_air': float(out)}); l = sum(q['kW'].values())+MA['losses']['magnets']/1e3+MA['losses']['bearing_and_seal']/1e3; pw[f'outside {out} C'] = dict(losses_kW=round(l), at_the_terminals_MW=round(P0/1e6-l/1e3, 2), less_fans_MW=round(P0/1e6-l/1e3-q['air']['fan_kW']/1e3, 2), efficiency_with_fans=round(1-(l+q['air']['fan_kW'])*1e3/P0, 4))
    o['power at full torque, shaft 15.67 MW'] = pw; print(json.dumps(pw, indent=1))
    k = CASES[main_]; w = {}
    for what, v in (('roof wind', .75), ('other heat', 1.25), ('cooler film', .75), ('air loss', 1.25), ('iron loss', 1.25)): UQ[what] = v; w[what+' a quarter worse'] = [solve(**k)['hottest_copper_C']+o[main_]['add'], limits(k, o[main_]['add'])['torque_share_at_40_C']]; UQ[what] = 1.
    for what, d in (('water flow', dict(water=6.75)), ('contact of tube and sheets', dict(contact=750.)), ('fan pressure', dict(fan=(825., 2.2)))): w[what+' a quarter worse'] = [solve(**{**k, **d})['hottest_copper_C']+o[main_]['add'], limits({**k, **d}, o[main_]['add'])['torque_share_at_40_C']]
    for a_ in w: UQ[a_] = 1.
    for what, v in (('roof wind', .75), ('other heat', 1.25), ('cooler film', .75), ('air loss', 1.25), ('iron loss', 1.25)): UQ[what] = v
    kk = {**k, 'water': 6.75, 'contact': 750., 'fan': (825., 2.2)}; w['all of them together'] = [solve(**kk)['hottest_copper_C']+o[main_]['add'], limits(kk, o[main_]['add'])['torque_share_at_40_C']]
    for what in ('roof wind', 'other heat', 'cooler film', 'air loss', 'iron loss'): UQ[what] = 1.
    o['hottest copper C and torque share at 40 C outside if a value is a quarter worse'] = w; print(json.dumps(w, indent=1)); o = {'state': 'gap 12; cures decided 24 December but not drawn: cooling not proven. Fan: one point from a search listing, curve and room before stall not shown', **o}
    H.with_name('heat_road_2.json').write_text(json.dumps(o, indent=1)+'\n')
if __name__ == '__main__': main()
