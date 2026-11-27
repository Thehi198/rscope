"""Eighth batch (#13): THS4541 (U12) supply decoupling, enable from the LM27762 PGOOD output, exposed pad to ground.

ADC_Driver : C57 0.1u + C58 2.2u from V_s to GND; PD pin 12 moved from V_s to hierarchical label PGOOD;
             pin 17 (EP) added to scope:THS4541xRGT unit 2 and wired to GND; the stray embedded copy
             "THS4541xRGT_1" (only used by unit A, identical unit-A drawing) removed so both units use one symbol.
power      : U10 pin 1 (PGOOD) wired out, R98 10k pull-up to +3V3, hierarchical label PGOOD.
             C23 and its GND symbol move 2.54 mm left to leave a column for the PGOOD wire.
MCU        : GPIO28 (pin 36) no-connect flag replaced by hierarchical label PGOOD.
root       : sheet pins PGOOD on Power (right edge), ADC_Driver (top edge), MCU (left edge) and the wires joining them.
scope.kicad_sym : same pin 17 added to THS4541xRGT so "update symbols from library" keeps it.
"""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__))
import ksch
from edit import Ed, fmt, U
from apply import near, pw

FONT = '(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify %s)\n\t\t)'

def hlabel(ed, name, shape, pt, rot, justify):
    ed.new.append('\t(hierarchical_label "%s"\n\t\t(shape %s)\n\t\t(at %s %s %d)\n\t\t%s\n\t\t(uuid "%s")\n\t)' % (name, shape, fmt(pt[0]), fmt(pt[1]), rot, FONT % justify, U()))
    ed.log.append(f'hierarchical label {name} ({shape}) at {pt}')

def wire_node(ed, a, b):
    m = [w for w in ed.sh.wires if {w[0], w[1]} == {a, b}]; assert len(m) == 1, (a, b, m); return m[0][2]

def junction_node(ed, pt):
    m = [j for j in ed.sh.root.kids('junction') if (ksch.f(j.kid('at')[1]), ksch.f(j.kid('at')[2])) == pt]; assert len(m) == 1, (pt, m); return m[0]

def ep_pin(indent):
    """pin 17 "EP", passive, visible, on the bottom edge of unit 2 at x = +2.54"""
    L = ['(pin passive line', '\t(at 2.54 -7.62 90)', '\t(length 2.54)', '\t(name "EP"', '\t\t(effects', '\t\t\t(font', '\t\t\t\t(size 0.508 0.508)', '\t\t\t)', '\t\t)', '\t)',
         '\t(number "17"', '\t\t(effects', '\t\t\t(font', '\t\t\t\t(size 1.27 1.27)', '\t\t\t)', '\t\t)', '\t)', ')']
    return ''.join('\n' + indent + l for l in L)

def add_ep(text, symnode, unit_suffix):
    """return (pos, pos, insertion) adding the EP pin at the end of the unit-2 sub-symbol"""
    sub = [k for k in symnode.kids('symbol') if k[1].endswith(unit_suffix)]; assert len(sub) == 1, [k[1] for k in symnode.kids('symbol')]
    sub = sub[0]
    nums = [p.kid('number')[1] for p in sub.kids('pin')]
    assert '17' not in nums and '13' in nums and '5' in nums, nums
    for p in sub.kids('pin'):                      # nothing may already sit where the new pin goes
        a = p.kid('at'); assert (ksch.f(a[1]), ksch.f(a[2])) != (2.54, -7.62), text[p.s:p.e]
    last = sub.kids('pin')[-1]
    j = text.rfind('\n', 0, last.s); indent = text[j + 1:last.s]; assert indent.strip('\t') == '', repr(indent)
    return (last.e, last.e, ep_pin(indent))

