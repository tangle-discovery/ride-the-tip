"""The assembly order of the whole machine: python crew/order.py [bench=hub,nacelle] [show=20]   -> crew/order.json, crew/order_blocked.md
Nothing here has been built. This file holds the story, step by step, in plain words, and says which pieces arrive in which step; a planner then puts the pieces of one step into a row that works on the solids
(big part first, its screws after it) by taking the bench apart from the last piece to the first. crew/order_check.py proves the result and does not trust this file.
order.json: {"benches": {id: what}, "steps": [step, ...] in the order in which things happen, "exchange": [step, ...] a blade is taken out at sea and put back}
  step: id, bench, title, do, tool, who, fixed, holds; joins: a finished bench that arrives as one body, with its way; runs: [[kind, numbers, way, extra], ...] in the order of arrival
  numbers: "0-9,12" pieces of that kind, number = copy x solids + solid. way: the way OUT, in the frame of the kind (its matrix in parts.json): [[x, y, z, length], ...], length 0 = to the open; if the last length is not 0, the way ends in the room: the piece, small enough for the hands of one or two people, has free space all round there and is carried on; [x, y, z, degrees, "turn"]: a turn about that axis through the middle of its box; the piece arrives along the same line backwards.
  extra: {"unit": n} put together on a small bench of its own first, then moved as one body: [["@unit", "n", way, {}]]; {"soft": reason} not judged; {"blocked": 1} no way was found
Benches can be planned one at a time; the others stay as they are in order.json."""
from order_engine import *
import faulthandler, signal; faulthandler.register(signal.SIGUSR1)      # kill -USR1 shows where a long plan is
# ======================================================================== the story
SH = np.array(json.load(open(OUT/'now/closed/frames.json'))['nacelle_shaft']) if (OUT/'now/closed/frames.json').exists() else np.array([[.9945218953682733, 0, .1045284632676535, -12.0313], [0, 1, 0, 0], [-.1045284632676535, 0, .9945218953682733, 150], [0, 0, 0, 1]])
SHAFT = (SH[:3, 3]*1000, SH[:3, :3].T); AXIS = SHAFT[1][0]           # hub centre; the shaft axis, pointing to the rear
JOINT = [15000, 41000, 67000, 106000, 144386]                       # flange faces of the tower
inz = lambda a, b: lambda A, I: (A.lo[I, 2] >= a-60) & (A.hi[I, 2] <= b+60) & (A.C[I, 2] >= a-(1e9 if a == JOINT[0] else 0)) & (A.C[I, 2] < b+(1e9 if b == JOINT[-1] else 0))      # 60 mm over a joint are allowed, but the middle decides: a small bolt just above a joint belongs to the section above
mid = lambda a, b: lambda A, I: (A.C[I, 2] >= a) & (A.C[I, 2] < b)
fr = lambda f: lambda A, I: A.frame[I] == f
def beside(kind, r):
    """pieces whose middle lies within r mm of the middle of a piece of that kind"""
    def f(A, I): Q = A.C[A.pieces(kind)]; return np.array([len(Q) > 0 and bool((np.linalg.norm(Q-A.C[i], axis=1) < r).any()) for i in I], bool)
    return f
def upper(A, I):
    """root inserts that lie in the suction half of a blade: its middle is nearer to that shell than to the other one"""
    from scipy.spatial import cKDTree
    out = np.zeros(len(I), bool); V = lambda i: A.V[A.vo[A.ib[i]]:A.vo[A.ib[i]+1]].astype(float)@A.R[i].T+A.T[i]; fr = np.array(A.frame)
    for f in np.unique(fr[I]):
        J = np.flatnonzero(fr[I] == f); C = A.C[I[J]]; T = []; Q = A.R[I[J[0]]][:, :2]      # seen along the blade: an insert and the plug in it fall on the same side
        for h in ('ps', 'ss'): v = np.concatenate([V(j) for j in A.pieces(f'blade.shell_{h}') if fr[j] == f]); T.append(cKDTree(v[((v > C.min(0)-900) & (v < C.max(0)+900)).all(1)]@Q))
        ca, cb = (t.query(C@Q)[0] for t in T); out[J] = cb < ca
    return out
def ang(k):                                                          # the side of the hub on which blade k sits: by the direction of its root from the hub centre
    return lambda A, I: np.argmax((A.C[I]-SHAFT[0]) @ BLADE.T, 1) == k-1
FF = json.load(open(OUT/'now/closed/frames.json')) if (OUT/'now/closed/frames.json').exists() else {}
BLADE = np.array([np.array(FF[f'blade_axis_{k}'])[:3, 2] for k in (1, 2, 3)]) if FF else np.eye(3)
BENCH, STEPS, EXCHANGE = {}, [], []
BUILT = {f'{f.parent.parent.name}.{p["name"]}': p['what'] for f in sorted((OUT/'mod').glob('*/closed/parts.json')) for p in json.loads(f.read_text())}
# shapes that are being drawn anew: the story follows what is built, so it is right before and after, and nobody edits it on the day
DAMPER = any(k.startswith('tower.damper_') for k in BUILT); BELOW = 'from below' in BUILT.get('yaw.yaw_ring_bolt', ''); DOWELS = 'genrotor.brake_dowel' in BUILT; HANG = 'tower.floor_hanger' in BUILT; CLAMP = 'bearing.inner_clamp_ring_1' in BUILT      # CLAMP: a clamp ring in four quarters holds the front bearing, no locknut
#      # HANG: the floors of the tower hang from the ring flanges, nothing is welded to its wall
def bench(i, what): BENCH[i] = what
def S(i, b, title, do, tool, who, fixed, holds, take=(), join=(), way=None, first=False, packs=()): STEPS.append(dict(packs=list(packs), id=i, bench=b, title=title, do=do, tool=tool, who=who, fixed=fixed, holds=holds, take=[t if isinstance(t, tuple) else (t, None) for t in take], join=list(join), way=way, first=first))
UPW, DNW = (0, 0, 1), (0, 0, -1)

# ------------------------------------------------------------------------ the pile and what is under water
bench('pile', 'steel yard: the monopile, rolled, welded and coated')
S('pile-1', 'pile', 'Weld the pile', 'Plates are rolled to rings, each ring is closed by its long seams, and ring after ring is welded to the next on turning rollers. The machined flange comes last.', 'plate rolls, submerged-arc welding tractor, turning rollers, 600 t yard crane', 'one welder outside on the platform of the tractor, one inside, both away from the rollers', 'butt welds through the full plate, ultrasonically tested', 'each ring lies on the rollers and is held to the next by tack welds and strong-backs', ['transition:^pile_', ('transition:^(girth_weld|seam_weld)', lambda A, I: A.C[I, 2] < 4990)])
S('pile-2', 'pile', 'Pads, stubs and marks on the wall', 'What sits on the wall below the flange joint is welded, glued or painted on in the yard: the lower stubs for the boat landing, pads of its ladder, eyes, height scale, rust coupons.', 'yard crane, welding set, templates', 'welders and painters on a stage beside the pile', 'welds, glue and paint', 'magnets and tack welds', [('transition:^(stub_wall_half|stub_pad|ladder_bracket_pad|stub_weld|stub_flange$|d_ring|tide_|height_reflector|corrosion|stub_rib)', lambda A, I: (A.C[I, 2] < 4990) & ~((np.hypot(A.C[I, 0], A.C[I, 1]) > 5520) & np.array([bool(re.search('stub_(flange|weld)', x)) for x in A.kinds])[A.k[I]]))], first=True)
# ------------------------------------------------------------------------ the transition piece
bench('tp', 'steel yard: the transition piece, standing upright, with everything on it that can be fitted on land')
S('tp-1', 'tp', 'Lower half of the shell', 'The foot flange and two of the four rolled rings are welded to each other.', 'turning rollers, welding tractor, yard crane', 'welders inside and outside, nobody under the hanging ring', 'butt welds', 'strong-backs and tack welds', ['transition:^(transition_piece_can_[12]$|tp_flange_foot)', ('transition:^(girth_weld|seam_weld)', lambda A, I: A.C[I, 2] < 9900)])
S('tp-1b', 'tp', 'Working deck', 'The two longest beams of the working deck are 9.62 m long, and the opening of the head flange is 9.27 m wide. So the deck goes in now, level, while the shell is open at its full width: seats, beams, cross members, edge angles, plates. With the head flange on, each of the six beams can still come out: lifted 15 cm, moved 60 cm to the middle, tilted by 25 degrees and drawn up. That was tried past the shell, the deck below and the seats, with plates, cross members and all that stands above taken away. Under the standing tower the opening is closed, and no way out is known: then a beam would have to be cut. That is open.', 'yard crane, torque wrench', 'two fitters in a lifting platform inside, nobody below the load', 'seats welded to the wall, beams bolted, plates screwed', 'each beam lies on its two seats before it is bolted', ['transition:^(deck2_)'])
S('tp-1d', 'tp', 'Vent pipes', 'The two long vent pipes are let down through the working deck while the shell is still open above it; their collars slide on. The middle and the upper length come with their sleeves and clips on them and go over the length below.', 'hall crane, chain hoist', 'two fitters on the working deck', 'collars on the deck', 'the crane holds a pipe until its collar is bolted', ['transition:^vent_(pipe_(in|out|sleeve|clip)|deck_collar)'], packs=[('transition:^vent_pipe_(in|out)_(middle|upper)$', 'transition:^vent_pipe_(sleeve|clip)$')])
S('tp-1c', 'tp', 'Upper half of the shell', 'The two upper rings with the head flange, welded to each other before, come down onto the lower half; the last girth weld is made with the deck below covered by welding blankets.', 'yard crane, welding tractor', 'welders on the working deck and on a stage outside', 'butt welds', 'strong-backs and tack welds', ['transition:^(transition_piece_can|tp_flange)', 'transition:^(girth_weld|seam_weld)'])
bench('landing', 'steel yard: the boat landing, two fender tubes with the ladder between them')
S('landing-1', 'landing', 'Boat landing', 'Two fender tubes with their stubs, and the ladder with its brackets between them, are welded and bolted together lying on trestles.', 'yard crane, welding set, torque wrench', 'two welders, two fitters', 'welds; ladder brackets bolted', 'trestles', ['transition:^(fender_|stub_fender_half|stub_sleeve|sleeve_weld|landing_ladder|ladder_rung|ladder_stile|rung_weld|ladder_bracket(?!_pad))', ('transition:^stub_(flange$|weld)', lambda A, I: np.hypot(A.C[I, 0], A.C[I, 1]) > 5520)], first=True)
S('tp-2', 'tp', 'Inside, floor by floor', 'Everything inside goes in through the open top, from the bottom up: each deck with its seats, beams, plates and rails, then what stands on it and hangs on the wall beside it (coupling cabinet for 66 kV, wall cabinets, dehumidifier, racks, trays, lamps, chain hoist), then the next deck. Cables that stay inside are laid and clamped.', 'yard crane through the open top flange, chain hoist, torque wrench', 'two fitters and two electricians on the deck below, tied to the wall; nobody inside while a load hangs over the opening, one signaller at the top flange', 'bolts through seats and welded pads', 'a beam lies on its two seats, a cabinet on its plinth; wall parts hang on their top bolts', ['transition:^(deck\\d|hanger|well_|inner_ladder|inner_ledge|hoist_|coupling_|cable_rack|core_clamp|fibre_cable|splice_|earth_bar|earth_lead|riser_|wall_|ring_tray|tray_cable|air_duct|inside_|first_aid|tool_chest|spare_stud|tensioner|extinguisher_strap|cable_plug|dehumidifier|vent_|gas_|monitor_|breaker_pole|current_transformer|relay_|protection_relay|drive_|trip_lead|remote_)'])
S('tp-4', 'tp', 'Working platform', 'Pads, beams and knee braces go round the shell, then the edge beams, grating, posts and rails.', 'yard crane, two lifting platforms, torque wrench', 'fitters in the lifting platforms outside the swing of the beam', 'beams bolted to wall pads, pads welded', 'the crane holds each beam until two of its four bolts are in', ['transition:^(platform_beam|beam_|knee_brace|brace_|platform_chord|chord_|platform_rim|rim_|drip_edge|toe_plate|grating_|rail_|flood_|load_gate|gate_chain|under_lamp|davit_column|davit_bracket|davit_kick|davit_flange_rib|air_vent|drain_nozzle|tie_down)'])
S('tp-5', 'tp', 'Stubs, upper ladder and rest platform', 'The upper stubs for the boat landing are welded to the shell. Rest platform, upper ladder and cage follow.', 'yard crane, lifting platform, torque wrench', 'two fitters in the lifting platform, one signaller', 'welds and bolts', 'the crane holds each piece until two bolts are in', ['transition:^(fender|stub_|sleeve_weld|landing_|ladder_|rung_weld|fall_wire|srl_|rest_|upper_|cage_|grab_handle|hatch_|trunnion|d_ring|height_reflector|mooring_|boat_hook)'])
S('tp-6', 'tp', 'Davit crane and platform equipment', 'The davit goes onto its column: slewing ring, filled with its balls on the bench, turntable, boom, ram, winch, rope. Lanterns, fog signals, cabinets, name boards and stores follow.', 'yard crane, torque wrench', 'two fitters on the platform, tied to the rail', 'bolts; slewing ring with 16 pretensioned bolts', 'the boom lies in the crane sling until its pin is home', ['transition:^(davit|slew_|boom_|lantern|fog_|name_board|board_letter|reflector|conduit|cable_loop|laydown_|load_|power_box|life_ring|extinguisher|rope_coil|camera_|loudspeaker|rescue_|corrosion)'], packs=['transition:^slew_(ring_|ball$|seal$)'])
S('tp-7', 'tp', 'Paint, letters and signs', 'Letters, scales and signs go on, last of all in the yard.', 'stencils, spray gun, hand tools', 'painter in the lifting platform', 'paint; signs with screws', 'nothing hangs loose', ['transition:^(letter_|tide_|bonding_|joint_earth|guide_pin)', ('transition:.', lambda A, I: A.C[I, 2] > 5000)])
# ------------------------------------------------------------------------ tower sections
bench('t1', 'tower works: section 1 (z 15.0 to 41.0 m) with door, cabinets and lift station'); bench('t2', 'tower works: section 2 (z 41 to 67 m)'); bench('t3', 'tower works: section 3 (z 67 to 106 m)'); bench('t4', 'tower works: section 4 (z 106 to 144.4 m) with '+('damper, ' if DAMPER else '')+'cable loop')
bench('tower', 'quay at the base harbour: the four sections stand on each other on a frame, one complete tower')
LAST = re.compile(r'tower\.gate_conduit'); last = lambda A, I, b: np.array([bool(LAST.match(k)) for k in A.kinds])[A.k[I]] & (A.hi[I, 2] > b)      # a conduit of a gate that stands 130 mm out over the flange goes in last
ROD = re.compile(r'tower\.floor_rod(_coupler)?(_front|_window_\d)?$'); rod = lambda A, I: np.array([bool(ROD.match(k)) for k in A.kinds])[A.k[I]]      # the long rods of a lower floor pass the plates of the floor above and end under the flange: they go up from below through those plates, so they come with the floor above
PIPE = re.compile(r'tower\.(lamp_rail|lamp_conduit|smoke_pipe|air_duct(_length_\d+)?|cable_rack_rail|aux_tray)(_front|_window_\d)?$'); pipe = lambda A, I: np.array([bool(PIPE.match(k)) for k in A.kinds])[A.k[I]]     # these stand up through the floor above; its plates come down over them
for k in (1, 2, 3, 4):
    a, b = JOINT[k-1], JOINT[k]; z = inz(a, b)
    S(f't{k}-1', f't{k}', f'Weld and coat section {k}', 'Cans are rolled, closed by a long seam and welded to each other; a forged flange closes each end. '+(('The door frame is welded in, then' if k == 1 else 'Nothing else is welded to the wall; then') if HANG else 'Pads, bosses'+(' and the door frame' if k == 1 else '')+' are welded on, then')+' the shell is blasted and painted.', 'plate rolls, welding tractor, turning rollers', 'welders inside and outside', 'butt welds', 'strong-backs and tack welds', [('tower:^(tower_shell|tower_weld|tower_flange_\\d_(upper|lower)|tower_top_flange|door_frame|door_weld|earth_boss|lifting_pad|damper_wall_eye|yaw_strap_boss)', z)])
    LV = [v-450 for v in {1: (16230, 20430, 39620), 2: (53830, 65620), 3: (85830, 104620), 4: (124830, 129830, 141960) if DAMPER else (124830, 141960)}[k]]     # under the shoes of each floor
    if HANG: LV = [v-620 for v in {1: (16400, 20600, 39790), 2: (60000, 65790), 3: (89000, 104790), 4: (125000, 142126)}[k]]       # under the beams, cross beams and rubber blocks of each floor
    Z_ = [a-60, *LV[1:], b+60] if k == 1 else [a-60, *LV, b+60]
    for j in range(len(Z_)-1):
        S(f't{k}-{j+2}', f't{k}', f'Section {k}: floor {j+1 if k == 1 else j} and the wall above it' if j or k == 1 else f'Section {k}: the wall below its first floor', 'The section stands upright. '+('The crane holds the beams, joined to a frame, until their posts or hangers are bolted to the flange; rubber blocks are screwed out against the wall; then plates,' if HANG else 'Shoes on the wall, beams, plates,')+' kick plates and hatch, then everything that stands on this floor or hangs on the wall above it, up to the next floor; pipes and rails that pass the next floor already stand, its plates come down over them. Beams longer than the opening of the upper flange come in tilted.'+(' The long rods for this floor come only with the floor above; until then it hangs on four chain hoists of 5 t from the upper flange, and nobody stands under it (hoists not drawn; 3.9 t each if only two carry, by hand for the floor at 60 m; what they hang on at the flange is not calculated).' if HANG and k > 1 and j == 1 else ' When the plates lie, the long rods of the floor below are pushed up from below through their holes, length by length, and joined by couplers; only then do its chain hoists come off.' if HANG and k > 1 and j == 2 else '')+{(1, 0): ' Here also the cabinets and the dehumidifier.', **({(4, 2): ' Here the damper with its rods, plates and oil dampers.'} if DAMPER else {})}.get((k, j), ''), 'hall crane through the open upper end, chain hoist, torque wrench', 'two or three fitters on the floor below, tied to the ladder rail; nobody under a hanging load, one signaller at the upper flange', 'posts, hangers and rods screwed into tapped holes of the flanges, plates screwed to the beams; on the wall only magnets, which carry nothing heavy' if HANG else 'shoes bolted to welded pads, plates screwed to the beams, everything else bolted to bosses or to the floor', ('the crane carries the floor frame until every hanger has its bolts' if HANG else 'a beam lies in its two shoes')+', a plate on its beams, a cabinet on its plinth'+('; damper plates lie on props until the rod nuts are on' if DAMPER and k == 4 else ''), [('tower:.', lambda A, I, a=Z_[j], b=Z_[j+1], z=z, end=b, LV=LV, top=j == len(Z_)-2: z(A, I) & ~last(A, I, end) & np.where(rod(A, I), top, np.where(pipe(A, I), (A.lo[I, 2] >= a) & (A.lo[I, 2] < b), (A.C[I, 2] >= a) & (A.C[I, 2] < b) & ~np.any([(A.lo[I, 2] < v+250) & (A.hi[I, 2] > v+700) for v in LV], axis=0))))])
    S(f't{k}-9', f't{k}', f'Section {k}: what runs through its floors', 'Ladder lengths, fall-arrest rail, ducts, racks and conduits that pass a floor are let down from above through its openings.', 'hall crane, chain hoist, torque wrench', 'one fitter on each floor, tied to the wall; signaller at the upper flange', 'brackets on the ring flanges' if HANG else 'struts and clamps on the bosses of the wall', 'the crane holds a ladder length until two struts are bolted', [('tower:.', z), ('tower:^gate_conduit', mid(a, b))])
