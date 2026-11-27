import sys, re, os
sys.path.insert(0, os.path.dirname(__file__))
import ksch, edit
from edit import Ed
LIBFILE = os.path.expanduser('~/.local/share/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/active/files/symbols/Connector_Generic.kicad_sym')
G = 1.27
DIRS = {0: (0, -1), 90: (-1, 0), 180: (0, 1), 270: (1, 0)}

def near(ed, box, ignore_pts=()):
    """report existing connection points / symbol origins / texts inside box (x0,y0,x1,y1)"""
    x0, y0, x1, y1 = box; hits = []
    def inb(p): return x0 - 1e-6 <= p[0] <= x1 + 1e-6 and y0 - 1e-6 <= p[1] <= y1 + 1e-6
    for a, b, _ in ed.sh.wires:
        for p in (a, b):
            if inb(p) and p not in ignore_pts: hits.append(('wire', p))
        # wire crossing box
        if abs(a[0]-b[0]) < 1e-6 and x0 < a[0] < x1 and min(a[1], b[1]) < y1 and max(a[1], b[1]) > y0 and a not in ignore_pts and b not in ignore_pts: hits.append(('wire-cross', a, b))
        if abs(a[1]-b[1]) < 1e-6 and y0 < a[1] < y1 and min(a[0], b[0]) < x1 and max(a[0], b[0]) > x0 and a not in ignore_pts and b not in ignore_pts: hits.append(('wire-cross', a, b))
    for s in ed.sh.symbols:
        if inb((s['x'], s['y'])) and (s['x'], s['y']) not in ignore_pts: hits.append(('sym', s['ref'], (s['x'], s['y'])))
        for n, (pt, nm) in s['pins'].items():
            if inb(pt) and pt not in ignore_pts: hits.append(('pin', s['ref'], n, pt))
    for l in ed.sh.labels:
        if inb(l['pt']): hits.append(('label', l['name'], l['pt']))
    for t in ed.sh.root.kids('text'):
        p = (float(t.kid('at')[1]), float(t.kid('at')[2]))
        if inb(p): hits.append(('text', t[1][:20], p))
    return hits

def rtemplate(ed, rot, others):
    for e in [ed] + others:
        t = e.template('Device:R', rot=rot)
        if t: return t, e
    raise SystemExit('no R template rot %d' % rot)

def inline_link(ed, pwr_ref, new_ref, value, others, step=7.62, prop_rel=None, pwr_value_at=None):
    s = ed.sym(pwr_ref); P = s['pins']['1'][0]; d = DIRS[s['rot']]
    Q = (round(P[0] + step * d[0], 4), round(P[1] + step * d[1], 4))
    C = (round(P[0] + step / 2 * d[0], 4), round(P[1] + step / 2 * d[1], 4))
    box = (min(P[0], Q[0]) - 2.0, min(P[1], Q[1]) - 2.0, max(P[0], Q[0]) + 2.0, max(P[1], Q[1]) + 2.0)
    box = (box[0] + (0 if d[0] >= 0 else -5) , box[1] + (0 if d[1] >= 0 else -5), box[2] + (5 if d[0] > 0 else 0), box[3] + (5 if d[1] > 0 else 0))
    h = [x for x in near(ed, box, ignore_pts=(P,)) if not (x[0] == 'sym' and x[1] == pwr_ref) and not (x[0] == 'pin' and x[1] == pwr_ref)]
    ed.log.append(f'inline {new_ref} at {pwr_ref} P={P} -> Q={Q}; neighbours in corridor: {h}')
    ed.shift_symbol(s, step * d[0], step * d[1], field_pos={'Value': pwr_value_at} if pwr_value_at else None)
    rot = 0 if d[0] == 0 else 90
    t, src = rtemplate(ed, rot, others)
    ed.clone(t, new_ref, C, rot=rot, value=value, src_ed=src, prop_rel=prop_rel)
    # which pin lands where (for the report): Device:R pin1 (0,3.81) pin2 (0,-3.81)
    return P, Q

def tp_row(ed, tp_tmpl, tp_src, ref, pt, net=None, power=None, others=(), label_kind='label'):
    """test point with flag to the left (rot 180), pin at pt, stub to the right, then label or power symbol"""
    x, y = pt
    ed.clone(tp_tmpl, ref, (x, y), rot=180, src_ed=tp_src, prop_rel={'Reference': (-10.16, 0, 0), 'Value': (-10.16, 2.54, 0)}, hide={'Value': True})
    e = (round(x + 5.08, 4), y)
    ed.wire((x, y), e)
    if net: ed.label(net, e, 0)
    if power:
        t = pw(ed, power, 0) or pw(ed, power, None)
        rel = {'Reference': (0, 6.35, 0), 'Value': (0, 5.08, 0)} if power == 'GND' else {'Reference': (0, 3.81, 0), 'Value': (0, -5.08, 0)}
        assert t, power
        ed.clone(t, next_pwr(), e, rot=0, prop_rel=rel)

def pw(ed, value, rot=0):
    c = [x for x in ed.sh.symbols if x['ref'].startswith('#PWR') and x['props'].get('Value') == value and (rot is None or x['rot'] == rot) and not x['mir']]
    return c[0] if c else None

