#!/usr/bin/env python3
"""Minimal STEP (AP214) writer for leadless IC packages built from planar prisms.

Used for packages whose footprint exists in the KiCad library but whose 3D
model has not been published (QFN-80 10x10, WSON-12 3x2).
Model frame follows KiCad convention: origin at footprint centre, board surface
at z=0, +Y up (footprint Y is mirrored), pin 1 at top-left.
"""
import math
import sys
import datetime


class Step:
    def __init__(self):
        self.lines = []
        self.n = 0
        self.cache = {}

    def add(self, text):
        self.n += 1
        self.lines.append(f"#{self.n} = {text};")
        return f"#{self.n}"

    @staticmethod
    def f(v):
        s = f"{v:.6f}".rstrip("0")
        if s.endswith("."):
            s += "0"
        if s in ("-0.0",):
            s = "0.0"
        return s

    def point(self, p):
        return self.add("CARTESIAN_POINT('',(%s,%s,%s))" % tuple(self.f(c) for c in p))

    def direction(self, d):
        key = ("dir",) + tuple(round(c, 9) for c in d)
        if key not in self.cache:
            self.cache[key] = self.add("DIRECTION('',(%s,%s,%s))" % tuple(self.f(c) for c in d))
        return self.cache[key]

    def edge(self, pa, pb, va, vb):
        d = [b - a for a, b in zip(pa, pb)]
        ln = math.sqrt(sum(c * c for c in d))
        u = [c / ln for c in d]
        vec = self.add(f"VECTOR('',{self.direction(u)},1.0)")
        line = self.add(f"LINE('',{self.point(pa)},{vec})")
        return self.add(f"EDGE_CURVE('',{va},{vb},{line},.T.)")

    def face(self, origin, normal, refdir, oriented):
        oes = [self.add(f"ORIENTED_EDGE('',*,*,{e},{'.T.' if fwd else '.F.'})") for e, fwd in oriented]
        loop = self.add("EDGE_LOOP('',(%s))" % ",".join(oes))
        bound = self.add(f"FACE_OUTER_BOUND('',{loop},.T.)")
        ax = self.add(f"AXIS2_PLACEMENT_3D('',{self.point(origin)},{self.direction(normal)},{self.direction(refdir)})")
        plane = self.add(f"PLANE('',{ax})")
        return self.add(f"ADVANCED_FACE('',({bound}),{plane},.T.)")

    def prism(self, poly, z0, z1, name=""):
        """poly: CCW list of (x, y) seen from +Z. Returns MANIFOLD_SOLID_BREP id."""
        area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))
        assert area > 0, "polygon must be CCW"
        n = len(poly)
        bp = [(x, y, z0) for x, y in poly]
        tp = [(x, y, z1) for x, y in poly]
        bv = [self.add(f"VERTEX_POINT('',{self.point(p)})") for p in bp]
        tv = [self.add(f"VERTEX_POINT('',{self.point(p)})") for p in tp]
        be = [self.edge(bp[i], bp[(i + 1) % n], bv[i], bv[(i + 1) % n]) for i in range(n)]
        te = [self.edge(tp[i], tp[(i + 1) % n], tv[i], tv[(i + 1) % n]) for i in range(n)]
        ve = [self.edge(bp[i], tp[i], bv[i], tv[i]) for i in range(n)]
        faces = []
        faces.append(self.face(tp[0], (0, 0, 1), (1, 0, 0), [(te[i], True) for i in range(n)]))
        faces.append(self.face(bp[0], (0, 0, -1), (1, 0, 0), [(be[i], False) for i in range(n - 1, -1, -1)]))
        for i in range(n):
            j = (i + 1) % n
            dx, dy = poly[j][0] - poly[i][0], poly[j][1] - poly[i][1]
            ln = math.hypot(dx, dy)
            normal = (dy / ln, -dx / ln, 0.0)
            faces.append(self.face(bp[i], normal, (0, 0, 1),
                                   [(be[i], True), (ve[j], True), (te[i], False), (ve[i], False)]))
        shell = self.add("CLOSED_SHELL('',(%s))" % ",".join(faces))
        return self.add(f"MANIFOLD_SOLID_BREP('{name}',{shell})")


def box(cx, cy, w, h):
    return [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]


def circle(cx, cy, r, seg=32):
    return [(cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg)) for i in range(seg)]


BODY = (0.148, 0.145, 0.145)
METAL = (0.824, 0.820, 0.781)
MARK = (0.36, 0.36, 0.36)


