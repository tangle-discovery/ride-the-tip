#!/usr/bin/env python3
"""STEP files of the machine, true curved solids, from the last whole build (places from CREW_DIR/mod/NAME/closed/parts.json, solids from CREW_DIR/solids, where crew/build.py keeps them; a missing one is drawn again).
crew/slot python crew/export.py NAME          -> CREW_DIR/step/NAME.step.gz, every part. NAME: hub, blade, bearing ... one subsystem with the parts of cad/ that belong to it
crew/slot python crew/export.py NAME small    -> step/NAME.step.gz, for the repository: kinds with little mass for many bytes are left out until the file fits (LIMIT)
crew/slot python crew/export.py machine small -> step/machine.step.gz, the large parts of all subsystems in one file, which a CAD program can still open
python crew/export.py whole                   -> CREW_DIR/step/machine_all.step.gz, the complete files joined (text only, little memory)
python crew/export.py readme                  -> step/README.md
crew/slot python crew/export.py check FILE       reads a file back with the CAD kernel: solids, volume, box
    ... NAME only=pump,valve_  a few parts, into CREW_DIR/step_try, for tests.  ... volume: hold the volume of every solid against the mesh of the build
Every kind of part is in the file once, as a solid with its name and colour; its copies are references with a place, so a thousand bolts cost one bolt. Millimetres, axes of the world: sea level, tower axis, x downwind, z up.
What sits on the blades is one assembly that is used three times. Files over 15 MB of text are written as .step.gz (gunzip first)."""
import sys, os, re, ast, csv, gzip, json, time, pathlib, shutil, warnings; warnings.filterwarnings('ignore')
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; W = pathlib.Path(os.environ.get('CREW_DIR', os.path.expanduser('~/scratch/crew'))); STORE = W/'solids'; SMALL = 'small' in sys.argv; OUT = pathlib.Path(os.environ.get('STEP_DIR', ROOT/'step' if SMALL or 'readme' in sys.argv else W/'step')); VOLUME = 'volume' in sys.argv; DRAW = os.environ.get('DRAW', '').split(','); BIG = 15e6
LIMIT = dict(blade=24, tower=16, yaw=14, stator=12, hub=10, genrotor=10, cooling=8, electrical=8, bearing=8, cover=20, transition=8, deck=9)      # MB after gzip in the repository, together with machine.step 150
GROUPS = ('hub', 'blade', 'bearing', 'genrotor', 'stator', 'yaw', 'electrical', 'cooling', 'deck', 'cover', 'tower', 'transition')
def crew_build():
    sys.path[:0] = [str(ROOT/'cad'), str(HERE)]; import importlib.util as u
    q = u.spec_from_file_location('crew_build', HERE/'build.py'); B = u.module_from_spec(q); sys.modules['crew_build'] = B; q.loader.exec_module(B); sys.modules['__main__'].fingerprint = B.fingerprint; return B      # genrotor.py looks for it there
class Shapes:
    """the solid of a part: from the store that crew/build.py fills; else drawn from its builder's file, or from cad/, which are opened only then"""
    def __init__(s, name): s.name = name; s.B = None; s.ps = {}; s.how = dict(store=0, drawn=0, cad=0)
    def draw(s, kind, n):
        s.B = s.B or crew_build()
        if kind not in s.ps: N = s.B.nodes(s.B.P); base = s.B.all_parts(s.B.P)[1]; s.ps[kind] = {p.name: p for p in (base if kind == 'base' else s.B.load(s.name).parts(s.B.P, N))}      # cad/ first: it also gives P the shape of the cover
        x = s.ps[kind][n].full()
        if kind != 'base': s.B.keep_solid(s.ps[kind][n], x, s.name)
        return x.wrapped
    def get(s, kind, n):
        from OCP.BinTools import BinTools; from OCP.TopoDS import TopoDS_Shape
        for f in sorted((STORE/s.name).glob(f'{n}.*.bin'), key=lambda q: -q.stat().st_mtime)[:1] if kind != 'base' else ():
            if f.name[len(n)+1:-4].isalnum():
                x = TopoDS_Shape(); BinTools.Read_s(x, str(f))
                if not x.IsNull(): s.how['store'] += 1; return x
        if SMALL and kind != 'base' and 'draw' not in sys.argv and n not in DRAW: raise LookupError('no solid in the store')      # opening a builder's file for one part takes minutes; the word draw does it
        x = s.draw(kind, n); s.how['cad' if kind == 'base' else 'drawn'] += 1; return x
