"""Second batch: footprints for L1, L2, L3, D1, D2, R40 and removal of the duplicate hidden pin 5 on the OPA699 symbol."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import ksch
from edit import Ed

def set_prop(ed, ref, name, val):
    s = ed.sym(ref)
    for p in s['node'].kids('property'):
        if p[1] == name:
            t = ed.node_text(p)
            t2 = re.sub(r'\(property "%s" "(?:[^"\\]|\\.)*"' % name, '(property "%s" "%s"' % (name, val), t, count=1)
            ed.edits.append((p.s, p.e, t2)); ed.log.append(f"{ref}: {name} '{s['props'].get(name)}' -> '{val}'"); return
    raise SystemExit(f'{ref} has no property {name}')

def drop_hidden_nc_pin5(text, sym_name):
    """remove the hidden no_connect pin numbered 5 from symbol sym_name; return (new_text, removed_count)"""
    root = ksch.parse(text); spans = []
    def walk(n, inside):
        for k in n:
            if isinstance(k, list):
                here = inside or (k.tag == 'symbol' and isinstance(k[1], str) and k[1].split(':')[-1] == sym_name)
                if inside and k.tag == 'pin' and k[1] == 'no_connect' and k.kid('number')[1] == '5' and k.kid('name')[1] == 'NC':
                    spans.append((k.s, k.e))
                else:
                    walk(k, here)
    walk(root, False)
    for s, e in sorted(spans, reverse=True):
        a = s
        while a > 0 and text[a-1] in ' \t': a -= 1
        if a > 0 and text[a-1] == '\n': a -= 1
        text = text[:a] + text[e:]
    return text, len(spans)

def main(d):
    os.chdir(d)
    fp = {'MCU.kicad_sch': {'L1': 'scope:L_Abracon_AOTA-B201610S3R3-101-T', 'D2': 'LED_SMD:LED_0805_2012Metric', 'X1': 'scope:Oscillator_SMD_IQD_IQXO-791-4Pin_2.5x2.0mm'},
          'power.kicad_sch': {'D1': 'LED_SMD:LED_0805_2012Metric'},
          'AA_Filter.kicad_sch': {'L2': 'Inductor_SMD:L_0603_1608Metric', 'L3': 'Inductor_SMD:L_0603_1608Metric'},
          'Input.kicad_sch': {'R40': 'Resistor_SMD:R_1206_3216Metric'}}
    for fn, m in fp.items():
        ed = Ed(fn)
        for ref, val in m.items(): set_prop(ed, ref, 'Footprint', val)
        for l in ed.apply(): print(f'[{fn}]', l)
    # OPA699 symbol: embedded copy in the PGA sheet, the U1 instance pin list, and the project library
    ed = Ed('PGA.kicad_sch'); u1 = ed.sym('U1')
    pins5 = [p for p in u1['node'].kids('pin') if p[1] == '5']
    assert len(pins5) == 2, len(pins5)
    ed.delete(pins5[1], 'second (pin "5") entry of the U1 instance')
    for l in ed.apply(): print('[PGA.kicad_sch]', l)
    for fn in ('PGA.kicad_sch', 'scope.kicad_sym'):
        t = open(fn).read(); t2, k = drop_hidden_nc_pin5(t, 'OPA699xD')
        assert k == 1, (fn, k)
        ksch.parse(t2); open(fn, 'w').write(t2); print(f'[{fn}] removed hidden NC pin 5 from OPA699xD')

if __name__ == '__main__': main(sys.argv[1])
