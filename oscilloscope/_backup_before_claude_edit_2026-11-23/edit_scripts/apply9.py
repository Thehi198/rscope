"""Ninth batch.
#22: D3 BAV99 -> BAV199 (same SOT-23 pinout, same symbol); 0.1u on -4VA for U1 pin 4 (C59) and U14 pin 7 (C60);
     4.7u 0805 rail bulk near the PGA on -4VA (C61) and +4VA (C62).  Run with "part22".
#10: unfitted second ADC clock path from GPIO19 (apply9_clock.py). Designed and rehearsed 2026-11-23 but NOT applied: the user deferred it.
     Before applying it later, renumber its C61/C62 (now used by the bulk capacitors).
"""
import sys, os, re, glob
sys.path.insert(0, os.path.dirname(__file__))
import ksch
from edit import Ed, fmt, U
from apply import near, pw
from apply2 import set_prop
from apply8 import hlabel, wire_node

def max_pwr():
    mx = 0
    for fn in glob.glob('*.kicad_sch'):
        mx = max([mx] + [int(m) for m in re.findall(r'"#PWR0*(\d+)"', open(fn).read())])
    return mx

def input_sheet():
    ed = Ed('Input.kicad_sch')
    d3 = ed.sym('D3'); assert d3['lib_id'] == 'Diode:BAV99' and d3['props']['Value'] == 'BAV99' and d3['props']['Footprint'] == 'Package_TO_SOT_SMD:SOT-23'
    ed.set_value('D3', 'BAV199')
    set_prop(ed, 'D3', 'Description', 'BAV199 low-leakage double diode, series, SOT-23')
    set_prop(ed, 'D3', 'Datasheet', 'https://www.onsemi.com/pdf/datasheet/bav199lt1-d.pdf')
    for l in ed.apply(): print('[Input.kicad_sch]', l)

def pga(mx):
    ed = Ed('PGA.kicad_sch'); sh = ed.sh
    tmpl = ed.sym('C30'); assert tmpl['lib_id'] == 'Device:C' and tmpl['rot'] == 90 and tmpl['props']['Value'] == '0.1u'
    gnd = ed.sym('#PWR079'); assert gnd['props']['Value'] == 'GND' and gnd['rot'] == 0
    neg_up = ed.sym('#PWR071'); neg_dn = ed.sym('#PWR072')
    assert neg_up['props']['Value'] == '-4VA' and neg_up['rot'] == 0 and neg_dn['props']['Value'] == '-4VA' and neg_dn['rot'] == 180
    u1 = ed.sym('U1'); u14 = ed.sym('U14')
    assert u1['pins']['4'] == ((232.41, 129.54), 'V-') and u14['pins']['7'] == ((120.65, 40.64), 'VEE')
    # C60 at U14 pin 7: GND - C60 - existing -4VA symbol node, drawn like C31 on the VCC pin
    node = (120.65, 38.1); assert neg_up['pins']['1'][0] == node; wire_node(ed, node, (120.65, 40.64))
    box = (103.0, 28.0, 119.5, 42.0); hits = near(ed, box); assert not hits, hits
    cy = 38.1; cx = 114.3
    ed.clone(tmpl, 'C60', (cx, cy), rot=90, value='0.1u')
    ed.wire((round(cx + 3.81, 4), cy), node); ed.junction(node)
    g = (round(cx - 3.81 - 2.54, 4), cy); ed.wire(g, (round(cx - 3.81, 4), cy))
    mx += 1; ed.clone(gnd, '#PWR0%d' % mx, g, rot=0)
    # C59 for U1 pin 4: there is no room at the pin (feedback wire on one side, the c_+ label on the other),
    # so it is drawn beside the amplifier on the same power nets with a placement note
    box = (246.5, 124.0, 272.0, 149.0); hits = near(ed, box); assert not hits, hits
    cx, cy = 255.27, 134.62
    ed.clone(tmpl, 'C59', (cx, cy), rot=90, value='0.1u')
    g = (round(cx - 3.81 - 2.54, 4), cy); ed.wire(g, (round(cx - 3.81, 4), cy))
    mx += 1; ed.clone(gnd, '#PWR0%d' % mx, g, rot=0)
    r = (round(cx + 3.81, 4), cy); n = (r[0], round(cy + 2.54, 4)); ed.wire(r, n)
    mx += 1; ed.clone(neg_dn, '#PWR0%d' % mx, n, rot=180)
    ed.text('C59: place at U1 pin 4 (V-)', (246.38, 146.05))
    # rail bulk capacitors the OPA699 datasheet asks for near the amplifier (2.2 to 6.8 uF per rail, may be shared)
    box = (148.0, 122.0, 176.0, 150.0); hits = near(ed, box); assert not hits, hits
    cvt = ed.sym('C27'); assert cvt['lib_id'] == 'Device:C' and cvt['rot'] == 0
    pos = ed.sym('#PWR073'); assert pos['props']['Value'] == '+4VA' and pos['rot'] == 0
    for ref, rail, x in (('C62', pos, 154.94), ('C61', neg_up, 167.64)):
        y = 133.35
        ed.clone(cvt, ref, (x, y), rot=0, value='4.7u', footprint='Capacitor_SMD:C_0805_2012Metric')
        mx += 1; ed.clone(rail, '#PWR0%d' % mx, (x, round(y - 3.81, 4)), rot=0)
        mx += 1; ed.clone(gnd, '#PWR0%d' % mx, (x, round(y + 3.81, 4)), rot=0, prop_rel={'Reference': (0, 6.35, 0), 'Value': (0, 5.08, 0)})
    ed.text('C61, C62: rail bulk for U1 and U14, place between them', (149.86, 148.59))
    for l in ed.apply(): print('[PGA.kicad_sch]', l)
    return mx

def main(d, what='all'):
    os.chdir(d)
    if what == 'all':
        import apply9_clock; apply9_clock.preflight()     # fail before anything is written
    mx = max_pwr()
    input_sheet(); mx = pga(mx)
    if what == 'all':
        import apply9_clock
        apply9_clock.clock(mx)

if __name__ == '__main__': main(*sys.argv[1:])
