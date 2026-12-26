"""The whole rotor turning in front of its tower and nacelle, in sheared wind: writes the stationary mesh's inputs and the unsteady case round the disc that mesh.py --disc makes.
  python turning.py CASE_DIR --disc DISC_CASE [--U 10] [--alpha .14] [--fine 1.]      then turning.sh CASE_DIR DISC_CASE
World frame of the machine in metres: x downwind, z up, z = 0 the sea, tower axis at x = y = 0. The disc turns inside a sliding interface (cyclicAMI). Shapes: the blades as in mesh.py; spinner and generator as bodies of revolution
on their real envelope; nacelle the convex hull of its outer panels; tower the real taper. Left out: the cooler and masts on the roof, the blisters round the blade roots, waves (the sea is a flat plane without friction)."""
import argparse, json, math, pathlib, numpy as np
from case import H
HERE = pathlib.Path(__file__).resolve().parent; TILT, HUB = math.radians(6), (-12.0313, 0., 150.)
def world(p): p = np.asarray(p, float); c, s = math.cos(TILT), math.sin(TILT); return np.stack([c*p[..., 0]+s*p[..., 2]+HUB[0], p[..., 1], -s*p[..., 0]+c*p[..., 2]+HUB[2]], -1)
def revolve(prof, n=720):
    """profile [(x, r)] about the shaft -> triangles in the world"""
    a = 2*np.pi*np.arange(n+1)/n; p = np.array(prof, float); G = np.stack([np.repeat(p[:, 0, None], n+1, 1), p[:, 1, None]*np.sin(a), p[:, 1, None]*np.cos(a)], -1); G = world(G); A, B, C, D = G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]
    T = np.concatenate([np.stack([A, B, C], 2).reshape(-1, 3, 3), np.stack([A, C, D], 2).reshape(-1, 3, 3)]); return T[np.linalg.norm(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]), axis=1) > 1e-9]
def stl(f, name, T):
    with open(f, 'w') as o:
        o.write(f'solid {name}\n')
        for t in T: n = np.cross(t[1]-t[0], t[2]-t[0]); n /= np.linalg.norm(n); o.write('facet normal %.5g %.5g %.5g\nouter loop\n' % tuple(n)+''.join('vertex %.6f %.6f %.6f\n' % tuple(v) for v in t)+'endloop\nendfacet\n')
        o.write(f'endsolid {name}\n')
