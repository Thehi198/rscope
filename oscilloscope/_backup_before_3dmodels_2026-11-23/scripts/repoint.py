#!/usr/bin/env python3
"""Repoint every footprint 3D model in a .kicad_pcb at ${KIPRJMOD}/3dmodels/."""
import re, sys, os
src, dst, moddir = sys.argv[1], sys.argv[2], sys.argv[3]
SUBST = {  # footprint model KiCad never published -> same-outline library model
    'VQFN-16-1EP_3x3mm_P0.5mm_EP1.45x1.45mm.step': 'QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step',
    'VQFN-32-1EP_4x4mm_P0.4mm_EP2.8x2.8mm.step': 'QFN-32-1EP_4x4mm_P0.4mm_EP2.9x2.9mm.step',
}
s = open(src).read()
n = {}
def fix(m):
    base = os.path.basename(m.group(1))
    base = SUBST.get(base, base)
    if not os.path.isfile(os.path.join(moddir, base)):
        print('MISSING (left unchanged):', m.group(1))
        return m.group(0)
    new = '${KIPRJMOD}/3dmodels/' + base
    n[(m.group(1), new)] = n.get((m.group(1), new), 0) + 1
    return '(model "%s"' % new
out = re.sub(r'\(model "([^"]+)"', fix, s)
for (a, b), c in sorted(n.items()): print(c, a, '->', b)
assert out.count('(') == s.count('(') and out.count('\n') == s.count('\n')
open(dst, 'w').write(out)