def driver(mx):
    ed = Ed('ADC_Driver.kicad_sch'); sh = ed.sh; t = sh.text
    lib = sh.root.kid('lib_symbols')
    stray = [n for n in lib.kids('symbol') if n[1] == 'THS4541xRGT_1']; good = [n for n in lib.kids('symbol') if n[1] == 'scope:THS4541xRGT']
    assert len(stray) == 1 and len(good) == 1
    def unit1(n, name):
        k = [x for x in n.kids('symbol') if x[1] == name]; assert len(k) == 1; return t[k[0].s:k[0].e].replace(name, 'X')
    assert unit1(stray[0], 'THS4541xRGT_1_1_1') == unit1(good[0], 'THS4541xRGT_1_1'), 'unit A drawings differ'
    ed.edits.append(add_ep(t, good[0], '_2_1')); ed.log.append('embedded scope:THS4541xRGT: pin 17 EP added to unit 2')
    ed.delete(stray[0], 'embedded stray symbol THS4541xRGT_1')
    ua = [s for s in sh.symbols if s['ref'] == 'U12' and int(s['unit']) == 1]; ub = [s for s in sh.symbols if s['ref'] == 'U12' and int(s['unit']) == 2]
    assert len(ua) == 1 and len(ub) == 1
    ua, ub = ua[0], ub[0]
    ln = ua['node'].kid('lib_name'); assert ln and ln[1] == 'THS4541xRGT_1' and ub['node'].kid('lib_name') is None
    ed.delete(ln, 'lib_name THS4541xRGT_1 on U12 unit A')
    assert '17' in [p[1] for p in ua['node'].kids('pin')] and '17' not in [p[1] for p in ub['node'].kids('pin')]
    lastpin = ub['node'].kids('pin')[-1]
    ed.edits.append((lastpin.e, lastpin.e, '\n\t\t(pin "17"\n\t\t\t(uuid "%s")\n\t\t)' % U())); ed.log.append('U12 unit B: instance pin 17 added')
    # exposed pad to the existing ground symbol under unit B
    assert (ub['x'], ub['y'], ub['rot'], ub['mir']) == (96.52, 57.15, 0, None)
    ep = (99.06, 64.77); g = (96.52, 68.58)
    gs = ed.sym('#PWR065'); assert gs['props']['Value'] == 'GND' and gs['pins']['1'][0] == g
    wire_node(ed, (96.52, 64.77), g)
    ed.wire(ep, (ep[0], g[1])); ed.wire((ep[0], g[1]), g); ed.junction(g)
    # power-down pin: was tied to V_s by a local label
    pd = ua['pins']['12'][0]; assert pd == (143.51, 91.44) and ua['pins']['12'][1] == '~{PD}'
    lab = [l for l in sh.labels if l['kind'] == 'label' and l['name'] == 'V_s' and l['pt'] == (138.43, 91.44)]; assert len(lab) == 1
    wire_node(ed, (138.43, 91.44), pd)
    ed.delete(lab[0]['node'], 'label V_s on the PD pin'); hlabel(ed, 'PGOOD', 'input', (138.43, 91.44), 180, 'right')
    # decoupling on V_s
    vs = (96.52, 48.26); assert sh._find if hasattr(sh, '_find') else True
    assert any(vs in (w[0], w[1]) for w in sh.wires)
    box = (117.0, 46.5, 142.0, 62.5); hits = near(ed, box); assert not hits, hits
    tmpl = ed.sym('C33'); assert tmpl['lib_id'] == 'Device:C' and tmpl['rot'] == 0
    gnd = ed.sym('#PWR082'); assert gnd['props']['Value'] == 'GND' and gnd['rot'] == 0
    xs = (120.65, 133.35)
    ed.wire(vs, (xs[0], vs[1])); ed.wire((xs[0], vs[1]), (xs[1], vs[1])); ed.junction((xs[0], vs[1]))
    for ref, val, x in (('C57', '0.1u', xs[0]), ('C58', '2.2u', xs[1])):
        y = round(vs[1] + 3.81, 4)
        ed.clone(tmpl, ref, (x, y), rot=0, value=val, footprint='Capacitor_SMD:C_0603_1608Metric')
        mx += 1; ed.clone(gnd, '#PWR0%d' % mx, (x, round(y + 3.81, 4)), rot=0)
    ed.text('C57, C58: place at U12 pins 5-8 (VS+)', (119.38, 45.72))
    for l in ed.apply(): print('[ADC_Driver.kicad_sch]', l)
    return mx

