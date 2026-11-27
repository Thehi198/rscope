"""Third batch: wire the oscillator output (X1 pin 3) to XIN instead of the enable pin, and merge DGND into GND."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import ksch, edit
from edit import Ed, fmt, U

def set_value(ed, sym, val):
    for p in sym['node'].kids('property'):
        if p[1] == 'Value':
            t = ed.node_text(p); t2 = re.sub(r'\(property "Value" "(?:[^"\\]|\\.)*"', '(property "Value" "%s"' % val, t, count=1)
            ed.edits.append((p.s, p.e, t2)); ed.log.append(f"{sym['ref']}: value {sym['props']['Value']} -> {val}")

def move_wire(ed, a, b, a2, b2):
    hit = [w for w in ed.sh.wires if {w[0], w[1]} == {a, b}]
    assert len(hit) == 1, (a, b, len(hit))
    node = hit[0][2]; t = ed.node_text(node)
    t2 = re.sub(r'\(xy [-\d.]+ [-\d.]+\) \(xy [-\d.]+ [-\d.]+\)', '(xy %s %s) (xy %s %s)' % (fmt(a2[0]), fmt(a2[1]), fmt(b2[0]), fmt(b2[1])), t, count=1)
    assert t2 != t
    ed.edits.append((node.s, node.e, t2)); ed.log.append(f'wire {a}-{b} -> {a2}-{b2}')

def main(d):
    os.chdir(d)
    # ---- DGND -> GND (the symbols are ordinary GND symbols whose Value was changed)
    for fn in ('LA.kicad_sch', 'trigger.kicad_sch'):
        ed = Ed(fn)
        for s in ed.sh.symbols:
            if s['ref'].startswith('#PWR') and s['props'].get('Value') == 'DGND':
                assert s['lib_id'] == 'power:GND', s['lib_id']
                set_value(ed, s, 'GND')
        for l in ed.apply(): print(f'[{fn}]', l)
    # ---- X1: output (pin 3) to XIN, enable (pin 1) left open with a no-connect flag
    ed = Ed('MCU.kicad_sch'); x1 = ed.sym('X1'); u2 = ed.sym('U2')
    p1, p3, xin = x1['pins']['1'][0], x1['pins']['3'][0], u2['pins']['30'][0]
    assert x1['pins']['1'][1] == 'ENA' and x1['pins']['3'][1] == 'OUT'
    ws = [(w[0], w[1]) for w in ed.sh.wires if p1 in (w[0], w[1])]
    assert len(ws) == 1, ws
    a, b = ws[0]; far = b if a == p1 else a                      # horizontal stub away from pin 1
    assert abs(far[1] - p1[1]) < 1e-6, 'expected a horizontal stub at pin 1'
    vs = [(w[0], w[1]) for w in ed.sh.wires if far in (w[0], w[1]) and p1 not in (w[0], w[1])]
    assert len(vs) == 1 and abs(vs[0][0][0] - vs[0][1][0]) < 1e-6, vs  # one vertical wire continues from there
    va, vb = vs[0]; vfar = vb if va == far else va
    new_far = (far[0], p3[1])
    move_wire(ed, a, b, p3, new_far)
    move_wire(ed, va, vb, new_far, vfar)
    ed.new.append('\t(no_connect\n\t\t(at %s %s)\n\t\t(uuid "%s")\n\t)' % (fmt(p1[0]), fmt(p1[1]), U()))
    ed.log.append(f'no-connect flag on X1 pin 1 at {p1}')
    for l in ed.apply(): print('[MCU.kicad_sch]', l)

if __name__ == '__main__': main(sys.argv[1])