FL = lambda k: f'tower:^(tower_(stud|washer|nut|torque_mark|bolt_number|flange_sealant|joint_coat|flange_shim|bond_strap|bond_bolt|band_outside|band_bolt)_{k}|flange_sensor_(box|gland|lead|wire)_{k})' if k else 'tower:^(tower_(stud|washer|nut|torque_mark|bolt_number|flange_sealant|joint_coat|flange_shim|bond_strap|bond_bolt|band_outside|band_bolt)_0)'
LIFT = {0: ('350', 'M72', 'five'), 1: ('275', 'M64', 'five'), 2: ('280', 'M64', 'five'), 3: ('231', 'M48', 'seven')}      # sections from the bottom up, analysis/strength/hand_sums.py
S('tower-1', 'tower', 'Section 1 stands on the quay frame', 'The first section, about '+LIFT[0][0]+' t, is set on the frame on the quay; it hangs on brackets like the others, each held by '+LIFT[0][2]+' '+LIFT[0][1]+' bolts 10.9. The joints 1 to 3 are made on land: they are dry, a crane is at hand and there is no waiting for calm sea. Only the joint at z = 15 m stays for the sea. The tower then travels upright and is lifted in one piece.', 'crawler crane, 1200 t (assumed)', 'four riggers at the guide ropes, 10 m from the load', 'clamps of the quay frame', 'the crane holds it until the clamps are shut', join=[('t1', None)])
for k in (1, 2, 3):
    S(f'tower-{2*k}', 'tower', f'Section {k+1} onto section {k}', 'The section, about '+LIFT[k][0]+' t, hangs on four brackets, each held by '+LIFT[k][2]+' '+LIFT[k][1]+' bolts 10.9 in neighbouring stud holes of its upper flange, where the studs are not in yet. The rigging must even out the pull between the four: if two carry everything, the bolts are overloaded. For tilting it up two more brackets sat on the lower flange, and at each end the two brackets stood at the sides of the lying section, so that the pull ran along their row of bolts. (Brackets not drawn; bolts, foot plates and flange calculated by hand; eyes, shackles, welds and how the lying section goes oval are not calculated.) It comes down from above over the guide pins, flange on flange; then the brackets come off.', 'crawler crane with two hooks', 'two riggers on the top platform of the lower section, hands off the flange; one signaller', 'nothing yet: it stands on the flange by its weight', 'the crane keeps a tenth of the weight until 24 studs are drawn (number assumed)', join=[(f't{k+1}', (UPW, 0))])
    S(f'tower-{2*k+1}', 'tower', f'Bolt joint {k}', 'Studs are pushed up from below, washers and nuts go on at both ends, and the studs are stretched in three rounds, crosswise. Shims fill what gapes. Earth straps, marks and the outside band follow.', 'hydraulic stud tensioner on a chain hoist, feeler gauge', 'three fitters inside on the flange platform, 1.2 m below the joint', 'tensioned studs', 'a stud hangs on its upper nut until the lower nut is on', [FL(k)], first=True)
S('tower-8', 'tower', 'Everything that runs through the joints', 'What is longer than one section goes in when the tower is whole: ladder pieces and ducts across the joints, lift ropes, guide wires, the lift car, the door of the lift at the joint at 106 m, the 66 kV cables with their free loop. The rescue bags at that joint are hung up only now, they would be in the way of the studs.', 'winch at the top platform, cable rollers, hand tools', 'two people on every platform that the cable passes; one at the winch', 'cable clamps every 1.2 m; ropes with springs and wedge sockets', 'the cable hangs in its pulling stocking until the clamps are shut', ['tower:.'])
# ------------------------------------------------------------------------ blades
for k in (1, 2, 3):
    b = f'blade{k}'; F = fr(f'blade_{k}')
    bench(b, f'blade works: blade {k}, moulded in two halves, webs between them')
    S(f'{b}-1', b, 'Lower half in the mould', 'The outer skin of the pressure side is laid into the mould, then its half of the root inserts, spar cap planks and foam boards, then the inner skins. Resin is drawn through under vacuum.', 'mould 117 m, vacuum pumps, gantry for the inserts', 'laminators on the walkways beside the mould', 'cured resin', 'dry parts lie in the mould by their weight and are pinned to the root ring', [('blade:^(shell_ps|te_uni_ps|le_uni_ps|inner_skin_\\w+_ps|cap_plank_ps|core_board_\\w+_ps|cap_edge_filler_ps|cap_bond_(mesh|stud)_ps)', F), ('blade:^(root_insert|root_insert_plug)$', lambda A, I, F=F: F(A, I) & ~upper(A, I))])
    S(f'{b}-2', b, 'Shear webs', 'The two webs, moulded flat before, are lowered onto the spar cap with a jig and glued. Cable, clamps and the balance chamber are fitted while the blade is open.', 'web jig, gantry crane, glue machine', 'crew beside the mould, nobody in it while the web hangs', 'glue, cured warm', 'the jig holds the webs upright for the hours of the cure', [('blade:^(web_(?!grommet))', F), ('blade:^balance_', F), ('blade:^(cap_bond_(connector|strap)|lightning_cable(?!_root)|cable_clamp|receptor_lead|tip_lead|lead_connector|receptor_block|web_grommet|glue_run)', F)], packs=['blade:^web_(skin|foam|end)_'])
    S(f'{b}-3', b, 'Upper half on', 'The other half, laid up and cured in its own mould with its own half of the root inserts, swings over as one body and closes the blade: glue on webs, leading and trailing edge.', 'mould hinges with hydraulic turners', 'everybody behind the yellow line while the mould turns', 'glue, cured warm', 'the closed mould holds both halves', [('blade:^(shell_ss|te_uni_ss|le_uni_ss|inner_skin_\\w+_ss|cap_plank_ss|core_board_\\w+_ss|cap_edge_filler_ss|cap_bond_(mesh|stud)_ss|le_glue|te_glue|te_strip|te_root|tip_cap)', F), ('blade:^(root_insert|root_insert_plug)$', lambda A, I, F=F: F(A, I) & upper(A, I))], packs=['blade:^(root_insert|root_insert_plug|shell_ss|te_uni_ss|le_uni_ss|inner_skin_\\w+_ss|cap_plank_ss|core_board_\\w+_ss|cap_edge_filler_ss|cap_bond_(mesh|stud)_ss)'])
    S(f'{b}-4', b, 'Root, plates and equipment', 'The root is sawn and milled flat, studs are screwed into the inserts. The end of the lightning cable is laid along the wall and drawn through its hole in the closing plate, which goes in in six pieces. Then walkway, lamps and sensors; each leg of the walkway comes with its swivel plate already on it.', 'root milling machine, stud driver, hand tools', 'two fitters inside the root, with air supply and a person at the opening', 'screws and glue', 'closing plate pieces lie on the angle ring until screwed', [('blade:^(root_stud|closing_|hatch_|plate_|walkway|line_eye|safety_line|lamp_|cable_clip|strain|sensor|wall_clamp|lightning_cable_root|cable_lug|lead_standoff|balance|earth_strap|strike|sign_|zero_mark|data_plate|lifting_bush)', F)], packs=['blade:^walkway_foot(_plate)?$'])
    S(f'{b}-5', b, 'Outside', 'Vortex strips, serrations, edge shells, rain rings, spoiler, receptors, numbers.', 'glue gun, templates', 'crew on a scaffold along the blade', 'glue', 'tape holds each strip until the glue is hard', [('blade:^(?!root_sleeve|root_washer|root_nut|root_seal)', F)])
# ------------------------------------------------------------------------ hub
bench('hub', 'nacelle works: the hub with pitch bearings, drives, cabinets and spinner')
for k in (1, 2, 3):
    BENCH[f'pb{k}'] = f'bearing works: pitch bearing {k}, filled with its balls'
    S(f'pb{k}-1', f'pb{k}', f'Pitch bearing {k}', 'Outer ring and inner ring with its gear lie level on the table, one in the other. Balls and spacers go in turn from outside through the filling hole in the outer ring and are rolled round the race, first the lower row, then the upper; a plug closes each hole.', 'turning table, crane with three slings, lead-in tube', 'two fitters beside the ring', 'the plugs close the holes; once the bearing is on the hub, a stud passes through each plug and keeps it', 'the table carries both rings; tape holds the plugs until the studs are in', [('hub:^pitch_(ring_(fixed|moving|plug_\\d)|gear_tooth|ball)', lambda A, I, F=(f'blade_axis_{k}', f'pitch_{k}'): np.isin(A.frame[I], F))], first=True)      # the inner ring and its teeth turn with the blade: a frame of their own