def replaced():
    """parts of cad/ that a builder draws better: the same rule as in crew/parts_list.py"""
    from parts_list import replaces; return set().union(*[replaces(m) for m in GROUPS])
def rows(name):
    """what the last whole build of this subsystem holds, and what is left of cad/ in it: (folder, row of parts.json)"""
    out = []; own = set(); gone = replaced()
    for m in (name, 'base'):
        d = W/'mod'/m/'closed'
        if not (d/'parts.json').exists(): print(f'{m}: no whole build yet'); continue
        for r in json.loads((d/'parts.json').read_text()):
            if m == 'base' and (r['group'] != name or r['name'] in gone or r['name'] in own): continue
            own.add(r['name']); out.append(('base' if m == 'base' else 'crew', d, r))
    return out
def silence():
    """the kernel's own chatter"""
    from OCP.Message import Message
    m = Message.DefaultMessenger_s(); [m.RemovePrinter(q) for q in list(m.Printers())]
def trim(name, R):
    """as many kinds of a subsystem as the file may hold. Left out first is what gives the least mass for each byte: paint marks, stickers, long thin cables, films, gratings bar by bar. Then the largest that is left out, and the share of the mass inside"""
    from parts_list import shape_of, materials; import numpy as np; MAT = materials(); have = {f.name.rsplit('.', 2)[0]: f.stat().st_size for f in (STORE/name).glob('*.bin')}; L = []; b = 0
    old = OUT/f'{name}.json'; k = json.loads(old.read_text()).get('gz_per_store', .6) if old.exists() else .6
    for i, q in enumerate(R):
        r = q[2]; v, box, _ = shape_of(q[1]/f"{r['name']}.npz"); n = len(r['matrices']); m = v*MAT.get(r['material'], MAT['steel_painted'])[0]*r.get('fill', 1.)*n; c = have.get(r.get('part', r['name']), 150000)*k+75*n; L.append((m/c, i, c, m, float(np.linalg.norm(box)), q))
    keep, out = [], []
    for w, i, c, m, d, q in sorted(L, key=lambda x: (-x[0], x[1])):
        if b+c > LIMIT[name]*1e6*.95: out.append((d, m, q[2]['name']))
        else: b += c; keep.append((i, m, q))
    big = max(out, default=(0, 0, '')); return [q for _, _, q in sorted(keep, key=lambda x: x[0])], (big[2], round(big[0]), round(100*sum(x[1] for x in keep)/max(1e-9, sum(x[3] for x in L)), 1))
