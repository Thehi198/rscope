#!/usr/bin/env python3
"""Footprint for IQD IQXO-791 (2.5 x 2.0 x 1.0 mm HCMOS oscillator), from the datasheet's "Solder Pad Layout":
pads 1.0 x 0.85 mm, 1.7 mm pitch in x, 1.35 mm pitch in y. Pad 1 enable, 2 GND, 3 output, 4 +Vs.
Top view, counter-clockwise from bottom-left: 1, 2, 3, 4 (the datasheet shows the underside view).
Usage: gen_x1.py <output .pretty directory>
"""
import sys, os, uuid
NAME = 'Oscillator_SMD_IQD_IQXO-791-4Pin_2.5x2.0mm'
PW, PH, PX, PY = 1.0, 0.85, 0.85, 0.675
BX, BY = 1.25, 1.0
def u(): return str(uuid.uuid4())
def f(v): return ('%.4f' % v).rstrip('0').rstrip('.') or '0'
def prop(name, val, x, y, layer, hide=False):
    return f'''	(property "{name}" "{val}"
		(at {f(x)} {f(y)} 0)
		(layer "{layer}")
{"		(hide yes)" + chr(10) if hide else ""}		(uuid "{u()}")
		(effects
			(font
				(size 1 1)
				(thickness 0.15)
			)
		)
	)
'''
def line(x0, y0, x1, y1, layer, w):
    return f'''	(fp_line
		(start {f(x0)} {f(y0)})
		(end {f(x1)} {f(y1)})
		(stroke
			(width {f(w)})
			(type solid)
		)
		(layer "{layer}")
		(uuid "{u()}")
	)
'''
def rect(x0, y0, x1, y1, layer, w):
    return f'''	(fp_rect
		(start {f(x0)} {f(y0)})
		(end {f(x1)} {f(y1)})
		(stroke
			(width {f(w)})
			(type solid)
		)
		(fill no)
		(layer "{layer}")
		(uuid "{u()}")
	)
'''
def dot(x, y, r, layer):
    return f'''	(fp_circle
		(center {f(x)} {f(y)})
		(end {f(x + r)} {f(y)})
		(stroke
			(width 0.01)
			(type solid)
		)
		(fill yes)
		(layer "{layer}")
		(uuid "{u()}")
	)
'''
def pad(n, x, y):
    return f'''	(pad "{n}" smd roundrect
		(at {f(x)} {f(y)})
		(size {f(PW)} {f(PH)})
		(layers "F.Cu" "F.Mask" "F.Paste")
		(roundrect_rratio 0.25)
		(uuid "{u()}")
	)
'''
out = f'''(footprint "{NAME}"
	(version 20260206)
	(generator "pcbnew")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "IQD IQXO-791 HCMOS clock oscillator, 2.5x2.0x1.0 mm, 4 pads. Pad 1 enable (open = enabled), 2 GND, 3 output, 4 +Vs. Land pattern from the IQD data sheet.")
	(tags "oscillator IQD IQXO-791 2520")
'''
out += prop('Reference', 'REF**', 0, -2.3, 'F.SilkS')
out += prop('Value', NAME, 0, 2.4, 'F.Fab')
out += prop('Datasheet', 'https://www.iqdfrequencyproducts.com/products/details/iqxo-791-12-12.pdf', 0, 0, 'F.Fab', hide=True)
out += prop('Description', '2.5 x 2.0 mm HCMOS oscillator', 0, 0, 'F.Fab', hide=True)
out += '\t(attr smd)\n\t(duplicate_pad_numbers_are_jumpers no)\n'
ys = PY + PH / 2 + 0.26                       # silk 0.2 mm clear of the mask openings
out += line(-1.35, -ys, 1.35, -ys, 'F.SilkS', 0.12) + line(-1.35, ys, 1.35, ys, 'F.SilkS', 0.12)
out += dot(-1.75, PY, 0.12, 'F.SilkS')        # pin 1 marker, left of pad 1
out += rect(-1.6, -1.35, 1.6, 1.35, 'F.CrtYd', 0.05)
ch = 0.5                                      # pin-1 chamfer on the fab outline (bottom-left in top view)
pts = [(-BX, -BY), (BX, -BY), (BX, BY), (-BX + ch, BY), (-BX, BY - ch), (-BX, -BY)]
for a, b in zip(pts, pts[1:]): out += line(a[0], a[1], b[0], b[1], 'F.Fab', 0.1)
out += f'''	(fp_text user "${{REFERENCE}}"
		(at 0 0 0)
		(layer "F.Fab")
		(uuid "{u()}")
		(effects
			(font
				(size 0.5 0.5)
				(thickness 0.08)
			)
		)
	)
'''
out += pad(1, -PX, PY) + pad(2, PX, PY) + pad(3, PX, -PY) + pad(4, -PX, -PY)
out += '\t(embedded_fonts no)\n)\n'
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
open(os.path.join(d, NAME + '.kicad_mod'), 'w').write(out); print('wrote', NAME)
