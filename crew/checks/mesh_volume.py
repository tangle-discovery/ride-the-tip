"""every kind of part: volume of the solid that was kept, exact, against the volume of the mesh that is weighed.  CREW_DIR python crew/checks/mesh_volume.py [module...] [only=a,b]"""
import sys,os,json,pathlib,warnings; warnings.filterwarnings('ignore'); R=pathlib.Path(os.environ.get('REPO','.')).resolve(); sys.path[:0]=[str(R/'crew')]
from multiprocessing import Pool
import numpy as np; from parts_list import shape_of; W=pathlib.Path(os.environ['CREW_DIR'])
def one(a):
    m,n,npz=a
    from OCP.BinTools import BinTools; from OCP.TopoDS import TopoDS_Shape; from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp; from OCP.BRepCheck import BRepCheck_Analyzer
    F=sorted((W/'solids'/m).glob(f'{n}.*.bin'),key=lambda q:-q.stat().st_mtime); F=[f for f in F if f.name[len(n)+1:-4].isalnum()]
    if not F: return (m,n,None,None,None,None,0)
    s=TopoDS_Shape(); BinTools.Read_s(s,str(F[0])); g=GProp_GProps(); BRepGProp.VolumeProperties_s(s,g,1e-5); a=GProp_GProps(); BRepGProp.SurfaceProperties_s(s,a,1e-3); v,box,ok=shape_of(npz)
    return (m,n,abs(g.Mass())/1e9,v,bool(BRepCheck_Analyzer(s).IsValid()),ok,a.Mass()/1e6)
if __name__=='__main__':
    only=next((x[5:].split(',') for x in sys.argv if x.startswith('only=')),None); mods=[x for x in sys.argv[1:] if '=' not in x] or [d.name for d in sorted((W/'mod').iterdir()) if d.name!='base']; J=[]
    for m in mods:
        d=W/'mod'/m/'closed'; J+=[(m,r.get('part',r['name']),d/f"{r['name']}.npz") for r in json.loads((d/'parts.json').read_text()) if not only or r['name'] in only]
    with Pool(int(os.environ.get('FARM_CPUS',1))) as p: L=p.map(one,J,chunksize=4)
    json.dump(L,open('meshvol.json','w')); no=[x for x in L if x[2] is None]; print(len(L),'kinds,',len(no),'without a kept solid',[x[0]+'.'+x[1] for x in no][:10])
    T=sorted((x for x in L if x[2]),key=lambda x:-abs(x[3]/x[2]-1)); print('mesh off by more than 1 %:',sum(abs(x[3]/x[2]-1)>.01 for x in T),' 3 %:',sum(abs(x[3]/x[2]-1)>.03 for x in T),' 5 %:',sum(abs(x[3]/x[2]-1)>.05 for x in T),'; solids not valid by the kernel:',sum(not x[4] for x in T))
    for m,n,v,w,val,ok,a in T[:60]: print(f'{m}.{n}: solid {v*1e3:.5g} dm3, mesh {w*1e3:.5g} ({100*(w/v-1):+.1f} %), mean wall {2000*v/a:.1f} mm{"" if val else ", solid NOT VALID"}{"" if ok else ", mesh not closed"}')
