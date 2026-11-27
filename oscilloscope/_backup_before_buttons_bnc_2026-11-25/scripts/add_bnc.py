#!/usr/bin/env python3
"""Footprint for the Amphenol RF 031-5431-10RFX right-angle BNC jack, assigned to J3.

Source: Amphenol RF customer outline drawing 31-5431-10RFX rev E
(https://www.amphenolrf.com/en-us/part/031-5431-10rfx/1887/), "RECOMMEND P.C.B LAYOUT":
  - contact pin and grounding terminal: 2 holes dia 0.89, 2.54 apart, contact on the centre line
  - mounting hooks: 2 holes dia 2.0, 10.16 apart, 5.08 in front of the pins
  - housing 14.5 wide; panel face 5.08 + 7.37 = 12.45 in front of the pins;
    1/2-28 thread 8.9 long, bayonet barrel 12 long, overall 34.7 (so the housing
    ends 1.35 behind the pins); axis 8.6 above the board.
The drawing gives holes only. Pad sizes follow KiCad's stock footprint for the
sibling part (Connector_Coaxial:BNC_Amphenol_B6252HB-NPP3G-50_Horizontal), whose
hole pattern is identical; the drawing's tray marking gives B6252H5-NPP3G-50 as
this part's other name.

Footprint frame: origin at the contact pin (pad 1), mating direction towards -Y.

usage: add_bnc.py gen <out.kicad_mod>                 write the footprint only
       add_bnc.py apply <project_dir> <footprint.kicad_mod>   library + J3 in schematic + J3 on board
Idempotent. Run "apply" with the KiCad project closed.
"""
import os
import re
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swap_buttons import match_paren, write_atomic  # noqa: E402

NAME = "BNC_Amphenol_031-5431-10RFX_Horizontal"
LIB = "scope"
REF = "J3"
SHEET = "Input.kicad_sch"
MODEL = "${KIPRJMOD}/3dmodels/BNC_Amphenol_B6252HB-NPP3G-50_Horizontal.step"
DATASHEET = "https://www.amphenolrf.com/en-us/part/031-5431-10rfx/1887/"
DESCR = ("BNC jack, right angle, through hole, bulkhead rear mount, 50 ohm, 1 GHz, 500 V rms, "
         "Amphenol RF 031-5431-10RFX (B6252H5-NPP3G-50), " + DATASHEET)
TAGS = "BNC Amphenol RF coaxial right angle horizontal"

# drawing dimensions, mm
PIN_PITCH = 2.54
HOOK_X, HOOK_Y = 5.08, -5.08
BODY_HALF_W = 14.5 / 2
BODY_REAR = 34.7 - 12.0 - 8.9 - (5.08 + 7.37)     # 1.35 behind the pins
PANEL_Y = -(5.08 + 7.37)                           # -12.45
THREAD_Y = PANEL_Y - 8.9                           # -21.35
TIP_Y = THREAD_Y - 12.0                            # -33.35
THREAD_HALF = 12.7 / 2                             # 1/2-28 UNEF
BARREL_HALF = 9.7 / 2                              # BNC interface, not on the drawing


def u():
    return f'(uuid "{uuid.uuid4()}")'


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def line(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_line\n\t\t(start {f(x1)} {f(y1)})\n\t\t(end {f(x2)} {f(y2)})\n'
            f'\t\t(stroke\n\t\t\t(width {f(w)})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t\t{u()}\n\t)\n')


def rect(x1, y1, x2, y2, layer, w):
    return (f'\t(fp_rect\n\t\t(start {f(x1)} {f(y1)})\n\t\t(end {f(x2)} {f(y2)})\n'
            f'\t\t(stroke\n\t\t\t(width {f(w)})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill no)\n\t\t(layer "{layer}")\n\t\t{u()}\n\t)\n')


def text(kind, value, x, y, layer, size=1.0, thick=0.15, hide=False):
    head = f'\t(property "{kind}" "{value}"' if kind else f'\t(fp_text user "{value}"'
    return (f'{head}\n\t\t(at {f(x)} {f(y)} 0)\n\t\t(layer "{layer}")\n'
            + ('\t\t(hide yes)\n' if hide else '')
            + f'\t\t{u()}\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size {f(size)} {f(size)})\n'
            f'\t\t\t\t(thickness {f(thick)})\n\t\t\t)\n\t\t)\n\t)\n')


def pad(num, shape, x, y, w, h, drill):
    extra = '\t\t(roundrect_rratio 0.25)\n' if shape == "roundrect" else ''
    return (f'\t(pad "{num}" thru_hole {shape}\n\t\t(at {f(x)} {f(y)})\n\t\t(size {f(w)} {f(h)})\n'
            f'\t\t(drill {f(drill)})\n\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n'
            f'{extra}\t\t{u()}\n\t)\n')


