"""Read a STEP assembly with names and colours, tessellate every leaf solid, cache to .npz."""
import sys, pickle, numpy as np
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_Label
from OCP.OCP.collections import Sequence_TDF_Label as TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.Quantity import Quantity_Color
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_ColorTool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from OCP.IFSelect import IFSelect_RetDone

src, out = sys.argv[1], sys.argv[2]
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetColorMode(True); r.SetNameMode(True)
assert r.ReadFile(src) == IFSelect_RetDone
r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())

def name(lab):
    a = TDataStd_Name()
    return a.Get().ToExtString() if lab.FindAttribute(TDataStd_Name.GetID_s(), a) else ''

def color(lab, shape):
    c = Quantity_Color()
    for t in (XCAFDoc_ColorType.XCAFDoc_ColorSurf, XCAFDoc_ColorType.XCAFDoc_ColorGen):
        ok=False
        try: ok=XCAFDoc_ColorTool.GetColor_s(lab, t, c)
        except Exception: pass
        if not ok:
            try: ok=ct.GetColor(shape, t, c)
            except Exception: ok=False
        if ok: return (c.Red(), c.Green(), c.Blue())
    return None

parts = []
def tess(shape):
    BRepMesh_IncrementalMesh(shape, 0.05, False, 0.3, True)
    V, F, n = [], [], 0
    ex = TopExp_Explorer(shape, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current()); loc = TopLoc_Location()
        tri = (BRep_Tool.Triangulation_s(f, loc) if hasattr(BRep_Tool,"Triangulation_s") else BRep_Tool.Triangulation(f, loc))
        if tri is not None:
            tr = loc.Transformation()
            pts = []
            for i in range(1, tri.NbNodes() + 1):
                p = tri.Node(i).Transformed(tr); pts.append((p.X(), p.Y(), p.Z()))
            rev = f.Orientation().name == 'TopAbs_REVERSED'
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                F.append((n + a - 1, n + c - 1, n + b - 1) if rev else (n + a - 1, n + b - 1, n + c - 1))
            V += pts; n += len(pts)
        ex.Next()
    return np.array(V, float), np.array(F, int)

def walk(lab, loc, pname, pcol):
    if st.IsReference_s(lab):
        ref = TDF_Label(); st.GetReferredShape_s(lab, ref)
        l2 = loc.Multiplied(st.GetLocation_s(lab))
        walk(ref, l2, name(lab) or pname, color(lab, st.GetShape_s(lab)) or pcol)
        return
    shape = st.GetShape_s(lab)
    nm = name(lab) or pname; col = color(lab, shape) or pcol
    if st.IsAssembly_s(lab):
        seq = TDF_LabelSequence(); st.GetComponents_s(lab, seq)
        for i in range(1, seq.Length() + 1): walk(seq.Value(i), loc, nm, col)
        return
    V, F = tess(shape.Moved(loc))
    if len(F): parts.append(dict(name=nm, color=col, V=V.astype(np.float32), F=F.astype(np.int32)))

seq = TDF_LabelSequence(); st.GetFreeShapes(seq)
for i in range(1, seq.Length() + 1): walk(seq.Value(i), TopLoc_Location(), '', None)
pickle.dump(parts, open(out, 'wb'))
allV = np.vstack([p['V'] for p in parts])
print(len(parts), 'parts', sum(len(p['F']) for p in parts), 'triangles; bbox', allV.min(0), allV.max(0))