def power(mx):
    ed = Ed('power.kicad_sch'); sh = ed.sh
    u10 = ed.sym('U10'); p1 = u10['pins']['1']; assert p1 == ((166.37, 66.04), 'PGOOD'), p1
    assert not any(p1[0] in (w[0], w[1]) for w in sh.wires)
    # C23 + its ground 2.54 mm to the left
    DX = -2.54
    c23 = ed.sym('C23'); g = ed.sym('#PWR054'); assert (c23['x'], c23['y']) == (160.02, 64.77) and (g['x'], g['y']) == (160.02, 71.12)
    ed.shift_symbol(c23, DX, 0); ed.shift_symbol(g, DX, 0)
    for a, b in (((156.21, 60.96), (160.02, 60.96)), ((160.02, 60.96), (163.83, 60.96)), ((160.02, 71.12), (160.02, 68.58))):
        ed.delete(wire_node(ed, a, b), f'wire {a}-{b}')
    ed.delete(junction_node(ed, (160.02, 60.96)), 'junction (160.02, 60.96)')
    nx = round(160.02 + DX, 4)
    ed.wire((156.21, 60.96), (nx, 60.96)); ed.wire((nx, 60.96), (163.83, 60.96)); ed.wire((nx, 71.12), (nx, 68.58)); ed.junction((nx, 60.96))
    # the EN tie that the PGOOD wire crosses must be one unbroken segment at the crossing
    wire_node(ed, (163.83, 60.96), (163.83, 68.58))
    col = 161.29; top = 50.8
    box = (155.0, 36.0, 172.5, 52.5); hits = near(ed, box); assert not hits, hits
    assert not [w for w in sh.wires if col in (w[0][0], w[1][0]) and min(w[0][1], w[1][1]) < 66.04 and max(w[0][1], w[1][1]) > top]
    ed.wire(p1[0], (col, 66.04)); ed.wire((col, 66.04), (col, top)); ed.wire((col, top), (166.37, top)); ed.junction((col, top))
    hlabel(ed, 'PGOOD', 'output', (166.37, top), 0, 'left')
    tmpl = ed.sym('R72'); assert tmpl['lib_id'] == 'Device:R' and tmpl['rot'] == 0
    ed.clone(tmpl, 'R98', (col, round(top - 3.81, 4)), rot=0, value='10k')
    v33 = pw(ed, '+3V3', None); assert v33 and v33['lib_id'] == 'power:+3.3V'
    mx += 1; ed.clone(v33, '#PWR0%d' % mx, (col, round(top - 7.62, 4)), rot=0, prop_rel={'Reference': (0, 3.81, 0), 'Value': (0, -3.556, 0)})
    for l in ed.apply(): print('[power.kicad_sch]', l)
    return mx

def mcu():
    ed = Ed('MCU.kicad_sch'); sh = ed.sh
    p = ed.sym('U2')['pins']['36']; assert p == ((182.88, 181.61), 'GPIO28'), p
    nc = [n for n in sh.root.kids('no_connect') if (ksch.f(n.kid('at')[1]), ksch.f(n.kid('at')[2])) == p[0]]; assert len(nc) == 1
    ref = [l for l in sh.labels if l['kind'] == 'hierarchical_label' and l['name'] == 'PGAPWM']; assert len(ref) == 1 and ref[0]['pt'] == (196.85, 176.53)
    assert not [l for l in sh.labels if l['pt'][1] == 181.61 and 180 < l['pt'][0] < 215]
    ed.delete(nc[0], 'no-connect flag on GPIO28'); ed.wire(p[0], (196.85, 181.61)); hlabel(ed, 'PGOOD', 'input', (196.85, 181.61), 0, 'left')
    for l in ed.apply(): print('[MCU.kicad_sch]', l)

