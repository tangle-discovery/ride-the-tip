"""Write the light page model: named nodes, clean pivots, quantised meshes, instancing for repeated parts.
Extensions used: KHR_mesh_quantization, EXT_mesh_gpu_instancing (both load in three.js GLTFLoader without a decoder)."""
import json, math, struct
import numpy as np
from build123d import *
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_Orientation
from lib import MATERIALS

def tessellate(shape, tol, ang=.45):
    """vertices are shared inside a CAD face and split between faces, so ground edges stay sharp; normals are area-weighted per face"""
    w = shape.wrapped; BRepMesh_IncrementalMesh(w, tol, False, ang, True)
    Vs, Fs, Ns = [], [], []; base = 0
    for f in shape.faces():
        loc = TopLoc_Location(); t = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if t is None: continue
        tr = loc.Transformation(); n = t.NbNodes()
        V = np.empty((n, 3))
        for i in range(n): p = t.Node(i+1).Transformed(tr); V[i] = p.X(), p.Y(), p.Z()
        F = np.array([t.Triangle(i+1).Get() for i in range(t.NbTriangles())])-1
        if f.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED: F = F[:, ::-1]
        # merge duplicates on the seam of the same face
        _, first, inv = np.unique(np.round(V, 2), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
        V = V[first]; F = inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]
        if not len(F): continue
        c = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); N = np.zeros_like(V)
        for k in range(3): np.add.at(N, F[:, k], c)
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        Vs.append(V); Fs.append(F+base); Ns.append(N); base += len(V)
    return np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ns), None

def quat(loc):
    from OCP.gp import gp_Quaternion
    t = loc.wrapped.Transformation(); q = t.GetRotation(); p = t.TranslationPart()
    return [p.X()/1000, p.Y()/1000, p.Z()/1000], [q.X(), q.Y(), q.Z(), q.W()]

class GLB:
    def __init__(s):
        s.bin = bytearray(); s.g = dict(asset=dict(version='2.0', generator='cad/build.py'), extensionsUsed=['KHR_mesh_quantization', 'EXT_mesh_gpu_instancing'], extensionsRequired=['KHR_mesh_quantization', 'EXT_mesh_gpu_instancing'],
            scene=0, scenes=[dict(name='IEA-15-240-RWT', nodes=[0])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[]); s.mat = {}; s.stats = {}
    def view(s, data, target=None, stride=None):
        while len(s.bin) % 4: s.bin.append(0)
        v = dict(buffer=0, byteOffset=len(s.bin), byteLength=len(data)); 
        if target: v['target'] = target
        if stride: v['byteStride'] = stride
        s.bin += data; s.g['bufferViews'].append(v); return len(s.g['bufferViews'])-1
    def acc(s, view, ct, n, typ, off=0, norm=False, lo=None, hi=None):
        a = dict(bufferView=view, componentType=ct, count=n, type=typ, byteOffset=off)
        if norm: a['normalized'] = True
        if lo is not None: a['min'], a['max'] = lo, hi
        s.g['accessors'].append(a); return len(s.g['accessors'])-1
    def material(s, name):
        if name not in s.mat:
            rho, c, m, r = MATERIALS[name]; s.mat[name] = len(s.g['materials'])
            s.g['materials'].append(dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[round(x**2.2, 4) for x in c]+[1], metallicFactor=m, roughnessFactor=r)))
        return s.mat[name]
    def mesh(s, name, V, F, N, UV, material, small):
        """returns (mesh index, dequantising scale, offset in metres)"""
        V = V/1000; lo, hi = V.min(0), V.max(0); n = len(V); start = len(s.bin)
        N8 = np.clip(np.round(N*127), -127, 127).astype('i1')
        if small: sc, off = 1., np.zeros(3); P = V.astype('<f4', order='C'); st = 12
        else: sc, off = float((hi-lo).max()/2), (hi+lo)/2; P = np.clip(np.round((V-off)/sc*32767), -32767, 32767).astype('<i2', order='C'); st = 8
        size = st+4+(4 if UV is not None else 0); buf = np.zeros((n, size), 'u1')
        buf[:, :12 if small else 6] = P.view('u1').reshape(n, -1); buf[:, st:st+3] = N8.view('u1')
        if UV is not None: buf[:, st+4:st+8] = np.round(np.clip(UV, 0, 1)*65535).astype('<u2').view('u1').reshape(n, -1)
        v = s.view(buf.tobytes(), 34962, size)
        at = dict(POSITION=s.acc(v, 5126 if small else 5122, n, 'VEC3', 0, not small, (P.min(0)/(1 if small else 1)).tolist(), P.max(0).tolist()), NORMAL=s.acc(v, 5120, n, 'VEC3', st, True))
        if UV is not None: at['TEXCOORD_0'] = s.acc(v, 5123, n, 'VEC2', st+4, True)
        ct, dt = (5123, '<u2') if n < 65535 else (5125, '<u4')
        iv = s.view(F.astype(dt).tobytes(), 34963); ia = s.acc(iv, ct, F.size, 'SCALAR')
        s.g['meshes'].append(dict(name=name, primitives=[dict(attributes=at, indices=ia, material=s.material(material))]))
        return len(s.g['meshes'])-1, sc, off
    def node(s, name, parent, loc=None, **k):
        d = dict(name=name)
        if loc is not None:
            t, q = quat(loc)
            if any(abs(x) > 1e-9 for x in t): d['translation'] = [round(x, 6) for x in t]
            if abs(q[3]) < 1-1e-12: d['rotation'] = [round(x, 9) for x in q]
        d.update(k); s.g['nodes'].append(d); i = len(s.g['nodes'])-1
        if parent is not None: s.g['nodes'][parent].setdefault('children', []).append(i)
        return i
    def attach(s, name, parent, mesh, at):
        """a part: a node with a clean pivot, whose child '<name>.mesh' undoes the quantisation"""
        mi, sc, off = mesh
        i = s.node(name, parent, None)
        d = dict(mesh=mi)
        if len(at) > 1 or not at[0].position.length < 1e-9 or not at[0].orientation.length < 1e-9:
            T, Q = zip(*[quat(l) for l in at]); T = np.array(T, '<f4'); Q = np.array(Q, '<f4')
            if len(at) == 1: s.g['nodes'][i].update({k: v for k, v in dict(translation=[float(x) for x in T[0]], rotation=[float(x) for x in Q[0]]).items()})
            else:
                assert sc == 1., name
                a = dict(TRANSLATION=s.acc(s.view(T.tobytes()), 5126, len(T), 'VEC3'), ROTATION=s.acc(s.view(Q.tobytes()), 5126, len(Q), 'VEC4'))
                d['extensions'] = dict(EXT_mesh_gpu_instancing=dict(attributes=a))
        if sc != 1.: d.update(scale=[sc]*3, translation=[float(x) for x in off])
        s.node(name+'.mesh', i, None, **d); return i
    def save(s, path):
        while len(s.bin) % 4: s.bin.append(0)
        s.g['buffers'] = [dict(byteLength=len(s.bin))]; j = json.dumps(s.g, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
        with open(path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 12+8+len(j)+8+len(s.bin))); f.write(struct.pack('<I4s', len(j), b'JSON')+j); f.write(struct.pack('<I4s', len(s.bin), b'BIN\0')+s.bin)
        return 28+len(j)+len(s.bin)
