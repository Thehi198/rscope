#!/usr/bin/env python3
"""Simple placeholder STEP for Abracon AOTA-B201610S3R3-101-T (2.0 x 1.6 x 1.0 mm molded inductor)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_qfn_step import write, box, circle, BODY, METAL, MARK

def aota(s):
    out = [(s.prism(box(0, 0, 2.0, 1.6), 0.02, 1.0, "body"), (0.25, 0.25, 0.26))]
    for sx in (-1, 1):  # end terminals, 0.5 mm long, wrapping slightly proud of the body
        out.append((s.prism(box(sx * 0.755, 0, 0.51, 1.62), 0.0, 0.3, "terminal"), METAL))
    out.append((s.prism(circle(-0.6, 0.45, 0.15), 0.99, 1.01, "pin 1 dot"), (0.85, 0.85, 0.85)))
    return out

write(f"{sys.argv[1]}/L_Abracon_AOTA-B201610S3R3-101-T.step", "L_Abracon_AOTA-B201610S3R3-101-T", aota)
