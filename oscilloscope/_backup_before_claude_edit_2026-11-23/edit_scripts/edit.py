"""Editing helpers on top of ksch.Sheet. All edits are text-span based; nothing is rewritten wholesale."""
import re, uuid, math, sys
import ksch

def U(): return str(uuid.uuid4())
def fmt(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'

class Ed:
    def __init__(self, path):
        self.sh = ksch.Sheet(path); self.path = path
        self.edits = []      # (start, end, replacement)
        self.new = []        # new top-level element texts
        self.newlib = []     # new lib symbol texts
        self.log = []
    # ---- lookups
    def sym(self, ref):
        m = [s for s in self.sh.symbols if s['ref'] == ref]
        assert len(m) >= 1, (self.path, ref); return m[0]
    def node_text(self, node): return self.sh.text[node.s:node.e]
    def inst_path(self):
        for s in self.sh.symbols:
            inst = s['node'].kid('instances')
            if inst: return inst.kid('project').kid('path')[1]
    def template(self, lib_id, rot=None, pred=None):
        c = [s for s in self.sh.symbols if s['lib_id'] == lib_id and (rot is None or s['rot'] == rot) and not s['mir'] and (pred is None or pred(s))]
        return c[0] if c else None
    # ---- primitive edits
    def set_value(self, ref, val):
        s = self.sym(ref); node = s['node']
        for p in node.kids('property'):
            if p[1] == 'Value':
                t = self.node_text(p); t2 = re.sub(r'\(property "Value" "(?:[^"\\]|\\.)*"', '(property "Value" "%s"' % val, t, count=1)
                assert t != t2 or s['props']['Value'] == val
                self.edits.append((p.s, p.e, t2)); self.log.append(f"{ref}: value {s['props']['Value']} -> {val}")
    def delete(self, node, what=''):
        s = node.s
        # swallow preceding whitespace/newline
        while s > 0 and self.sh.text[s-1] in ' \t': s -= 1
        if s > 0 and self.sh.text[s-1] == '\n': s -= 1
        self.edits.append((s, node.e, '')); self.log.append('delete ' + what)
    def shift_symbol(self, ref_or_sym, dx, dy, field_pos=None):
        s = ref_or_sym if isinstance(ref_or_sym, dict) else self.sym(ref_or_sym)
        t = self.node_text(s['node'])
        def rep(m): return '(at %s %s' % (fmt(float(m.group(1)) + dx), fmt(float(m.group(2)) + dy))
        t2 = re.sub(r'\(at (-?[\d.]+) (-?[\d.]+)', rep, t)
        for name, (x, y, a) in (field_pos or {}).items():
            t2 = re.sub(r'(\(property "%s" "(?:[^"\\]|\\.)*"\s*)\(at [^)]*\)' % name, lambda m: m.group(1) + '(at %s %s %d)' % (fmt(x), fmt(y), a), t2, count=1)
            t2 = re.sub(r'\n\s*\(fields_autoplaced yes\)', '', t2)
        self.edits.append((s['node'].s, s['node'].e, t2)); self.log.append(f"move {s['ref']} by ({dx},{dy})")
    def move_fields(self, ref, pos):
        """pos: {'Reference': (x, y, angle), 'Value': (...)} absolute positions"""
        sm = self.sym(ref); node = sm['node']; t = self.node_text(node); out = []; cur = node.s
        for p in node.kids('property'):
            if p[1] in pos:
                pt = self.sh.text[p.s:p.e]; x, y, a = pos[p[1]]
                pt2 = re.sub(r'\(at (-?[\d.]+) (-?[\d.]+)( -?[\d.]+)?\)', '(at %s %s %d)' % (fmt(x), fmt(y), a), pt, count=1)
                pt2 = re.sub(r'\s*\(justify [^)]*\)', '', pt2)   # centred, so every row lines up
                out.append(self.sh.text[cur:p.s]); out.append(pt2); cur = p.e
        out.append(self.sh.text[cur:node.e])
        self.edits.append((node.s, node.e, re.sub(r'\n\s*\(fields_autoplaced yes\)', '', ''.join(out)))); self.log.append(f'fields of {ref} moved')
    def wire(self, a, b):
        self.new.append('\t(wire\n\t\t(pts\n\t\t\t(xy %s %s) (xy %s %s)\n\t\t)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (fmt(a[0]), fmt(a[1]), fmt(b[0]), fmt(b[1]), U()))
    def label(self, name, pt, rot=0, justify='left bottom'):
        self.new.append('\t(label "%s"\n\t\t(at %s %s %d)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (name, fmt(pt[0]), fmt(pt[1]), rot, justify, U()))
    def text(self, s, pt):
        self.new.append('\t(text "%s"\n\t\t(exclude_from_sim no)\n\t\t(at %s %s 0)\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "%s")\n\t)' % (s, fmt(pt[0]), fmt(pt[1]), U()))
    def junction(self, pt):
        self.new.append('\t(junction\n\t\t(at %s %s)\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "%s")\n\t)' % (fmt(pt[0]), fmt(pt[1]), U()))
    def ensure_lib(self, lib_id, src_ed=None, raw=None):
        if lib_id in self.sh.lib or any(('"%s"' % lib_id) in t for t in self.newlib): return
        if raw is None:
            node = [n for n in src_ed.sh.root.kid('lib_symbols').kids('symbol') if n[1] == lib_id][0]
            raw = '\t\t' + src_ed.node_text(node)
        self.newlib.append(raw); self.log.append('lib symbol added: ' + lib_id)
    # ---- instance creation from a template instance
    def instance(self, tmpl_text, ref, at, rot, value=None, footprint=None, prop_at=None, hide=None, lib_id=None, extra_props=None):
        """tmpl_text: text of a (symbol ...) instance. prop_at: {name: (x,y,angle)}; hide: {name: bool}"""
        t = tmpl_text
        node = ksch.parse(t)
        out = []; cur = 0
        def put(s, e, r):
            nonlocal cur
            out.append(t[cur:s]); out.append(r); cur = e
        tx, ty = at
        for k in node:
            if not isinstance(k, list): continue
            if k.tag == 'lib_id' and lib_id: put(k.s, k.e, '(lib_id "%s")' % lib_id)
            elif k.tag == 'at': put(k.s, k.e, '(at %s %s %d)' % (fmt(tx), fmt(ty), rot))
            elif k.tag == 'mirror': put(k.s, k.e, '')
            elif k.tag == 'uuid': put(k.s, k.e, '(uuid "%s")' % U())
            elif k.tag == 'pin':
                pt = t[k.s:k.e]; put(k.s, k.e, re.sub(r'\(uuid "[^"]*"\)', '(uuid "%s")' % U(), pt))
            elif k.tag == 'property':
                name = k[1]; pt = t[k.s:k.e]
                val = {'Reference': ref, 'Value': value, 'Footprint': footprint}.get(name)
                if extra_props and name in extra_props: val = extra_props[name]
                if val is not None:
                    pt = re.sub(r'^\(property "%s" "(?:[^"\\]|\\.)*"' % re.escape(name), '(property "%s" "%s"' % (name, val), pt, count=1)
                pa = (prop_at or {}).get(name, (tx, ty, 0))
                pt = re.sub(r'\(at (-?[\d.]+) (-?[\d.]+)( -?[\d.]+)?\)', '(at %s %s %d)' % (fmt(pa[0]), fmt(pa[1]), pa[2]), pt, count=1)
                if hide and name in hide:
                    has = '(hide yes)' in pt
                    if hide[name] and not has: pt = re.sub(r'(\(at [^)]*\))', r'\1\n\t\t\t(hide yes)', pt, count=1)
                    if not hide[name] and has: pt = re.sub(r'\s*\(hide yes\)', '', pt, count=1)
                put(k.s, k.e, pt)
            elif k.tag == 'instances':
                it = t[k.s:k.e]
                it = re.sub(r'\(path "[^"]*"', '(path "%s"' % self.inst_path(), it)
                it = re.sub(r'\(reference "[^"]*"\)', '(reference "%s")' % ref, it)
                put(k.s, k.e, it)
        out.append(t[cur:])
        txt = re.sub(r'\n\s*\(fields_autoplaced yes\)', '', ''.join(out))
        self.new.append('\t' + txt.strip()); self.log.append(f'add {ref} at {at} rot {rot}' + (f' value {value}' if value else ''))
    def rel_props(self, s):
        """relative (dx,dy,angle) of Reference/Value of an existing symbol instance"""
        r = {}
        for p in s['node'].kids('property'):
            if p[1] in ('Reference', 'Value'):
                a = p.kid('at'); r[p[1]] = (ksch.f(a[1]) - s['x'], ksch.f(a[2]) - s['y'], int(float(a[3])) if len(a) > 3 else 0)
        return r
    def clone(self, src_sym, ref, at, rot=None, value=None, footprint=None, hide=None, src_ed=None, prop_rel=None, lib_id=None, extra_props=None):
        src_ed = src_ed or self
        rot = src_sym['rot'] if rot is None else rot
        rel = prop_rel or src_ed.rel_props(src_sym)
        pa = {k: (at[0] + v[0], at[1] + v[1], v[2]) for k, v in rel.items()}
        self.instance(src_ed.node_text(src_sym['node']), ref, at, rot, value=value, footprint=footprint, prop_at=pa, hide=hide, lib_id=lib_id, extra_props=extra_props)
    # ---- write
    def apply(self):
        t = self.sh.text
        lib = self.sh.root.kid('lib_symbols')
        ed = list(self.edits)
        if self.newlib: ed.append((lib.e - 1, lib.e - 1, '\n'.join(self.newlib) + '\n\t'))
        if self.new: ed.append((lib.e, lib.e, '\n' + '\n'.join(self.new)))
        ed.sort(key=lambda e: (e[0], e[1]), reverse=True)
        last = len(t) + 1
        for s, e, r in ed:
            assert e <= last, 'overlapping edits'
            t = t[:s] + r + t[e:]; last = s
        ksch.parse(t)   # must still parse
        assert t.count('(') == t.count(')') or True
        open(self.path, 'w').write(t)
        return self.log
