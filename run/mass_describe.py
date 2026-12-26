"""From the sums of run/mass.py to a machine the core can run, and to the table beside the published figures (run/mass.md)."""
import json, pathlib; import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
# Published: IEA-15-240-RWT_tabular.xlsx, sheets Nacelle Mass Properties and Blade/Tower Properties, commit 28ae083. kg
PUB = {'hub': ('Hub_System', 69006.), 'shaft and main bearings with nose': ('mb1 + mb2 + lss + nose', 48092.+13479.3+15734+10875.7), 'generator rotor with brake disc': ('generator_rotor + brake', 130349.2+24290.4),
       'stator': ('generator_stator', 238490.2), 'bedplate, floors, crane, yaw system': ('bedplate + platform + yaw', 42274.3+48672+28187.5), 'transformer, converters, cables': ('transformer + converter', 30635+11983.9), 'cooling': ('hvac', 9381.8), 'cover': ('cover', 20556.)}
WHO = {'hub': 'hub', 'bearing': 'shaft and main bearings with nose', 'genrotor': 'generator rotor with brake disc', 'stator': 'stator', 'yaw': 'bedplate, floors, crane, yaw system', 'electrical': 'transformer, converters, cables', 'cooling': 'cooling', 'cover': 'cover', 'deck': 'bedplate, floors, crane, yaw system'}
# Hub_System 69,006 kg taken apart, t: shell, pitch system, spinner. Two equations (weight; inertia 967,788 kg m2 with shell 2/3 m r2, pitch m r2, r = 3.97 m) and the spinner by the tool's own formula (1.1 to 3.5 t); shell 21.2 to 22.3, pitch 44.3 to 45.6
PUB_HUB = (22., 45., 2.)
def avg(z, y, a, b, harmonic=False):
    k = (z >= a) & (z <= b); k = k if k.any() else np.arange(len(z)) == np.argmin(abs(z-(a+b)/2)); return float(1/np.mean(1/np.maximum(y[k], 1.))) if harmonic else float(np.mean(y[k]))
def wall(z, EI, a, b, Da, Db):
    """wall of a can, m: from the drawn bending stiffness of its slices (E = 200e9) and its outside. The middle value of all slices, so that flanges, rings and the door do not count"""
    k = (z > a) & (z < b); D = np.interp(z[k], [a, b], [Da, Db]); d4 = D**4-EI[k]/200e9*64/np.pi; return float(np.median((D-np.maximum(d4, 0)**.25)/2))
def params_walls():
    """walls as cad/params.py has them now: [from, to, m] for tower and pile"""
    import ast; t = (HERE.parent/'cad/params.py').read_text(); g = lambda n: ast.literal_eval(t[t.index('[', t.index('\n'+n)):t.index(']', t.index('\n'+n))+1]); Z, T = g('TOWER_Z'), g('TOWER_T'); return [(a, b, w/1e3) for a, b, w in zip(Z, Z[1:], T)]+[(a, b, w/1e3) for a, b, w in g('PILE_T')]
def walls_agree(o, tol=.03):
    """solids against params.py: lines that differ by more than tol"""
    f = o['support_fine']; z, EI = np.array(f['z']), np.array(f['EI']); S = o['support']['rows']; X, D = [q[0] for q in S], [q[1] for q in S]; bad = []
    for a, b, w in params_walls():
        m = wall(z, EI, a, b, *np.interp([a, b], X, D))
        if abs(m/w-1) > tol: bad.append(f'{a} to {b} m: {m*1e3:.1f} mm in the solids, {w*1e3:.1f} in cad/params.py')
    return bad