S('hub-1', 'hub', 'Hub casting', 'The casting stands with its shaft flange down on a steel table.', 'hall crane 300 t (casting 231 t)', 'signaller; nobody under the casting', 'table clamps', 'its weight', ['hub:^(hub_casting|hub_cast|hub_blade_number|hub_lifting_lug|hub_web_lug)'])
S('hub-2', 'hub', 'Cabinets into the hub', 'While the three blade openings are still open at their full width, the struts, the frames and three finished cabinets a blade (controller, batteries, terminals) are lifted in through them.', 'hall crane with a swinging boom, chain hoist, torque wrench', 'two electricians inside the hub, clear of the opening while a cabinet comes in; signaller at the opening', 'struts on machined pads with M16, cabinets on rubber mounts', 'a cabinet stands on its rails until the mounts are screwed', ['hub:^(hub_strut|hub_cabinet|pitch_(axis|battery|field|inverter)|hub_cab)'], packs=['hub:^pitch_(inverter|axis_(?!patch|earth|mount))', 'hub:^pitch_battery_(?!patch|earth|mount)', 'hub:^pitch_field_(?!patch|earth|mount)'])
S('hub-3b', 'hub', 'Pitch drives', 'Before the plates and the bearings close the bosses, each drive comes from outside through the open boss as one body: motor, brake, three-stage gearbox and pinion. It must come before the plate: its flange lies against the plate from the hub side and is wider than the hole. It stands on a frame in the hub (assumed, not drawn) until the plate has come over its nose and is bolted to it. The bearing with its gear ring comes over the pinions afterwards; its ring is turned by hand until the teeth meet.', 'hall crane, torque wrench', 'two fitters inside, clear of the load', 'the frame that carries it (assumed, not drawn)', 'the crane holds the drive until it stands on the frame', ['hub:^pitch_(pinion|drive_(?!flange_(bolt|nut|washer))|gear_(?!tooth)|brake(?!_cable)|motor(?!_cable)|oil(?!_hose)|end_)'], first=True, packs=['hub:^pitch_(pinion|drive_(nose|shaft|flange$|sticker|label|eye)|gear_(?!tooth)|brake(?!_cable)|motor(?!_cable)|oil(?!_hose)|end_vent)'])
S('hub-3', 'hub', 'Plates, floors and steps in the hub', 'Lamps and wall steps first; then the four pieces of the stiffening plate go across each boss one by one, each with its own ribs, over the noses of the pitch drives that wait there, and are joined by straps; the flanges of the drives are drawn up against the plate and bolted; the rim of the man-hole is welded to them where they stand, gratings and handles follow.', 'hall crane, chain hoist, torque wrench', 'two fitters inside', 'bolts {M:hub.pitch_web_bolt} to the lugs of the casting, {M:hub.pitch_drive_flange_bolt} in the flanges of the drives', 'the plate hangs on the crane until 6 bolts are in (number assumed)', ['hub:^(pitch_web|hub_|lightning_|pitch_drive_flange_(bolt|nut|washer))'], packs=[('hub:^pitch_web_plate', 'hub:^pitch_web_rib')])
S('hub-4', 'hub', 'Pitch bearings', 'Each bearing, filled with its balls on a table before, is lifted against its boss and bolted; seals, grease lines and waste bottles follow.', 'hall crane, C-hook, stud tensioner', 'two fitters on the stage outside the boss, one inside', '{n:hub.pitch_hub_bolt/3} studs {M:hub.pitch_hub_bolt} a bearing, stretched', 'the C-hook holds the bearing until 12 studs are drawn (number assumed)', ['hub:^pitch_(ring|gear_tooth|ball|hub_|seal|grease(?!_film)|waste|scale|pointer)', 'base:.'], join=[(f'pb{k}', (tuple(float(x) for x in BLADE[k-1]), 0)) for k in (1, 2, 3)])
S('hub-5', 'hub', 'Locks, grease and sensors of the pitch', 'Lubricating pinions, encoders, limit switches, lock pins, hoses and cables. The eccentric flange of each drive is turned until its pinion has the right play in the teeth, then its bolts are tightened.', 'torque wrench, feeler gauge', 'one fitter on the plate, one below it for the nuts', 'screws', 'light parts, held in the hand', ['hub:^pitch_'])
S('hub-5b', 'hub', 'Posts and struts for the spinner', 'Posts, forks and struts that will carry the spinner are bolted to the hub.', 'lifting platform, torque wrench', 'two fitters in the lifting platform', 'bolts to the pads of the hub', 'by hand or in a sling until the first bolts are in', ['hub:^spinner_(post_|front_(strut|fork))'], first=True)
S('hub-6', 'hub', 'Spinner', 'Frame rings, then panel after panel from the rear to the nose, then the collars round the blade openings.', 'hall crane with vacuum lifter, lifting platform', 'two fitters in the lifting platform, one inside for the nuts', 'M10 and M12 screws', 'the vacuum lifter holds a panel until 6 screws are in', ['hub:^spinner_', 'hub:.'])
# ------------------------------------------------------------------------ generator and shaft
bench('rotor', 'generator works: the generator rotor on the main shaft, standing on the shaft flange')
S('rotor-1', 'rotor', 'Main shaft', 'The shaft, one forging without a weld, stands with the hub flange down. Seals\' sleeves and the outer rings of the two main bearings are shrunk into its bore: they are cooled first. The copper track for the earthing brushes and then the toothed ring of the speed pickups are warmed and slid on from the rear end; the two clamp bands close round the shaft.', 'hall crane 150 t (shaft 101 t), cold box with liquid nitrogen', 'two fitters on the stage with insulating gloves', 'interference fit; spacer sleeve between the rings', 'the ring sits on its shoulder', ['bearing:^(main_shaft|balance_plug|shaft_oring|hub_dowel|earth_track|speed_ring|shaft_clamp_band)'])
S('rotor-2', 'rotor', 'End disc and box on the shaft', 'The welded end disc is set on the shaft flange and bolted.', 'hall crane, stud tensioner', 'two fitters on the disc', '{n:genrotor.disc_stud*} studs {M:genrotor.disc_stud*}', 'dowels carry it sideways, its weight holds it down', ['bearing:^(flange_jack|front_sleeve)', 'genrotor:^(signal_box|feed_gland|disc_|box_|web_|skin_|manhole_|filter_|fan_|belt_front|front_flange_box|jack_plug|lifting_eye)'])
S('rotor-3', 'rotor', 'Rim', 'Eight rim segments are set on the disc and bolted to each other and to the disc flange.', 'hall crane, torque wrench', 'fitters on two stages, one inside, one outside', '{M:genrotor.front_flange_bolt} bolts', 'props carry a segment until its neighbour is bolted', ['genrotor:^(rim_|front_flange|drum_|balance_|hand_hole|panel_eye|joint_bolt|flange_bolt)'])
S('rotor-4', 'rotor', 'Magnets', 'Each pole module slides in along its keeper bars from the open end: the pull of the iron is strong, so it is led by a non-magnetic jig all the way.', 'magnet insertion jig with spindle, bronze tools; torque wrench outside', 'two fitters inside and one outside at the bolts, no steel tools or watches within 1 m', 'five bolts M16 a module, from outside through the rim into its base plate: they hold the magnets. The keeper bars hold only the feet of the covers. '+('' if DOWELS else '(Drawn so far with M20, and not in every module; new bolts come with the new disc)')+'', 'the jig holds a module until its five bolts are tight', ['genrotor:^(magnet_|pole_|keeper|end_stop|polarity)'])
S('rotor-4b', 'rotor', 'Panels over the fins', 'Only when every bolt of the magnets is tight and marked do the panels close the fins on the outside of the rim.', 'hall crane with vacuum lifter, lifting platform, screwdriver', 'two fitters in the lifting platform', 'M12 button screws', 'the vacuum lifter holds a panel until six screws are in', ['genrotor:^(drum_(panel|joint)|panel_eye)'], first=True)
S('rotor-5', 'rotor', 'Cables, sensors and signs of the rotor', 'Sensor boxes, cables, balance weights and signs.', 'hand tools', 'one electrician', 'clips and screws', 'nothing heavy', [('genrotor:^(?!brake_|seal_labyrinth|end_flange|end_bolt_mark|speed_ring|lock_|spinner_seal|rotor_data|figure_\\d_17$)', None)])
bench('gen', 'generator works: nose, stator, bearings, then shaft and rotor over them')
S('gen-1', 'gen', 'Nose', 'The fixed nose stands on its flange on the assembly pit.', 'hall crane 100 t', 'signaller; nobody under the nose', 'pit clamps', 'its weight', ['bearing:^nose$', 'bearing:^nose_lift'])
bench('stator', 'generator works: the stator, twelve segments wound one by one and joined on the spider')
S('stator-1', 'stator', 'Spider', 'Disc, ribs, hub tube and drum are welded; the ribs of the rotor lock go through their slots in the disc from the front, and its two housings are welded to them behind it, before any winding is near. Then everything is turned to size.', 'welding jig, vertical lathe', 'welders', 'welds, stress-relieved', 'welding jig', ['stator:^(stator_|drum_hoop|frame_weld|disc_weld|rib_weld|manhole_|lifting_lug|lock_(housing|rib)$)'])
S('stator-2', 'stator', 'Core', 'Laminated packets with their spacers are stacked on key bars and pressed by the tie rods between the end plates.', 'stacking jig, hydraulic press', 'two stackers', 'tie rods', 'key bars hold the packets in line', ['stator:^(lam_|duct_spacer|pressure_|tie_rod|key_|segment_shim|segment_number)'])
S('stator-3', 'stator', 'Winding', 'Liners and coils go into the slots from the outside, a wedge closes each slot, ends are spread and laced; the cooling tubes go into the yoke.', 'coil hoist, wedge driver', 'winders on a turning table', 'wedges, lashing, resin', 'the slot holds the coil until the wedge is driven', ['stator:^(coil_(?!lead)|slot_|end_block|end_spreader|end_lashing|water_hairpin|water_header)'])
S('stator-3a', 'stator', 'Brake calipers and arms on the disc', 'The ten calipers, finished on the bench, are bolted by their feet to the rear of the stator disc, with the arms for the seal and the posts for the hydraulic lines. This comes before the straps of the coils, which run between the cheeks and over the feet; the brake disc comes later, segment by segment, into the open mouths.', 'chain hoist, torque wrench', 'two fitters on the stage behind the disc', '{n:stator.caliper_foot_bolt} bolts {M:stator.caliper_foot_bolt}', 'the hoist holds a caliper until four of its bolts are in', ['stator:^(caliper_|brake_pad|pad_keeper|wear_sensor|bleed_screw|seal_arm(_foot)?(_bolt)?$|line_post|hydraulic_arm|hand_pump_bracket|turner_mount)'], packs=['stator:^(caliper_(body|cheek|piston|cover|bolt)|brake_pad|pad_keeper|wear_sensor|bleed_screw)'])
S('stator-3b', 'stator', 'Straps and ring buses', 'The open body of the terminal box is set first, because the ring buses enter it through both sides. The buses are hung on their holders, then the taped straps of the coils are bent to them and bolted.', 'brazing set, torque wrench', 'two winders', 'a lug with two bolts M12 a strap', 'holders carry the ring buses', ['stator:^(coil_|pair_jumper|lead_|ring_bus|bus_|water_tail|terminal_box$)'])
S('stator-4', 'stator', 'Water, air and sensors', 'Ring mains, coolers with fans, air guides, the ring conduits of the sensors, looms and lamps; the hoses to the segments after them; last the cover of the terminal box.', 'hall crane, hand tools', 'two fitters on the stage', 'bolts and clamps', 'coolers hang on their brackets', [('stator:^(?!flange_bolt|jacking|caliper_|brake_|pad_|wear_sensor|bleed_screw|lock_|seal_|cover_strip|disc_sensor|speed_|hydraulic|hand_pump|line_)', None)])
S('gen-2', 'gen', 'Stator onto the nose', 'The stator is lowered over the nose until its disc lies on the nose flange, then bolted.', 'hall crane 400 t with spreader, torque wrench', 'fitters on the disc after the load is down', '{n:stator.flange_bolt} bolts {M:stator.flange_bolt}', 'its weight; guide pins', ['stator:^(flange_bolt|jacking)'], join=[('stator', (tuple(-AXIS), 0))])
S('gen-3', 'gen', 'Rear seal and bearings on the nose', 'Backing ring, rear seal with the end cover, inner ring and rollers of the rear bearing, the rear half of the outer spacer, the inner spacer with grease distributors and the wear probes on their posts, the front half, front bearing. Rings are warmed to 80 degrees and slip on.'+(' When they are cold, the four quarters of the clamp ring are screwed to the front face of the nose.' if CLAMP else ''), 'induction heater, hall crane, bearing tongs'+(', torque wrench for M30' if CLAMP else ''), 'two fitters with heat gloves', 'shrink fit; '+('clamp ring in front, {n:bearing.inner_clamp_bolt} bolts {M:bearing.inner_clamp_bolt}' if CLAMP else 'locknut in front'), 'each ring rests on the one below', ['bearing:^(inner_|outer_|end_|srb_|carb_|shaft_end|mid_|distributor|outlet|nozzle|grease_nozzle|temp_sensor|spacer_|cage_grease|ring_mark|lift_plug|creep|turn_arrow|'+('' if CLAMP else 'locknut|')+'grease_drain|displacement_probe|probe_post)'])
S('gen-4', 'gen', 'Shaft and rotor over nose and stator', 'The rotor on its shaft is lowered over the stator. The magnets pull sideways: long guide rods and strips of plastic in the air gap of 10 mm keep it in the middle.', 'hall crane 500 t, four guide rods, plastic strips', 'four people at the rods, one signaller, nobody between rotor and stator', 'end cover bolts draw the bearing stack together', 'the crane and the guide rods', ['genrotor:^spinner_seal'], join=[('rotor', (tuple(-AXIS), 0))])
S('gen-5', 'gen', 'Front seal, slip ring and everything in the bore of the nose', ('Front seal' if CLAMP else 'Front seal and locknut')+', then through the bore: bands, grease lines, cables, lamps. The slip ring, finished on a bench, is hung from the top of the bore on its hanger; the floor passes under it all the way to the hub. Guard, key-locked bar, harness rail and sledge follow, then the earth brushes.', 'hand tools, chain hoist', 'two fitters in the bore, one at the opening', 'expanding bands, bolts', 'parts lie on the walkway until screwed', [('bearing:^(?!nose_bolt|nose_nut|nose_washer|station|pump|reservoir|follower|scale_|check_valve|controller|waste_drum|waste_grease|drum_strap|grease_pail|cartridge|shelf|drip_tray|back_grommet|grease_pump|grease_line_\\d|floor_union|line_rake|door_|line_cover|line_tag$|spare_plug|station_|hub_c|hub_signal|grease_cartridge)', None)], packs=['&bearing:^(brush_|signal_(brush|block)$|safety_socket$|slip_(?!drive_tube|drive_bolt|coupling_(front|star)|hanger|guard|plug$|comb|warning|ear_bolt))'])
S('gen-6', 'gen', 'Brake, lock, labyrinth and seal at the rear', ('The twelve segments of the brake disc are bolted to the rotor one after another; the inner edge of each enters the mouths of the calipers, and a plate from the front joins it to its neighbour. When all are tight, the holes for the dowels, 70 mm, are reamed through disc and rim together, so each segment belongs to its place and is marked for it. Four dowels a segment, cooled first, are pushed in and a spring ring closes each hole: the dowels take the push, the screws only clamp. Then the four lock pins,' if DOWELS else 'The ten segments of the brake disc are bolted to the rotor, its inner edge enters the mouths of the calipers; lock pins,')+' labyrinth, seal to the cover, hydraulic lines. The bushings of the lock holes are pressed into each segment before.', 'hall crane, chain hoist, torque wrench', 'three fitters on the rear stage; rotor locked', '{M:genrotor.brake_disc_bolt} screws'+(' and {n:genrotor.brake_dowel} fitted dowels' if DOWELS else ''), 'the crane holds a segment until four screws are in', ['genrotor:.', 'stator:.'], packs=[('genrotor:^brake_disc_segment', 'genrotor:^lock_bushing')])
# ------------------------------------------------------------------------ bedplate
bench('bed', 'nacelle works: bedplate, yaw bearing, drives and main frame')
BENCH['yring'] = 'bearing works: the yaw bearing, filled with its balls'
S('yring-1', 'yring', 'Yaw bearing', 'Outer ring with the gear and inner ring lie level on the table, one in the other. Balls and spacers go one after another from the bore through a hole in the inner ring and are rolled round the race, first the lower row, then the upper; a plug closes each hole.', 'turning table, crane with three slings, lead-in tube', 'two fitters in the bore of the ring', 'the plugs close the holes, a pin holds the lower one, a foot bolt later the upper one', 'the table carries both rings', ['yaw:^(yaw_(ring_(fixed|moving|plug)|gear_tooth|ball))'])
S('bed-1', 'bed', 'Bedplate', 'The casting stands on its foot on four stools.', 'hall crane 200 t', 'signaller; nobody under the casting', 'its weight', 'its weight', ['yaw:^(bedplate|casting_number|heat_number|parting|riser|core_cover_seat|cast_pad|flank_rib|belly_rib|lifting_trunnion|trunnion|earth_boss|.*_boss$|nose_flange_gusset|foot_gusset|level_block)'])
S('bed-1a', 'bed', 'Deck inside the casting', 'While the foot of the casting is still wide open below, the long beams, grating, handrail and ladder of the inner deck are lifted into it from underneath.', 'lifting table, chain hoists, slings', 'two fitters inside the casting, nobody under the load', 'bolts to pads', 'slings, until the bolts are in', ['yaw:^(inner_(deck|handrail|gate)|cable_beam|export_hanger|nose_ladder)'], packs=['yaw:^inner_(handrail|gate)'])
S('bed-1b', 'bed', 'Ring plate and caliper carrier under the bedplate', 'Two rings are lifted against the foot of the bedplate from below, before the bearing closes the way: the plate that will carry the yaw drives, with its gussets, and the ring that holds the brake calipers, with the upper halves of the calipers already bolted under it from above.', 'lifting table, torque wrench', 'two fitters under the foot, only when it stands on the stools', '{n:yaw.carrier_bolt*} bolts {M:yaw.carrier_bolt} for the carrier', 'the lifting table holds each ring until its bolts are in', ['yaw:^(yaw_drive_ring|drive_ring_gusset|caliper_(carrier|upper|bolt$|bolt_lifted)|carrier_)'], packs=['yaw:^(caliper_(carrier|upper|bolt$|bolt_lifted)|carrier_gusset)'])
S('bed-2', 'bed', 'Yaw bearing, gear and brakes', 'From below: the finished bearing with its seals, then the brake disc under it, then the lower halves of the calipers round the edge of the disc.', 'hall crane, stools 2 m high, torque tool with angle gauge', 'two fitters under the foot, only when it stands on the stools', '{n:yaw.foot_bolt*} {M:yaw.foot_bolt*} bolts from the foot into the ring, tightened by torque and then by angle: with torque alone the preload may be a quarter lower', 'the lifting table holds the ring until 12 bolts are in (number assumed)', ['yaw:^(yaw_(ring|gear|ball|seal|brake|drive)|gear_grease|drive_ring(?!_gear)|caliper|foot_|brake_ring|ring_grease|grease_block|waste_bottle|yaw_drive_ring|yaw_lock|lightning)'], join=[('yring', (DNW, 0))])
S('bed-3', 'bed', 'Yaw drives', 'Ten drives, each a motor on a four-stage gearbox, are let down through the ring plate from above, without their pinions. The flange bolts travel with the drive: they were put into the holes of its flange before the gearbox was built onto it, for with the gearbox on they can be lifted 100 mm and no more. Then the pinion is pushed onto the end of the shaft from below, into the teeth, and held by a washer and a nut M100.', 'hall crane, torque wrench, feeler gauge', 'one fitter at the flange, two below with the pinion on a small lifting table', '{n:yaw.drive_flange_bolt*/10} {M:yaw.drive_flange_bolt*} a drive', 'the flange lies on the ring plate; the lifting table holds a pinion until its nut is on', ['yaw:^(yaw_pinion|drive_|motor_(?!cable_(tray|ring)|tray)|lube_pinion|yaw_encoder|twist)'], packs=['yaw:^(drive_(?!ring_gusset|pinion_)|motor_(?!cable))'])
S('bed-4', 'bed', 'Main frame', 'Two girders are bolted to the casting, cross beams between them, then outriggers and the edge of the floor.', 'hall crane, torque wrench', 'fitters on stages at both sides', '{M:yaw.girder_splice_bolt} bolts with splice plates', 'the crane and two props hold a girder until half of its bolts are in (number assumed)', ['yaw:^(girder|cross_beam|outrigger|cover_mount|portal_corbel|floor_|rim_post|frame_bracket|front_|penetration|motor_cable_(tray|ring)|motor_tray)'])
S('bed-5', 'bed', 'Inside and on the casting', 'Ladder, platforms, walkway, lamps, cable hangers, pipes, boxes.', 'chain hoist, hand tools', 'two fitters inside the casting', 'bolts to pads', 'platforms lie on their brackets', ['yaw:^(?!hpu_|ylube_|yaw_ring_bolt|yaw_ring_washer|flange_bond)'])
# ------------------------------------------------------------------------ machines that arrive in the hall as finished units
CN = lambda **q: (lambda A, I: np.all([(A.C[I, 'xyz'.index(k)]-(144386 if k == 'z' else 0) >= v[0]) & (A.C[I, 'xyz'.index(k)]-(144386 if k == 'z' else 0) < v[1]) for k, v in q.items()], axis=0))
bench('trafo', 'transformer works'); bench('conv', 'cabinet works: the row of converter cabinets on its plinths'); bench('gis', 'switchgear works: 66 kV bays and their cabinets'); bench('ctrl', 'cabinet works: control cabinets'); bench('skidp', 'cooling works: pump skid, port'); bench('skids', 'cooling works: pump skid, starboard'); bench('air', 'cooling works: dehumidifier, filters and fan'); bench('coolers', 'cooling works: the four coolers in one frame')
S('trafo-1', 'trafo', 'Core and windings', 'The core stands in its frame, windings and boards are slid over the legs, the top yoke is closed.', 'hall crane, stacking table', 'two winders', 'tie rods and yoke bolts', 'the lower frame carries the legs', ['electrical:^(core_|lv_winding|pressboard|hv_disc|disc_spacer|end_ring|pressure_block|yoke|tie_rod|lead_support|hv_lead|tap_(?!head))'])
S('trafo-2', 'trafo', 'Tank and fittings', 'The active part is lowered into the tank, the lid is bolted on, then bushings, conservator, cooler, relays, box. Oil is filled under vacuum.', 'hall crane, torque wrench, vacuum oil plant', 'three fitters on a stage round the tank', 'lid bolts M16', 'the lid lies on its seal', ['electrical:^(tap_head|tank|cover_bolt|skid_|hv_socket|bushing|hv_connector|connector_|lv_bushing|lv_flag|conservator|oil_(level_gauge|valve|cooler)|gauge_bezel|relay_pipe|relay_window|buchholz|breather|silica|thermo|pressure_relief|cooler_|water_flange|marshalling|box_conduit|trafo_plate)'])
S('conv-1', 'conv', 'Converter cabinets', 'Frames on plinths, inside them power modules, capacitors, chokes, bars and boards; doors and sides last.', 'lifting table, torque wrench', 'two fitters, one at each side of the row', 'screws', 'a module slides in on its runners', ['electrical:^(conv_(?!roof_ring)|earth_switch|module|cold_plate|power_module|driver_|laminated|bus_insulation|snubber|water_port|riser_|capacitor|dc_cap|bank_|discharge|choke|fan_plate|breaker_|phase_bar|bar_|support_post|current_tr|fuse|contactor|mount_plate)', ('electrical:^(conv_roof_ring|pcb)', lambda A, I: A.C[I, 2] < 149700)])
S('gis-1', 'gis', 'Switchgear', 'Vessels on the base frame, breakers inside, elbows, buses, cable boxes, drives; then the cabinets in front.', 'hall crane, torque wrench, gas plant', 'two fitters in clean overalls', 'flange bolts', 'vessels lie in their saddles', ['electrical:^(gis_|interrupter|drive_|isolator|vessel|bus_|epoxy|voltage_tr|surge(?!_protector|_flag)|arrester|cable_box|branch_blind|cable_end|plug_|density|gas_line|burst|mimic|deck_rail_gis)', ('electrical:^(ctrl_|subrack|rack_bracket|card_|pcb_card|hmi|panel_|stop_|din_|terminal_|relay$|relay_lamp|small_breaker|wire_(?!tube|clip|gland)|duct_lid|tail_sleeve|cable_tail|cabinet_lamp|surge_protector|surge_flag|conv_roof_ring|pcb)', lambda A, I: (A.C[I, 1] < 0) & (A.C[I, 2] > 149700) & (A.C[I, 0] > -2900) & (A.C[I, 0] < 100))])
S('ctrl-1', 'ctrl', 'Control cabinets and batteries', 'Frames, mounting plates with their devices and wires, card racks, doors; battery racks with their blocks.', 'lifting table, hand tools', 'two electricians', 'screws', 'plates hang on two studs', [('electrical:^(conv_roof_ring|surge_|pcb)', lambda A, I: (A.C[I, 1] > 0) & (A.C[I, 2] > 149700)), 'electrical:^(ctrl_|subrack|rack_bracket|card_|pcb_card|hmi|panel_|stop_|din_|terminal_|relay$|relay_lamp|small_breaker|wire_(?!tube|clip|gland)|duct_lid|tail_sleeve|cable_tail|cabinet_lamp|battery)'])
for b, w in (('skidp', CN(y=(0, 9000))), ('skids', CN(y=(-9000, 0)))):
    S(f'{b}-1', b, 'Pump skid', 'Frame on rubber mounts, drip tray, pumps and motors, plate exchanger, valves, tanks, gauges and the control box.', 'hall crane, torque wrench', 'two pipe fitters', 'bolts and flanges', 'pumps stand on their base plates; pipes lie in their saddles until the flange bolts are in', [('cooling:^(skid_|drip_|pump_|glycol_pump|exchanger|water_pump|expansion|relief|gauge_|three_way|cool_gauge)', w), ('cooling:^cool_', lambda A, I, w=w: w(A, I) & CN(x=(2950, 4420), z=(1330, 4260))(A, I) & (np.abs(A.C[I, 1]) > 4400) & (np.abs(A.C[I, 1]) < 5700))])
S('air-1', 'air', 'Dehumidifier, filter house and fan', 'Frame, drying wheel, heater, filters and fan are built into their housing; panels close it.', 'lifting table, hand tools', 'two fitters', 'screws', 'panels hang on their upper edge', ['cooling:^(dry_(?!mount|plinth|drain)|air_|filter_|salt_|intake_|axial_|canvas|cabin_fan|damper|silencer)'])
S('coolers-1', 'coolers', 'Coolers', 'Tubes and fins between headers, frames and guards; the four coolers stand on their rails with arms, stays, header pipes and step grating.', 'hall crane, torque wrench', 'two fitters on a stage', 'bolts {M:cooling.cooler_arm_bolt}', 'the crane holds a cooler until its cleats are bolted', [('cooling:^cooler_(?!leg|beam|back_stay|post|boot)', None), ('cooling:^cool_(clamp|strut)', lambda A, I: (A.lo[I, 2] > 153500) & (A.C[I, 0] > 4800))])
# ------------------------------------------------------------------------ the nacelle in the hall
bench('nac', 'nacelle hall at the harbour: everything comes together')
S('nac-1', 'nac', 'Bedplate on the stands', 'Bedplate with yaw bearing, drives and frame is set on stands as high as a person, so that the cover fits under it.', 'hall crane 300 t', 'signaller, four riggers at guide ropes', 'stands bolted to the floor of the hall', 'its weight', join=[('bed', None)])
S('nac-2', 'nac', 'Generator onto the bedplate', 'Nose, shaft and generator, one body, are brought from the front, tilted by 6 degrees, until the nose flange lies on the bedplate; {n:bearing.nose_bolt} studs are drawn from inside the bedplate.', 'two hall cranes in tandem, 500 t each (nose, shaft and generator about 660 t), stud tensioner', 'two fitters inside the bedplate on the walkway, only when the flanges have met', '{n:bearing.nose_bolt} studs {M:bearing.nose_bolt}', 'the cranes carry it until 28 studs are drawn (number assumed)', ['bearing:^(nose_bolt|nose_nut|nose_washer)', 'yaw:^nose_nut_cap', 'bearing:^joint_strap'], join=[('gen', (tuple(-AXIS), 0))], first=True)
S('nac-2b', 'nac', 'Fork plates for the cover', 'Fork plates that will hold the cover are bolted to the outriggers of the main frame.', 'torque wrench, lifting platform', 'two fitters in the lifting platform', '{M:cover.mount_fork_bolt}', 'each plate hangs on its first two bolts', ['cover:^mount_(fork|head)'], first=True)
S('nac-2c', 'nac', 'Catch tanks for the oil of the transformer', 'The three catch tanks, their float switches already in their lids, are lifted from below between the outriggers, before the lower cover is there. Then angles are laid on the lower flanges of the outriggers and screwed to the tanks: these carry them. The rubber sleeves that join the tanks are folded back, pushed over both ends and held by band clamps.', 'lifting table, hand tools', 'two fitters on lifting platforms beside the table, nobody under a tank', 'angles on the lower flanges of the outriggers, M16 studs', 'the lifting table holds a tank until its angles are screwed on', ['electrical:^oil_(catch|link|bearer|level_switch)', ('electrical:^oil_band', lambda A, I: A.C[I, 2] < 145000)], packs=['electrical:^oil_(catch|level_switch)'])
S('nac-3', 'nac', 'Lower cover', 'The panels of the belly and the sides are bolted together with their stiffeners, rubber mounts, tower opening and belly hatch, and rise from below until the mounts stand between the fork plates of the main frame.', 'hall crane with vacuum lifter, lifting tables from below', 'two fitters in lifting platforms outside, two inside', '{M:cover.panel_bolt} through the panel flanges', 'vacuum lifter or lifting table until 6 bolts of a panel are in', ['cover:^(mount_|panel_|joint_|main_joint|rib_|stringer|insulation|front_|tower_|belly|drain|oil_|lightning_|intake|salt_filter|grab|lifting_|rope_point|tag)', 'cover:^(rear_|service_door)', ('cover:^(?!lift_|ustar_|relief_(flap|mesh))', None), ('cover:^lift_', lambda A, I: (A.C[I, 2] < 146520) & (A.C[I, 0] > -4400))])
S('nac-3a', 'nac', 'Rubber feet and fire dampers of the cover', 'The lower cover hangs in its forks. Now rubber feet and brackets are put between the outriggers and its walls, and the frames of the fire dampers are set from inside, over the outriggers, with their blades and motors.', 'torque wrench, hand tools', 'two fitters on the outriggers', '{M:cover.mount_foot_bolt} and {M:cover.mount_bolt}', 'by hand, until the first two bolts are in', ['cover:^mount_(foot|bracket)', ('cover:^(lift_)?mount_(bolt|outer_nut|outer_plate|pad)', beside('cover.mount_bracket_plate', 170)), 'cover:^intake_damper_'], first=True)
S('nac-4', 'nac', 'Main floor', 'Floor plates and gratings on the frame, hatches over the yaw gear, crane hatch, rails, coamings; the oil tray comes with its two sleeves and their bands hanging from it, and the sleeves go over the necks of the tanks; the hoops over the yaw motors; the earth bar along the wall.', 'hall crane, screwdriver', 'two fitters, tied until the rails stand', 'countersunk screws and clips', 'plates lie on the frame', [('deck:^(upstand|plate_screw|grating_clip)', lambda A, I: A.C[I, 2] < 147500), 'electrical:^earth_bar', 'electrical:^oil_(tray|drain|sleeve|band|cable_grommet)', 'deck:^(floor_(plate|grating|support|drain)(?!_upper)|yaw_hatch|hatch_|drive_(coaming|hoop)|safety_chain|chain_post|chain_eye|gas_spring)'], packs=['electrical:^oil_(tray$|tray_bar|drain_grid|sleeve|band)'])
S('nac-4a', 'nac', 'Hydraulic unit, yaw grease pump and stair', 'Both units stand with their feet on the floor laid before and are piped; the hoses to the yaw brakes go over the floor in their clips. Then the steps at the side doors and the stair that climbs the back of the casting.', 'hall crane, hand tools', 'two fitters', 'bolts through the grating, bolts to the bosses of the casting', 'the units stand on their feet, the stair hangs on the crane until its legs are bolted', ['yaw:^(hpu_|ylube_|yaw_brake_feed(?!_end)|door_step|stair_(?!boss$))'], first=True)
S('nac-4b', 'nac', 'Plinths of the converters', 'The plinths are bolted to the main floor while they stand open from above: bolts from above, plates and nuts from below. The cabinets come onto the plinths later.', 'torque wrench, spirit level', 'one fitter above, one below the floor with the nuts', '{M:electrical.base_bolt_64} through plinth and floor', 'a plinth lies on the floor', [('electrical:^(conv_base|base_(bolt|washer|nut))', lambda A, I: A.C[I, 2] < 147500)], first=True)
S('nac-6', 'nac', 'Transformer, converters and pump skids onto the main floor', 'The heavy machines are set down from above while nothing stands over the main floor yet.', 'hall crane, machine rollers, two hydraulic jacks', 'two riggers at the rollers, one signaller', 'bolts to the frame', 'their weight', ['electrical:^(insulating_mat|walkway_block)'], join=[('trafo', None), ('conv', None), ('skidp', None), ('skids', None)])
S('nac-5', 'nac', 'Columns, crane portal and upper decks', 'Columns and portal posts stand on the frame, beams between them, joists, upper gratings, kick plates of both floors, stairs, ladders and rails.', 'hall crane, torque wrench', 'two fitters in lifting platforms', 'bolts M20 to M30', 'the crane holds each beam until two bolts at each end are in', ['electrical:^deck_rail_(ctrl|aux)', 'deck:^(upstand|plate_screw|grating_clip|deck_|column_|portal_|crane_(?!hook)|floor_grating_upper|floor_plate_upper|riser_collar|stair_|landing_|ladder_|fall_|cage_|small_bolt_|rail_|toe_|gate_|brace_|tie_plate|load_sign)'])
S('nac-5a', 'nac', 'Plinths on the upper decks', 'The plinths of switchgear, control cabinets, distribution board and dehumidifier are bolted to the deck before anything stands on them: bolts from above, plates and nuts from below.', 'torque wrench, spirit level', 'one fitter on the deck, one on a rolling tower below it with the nuts', '{M:electrical.base_bolt_64} through plinth and deck', 'a plinth lies on the deck', [('electrical:^(gis_base$|ctrl_base$|dist_(base|packer)$|base_(bolt|washer|nut))', lambda A, I: A.C[I, 2] > 147500), ('cooling:^(dry_(plinth|mount|drain$)|cool_floor_(bolt_101|washer|nut))', lambda A, I: (A.C[I, 2] > 147500) & (A.C[I, 1] > 5000))], first=True)
S('nac-7', 'nac', 'Machines on the upper decks', 'Switchgear, control cabinets, dehumidifier and the small transformer are set down from above. On the main floor the davit for spare parts is screwed to its foot and its trolley is put under it, before pipes and cable trays close the space above.', 'hall crane', 'two riggers on the deck, one signaller', 'clips on the rails', 'their weight', ['deck:^(davit_|load_trolley)', 'electrical:^(aux_core|aux_coil|aux_terminal|aux_clamp|aux_bolt|aux_mount|cage_|deck_rail|rail_clip|dist_|lockout|padlock)'], packs=['deck:^load_trolley', 'deck:^davit_(arm|trolley|hoist|chain|hook)'], join=[('gis', (UPW, 0)), ('ctrl', (UPW, 0)), ('air', (UPW, 0))])
S('nac-8', 'nac', 'Pipes, trays and cables', 'Racks hang under the upper decks; pipes and ladders are lifted into them, joined, tested with water; then the cables are pulled.', 'chain hoists, cable winch, torque wrench', 'two pairs of fitters on rolling towers', 'clamps, flanges, glands', 'pipes lie in open saddles until the strap is on', ['cooling:.', 'electrical:.', 'bearing:.'])
S('nac-9', 'nac', 'Cranes, workshop, lamps and rescue gear', 'Crane trolley, hoists, lamps, bench, stores, signs and rescue gear.', 'hall crane, hand tools', 'two fitters', 'bolts', 'they stand or hang on their hooks; what turns or rolls was put together on the bench before', ['deck:.'], packs=[
    'deck:^winch_(cheek|axle|sheave|rope_guard)', 'deck:^(hook_(block|crosshead|strap|nut|latch)|crane_hook_|rope_sheave)', 'deck:^cart_',
    'deck:^rope_roller', 'deck:^beam_clamp', 'deck:^winch_press_'])
