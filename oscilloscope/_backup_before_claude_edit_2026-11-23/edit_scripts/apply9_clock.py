"""#10: unfitted second ADC clock path, drawn on the MCU sheet. Every new part is DNP.

GPIO19 (CLK2) -> R99 100R -> U15 74LVC1G125 A (C62 trim pad and R100 100k to GND) ; U15 Y -> R102 33R -> net of GPIO13 (ADCCLK)
U15 /OE <- GPIO35 (CLK2_OE), R101 10k pull-up to +3V3 ; U15 VCC = +3V3 with C61 0.1u.
"""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import ksch
from edit import Ed, fmt, U
from apply import near, pw

STOCK = os.environ.get('KICAD_74XGXX', '')

def preflight():
    assert STOCK and os.path.isfile(STOCK), 'set KICAD_74XGXX to the stock 74xGxx.kicad_sym'
    stock_symbol('74LVC1G125', '74xGxx')

def stock_symbol(name, lib):
    t = open(STOCK).read(); L = ksch.parse(t)
    n = [x for x in L.kids('symbol') if x[1] == name]; assert len(n) == 1
    assert n[0].kid('extends') is None
    s = t[n[0].s:n[0].e]
    s = s.replace('(symbol "%s"' % name, '(symbol "%s:%s"' % (lib, name), 1)
    return '\t\t' + s.replace('\n', '\n\t')