def describe(ref, GR, SUB, mb, cb, sec, zb, mt, st, zt, ground):
    from mass import Sum, SH, APEX, HUBRAD, TT, MUD, FOOT, TOE, DZB
    h = zt[1]-zt[0]; o = dict(what='mass, centre, inertia and bending stiffness of the machine as drawn; written by run/mass.py. SI units. Nothing here has been built.')
    say = lambda s: dict(kg=s.m, centre=s.c.tolist(), about_shaft=s.axis(SH, APEX), about_yaw=s.axis(np.array([0, 0, 1.]), [0, 0, 0]), pitch_at_tower_top=s.axis(np.array([0, 1., 0]), [0, 0, TT]), pitch_at_own_centre=s.axis(np.array([0, 1., 0]), s.c))
    turn = Sum(); [turn.__iadd__(GR[k]) for k in GR if k in ('hub', 'generator rotor', 'shaft and inner bearing rings') or k.startswith('blade')]
    top = Sum(); [top.__iadd__(GR[k]) for k in GR if not k.startswith(('tower and', 'transition'))]
    yaw = Sum(); [yaw.__iadd__(GR[k]) for k in GR if not k.startswith(('tower', 'transition'))]
    o['groups'] = {**{k: say(v) for k, v in GR.items()}, 'everything that turns': say(turn), 'everything that yaws': say(yaw), 'rotor and nacelle together': say(top), 'on the sea bed, not carried': say(ground)}
    o['subsystems'] = {}
    for (s, g), v in SUB.items(): o['subsystems'][s] = o['subsystems'].get(s, 0)+v.m
    # blade
    A, E = np.array(ref['aero']['rows']), np.array(ref['elastic']['rows']); fr = E[:, 0]; L = A[-1, 0]; x = fr*L; m = mb.mean(0)/DZB; e = np.concatenate([[0], (x[1:]+x[:-1])/2, [L]])
    from_mass = np.array([avg(zb, m, e[i], e[i+1]) for i in range(len(x))]); w = np.gradient(x); w[0] = (x[1]-x[0])/2; w[-1] = (x[-1]-x[-2])/2; from_mass *= mb.mean(0).sum()/(from_mass*w).sum()
    a = np.where(sec[:, 0] > 0, sec[:, 0], 1); cx, cy = sec[:, 1]/a, sec[:, 2]/a; Ixx, Iyy, Ixy = sec[:, 3]-a*cx**2, sec[:, 4]-a*cy**2, sec[:, 5]-a*cx*cy; tw = np.radians(np.interp(zb, A[:, 0], A[:, 4])); c, s = np.cos(tw), np.sin(tw)
    f, g, x2 = c*c*Ixx-2*c*s*Ixy+s*s*Iyy, s*s*Ixx+2*s*c*Ixy+c*c*Iyy, c*s*(Ixx-Iyy)+(c*c-s*s)*Ixy
    ef = [avg(zb, f, e[i], e[i+1], True) for i in range(len(x))]; ee = [avg(zb, g, e[i], e[i+1], True) for i in range(len(x))]
    o['elastic'] = dict(columns=['BlFract', 'PitchAxis', 'StrcTwst', 'BMassDen', 'FlpStff', 'EdgStff'], rows=[[*E[i, :3], from_mass[i], ef[i], ee[i]] for i in range(len(x))])
    cm = cb.sum(0)/np.maximum(mb.sum(0), 1e-9)[:, None]; o['blade'] = dict(kg=mb.sum(1).tolist(), z=zb.tolist(), kg_per_m=m.tolist(), centre_x=cm[:, 0].tolist(), centre_y=cm[:, 1].tolist(), EI_flap=f.tolist(), EI_edge=g.tolist(), EI_cross=x2.tolist(), stiff_centre_x=cx.tolist(), stiff_centre_y=cy.tolist(), first_moment=[float((q*zb).sum()) for q in mb], about_root=[float((q*zb**2).sum()) for q in mb])
    # tower and pile: one step for each published interval; stiffness by the mean of its inverse, so a soft ring counts as much as it bends
    S = ref['support']['rows']; rows = []
    for p, q in zip(S[:-1], S[1:]):
        if q[0]-p[0] < .01: continue
        z0, z1 = p[0] if abs(p[0]-round(p[0])) > .0015 else round(p[0]), q[0]; k = (zt > z0) & (zt < z1); mm = float(mt[k].sum()/(k.sum()*h)); ei = avg(zt, st, z0, z1, True)
        w = 1e3*wall(zt, st, z0, z1, p[1], q[1]); rows += [[float(z0), p[1], w, mm, ei], [float(z1)-(.001 if z1 < TT-1e-6 and abs(z1-round(z1)) < 1e-9 else 0), q[1], w, mm, ei]]
    o['support'] = dict(columns=['z', 'OD', 't, mm', 'mass per metre', 'EI'], rows=rows); o['support_fine'] = dict(z=zt.tolist(), kg_per_m=(mt/h).tolist(), EI=st.tolist())
    # what the core asks for: hub at the apex, everything else on the tower top, bearings and generator rotor turning
    H = GR['hub']; N = Sum(); [N.__iadd__(GR[k]) for k in GR if not k.startswith(('blade', 'hub', 'tower and', 'transition'))]; T = np.array([0, 0, TT]); cn = N.c-T+H.m*(H.c-APEX)/N.m
    P = dict(topInertia=1.9e8, rna=3.42629e8); o['geom'] = dict(hubMass=H.m, hubIner=H.axis(SH, APEX), genIner=sum(GR[k].axis(SH, APEX) for k in ('generator rotor', 'shaft and inner bearing rings')), nacMass=N.m, nacCM=cn.tolist(), nacYIner=N.axis(np.array([0, 0, 1.]), T), yawPitchIner=N.axis(np.array([0, 1., 0]), N.c),
        topOffset=float(top.c[2]-TT), topInertia=P['topInertia']*top.axis(np.array([0, 1., 0]), top.c)/P['rna'])
    dry = lambda a, b: float(mt[(zt > a) & (zt < b)].sum()); o['support_mass'] = dict(tower=dry(FOOT, TT), water_to_foot=dry(MUD, FOOT), in_the_sea_bed=dry(TOE, MUD))
    return o