_pwr = [0]
def next_pwr():
    _pwr[0] += 1; return '#PWR0%d' % _pwr[0]

def main(d):
    os.chdir(d)
    E = {k: Ed(v) for k, v in dict(root='oscilloscope.kicad_sch', power='power.kicad_sch', pga='PGA.kicad_sch', adc='ADC.kicad_sch', drv='ADC_Driver.kicad_sch', mcu='MCU.kicad_sch', inp='Input.kicad_sch').items()}
    # highest existing #PWR number across all sheets
    mx = 0
    for fn in os.listdir('.'):
        if fn.endswith('.kicad_sch'):
            mx = max([mx] + [int(m) for m in re.findall(r'"#PWR0*(\d+)"', open(fn).read())])
    _pwr[0] = max(mx, 200)
    others = [E['power'], E['adc'], E['mcu']]
    tp_src = E['power']; tp_tmpl = tp_src.sym('TP14')
    for k in ('adc', 'mcu', 'inp'): E[k].ensure_lib('Connector:TestPoint_Flag', tp_src)

    # ---------- 1. values
    for r, v in (('R72', '243k'), ('R73', '100k'), ('R76', '200k'), ('R77', '100k')): E['power'].set_value(r, v)
    for r, v in (('R60', '1.82k'), ('R64', '1.74k'), ('R70', '14k')): E['pga'].set_value(r, v)

    # ---------- 2. rail links (resistor inserted between the existing power symbol and the branch it fed)
    inline_link(E['root'], '#PWR045', 'R83', '0.33', others, prop_rel={'Reference': (-5.08, -1.27, 0), 'Value': (-5.08, 1.27, 0)}, pwr_value_at=(188.595, 15.24, 0))       # USB VBUS -> +5V
    inline_link(E['power'], '#PWR024', 'R84', '0', others)          # +5V -> U7 in
    inline_link(E['power'], '#PWR029', 'R85', '0', others)          # +5V -> U4 in/en
    inline_link(E['power'], '#PWR053', 'R86', '0.47', others)       # +5V -> U10 VIN/EN
    inline_link(E['power'], '#PWR034', 'R90', '0', others, prop_rel={'Reference': (2.54, 3.81, 90), 'Value': (2.54, 6.35, 90)})          # U4 out -> +1V8
    inline_link(E['adc'], '#PWR04', 'R88', '0', others)             # +3V3 -> ADC IOVDD
    inline_link(E['drv'], '#PWR074', 'R89', '0', others)            # +3V3 -> U12 VS+
    # R87: +3V3 -> MCU +3.3V, drawn on its own in free space on the MCU sheet
    m = E['mcu']; cx, cy = 60.96, 241.3
    t, src = rtemplate(m, 90, others)
    m.clone(t, 'R87', (cx, cy), rot=90, value='0', src_ed=src, prop_rel={'Reference': (0, 3.81, 90), 'Value': (0, 6.35, 90)})
    L = (round(cx - 3.81, 4), cy); R = (round(cx + 3.81, 4), cy)
    for (pin, lib, sgn) in ((L, '+3V3', -1), (R, '+3.3V', 1)):
        a = (round(pin[0] + sgn * 2.54, 4), pin[1]); b = (a[0], round(pin[1] - 2.54, 4))
        m.wire(pin, a); m.wire(a, b)
        tt = pw(m, lib, 0); assert tt, lib; m.clone(tt, next_pwr(), b, rot=0)
    m.text('Rail link: +3V3 to MCU supply', (45.72, 229.87))
    # J7 bench-supply header on the root sheet
    r = E['root']
    libtxt = open(LIBFILE).read(); ln = ksch.parse(libtxt)
    cn = [n for n in ln.kids('symbol') if n[1] == 'Conn_01x02'][0]
    raw = libtxt[cn.s:cn.e].replace('(symbol "Conn_01x02"', '(symbol "Connector_Generic:Conn_01x02"', 1)
    raw = '\t\t' + raw.replace('\n', '\n\t')
    r.ensure_lib('Connector_Generic:Conn_01x02', raw=raw)
    jx, jy = 231.14, 30.48
    rt = r.template('Device:R', rot=0)
    r.clone(rt, 'J7', (jx, jy), rot=0, value='Bench_5V', footprint='Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', lib_id='Connector_Generic:Conn_01x02',
            prop_rel={'Reference': (0, -5.08, 0), 'Value': (0, 6.35, 0)}, extra_props={'Description': 'Generic connector, single row, 01x02, script generated (kicad-library-utils/schlib/autogen/connector/)', 'Datasheet': ''})
    p1 = (round(jx - 5.08, 4), jy); p2 = (round(jx - 5.08, 4), round(jy + 2.54, 4))
    a1 = (round(p1[0] - 5.08, 4), p1[1]); b1 = (a1[0], round(p1[1] - 2.54, 4))
    a2 = (round(p2[0] - 5.08, 4), p2[1]); b2 = (a2[0], round(p2[1] + 2.54, 4))
    r.wire(p1, a1); r.wire(a1, b1); r.wire(p2, a2); r.wire(a2, b2)
    r.clone(pw(r, '+5V', 0), next_pwr(), b1, rot=0)
    r.clone(pw(r, 'GND', 0), next_pwr(), b2, rot=0)
    r.log.append(f'J7 neighbours: {near(r, (jx-16, jy-10, jx+8, jy+12))}')

    # ---------- 3. test points
    # ADC sheet block
    a = E['adc']; x1, x2, y0 = 109.22, 147.32, 143.51
    a.text('Test points', (95.25, 137.16))
    rows = [(x1, 0, 'TP15', 'adc_clock'), (x1, 1, 'TP16', 'Dclk'), (x1, 2, 'TP17', 'D0'), (x1, 3, 'TP18', 'D7'),
            (x2, 0, 'TP19', 'RST'), (x2, 1, 'TP20', 'M1'), (x2, 2, 'TP29', 'VCM')]
    for x, i, ref, net in rows: tp_row(a, tp_tmpl, tp_src, ref, (x, round(y0 + 7.62 * i, 4)), net=net)
    tp_row(a, tp_tmpl, tp_src, 'TP31', (x2, round(y0 + 7.62 * 3, 4)), power='GND')
    adc = a.sym('ADC3908S125'); m1 = adc['pins']['18'][0]; m1b = (round(m1[0] - 2.54, 4), m1[1])
    assert any(abs(w[0][1] - m1[1]) < 1e-6 and abs(w[1][1] - m1[1]) < 1e-6 and min(w[0][0], w[1][0]) - 1e-6 <= m1b[0] <= max(w[0][0], w[1][0]) + 1e-6 for w in a.sh.wires), 'no wire under M1 label'
    a.label('M1', m1b, 180, 'right bottom')
    a.new.append('\t(rectangle\n\t\t(start 91.44 132.08)\n\t\t(end 172.72 176.53)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "%s")\n\t)' % edit.U())
    a.log.append(f'ADC TP block neighbours: {near(a, (91.44, 132.08, 172.72, 176.53))}')
    # MCU sheet block
    x, y0 = 50.8, 165.1
    m.text('Test points', (36.83, 158.75))
    for i, (ref, net) in enumerate((('TP21', 'PGAD0'), ('TP22', 'PGAD1'), ('TP23', 'PGAD2'), ('TP24', 'RUN'), ('TP25', 'XIN'))):
        tp_row(m, tp_tmpl, tp_src, ref, (x, round(y0 + 7.62 * i, 4)), net=net)
    tp_row(m, tp_tmpl, tp_src, 'TP26', (x, round(y0 + 7.62 * 5 + 5.08, 4)), power='+1V1', others=others)
    tp_row(m, tp_tmpl, tp_src, 'TP32', (x, round(y0 + 7.62 * 6 + 5.08, 4)), power='GND')
    u2 = m.sym('U2'); m.label('XIN', u2['pins']['30'][0], 180, 'right bottom')
    m.log.append(f'MCU TP block neighbours: {near(m, (30, 155, 95, 250))}')
    # Power sheet block
    p = E['power']; x, y0 = 60.96, 132.08
    p.text('Test points', (46.99, 125.73))
    tp_row(p, tp_tmpl, tp_src, 'TP27', (x, y0), net='out+')
    tp_row(p, tp_tmpl, tp_src, 'TP28', (x, round(y0 + 7.62, 4)), net='out-')
    tp_row(p, tp_tmpl, tp_src, 'TP30', (x, round(y0 + 15.24, 4)), power='GND')
    p.log.append(f'Power TP block neighbours: {near(p, (40, 120, 95, 160))}')
    # Input sheet: ground pad for the front end
    n = E['inp']
    tp_row(n, tp_tmpl, tp_src, 'TP33', (104.14, 104.14), power='GND')
    n.text('Front-end ground pad for the probe', (88.9, 97.79))
    n.log.append(f'Input TP neighbours: {near(n, (85, 92, 130, 115))}')
    # ---------- 4. MCU sheet: untangle overlapping reference/value texts of the decoupling parts
    gx = [float(p.kid('at')[1]) for sy in m.sh.symbols if sy['ref'].startswith('#PWR') and sy['props'].get('Value') == 'GND' and 95 < sy['x'] < 111 and 100 < sy['y'] < 206 for p in sy['node'].kids('property') if p[1] == 'Value']
    m.log.append(f'GND value-text x positions near the caps: min {min(gx)}')
    assert min(gx) > 95.5, gx
    for ref in ('C19', 'C40', 'C41', 'C42', 'C43', 'C44', 'C45', 'C48', 'C49', 'C50', 'C51', 'C52', 'C53', 'C54'):
        c = m.sym(ref)
        m.move_fields(ref, {'Reference': (85.09, c['y'], 90), 'Value': (91.44, c['y'], 90)})
    l1 = m.sym('L1')
    m.move_fields('L1', {'Reference': (118.11, 183.26, 0), 'Value': (118.11, 185.04, 0)})
    for k, e in E.items():
        for l in e.apply(): print(f'[{k}]', l)

if __name__ == '__main__': main(sys.argv[1])