def clock(mx):
    ed = Ed('MCU.kicad_sch'); sh = ed.sh
    pga = Ed('PGA.kicad_sch')                       # only read, for capacitor templates with tidy field positions
    u2 = ed.sym('U2')
    p19 = u2['pins']['19']; p35 = u2['pins']['44']; p13 = u2['pins']['12']
    assert p19 == ((182.88, 135.89), 'GPIO19') and p35 == ((182.88, 217.17), 'GPIO35') and p13 == ((182.88, 105.41), 'GPIO13'), (p19, p35, p13)
    hl = [l for l in sh.labels if l['kind'] == 'hierarchical_label' and l['name'] == 'ADCCLK']; assert len(hl) == 1 and hl[0]['pt'] == (198.12, 105.41)
    assert not [l for l in sh.labels if l['name'] in ('CLK2', 'CLK2_OE')]
    assert not [l for l in sh.labels if l['kind'] == 'label' and l['name'] == 'ADCCLK']
    nc = [n for n in sh.root.kids('no_connect') if (ksch.f(n.kid('at')[1]), ksch.f(n.kid('at')[2])) == p19[0]]; assert len(nc) == 1
    assert not any(p35[0] in (w[0], w[1]) for w in sh.wires) and p35[0] not in sh.noconnects
    ed.delete(nc[0], 'no-connect flag on GPIO19')
    for (pt, _), name in ((p19, 'CLK2'), (p35, 'CLK2_OE')):
        e = (186.69, pt[1]); ed.wire(pt, e); ed.label(name, e, 0)

    box = (243.84, 83.82, 345.44, 160.02); hits = near(ed, box); assert not hits, hits
    def dnp():
        assert ed.new[-1].count('(dnp no)') == 1; ed.new[-1] = ed.new[-1].replace('(dnp no)', '(dnp yes)')
    rh = ed.sym('R94'); rv = ed.sym('R35'); assert rh['rot'] == 90 and rv['rot'] == 0 and rh['lib_id'] == rv['lib_id'] == 'Device:R'
    ch = pga.sym('C30'); cv = pga.sym('C27'); assert ch['rot'] == 90 and cv['rot'] == 0 and ch['lib_id'] == cv['lib_id'] == 'Device:C'
    assert 'Device:C' in sh.lib
    gnd = pw(ed, 'GND', 0); v33 = pw(ed, '+3.3V', 0); assert gnd and v33 and v33['lib_id'] == 'power:+3.3V'   # MCU-side 3.3 V net, same domain as the GPIOs
    FP_R = 'Resistor_SMD:R_0603_1608Metric'; FP_C = 'Capacitor_SMD:C_0603_1608Metric'
    def power(sym, pt):
        nonlocal mx
        mx += 1; ed.clone(sym, '#PWR0%d' % mx, pt, rot=0)

    X, Y = 299.72, 116.84
    A = (round(X - 15.24, 4), Y); Yo = (round(X + 12.7, 4), Y); OE = (X, round(Y - 10.16, 4)); VCC = (round(X - 5.08, 4), round(Y - 10.16, 4)); G = (round(X - 5.08, 4), round(Y + 10.16, 4))
    # U15
    ed.ensure_lib('74xGxx:74LVC1G125', raw=stock_symbol('74LVC1G125', '74xGxx'))
    ed.clone(rv, 'U15', (X, Y), rot=0, value='SN74LVC1G125DBV', footprint='Package_TO_SOT_SMD:SOT-23-5', lib_id='74xGxx:74LVC1G125',
             prop_rel={'Reference': (2.54, 10.16, 0), 'Value': (2.54, 12.7, 0)},
             extra_props={'Datasheet': 'https://www.ti.com/lit/ds/symlink/sn74lvc1g125.pdf', 'Description': 'Single 3-state buffer, delay element of the second ADC clock path'})
    t = ed.new[-1]; node = ksch.parse(t); pins = node.kids('pin'); assert [p[1] for p in pins] == ['1', '2'] or sorted(p[1] for p in pins) == ['1', '2']
    newpins = '\n'.join('\t\t(pin "%d"\n\t\t\t(uuid "%s")\n\t\t)' % (i, U()) for i in range(1, 6))
    s0 = t.rfind('\n', 0, pins[0].s) + 1; e0 = pins[-1].e
    ed.new[-1] = t[:s0] + newpins + t[e0:]; dnp()
    power(gnd, G)
    # supply
    j = (VCC[0], 101.6); top = (VCC[0], 96.52)
    ed.wire(VCC, j); ed.wire(j, top); ed.junction(j); power(v33, top)
    cx = round(j[0] - 6.35, 4)
    ed.clone(ch, 'C61', (cx, j[1]), rot=90, value='0.1u', footprint=FP_C, src_ed=pga); dnp()
    ed.wire((round(cx + 3.81, 4), j[1]), j); g = (round(cx - 6.35, 4), j[1]); ed.wire(g, (round(cx - 3.81, 4), j[1])); power(gnd, g)
    # input side
    lab = (250.19, Y); r99 = 259.08
    ed.label('CLK2', lab, 180, 'right bottom'); ed.wire(lab, (round(r99 - 3.81, 4), Y))
    ed.clone(rh, 'R99', (r99, Y), rot=90, value='100', footprint=FP_R); dnp()
    xc, xr = 269.24, 279.4
    ed.wire((round(r99 + 3.81, 4), Y), (xc, Y)); ed.wire((xc, Y), (xr, Y)); ed.wire((xr, Y), A); ed.junction((xc, Y)); ed.junction((xr, Y))
    ed.clone(cv, 'C62', (xc, round(Y + 3.81, 4)), rot=0, value='open', footprint=FP_C, src_ed=pga); dnp(); power(gnd, (xc, round(Y + 7.62, 4)))
    ed.clone(rv, 'R100', (xr, round(Y + 3.81, 4)), rot=0, value='100k', footprint=FP_R); dnp(); power(gnd, (xr, round(Y + 7.62, 4)))
    # enable
    yo = 104.14; xp = 309.88; end = (320.04, yo)
    ed.wire(OE, (X, yo)); ed.wire((X, yo), (xp, yo)); ed.wire((xp, yo), end); ed.junction((xp, yo)); ed.label('CLK2_OE', end, 0)
    ed.clone(rv, 'R101', (xp, round(yo - 3.81, 4)), rot=0, value='10k', footprint=FP_R); dnp(); power(v33, (xp, round(yo - 7.62, 4)))
    # output side
    r102 = 318.77; out = (327.66, Y)
    ed.wire(Yo, (round(r102 - 3.81, 4), Y)); ed.clone(rh, 'R102', (r102, Y), rot=90, value='33', footprint=FP_R); dnp()
    ed.wire((round(r102 + 3.81, 4), Y), out); ed.label('ADCCLK', out, 0)
    # frame and notes
    ed.new.append('\t(rectangle\n\t\t(start %s %s)\n\t\t(end %s %s)\n\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n\t\t)\n\t\t(uuid "%s")\n\t)'
                  % (fmt(box[0]), fmt(box[1]), fmt(box[2]), fmt(box[3]), U()))
    notes = [(88.9, 'Second ADC clock path: every part in this box is DNP'),
             (137.16, 'Fit only if neither 4 ns clock phase from GPIO13 captures cleanly. The buffer adds about 2 ns'),
             (139.7, '(0.6 to 3.7 ns over the datasheet range), giving two more sample phases.'),
             (142.24, 'C62 stays open when the path is fitted; up to 10 pF adds about 0.3 to 0.7 ns.'),
             (144.78, 'R99 = 33 or 0 ohm removes 0.2 to 0.35 ns. Use 12 mA drive on GPIO19 and GPIO13.'),
             (147.32, 'CLK2_OE low = buffer on. Set GPIO13 to high impedance before driving CLK2_OE low.'),
             (149.86, 'Layout: place all seven parts at the MCU, R102 pad on the GPIO13 trace within 2 mm'),
             (152.4, 'of U2 pin 12, and R99, C62, R100 at U15 pin 2. To remove the path, leave R102 out.'),
             (154.94, 'CLK2 = GPIO19 (U2 pin 19). CLK2_OE = GPIO35 (U2 pin 44).'),
             (157.48, 'ADCCLK = GPIO13 clock net (U2 pin 12, on to R3 on the ADC sheet).')]
    for y, s in notes: ed.text(s, (246.38, y))
    for l in ed.apply(): print('[MCU.kicad_sch]', l)
    return mx