def write(name, only=(), names=None, rough=None):
    from OCP.TDocStd import TDocStd_Document; from OCP.XCAFApp import XCAFApp_Application; from OCP.TCollection import TCollection_ExtendedString as X; from OCP.XCAFDoc import XCAFDoc_DocumentTool as D, XCAFDoc_ColorType as CTY
    from OCP.TDataStd import TDataStd_Name; from OCP.STEPCAFControl import STEPCAFControl_Writer; from OCP.STEPControl import STEPControl_StepModelType as MT; from OCP.Interface import Interface_Static as IS; from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
    from OCP.IFSelect import IFSelect_ReturnStatus; from OCP.TopLoc import TopLoc_Location; from OCP.gp import gp_Trsf; from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp; import numpy as np; from parts_list import shape_of, materials
    t0 = time.time(); MAT = materials(); names = names or [name]; F = {k: np.array(m) for k, m in json.loads((W/'now/closed/frames.json').read_text()).items()}
    def place(m):
        t = gp_Trsf(); m = np.array(m, float); t.SetValues(*(float(v)*(1000 if j == 3 else 1) for q in m[:3] for j, v in enumerate(q))); return TopLoc_Location(t)
    app = XCAFApp_Application.GetApplication_s(); doc = TDocStd_Document(X('XmlOcaf')); app.NewDocument(X('MDTV-XCAF'), doc); S, C = D.ShapeTool_s(doc.Main()), D.ColorTool_s(doc.Main()); S.SetAutoNaming_s(False)
    label = lambda l, s: TDataStd_Name.Set_s(l, X(s)); put = lambda a, l, m, s: label(S.AddComponent(a, l, place(m)), s); top = S.NewShape(); label(top, name); n = pieces = kinds = 0; bad = []; differ = []; silence(); how = dict(store=0, drawn=0, cad=0); stored = 0; one = np.eye(4)
    picked = {g_: rows(g_) for g_ in names}; every = [q for g_ in names for q in picked[g_]]; edge = ('', 0, 100.)
    if SMALL and len(names) == 1 and not only: picked[name], edge = trim(name, picked[name])
    def group(g_):                                                                                          # one subsystem: its assembly is made when its first part comes
        if len(names) == 1: return top
        a = S.NewShape(); label(a, g_); return a
    todo = [(g_, i, q) for g_ in names for i, q in enumerate(q for q in picked[g_] if (not only or q[2]['name'].startswith(only)) and (not rough or (g_, q[2]['name']) in rough))]; now = None; roots = []
    for g_, i_, (kind, d, r) in todo:
        nm = r['name']; kinds += 1
        if g_ != now: now = g_; root = group(g_); roots.append((g_, root, sub := {})); G = Shapes(g_); G.how = how
        try:
            s = G.get(kind, r.get('part', nm)); stored += next((q.stat().st_size for q in (STORE/g_).glob(f"{r.get('part', nm)}.*.bin")), 0); v = w = 1.
            if VOLUME: g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); v, w = g.Mass()/1e9, shape_of(d/f'{nm}.npz')[0]
            if abs(v-w) > .08*max(v, w): differ.append(f'{nm} {v*1e6:.0f} against {w*1e6:.0f} cm3')              # solid against the mesh of the build: an older or newer drawing?
        except Exception as e: bad.append(nm); print('FAILED', nm, repr(e)[:200], flush=True); continue
        l = S.AddShape(s, False); label(l, nm); c = Quantity_Color(*(float(min(max(q, 0), 1)) for q in (r['colour'] or MAT.get(r['material'], MAT['steel_painted'])[1])[:3]), Quantity_TOC_RGB); C.SetColor(l, c, CTY.XCAFDoc_ColorSurf)
        by = {}
        for f, m in zip(r['frame'], r['matrices']): by.setdefault(f, []).append(np.array(m))
        for k in [k for k in ('blade', 'pitch', 'blade_axis') if f'{k}_1' in by]:                                # what sits on all three blades: one assembly, three places
            L = [np.array([np.linalg.inv(F[f'{k}_{i}'])@m for m in by.get(f'{k}_{i}', [])]) for i in (1, 2, 3)]
            if not (L[0].shape == L[1].shape == L[2].shape and max(abs(L[0]-L[1]).max(), abs(L[0]-L[2]).max()) < 1e-5): continue
            if k not in sub: sub[k] = S.NewShape(); label(sub[k], f'{now}_on_{k}')
            for i, m in enumerate(L[0]): put(sub[k], l, m, nm if len(L[0]) == 1 else f'{nm}_{i+1}'); n += 1
            for i in (1, 2, 3): pieces += len(by.pop(f'{k}_{i}'))
        rest = [m for q in by.values() for m in q]; pieces += len(rest)
        for i, m in enumerate(rest): put(root, l, m, nm if len(rest) == 1 else f'{nm}_{i+1}'); n += 1
    for g_, root, sub in roots:
        for k, a in sub.items():
            for i in (1, 2, 3): put(root, a, F[f'{k}_{i}'], f'{g_}_on_{k}_{i}')
        if root is not top: put(top, root, one, g_)
    print(f'  {name}: solids in {time.time()-t0:.0f} s, processor {time.process_time():.0f} s', flush=True); S.UpdateAssemblies(); t1 = time.time()
    silence(); w = STEPCAFControl_Writer(); [f(*q) for f, *q in ((IS.SetCVal_s, 'write.step.unit', 'MM'), (IS.SetIVal_s, 'write.surfacecurve.mode', 0), (IS.SetCVal_s, 'write.step.product.name', name))]      # only after the writer is made; no second copy of every edge
    w.SetColorMode(True); w.SetNameMode(True); w.SetLayerMode(False); w.SetPropsMode(False); w.Transfer(doc, MT.STEPControl_AsIs)
    out = W/'step_try' if only else OUT; out.mkdir(parents=True, exist_ok=True); tmp = W/f'{name}.{os.getpid()}.step'; ok = w.Write(str(tmp)); assert ok == IFSelect_ReturnStatus.IFSelect_RetDone, ok
    size = tmp.stat().st_size; f = pack(tmp, out/f'{name}.step')
    (out/f'{name}.json').write_text(json.dumps(dict(name=name, marks={m: q for m, q in __import__('one_machine').marks(W/'mod').items() if m in (*names, 'base')}, kinds=kinds-len(bad), placed=pieces, references=n, built=' '.join(sorted({time.strftime('%H:%M', time.gmtime((W/'mod'/g_/'closed/sum.json').stat().st_mtime)) for g_ in names if (W/'mod'/g_/'closed/sum.json').exists()})[:12]) if len(names) == 1 else 'all of the above', raw_MB=round(size/1e6, 1), all_kinds=len(every), all_placed=sum(len(q[2]['matrices']) for q in every), largest_left_out=edge[:2], mass_percent=edge[2], gz_per_store=round(f.stat().st_size/max(1, stored), 3), at=time.strftime('%H:%M', time.gmtime()), file=f.name, file_MB=round(f.stat().st_size/1e6, 1), failed=bad, volume_differs=differ if VOLUME else None)))
    print(f'{f}: {kinds-len(bad)} kinds, {pieces} placed, {size/1e6:.1f} MB as text, {f.stat().st_size/1e6:.1f} MB on disk; solids {how}; {t1-t0:.0f} s solids, {time.time()-t1:.0f} s writing; failed {bad}; {('volume differs from the mesh: '+str(len(differ))+' '+str(differ[:6])) if VOLUME else 'volume not looked at'}; processor {time.process_time():.0f} s')