# Drawn heavier than the thing can be, each found by reading the list of full blocks of steel: (part, real weight each we would expect, kg, why). The expected weights are our judgement: assumed
FAULT = [('stator/coil_tape', 20, 'crew/stator.py', 'mica tape and resin weighed as copper (material copper_insulated, 8900).'),
 ('transition/power_box', 1500, 'crew/transition.py', 'socket box, drawn as a full block of steel'), ('cooling/fire_bottle', 90, 'crew/cooling.py', 'gas bottle, drawn full of steel'),
 ('transition/dehumidifier', 350, 'crew/transition.py', 'cabinet, full block of steel'), ('tower/dehumidifier', 350, 'crew/tower.py', 'cabinet, full block of steel'), ('transition/tool_chest', 600, 'crew/transition.py', 'chest with drawers, full block of steel'),
 ('tower/ups_body', 900, 'crew/tower.py', 'battery cabinet, full block of steel'), ('electrical/conservator', 350, 'crew/electrical.py', 'oil vessel of the transformer, drawn full of steel'), ('cooling/glycol_drum', 230, 'crew/cooling.py', 'drum of glycol, drawn full of steel'),
 ('cover/lift_stowage_box', 250, 'crew/cover.py', 'box, full block of steel'), ('cooling/expansion_tank', 60, 'crew/cooling.py', 'tank, full block of steel'), ('cover/lift_radome', 40, 'crew/cover.py', 'plastic dome of the radar, weighed as steel'), ('yaw/hpu_accumulator', 90, 'crew/yaw.py', 'pressure vessel, drawn full of steel'), ('deck/oil_drum', 60, 'crew/deck.py', 'drum, drawn full of steel'), ('deck/oil_drum_b', 60, 'crew/deck.py', 'the same')]
WHY = {'hub': 'Like with like: the published row holds shell, pitch system and spinner too. See the next table.',
 'shaft and main bearings with nose': 'Real and meant: the shaft is 3.2 m wide with a 200 mm wall, made so after our fatigue sum (analysis/shaft), in which the published wall lasts long on one fatigue curve and less than a year on others; {bearing/main_shaft} t against 15.7. Three quarters of the two published bearing rows is housing (the tool multiplies the bearing by 3.96); here the shaft itself is the housing',
 'generator rotor with brake disc': 'Real and meant: the boxed drum of analysis/generator (the published drum is softer than the pull of its magnets) adds about 14 t, and the brake ring is thicker', 'stator': '17 t of it are a fault of the weighing, tape weighed as copper (see below). Meant: the slots are full of copper, {stator/coil_copper} t, because the coil of the published optimiser would run at 500 degrees (analysis/generator/thermal.py).',
 'bedplate, floors, crane, yaw system': 'The published figure holds 48.7 t for a platform: a square cast plate 13 m wide and 40 mm thick, a rule of thumb. It has no crane. Ours: frame and yaw system {=yaw} t, floors, crane and stairs {=deck} t', 'transformer, converters, cables': 'Drawn piece by piece', 'cooling': 'Extra: pipes, skids, coolers and fire bottles are drawn; the published figure is a rule of thumb.',
 'cover': 'Extra: ribs, flanges, hatches, lift-off roof and its hoist are drawn; the published figure is a box of 20 mm glass laminate'}
