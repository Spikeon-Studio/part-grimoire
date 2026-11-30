import contextlib
import ctypes
import os
import sys
from pathlib import Path

from badcad import save_3mf


@contextlib.contextmanager
def quiet():
    # OCCT writes its STEP log from C++ straight to fd 1, so sys.stdout redirection does not stop it
    sys.stdout.flush()
    saved = os.dup(1)
    with open(os.devnull, 'w') as null:
        os.dup2(null.fileno(), 1)
        try:
            yield
        finally:
            ctypes.CDLL(None).fflush(None)
            os.dup2(saved, 1)
            os.close(saved)


class NotExact(ValueError):
    def __init__(self, names):
        self.names = list(names)
        super().__init__('not exact solids (a mesh operation made them), so no STEP file: ' + ', '.join(self.names))


def stl(solid, path):
    import numpy as np
    with np.errstate(invalid='ignore', divide='ignore'):     # a triangle with no area has no normal
        solid.stl(str(path))
    return Path(path)


def threemf(objects, path):
    save_3mf(str(path), [(o.label, o.solid, o.tincture) for o in objects])
    return Path(path)


def step(solid, path):
    if not solid.is_exact():
        raise NotExact([Path(path).stem])
    with quiet():
        solid.step(str(path))
    return Path(path)


def assembly_step(objects, path, name):
    mesh = [o.label for o in objects if not o.solid.is_exact()]
    if mesh:
        raise NotExact(mesh)
    from OCP.IFSelect import IFSelect_ReturnStatus
    from OCP.Interface import Interface_Static
    from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from OCP.STEPControl import STEPControl_StepModelType
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopLoc import TopLoc_Location
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

    app = XCAFApp_Application.GetApplication_s()
    doc = TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
    app.InitDocument(doc)
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colours = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    top = shapes.NewShape()
    TDataStd_Name.Set_s(top, TCollection_ExtendedString(name))
    for o in objects:
        label = shapes.AddShape(o.solid.occ, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(o.label))
        r, g, b = (int(o.tincture.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4))
        colours.SetColor(label, Quantity_Color(r, g, b, Quantity_TypeOfColor.Quantity_TOC_sRGB),
                         XCAFDoc_ColorType.XCAFDoc_ColorSurf)
        comp = shapes.AddComponent(top, label, TopLoc_Location())
        TDataStd_Name.Set_s(comp, TCollection_ExtendedString(o.label))
    shapes.UpdateAssemblies()
    Interface_Static.SetCVal_s('write.step.schema', 'AP214IS')
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    with quiet():
        ok = writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
        status = writer.Write(str(path)) if ok else None
    if not ok:
        raise RuntimeError(f'{path}: the STEP transfer failed')
    if status != IFSelect_ReturnStatus.IFSelect_RetDone:
        raise RuntimeError(f'{path}: the STEP file was not written')
    return Path(path)


def stl_many(objects, path):
    import numpy as np
    tris = []
    for o in objects:
        if not o.solid.is_empty():
            v, t = o.solid.mesh_arrays()
            tris.append(v[t])
    tris = np.concatenate(tris).astype('<f4')
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    body = np.zeros(len(tris), [('n', '<f4', 3), ('v', '<f4', 9), ('attr', '<u2')])
    body['n'], body['v'] = n, tris.reshape(-1, 9)
    Path(path).write_bytes(bytes(80) + np.uint32(len(tris)).tobytes() + body.tobytes())
    return Path(path)