def footprint():
    w = BODY_HALF_W
    s = (f'(footprint "{NAME}"\n\t(version 20260206)\n\t(generator "pcbnew")\n\t(generator_version "10.0")\n'
         f'\t(layer "F.Cu")\n\t(descr "{DESCR}")\n\t(tags "{TAGS}")\n')
    s += text("Reference", "REF**", 0, BODY_REAR + 2.0, "F.SilkS")
    s += text("Value", NAME, 0, BODY_REAR + 3.6, "F.Fab")
    s += text("Datasheet", DATASHEET, 0, 0, "F.Fab", 1.27, 0.15, hide=True)
    s += text("Description", "", 0, 0, "F.Fab", 1.27, 0.15, hide=True)
    s += '\t(attr through_hole)\n\t(duplicate_pad_numbers_are_jumpers no)\n'
    # silkscreen: housing outline, 0.11 outside the body, broken around the pin pads at the rear
    sw, sy = w + 0.11, BODY_REAR + 0.11
    s += line(-sw, sy, -sw, PANEL_Y, "F.SilkS", 0.12)
    s += line(sw, sy, sw, PANEL_Y, "F.SilkS", 0.12)
    s += line(-sw, sy, -PIN_PITCH - 0.8 - 0.45, sy, "F.SilkS", 0.12)
    s += line(0.8 + 0.45, sy, sw, sy, "F.SilkS", 0.12)
    # panel face: the board must not extend past this line (bulkhead mounting)
    s += line(-w - 2, PANEL_Y, w + 2, PANEL_Y, "Cmts.User", 0.1)
    s += f'\t(fp_text user "panel face"\n\t\t(at {f(w + 2.2)} {f(PANEL_Y - 0.9)} 0)\n\t\t(layer "Cmts.User")\n\t\t{u()}\n' \
         '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 0.8 0.8)\n\t\t\t\t(thickness 0.12)\n\t\t\t)\n\t\t\t(justify left)\n\t\t)\n\t)\n'
    # courtyard: whole part including the overhanging barrel
    s += rect(-w - 0.25, TIP_Y - 0.25, w + 0.25, BODY_REAR + 0.25, "F.CrtYd", 0.05)
    # fab: housing, thread, barrel
    s += rect(-w, PANEL_Y, w, BODY_REAR, "F.Fab", 0.1)
    s += rect(-THREAD_HALF, THREAD_Y, THREAD_HALF, PANEL_Y, "F.Fab", 0.1)
    s += rect(-BARREL_HALF, TIP_Y, BARREL_HALF, THREAD_Y, "F.Fab", 0.1)
    s += f'\t(fp_text user "${{REFERENCE}}"\n\t\t(at 0 {f(PANEL_Y / 2 - 2)} 0)\n\t\t(layer "F.Fab")\n\t\t{u()}\n' \
         '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n'
    # pads: 1 = centre contact, 2 = grounding terminal and both mounting hooks
    s += pad("1", "roundrect", 0, 0, 1.6, 2.5, 0.89)
    s += pad("2", "oval", -PIN_PITCH, 0, 1.6, 2.5, 0.89)
    s += pad("2", "oval", -HOOK_X, HOOK_Y, 3.5, 7.0, 2.0)
    s += pad("2", "oval", HOOK_X, HOOK_Y, 3.5, 7.0, 2.0)
    s += ('\t(embedded_fonts no)\n'
          f'\t(model "{MODEL}"\n\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n'
          '\t\t(rotate\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t)\n)\n')
    return s


def library(proj, src):
    dst = os.path.join(proj, LIB + ".pretty", NAME + ".kicad_mod")
    if os.path.exists(dst):
        print("library: footprint already present")
        return
    write_atomic(dst, open(src).read())
    print(f"library: added {LIB}:{NAME}")


def schematic(proj):
    path = os.path.join(proj, SHEET)
    s = open(path).read()
    new = f"{LIB}:{NAME}"
    pos = 0
    n = 0
    while True:
        a = s.find("\n\t(symbol\n", pos)
        if a < 0:
            break
        b = match_paren(s, a + 2)
        blk = s[a:b]
        pos = b
        if f'(property "Reference" "{REF}"' not in blk:
            continue
        blk2 = blk
        for prop, value in (("Footprint", new), ("Datasheet", DATASHEET)):
            m = re.search(r'\(property "%s" "((?:[^"\\]|\\.)*)"' % prop, blk2)
            blk2 = blk2[:m.start(1)] + value + blk2[m.end(1):]
        if blk2 != blk:
            s = s[:a] + blk2 + s[b:]
            pos = a + len(blk2)
            n += 1
    assert n in (0, 1), n
    if n:
        write_atomic(path, s)
    print(f"schematic: {REF}: {n} symbol set to {new}")