def root():
    ed = Ed('oscilloscope.kicad_sch'); sh = ed.sh; t = sh.text
    def sheet(name):
        m = [s for s in sh.root.kids('sheet') if any(p[1] == 'Sheetname' and p[2] == name for p in s.kids('property'))]; assert len(m) == 1, name; return m[0]
    def pin(name, typ, pt, rot, justify):
        return ('\n\t\t(pin "%s" %s\n\t\t\t(at %s %s %d)\n\t\t\t(uuid "%s")\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n\t\t\t\t(justify %s)\n\t\t\t)\n\t\t)'
                % (name, typ, fmt(pt[0]), fmt(pt[1]), rot, U(), justify))
    def box(s): a = s.kid('at'); z = s.kid('size'); return ksch.f(a[1]), ksch.f(a[2]), round(ksch.f(a[1]) + ksch.f(z[1]), 4), round(ksch.f(a[2]) + ksch.f(z[2]), 4)
    X, YB, YP = 99.06, 82.55, 55.88
    pwr = sheet('Power'); drv = sheet('ADC_Driver'); m = sheet('MCU')
    bp = box(pwr); bd = box(drv); bm = box(m)
    assert bp[2] == 96.52 and bp[1] < YP < bp[3] and X > bp[2], bp
    assert bd[1] == 99.06 and bd[0] < X < bd[2], bd
    assert bm[0] == 173.99 and bm[1] < YB < bm[3], bm
    for s in (pwr, drv, m): assert not [p for p in s.kids('pin') if p[1] == 'PGOOD']
    assert not [p for p in m.kids('pin') if abs(ksch.f(p.kid('at')[2]) - YB) < 1.3 and ksch.f(p.kid('at')[1]) == bm[0]]
    assert not [p for p in drv.kids('pin') if abs(ksch.f(p.kid('at')[1]) - X) < 1.3 and ksch.f(p.kid('at')[2]) == bd[1]]
    # nothing may end on the new route, and nothing may run along it
    for a, b, _ in sh.wires:
        for q in (a, b):
            assert not (q[0] == X and YP <= q[1] <= 99.06), q
            assert not (q[1] == YP and bp[2] <= q[0] <= X), q
            assert not (q[1] == YB and X <= q[0] <= 173.99), q
        assert not (a[0] == b[0] == X) and not (a[1] == b[1] == YB), (a, b)
    ins = pwr.kid('instances'); j = t.rfind('\n', 0, ins.s)
    ed.edits.append((j, j, pin('PGOOD', 'output', (bp[2], YP), 0, 'right')))
    for s, pt, rot, just in ((drv, (X, bd[1]), 90, 'right'), (m, (bm[0], YB), 180, 'left')):
        last = s.kids('pin')[-1]; ed.edits.append((last.e, last.e, pin('PGOOD', 'input', pt, rot, just)))
    ed.wire((bp[2], YP), (X, YP)); ed.wire((X, YP), (X, YB)); ed.wire((X, YB), (X, bd[1])); ed.wire((X, YB), (bm[0], YB)); ed.junction((X, YB))
    ed.label('PGOOD', (118.11, YB), 0)        # names the net /PGOOD
    ed.log.append('sheet pins PGOOD on Power, ADC_Driver, MCU and three wires')
    for l in ed.apply(): print('[oscilloscope.kicad_sch]', l)

def library():
    fn = 'scope.kicad_sym'; t = open(fn).read(); L = ksch.parse(t)
    s = [n for n in L.kids('symbol') if n[1] == 'THS4541xRGT']; assert len(s) == 1
    pos, _, ins = add_ep(t, s[0], '_2_1')
    open(fn, 'w').write(t[:pos] + ins + t[pos:]); print('[scope.kicad_sym] THS4541xRGT: pin 17 EP added to unit 2')

def main(d):
    os.chdir(d)
    mx = 0
    for fn in glob.glob('*.kicad_sch'):
        mx = max([mx] + [int(m) for m in re.findall(r'"#PWR0*(\d+)"', open(fn).read())])
    mx = driver(mx); mx = power(mx); mcu(); root(); library()

if __name__ == '__main__': main(sys.argv[1])
