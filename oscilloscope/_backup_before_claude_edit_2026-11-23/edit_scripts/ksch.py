"""Minimal KiCad schematic model: parse, compute pin positions, wire-level connectivity."""
import re, math, collections

def parse(text):
    """Return nested lists; each list node is (items, start, end). Atoms are str (quoted atoms keep quotes stripped, flagged by Q class)."""
    pos = 0; n = len(text)
    class Q(str): pass
    def node():
        nonlocal pos
        assert text[pos] == '('; start = pos; pos += 1; items = []
        while True:
            while pos < n and text[pos] in ' \t\r\n': pos += 1
            c = text[pos]
            if c == ')':
                pos += 1; return L(items, start, pos)
            if c == '(':
                items.append(node())
            elif c == '"':
                j = pos + 1; buf = []
                while text[j] != '"':
                    if text[j] == '\\': buf.append(text[j:j+2]); j += 2
                    else: buf.append(text[j]); j += 1
                items.append(Q(''.join(buf))); pos = j + 1
            else:
                j = pos
                while text[j] not in ' \t\r\n()': j += 1
                items.append(text[pos:j]); pos = j
    class L(list):
        def __init__(self, items, s, e): super().__init__(items); self.s = s; self.e = e
        @property
        def tag(self): return self[0] if self and isinstance(self[0], str) else None
        def kids(self, tag): return [x for x in self if isinstance(x, list) and x.tag == tag]
        def kid(self, tag):
            k = self.kids(tag); return k[0] if k else None
    while text[pos] != '(': pos += 1
    return node()

def f(x): return round(float(x), 4)

class Sheet:
    def __init__(self, path):
        self.path = path; self.text = open(path).read(); self.root = parse(self.text)
        self.lib = {}
        for sym in self.root.kid('lib_symbols').kids('symbol'):
            pins = {}
            for sub in sym.kids('symbol'):
                for p in sub.kids('pin'):
                    at = p.kid('at'); num = p.kid('number')[1]; name = p.kid('name')[1]
                    pins[num] = (f(at[1]), f(at[2]), name)
            self.lib[sym[1]] = pins
        self.symbols = []
        for sym in self.root.kids('symbol'):
            lib_id = sym.kid('lib_id')[1]; at = sym.kid('at')
            x, y, rot = f(at[1]), f(at[2]), int(float(at[3])) if len(at) > 3 else 0
            mir = sym.kid('mirror'); mir = mir[1] if mir else None
            props = {p[1]: p[2] for p in sym.kids('property')}
            ref = props.get('Reference')
            inst = sym.kid('instances')
            if inst:
                for pr in inst.kids('project'):
                    for pa in pr.kids('path'):
                        r = pa.kid('reference')
                        if r: ref = r[1]
            unit = sym.kid('unit'); unit = unit[1] if unit else '1'
            pins = {}
            for num, (px, py, name) in self.lib.get(lib_id, {}).items():
                pins[num] = (self.xf(px, py, x, y, rot, mir), name)
            self.symbols.append(dict(node=sym, lib_id=lib_id, x=x, y=y, rot=rot, mir=mir, ref=ref, props=props, pins=pins, unit=unit))
        self.wires = []
        for w in self.root.kids('wire'):
            pts = w.kid('pts').kids('xy'); self.wires.append(((f(pts[0][1]), f(pts[0][2])), (f(pts[1][1]), f(pts[1][2])), w))
        self.junctions = [(f(j.kid('at')[1]), f(j.kid('at')[2])) for j in self.root.kids('junction')]
        self.labels = []
        for kind in ('label', 'global_label', 'hierarchical_label'):
            for l in self.root.kids(kind):
                at = l.kid('at'); self.labels.append(dict(kind=kind, name=l[1], pt=(f(at[1]), f(at[2])), rot=int(float(at[3])) if len(at) > 3 else 0, node=l))
        self.noconnects = [(f(j.kid('at')[1]), f(j.kid('at')[2])) for j in self.root.kids('no_connect')]
        self.sheets = self.root.kids('sheet')
    @staticmethod
    def xf(px, py, x, y, rot, mir):
        if mir == 'x': py = -py
        if mir == 'y': px = -px
        a = math.radians(rot); c, s = round(math.cos(a)), round(math.sin(a))
        rx = px * c - py * s; ry = px * s + py * c      # CCW rotation in lib (y-up) coords
        return (round(x + rx, 4), round(y - ry, 4))
    def unit_pins(self, s):
        """pins belonging to the placed unit (multi-unit symbols): approximate = all pins."""
        return s['pins']
    def groups(self):
        """wire-level connectivity: union points joined by wires; a point on a wire interior joins that wire."""
        parent = {}
        def find(a):
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]; a = parent[a]
            return a
        def union(a, b): parent[find(a)] = find(b)
        for a, b, _ in self.wires: union(a, b)
        pts = set(self.junctions)
        for s in self.symbols:
            for num, (pt, name) in s['pins'].items(): pts.add(pt)
        for l in self.labels: pts.add(l['pt'])
        for a, b, _ in self.wires: pts.add(a); pts.add(b)
        def on(p, a, b):
            if abs(a[0]-b[0]) < 1e-6: return abs(p[0]-a[0]) < 1e-6 and min(a[1], b[1]) - 1e-6 <= p[1] <= max(a[1], b[1]) + 1e-6
            if abs(a[1]-b[1]) < 1e-6: return abs(p[1]-a[1]) < 1e-6 and min(a[0], b[0]) - 1e-6 <= p[0] <= max(a[0], b[0]) + 1e-6
            # diagonal
            cross = (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])
            return abs(cross) < 1e-6 and min(a[0], b[0]) - 1e-6 <= p[0] <= max(a[0], b[0]) + 1e-6
        for p in pts:
            find(p)
            for a, b, _ in self.wires:
                if on(p, a, b): union(p, a)
        self._find = find
        g = collections.defaultdict(lambda: dict(pins=[], labels=[], pts=set()))
        for p in pts: g[find(p)]['pts'].add(p)
        for s in self.symbols:
            for num, (pt, name) in s['pins'].items(): g[find(pt)]['pins'].append((s['ref'], num, name, s))
        for l in self.labels: g[find(l['pt'])]['labels'].append(l)
        return g