S('nac-9b', 'nac', 'Cables of the safety chain', 'From one emergency stop to the next, to the key box, to the switches that watch vibration, speed and oil: small boxes on the conduits, rings on arms, then the single cables.', 'hand tools', 'two electricians', 'clips and glands', 'each cable hangs in its rings', ['electrical:^(stop_(cable|tee)|wire_clip_(safety|stop(?!_twist)|key|oil_level)|safety_cable|key_cable|oil_level_cable)'], first=True)
S('nac-10', 'nac', 'Portal for the coolers', 'Two legs with their back stays carry a beam at the rear, just under the roof; five posts stand on the beam and will reach through the roof.', 'hall crane, torque wrench', 'two riggers on the deck', '{M:cooling.cooler_leg_bolt}', 'the crane holds it until the feet are bolted', ['cooling:^(cooler_(leg|beam|back_stay|post(?!_boot))|leg_)'], first=True)
S('nac-11', 'nac', 'Upper cover and roof', 'Upper side panels, roof panels, hatches, hoist platform, masts and lights close the nacelle.', 'hall crane with vacuum lifter', 'two fitters on the roof, tied to the safety wire, two inside', '{M:cover.lift_panel_bolt} through the panel flanges', 'the vacuum lifter holds a panel until 6 bolts are in (number assumed)', ['cover:^(lift_|ustar_)', 'cover:^relief_(flap|mesh)'])
S('nac-11a', 'nac', 'Front side panel, port', 'One panel is left out until now: low at the front on the port side the cover reaches round the rim of the generator, so this panel cannot come from above. It is brought from the side.', 'hall crane with vacuum lifter', 'two fitters in the lifting platform outside, one inside', '{M:cover.lift_panel_bolt} through the panel flanges', 'the vacuum lifter holds it until 6 bolts are in (number assumed)', [
    ('cover:^lift_(?!panel_(bolt|nut|washer|spacer)|joint_cap|lightning)', lambda A, I: (A.C[I, 0] < -3462) & (A.C[I, 1] > 4700) & (A.C[I, 2] < 149256) & ~((A.C[I, 2] < 147100) & np.array([re.search('insulation|stringer', A.kinds[k]) is not None for k in A.k[I]], bool))), ('cover:^lift_(panel_(bolt|nut|washer|spacer)|joint_cap)', lambda A, I: (A.C[I, 0] < -3380) & (A.C[I, 1] > 4700) & (A.C[I, 2] < 149340))], first=True)
S('nac-11b', 'nac', 'Seal between cover and generator', 'The seal between the standing cover and the generator goes on last: carrier plates in twelve parts, channels with brushes and the rubber strip, then lips, seal and brushes of the front edge, from outside, all round the generator. The few mats and stringers beside the rotor lock are fitted now from inside; the copper bands of the lightning protection are joined and clamped.', 'socket spanner, lifting platform', 'two fitters in the lifting platform', 'bolts of the front edge', 'each length hangs on its first two bolts', ['cover:^(lift_|ustar_)?front_(brush|seal|lip)', 'cover:^(lift_|ustar_)?lightning_(clamp|band)', 'stator:^(seal_(carrier|brush|screw)|cover_strip)',
    ('cover:^lift_(insulation_(mat|pin)|stringer)', lambda A, I: ((A.C[I, 0] < -4400) & (A.C[I, 2] < 147400)) | ((A.C[I, 0] < -3462) & (A.C[I, 1] > 4700) & (A.C[I, 2] < 147100))),
    'cover:^(lift_|ustar_)?rear_rim', ('cover:^(panel_(bolt|nut|washer)|joint_cap_screw|rib_end_bolt)', lambda A, I: (A.C[I, 1] < -5000) & (A.C[I, 2] > 148820) & (A.C[I, 2] < 149200))], first=True)
S('nac-11c', 'nac', 'Boots round the cooler posts', 'A rubber boot is pushed down over each post onto its curb and clamped with two bands.', 'screwdriver', 'two fitters on the roof, tied to the safety wire', 'bands', 'it grips the post', ['cooling:^cooler_(post_boot|boot_band)'], first=True)
S('nac-11d', 'nac', 'Cables of the fire flaps', 'The flaps are in the cover now; their cables and lines are run to them and joined.', 'hand tools', 'one electrician on the upper deck', 'clips and glands', 'the cable hangs in its clips', ['electrical:^(flap_|wire_clip_(flap|stop_twist))'], first=True)
S('nac-10a', 'nac', 'Pipes through the roof', 'The risers of the coolers stand inside up to just under the roof. The four bent pieces that go through it are let in from above through their openings and bolted from inside, and their rubber boots are clamped, while the roof is still free of the coolers.', 'hall crane, torque wrench', 'two fitters on the roof, tied to the safety wire, one inside at the flange', 'flanges at the pipes, bands round the boots', 'a sling, until two bolts of the flange are in', ['cooling:^cool_(riser_roof|roof_boot)', ('cooling:^cool_(flange|gasket)', lambda A, I: (A.lo[I, 2] > 153150) & (A.C[I, 2] < 153900))], first=True)
S('nac-10b', 'nac', 'Coolers on the roof', 'The coolers, one body with their rails, are set between the posts from above. Cleats tie them to the posts. The short pieces above the roof join the risers to the headers of the coolers.', 'hall crane', 'two riggers on the roof, tied to the safety wire', '{M:cooling.cooler_cleat_bolt} in the cleats, flanges at the pipes', 'the crane holds the coolers until the cleats are bolted', ['cooling:^cooler_(cleat|stay)', 'cooling:^cool_riser_top', ('cooling:^cool_', lambda A, I: A.lo[I, 2] > 153150)], join=[('coolers', (UPW, 0))], first=True)
S('nac-12', 'nac', 'Hub onto the shaft', 'The hub with its spinner is turned over, lifted to the front and drawn onto the shaft flange; {n:hub.hub_stud_nut} nuts are tightened from inside the hub. Then the six main cables between slip ring and hub are plugged in and laid into their combs. This is done in the harbour, so that nobody works between hub and shaft at sea.', 'hall crane 500 t (hub with bearings and spinner about 365 t), stud tensioner', 'two fitters inside the hub, only when the flanges have met and the rotor is locked', '{n:hub.hub_stud} studs {M:hub.hub_stud}', 'dowels and the crane until 24 studs are drawn (number assumed)', ['hub:^(hub_stud|hub_slipring|hub_trunk_cable_[1-6]$|hub_cable_star|hub_star_|hub_safety_(plug|cable))', 'bearing:^(slip_comb|hub_cable|hub_cleat|hub_connector|hub_signal)'], join=[('hub', (tuple(-AXIS), 0))], first=True)
# ------------------------------------------------------------------------ at sea
bench('sea', 'the site at sea, 30 m of water')
S('sea-1', 'sea', 'Drive the monopile', 'The pile is upended by the vessel\'s crane, held upright in the gripper frame and driven to depth inside a curtain of air bubbles. The sea bed was levelled before.', 'jack-up or floating installation vessel, main crane 1600 t (assumed), gripper frame, hydraulic hammer', 'nobody within the swing of the crane; hammer run from the bridge', 'the ground holds it', 'the gripper frame until it stands 5 m deep', join=[('pile', None)])
S('sea-2', 'sea', 'Cage of anodes', 'The cage is lowered over the pile and clamped.', 'main crane, remotely operated vehicle with torque tool', 'pilot of the vehicle in the control room; no divers', 'clamps', 'the crane sling until the clamps are shut', [('transition:^anode_', None)])
S('sea-3', 'sea', 'Air-tight deck, tubes and anodes inside the pile', 'Tubes for the sea cables are lowered into the pile and tied; the air-tight deck closes it above the water.', 'main crane, torque wrench', 'two riggers on the deck in harness, gas meter at the belt', 'bolts on hangers', 'the crane until the hangers are bolted', [('transition:^(inner_tube|inner_anode|airtight|deck_|hanger|manhole)', None)], first=True)
S('sea-4', 'sea', 'Filter layer and scour stones', 'First the filter of fine stone is laid round the pile, then the large stones on it in two layers, through a fall pipe. A lane stays free for each sea cable, which comes to lie on the filter.', 'rock vessel with fall pipe', 'deck crew behind the chute rails', 'its weight', 'its weight', ['transition:^scour_'], first=True)
S('sea-5', 'sea', 'Pull in the sea cables', 'A messenger line draws each cable from the cable vessel through its bell mouth up the tube to the hang-off on the air-tight deck; there it is held by its armour wires. A flexible sleeve comes in with it and stays in the hole of the pile: outside a stop that is wider than the hole, inside two wings that spring open. The lead of the electrode that measures the rust protection goes down the same tube before it.', 'cable vessel with turntable, winch 20 t on the pile top', 'two cable fitters on the air-tight deck, away from the pull line', 'armour wires clamped and cast into the hang-off', 'the winch until the armour is clamped', ['transition:^(electrode|sea_cable|hangoff|armour|cable_inner|cable_sleeve|sleeve_(latch|stop)|trefoil|hose_clip|earth_braid)'], first=True)
S('sea-5b', 'sea', 'On the air-tight deck', 'While the pile is still open at the top, everything that stands on the air-tight deck is let down onto it: earth bar, gas detector, dehumidifier, pump of the tensioners, spare studs.', 'main crane, hand tools', 'two electricians and two riggers on the deck in harness, gas meter at the belt', 'bolts, clamps', 'they stand on the deck', [('transition:^(earth_bar|earth_lead|dehumidifier|tensioner_pump|spare_stud|gas_|electrode)', lambda A, I: A.hi[I, 2] < 5400)], first=True)
S('sea-6', 'sea', 'Transition piece onto the pile', 'The transition piece comes down from the crane over three guide pins until flange lies on flange.', 'main crane 1600 t (assumed), guide pins, tag lines', 'two riggers on the outer platform after the load is down; nobody between the flanges', 'nothing yet: its weight', 'the crane keeps a tenth of the weight until 24 studs are drawn (number assumed)', join=[('tp', (UPW, 0))])
S('sea-7', 'sea', 'Bolt the transition piece', '{n:transition.tp_stud*} studs, washers and nuts, stretched in three rounds; caps, seal band outside, earth straps.', 'hydraulic stud tensioner on a trolley round the flange', 'four people inside on the deck 1.3 m below the flange', '{n:transition.tp_stud*} studs {M:transition.tp_stud*}', 'a stud hangs on its upper nut until the lower one is on', ['transition:^(tp_stud|tp_washer|tp_nut|nut_cap|nut_mark|flange_seal|seal_b|bonding_strap|bonding_bolt|tensioner(?!_pump))'], first=True)
S('sea-7b', 'sea', 'Boat landing', 'The boat landing reaches from the transition piece down past the joint onto the pile, so it comes after both are bolted. It hangs upright in the crane and is moved sideways until its stubs lie flange on flange.', 'main crane, tag lines, torque wrench', 'two fitters in a crane basket, one signaller on the platform', 'stub flanges with {n:transition.stub_flange_bolt} bolts {M:transition.stub_flange_bolt}', 'the crane holds the landing until every stub has two bolts', ['transition:^stub_flange_(bolt|nut)'], join=[('landing', None)], first=True)
S('sea-7c', 'sea', 'Fall-arrest line', 'The wire is hung from its upper anchor, led through its guides and stretched at the foot; the line down to the vessel is hooked in.', 'hand tools', 'one climber with two lanyards', 'clamps', 'the upper anchor holds the wire', ['transition:^(fall_wire|srl_)'], first=True)
S('sea-8', 'sea', 'Connect the sea cable', 'The three cores are led up the rack to the coupling cabinet and plugged; glass fibres are spliced.', 'hand tools, splicing set', 'two cable fitters', 'core clamps, plugs with bolted flanges', 'cable slings', ['transition:^(phase_|sea_cable_tail|splice_|fibre_cable)'], first=True)
S('sea-9', 'sea', 'Tower onto the transition piece', 'The whole tower, 129 m long, about 1150 t, stands upright on the deck of the vessel and is lifted in one piece onto the flange. It hangs on a clamp ring of about 20 t with its eyes, bolted on top of the top flange through all 144 holes, with nuts and longer bolts M48 10.9 than those of the yaw joint. Eight eyes, slings in pairs over rockers, so that all eight carry: if only four did, the ring would fail. The ring comes off again before the nacelle is set down, for the yaw joint uses the same holes. The brackets of the single sections must not be used for this lift. The tower is never laid down: raised by its two ends, its wall would be overloaded. (Ring, bolts and flange calculated by hand for a tower of 1220 t; the ring is not drawn, its eyes, rockers and slings are sized by eye.)', 'main crane 1600 t (assumed); clamp ring on all 144 holes of the top flange', 'two riggers on the platform of the transition piece, hands off the flange', 'nothing yet: its weight', 'the crane keeps a tenth of the weight until 40 studs are drawn (number assumed)', join=[('tower', (UPW, 0))])
S('sea-10', 'sea', 'Bolt the tower foot', '{n:tower.tower_stud_0*} studs, washers and nuts, stretched in three rounds; earth straps, marks, paint band.', 'hydraulic stud tensioner', 'three people inside on the platform below the flange', '{n:tower.tower_stud_0*} studs {M:tower.tower_stud_0*}', 'a stud hangs on its upper nut until the lower one is on', [FL(0), 'transition:^joint_earth'], first=True)
S('sea-11', 'sea', 'Nacelle with hub onto the tower', 'Nacelle, generator and hub are lifted complete, about 1,537 t on the hook with slings (weighed from the solids); 1.5 m above the flange the crane stops, then the load comes down over guide pins.', 'main crane, spreader with four slings to the lifting lugs, tag line winches', 'two people in the tower top on the platform, away from the flange until the load is down', 'nothing yet: its weight', 'the crane until 48 bolts are drawn (number assumed)', join=[('nac', (UPW, 0))])
S('sea-12', 'sea', 'Bolt the yaw joint', ('{n:yaw.yaw_ring_bolt*} bolts go up from below, through the tower flange and the brake disc, into the threads of the outer yaw ring' if BELOW else '{n:yaw.yaw_ring_bolt*} bolts through the outer yaw ring and the brake disc into the tower flange, from above, inside the nacelle')+'; the copper braid from ring to tower. Then the ladder from the top platform is hooked into the nacelle and the collar plates with the brushes that seal the opening round the tower are bolted on: each plate is hoisted from outside through the gap beside the tower, on ropes, and laid onto the rim from above.', 'hydraulic torque tool with reaction arm and angle gauge', 'four people on the yaw deck in the tower top, under the flange; nobody above them in the opening' if BELOW else 'four people on the main floor of the nacelle; hatches over the yaw gear open one at a time', '{n:yaw.yaw_ring_bolt*} bolts {M:yaw.yaw_ring_bolt*}, tightened by torque and then by angle: with torque alone the preload may be a quarter lower', 'a clip or a hand holds each bolt until its first threads have caught; then it hangs in them' if BELOW else 'they stand in their holes', ['yaw:^(yaw_ring_bolt|yaw_ring_washer|flange_bond)', 'cover:^tower_collar_', 'tower:^yaw_ladder'], first=True)
for k in (1, 2, 3):
    S(f'sea-{11+2*k}', 'sea', f'Blade {k} into the hub', 'The rotor is turned until this pitch bearing looks to the side, and locked with four pins. With one or two blades on it the rotor hangs to one side, more than the generator can hold; so four hydraulic cylinders at the rim of the brake disc move it round, one lock hole a stroke, and the lock pins hold it while the shoes of the cylinders move back by one hole. While the tool turns, nobody is in the hub. At the end all four pins go in, at 0, 90, 180 and 270 degrees; a person behind the generator turns their eccentric sleeves until they touch. If one pin does not go in, nobody enters, and the rotor is turned to the next holes. '+('The rotor is locked with this bearing exactly level'+(': there is a lock hole every 10 degrees.' if DOWELS else '.') if k == 1 or DOWELS else 'The lock holes stand every 9 degrees, so the nearest one leaves this bearing 3 degrees off level, and the crane holds the blade at that angle.')+' Before people go into the hub, the arm of the cable star that stands in their way is swung aside by hand. The blade hangs in its yoke and is moved sideways into the bearing; {n:blade.root_stud*/3} studs enter their holes together.', 'main crane, blade yoke with own thrusters, two tag lines; turning tool with four hydraulic cylinders; four lock pins', 'Nobody goes into the hub before all four lock pins are in and the mean wind is no more than 12 m/s, with gusts a fifth higher; the blade is lifted in no more wind than that. The sums must show that three pins hold if one fails while people are inside. The turning tool only turns and counts as no hold. Then the key is handed over. Then two people go in and stand behind the guard rail; nobody in the blade root', 'nothing yet: the studs lie in their holes', 'yoke and crane. How many nuts must be tight before the hook may let go is not calculated yet', join=[(f'blade{k}', (tuple(float(x) for x in BLADE[k-1]), 0))])
    S(f'sea-{12+2*k}', 'sea', f'Bolt blade {k}', 'Sleeves, washers and nuts go on from inside the hub and the studs are stretched, while the crane still carries the blade. Before the hook lets go everybody leaves the hub, for at that moment the load on the lock pins jumps. The last one out swings the arm of the cable star home and covers its red field; only then may the rotor turn. The four pins are looked at again, then people may come back; the lightning cable is joined and the next blade can come.', 'hydraulic stud tensioner on a trolley in the hub', 'two people inside the hub, pitch locked; the rotor is held by all four lock pins, and the mean wind stays at 12 m/s or below. They come out and give the key back before a pin is drawn', '{n:blade.root_stud*/3} studs {M:blade.root_stud}', 'a nut turned on by hand holds each stud', [('blade:^(root_sleeve|root_washer|root_nut|root_seal_mark)', fr(f'blade_{k}')), ('hub:^lightning_lug_(nut|washer|bolt)', ang(k))], first=True)
