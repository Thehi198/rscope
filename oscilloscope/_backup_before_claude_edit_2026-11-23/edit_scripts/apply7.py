"""Seventh batch.
#11: 1 k in series between the BOOT switch node (S2, R36) and QSPI_SS, drawn the way R94 is on the RUN line.
#12: 220 ohm between the clamp node (D3) and the OPA810 input; R69 and R95 in 1206.
To make room for the 220 ohm, everything on the Input sheet left of x = 145 mm is moved 7.62 mm to the left."""
import sys, os, re, collections
sys.path.insert(0, os.path.dirname(__file__))
import ksch, edit
from edit import Ed, fmt, U
from apply import near
from apply2 import set_prop
B, DX = 145.0, -7.62

def shift_text(t, kinds=('at', 'xy', 'start', 'end', 'mid', 'center')):
    def rep(m):
        x = float(m.group(2))
        return m.group(0) if x >= B else '(%s %s %s' % (m.group(1), fmt(x + DX), m.group(3))
    return re.sub(r'\((%s) (-?[\d.]+) (-?[\d.]+)' % '|'.join(kinds), rep, t)

def input_sheet(d, stage):
    ed = Ed('Input.kicad_sch'); sh = ed.sh
    for s in sh.symbols:                        # no symbol may straddle the boundary
        xs = [s['x']] + [p[0][0] for p in s['pins'].values()]
        assert all(x < B for x in xs) or all(x >= B for x in xs), ('straddles', s['ref'], xs)
    kinds = collections.Counter(k.tag for k in sh.root if isinstance(k, list))
    known = {'version', 'generator', 'generator_version', 'uuid', 'paper', 'lib_symbols', 'title_block', 'wire', 'junction', 'label', 'hierarchical_label',
             'global_label', 'text', 'symbol', 'no_connect', 'sheet_instances', 'embedded_fonts', 'rectangle', 'polyline'}
    assert set(kinds) <= known, set(kinds) - known
    u8 = ed.sym('U8'); d3 = ed.sym('D3'); p3 = u8['pins']['3'][0]; d33 = d3['pins']['3'][0]
    short = [w for w in sh.wires if {w[0], w[1]} == {d33, p3}]; assert len(short) == 1
    for k in sh.root:
        if not isinstance(k, list) or k.tag in ('lib_symbols', 'title_block', 'sheet_instances'): continue
        if k is short[0][2] and stage == 'all': continue           # replaced below
        t = sh.text[k.s:k.e]
        if k.tag == 'symbol':
            at = k.kid('at'); t2 = shift_text(t, ('at',)) if float(at[1]) < B else t
        else:
            t2 = shift_text(t)
        if t2 != t: ed.edits.append((k.s, k.e, t2))
    ed.log.append(f'moved {len(ed.edits)} elements left of x={B} by {DX} mm')
    nd = (round(d33[0] + DX, 4), d33[1])                             # clamp node after the move
    if stage == 'all':
        cx = 142.24; a = (round(cx - 3.81, 4), p3[1]); b = (round(cx + 3.81, 4), p3[1])
        assert nd[0] < a[0] and b[0] < p3[0]
        ed.delete(short[0][2], 'short wire D3.3 - U8.3')
        tmpl = ed.sym('R95'); assert tmpl['rot'] == 90
        ed.clone(tmpl, 'R97', (cx, p3[1]), rot=90, value='220', footprint='Resistor_SMD:R_0603_1608Metric')
        ed.wire(nd, a); ed.wire(b, p3)
        # R69 / R95 footprints: property edits must be merged with the move, so patch the already-queued texts
        for ref in ('R69', 'R95'):
            node = ed.sym(ref)['node']
            for i, (s0, e0, t0) in enumerate(ed.edits):
                if s0 == node.s and e0 == node.e:
                    t1, k = re.subn(r'\(property "Footprint" "(?:[^"\\]|\\.)*"', '(property "Footprint" "Resistor_SMD:R_1206_3216Metric"', t0, count=1); assert k == 1
                    ed.edits[i] = (s0, e0, t1); ed.log.append(f'{ref}: footprint -> R_1206_3216Metric'); break
            else: raise SystemExit('no queued edit for ' + ref)
    for l in ed.apply(): print('[Input.kicad_sch]', l)

def mcu_sheet(d):
    ed = Ed('MCU.kicad_sch'); sh = ed.sh
    s2 = ed.sym('S2'); r36 = ed.sym('R36'); node = (s2['pins']['2'][0][0], 72.39)
    lab = [l for l in sh.labels if l['kind'] == 'label' and l['name'] == 'BOOT' and l['pt'] == (46.99, 72.39)]; assert len(lab) == 1
    stub = [w for w in sh.wires if {w[0], w[1]} == {(44.45, 72.39), (46.99, 72.39)}]; assert len(stub) == 1
    assert not near(ed, (22.0, 68.5, 43.0, 76.5)), near(ed, (22.0, 68.5, 43.0, 76.5))
    ed.delete(lab[0]['node'], 'label BOOT at the switch node'); ed.delete(stub[0][2], 'label stub at the switch node')
    tmpl = ed.sym('R94'); assert tmpl['rot'] == 90
    cx = 36.83; a = (round(cx - 3.81, 4), 72.39); b = (round(cx + 3.81, 4), 72.39)
    ed.clone(tmpl, 'R96', (cx, 72.39), rot=90, value='1k')
    ed.wire(b, node); end = (round(a[0] - 2.54, 4), 72.39); ed.wire(end, a)
    ed.label('BOOT', end, 180, 'right bottom')
    for l in ed.apply(): print('[MCU.kicad_sch]', l)

def main(d, stage='all'):
    os.chdir(d); input_sheet(d, stage)
    if stage == 'all': mcu_sheet(d)

if __name__ == '__main__': main(*sys.argv[1:])
