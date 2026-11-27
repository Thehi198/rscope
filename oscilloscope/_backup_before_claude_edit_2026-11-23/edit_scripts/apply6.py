"""Sixth batch (#9): capacitors directly on the LM27762 OUT+ and OUT- pins, larger post-filter and CP capacitors."""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__))
import ksch
from edit import Ed
from apply import near, pw

def main(d):
    os.chdir(d)
    mx = 0
    for fn in glob.glob('*.kicad_sch'):
        mx = max([mx] + [int(m) for m in re.findall(r'"#PWR0*(\d+)"', open(fn).read())])
    ed = Ed('power.kicad_sch')
    for ref, val in (('C21', '10u'), ('C37', '10u'), ('C22', '10u')): ed.set_value(ref, val)
    tmpl = ed.sym('C22'); assert tmpl['lib_id'] == 'Device:C' and tmpl['rot'] == 0
    gnd = pw(ed, 'GND', 0); assert gnd
    box = (160.0, 99.0, 212.0, 118.0)
    hits = near(ed, box); assert not hits, hits
    for i, (ref, net, x) in enumerate((('C55', 'out+', 170.18), ('C56', 'out-', 190.5))):
        y = 106.68; top = (x, round(y - 3.81, 4)); bot = (x, round(y + 3.81, 4)); stub = (round(x + 10.16, 4), top[1])
        ed.clone(tmpl, ref, (x, y), rot=0, value='4.7u', footprint='Capacitor_SMD:C_0603_1608Metric')
        ed.wire(top, stub); ed.label(net, stub, 0)
        mx += 1; ed.clone(gnd, '#PWR0%d' % mx, bot, rot=0, prop_rel={'Reference': (0, 6.35, 0), 'Value': (0, 5.08, 0)})
    ed.text('C55, C56: place at U10 pins 11 and 6', (165.1, 123.19))
    for l in ed.apply(): print('[power.kicad_sch]', l)

if __name__ == '__main__': main(sys.argv[1])