def report(o):
    import re; ref = json.loads((HERE.parent/'data/reference.json').read_text()); P = o['parts']; t = lambda k: o['subsystems'][k[1:]]/1000 if k[0] == '=' else sum(v[0] for n, v in P.items() if n == k or (k == 'pitch_rings' and '/pitch_ring_' in n and v[0] > 3e3))/1000; S = {w: sum(v for k, v in o['subsystems'].items() if WHO.get(k) == w)/1000 for w in PUB}; G = o['groups']
    L = ['# What the machine in the pictures weighs', '', 'Written by `python run/mass.py` from the solids (volume x density x fill; how, is said in that file). Nothing here has been built, so nothing here was put on a scale.', 'Published: `IEA-15-240-RWT_tabular.xlsx`, commit 28ae083. The modules were built between '+min(o['built'].values())+' and '+max(o['built'].values())+' UTC.', '',
         '## Top of the tower, part by part, worst difference first', '', '| part | drawn, t | published, t | difference | why |', '|---|---|---|---|---|']
    say = lambda k: re.sub(r'{([^}]*)}', lambda m: f'{t(m[1]):.0f}' if t(m[1]) else '(no part of that name now)', WHY[k])
    for k, d in sorted(S.items(), key=lambda x: -abs(x[1]-PUB[x[0]][1]/1000)): p = PUB[k][1]/1000; L.append(f"| {k} | {d:.0f} | {p:.0f} | {d-p:+.0f} | {say(k)} |")
    E, D = np.array(ref['elastic']['rows']), np.array(o['elastic']['rows']); x = E[:, 0]*117; q = np.trapezoid; bp = [q(E[:, 3]*(x+3.97)**k, x) for k in (0, 1, 2)]; bd = [q(D[:, 3]*(x+3.97)**k, x) for k in (0, 1, 2)]; c2 = np.cos(np.radians(4))**2
    turnp = 3*bp[2]*c2+969952+1836784; sp = np.array(ref['support']['rows']); up = sp[sp[:, 0] >= 14.99]; tp = q(up[:, 3], up[:, 0])+0; wp = sp[(sp[:, 0] >= -30.001) & (sp[:, 0] <= 15.001)]; wp = q(wp[:, 3], wp[:, 0]); mp = o['support_mass']; rna = (644857+28249+69131+3*bp[0])/1e3; g = o['geom']; rd = (g['hubMass']+g['nacMass']+3*bd[0])/1e3
    H = json.loads((HERE/'hub.json').read_text()); hg = H['groups']; sh, pi, spn = PUB_HUB; hq = lambda *n: sum(v for k, v in hg.items() if k.startswith(n))/1e3
    L += ['', '## The hub, like with like', '', f"Drawn: the hub alone, weighed from the solids of {H['built']} UTC, {H['kg']/1e3:.0f} t."+('' if abs(H['kg']-o['subsystems']['hub']) < 500 else f" The row above and every load in `run/` still use {o['subsystems']['hub']/1e3:.0f} t, the hub of {o['built']['hub']} UTC."),
          'Published: one figure, 69.0 t (`Hub_System`). The source of the tool that made it (WISDEM, `drivetrainse/hub.py`) adds shell, pitch system and spinner; no other row holds any of the three. The split is ours, worked out from the published weight and inertia together with that source: computed, not published.', '',
          '| | drawn, t | published, t (split: computed) | |', '|---|---|---|---|',
          f"| shell: casting, ribs, studs, cover, ladders | {hq('casting', 'ladders'):.0f} | about {sh:.0f} | The tool sizes the shell for the torque alone, which gives about 13 mm of cast iron on a ball of 7.9 m. It checks no blade bending, no openings, no casting limit. Our wall is 70 mm, and unless `cad/params.py` names a strength sum for hub_wall it is assumed: **neither figure is a design**. For the owner of `crew/hub.py`: compute the wall, then set it |",
          f"| pitch system: bearings {hq('pitch bearings'):.0f}, stiffening plates {hq('stiffening'):.0f}, drives, brakes, locks, bolts {hq('pitch drives'):.0f} | {hq('pitch', 'stiffening'):.0f} | about {pi:.0f} | The tool takes a share of the blades' weight and of the bending at the blade root. It names no parts, so whether it means the stiffening plates cannot be told |",
          f"| spinner | {hq('spinner'):.0f} | 1 to 4 | The tool: a ball skin of 2 to 10 mm and ten brackets. Ours: sandwich panels, rings, stringers, collars |",
          f"| together | {H['kg']/1e3:.0f} | 69 | |", '',
          'Hub parts whose mesh does not close: '+(', '.join(k.split('/')[1]+f" (weight not known from the mesh; wall x surface gives {v['kg_used']:.0f} kg)" for k, v in H['open_meshes'].items()) or 'none in this build')+'.']
    L += ['', '## The moving groups', '', '| | drawn | published | |', '|---|---|---|---|']
    row = lambda n, a, b, u, f='.1f': L.append(f'| {n}, {u} | {a:{f}} | {b:{f}} | {100*(a/b-1):+.0f} % |')
    T = [('rotor and nacelle together', rd, rna, 't', '.0f'), ('hub about the shaft', g['hubIner']/1e6, .969952, 'million kg m2', '.2f'), ('generator rotor and shaft about the shaft', g['genIner']/1e6, 1.836784, 'million kg m2', '.2f'), ('everything that turns, about the shaft', G['everything that turns']['about_shaft']/1e6, turnp/1e6, 'million kg m2', '.0f'), ('nacelle without rotor, about the yaw axis', g['nacYIner']/1e6, 32.929, 'million kg m2', '.1f'),
         ('one blade', bd[0]/1e3, bp[0]/1e3, 't', '.1f'), ('one blade, weight x arm from the shaft', bd[1]/1e6, bp[1]/1e6, 'million kg m', '.2f'), ('one blade about the shaft', bd[2]/1e6, bp[2]/1e6, 'million kg m2', '.0f'), ('tower with everything in it, from 15 m up', mp['tower']/1e3, tp/1e3, 't', '.0f'), ('transition piece and pile, sea bed to 15 m', mp['water_to_foot']/1e3, wp/1e3, 't', '.0f'), ('pile in the sea bed', mp['in_the_sea_bed']/1e3, 45*14429.96/1e3, 't', '.0f')]
    for r in sorted(T, key=lambda r: -abs(r[1]/r[2]-1)): row(*r)
    (HERE/'mass_rows.json').write_text(json.dumps(dict(what='weights as drawn beside the published ones, for run/published.mjs; written by run/mass.py', kg=G['rotor and nacelle together']['kg'], rows=[[k, d, PUB[k][1]/1000, 't', say(k)] for k, d in S.items()]+[[r[0], float(r[1]), float(r[2]), r[3]] for r in T]), indent=1)+'\n')
    L += ['', f"Centre of rotor and nacelle: {G['rotor and nacelle together']['centre'][0]:.2f} m from the tower axis towards the wind (published {-7.32:.2f}), {g['topOffset']:.2f} m over the tower top (4.60). Centre of the hub group on the shaft: {(G['hub']['centre'][0]+12.0313)/np.cos(np.radians(6)):+.2f} m from the rotor apex.",
          f"What turns: hub {G['hub']['kg']/1e3:.0f} t, generator rotor {G['generator rotor']['kg']/1e3:.0f} t, shaft and inner rings {G['shaft and inner bearing rings']['kg']/1e3:.0f} t, blades 3 x {bd[0]/1e3:.1f} t. The roller cages (about 1 t) are counted with the nacelle.",
          'The published pile and tower carry 7 % on top of their steel for what is not drawn there; ours has the things themselves instead. That is why the bare pile in the sea bed is 6 % lighter here: no fault.', '', '## Faults in the drawing, for their owners', '', f"Weights in the core are as drawn, these included. Together the lines below are about {{SUM}} t too much. The expected weights are our judgement (assumed).", '', '| part | file | drawn, t | expected, t | what is wrong |', '|---|---|---|---|---|']
    tot = 0.; top = 0.; R = []
    for f in FAULT:
        if f[0] not in P: continue
        m, n = P[f[0]]; e = f[1]*n
        if m > 1.3*e: tot += m-e; top += (m-e)*(not f[0].startswith(('tower', 'transition'))); R.append((m-e, f"| {f[0].split('/')[1]}, {n} of them | `{f[2]}` | {m/1e3:.1f} | {e/1e3:.1f} | {f[3]} |"))
    for n, v in o['open_meshes'].items():
        if v['kg_used'] > 50 or v['kg_by_the_open_mesh'] > 50: R.append((1e9, f"| {n.split('/')[1]} | `crew/{n.split('/')[0]}.py` | {v['kg_by_the_open_mesh']/1e3:.1f} by its mesh | {v['kg_used']/1e3:.1f} | **the mesh does not close, so its weight is not known**; what `crew/parts_list.py` prints for it means nothing. Used here: {v['how']} |"))
    small = [n for n, v in o['open_meshes'].items() if max(v['kg_used'], v['kg_by_the_open_mesh']) <= 50]
    L += [r for _, r in sorted(R, reverse=True)]; L = [l.replace('{SUM}', f'{tot/1e3:.0f}').replace('Together the', f'{top/1e3:.0f} t of that sits on top of the tower. Together the') if '{SUM}' in l else l for l in L]
    rock = sum(v[0] for k, v in P.items() if 'scour_stone' in k)/1e3
    L += [('' if rock > 50 else '| scour_stone_1 to 6 | `crew/transition.py` | '+f"{sum(v[0] for k, v in P.items() if 'scour_stone' in k)/1e3:.1f} | {sum(v[0] for k, v in P.items() if 'scour_stone' in k)/1e3*2650/130:.0f} | rock weighed as foam (130 kg/m3). Lies on the sea bed, so the machine does not feel it |"),
          '| cap planks, blade | `crew/blade.py` | | | the carbon ends 7 m before the tip and flapwise stiffness between 5 and 31 m is down to '+f'{(D[:, 4]/E[:, 4])[2:14].min():.2f}'+' of the published one (table below): the cap or the skins are drawn thinner there than the published layup |' if (D[:, 4]/E[:, 4])[2:14].min() < .95 else '',
          '', 'Open too, but light: '+', '.join(small)+'.' if small else '', '', '## Blade, metre by metre', '', 'Stiffness from the cut layers x published modulus. Twisting stiffness: published, not computed.', '', '| from the root, m | kg/m drawn | published | flapwise stiffness, drawn / published | edgewise |', '|---|---|---|---|---|']
    L += [f'| {x[i]:.0f} | {D[i, 3]:.0f} | {E[i, 3]:.0f} | {D[i, 4]/E[i, 4]:.2f} | {D[i, 5]/E[i, 5]:.2f} |' for i in (0, 1, 3, 6, 9, 12, 16, 20, 25, 30, 35, 40, 44, 47)]
    b = o['blade']; bz = np.array(b['z']); L += ['', 'The first metre holds the steel studs, inserts and sleeves: real, and not in the published table. Near the tip edge strips, serrations, receptors and paint add a fifth: real extras.', 'Centre line of the weight, measured from the pitch axis (x towards the side the blade bends to, y towards the trailing edge), m: '+'; '.join(f"at {z} m {b['centre_x'][i]:+.2f}, {b['centre_y'][i]:+.2f}" for z in (10, 30, 50, 70, 90, 110) for i in [int(np.argmin(abs(bz-z)))])+'. The core puts the weight on the line where the lift acts.',
          '', '## Tower and pile, metre by metre', '', '| height over the sea, m | kg/m drawn | published | stiffness, drawn / published |', '|---|---|---|---|']
    s2 = o['support']['rows']
    for a in s2[::2]: k = int(np.argmin(abs(sp[:, 0]-a[0]-.001))); k2 = min(k+1, len(sp)-1); L.append(f'| {a[0]:.0f} | {a[3]:.0f} | {(sp[k, 3]+sp[k2, 3])/2:.0f} | {a[4]/((sp[k, 4]+sp[k2, 4])/2):.2f} |')
    damper = sum(v[0] for n, v in P.items() if n.startswith('tower/damper'))/1e3
    L += ['', f'The top 12 m hold the swinging damper ({damper:.0f} t). The core carries it as dead weight; what it would take out of the swing of the tower is not counted.' if damper > 1 else 'There is no damper in the tower: a design with one was tried and taken out (run/README.md says what it did).', 'Between -10 and 15 m: flanges, platforms, boat landing, cable tubes, growth. Those are real extras.']
    (HERE/'mass.md').write_text('\n'.join(l for i, l in enumerate(L) if l or (i and L[i-1]))+'\n')
