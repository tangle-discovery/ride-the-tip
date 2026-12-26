"""Exact volume and box of named parts of one STEP file, by Open CASCADE, for step/check.py:  python step/again.py FILE NAMES.json OUT.json
Open CASCADE also wrote the files, so this is no independent word; it is what stands in for the parts the second kernel cannot read, and is always reported apart from them."""
import sys, json, gzip, pathlib, tempfile
def main(f, names, out):
    from OCP.STEPCAFControl import STEPCAFControl_Reader; from OCP.TDocStd import TDocStd_Document; from OCP.XCAFApp import XCAFApp_Application; from OCP.TCollection import TCollection_ExtendedString as X; from OCP.XCAFDoc import XCAFDoc_DocumentTool as D
    from OCP.GProp import GProp_GProps; from OCP.BRepGProp import BRepGProp; from OCP.Bnd import Bnd_Box; from OCP.BRepBndLib import BRepBndLib; from OCP.TDataStd import TDataStd_Name; from OCP.collections import Sequence_TDF_Label; from OCP.BRepCheck import BRepCheck_Analyzer
    f = pathlib.Path(f); want = set(json.loads(pathlib.Path(names).read_text())); R = {}
    with tempfile.TemporaryDirectory() as t:
        p = f
        if f.suffix == '.gz': p = pathlib.Path(t)/'a.step'; p.write_bytes(gzip.open(f).read())
        doc = TDocStd_Document(X('XmlOcaf')); XCAFApp_Application.GetApplication_s().NewDocument(X('MDTV-XCAF'), doc); r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(str(p)); r.Transfer(doc)
    S = D.ShapeTool_s(doc.Main()); q = Sequence_TDF_Label(); S.GetShapes(q)
    for i in range(1, q.Length()+1):
        n = TDataStd_Name()
        if not q.Value(i).FindAttribute(TDataStd_Name.GetID_s(), n) or (n := n.Get().ToExtString()) not in want or n in R: continue
        s = S.GetShape_s(q.Value(i)); g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g, 1e-5); b = Bnd_Box(); BRepBndLib.AddOptimal_s(s, b, False, False); a, c = b.CornerMin(), b.CornerMax()
        R[n] = dict(mm3=g.Mass(), box=[c.X()-a.X(), c.Y()-a.Y(), c.Z()-a.Z()], valid=bool(BRepCheck_Analyzer(s).IsValid())); pathlib.Path(out).write_text(json.dumps(R))      # written after each: a part that never ends costs only itself and those behind it
if __name__ == '__main__': main(*sys.argv[1:4])
