"""Writes the OpenFOAM case for one speed: steady, incompressible, k-omega SST, absolute velocities. The frame turns with the blade out to the mesh layer nearest 1.5 radii,
upstream and downstream all the way, and stands still outside: there the flow is the same all round, so it does not matter to it, and 10 radii out a turning frame would move at 750 m/s past the cells and the solver breaks up (it did).
The same schemes, model, constants and wall treatment for both rotors; nothing here depends on a measured value.
  python case.py CASE_DIR --U wind --rpm rpm [--rho] [--nu] [--iters n]"""
import argparse, json, math, os, pathlib, numpy as np
H = 'FoamFile\n{{ version 2.0; format ascii; class {}; object {}; }}\n'
def field(name, cls, dim, inner, b): return H.format(cls, name)+f'dimensions {dim};\ninternalField uniform {inner};\nboundaryField\n{{\n'+''.join(f' {k} {{ {v} }}\n' for k, v in b.items())+' "side.*" { type cyclic; }\n}\n'
def write(case, U, rpm, rho, nu, iters=1500, ranks=2, first=300, tu=.003, visc=5.):
    c = pathlib.Path(case); info = json.load(open(c/'mesh.json')); om = rpm*2*math.pi/60; zone = min(info['r'][1:-1], key=lambda a: abs(a-1.5*info['R'])); R = info['R']; n = info['n']
    for d in ('0.orig', 'system', 'constant'): (c/d).mkdir(exist_ok=True)
    k = max(1.5*(tu*U)**2, 1e-6); w = k/(visc*nu); fs = lambda v: f'type inletOutlet; inletValue uniform {v}; value uniform {v};'
    W = lambda *a: ' '.join(f'"{x}"' if '|' in x else x for x in a)
    z = '0.orig/'
    wall = '"(blade|tip)"'
    (c/z/'U').write_text(field('U', 'volVectorField', '[0 1 -1 0 0 0 0]', f'({U} 0 0)', {wall: 'type fixedValue; value uniform (0 0 0);', 'hub': 'type slip;', 'outer': 'type slip;', 'inlet': f'type fixedValue; value uniform ({U} 0 0);', 'outlet': f'type inletOutlet; inletValue uniform ({U} 0 0); value uniform ({U} 0 0);'}))
    (c/z/'p').write_text(field('p', 'volScalarField', '[0 2 -2 0 0 0 0]', '0', {wall: 'type zeroGradient;', '"(hub|outer)"': 'type zeroGradient;', 'inlet': 'type zeroGradient;', 'outlet': 'type fixedValue; value uniform 0;'}))
    (c/z/'k').write_text(field('k', 'volScalarField', '[0 2 -2 0 0 0 0]', f'{k:.4g}', {wall: 'type kLowReWallFunction; value uniform 1e-10;', '"(hub|outer)"': 'type zeroGradient;', '"(inlet|outlet)"': fs(f'{k:.4g}')}))
    (c/z/'omega').write_text(field('omega', 'volScalarField', '[0 0 -1 0 0 0 0]', f'{w:.4g}', {wall: f'type omegaWallFunction; blending binomial; n 2; value uniform {w:.4g};', '"(hub|outer)"': 'type zeroGradient;', '"(inlet|outlet)"': fs(f'{w:.4g}')}))
    (c/z/'nut').write_text(field('nut', 'volScalarField', '[0 2 -1 0 0 0 0]', f'{k/w:.4g}', {wall: 'type nutUSpaldingWallFunction; value uniform 0;', '"(hub|outer|inlet|outlet)"': 'type calculated; value uniform 0;'}))
    (c/'constant/transportProperties').write_text(H.format('dictionary', 'transportProperties')+f'transportModel Newtonian;\nnu {nu};\n')
    (c/'constant/turbulenceProperties').write_text(H.format('dictionary', 'turbulenceProperties')+'simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n')
    (c/'constant/MRFProperties').write_text(H.format('dictionary', 'MRFProperties')+f'rotor {{ cellZone turning; active yes; nonRotatingPatches (inlet outlet outer hub); origin (0 0 0); axis (1 0 0); omega constant {om:.8g}; }}\n')
    (c/'system/topoSetDict').write_text(H.format('dictionary', 'topoSetDict')+f'actions ( {{ name turning; type cellZoneSet; action new; source cylinderToCell; point1 (-1e5 0 0); point2 (1e5 0 0); radius {zone:.9g}; }} );\n')
    (c/'system/decomposeParDict').write_text(H.format('dictionary', 'decomposeParDict')+f'numberOfSubdomains {ranks};\nmethod {"manual" if ranks > 1 else "scotch"};\nmanualCoeffs {{ dataFile "cellDecomposition"; }}\n')
    if ranks > 1: import mesh; q = mesh.parts(info, ranks); assert len(q) == info['cells']; print('cells per process', np.bincount(q).min(), 'to', np.bincount(q).max()); (c/'constant/cellDecomposition').write_text(H.format('labelList', 'cellDecomposition')+f'{len(q)}\n(\n'+'\n'.join(map(str, q.tolist()))+'\n)\n')
    fo = ''.join(f' {q} {{ type forces; libs (forces); patches ({p}); rho rhoInf; rhoInf {rho}; CofR (0 0 0); writeControl timeStep; writeInterval 5; log no; }}\n' for q, p in (('forces', 'blade tip'),))
    fo += ' yPlus { type yPlus; libs (fieldFunctionObjects); writeControl writeTime; log no; }\n wall { type wallShearStress; libs (fieldFunctionObjects); patches (blade tip); writeControl writeTime; log no; }\n'
    fo += ' surf { type surfaces; libs (sampling); writeControl writeTime; surfaceFormat raw; fields (p wallShearStress yPlus); interpolationScheme cell; surfaces { blade { type patch; patches (blade); interpolate false; triangulate false; } tip { type patch; patches (tip); interpolate false; triangulate false; } } }\n'
    (c/'system/controlDict').write_text(H.format('dictionary', 'controlDict')+f'application simpleFoam;\nstartFrom latestTime;\nstartTime 0;\nstopAt endTime;\nendTime {iters};\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 50;\npurgeWrite 2;\nwriteFormat binary;\nwritePrecision 8;\ntimeFormat general;\nrunTimeModifiable yes;\nfunctions\n{{\n{fo}}}\n')
    (c/'system/fvSchemes').write_text(H.format('dictionary', 'fvSchemes')+'''ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; limited cellLimited Gauss linear 1; grad(k) cellLimited Gauss linear 1; grad(omega) cellLimited Gauss linear 1; }
divSchemes { default none; div(phi,U) bounded Gauss linearUpwind grad(U); div(phi,k) bounded Gauss upwind; div(phi,omega) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited corrected 0.33; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.33; }
wallDist { method meshWave; }
''')
    (c/'system/fvSolution').write_text(H.format('dictionary', 'fvSolution')+'''solvers
{
 p { solver GAMG; smoother DICGaussSeidel; tolerance 1e-9; relTol 0.05; nPreSweeps 0; nPostSweeps 2; cacheAgglomeration on; agglomerator faceAreaPair; nCellsInCoarsestLevel 60; mergeLevels 1; maxIter 40; }
 Phi { $p; relTol 0.01; tolerance 1e-7; maxIter 200; }
 "(U|k|omega)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-10; relTol 0.1; maxIter 20; }
}
SIMPLE { nNonOrthogonalCorrectors 0; consistent yes; pRefCell 0; pRefValue 0; }
potentialFlow { nNonOrthogonalCorrectors 3; }
relaxationFactors { equations { U 0.85; k 0.7; omega 0.7; } fields { p 1; } }
''')
    # a gentle start: first-order momentum and more damping for the first iterations, then the scheme that counts
    q = (c/'system/fvSchemes').read_text(); (c/'system/fvSchemes.run').write_text(q); (c/'system/fvSchemes.start').write_text(q.replace('linearUpwind grad(U)', 'upwind'))
    q = (c/'system/fvSolution').read_text(); t = q.replace('relTol 0.05;', 'relTol 0.01;').replace('maxIter 40;', 'maxIter 200;').replace('nNonOrthogonalCorrectors 0; consistent', 'nNonOrthogonalCorrectors 1; consistent'); assert t.count('maxIter 200;') == 2 and 'Correctors 1; consistent' in t
    (c/'system/fvSolution.run').write_text(q if os.environ.get('FLOW_PRESSURE') == 'plain' else t);     # pressure solved tightly and corrected once for slanted cells: solved loosely, our blade's smallest mesh broke up 0.45 m beyond the tip. This changes the way to the answer, not the answer: 0.07 % in torque (data/pressure_test.json). FLOW_PRESSURE=plain takes the plain one, nearly four times as fast; the published rotor ran with it on every mesh
    (c/'system/fvSolution.start').write_text(q.replace('U 0.85; k 0.7; omega 0.7;', 'U 0.6; k 0.5; omega 0.5;').replace('p 1;', 'p 0.6;'))
    json.dump(dict(U=U, rpm=rpm, omega=om, rho=rho, nu=nu, tu=tu, visc=visc), open(c/'case.json', 'w'))
if __name__ == '__main__':
    A = argparse.ArgumentParser(); A.add_argument('case'); [A.add_argument('--'+a, type=float, default=d) for a, d in (('U', None), ('rpm', None), ('rho', 1.225), ('nu', 1.48e-5))]; A.add_argument('--iters', type=int, default=1500); A.add_argument('--ranks', type=int, default=2); a = A.parse_args(); write(a.case, a.U, a.rpm, a.rho, a.nu, a.iters, a.ranks)