def rough(budget=20e6, least=1000):
    """what goes into machine.step: of all parts longer than 1 m those with the most mass for each byte, until the file is as large as a CAD program can open"""
    L = []; sizes = {}
    for f in STORE.glob('*/*.bin'): sizes[f.parent.name, f.name.rsplit('.', 2)[0]] = f.stat().st_size
    T = list(csv.DictReader(open(pathlib.Path(os.environ.get('PARTS_DIR', HERE))/'PARTS.csv'))); all_ = sum(float(r['mass_total_kg']) for r in T); m = b = 0; out = set()
    for r in T:
        k = r['subsystem'], r['part']; r['b'] = max(sizes.get(k, 20000), 3000)+80*int(r['copies'])
        if sum(float(r[f'box_{a}_mm'])**2 for a in 'xyz') >= least**2: L.append((float(r['mass_total_kg'])/r['b'], k, r))
    for q, k, r in sorted(L, key=lambda x: -x[0]):
        if b+r['b'] > budget: continue
        b += r['b']; m += float(r['mass_total_kg']); out.add(k)
    print(f'{len(out)} of {len(T)} kinds of part, {100*m/all_:.1f} % of the mass', flush=True); return out
def pack(tmp, f):
    """plain when small, else gzip"""
    z = f.with_name(f.name+'.gz')
    if tmp.stat().st_size <= BIG: z.unlink(missing_ok=True); shutil.move(tmp, f); return f
    part = z.with_name(z.name+'.part')                                  # beside, then in one step to its place: a run that is stopped leaves the old file whole
    with open(tmp, 'rb') as a, open(part, 'wb') as raw, gzip.GzipFile('', 'wb', 6, raw, 0) as b: shutil.copyfileobj(a, b, 1 << 20)
    part.replace(z); tmp.unlink(); f.unlink(missing_ok=True); return z