S('sea-18b', 'sea', 'Turning tool out, seal arms on', 'The third blade is bolted and the rotor stands on its own four lock pins. The four hydraulic cylinders that turned it are taken off and go down to the vessel (steps tool-1 and tool-2). Only now the eight arms of the rear seal carrier that stood in their way are bolted on.', 'chain hoist, crane of the nacelle, socket spanner', 'two fitters on the rear stage of the generator, one at the crane; nobody below the hatch', 'six bolts M12 an arm', 'an arm lies on its mount until two bolts are in', ['stator:^seal_arm_mount'], first=True)
S('sea-19', 'sea', 'Last connections and commissioning', 'Yaw joint, cables and lift are connected and tested; tools and lifting gear leave. The cables from the nacelle are joined to those of the tower, brakes are bled, the rotor turns for the first time by hand and is balanced.', 'test sets, hand tools', 'two teams of two; nobody in hub or generator while the rotor turns', 'screws, plugs', 'cable slings', ['transition:.', 'tower:.', 'hub:.', 'bearing:.', 'yaw:.', 'blade:.', 'genrotor:.', 'stator:.', 'electrical:.', 'cooling:.', 'deck:.', 'cover:.'])
S('sea-20', 'sea', 'What the years add', 'Growth under water, rust runs, salt and droppings: drawn as pieces, brought by nobody.', 'none', 'nobody', 'grown on', 'nothing', ['transition:^(rust_|slime_|weed_|barnacle|mussel|paint_chip|salt_run|gull)', 'tower:^(rust_run|base_scuff|splash|grease_streak)'], first=True)
# ------------------------------------------------------------------------ taking a blade out again
# Steps of the kind group-number: 'out-' takes a blade out of the finished machine, 'tool-' takes the turning tool (module turner, no part of the machine) out after the third blade. Every group begins at the whole machine.
def X(i, title, do, tool, who, fixed, holds, take=(), join=(), packs=()): EXCHANGE.append(dict(packs=list(packs), id=i, bench='sea', title=title, do=do, tool=tool, who=who, fixed=fixed, holds=holds, take=[t if isinstance(t, tuple) else (t, None) for t in take], join=list(join), way=None, first=False))
X('out-1', 'Stop and lock', 'The machine is stopped and the turning tool brought aboard: the eight seal arms in its place come off, it goes in by steps tool-2 and tool-1 backwards. Blade 1 is turned to the side and all four lock pins go in, at 0, 90, 180 and 270 degrees; a person behind the generator turns their eccentric sleeves until they touch. If one does not go in, nobody enters the hub, and the rotor is turned to the next holes. The turning tool only turns and counts as no hold. The arm of the cable star in the way is swung aside and pinned. Blade pitch locked, power cut and earthed; then the key is handed over and people may go into the hub, in a mean wind of no more than 12 m/s with gusts a fifth higher.', 'controls, lock pins, turning tool, crane of the nacelle', 'two people in the nacelle, then in the hub; out again before anything is unlocked', 'all four lock pins', 'rotor brake until the pins are in')
X('out-2', 'Lightning cable off', 'The strap of the lightning path is unbolted from the lug of the blade.', 'spanner', 'one person in the hub', 'one bolt', 'the strap hangs on its shoe', [('hub:^lightning_lug_(nut|washer|bolt)', ang(1))])
X('out-3', 'Belt of the spinner off', 'The blocks of the belt round the root come off one by one, so that the blade can pass.', 'socket spanner, rope bag', 'two people on ropes from the spinner hatch', 'two bolts a block', 'each block hangs on a lanyard', [('hub:^spinner_(belt|brush)', ang(1))])
X('out-4', 'Nuts of the root off', 'Yoke and crane take the weight of the blade first. Then marks, nuts, washers and sleeves come off from inside the hub.', 'stud tensioner; crane of a jack-up vessel with blade yoke', 'two people inside the hub', 'nuts', 'yoke and crane carry the blade', [('blade:^(root_sleeve|root_washer|root_nut|root_seal_mark)', fr('blade_1'))])
X('out-5', 'Blade out', 'The blade is drawn out along its axis until the studs are clear, then lowered to the deck. The new blade goes in by the same steps backwards: blade, sleeves, washers, nuts, belt, lightning strap, locks out, balance checked.', 'jack-up vessel, blade yoke, tag lines', 'nobody in the hub opening', 'yoke', 'yoke and crane', join=[('blade1', (tuple(float(x) for x in BLADE[0]), 0))])
X('tool-1', 'Hoses of the turning tool away', 'The third blade is bolted. All four lock pins of the machine go in first, before a cylinder lets go. Then the pressure is let off, hoses and their straps come off, pump, valve block and gauge leave the upper walkway.', 'hand tools, trays for the oil, chain hoist for the pump (about 250 kg, estimated)', 'two fitters on the rear stage of the generator', 'couplings', 'the four lock pins hold the rotor', ['turner:^turner_(hose|pump$|valve|gauge)'], packs=['turner:^turner_(pump$|valve|gauge)'])
X('tool-2', 'Cylinders and shoes of the turning tool out', 'One corner after the other. The cylinder hangs in a sling, its two eye pins are drawn straight to the rear; the jaws behind the brake disc fold in and the small cylinders draw the two lock-hole pins back into themselves; then the cylinder, then the shoe go straight to the rear, over the pipes, to the crane hatch and down to the vessel. The tool came in the same way backwards in the harbour, before the upper cover closed; the seal arms beside it were left off until now.', 'chain hoist, sling, eye bolt M20, socket spanner, draw bolt M16, crane of the nacelle', 'two fitters on the rear stage, one at the crane; nobody below the hatch', 'eye pins with two bolts M12 each', 'the chain hoist carries a cylinder (257 kg) or a shoe (447 kg) before its last pin is drawn; the four lock pins hold the rotor', ['turner:.'], packs=[('turner:^turner_cylinder$', 'turner:^turner_(gland|rod|check|check_bolt)$'), ('turner:^turner_shoe_[ab]$', 'turner:^turner_(pin|jaw|pin_drive|pin_bolt|pad|shoe_eye)$')])
# ------------------------------------------------------------------------ a pitch gearbox out of the hub
# Told here, tested elsewhere: crew/checks/gearbox.py moves the gearbox along this way, crew/checks/gearbox.json holds its result. The check of this order does not test it and does not count it.
RULES = ['A segment of the brake disc is exchanged only while all three blades are on. With a segment out, one of the four lock pins has no hole and three hold the rotor. Nobody is in the hub meanwhile.']
GEARBOX = dict(title='Exchange of a pitch gearbox', state='held', tested_by='crew/checks/gearbox.py, result in crew/checks/gearbox.json; not tested and not counted by crew/order_check.py',
    held='People work in the hub. The step is held until the sums show that the rotor lock holds (crew/order_engine.py, lock_missing).',
    limits='Assumed and not drawn: the sledge (900 mm long, 35 mm high) and the wedge (54 mm high, 500 mm long). Not in the test: slings, people, the sledge itself, the way from the walkway on to the crane of the nacelle.',
    steps=[
    ('gear-1', 'Stop and lock', 'The blade of this drive hangs down and the rotor is locked. Power is cut, then people go into the hub. Motor, brake, cables and hoses of the drive come off; the lifting yoke is bolted on. Nobody stands under the load at any time.'),
    ('gear-2', 'Out of its seat', 'Jib and chain hoist for 1.5 t stand over the gearbox, a guide line runs to the eye of the jib. The flange bolts come out; the gearbox is lifted 1.1 m along its own axis. Least room 8 mm.'),
    ('gear-3', 'Down a little and round', 'The guide line is let go. The gearbox is lowered by 120 mm, so that its upper end passes below the rail beside it. Then the jib swings over the man-hole, 28 mm above the grating.'),
    ('gear-4', 'From the jib to the rail', 'The first hoist on the rail above takes the load over, its hook 1135 mm below the shaft axis.'),
    ('gear-5', 'Laid level', 'It moves along the rail and is laid level with the second hoist, pinion towards the nacelle.'),
    ('gear-6', 'Onto the sledge', 'It is let down onto the sledge, its axis 542 mm below the shaft axis. With blades 2 and 3 it rides 28 mm to one side until the chains are off, so that these pass between the main cables with 11 mm of room.'),
    ('gear-7', 'Out through the shaft', 'The sledge is drawn along the bore and over the wedge before its end onto the walkway in the nacelle. There it tips level and is wholly out of the bore. The new gearbox goes in by the same steps backwards.')])
# ======================================================================== the planner: takes a bench apart, step by step from the last to the first
def under_belly(A, i):
    """collar plate on the rim of the opening round the tower: up off the rim, towards the tower, down through the gap and away under the belly"""
    up = np.array([0., 0, 1]); r = A.C[i]*[1, 1, 0]; r /= np.linalg.norm(r)
    return [[(up, u), (-r, q), (-up, 700.), (r, INF)] for q in (70., 100., 50., 130.) for u in (20., 70.)]
