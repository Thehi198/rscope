#!/usr/bin/env python3
"""Swap the S1/S2 tactile switch footprint for the smaller J-lead TL3301 land pattern.

Source footprint: the Eclectronics course library's TL3301NFxxxxJ (pads under the
body, 7.6 x 6.0 mm over pads) instead of the stock gull-wing
Button_Switch_SMD:SW_Push_1P1T_NO_E-Switch_TL3301NxxxxxG (11.2 mm over pads).
The Eclectronics footprint library is not registered for this project, so the
footprint is copied into scope.pretty.

usage: swap_buttons.py <project_dir> <TL3301NFxxxxJ.kicad_mod in KiCad 10 format> [model rotate "x y z"]
  (convert the legacy library file first with: kicad-cli fp upgrade --force -o out.pretty in.pretty)
Idempotent. Run with the KiCad project closed.
"""
import os
import re
import sys
import uuid

NAME = "TL3301NFxxxxJ"
LIB = "scope"
OLD = "Button_Switch_SMD:SW_Push_1P1T_NO_E-Switch_TL3301NxxxxxG"
REFS = ("S1", "S2")
SHEET = "MCU.kicad_sch"
MODEL = "${KIPRJMOD}/3dmodels/TL3301NFxxxxJ.stp"
DESCR = ("Tactile switch, 6x6 mm, J-lead terminals under the body, E-Switch TL3301NFxxxxJ "
         "(land pattern from the Eclectronics library; courtyard and fab outline added), "
         "https://www.e-switch.com/wp-content/uploads/2024/03/TL3301.pdf")
TAGS = "SPST button tactile J-lead"


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as fh:
        fh.write(text)
    os.replace(tmp, path)


def match_paren(s, i):
    d = 0
    j = i
    while True:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                if s[j] == '\\':
                    j += 1
                j += 1
        elif c == '(':
            d += 1
        elif c == ')':
            d -= 1
            if d == 0:
                return j + 1
        j += 1


def rect(x, y, width, layer):
    return (f'\t(fp_rect\n\t\t(start {-x:g} {-y:g})\n\t\t(end {x:g} {y:g})\n'
            f'\t\t(stroke\n\t\t\t(width {width:g})\n\t\t\t(type solid)\n\t\t)\n'
            f'\t\t(fill no)\n\t\t(layer "{layer}")\n\t\t(uuid "{uuid.uuid4()}")\n\t)\n')


def library_text(src, rotate):
    """Library footprint: source land pattern plus descr, courtyard, fab outline and project model path."""
    s = open(src).read()
    assert s.startswith(f'(footprint "{NAME}"'), "unexpected source footprint"
    assert s.count("\n\t(pad ") == 4
    s = s.replace('\t(layer "F.Cu")\n', f'\t(layer "F.Cu")\n\t(descr "{DESCR}")\n\t(tags "{TAGS}")\n', 1)
    s = s.replace('(property "Value" "TL3301NxxxxJ"', f'(property "Value" "{NAME}"', 1)
    # pads span 7.6 x 6.0, body is 6 x 6: courtyard = pads + 0.25
    extra = rect(4.05, 3.25, 0.05, "F.CrtYd") + rect(3.0, 3.0, 0.1, "F.Fab")
    i = s.index('\t(pad "')
    s = s[:i] + extra + s[i:]
    a = s.index('\t(model "')
    b = match_paren(s, a + 1)
    model = (f'\t(model "{MODEL}"\n\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n'
             f'\t\t(rotate\n\t\t\t(xyz {rotate})\n\t\t)\n\t)')
    return s[:a] + model + s[b:]


def library(proj, src, rotate):
    dst = os.path.join(proj, LIB + ".pretty", NAME + ".kicad_mod")
    if os.path.exists(dst):
        print("library: footprint already present")
        return
    write_atomic(dst, library_text(src, rotate))
    print(f"library: added {LIB}:{NAME}")


