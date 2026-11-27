#!/usr/bin/env python3
"""Generate the footprint for Abracon AOTA-B201610S3R3-101-T (3.3 uH, 2.0 x 1.6 x 1.0 mm, polarity dot)
with the land pattern Raspberry Pi uses for L1 on the RP2350 minimal reference board (R4):
pads 0.7 x 1.7 mm centred at +/-0.7 mm, polarity dot at the pad-1 end.
Raspberry Pi's board connects pad 1 (dot end) to +1V1 and pad 2 to VREG_LX.
Usage: gen_l1.py <output .pretty directory>
"""
import sys, os, uuid
NAME = 'L_Abracon_AOTA-B201610S3R3-101-T'
PAD_W, PAD_H, PAD_X = 0.7, 1.7, 0.7        # Raspberry Pi reference footprint
BODY_X, BODY_Y = 1.0, 0.8                  # half body: 2.0 x 1.6 mm (Abracon datasheet rev A)
CRT_X, CRT_Y = 1.1, 0.9                    # Raspberry Pi reference courtyard (tight, so their placement can be copied)
DOT_SILK = (-1.4, 0.7, 0.15)               # x, y, radius: Raspberry Pi reference
DOT_FAB = (-0.7, 0.55, 0.1)
def u(): return str(uuid.uuid4())
def f(v): return ('%.4f' % v).rstrip('0').rstrip('.') or '0'
def prop(name, val, x, y, layer, hide=False, size=1.0, th=0.15):
    return f'''	(property "{name}" "{val}"
		(at {f(x)} {f(y)} 0)
		(layer "{layer}")
{"		(hide yes)" + chr(10) if hide else ""}		(uuid "{u()}")
		(effects
			(font
				(size {f(size)} {f(size)})
				(thickness {f(th)})
			)
		)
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
def pad(n, x):
    return f'''	(pad "{n}" smd rect
		(at {f(x)} 0)
		(size {f(PAD_W)} {f(PAD_H)})
		(layers "F.Cu" "F.Mask" "F.Paste")
		(uuid "{u()}")
	)
'''
out = f'''(footprint "{NAME}"
	(version 20260206)
	(generator "pcbnew")
	(generator_version "10.0")
	(layer "F.Cu")
	(descr "Abracon AOTA-B201610S3R3-101-T, 3.3 uH molded power inductor, 2.0x1.6x1.0 mm (0806), polarity dot. Land pattern as on the Raspberry Pi RP2350 minimal reference board: pad 1 (dot end) to +1V1, pad 2 to VREG_LX. https://abracon.com/datasheets/AOTA-B201610S3R3-101-T.pdf")
	(tags "inductor Abracon AOTA 2016 0806 RP2350 polarity")
'''
out += prop('Reference', 'REF**', 0, -1.75, 'F.SilkS')
out += prop('Value', NAME, 0, 1.85, 'F.Fab')
out += prop('Datasheet', 'https://abracon.com/datasheets/AOTA-B201610S3R3-101-T.pdf', 0, 0, 'F.Fab', hide=True)
out += prop('Description', '3.3 uH polarity-marked inductor for the RP2350 core regulator', 0, 0, 'F.Fab', hide=True)
out += '\t(attr smd)\n\t(duplicate_pad_numbers_are_jumpers no)\n'
out += dot(*DOT_SILK, 'F.SilkS')                                   # polarity dot, pad-1 end
out += rect(-CRT_X, -CRT_Y, CRT_X, CRT_Y, 'F.CrtYd', 0.05)
out += rect(-BODY_X, -BODY_Y, BODY_X, BODY_Y, 'F.Fab', 0.1)        # body
out += line(-0.4, -BODY_Y, -0.4, BODY_Y, 'F.Fab', 0.1)             # terminal edges (0.6 mm terminals)
out += line(0.4, -BODY_Y, 0.4, BODY_Y, 'F.Fab', 0.1)
out += dot(*DOT_FAB, 'F.Fab')
out += f'''	(fp_text user "${{REFERENCE}}"
		(at 0 0 0)
		(layer "F.Fab")
		(uuid "{u()}")
		(effects
			(font
				(size 0.4 0.4)
				(thickness 0.06)
			)
		)
	)
'''
out += pad(1, -PAD_X) + pad(2, PAD_X)
out += '\t(embedded_fonts no)\n)\n'
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
open(os.path.join(d, NAME + '.kicad_mod'), 'w').write(out)
print('wrote', os.path.join(d, NAME + '.kicad_mod'))