HINTS = [(r'^cover\.tower_collar_plate$', under_belly)]
class Planner:
    def __init__(s, A, shaft=None): s.A = A; s.units = 0; s.wr = {}; s.paths = {}; s.tries = collections.Counter(); s.nearest = None; s.far = {}; s.log = []; s.shaft = shaft; s.talk = int(os.environ.get("TALK", 0))
    def table(s, todo, extra=False):
        A = s.A; n = len(todo); U, inv = np.unique(A.ib[todo], return_inverse=True)
        for b in U:
            if A.dirs[b] is None: A.dirs[b] = A.own(b)
        K = max(len(A.dirs[b]) for b in U); D = np.zeros((n, K+(16 if extra else 0), 3)); nd = np.zeros(n, np.int64)
        for u, b in enumerate(U): x = np.flatnonzero(inv == u); d = A.dirs[b]; D[x, :len(d)] = np.einsum('nij,kj->nki', A.R[todo[x]], d); nd[x] = len(d)
        # large pieces hang on a crane: of two opposite ways the upper one first
        big = np.flatnonzero((A.size[A.ib[todo]] > 300) & ~A.loose[A.ib[todo]])
        for k in range(0, K-1, 2):
            f = big[D[big, k, 2] < D[big, k+1, 2]-1e-9]; t = D[f, k].copy(); D[f, k] = D[f, k+1]; D[f, k+1] = t
        if extra:
            for x, i in enumerate(todo):
                E = [(0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, -1)]
                if s.shaft is not None: O, B = s.shaft; q = A.C[i]-O; q = q-B[0]*(q@B[0]); E += [B[0], -B[0]]
                else: q = A.C[i]*(1, 1, 0)
                if np.linalg.norm(q) > 1: q = q/np.linalg.norm(q); E += [q, -q]
                for e in E: D[x, nd[x]] = e; nd[x] += 1
        return D, nd
    def step(s, todo, alive, act, unit=-1, deep=0, packs=()):
        """takes the pieces todo out of what stands. -> list of (pieces in the order of leaving, legs, unit, soft, blocked by)"""
        A = s.A; todo = np.asarray(todo, np.int64); packs = list(packs)
        if packs: todo = todo[~np.isin(todo, np.concatenate(packs))]
        if not len(todo): return s.bodies(packs, alive, act, unit, deep)[0]
        o = np.lexsort((A.num[todo], A.k[todo], np.round(np.prod(A.bh[A.ib[todo]]+.5, axis=1), 0), A.rank[todo])); todo = todo[o]; out = []; n = len(todo); done = np.zeros(n, np.uint8); D, nd = s.table(todo); wait = np.full(D.shape[:2], -1, np.int64); stage = 0; tried = collections.Counter(); size = {}; failed = set(); seen = -1; rounds = 0
        def peel_():
            while True:
                q, w, v, f = peel(todo, D, nd, wait, done, act, alive, A.S, A.G, INF, A.stat); [out.append((todo[x], ((D[x, k], INF),), unit, int(t), None)) for x, k, t in zip(q, w, f)]
                if A.stat[1] > .5*len(A.K): A.grow(); continue
                say('stage', stage, 'peeled', len(q), 'left', int((done == 0).sum()), 'asked', A.stat[:3].tolist()) if s.talk else None; return len(q)
        def soft_out(test):                     # pieces nobody carries in as a rigid body leave at once, by name and with the reason
            n = 0
            for x in np.flatnonzero(done == 0):
                w = test(A.kinds[A.k[todo[x]]])
                if w: done[x] = 1; alive[todo[x]] = 0; out.append((todo[x], (), unit, 0, w)); n += 1
            return n
        soft_out(placed); peel_()
        if packs:
            D, nd = s.table(todo, True); wait = np.full(D.shape[:2], -1, np.int64); stage = 1; peel_(); go = True
            while go and packs: o, packs = s.bodies(packs, alive, act, unit, deep, False); out += o; go = len(o) > 0; peel_()
        while not done.all():
            left = np.flatnonzero(done == 0); O = s.races(todo[left], act[alive[act] > 0], alive, unit)
            if O: out += O; done[np.isin(todo, [o[0] for o in O])] = 1; peel_(); continue
            if stage == 0:                      # further directions
                D, nd = s.table(todo, True); wait = np.full(D.shape[:2], -1, np.int64); stage = 1; peel_(); continue
            if soft_out(soft): peel_(); continue
            cur = act[alive[act] > 0]; got = 0
            for x in left:                      # two or three legs; what worked for one copy is tried first for the next, in its own frame and round the axis
                i = todo[x]; k = A.ib[i]; kk = A.k[i]; Z = s.round(i); path = None
                for how, w in s.paths.get(kk, []):
                    B = A.R[i] if how else Z; path = [(B@q[0], *q[1:]) for q in w]
                    if s.free(i, path, cur): break
                    path = None
                if path is None:
                    if x in failed: continue
                    for q in (k, ('kind', kk)):           # asked again when a third of what stood in this step has gone since
                        if len(left) < .67*size.get(q, 0): tried[q] = 0
                    if tried[k] > 1 or tried[('kind', kk)] > 5: continue
                    tried[k] += 1; tried[('kind', kk)] += 1; size[k] = size[('kind', kk)] = len(left); Y = []
                    W_ = [np.asarray(d, float) for d in A.ways(i)]                    # its own axes first: a screw goes along itself, not nearly so
                    for d in [*W_[:6], Z[:, 2], -Z[:, 0], Z[:, 0], -Z[:, 2], Z[:, 1], -Z[:, 1], *W_[6:]]:
                        if len(Y) < 14 and all(d@y < (.999 if len(Y) < 8 else .97) for y in Y): Y.append(d)
                    DD = np.array(Y); e = 2*np.abs(DD@A.R[i])@A.bh[k]; r = s.reach(i); lens = np.sort(np.stack([e*.5+3, e*1.05+5, np.full(len(e), 300.), np.full(len(e), 1000.), np.full(len(e), max(1500., .6*r)), np.full(len(e), max(3000., r))], 1), axis=1); res = np.zeros((3, 2)); hand = s.room(i, cur, Y) if A.loose[k] else None; m = 0 if hand else legs(i, DD, lens, cur, A.S, A.G, A.stat, res, 3000)
                    if hand: path = hand
                    elif m:
                        path = [(DD[int(res[q, 0])], res[q, 1] if q < m-1 else INF) for q in range(m)]
                    else: path = s.hinted(i, cur) or s.twin(i, cur, out) or s.tilted(i, cur) or (None if A.loose[k] else s.room(i, cur, Y)) or s.wriggled(i, kk, cur)
                    if path:
                        L_ = s.paths.setdefault(kk, []); L_[:0] = [(1, [(A.R[i].T@q[0], *q[1:]) for q in path]), (0, [(Z.T@q[0], *q[1:]) for q in path])]; del L_[8:]; tried[k] = 0; tried[('kind', kk)] = 0
                    if not path: failed.add(x)
                if path: done[x] = 1; alive[i] = 0; out.append((i, tuple(path), unit, 0, None)); got += 1
            if A.stat[1] > .5*len(A.K): A.grow()
            if got: peel_(); continue
            # before anything is taken out by force: the copies that were not asked yet, and, if something has gone since, once more those that failed
            rest = [x for x in left if x not in failed]
            if rest and rounds < max(12, min(60, len(rest)//4)): tried.clear(); rounds += 1; continue
            if seen != len(left): seen = len(left); failed.clear(); tried.clear(); rounds = 0; continue
            g = s.unit(todo[left], cur, len(todo)) if deep < 3 else None
            if g is not None:
                d, M = g; s.units += 1; u = s.units; al = np.zeros(A.n, np.uint8); al[M] = 1; inner = s.step(M, al, M.copy(), u, deep+1); alive[M] = 0; done[np.isin(todo, M)] = 1; out.append((M, ((d, INF),), unit, 0, ('unit', u, inner))); peel_(); continue
            if packs:                           # what stood in their way may be gone by now
                o, packs = s.bodies(packs, alive, act, unit, deep, False); out += o
                if not o: o, packs = s.bodies(packs, alive, act, unit, deep, 1); out += o
                peel_(); continue
            # nothing goes: the piece with the fewest in its way is taken out by force and counted as blocked, with all its copies that are left
            best = None
            for x in left[np.unique(A.ib[todo[left]], return_index=True)[1]]:
                for k in range(nd[x]):
                    r, c = A.ask(todo[x], D[x, k], INF, near=cur, every=True); r = r[c == 2]
                    if best is None or (len(r), A.size[A.ib[todo[x]]]) < best[0]: best = ((len(r), A.size[A.ib[todo[x]]]), x, k, r)
            b = A.ib[todo[best[1]]]; s.far.setdefault(int(A.k[todo[best[1]]]), s.howfar(todo[best[1]], D[best[1], :nd[best[1]]], cur))
            for x in left:
                if A.ib[todo[x]] == b:
                    k = best[2]; r, c = A.ask(todo[x], D[x, k], INF, near=cur, every=True); done[x] = 1; alive[todo[x]] = 0; out.append((todo[x], ((D[x, k], INF),), unit, 0, r[c == 2].copy()))
            peel_()
        return out+(s.bodies(packs, alive, act, unit, deep)[0] if packs else [])
    def howfar(s, i, D, cur):
        """of a piece without a way: along which straight way it comes furthest, how far (mm, to 3 m), and what stops it there: the smallest change of a shape is read from this"""
        A = s.A; best = None
        for d in D:
            lo, hi = 0., 3000.
            while hi-lo > .5: m = (lo+hi)/2; r, c = A.ask(i, d, m, near=cur); lo, hi = (lo, m) if len(r) and c[0] == 2 else (m, hi)
            r, c = A.ask(i, d, hi, near=cur, every=True)
            if best is None or lo > best[0]+1: best = (round(lo, 1), [round(float(v), 2) for v in d], sorted({A.kinds[A.k[j]] for j in r[c == 2]})[:4], round(2*float(np.abs(d@A.R[i])@A.bh[A.ib[i]])))
        return best
    def bodies(s, packs, alive, act, unit, deep, last=True):
        """bodies built on their own bench before (a gearbox with its motor, a cabinet with what is in it) leave whole and are then taken apart; at the end, one that finds no way is taken out by force and counted as blocked. -> list of leavings, bodies left"""
        A = s.A; out = []; packs = list(packs)
        def off(M, path): s.units += 1; u = s.units; al = np.zeros(A.n, np.uint8); al[M] = 1; inner = s.step(M, al, M[np.argsort(-A.rad[M], kind='stable')], u, deep+1); alive[M] = 0; out.append((M, tuple(path), unit, 0, ('unit', u, inner)))
        while packs:
            got = 0
            for M in list(packs):
                alive[M] = 0; cur = act[alive[act] > 0]; path = s.body(M, cur)
                if path is None: alive[M] = 1; continue
                off(M, path); packs = [p for p in packs if p is not M]; got += 1
            if not got:
                if not last or (last is not True and out): break
                M = packs.pop(0); alive[M] = 0; path = s.body(M, act[alive[act] > 0]); by = s.nearest
                if path is None and len(M) <= 60 and deep < 3: alive[M] = 1; out += s.step(M, alive, act, unit, deep+1); continue      # a small body that does not go whole is put together where it stands
                off(M, path or [(s.nearest_way, INF)])
                if path is None: out[-1] = (*out[-1][:4], (*out[-1][4], by)); say('  no way for the body of', len(M), 'pieces with', A.name(M[np.argmax(A.rad[M])]), collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in by).most_common(6))
        return out, packs
    def body(s, M, cur):
        """way of a whole body: one leg, else two or three. Its largest pieces are asked first, then all"""
        A = s.A; big = M[np.argsort(-A.rad[M], kind='stable')]; i = big[0]; kk = ('body', A.k[i], len(M)); Z = s.round(i); s.nearest = None; few = big[:12]
        def ok(path):
            for I in (few, M):
                o = np.zeros(3)
                for q, (d, l) in enumerate(path):
                    by = crowd_(A, I, cur, d, l, o, int(q == 0))
                    if by:
                        return False
                    o = o+d*(0 if l >= INF else l)
            return True
        if WAYS and (np.char.startswith(np.array(A.kinds)[A.k[M]].astype(str), 'hub.pitch_gear_stage')).any():
            for w in WAYS:                      # found by the owner of the hub; swept here like any other
                path = [(np.array(q[:3], float)/np.linalg.norm(q[:3]), q[3] or INF) for q in w]
                if ok(path): return path
        for how, w in s.paths.get(kk, []):
            B = A.R[i] if how else Z; path = [(B@d, l) for d, l in w]
            if ok(path): return path
        Y = []
        for d in [np.array([0., 0, 1]), Z[:, 2], -Z[:, 0], Z[:, 0], -Z[:, 2], Z[:, 1], -Z[:, 1], *[A.R[i]@d for d in A.dirs[A.ib[i]] if True]] if A.dirs[A.ib[i]] is not None else [np.array([0., 0, 1]), Z[:, 2], -Z[:, 0], Z[:, 0], -Z[:, 2], Z[:, 1], -Z[:, 1], *[A.R[i]@d for d in A.own(A.ib[i])]]:
            if len(Y) < 14 and all(d@y < .97 for y in Y): Y.append(d)
        def found(path): s.paths.setdefault(kk, [])[:0] = [(1, [(A.R[i].T@d, l) for d, l in path]), (0, [(Z.T@d, l) for d, l in path])]; return path
        for d in Y:
            if ok([(d, INF)]): return found([(d, INF)])
        if s.tries[kk] > 1: s.nearest_way, s.nearest = min(((d, crowd_(A, M, cur, d)) for d in Y), key=lambda q: len(q[1])); return None
        s.tries[kk] += 1; r = max(1000., s.reach(i)); lens = sorted({150., 400., 900., 1800., r}); stop = A.stat[2]+20000; first = []
        for d in Y:
            for l in lens:
                if crowd_(A, few, cur, d, l): break
                first.append([(d, l)])
        for deep in (2, 3):
            nxt = []
            for p in sorted(first, key=lambda p: sum(l for _, l in p)):
                o = sum(d*l for d, l in p)
                for d in Y:
                    if abs(d@p[-1][0]) > .97: continue
                    if A.stat[2] > stop: break
                    if not crowd_(A, few, cur, d, INF, o, 0) and ok(p+[(d, INF)]): return found(p+[(d, INF)])
                    if deep == 2:
                        for l in lens:
                            if crowd_(A, few, cur, d, l, o, 0): break
                            nxt.append(p+[(d, l)])
            first = nxt
        s.nearest_way, s.nearest = min(((d, crowd_(A, M, cur, d)) for d in Y), key=lambda q: len(q[1])); return None
    def round(s, i):
        """frame of a piece: outwards from the axis, round it, along it"""
        O, a = (s.shaft[0], s.shaft[1][0]) if s.shaft is not None else (np.zeros(3), np.array([0., 0, 1])); q = s.A.C[i]-O; q = q-a*(q@a); n = np.linalg.norm(q); u = q/n if n > 1 else np.linalg.svd(np.outer(a, a))[0][:, 1]; return np.stack([u, np.cross(a, u), a], 1)
    def reach(s, i): Z = s.round(i); O = s.shaft[0] if s.shaft is not None else np.zeros(3); return float((s.A.C[i]-O)@Z[:, 0])
    def free(s, i, path, cur): return not (len(path) > 2 and any(len(w) > 2 for w in path) and walk(s.A, i, path, cur, coarse=5)[0]) and not walk(s.A, i, path, cur)[0]
    def races(s, left, cur, alive, unit):
        """balls, rollers and spacers in a closed race: round to the filling hole, the nearest first, and out through it. The hole is where its plug belongs"""
        A = s.A; out = []; name = np.array(A.kinds)
        for ball, plug in RACES:
            I = np.array([i for i in left if re.search(ball, name[A.k[i]])], np.int64); P = np.array([i for i in np.flatnonzero(np.array([re.search(plug, n) is not None for n in name])[A.k]) if not alive[i]], np.int64)
            if not len(I) or not len(P) or ball in s.stuck_race: continue
            for p in P:
                fr = A.frame[p]; a, o = s.axis(fr) if not ball.startswith('^transition') else (np.array([0., 0, 1]), A.C[np.flatnonzero(np.array([re.search(ball, n) is not None for n in name])[A.k])].mean(0)); q = A.C[p]-o; h = q@a; rp = np.linalg.norm(q-h*a); D = A.C[I]-o; hb = D@a; V = D-hb[:, None]*a; rb = np.linalg.norm(V, axis=1); mine = (np.abs(hb-h) < 30) & (A.frame[I] == fr) & (alive[I] > 0); u = (q-h*a)/rp; w = np.cross(a, u); ang = np.degrees(np.arctan2(V@w, V@u))
                for x in sorted(np.flatnonzero(mine), key=lambda x: abs(ang[x])):
                    i = I[x]; now = cur[alive[cur] > 0]; e = u*(1 if rp > rb[x] else -1)
                    for g in (-ang[x], -ang[x]-360*np.sign(-ang[x] or 1)):
                        path = [(a, float(g), 'round', *map(float, o)), (e, INF)]
                        if not walk(A, i, path, now)[0]: break
                        path = [(a, float(g), 'round', *map(float, o)), (e, 400.), (a, INF)]
                        if not walk(A, i, path, now)[0]: break
                        path = None
                    if path is None:                      # the first to leave a full row
                        for way in ([(a, float(-ang[x]), 'round', *map(float, o)), (e, INF)], [(a, float(-ang[x]), 'round', *map(float, o)), (e, 400.), (a, INF)]):
                            if last_of_row(A, i, way, now[now != i]): path = way; break
                        if path is None: s.stuck_race.add(ball); break
                        alive[i] = 0; out.append((i, tuple(path), unit, 0, ROW)); continue
                    alive[i] = 0; out.append((i, tuple(path), unit, 0, None))
        return out
    stuck_race = set()
    def axis(s, frame):
        """turning axis of a frame: the tower's for the yaw bearing, the blade's for a pitch bearing"""
        if frame.startswith(('pitch', 'blade')): F = np.array(json.loads((OUT/'now/closed/frames.json').read_text())[frame], float); return F[:3, 2]/np.linalg.norm(F[:3, 2]), F[:3, 3]*(1000 if abs(F[:3, 3]).max() < 1000 else 1)
        return np.array([0., 0, 1]), np.zeros(3)
    def room(s, i, cur, Y):
        """a piece that is carried in the hand: one or two legs from its seat to a place where it has free space all round. A person stands there and carries it on"""
        A = s.A
        if not carried(A, i): return None
        b = A.ib[i]; stop = A.stat[2]+4000; first = []; side = [np.array(d) for d in Y]+[np.array(d, float) for d in ((0, 0, 1), (0, 0, -1))]; Z = s.round(i); side += [math.cos(math.radians(w))*-Z[:, 0]+math.sin(math.radians(w))*Z[:, 1] for w in (30, -30, 60, -60, 120, -120)]
        for d in Y:
            e = 2*float(np.abs(d@A.R[i])@A.bh[b])
            for l in sorted({round(e*.5+3, 1), round(e*1.05+5, 1), round(e*1.05+65, 1), round(e*1.05+160, 1), 300., 450., 700.}):
                r, c = A.ask(i, d, l, near=cur)
                if len(r) and c[0] == 2:             # as far as it goes: a screw may just clear its flange before its head meets what is above
                    a, z = first[-1][0] if first and first[-1][2] is d else 0., l
                    while z-a > 4: q = (a+z)/2; r, c = A.ask(i, d, q, near=cur); a, z = (a, q) if len(r) and c[0] == 2 else (q, z)
                    a = math.floor(a-1)
                    if a > .3*e and a > 8: first.append((a, len(first), d)); first += [(a-u, len(first)+u, d) for u in (15, 45, 70, 100) if a-u > .5*e]; w = in_room(A, i, d*a, cur)      # a little short of the end too: hard against what stops it there is no way to the side
                    else: break
                    if w < 0: return [(d, a)]
                    break
                if in_room(A, i, d*l, cur) < 0: return [(d, l)]
                first.append((l, len(first), d))
        for l, _, d in sorted(first):
            e = np.eye(3)[np.argmin(np.abs(d))]; u = np.cross(d, e); u /= np.linalg.norm(u); v = np.cross(d, u); more = [u*math.cos(math.radians(w))+v*math.sin(math.radians(w)) for w in range(0, 360, 30)]
            for f in side+[m for m in more if all(m@q < .97 for q in side)]:
                if abs(f@d) > .97: continue
                for m in (150., 300., 450., 600., 800., 1200.):
                    if A.stat[2] > stop: return None
                    if len(A.ask(i, f, m, off=d*l, near=cur, rest_ok=0)[0]): break
                    if in_room(A, i, d*l+f*m, cur) < 0: return [(d, l), (f, m)]
        return None
    def hinted(s, i, cur):
        """ways with more legs than the search tries, told by hand for a kind; like every proposal they are walked whole before they count"""
        A = s.A
        for rx, f in HINTS:
            if re.search(rx, A.kinds[A.k[i]]):
                for path in f(A, i):
                    if s.free(i, path, cur): return path
        return None
    def twin(s, i, cur, out):
        """one of a row: straight to the empty place of a like piece that has left, and out on the way of that one. Only a proposal: the whole of it is walked before it counts"""
        A = s.A; J = [(float(np.linalg.norm(A.C[o[0]]-A.C[i])), n) for n, o in enumerate(out) if o[4] is None and np.ndim(o[0]) == 0 and len(o[1]) in (1, 2, 3) and A.k[o[0]] == A.k[i] and np.abs(A.bh[A.ib[o[0]]]-A.bh[A.ib[i]]).max() < 1]
        for l, n in sorted(J)[:3]:
            j, way = out[n][0], out[n][1]
            if l < 1 or np.abs(A.R[j]-A.R[i]).max() > 1e-3: continue
            path = [((A.C[j]-A.C[i])/l, l), *way]
            if s.free(i, path, cur): return path
        return None
    def tilted(s, i, cur):
        """a long piece: lifted, moved towards the middle, tilted about a level axis, and out"""
        A = s.A; b = A.ib[i]
        if A.size[b] < 1500: return None
        ax = A.R[i][:, np.argmax(A.bh[b])]; up = np.array([0., 0, 1]); a = np.cross(ax, up); n = np.linalg.norm(a)
        if n < .3: return None
        a /= n; Z = s.round(i); outs = [up, -up] if s.shaft is None else [up, Z[:, 0], Z[:, 2], -Z[:, 2], -up]; p = pose(A, i)
        n = 0; ways = []
        for lift in (150., 600., 1500.):
            for sh in (0., 600.):
                if sh > s.reach(i): continue
                w = [(up, lift), *([(-Z[:, 0], sh)] if sh else [])]; ways += [(up*lift-Z[:, 0]*sh, w)] if not walk(A, i, w, cur, part=True)[0] else []
        for deg in (25, -25, 35, -35, 50, -50):
            Q = turned(a, deg)
            for o, w in ways:
                A.R[i] = Q@p[0]; A.T[i] = p[2]+Q@(p[1]-p[2])+o; A.C[i] = p[2]+o; good = [d for d in outs if not len(A.ask(i, d, INF, near=cur, rest_ok=0)[0])]; put(A, i, p)
                for d in good[:1]:
                    n += 1; path = [*w, (a, deg, 'turn'), (d, INF)]
                    if s.free(i, path, cur): return path
                    if n > 9: return None
        return None
    def wriggled(s, i, kk, cur):
        """the search below is dear: a kind that failed six times in a step is asked again only when a third of what stood then has gone, or after one of its copies came out"""
        n, size = s.wr.get(kk, (0, len(cur)))
        if len(cur) < .67*size: n, size = 0, len(cur)
        if n >= 6: return None
        p = s.wriggle(i, cur); s.wr[kk] = (0 if p else n+1, len(cur) if p or not n else size); return p
    def wriggle(s, i, cur, asks=6000, turns=30):
        """a plate or bar under the lip of a flange: a little up, down or to the middle, tilted about one of its own axes, to the middle if need be, and out. Only a proposal, like every other way: the whole of it is walked before it counts"""
        A = s.A; b = A.ib[i]
        if A.size[b] < 200: return None
        Z = s.round(i); up = np.array([0., 0, 1]); In = -Z[:, 0] if s.shaft is None else -up; stop = A.stat[2]+asks; p = pose(A, i); starts = []; n = 0; small = carried(A, i); side = np.cross(up, In); side /= max(np.linalg.norm(side), 1e-9)
        for h in (0., 25., 80., 200., 500., -80., -300.):
            for q in (0., 40., 150., 400.):
                w = [*([(up*np.sign(h), abs(h))] if h else []), *([(In, q)] if q else [])]
                if not w or not walk(A, i, w, cur, part=True)[0]: starts.append((up*h+In*q, w))
        for deg in (15, 30, 50, 75, 90):
            for sg in (1, -1):
                for a in np.argsort(-A.bh[b]):
                    ax = A.R[i][:, a]; Q = turned(ax, sg*deg)
                    for o, w in starts:
                        if A.stat[2] > stop or n >= turns: return None
                        A.R[i] = Q@p[0]; A.T[i] = p[2]+Q@(p[1]-p[2])+o; A.C[i] = p[2]+o; end = None
                        try:
                            if len(A.ask(i, up, .5, near=cur, rest_ok=0)[0]): continue           # it does not even stand free there
                            for d in (up, In, -up, side, -side):
                                if not len(A.ask(i, d, INF, near=cur, rest_ok=0)[0]): end = [(d, INF)]; break
                            if end is None:
                                for d, m in ((In, 300.), (In, 700.), (In, 1300.), (up, 300.), (-up, 300.)):
                                    if len(A.ask(i, d, m, near=cur, rest_ok=0)[0]): continue
                                    if small and in_room(A, i, d*m, cur) < 0: end = [(d, m)]; break
                                    e = next((f for f in (up, -up, side, -side) if abs(f@d) < .9 and not len(A.ask(i, f, INF, off=d*m, near=cur, rest_ok=0)[0])), None)
                                    if e is not None: end = [(d, m), (e, INF)]; break
                        finally: put(A, i, p)
                        if end is None: continue
                        n += 1; path = [*w, (ax.copy(), float(sg*deg), 'turn'), *end]
                        if s.free(i, path, cur): return path
        return None
    def unit(s, left, cur, total, most=400):
        """pieces that lock each other but leave together: the smallest such body"""
        A = s.A; mine = np.zeros(A.n, bool); mine[left] = True; best = None
        for i in left[np.unique(A.ib[left], return_index=True)[1]]:
            D = [A.R[i]@d for d in A.dirs[A.ib[i]]]
            for d in D:
                M = [i]; A.G[i] = 1; q = 0; ok = True
                while q < len(M) and ok:
                    r, c = A.ask(M[q], d, INF, near=cur, every=True); q += 1
                    for j in r[c == 2]:
                        if not mine[j] or len(M) >= (most if best is None else len(best[1])-1): ok = False; break
                        M.append(int(j)); A.G[j] = 1
                A.G[M] = 0
                if ok and len(M) > 1 and len(M) < total and (best is None or len(M) < len(best[1])): best = (d, np.array(M))
                if best is not None and len(best[1]) == 2: return best
        return best
# ======================================================================== putting it on file
def runs_of(A, out, w0=None):
    """removal list -> runs in the order of arrival"""
    R = []; U = []
    def loc(i, legs): r = A.R[i].T; f = lambda x: round(float(x), 4)+0.; return [[*map(f, r@np.asarray(w[0])), 0 if w[1] >= INF else round(float(w[1]), 4 if len(w) > 3 else 1), *([w[2], *map(f, r@(np.asarray(w[3:6])-A.T[i]))] if len(w) > 3 else w[2:])] for w in legs]
    def walk(out, R):
        for m, legs, unit, soft_, by in reversed(out):
            if isinstance(by, tuple) and by[0] == 'unit':
                inner = []; walk(by[2], inner); R.extend([[*r[:3], {**r[3], 'unit': by[1]}] if 'unit' not in r[3] else r for r in inner]); R.append(['@unit', str(by[1]), [[*(round(float(x), 5) for x in d), 0 if l >= INF else round(float(l), 1)] for d, l in legs], {'blocked': 1} if len(by) > 3 else {}]); continue
            i = int(m); k = A.kinds[A.k[i]]; e = {} if by is None else {'last' if by == ROW else 'soft': by} if isinstance(by, str) else {'blocked': 1}; w = loc(i, legs); n = int(A.num[i])
            if R and R[-1][0] == k and R[-1][2] == w and R[-1][3] == e: R[-1][1].append(n)
            else: R.append([k, [n], w, e])
    walk(out, R)
    for r in R:
        if isinstance(r[1], list): r[1] = spell(r[1])
    return R
def spell(L):
    """numbers in their order: 5,6,7 -> 5-7; 7,6,5 -> 7-5"""
    out = []; a = 0
    while a < len(L):
        b = a; s = L[a+1]-L[a] if a+1 < len(L) else 0
        if s in (1, -1):
            while b+1 < len(L) and L[b+1]-L[b] == s: b += 1
        if b-a >= 2: out.append(f'{L[a]}-{L[b]}'); a = b+1
        else: out.append(str(L[a])); a += 1
    return ','.join(out)
FOLLOW = [('cover.lift_rib_end_bolt', 'cover.lift_rib_end_plate'), ('cover.lift_insulation_pin', 'cover.lift_insulation_mat')]
THROUGH = [(r'^tower\.(smoke_pipe|lamp_conduit|antenna_cable)_(split_sleeve|clip)$', r'^tower\.(smoke_pipe|lamp_conduit|antenna_cable)_step_'), (r'^tower\.cable_rack_(bolt|splice)', r'^tower\.cable_rack_rail'), (r'^tower\.cable_rack_splice_', r'^tower\.cable_rack_splice$'), (r'^tower\.air_duct_(collar|split_collar|hanger|strut|band|bolt)', r'^tower\.air_duct(_length_\d+)?$')]
def assign(A):
    """step number of every piece; -1 where none takes it"""
    st = np.full(A.n, -1, np.int64); names = np.array(A.kinds)
    for turn in (True, False):
        for q, s in enumerate(STEPS):
            if s['first'] != turn: continue
            for t, where in s['take']:
                m, rx = t.split(':', 1); rx = re.compile(rx); k = np.array([n.startswith(m+'.') and rx.search(n.split('.', 1)[1]) is not None for n in names]); I = np.flatnonzero(k[A.k] & (st < 0))
                if len(I) and where is not None: I = I[where(A, I)]
                st[I] = q
    for kid, of in FOLLOW:                             # goes with the nearest piece it belongs to, whatever side of a line its own middle lies on
        I = A.pieces(kid); J = A.pieces(of)
        if len(I) and len(J):
            for i in I: j = J[np.argmin((np.maximum(np.maximum(A.lo[J]-A.C[i], A.C[i]-A.hi[J]), 0)**2).sum(1)+1e-6*((A.C[J]-A.C[i])**2).sum(1))]; st[i] = st[j]
    # cover: a flange comes with the skin it is glued to; a bolt with the later of the parts it joins; washer, nut and spacer with their bolt
    H = lambda rx: np.flatnonzero(np.array([re.search(rx, n) is not None for n in names])[A.k] & (st >= 0)); Q_ = r'^cover\.((lift_|ustar_)?(panel|main_joint|rear|rib_end)_'; six = np.vstack([np.eye(3), -np.eye(3)])
    def touch(i, J): J = J[(np.maximum(A.lo[J]-A.hi[i], A.lo[i]-A.hi[J]).max(1) < 4)]; return {int(j) for d in six for j in A.ask(i, d, 4., near=J, every=True)[0]} if len(J) else set()
    SK = H(r'^cover\.\w*(outer|inner)_skin(_cut)?$'); JF = H(r'^cover\.(lift_|ustar_)?joint_flange(_cut)?$'); RB = H(r'^cover\.\w*(rib_top_hat|rib_end_plate)(_cut)?$')
    for i in JF:
        t = [int(st[j]) for j in touch(i, SK)]
        if t: st[i] = max(set(t), key=t.count)
    B_ = H(Q_+'bolt)$'); hold = np.concatenate([JF, RB])
    for i in B_:
        t = [int(st[j]) for j in touch(i, hold)]
        if t: st[i] = max(t)
    for w in H(Q_+'(washer|nut|spacer))$'):
        if len(B_): j = B_[np.argmin((np.maximum(np.maximum(A.lo[B_]-A.C[w], A.C[w]-A.hi[B_]), 0)**2).sum(1)+1e-6*((A.C[B_]-A.C[w])**2).sum(1))]; st[w] = st[j] if np.linalg.norm(A.C[j]-A.C[w]) < 120 else st[w]
    # what holds a piece that runs through a joint of the tower comes with it, after the joint, not with the section below
    t8 = next(q for q, s in enumerate(STEPS) if s['id'] == 'tower-8')
    for small, long_ in THROUGH:
        L = np.flatnonzero((st == t8) & np.array([re.search(long_, n) is not None for n in names])[A.k])
        for i in np.flatnonzero(np.array([re.search(small, n) is not None for n in names])[A.k]) if len(L) else ():
            if (np.maximum(A.lo[L]-A.hi[i], A.lo[i]-A.hi[L]).max(1) < 5).any(): st[i] = t8
    st[np.array([n in ('tower.rescue_bag', 'tower.rescue_hook') for n in names])[A.k] & (A.C[:, 2] > 104000) & (A.C[:, 2] < 106000)] = t8      # the rescue bags hang under the studs of the joint at 106 m: they are hung up when those are tight
    door = np.array([n.startswith('tower.lift_door_') for n in names])[A.k]
    if (st[door] == t8).any(): st[door] = t8      # the door of the lift stands over the joint at 106 m: frame, mesh, rail and handle come together after that joint
    st[np.array([n.startswith('turner.') for n in names])[A.k]] = -2      # a tool: no step of the machine brings it
    return st
# steps that may not be called proven until the question is answered (the check asks for itself)
OPEN = {i: w for i in HUB_STEPS for w in [hub_held(i)] if w}
OPEN.update(SETTLE)
def words_of(rx):
    """the alternatives of a pattern of the story, '^(a|b_(c|d))' -> ^a, ^b_(c|d)"""
    m = re.fullmatch(r'(\^?)\((.*)\)(\$?)', rx)
    if not m or m[2].startswith('?'): return [rx]
    out = ['']; deep = 0
    for c in m[2]:
        deep += (c in '([')-(c in ')]')
        if c == '|' and not deep: out.append('')
        elif deep < 0: return [rx]
        else: out[-1] += c
    return [m[1]+x+m[3] for x in out]
# kinds an owner has announced: the story names them already, their absence is told but stops nothing
SOON = ('stator:^seal_arm_mount', 'cover:^relief_(flap|mesh)')
# kinds that leave with the shapes drawn now: with the thicker bedplate its ribs, gussets, the caps on the nuts of its nose joint, ladder and door step; with the tower that hangs its floors from the flanges what was welded to the wall. The story names them as long as they are built
LEAVES = ('bed-1 yaw:^belly_rib', 'bed-1 yaw:^flank_rib', 'bed-1 yaw:^foot_gusset', 'bed-1 yaw:^nose_flange_gusset', 'bed-1a yaw:^nose_ladder', 'nac-2 yaw:^nose_nut_cap', 'nac-4a yaw:^door_step', 'nac-5 deck:^small_bolt_', *(f't{k}-1 tower:^{w}' for k in (1, 2, 3, 4) for w in ('lifting_pad', 'damper_wall_eye')))
def unbuilt(mods):
    """words of the story that no kind answers to"""
    K = {m: [p['name'] for p in json.loads((MOD/m/'closed/parts.json').read_text())] for m in mods if m != 'base' and (MOD/m/'closed/parts.json').exists()}; T = {(s['id'], t) for s in STEPS+EXCHANGE for t, _ in s['take'] if t not in SOON}
    X = sorted({f'{i} {m}:{w}' for i, t in T for m, rx in [t.split(':', 1)] if m in K for w in words_of(rx) if not any(re.search(w, k) for k in K[m])}); gone = [x for x in X if x in LEAVES]
    if gone: say('named in the story, gone from the shapes as planned:', *gone)
    return [x for x in X if x not in LEAVES]
def needs(b, seen=None):
    """modules whose pieces come to a bench, with the benches that are joined there"""
    seen = set() if seen is None else seen; M = set(); L = [b]
    while L:
        c = L.pop()
        for s in STEPS:
            if s['bench'] == c: M |= {t.split(':')[0] for t, _ in s['take']}; L += [j for j, _ in s['join']]
    return M
def content(A, st, b):
    out = [np.flatnonzero(np.isin(st, [q for q, s in enumerate(STEPS) if s['bench'] == b]))]
    for s in STEPS:
        if s['bench'] == b: out += [content(A, st, j) for j, _ in s['join']]
    return np.concatenate(out)
def reach_(P, T):
    """smallest distance from the points P to the triangles T (n, 3, 3)"""
    best = np.inf; a, b, c = T[:, 0], T[:, 1], T[:, 2]; n = np.cross(b-a, c-a); l = np.linalg.norm(n, axis=1); k = l > 1e-9; a, b, c, n = a[k], b[k], c[k], n[k]/l[k][:, None]
    for p in P:
        ins = np.ones(len(a), bool); e_ = np.full(len(a), np.inf)
        for u, v in ((a, b), (b, c), (c, a)): w = v-u; ins &= np.einsum('ij,ij->i', np.cross(w, p-u), n) >= 0; f = np.clip(np.einsum('ij,ij->i', p-u, w)/np.maximum((w*w).sum(1), 1e-12), 0, 1); e_ = np.minimum(e_, np.linalg.norm(p-u-w*f[:, None], axis=1))
        best = min(best, np.where(ins, np.abs(np.einsum('ij,ij->i', p-a, n)), e_).min())
    return best
def groups(A, I, packs, gap=2.):
    """the pieces of I that belong to bodies built before: of one pattern, in one frame, box touching box"""
    out = []; names = np.array(A.kinds); free = np.ones(len(I), bool)
    pick = lambda t: np.array([n.startswith(t.split(':', 1)[0]+'.') and re.search(t.split(':', 1)[1], n.split('.', 1)[1]) is not None for n in names])
    for t in packs:
        mixed = isinstance(t, str) and t.startswith('&'); t = t[1:] if mixed else t         # & before a pattern: what turns and what stands in it are one body (a slip ring in its housing)
        if isinstance(t, tuple):                         # (large piece, what is fixed to it): each large piece with those that are nearest to it, not all in one
            S_ = I[pick(t[0])[A.k[I]] & free]; J = I[pick(t[1])[A.k[I]] & free]; W = lambda i: A.V[A.vo[A.ib[i]]:A.vo[A.ib[i]+1]].astype(float)@A.R[i].T+A.T[i]; T_ = {i: W(i)[A.F[A.fo[A.ib[i]]:A.fo[A.ib[i]+1]]] for i in S_}; of = {i: [i] for i in S_}
            for j in J:
                P = W(j); P = P[::max(1, len(P)//40)]; near = [i for i in S_ if A.frame[i] == A.frame[j] and np.linalg.norm(A.C[i]-A.C[j]) < A.rad[i]+A.rad[j]]; r = [reach_(P, T_[i]) for i in near]
                if r and min(r) < 5: of[near[int(np.argmin(r))]].append(j)
            out += [np.array(q) for q in of.values() if len(q) > 1]; free[np.isin(I, np.concatenate([[], *of.values()]))] = False; continue
        k = pick(t); J = np.flatnonzero(k[A.k[I]] & free); free[J] = False; J = I[J]; h = np.einsum('nij,nj->ni', np.abs(A.R[J]), A.bh[A.ib[J]])+gap/2; c = A.C[J]; up = np.arange(len(J)); f = np.unique(A.frame[J], return_inverse=True)[1]*(not mixed)
        def root(x):
            while up[x] != x: up[x] = up[up[x]]; x = up[x]
            return x
        for x in range(len(J)):
            for y in np.flatnonzero((np.abs(c[x+1:]-c[x]) < h[x+1:]+h[x]).all(1) & (f[x+1:] == f[x]))+x+1: up[root(y)] = root(x)
        r = np.array([root(x) for x in range(len(J))]); out += [J[r == q] for q in np.unique(r) if (r == q).sum() > 1]
    return out
def join_way(A, I, P, way):
    """the body I leaves past the pieces P: along the way of the story, else along the best of the axes. -> legs, pairs in the way"""
    best = None
    for d in ([way[0]] if way else [])+[UPW, tuple(-AXIS), tuple(AXIS), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]:
        d = np.asarray(d, float); d = d/np.linalg.norm(d); by = crowd_(A, I, P, d); 
        if best is None or len(by) < len(best[1]): best = (d, by)
        if not len(by) or way: break
    return best
def plan(A, st, b, show, only=None):
    """one bench: the last step first; or only some of its steps, the others leave without being planned"""
    here = np.zeros(A.n, np.uint8); here[content(A, st, b)] = 1; act = np.flatnonzero(here); act = act[np.argsort(-A.rad[act], kind='stable')]; P = Planner(A, (SHAFT[0], np.stack([BLADE[int(b[2])-1], *np.linalg.svd(BLADE[int(b[2])-1][None])[2][1:]])) if b.startswith('pb') else None if b in ('yring', 'pile', 'landing', 'tp', 'tower', 't1', 't2', 't3', 't4') else SHAFT); res = {}; note = {}; t0 = time.time()
    for q in reversed([q for q, s in enumerate(STEPS) if s['bench'] == b]):
        s = STEPS[q]
        if only and s['id'] not in only:
            here[st == q] = 0
            for j, _ in s['join']: here[content(A, st, j)] = 0
            continue
        I = np.flatnonzero((st == q) & (here > 0)); cur = act[here[act] > 0]; out = P.step(I, here, cur, packs=groups(A, I, s['packs'])) if len(I) else []; J = []
        for j, way in reversed(s['join']):
            G = content(A, st, j); here[G] = 0; left = act[here[act] > 0]; d, by = join_way(A, G, left, way) if len(left) and len(G) else (np.array(way[0] if way else UPW, float), []); J.insert(0, dict(bench=j, way=[[*(round(float(x), 5) for x in d), 0]], pieces=int(len(G)), **({'blocked': 1, 'by': [[x, y, n] for (x, y), n in collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in by).most_common(60)]} if len(by) else {})))
            if len(by): say('  joining', j, 'blocked:', len(by), collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in by).most_common(5))
        res[q] = dict(runs=runs_of(A, out), joins=J); bad = stuck(out); K = {}
        for x in bad: r = K.setdefault(A.kinds[A.k[x[0]]], dict(n=0, way=[round(float(v), 2) for v in x[1][0][0]], by=collections.Counter(), far=P.far.get(int(A.k[x[0]])))); r['n'] += 1; r['by'].update({A.kinds[A.k[j]] for j in x[4]})
        SB = stuck_bodies(out); note[s['id']] = dict(bodies=[[A.name(x[0][np.argmax(A.rad[x[0]])]), len(x[0]), [round(float(v), 2) for v in x[1][0][0]], [[a, b_, n] for (a, b_), n in collections.Counter((A.kinds[A.k[x_]], A.kinds[A.k[y]]) for x_, y in x[4][3]).most_common(12)]] for x in SB], kinds=K, joins=[[j['bench'], j.get('by', [])] for j in J if j.get('blocked')])
        say(f'{s["id"]:9s} {len(I):6d} pieces, blocked {len(bad)} pieces and {len(SB)} bodies, not judged {count_soft(out)}, units {P.units}, {time.time()-t0:.0f} s', dict(collections.Counter(A.kinds[A.k[x[0]]] for x in bad).most_common(4))); A.keep()
    f = CACHE/f'blocked_{b}.json'
    if not only: f.write_text(json.dumps(note))
    for q, r in res.items(): t = CACHE/f'{os.getpid()}.part'; t.write_text(json.dumps(dict(res=r, note=note[STEPS[q]['id']]))); os.replace(t, CACHE/f'plan_{STEPS[q]["id"]}.json')
    return res
# steps whose pieces, though they come one by one, are shown as one body in the great steps: (name, ways to try first)
DRIVE_WAY = HERE/'checks/drive_way.json'; WAYS = [w['way'] for w in json.loads(DRIVE_WAY.read_text())['ways'].values() if w.get('way') and 'pitch_gear_stage_1' in w['kinds']] if DRIVE_WAY.exists() else []      # ways of the whole pitch drives, to be tried first
BODY = {'hub-6': ('spinner', [tuple(-AXIS)]), 'nac-11': ('upper cover', [UPW]), 'nac-11a': ('front side panel', [(0., 1., 0.)]), 'nac-3': ('lower cover', [DNW]), 'gen-3': ('main bearings and rear seal', [tuple(-AXIS)])}
def ranges(x):
    x = sorted(int(v) for v in x); o = []
    for v in x:
        if o and v == o[-1][1]+1: o[-1][1] = v
        else: o.append([v, v])
    return ','.join(str(a) if a == b else f'{a}-{b}' for a, b in o)
def outward(A, G):
    """level, away from the axis of the tower, for a body that stands beside it"""
    c = (np.minimum.reduce(A.lo[G])+np.maximum.reduce(A.hi[G]))[:2]/2; r = np.linalg.norm(c); return [(c[0]/r, c[1]/r, 0.)] if r > 1500 else []
def great(A, st, only=None, old={}, keep=None):
    """the whole machine taken apart in great bodies: every finished bench leaves as one body, its joint taken off before; the pieces of a joint are named, their own ways are the business of the fine steps.
    -> {'pieces': {step: {kind: numbers, '*' = all}}, 'steps': [...]} in the order of assembly. state: planned = the planner found a free way (what is proven stands only in order_great.json, written by the check) | shares (free way, but it lies in a neighbour already where it stands) | blocked"""
    num = collections.Counter(A.k.tolist()); pc = {}; todo = ['sea']; L = []; t0 = time.time()
    for q, s in enumerate(STEPS):
        I = np.flatnonzero(st == q); pc[s['id']] = {A.kinds[k]: '*' if (A.k[I] == k).sum() == num[k] else ranges(A.num[I[A.k[I] == k]]) for k in np.unique(A.k[I])}
    def test(s, body, what, G, here, act, ways, joint):
        near = act[here[act] > 0]; best = None
        for d in [np.asarray(w, float) for w in ways]:
            d = d/np.linalg.norm(d); by, sh = crowd_at(A, G, near, d, s['id']) if len(near) and len(G) else ([], [])
            if best is None or len(by) < len(best[1]): best = (d, by, sh)
            if not len(by): break
        d, by, sh = best; pairs = lambda X: [[a, b, n] for (a, b), n in collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in X).most_common(40)]
        L.append(dict(id=s['id'], body=body, **({'rotor_turned': LOCKED[s['id']]} if s['id'] in LOCKED else {}), what=what, pieces=int(len(G)), way=[[*(round(float(x), 5) for x in d), 0]], state='blocked' if by else 'shares' if sh else 'planned', by=pairs(by), shares=pairs(sh), joint=joint, title=s['title'], do=s['do'], tool=s['tool'], fixed=s['fixed'], holds=s['holds'], who=s['who']))
        say(f'{s["id"]:9s} {body:12s} {len(G):6d} pieces against {len(near)}: {L[-1]["state"]}, {time.time()-t0:.0f} s', pairs(by)[:6], '| shares', pairs(sh)[:6]); A.keep()
    def result(): return dict(about='Great steps: finished bodies, in the order of taking apart (backwards: of putting together). body = bench of the same name (its pieces: those of its steps and of the benches joined to it) or, for a cover and the like, the pieces of the step `id`. way = the way out in the frame of the world. joint = steps whose pieces are taken off before; screws = kinds of the step `id` that are taken off before too.', drawn={d.name: int(max(q.stat().st_mtime for q in (d/'closed').iterdir())) for d in sorted(MOD.iterdir()) if (d/'closed/parts.json').exists()}, joins={s['id']: [j for j, _ in s['join']] for s in STEPS if s['join']}, pieces=pc, count={A.kinds[k]: n for k, n in num.items()}, steps=list(L))
    while todo:
        if keep and L: keep(result())            # what is known so far is written after every bench
        b = todo.pop(0); here = np.zeros(A.n, np.uint8); here[content(A, st, b)] = 1; act = np.flatnonzero(here); act = act[np.argsort(-A.rad[act], kind='stable')]; Q = [q for q, s in enumerate(STEPS) if s['bench'] == b]; off = []
        if not any(STEPS[q]['join'] or STEPS[q]['id'] in BODY for q in Q): continue
        ids = {STEPS[q]['id'] for q in Q}; kept = [r for r in old.get('steps', []) if r['id'] in ids and (r['body'] not in BENCH or r['pieces'] == len(content(A, st, r['body'])))]; full = {(r['id'], r['body']) for r in kept} >= {(STEPS[q]['id'], j) for q in Q for j, _ in STEPS[q]['join']} | {(i, BODY[i][0]) for i in ids if i in BODY}
        if only and b not in only and not full: say(f'{b}: an older great step is missing or has other pieces now, so this bench is planned too')      # at 18:07 on 24 December the machine house was lost here without a word
        if only and b not in only and full: L += kept; todo += [j for q in reversed(Q) for j, _ in reversed(STEPS[q]['join'])]; continue
        for q in reversed(Q):
            s = STEPS[q]; I = np.flatnonzero((st == q) & (here > 0)); here[I] = 0
            if s['id'] in BODY:                  # its screws are taken off before, like those of any joint
                scr = np.array([loose(k) or re.search(r'cover\..*(washer|spacer|sealant)', k) is not None for k in A.kinds])[A.k[I]]; G = I[~scr]; test(s, BODY[s['id']][0], s['title'], G, here, act, BODY[s['id']][1], off[::-1]); L[-1]['screws'] = sorted({A.kinds[k] for k in np.unique(A.k[I[scr]])}); off = []
            elif len(I): off.append(s['id'])
            for j, way in reversed(s['join']):
                G = content(A, st, j); here[G] = 0; test(s, j, BENCH[j].split(':', 1)[-1].strip(), G, here, act, [way[0]] if way else [UPW, *outward(A, G), tuple(-AXIS), tuple(AXIS), (0, 1, 0), (0, -1, 0)], off[::-1]); off = []; todo.append(j)
    return result()