def main(a):
    c = pathlib.Path(a.case); D = json.load(open(pathlib.Path(a.disc)/'mesh.json')); B = json.load(open(HERE/'data/bent_10.json')); S = json.load(open(HERE/'data/still_parts.json')); om = B['omega'] if D['bent'] else a.rpm*math.pi/30; U = a.U; nu, rho = 1.48e-5, 1.225
    for d in ('0.orig', 'system', 'constant/triSurface'): (c/d).mkdir(parents=True, exist_ok=True)
    r, xu, xd = map(np.array, (D['r'], D['front'], D['back'])); t = c/'constant/triSurface'; rh, ro = r[0], r[-1]
    stl(t/'shell.stl', 'shell', revolve([*zip(xu, r), *zip(xd[::-1], r[::-1])])); nose = [(xu[0]-(5.9+xu[0])*math.sin(b), rh*math.cos(b)) for b in np.linspace(0, math.pi/2, 40)]; assert xu[0] > -5.7, 'the disc reaches past the spinner'
    stl(t/'nose.stl', 'nose', revolve(nose)); stl(t/'generator.stl', 'generator', revolve([(xd[0], rh), (xd[0]+.25, 5.55), (8.2, 5.55), (8.2, 0)])); V, F = np.array(S['nacelle']['points']), np.array(S['nacelle']['faces']); stl(t/'nacelle.stl', 'nacelle', V[F])
    k = np.array(S['tower']); f = 2*np.pi*np.arange(121)/120; G = np.stack([k[:, 1, None]/2*np.cos(f), k[:, 1, None]/2*np.sin(f), np.repeat(k[:, 0, None], 121, 1)], -1); p, q, u, v = G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]; stl(t/'tower.stl', 'tower', np.concatenate([np.stack([p, u, q], 2).reshape(-1, 3, 3), np.stack([p, v, u], 2).reshape(-1, 3, 3)]))
    # background: 16 m cells, halved where the wake, its tip vortices and the tower need it
    h = 16/a.fine; box = (-480, 960, -480, 480, 0, 640); n = [round((box[2*i+1]-box[2*i])/h) for i in range(3)]; x0, x1, y0, y1, z0, z1 = box; di = lambda n_, b: H.format('dictionary', n_)+b; w = lambda f_, b: (c/f_).write_text(b)
    w('system/blockMeshDict', di('blockMeshDict', f'''vertices ( ({x0} {y0} {z0}) ({x1} {y0} {z0}) ({x1} {y1} {z0}) ({x0} {y1} {z0}) ({x0} {y0} {z1}) ({x1} {y0} {z1}) ({x1} {y1} {z1}) ({x0} {y1} {z1}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({n[0]} {n[1]} {n[2]}) simpleGrading (1 1 1) );
boundary ( inlet {{ type patch; faces ((0 4 7 3)); }} outlet {{ type patch; faces ((1 2 6 5)); }} far {{ type patch; faces ((0 1 5 4) (3 7 6 2) (4 5 6 7)); }} sea {{ type patch; faces ((0 3 2 1)); }} );
'''))
    P = lambda x, r_=0: '(%.4f %.4f %.4f)' % tuple(world([x, 0, r_])); cone = lambda n_, x_, y_, ri, ra: f' {n_} {{ type searchableCone; point1 {P(x_)}; radius1 {ra}; innerRadius1 {ri}; point2 {P(y_)}; radius2 {ra}; innerRadius2 {ri}; }}\n'
    names = ('shell', 'nose', 'generator', 'nacelle', 'tower'); lev = dict(shell=4, nose=5, generator=5, nacelle=5, tower=6); R = D['R']
    w('system/surfaceFeatureExtractDict', di('surfaceFeatureExtractDict', ''.join(f'{q}.stl {{ extractionMethod extractFromSurface; includedAngle 150; subsetFeatures {{ nonManifoldEdges no; openEdges yes; }} writeObj no; }}\n' for q in names)))
    w('system/snappyHexMeshDict', di('snappyHexMeshDict', 'castellatedMesh true; snap true; addLayers true;\ngeometry\n{\n'+''.join(f' {q}.stl {{ type triSurfaceMesh; name {q}; }}\n' for q in names)
      +cone('tips', -14, 135, .86*R, 1.13*R)+cone('roots', -10, 60, 0, 24)+cone('wake', -30, 190, 0, 1.2*R)+cone('far_wake', -70, 420, 0, 1.4*R)+f' behind_tower {{ type searchableBox; min (-9 -9 0); max (45 9 {HUB[2]}); }}\n}}\n'
      +'castellatedMeshControls\n{\n maxLocalCells 4000000; maxGlobalCells 40000000; minRefinementCells 10; maxLoadUnbalance 0.1; nCellsBetweenLevels 3; resolveFeatureAngle 30; allowFreeStandingZoneFaces true;\n features ( '+' '.join(f'{{ file "{q}.eMesh"; level {lev[q]}; }}' for q in names)+' );\n refinementSurfaces { '
      +' '.join(f'{q} {{ level ({lev[q]} {lev[q]}); patchInfo {{ type {"patch" if q in ("shell", "nose", "generator") else "wall"}; }} }}' for q in names)+' }\n refinementRegions { tips { mode inside; levels ((1e15 4)); } roots { mode inside; levels ((1e15 4)); } wake { mode inside; levels ((1e15 3)); } far_wake { mode inside; levels ((1e15 2)); } behind_tower { mode inside; levels ((1e15 4)); } }\n locationInMesh (-300.123 1.234 77.77);\n}\n'
      +'''snapControls { nSmoothPatch 3; tolerance 2; nSolveIter 60; nRelaxIter 5; nFeatureSnapIter 15; implicitFeatureSnap false; explicitFeatureSnap true; multiRegionFeatureSnap false; }
addLayersControls { relativeSizes true; layers { tower { nSurfaceLayers 5; } nacelle { nSurfaceLayers 4; } } expansionRatio 1.35; finalLayerThickness 0.4; minThickness 0.05; nGrow 0; featureAngle 130; nRelaxIter 5; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedialAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }
meshQualityControls { maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15; minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1; nSmoothScale 4; errorReduction 0.75; relaxed { maxNonOrtho 75; } }
debug 0; mergeTolerance 1e-7;
'''))
    # the disc: turned from the shaft's frame into the world by turning.sh (transformPoints)
    ax = world([1, 0, 0])-world([0, 0, 0]); v3 = lambda q: '(%.9g %.9g %.9g)' % tuple(q); k0 = max(1.5*(.01*U)**2, 1e-6); w0 = k0/(20*nu); prof = f'{U}*pow(max(pos().z(), 0.5)/{HUB[2]}, {a.alpha})'
    blade, still = '"(blade|tip)[123]"', '"(nacelle|tower)"'; slip = '"(hub|nose|generator|far|sea)"'; ami = ' "disc_(in|out)" { type cyclicAMI; value $internalField; }\n'; inflow = f'type exprFixedValue; valueExpr "vector({prof}, 0, 0)"; value uniform ({U} 0 0);'
    def field(n_, cls, dim, inner, b): w('0.orig/'+n_, H.format(cls, n_)+f'dimensions {dim};\ninternalField uniform {inner};\nboundaryField\n{{\n'+''.join(f' {k_} {{ {v_} }}\n' for k_, v_ in b.items())+ami+'}\n')
    io = lambda v_: f'type inletOutlet; inletValue uniform {v_}; value uniform {v_};'; wall = '"(blade.|tip.|nacelle|tower)"'
    field('U', 'volVectorField', '[0 1 -1 0 0 0 0]', f'({U} 0 0)', {blade: 'type movingWallVelocity; value uniform (0 0 0);', still: 'type fixedValue; value uniform (0 0 0);', slip: 'type slip;', 'inlet': inflow, 'outlet': f'type inletOutlet; inletValue uniform ({U} 0 0); value uniform ({U} 0 0);'})
    field('p', 'volScalarField', '[0 2 -2 0 0 0 0]', '0', {'"(blade.|tip.|nacelle|tower|hub|nose|generator|far|sea|inlet)"': 'type zeroGradient;', 'outlet': 'type fixedValue; value uniform 0;'})
    field('k', 'volScalarField', '[0 2 -2 0 0 0 0]', f'{k0:.4g}', {wall: 'type kLowReWallFunction; value uniform 1e-10;', slip: 'type zeroGradient;', '"(inlet|outlet)"': io(f'{k0:.4g}')})
    field('omega', 'volScalarField', '[0 0 -1 0 0 0 0]', f'{w0:.4g}', {wall: f'type omegaWallFunction; blending binomial; n 2; value uniform {w0:.4g};', slip: 'type zeroGradient;', '"(inlet|outlet)"': io(f'{w0:.4g}')})
    field('nut', 'volScalarField', '[0 2 -1 0 0 0 0]', f'{k0/w0:.4g}', {wall: 'type nutUSpaldingWallFunction; value uniform 0;', '"(hub|nose|generator|far|sea|inlet|outlet)"': 'type calculated; value uniform 0;'})
    w('constant/transportProperties', di('transportProperties', f'transportModel Newtonian;\nnu {nu};\n')); w('constant/turbulenceProperties', di('turbulenceProperties', 'simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n'))
    zone = f'origin {v3(HUB)}; axis {v3(ax)}; omega '
    w('constant/MRFProperties', di('MRFProperties', f'rotor {{ cellZone disc; active yes; nonRotatingPatches (hub disc_in); {zone}constant {om:.9g}; }}\n')); w('constant/dynamicMeshDict.turn', di('dynamicMeshDict', f'dynamicFvMesh dynamicMotionSolverFvMesh; solver solidBody; cellZone disc; solidBodyMotionFunction rotatingMotion; {zone}{om:.9g};\n')); w('constant/dynamicMeshDict.still', di('dynamicMeshDict', 'dynamicFvMesh staticFvMesh;\n'))
    w('system/setExprFieldsDict', di('setExprFieldsDict', f'expressions ( U {{ field U; dimensions [0 1 -1 0 0 0 0]; expression #{{ vector({prof}, 0, 0) #}}; }} );\n'))
    w('system/decomposeParDict', di('decomposeParDict', f'numberOfSubdomains {a.ranks};\nmethod scotch;\n'))
    fo = ''.join(f' forces_{q} {{ type forces; libs (forces); patches ({p_}); rho rhoInf; rhoInf {rho}; CofR {v3(HUB)}; writeControl timeStep; writeInterval 1; log no; }}\n' for q, p_ in (('blade1', 'blade1 tip1'), ('blade2', 'blade2 tip2'), ('blade3', 'blade3 tip3'), ('tower', 'tower'), ('nacelle', 'nacelle')))
    fo += ' wall { type wallShearStress; libs (fieldFunctionObjects); patches ("blade.*" tower nacelle); writeControl adjustableRunTime; writeInterval FRAME; log no; }\n q { type Q; libs (fieldFunctionObjects); writeControl none; }\n vort { type vorticity; libs (fieldFunctionObjects); writeControl none; }\n'
    fo += ' skin { type surfaces; libs (sampling); writeControl adjustableRunTime; writeInterval FRAME; surfaceFormat raw; fields (p wallShearStress); interpolationScheme cell; surfaces { blade1 { type patch; patches (blade1); interpolate false; triangulate false; } blade2 { type patch; patches (blade2); interpolate false; triangulate false; } blade3 { type patch; patches (blade3); interpolate false; triangulate false; } tower { type patch; patches (tower); interpolate false; triangulate false; } } }\n'
    fo += f' vortices {{ type surfaces; libs (sampling); writeControl adjustableRunTime; writeInterval FRAME; surfaceFormat ply; fields (vorticity); interpolationScheme cellPoint; surfaces {{ q {{ type isoSurfaceCell; isoField Q; isoValues ({a.q}); interpolate true; regularise false; }} }} }}\n'
    fo += f' cuts {{ type surfaces; libs (sampling); writeControl adjustableRunTime; writeInterval FRAME; surfaceFormat vtp; fields (U vorticity); interpolationScheme cellPoint; surfaces {{ upright {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point (0 0.01 0); normal (0 1 0); }} interpolate true; bounds (-60 -1 0) (420 1 330); }} level {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point (0 0 60.01); normal (0 0 1); }} interpolate true; bounds (-60 -180 59) (420 180 61); }} }} }}\n'
    T = 2*math.pi/om
    def control(app, end, dt, wi, fmt, f_): return di('controlDict', f'application {app};\nstartFrom latestTime;\nstartTime 0;\nstopAt endTime;\nendTime {end:.9g};\ndeltaT {dt:.9g};\nwriteControl {"timeStep" if app == "simpleFoam" else "adjustableRunTime"};\nwriteInterval {wi:.9g};\npurgeWrite 2;\nwriteFormat binary;\nwritePrecision 8;\ntimeFormat general;\ntimePrecision 9;\nrunTimeModifiable yes;\nfunctions\n{{\n{f_}}}\n')
    w('system/controlDict.steady', control('simpleFoam', a.steady, 1, a.steady, '', ''.join(l+'\n' for l in fo.split('\n') if l.strip().startswith('forces_'))))
    for tag, step, frame in (('coarse', 2., 30.), ('fine', .5, 2.)): w(f'system/controlDict.{tag}', control('pimpleFoam', 0, T*step/360, T/6, '', fo.replace('FRAME', f'{T*frame/360:.9g}')))
    base = '''gradSchemes {{ default Gauss linear; limited cellLimited Gauss linear 1; grad(k) cellLimited Gauss linear 1; grad(omega) cellLimited Gauss linear 1; }}
divSchemes {{ default none; div(phi,U) {b}Gauss {u}; div(phi,k) {b}Gauss upwind; div(phi,omega) {b}Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }}
laplacianSchemes {{ default Gauss linear limited corrected 0.33; }}
interpolationSchemes {{ default linear; }}
snGradSchemes {{ default limited corrected 0.33; }}
wallDist {{ method meshWave; }}
'''
    w('system/fvSchemes.start', di('fvSchemes', 'ddtSchemes { default steadyState; }\n'+base.format(b='bounded ', u='upwind'))); w('system/fvSchemes.steady', di('fvSchemes', 'ddtSchemes { default steadyState; }\n'+base.format(b='bounded ', u='linearUpwind grad(U)')))
    w('system/fvSchemes.coarse', di('fvSchemes', 'ddtSchemes { default Euler; }\n'+base.format(b='', u='linearUpwind grad(U)'))); w('system/fvSchemes.fine', di('fvSchemes', 'ddtSchemes { default backward; }\n'+base.format(b='', u='linearUpwind grad(U)')))
    # pressure as tight as case.py takes it for our blade: solved loosely, the flow broke up just beyond the tip
    sol = 'solvers\n{\n "(p|pcorr)" { solver GAMG; smoother DICGaussSeidel; tolerance 1e-9; relTol 0.01; nPreSweeps 0; nPostSweeps 2; maxIter 200; }\n pFinal { $p; relTol 0.005; }\n "(U|k|omega)(|Final)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-10; relTol 0.05; maxIter 30; }\n}\n'; lines = 'SIMPLE { nNonOrthogonalCorrectors 1; consistent yes; }\n'
    w('system/fvSolution.start', di('fvSolution', sol+lines+'relaxationFactors { equations { U 0.6; k 0.5; omega 0.5; } fields { p 0.6; } }\n')); w('system/fvSolution.steady', di('fvSolution', sol+lines+'relaxationFactors { equations { U 0.85; k 0.7; omega 0.7; } fields { p 1; } }\n'))
    w('system/fvSolution.turn', di('fvSolution', sol+f'PIMPLE {{ momentumPredictor yes; consistent yes; nOuterCorrectors {a.outer}; nCorrectors 1; nNonOrthogonalCorrectors 1; turbOnFinalIterOnly no; correctPhi no; }}\nrelaxationFactors {{ equations {{ "(U|k|omega)" 0.8; "(U|k|omega)Final" 1; }} fields {{ p 0.9; pFinal 1; }} }}\n'))
    json.dump(dict(U=U, alpha=a.alpha, omega=om, period=T, tilt_deg=6, hub=HUB, rho=rho, nu=nu, disc=dict(r_hub=rh, r_out=ro), shell_level_m=h/16), open(c/'case.json', 'w')); (c/'move.txt').write_text(f'{math.degrees(TILT)} {HUB[0]} {HUB[1]} {HUB[2]}\n')
