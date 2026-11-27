#!/usr/bin/env python3
"""Placeholder 3D model for the TE 1478035 right-angle BNC jack (J3).

KiCad ships the footprint Connector_Coaxial:BNC_TEConnectivity_1478035_Horizontal
without a 3D model. This writes a simplified one: a block body, a barrel along
the mating axis, and the five pins. Outline dimensions follow the footprint's
fab layer (11 x 11 mm body, 9.6 mm barrel reaching 16.9 mm from the centre pin);
heights are nominal, not taken from the TE drawing.

usage: gen_bnc.py <3dmodels dir>
Model frame: KiCad convention (origin at pad 1, board surface z=0, model Y = -footprint Y).
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "..", "_backup_before_3dmodels_2026-11-23", "scripts"))
from gen_qfn_step import Step, box, circle, write, METAL  # noqa: E402

NAME = "BNC_TEConnectivity_1478035_Horizontal"
BODY_H = 13.0      # top of the body block above the board
AXIS_Z = 7.0       # barrel centre line above the board
BARREL_R = 4.8
BARREL_END = 16.9  # footprint fab outline
PIN_LEN = 3.2      # below the board
GOLD = (0.859, 0.738, 0.496)


class YStep(Step):
    """Step writer whose prisms are extruded along +Y instead of +Z.

    A prism drawn as polygon (u, v) from w0 to w1 lands at x=u, y=-w, z=v
    (a rotation about X, so solids stay valid).
    """
    along_y = False

    def _xf(self, p):
        return (p[0], -p[2], p[1]) if self.along_y else p

    def point(self, p):
        return super().point(self._xf(p))

    def direction(self, d):
        return super().direction(self._xf(d))


def solids(s):
    out = []
    # body block and pins: ordinary vertical prisms
    out.append((s.prism(box(0, 0, 11.0, 11.0), 0.0, BODY_H, "body"), METAL))
    for x in (-5.025, 5.025):
        for y in (-5.025, 5.025):
            out.append((s.prism(box(x, y, 1.2, 1.2), -PIN_LEN, 0.0, "mounting leg"), METAL))
    out.append((s.prism(box(0, 0, 0.8, 0.8), -PIN_LEN, 0.0, "centre pin"), GOLD))
    # barrel: 32-sided cylinder along +Y from the body face to the fab outline
    s.along_y = True
    out.append((s.prism(circle(0, AXIS_Z, BARREL_R), -BARREL_END, -5.5, "barrel"), METAL))
    # bayonet lugs, 180 degrees apart, near the mouth
    out.append((s.prism(box(0, AXIS_Z, 2 * BARREL_R + 2.0, 1.6), -(BARREL_END - 2.0), -(BARREL_END - 4.0), "bayonet lugs"), METAL))
    s.along_y = False
    return out


def main(outdir):
    import gen_qfn_step
    gen_qfn_step.Step = YStep          # write() instantiates Step()
    write(os.path.join(outdir, NAME + ".step"), NAME, solids)


if __name__ == "__main__":
    main(sys.argv[1])