def stuck_bodies(out): return [x for x in out if isinstance(x[4], tuple) and len(x[4]) > 3]+[y for x in out if isinstance(x[4], tuple) for y in stuck_bodies(x[4][2])]
def stuck(out): return [x for x in out if x[4] is not None and not isinstance(x[4], (tuple, str))]+[y for x in out if isinstance(x[4], tuple) for y in stuck(x[4][2])]
def count_soft(out): return sum(isinstance(x[4], str) for x in out)+sum(count_soft(x[4][2]) for x in out if isinstance(x[4], tuple))
def words(steps):
    """numbers of bolts in the story come from the parts: {n:module.kind} how many (globs; /3 for each of three), {M:module.kind} their size as the part itself says it"""
    P = {}; bad = set()
    def parts(m):
        if m not in P: f = MOD/m/'closed/parts.json'; P[m] = json.loads(f.read_text()) if f.exists() else []
        return P[m]
    def one(q):
        w, k, per = q.groups(); m, g = k.split('.', 1); base = g.rstrip('*'); L = [p for p in parts(m) if p['name'] == base or g.endswith('*') and re.fullmatch(re.escape(base)+r'(_(x|lifted|front|window|cut_off)(_\d+)?)+', p['name'])]
        if w == 'n': n = sum(len(p['matrices'])*(1 if p['solids'] == 2 and len(p['matrices']) > 1 else p['solids']) for p in L)/int(per or 1); r = str(int(n)) if n and n == int(n) else None      # two solids a copy: bolt and washer
        else: r = next((x.group(0) for p in L for x in [re.search(r'M\d+', p['what'])] if x), None)
        if r is None: bad.add(q.group(0))
        return r or 'some'
    for s in steps:
        for k in ('do', 'fixed', 'holds', 'tool', 'who'): s[k] = re.sub(r'\{([nM]):([\w.*]+)(?:/(\d+))?\}', one, s[k])
    if bad: say('NUMBERS IN THE STORY WITHOUT A PART:', sorted(bad))