def still():
    """nacelle hull and tower taper from the machine's own numbers and solids -> data/still_parts.json (needs the built cover)"""
    import sys; from scipy.spatial import ConvexHull; sys.path[:0] = [str(HERE.parent), str(HERE.parent/'cad')]; import params; P = params.make() if hasattr(params, 'make') else params; W = pathlib.Path.home()/'scratch/crew'; Y = []
    for p in json.load(open(W/'now/closed/parts.json')):
        if p.get('group') == 'cover' and 'panel_outer_skin' in p['name']: V = np.load(W/f"mod/cover/closed/{p['name']}.npz")['V']; Y += [V@np.array(m)[:3, :3].T+np.array(m)[:3, 3] for m in p['matrices']]
    Y = np.unique(np.round(np.concatenate(Y), 1), axis=0); h = ConvexHull(Y); used = np.unique(h.simplices); lut = {int(v): i for i, v in enumerate(used)}; F = []; mid = Y[used].mean(0)
    for s in h.simplices: a, b, c = Y[s]; s = s if np.cross(b-a, c-a)@(a-mid) > 0 else s[::-1]; F.append([lut[int(v)] for v in s])
    T = [[z/1000, d/1000] for z, d in zip(P.tower_z, P.tower_od)]; T = [[-5., T[0][1]], *T]; T[-1][0] = 145.; json.dump(dict(what='outer hull of the nacelle panels (world, m) and tower height and diameter (m), for the flow round them', nacelle=dict(points=Y[used].tolist(), faces=F), tower=T), open(HERE/'data/still_parts.json', 'w')); print(len(used), 'hull points; tower', T)
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('case'); A.add_argument('--disc'); [A.add_argument('--'+k, type=type(d), default=d) for k, d in (('U', 10.), ('alpha', .14), ('rpm', 7.1219), ('fine', 1.), ('ranks', 64), ('steady', 600), ('outer', 4), ('q', .05))]; a = A.parse_args()
    still() if a.case == 'still' else main(a)