def write(path, name, solids_fn):
    s = Step()
    solids = solids_fn(s)  # list of (brep id, rgb)

    app = s.add("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
    s.add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,{app})")
    pctx = s.add(f"PRODUCT_CONTEXT('',{app},'mechanical')")
    prod = s.add(f"PRODUCT('{name}','{name}','',({pctx}))")
    pdf = s.add(f"PRODUCT_DEFINITION_FORMATION('','',{prod})")
    pdc = s.add(f"PRODUCT_DEFINITION_CONTEXT('part definition',{app},'design')")
    pd = s.add(f"PRODUCT_DEFINITION('design','',{pdf},{pdc})")
    pds = s.add(f"PRODUCT_DEFINITION_SHAPE('','',{pd})")
    s.add(f"PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,({prod}))")

    mm = s.add("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
    rad = s.add("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
    sr = s.add("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
    unc = s.add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),{mm},'distance_accuracy_value','confusion accuracy')")
    ctx = s.add(f"( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({unc})) "
                f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({mm},{rad},{sr})) REPRESENTATION_CONTEXT('Context #1','3D Context with UNIT and UNCERTAINTY') )")
    origin = s.add(f"AXIS2_PLACEMENT_3D('',{s.point((0, 0, 0))},{s.direction((0, 0, 1))},{s.direction((1, 0, 0))})")
    rep = s.add("ADVANCED_BREP_SHAPE_REPRESENTATION('%s',(%s,%s),%s)" % (name, origin, ",".join(b for b, _ in solids), ctx))
    s.add(f"SHAPE_DEFINITION_REPRESENTATION({pds},{rep})")

    colours = {}
    styled = []
    for brep, rgb in solids:
        if rgb not in colours:
            col = s.add("COLOUR_RGB('',%s,%s,%s)" % tuple(s.f(c) for c in rgb))
            fasc = s.add(f"FILL_AREA_STYLE_COLOUR('',{col})")
            fas = s.add(f"FILL_AREA_STYLE('',({fasc}))")
            ssfa = s.add(f"SURFACE_STYLE_FILL_AREA({fas})")
            sss = s.add(f"SURFACE_SIDE_STYLE('',({ssfa}))")
            ssu = s.add(f"SURFACE_STYLE_USAGE(.BOTH.,{sss})")
            colours[rgb] = s.add(f"PRESENTATION_STYLE_ASSIGNMENT(({ssu}))")
        styled.append(s.add(f"STYLED_ITEM('color',({colours[rgb]}),{brep})"))
    s.add("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',(%s),%s)" % (",".join(styled), ctx))

    now = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    with open(path, "w") as fh:
        fh.write("ISO-10303-21;\nHEADER;\n")
        fh.write(f"/* {name}.step - simplified placeholder 3D model (plain boxes, nominal dimensions).\n"
                 " * Not from the KiCad library: KiCad ships this footprint without a 3D model.\n"
                 " * Generated for the oscilloscope project by gen_qfn_step.py. */\n")
        fh.write("FILE_DESCRIPTION(('Simplified package model'),'2;1');\n")
        fh.write(f"FILE_NAME('{name}.step','{now}',(''),(''),'gen_qfn_step.py','gen_qfn_step.py','');\n")
        fh.write("FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n")
        fh.write("\n".join(s.lines))
        fh.write("\nENDSEC;\nEND-ISO-10303-21;\n")
    print(path, len(solids), "solids,", s.n, "entities")


def leadless(s, bx, by, height, leads, ep, mark):
    """leads: list of (cx, cy, w, h) in model coords; ep: (w, h); mark: (cx, cy, r)."""
    standoff, t = 0.02, 0.2
    out = [(s.prism(box(0, 0, bx, by), standoff, height, "body"), BODY)]
    for cx, cy, w, h in leads:
        out.append((s.prism(box(cx, cy, w, h), 0.0, t, "lead"), METAL))
    out.append((s.prism(box(0, 0, ep[0], ep[1]), 0.0, t, "exposed pad"), METAL))
    out.append((s.prism(circle(*mark), height - 0.01, height + 0.01, "pin 1 mark"), MARK))
    return out


def qfn80(s):
    # RP2350B QFN-80: 10 x 10 x 0.9 mm, 0.4 mm pitch, lead 0.2 x 0.4, EP 3.4 x 3.4
    half, L, W, lip = 5.0, 0.4, 0.2, 0.01
    c = half - L / 2 + lip / 2
    pos = [(-3.8 + 0.4 * i) for i in range(20)]
    leads = []
    for p in pos:
        leads += [(-c, p, L + lip, W), (c, p, L + lip, W), (p, -c, W, L + lip), (p, c, W, L + lip)]
    return leadless(s, 10.0, 10.0, 0.9, leads, (3.4, 3.4), (-4.0, 4.0, 0.3))


def wson12(s):
    # TI DSS (LM27762): 2 x 3 x 0.8 mm, 0.5 mm pitch along the 3 mm sides, lead 0.25 x 0.3, EP 1.0 x 2.65
    half, L, W, lip = 1.0, 0.3, 0.25, 0.01
    c = half - L / 2 + lip / 2
    leads = []
    for i in range(6):
        y = -1.25 + 0.5 * i
        leads += [(-c, y, L + lip, W), (c, y, L + lip, W)]
    return leadless(s, 2.0, 3.0, 0.8, leads, (1.0, 2.65), (-0.6, 1.1, 0.15))


if __name__ == "__main__":
    out = sys.argv[1]
    write(f"{out}/QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm.step", "QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm", qfn80)
    write(f"{out}/WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65.step", "WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65", wson12)