def schematic(proj):
    path = os.path.join(proj, SHEET)
    s = open(path).read()
    new = f"{LIB}:{NAME}"
    pos = 0
    done = []
    while True:
        a = s.find("\n\t(symbol\n", pos)
        if a < 0:
            break
        b = match_paren(s, a + 2)
        blk = s[a:b]
        pos = b
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        if ref not in REFS:
            continue
        m = re.search(r'\(property "Footprint" "((?:[^"\\]|\\.)*)"', blk)
        assert m.group(1) in (OLD, new), (ref, m.group(1))
        if m.group(1) != new:
            blk2 = blk[:m.start(1)] + new + blk[m.end(1):]
            s = s[:a] + blk2 + s[b:]
            pos = a + len(blk2)
            done.append(ref)
    assert set(done) in (set(REFS), set()), done
    if done:
        write_atomic(path, s)
    print(f"schematic: {sorted(done)} set to {new}")


def board_block(libtext, old):
    """New board footprint block built from the library footprint, keeping the old one's identity."""
    g = lambda pat: re.search(pat, old)
    fp_uuid = g(r'\n\t\t\(uuid "([^"]+)"\)').group(1)
    at = g(r'\n\t\t\(at ([^)]+)\)').group(1)
    assert len(at.split()) == 2, "rotated footprint not handled: " + at
    assert g(r'\n\t\t\(layer "([^"]+)"\)').group(1) == "F.Cu"
    ref = g(r'\(property "Reference" "([^"]+)"').group(1)
    val = g(r'\(property "Value" "([^"]*)"').group(1)
    a = old.index('\n\t\t(path "')
    b = old.index('\n\t\t(attr ')
    link = old[a + 1:b + 1]                       # path, sheetname, sheetfile, units
    nets = {}
    for m in re.finditer(r'\n\t\t\(pad "([^"]+)"', old):
        blk = old[m.start():match_paren(old, m.start() + 3)]
        nets[m.group(1)] = "".join(l + "\n" for l in blk.split("\n")
                                    if l.strip().startswith(("(net ", "(pinfunction ", "(pintype ")))
    assert set(nets) == {"1", "2"}, nets

    s = libtext
    s = re.sub(r'\t\(version \d+\)\n\t\(generator "[^"]*"\)\n\t\(generator_version "[^"]*"\)\n', '', s, count=1)
    s = s.replace(f'(footprint "{NAME}"', f'(footprint "{LIB}:{NAME}"', 1)
    s = s.replace('\t(layer "F.Cu")\n', f'\t(layer "F.Cu")\n\t(uuid "{fp_uuid}")\n\t(at {at})\n', 1)
    s = s.replace('(property "Reference" "REF**"', f'(property "Reference" "{ref}"', 1)
    s = s.replace(f'(property "Value" "{NAME}"', f'(property "Value" "{val}"', 1)
    s = re.sub(r'\(uuid "[0-9a-f-]{36}"\)',
               lambda m: m.group(0) if fp_uuid in m.group(0) else f'(uuid "{uuid.uuid4()}")', s)
    s = "".join("\t" + l + "\n" if l else "\n" for l in s.rstrip("\n").split("\n"))
    i = s.index('\t\t(attr ')
    s = s[:i] + link + s[i:]
    out = []
    pad = None
    for line in s.split("\n"):
        m = re.match(r'\t\t\(pad "([^"]+)"', line)
        if m:
            pad = m.group(1)
        if pad and line.startswith('\t\t\t(uuid '):
            out.append(nets[pad].rstrip("\n"))
            pad = None
        out.append(line)
    return "\n" + "\n".join(out).rstrip("\n")


def board(proj):
    path = os.path.join(proj, "oscilloscope.kicad_pcb")
    s = open(path).read()
    libtext = open(os.path.join(proj, LIB + ".pretty", NAME + ".kicad_mod")).read()
    head = f'\n\t(footprint "{OLD}"'
    pos = 0
    done = []
    while True:
        a = s.find(head, pos)
        if a < 0:
            break
        b = match_paren(s, a + 2)
        old = s[a:b]
        ref = re.search(r'\(property "Reference" "([^"]+)"', old).group(1)
        if ref in REFS:
            new = board_block(libtext, old)
            s = s[:a] + new + s[b:]
            pos = a + len(new)
            done.append(ref)
        else:
            pos = b
    assert set(done) in (set(REFS), set()), done
    if done:
        write_atomic(path, s)
    print(f"board: {sorted(done)} replaced with {LIB}:{NAME}")


if __name__ == "__main__":
    proj, src = sys.argv[1], sys.argv[2]
    rotate = sys.argv[3] if len(sys.argv) > 3 else "0 0 0"
    library(proj, src, rotate)
    schematic(proj)
    board(proj)