def _sum(s):
    M = collections.defaultdict(list)
    for k, n, *_ in s['runs']:
        if k != '@unit': M[k] += [v for r in str(n).split(',') for v in range(int(r.split('-')[0]), int(r.split('-')[-1])+1)]
    return M
def write(res, A, st, gr=None):
    f = HERE/'order.json'; O = json.loads(f.read_text()) if f.exists() else {}; gr = gr or O.get('great', {}); old = {s['id']: s for s in O.get('steps', [])}; steps = []
    for q, s in enumerate(STEPS):
        r = res.get(q) or {k: old.get(s['id'], {}).get(k, []) for k in ('runs', 'joins')}; steps.append({**{k: s[k] for k in ('id', 'bench', 'title', 'do', 'tool', 'who', 'fixed', 'holds')}, **({'open': OPEN[s['id']]} if s['id'] in OPEN else {}), 'engine': VERSION if res.get(q) else old.get(s['id'], {}).get('engine'), 'joins': r['joins'], 'runs': r['runs']})
    ex = O.get('exchange', []) if 'x' not in res else res['x']; words(steps); words(gr.get('steps', []))
    for s in gr.get('steps', []):                    # the way of a bench into its step
        q = next(q for q in steps if q['id'] == s['id']); new = dict(bench=s['body'], way=s['way'], pieces=s['pieces'], **({'blocked': 1, 'by': s['by']} if s['by'] else {}))
        if s['body'] in BENCH and not res.get(next(i for i, z in enumerate(STEPS) if z['id'] == s['id'])): q['joins'] = [j for j in q['joins'] if j['bench'] != s['body']]+[new]
    ok = lambda s: bool(s['runs']) and {k: v for k, v in gathered(s).items()} == {k: v for k, v in gr.get('pieces', {}).get(s['id'], {}).items()}
    if gr: every = gr.setdefault('fine', []); num = gr.get('count', {}); gathered = lambda s: {k: '*' if len(v) == num.get(k) else ranges(v) for k, v in _sum(s).items()}; every[:] = [s['id'] for s in steps if ok(s)]
    save(f, dict(about='Order of assembly, steps in the order in which they happen. How to read it: first lines of crew/order.py. Nothing here has been built.', benches=BENCH, steps=steps, exchange=ex, great=gr, engine=VERSION if all(s['engine'] == VERSION for s in steps) and ('x' in res or O.get('engine') == VERSION) else None))
def save(f, O):
    T = ['{"about": '+json.dumps(O['about'])+',\n"engine": '+json.dumps(O.get('engine'))+',\n"benches": '+json.dumps(O['benches'], indent=1)]
    for k in ('steps', 'exchange'): T.append(f'"{k}": [\n'+',\n'.join('{'+', '.join(f'"{a}": '+('[\n  '+',\n  '.join(json.dumps(r, separators=(',', ':')) for r in v)+']' if a == 'runs' and v else json.dumps(v)) for a, v in s.items())+'}' for s in O[k])+']')
    T.append('"rules": '+json.dumps(RULES))
    T.append('"gearbox": '+json.dumps({**GEARBOX, 'steps': [dict(id=a, title=b, do=c) for a, b, c in GEARBOX['steps']]}))
    T.append('"great": '+json.dumps(O.get('great', {}), separators=(',', ':')))
    t = f.with_suffix(f'.{os.getpid()}'); t.write_text(',\n'.join(T)+'}\n'); json.loads(t.read_text()); os.replace(t, f)
def exchange(A, st):
    P = Planner(A, SHAFT); X_ = []; group = None; tool = np.array([k.startswith('turner.') for k in A.kinds])[A.k]
    for s in EXCHANGE:
        g = s['id'].split('-')[0]
        if g == 'tool' and not tool.any(): say(s['id'], 'not planned: the turning tool is not drawn yet'); continue
        if g != group: group = g; here = np.ones(A.n, np.uint8); here[st < 0] = 0; here[tool] = g == 'tool'; here[st >= next(i for i, z in enumerate(STEPS) if z['id'] == 'sea-18b')] *= g != 'tool'; act = np.flatnonzero(here); act = act[np.argsort(-A.rad[act], kind='stable')]
        I = np.zeros(A.n, bool)
        for t, where in s['take']: m, rx = t.split(':', 1); rx = re.compile(rx); k = np.array([n.startswith(m+'.') and rx.search(n.split('.', 1)[1]) is not None for n in A.kinds]); J_ = np.flatnonzero(k[A.k]); I[J_[where(A, J_)] if where is not None else J_] = True
        out = P.step(np.flatnonzero(I), here, act[here[act] > 0], packs=groups(A, np.flatnonzero(I), s['packs'])) if I.any() else []; J = []
        for j, way in s['join']:
            G = content(A, st, j); G = G[here[G] > 0]; here[G] = 0; d, by = join_way(A, G, act[here[act] > 0], way); J.append(dict(bench=j, way=[[*(round(float(x), 5) for x in d), 0]], pieces=int(len(G)), **({'blocked': 1} if len(by) else {}))); say('blade out:', len(by), collections.Counter((A.kinds[A.k[x]], A.kinds[A.k[y]]) for x, y in by).most_common(8)) 
        X_.append({**{k: s[k] for k in ('id', 'bench', 'title', 'do', 'tool', 'who', 'fixed', 'holds')}, **({'open': OPEN[s['id']]} if s['id'] in OPEN else {}), 'joins': J, 'runs': runs_of(A, out)[::-1]}); say(s['id'], int(I.sum()), 'pieces, blocked', sum(x[4] is not None and not isinstance(x[4], (tuple, str)) for x in out))
        B = collections.defaultdict(collections.Counter)
        for x in stuck(out): B[int(A.k[x[0]])].update({A.kinds[A.k[j]] for j in x[4]}); B[int(A.k[x[0]])]['#'] += 1
        for k, c in B.items(): say('   ', A.kinds[k], c.pop('#'), 'by', dict(c.most_common(5)), '| far', P.far.get(k))
        for x in stuck_bodies(out): say('    body of', len(x[0]), 'round', A.name(max(x[0], key=lambda i: A.rad[i])), str(x[4][3:])[:300])
        A.keep()
    return X_
# what should change on a shape, where a look at it has shown the cause: (kind, what to do)
NOTES = [
    (r'bearing.(displacement_probe|probe_post)', 'the probes reach to r 1354 and the outer ring of the bearing must pass over them at r 1312, so they are in the way in any order. Its owner draws them anew: from inside the nose through a hole in its wall'),
    (r'cooling.cool_butterfly_body', 'disc and spindle are one piece inside a closed body: no way in. Make the spindle a piece of its own that is pushed in from the top through body and disc, and the disc no wider than the bore'),
    (r'electrical.(hv_disc|end_ring|core_band|lv_winding|core_packet)', 'each packet of the core is one closed window: no winding can go onto its limbs. Cut the upper yoke off as a piece of its own; it is laid in after the windings'),
    (r'electrical.oil_(catch_frame|level_switch)', 'the frames stand inside a tank that is closed at the top: make the top a piece of its own, welded or bolted on after the frames'),
    (r'electrical.aux_coil', 'the core of the auxiliary transformer is one closed window: cut its upper yoke off'),
    (r'transition.breaker_pole', 'the pole stands in a closed tank: give the tank a lid or an open side with a flange'),
    (r'yaw.brake_ring_tee', 'one closed ring pipe runs through 64 closed tees: cut the pipe at every tee'),
    (r'yaw.brake_ring_clamp', 'closed clamp round a closed ring pipe: two halves, or open on one side'),
    (r'hub.pitch_ball', 'the row is full before the last ball: it needs about 30 mm of play at the end, the spacers leave about 26. Each face of a spacer 0.3 mm back is enough (tried in memory on bearing 1)'),
    (r'hub.pitch_web_(bolt|plate)', 'a bolt rises 50 to 55 mm, then the casting; it is 108 long. Studs in the lugs with the nut on top, or lugs further from the wall'),
    (r'hub.hub_stud', 'end plate of the rail or foot of the jib stands in front of this stud: move it so that no nut lies behind it'),
    (r'cooling.cool_riser_roof_cold', 'its lower end meets the edge of the roof opening after 970 of 1377 mm: opening longer at that edge, or one more flange'),
    (r'(yaw.yaw_ball|hub.pitch_spacer)', 'balls in a closed race: draw the filling hole in one ring, a little wider than a ball, with its plug and pin'),
]
def wishes():
    """crew/order_blocked.md out of what the planner found on each bench"""
    M = collections.defaultdict(list); W = collections.defaultdict(dict); J = []; seen = []
    for b in BENCH:
        f = CACHE/f'blocked_{b}.json'
        if not f.exists(): continue
        seen.append(b)
        for st, q in json.loads(f.read_text()).items():
            for k, r in q['kinds'].items(): M[k.split('.')[0]].append((k.split('.')[1], st, r))
            for j, by in q['joins']: J.append((st, j, by))
            for nm, n, way, by in q.get('bodies', []): W[nm.split('.')[0]].setdefault((nm.split('.')[1].split('#')[0], st, n), []).append((way, by))
    T = ['# Pieces no order can bring to their place', '', 'Written by `python crew/order.py`; the shapes it saw are those of the build at that moment. Nothing here has been built.', '', f'Engine {VERSION}. Counts of an older engine are not comparable: up to 8 a piece thinner than the depth let pass was taken as free where it was struck.', '',
         f'A piece is here if, taken out of its bench last-in first-out, it found no free way: not straight along its own axes, its flat faces, its principal axes, the axes of the bench or outwards from the shaft or tower; not on two or three straight legs; not together with the pieces it locks. Turning and tilting on the way are not tried by the planner. Tolerances: narrowest strike that counts {PATCH[0]} mm (pieces to 300 mm), {PATCH[1]} (to 5 m), {PATCH[2]} (larger), deeper than {EPS[0]} / {EPS[1]} / {EPS[2]} mm; pieces that only share space already where they stand are not listed here.',
         'The way named is the one with the fewest pieces in it. Often it is enough to change ONE of the two: split a closed ring, open a slot to the side, make the hole or hatch larger, shorten the piece, move it off the neighbour. After a change: build, then `. ~/shop/env.sh; nice -n 10 python crew/order_check.py about=<module>`.', f'Benches looked at so far: {", ".join(seen)}. Missing ones follow.', '']
    if J:
        T += ['## Whole benches that do not go together', '']
        for st, j, by in J: T += [f'- **{st}: {j} ({BENCH[j].split(":")[0]})** meets: '+'; '.join(f'`{x}` against `{y}` ({n})' for x, y, n in by[:25])]
        T.append('')
    for m in sorted(set(M) | set(W), key=lambda m: (-sum(map(len, W[m].values())), -sum(r['n'] for *_, r in M[m]))):
        L = sorted(M[m], key=lambda q: (not any(re.search(rx, m+'.'+q[0]) for rx, _ in NOTES), -q[2]['n'])); T += [f'## {m}: {sum(r["n"] for *_, r in L)} pieces, {len(L)} kinds; {sum(map(len, W[m].values()))} finished bodies', '']
        for (k, st, n), l in W[m].items(): T.append(f'- **{len(l)} x the body round `{k}`** ({st}; {n} pieces built together before), nearest way {l[0][0]}: '+', '.join(f'`{x.split(".")[1]}` strikes `{y if y.split(".")[0] != m else y.split(".")[1]}` ({c})' for x, y, c in l[0][1][:7])+next((f'. **{w}**' for rx, w in NOTES if re.search(rx, m+'.'+k)), ''))
        for k, st, r in L:
            n = next((w for rx, w in NOTES if re.search(rx, m+'.'+k)), ''); T.append(f'- {r["n"]} x `{k}` ({st}), nearest way {r["way"]}, stopped by '+', '.join(f'`{x if x.split(".")[0] != m else x.split(".")[1]}` ({c})' for x, c in sorted(r['by'].items(), key=lambda q: -q[1])[:4])+(f'; it comes furthest along {r["far"][1]}: {r["far"][0]} mm of its own length of {r["far"][3]}, then `{"`, `".join(r["far"][2])}`' if r.get('far') else '')+(f'. **{n}**' if n else ''))
        T.append('')
    (HERE/'order_blocked.md').write_text('\n'.join(T))
def everything(jobs):
    """all steps and the exchange of a blade, each in a process of its own; then one file out of them. Every step is written as soon as it is known; a run that was cut off goes on from there, as long as shapes, story and program are the same"""
    key = print_of(HERE/'order.py'); kf = CACHE/'plan.key'
    if not kf.exists() or kf.read_text() != key: aside([*CACHE.glob('plan_*.json'), *CACHE.glob('blocked_*.json')]); CACHE.mkdir(parents=True, exist_ok=True); kf.write_text(key)
    me = str(HERE/'order.py'); A = load(); st = assign(A); lost = np.flatnonzero(st == -1); n = [int((st == q).sum()) for q in range(len(STEPS))]; say(A.n, 'pieces,', len(STEPS), 'steps'); del A
    if len(lost): say('NO STEP TAKES', len(lost), 'pieces')
    if unbuilt(needs('sea')): say('STOPPED, nothing was planned: the story names kinds that are not built:', *unbuilt(needs('sea'))); return 3
    have = {f.stem[5:] for f in CACHE.glob('plan_*.json')}; say('planned before, kept:', len(have))
    if 'pile-1' not in have: many({'pile-1': [me, 'step=pile-1']}, 1, 'plan')      # compiles once for all
    T = {STEPS[q]['id']: [me, 'step='+STEPS[q]['id']] for q in np.argsort([-x for x in n]) if STEPS[q]['id'] != 'pile-1'}; T = {**T, 'exchange': [me, 'bench=exchange', 'part=1']}; end = many({k: v for k, v in T.items() if k not in have}, jobs, 'plan'); res = {}; bad = []
    for b in BENCH:
        N = {}
        for q, s in enumerate(STEPS):
            if s['bench'] != b: continue
            f = CACHE/f'plan_{s["id"]}.json'
            if f.exists(): r = json.loads(f.read_text()); res[q] = r['res']; N[s['id']] = r['note']
            else: res[q] = dict(runs=[], joins=[]); bad.append(s['id'])
        (CACHE/f'blocked_{b}.json').write_text(json.dumps(N))
    f = CACHE/'plan_exchange.json'; res['x'] = json.loads(f.read_text()) if f.exists() else []; bad += [] if f.exists() else ['exchange']; write(res, None, None); wishes(); A = load(); A.know('great'); st = assign(A); write(res, None, None, great(A, st, keep=lambda g: write(res, None, None, g))); say('order.json written.', f'steps not planned: {bad}' if bad else 'every step planned'); return int(bool(bad))
def main():
    opt = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x); order = []                 # benches, those that are joined before those that take them
    def go(b): [go(j) for s in STEPS if s['bench'] == b for j, _ in s['join'] if j not in order]; order.append(b) if b not in order else None
    go('sea')
    if 'JOBS' in opt: return everything(int(opt['JOBS']))
    if 'join' in opt:            # puts the ways just found for these steps into order.json; all others stay as they are, with the number of the engine that found them
        want = set(opt['join'].split(',')); write({q: json.loads((CACHE/f'plan_{s["id"]}.json').read_text())['res'] for q, s in enumerate(STEPS) if s['id'] in want}, None, None); return say('joined into order.json:', *sorted(want))
    only = set(filter(None, opt.get('step', '').split(','))); want = [s['bench'] for s in STEPS if s['id'] in only][:1] if only else opt['bench'].split(',') if 'bench' in opt else order+['exchange']; mods = set().union(*(needs('sea' if b == 'exchange' else b) for b in want)); allm = needs('sea'); A = load(None if mods >= allm else mods); A.know('plan_'+opt.get('step', opt.get('bench', 'all')).replace(',', '_')); st = assign(A); say(A.n, 'pieces of', len(mods), 'modules,', A.known, 'answers known')
    w = unbuilt(mods)
    if w: say('STOPPED, nothing was planned: the story names kinds that are not built:', *w); return 3
    lost = np.flatnonzero(st == -1)
    if len(lost): say('NO STEP TAKES', len(lost), 'pieces:', sorted({A.kinds[A.k[i]] for i in lost})[:60])
    if 'who' in opt: [say(STEPS[q]['id'], int((st == q).sum()), ' '.join(sorted({A.kinds[k] for k in np.unique(A.k[st == q])}))[:int(opt['who'])]) for q in range(len(STEPS)) if STEPS[q]['bench'] in want]; return
    if 'great' in sys.argv or 'great' in opt:            # all bodies, or only those that are joined in some benches: great=sea,tower
        f = HERE/'order.json'; old = json.loads(f.read_text()).get('great', {}) if f.exists() else {}; keep = lambda g: write({}, A, st, g); keep(great(A, st, set(filter(None, opt.get('great', '').split(','))), old, keep)); return
    if only: plan(A, st, want[0], 10, only); return
    for b in order:
        if b in want: say('----', b, BENCH[b]); write(plan(A, st, b, int(opt.get('show', 10))), A, st); wishes()
    wishes()
    if 'exchange' in want:
        x = exchange(A, st); (CACHE/'plan_exchange.json').write_text(json.dumps(x))
        if 'part' not in opt: write({'x': x}, A, st)
if __name__ == '__main__': sys.exit(main())