def readme():
    T = list(csv.DictReader(open(HERE/'PARTS.csv'))); kg = {(r['subsystem'], r['part']): float(r['mass_total_kg']) for r in T}; tot = {g: sum(v for k, v in kg.items() if k[0] == g) for g in GROUPS}
    share = lambda g, j: min(99.9, j['mass_percent']-100*sum(kg.get((g, n), 0) for n in j['failed'])/tot[g]) if j['failed'] or j['kinds'] < j['all_kinds'] else 100.
    J = {g: json.loads((OUT/f'{g}.json').read_text()) for g in (*GROUPS, 'machine') if (OUT/f'{g}.json').exists()}
    L = ['# The solids, for a CAD program', '', 'Millimetres. Axes of the world: sea level, tower axis, x downwind, z up. So all files fit together when they are opened in one assembly.',
         'Each kind of part is in a file once, with name and colour; its copies are references. `gunzip` the files that end in `.gz`.', '',
         '**Which machine is this?** Every file carries the marks of the drawing programs it was made with (`NAME.json`, "marks"). `python crew/one_machine.py` says whether they are those of the newest commit, and whether pictures, page and parts list are too.', '',
         '**What was checked?** '+(OUT/'CHECK.txt').read_text().strip() if (OUT/'CHECK.txt').exists() else '**What was checked?** These files have not been opened with a second CAD kernel yet: `python step/check.py`.', '',
         'To keep the repository small some kinds of part are left out here: first those that need many bytes for little mass, such as stickers, paint marks, thin cables, films and gratings. The complete files: `./make.sh step` writes them to `build/step/` (it draws the machine first, see `REMAKE.md`), and `CREW_DIR=$PWD/build python crew/export.py whole` joins them into one.', '',
         '| file | MB | MB unpacked | kinds inside | left out | copies inside | left out | share of the mass inside | largest part left out | build of | drawn |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for g, j in J.items(): L.append(f"| {j['file']} | {j['file_MB']} | {j['raw_MB']} | {j['kinds']} | {j['all_kinds']-j['kinds']} | {j['placed']:,} | {j['all_placed']-j['placed']:,} | "+(f"{share(g, j):.1f} % | " if g != 'machine' else '| ')+('parts under 1 m are all left out' if g == 'machine' else f"{j['largest_left_out'][0]}, {j['largest_left_out'][1]/1000:.1f} m long" if j['largest_left_out'][0] else 'nothing')+f" | {j.get('built', '')} | {j['at']} |")
    twice = [x for x in (json.loads((OUT/'known_faults.json').read_text()) if (OUT/'known_faults.json').exists() else [])]
    miss = [g for g in GROUPS if g not in J]; bad = [f"{g}: {', '.join(j['failed'])}" for g, j in J.items() if j['failed']]
    L += ['', 'Length means the diagonal of the box around a part. Times are UTC, 24 December 2026. A copy may hold more than one solid, so the parts list counts more pieces than there are copies.']+(['', 'No file yet: '+', '.join(miss)+'.'] if miss else [])+(['', 'Not inside, because the last build kept no solid of them: '+'; '.join(bad)+'.'] if bad else [])
    if twice: L += ['', '## Known faults', '']+[f'- {x}' for x in twice]
    (OUT/'README.md').write_text('\n'.join(L)+'\n'); print('\n'.join(L[-18:]))
def lines(f):
    return (gzip.open if f.suffix == '.gz' else open)(f, 'rt', encoding='latin-1')
def whole():
    """join the subsystem files into one: every entity number moved up, one more assembly on top. Text only, so it needs neither the kernel nor memory"""
    t0 = time.time(); src = [next((q for q in (OUT/f'{g}.step', OUT/f'{g}.step.gz') if q.exists()), None) for g in GROUPS]; src = [q for q in src if q]; tmp = W/f'machine_all.{os.getpid()}.step'; ref = re.compile(r'#(\d+)'); tops = []; top = 0
    with open(tmp, 'w', encoding='latin-1') as o:
        o.write("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('IEA 15 MW offshore reference wind turbine, an open rebuild'),'2;1');\n" f"FILE_NAME('machine.step','{time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())}',(''),(''),'crew/export.py','','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN {{ 1 0 10303 214 1 1 1 1 }}'));\nENDSEC;\nDATA;\n")
        o.write("""#1=APPLICATION_CONTEXT('core data for automotive mechanical design processes');\n#2=APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#1);\n#3=PRODUCT_CONTEXT('',#1,'mechanical');\n#4=PRODUCT('IEA-15-240-RWT','IEA-15-240-RWT','',(#3));
#5=PRODUCT_DEFINITION_FORMATION('','',#4);\n#6=PRODUCT_DEFINITION_CONTEXT('part definition',#1,'design');\n#7=PRODUCT_DEFINITION('design','',#5,#6);\n#8=PRODUCT_DEFINITION_SHAPE('','',#7);\n#9=SHAPE_DEFINITION_REPRESENTATION(#8,#10);
#11=AXIS2_PLACEMENT_3D('',#12,#13,#14);\n#12=CARTESIAN_POINT('',(0.,0.,0.));\n#13=DIRECTION('',(0.,0.,1.));\n#14=DIRECTION('',(1.,0.,0.));\n#15=(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#19)) GLOBAL_UNIT_ASSIGNED_CONTEXT((#16,#17,#18)) REPRESENTATION_CONTEXT('Context #1','3D Context with UNIT and UNCERTAINTY'));
#16=(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.));\n#17=(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.));\n#18=(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT());\n#19=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-04),#16,'distance_accuracy_value','confusion accuracy');\n#20=PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(#4));\n""")
        top = 100
        for q in src:
            up = top; g = q.name.split('.')[0]; pds = pd = rep = None; data = False; buf = ''
            for ln in lines(q):
                if not data: data = ln.startswith('DATA;'); continue
                if ln.startswith('ENDSEC'): break
                new = ref.sub(lambda m: f'#{int(m[1])+up}', ln); o.write(new)
                if rep is None:                                                    # the first product of a file is its top assembly
                    buf += new
                    if (m := re.search(r'SHAPE_DEFINITION_REPRESENTATION\(\s*#(\d+)\s*,\s*#(\d+)\s*\)', buf)): pds, rep = int(m[1]), int(m[2])
                if pds and pd is None:
                    buf += new; m = re.search(rf'#{pds}\s*=\s*PRODUCT_DEFINITION_SHAPE\([^#]*#(\d+)\s*\)', buf); pd = int(m[1]) if m else None
                m = re.match(r'#(\d+)', new); top = max(top, int(m[1])) if m else top
            assert pd and rep, f'{q}: no top assembly found'; tops.append((g, pd, rep)); print(f'  {q.name}: {top-up} entities', flush=True)
        n = top+1; items = []
        for g, pd, rep in tops:
            o.write(f"#{n}=AXIS2_PLACEMENT_3D('{g}',#12,#13,#14);\n#{n+1}=ITEM_DEFINED_TRANSFORMATION('','',#11,#{n});\n#{n+2}=(REPRESENTATION_RELATIONSHIP('','',#{rep},#10) REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION(#{n+1}) SHAPE_REPRESENTATION_RELATIONSHIP());\n"
                    f"#{n+3}=NEXT_ASSEMBLY_USAGE_OCCURRENCE('{g}','{g}','',#7,#{pd},$);\n#{n+4}=PRODUCT_DEFINITION_SHAPE('Placement','Placement of an item',#{n+3});\n#{n+5}=CONTEXT_DEPENDENT_SHAPE_REPRESENTATION(#{n+2},#{n+4});\n"); items.append(n); n += 6
        o.write(f"#10=SHAPE_REPRESENTATION('',(#11,{','.join(f'#{i}' for i in items)}),#15);\nENDSEC;\nEND-ISO-10303-21;\n")
    size = tmp.stat().st_size; f = pack(tmp, OUT/'machine_all.step'); mb = f.stat().st_size/1e6; print(f'{f}: {len(tops)} subsystems, {size/1e6:.0f} MB as text, {mb:.1f} MB on disk, {time.time()-t0:.0f} s'+(''))
def check(f):
    """read a file back: how many placed solids, what volume, which names"""
    from OCP.STEPCAFControl import STEPCAFControl_Reader; from OCP.TDocStd import TDocStd_Document; from OCP.XCAFApp import XCAFApp_Application; from OCP.TCollection import TCollection_ExtendedString as X; from OCP.XCAFDoc import XCAFDoc_DocumentTool as D
    from OCP.TopExp import TopExp_Explorer; from OCP.TopAbs import TopAbs_ShapeEnum as TA; from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp; from OCP.Bnd import Bnd_Box; from OCP.BRepBndLib import BRepBndLib; from OCP.TDataStd import TDataStd_Name; from OCP.collections import Sequence_TDF_Label
    t0 = time.time(); f = pathlib.Path(f); tmp = f; silence()
    if f.suffix == '.gz': tmp = W/f'check.{os.getpid()}.step'; tmp.write_bytes(gzip.open(f).read())
    app = XCAFApp_Application.GetApplication_s(); doc = TDocStd_Document(X('XmlOcaf')); app.NewDocument(X('MDTV-XCAF'), doc); r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True); r.ReadFile(str(tmp)); r.Transfer(doc); S = D.ShapeTool_s(doc.Main()); q = Sequence_TDF_Label(); S.GetFreeShapes(q)
    for i in range(1, q.Length()+1):
        l = q.Value(i); s = S.GetShape_s(l); n = TDataStd_Name(); l.FindAttribute(TDataStd_Name.GetID_s(), n); g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g); e = TopExp_Explorer(s, TA.TopAbs_SOLID); k = 0
        while e.More(): k += 1; e.Next()
        b = Bnd_Box(); BRepBndLib.Add_s(s, b, False); c = (b.CornerMin().X(), b.CornerMin().Y(), b.CornerMin().Z(), b.CornerMax().X(), b.CornerMax().Y(), b.CornerMax().Z()); print(f"{f.name}: '{n.Get().ToExtString()}', {k} solids, volume {g.Mass()/1e9:.4f} m3, box x {c[0]:.0f}..{c[3]:.0f} y {c[1]:.0f}..{c[4]:.0f} z {c[2]:.0f}..{c[5]:.0f} mm, {time.time()-t0:.0f} s")
    if tmp != f: tmp.unlink()
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if '=' not in x and x not in ('volume', 'small', 'draw')]; only = tuple(','.join(x[5:] for x in sys.argv[1:] if x.startswith('only=')).split(',')) if any(x.startswith('only=') for x in sys.argv) else ()
    if a[0] == 'machine': write('machine', only, GROUPS, None if only else rough())
    elif a[0] == 'whole': whole()
    elif a[0] == 'readme': readme()
    elif a[0] == 'check': check(a[1] if os.path.exists(a[1]) else next(q for q in (OUT/f'{a[1]}.step', OUT/f'{a[1]}.step.gz') if q.exists()))
    else: write(a[0], only)
