#!/usr/bin/env python3
"""Board/footprint 3D model fix-up for the oscilloscope project (run with KiCad editors closed).

usage: fix_models.py <in.kicad_pcb|.kicad_mod> <out> <3dmodels dir>
 - repoints every model at ${KIPRJMOD}/3dmodels/<file> when that file exists
 - gives the USB4105 model the rotation/offset it needs (vendor STEP is Y-up, origin 1.25 mm off)
 - adds a model to project footprints that have none (L1 inductor, X1 oscillator)
Idempotent.
"""
import re, sys, os
src, dst, moddir = sys.argv[1:4]
SUBST = {
    'VQFN-16-1EP_3x3mm_P0.5mm_EP1.45x1.45mm.step': 'QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step',
    'VQFN-32-1EP_4x4mm_P0.4mm_EP2.8x2.8mm.step': 'QFN-32-1EP_4x4mm_P0.4mm_EP2.9x2.9mm.step',
}
PLACEMENT = {  # model file -> (offset, rotate)
    'USB4105-GF-A.step': ((0, 1.25, 0), (-90, 0, 0)),
}
ADD = {  # footprint name -> model file, for footprints that carry no model
    'L_Abracon_AOTA-B201610S3R3-101-T': 'L_Abracon_AOTA-B201610S3R3-101-T.step',
    'Oscillator_SMD_IQD_IQXO-791-4Pin_2.5x2.0mm': 'Crystal_SMD_2520-4Pin_2.5x2.0mm.step',
}

def match_paren(s, i):
    d = 0; j = i
    while True:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                if s[j] == '\\': j += 1
                j += 1
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: return j + 1
        j += 1

def model_block(path, ind, offset=(0, 0, 0), rotate=(0, 0, 0)):
    g = lambda t: ' '.join(f'{v:g}' for v in t)
    return (f'{ind}(model "{path}"\n{ind}\t(offset\n{ind}\t\t(xyz {g(offset)})\n{ind}\t)\n'
            f'{ind}\t(scale\n{ind}\t\t(xyz 1 1 1)\n{ind}\t)\n{ind}\t(rotate\n{ind}\t\t(xyz {g(rotate)})\n{ind}\t)\n{ind})\n')

s = open(src).read()
log = {}
def note(k): log[k] = log.get(k, 0) + 1

# 1. repoint
def fix(m):
    base = os.path.basename(m.group(1)); base = SUBST.get(base, base)
    if not os.path.isfile(os.path.join(moddir, base)):
        note('MISSING (left unchanged): ' + m.group(1)); return m.group(0)
    new = '${KIPRJMOD}/3dmodels/' + base
    if new != m.group(1): note(f'repoint {m.group(1)} -> {new}')
    return '(model "%s"' % new
s = re.sub(r'\(model "([^"]+)"', fix, s)

# 2. placement overrides: rewrite the whole model block
pos = 0
while True:
    i = s.find('(model "', pos)
    if i < 0: break
    j = match_paren(s, i)
    path = re.match(r'\(model "([^"]+)"', s[i:j]).group(1)
    base = os.path.basename(path)
    if base in PLACEMENT:
        ls = s.rfind('\n', 0, i) + 1
        ind = s[ls:i]
        new = model_block(path, ind, *PLACEMENT[base]).rstrip('\n')[len(ind):]
        if new != s[i:j]: note('placement set for ' + base)
        s = s[:i] + new + s[j:]; j = i + len(new)
    pos = j

# 3. add models to footprints without one
is_board = src.endswith('.kicad_pcb')
starts = [m.start() + 2 for m in re.finditer(r'\n\t\(footprint "', s)] if is_board else [s.index('(footprint "')]
for a in reversed(starts):
    b = match_paren(s, a)
    blk = s[a:b]
    name = re.match(r'\(footprint "([^"]+)"', blk).group(1).split(':')[-1]
    if name in ADD and '(model "' not in blk:
        assert os.path.isfile(os.path.join(moddir, ADD[name])), ADD[name]
        ind = '\t\t' if is_board else '\t'
        close = blk.rfind('\n') + 1          # start of the footprint's closing line
        blk = blk[:close] + model_block('${KIPRJMOD}/3dmodels/' + ADD[name], ind) + blk[close:]
        s = s[:a] + blk + s[b:]
        note('model added to ' + name)

for k, v in sorted(log.items()): print(v, k)
assert s.count('(') == s.count(')')
tmp = dst + '.tmp_fix'
open(tmp, 'w').write(s); os.replace(tmp, dst)