def norm(a):
    a = a % 360
    return a - 360 if a > 180 else a


def board_block(libtext, old):
    """Board footprint block from the library footprint, keeping the old one's identity, place and nets."""
    g = lambda pat: re.search(pat, old)
    fp_uuid = g(r'\n\t\t\(uuid "([^"]+)"\)').group(1)
    at = g(r'\n\t\t\(at ([^)]+)\)').group(1).split()
    rot = float(at[2]) if len(at) > 2 else 0.0
    assert g(r'\n\t\t\(layer "([^"]+)"\)').group(1) == "F.Cu"
    val = g(r'\(property "Value" "([^"]*)"').group(1)
    desc = g(r'\(property "Description" "((?:[^"\\]|\\.)*)"').group(1)
    a = old.find('\n\t\t(property ki_fp_filters')
    if a < 0:
        a = old.index('\n\t\t(path "')
    b = old.index('\n\t\t(attr ')
    link = old[a + 1:b + 1]                       # ki_fp_filters, path, sheetname, sheetfile, units
    nets = {}
    for m in re.finditer(r'\n\t\t\(pad "([^"]+)"', old):
        blk = old[m.start():match_paren(old, m.start() + 3)]
        nets[m.group(1)] = "".join(l + "\n" for l in blk.split("\n")
                                    if l.strip().startswith(("(net ", "(pinfunction ", "(pintype ")))
    assert set(nets) == {"1", "2"}, nets

    s = libtext
    s = re.sub(r'\t\(version \d+\)\n\t\(generator "[^"]*"\)\n\t\(generator_version "[^"]*"\)\n', '', s, count=1)
    s = s.replace(f'(footprint "{NAME}"', f'(footprint "{LIB}:{NAME}"', 1)
    s = s.replace('\t(layer "F.Cu")\n', f'\t(layer "F.Cu")\n\t(uuid "{fp_uuid}")\n\t(at {" ".join(at)})\n', 1)
    s = s.replace('(property "Reference" "REF**"', f'(property "Reference" "{REF}"', 1)
    s = s.replace(f'(property "Value" "{NAME}"', f'(property "Value" "{val}"', 1)
    s = s.replace('(property "Description" ""', f'(property "Description" "{desc}"', 1)
    s = re.sub(r'\(uuid "[0-9a-f-]{36}"\)',
               lambda m: m.group(0) if fp_uuid in m.group(0) else f'(uuid "{uuid.uuid4()}")', s)
    s = "".join("\t" + l + "\n" if l else "\n" for l in s.rstrip("\n").split("\n"))
    i = s.index('\t\t(attr ')
    s = s[:i] + link + s[i:]
    out = []
    pad_num = None
    for ln in s.split("\n"):
        # pads and texts inside a rotated footprint carry the footprint's angle
        m = re.match(r'(\t\t\t\(at )([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)$', ln)
        if m and rot:
            ln = f'{m.group(1)}{m.group(2)} {m.group(3)} {f(norm(float(m.group(4) or 0) + rot))})'
        m = re.match(r'\t\t\(pad "([^"]+)"', ln)
        if m:
            pad_num = m.group(1)
        if pad_num and ln.startswith('\t\t\t(uuid '):
            out.append(nets[pad_num].rstrip("\n"))
            pad_num = None
        out.append(ln)
    return "\n" + "\n".join(out).rstrip("\n")


def board(proj):
    path = os.path.join(proj, "oscilloscope.kicad_pcb")
    s = open(path).read()
    libtext = open(os.path.join(proj, LIB + ".pretty", NAME + ".kicad_mod")).read()
    n = 0
    for m in list(re.finditer(r'\n\t\(footprint "([^"]+)"', s)):
        a = m.start()
        b = match_paren(s, a + 2)
        old = s[a:b]
        if f'(property "Reference" "{REF}"' not in old:
            continue
        if m.group(1) == f"{LIB}:{NAME}":
            break
        s = s[:a] + board_block(libtext, old) + s[b:]
        n += 1
        break
    if n:
        write_atomic(path, s)
    print(f"board: {REF}: {n} footprint replaced with {LIB}:{NAME}")


if __name__ == "__main__":
    if sys.argv[1] == "gen":
        write_atomic(sys.argv[2], footprint())
        print("wrote", sys.argv[2])
    else:
        proj, src = sys.argv[2], sys.argv[3]
        library(proj, src)
        schematic(proj)
        board(proj)
