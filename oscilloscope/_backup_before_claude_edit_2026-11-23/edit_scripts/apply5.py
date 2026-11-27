"""Fifth batch: input capacitors. C46 (bypass across R69+R95) = 1 nF C0G 100 V, 1206. C28 (BNC to ground) = 10 pF C0G 100 V, generic symbol again."""
import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))
import ksch
from edit import Ed
from apply2 import set_prop

def main(d):
    os.chdir(d)
    ed = Ed('Input.kicad_sch')
    assert 'Device:C' in ed.sh.lib
    c46 = ed.sym('C46'); assert c46['lib_id'] == 'Device:C'
    set_prop(ed, 'C46', 'Value', '1n C0G 100V')
    set_prop(ed, 'C46', 'Footprint', 'Capacitor_SMD:C_1206_3216Metric')
    c28 = ed.sym('C28'); node = c28['node']; t = ed.node_text(node)
    assert ed.sh.lib[c28['lib_id']] == ed.sh.lib['Device:C'], 'pin geometry differs'
    sub = ksch.parse(t)
    for p in sorted(sub.kids('property'), key=lambda p: -p.s):          # drop the part-specific fields
        if p[1] in ('Manufacturer', 'MPN'):
            a = p.s
            while a > 0 and t[a-1] in ' \t': a -= 1
            if a > 0 and t[a-1] == '\n': a -= 1
            t = t[:a] + t[p.e:]
    t = t.replace('(lib_id "%s")' % c28['lib_id'], '(lib_id "Device:C")', 1)
    for name, val in (('Value', '10p C0G 100V'), ('Datasheet', ''), ('Description', 'Unpolarized capacitor')):
        t, k = re.subn(r'\(property "%s" "(?:[^"\\]|\\.)*"' % name, '(property "%s" "%s"' % (name, val), t, count=1); assert k == 1, name
    ed.edits.append((node.s, node.e, t)); ed.log.append("C28: symbol scope:CL31B104KCFNNNE -> Device:C, value '0.1u 100V' -> '10p C0G 100V', MPN fields removed")
    for l in ed.apply(): print('[Input.kicad_sch]', l)

if __name__ == '__main__': main(sys.argv[1])
