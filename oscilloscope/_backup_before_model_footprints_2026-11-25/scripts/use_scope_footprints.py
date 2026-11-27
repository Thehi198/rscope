#!/usr/bin/env python3
"""Give U2, U10, U12 and J3 project-library footprints that carry their 3D model.

KiCad's stock library has no model for these packages, so a board rebuilt from
the schematic loses them. This copies each stock footprint into scope.pretty
with the model pointed at ${KIPRJMOD}/3dmodels/, then points the schematic
symbols and the board footprints at the copies.

usage: use_scope_footprints.py <project_dir> <stock footprints dir>
Idempotent. Run with the KiCad project closed.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIX = os.path.join(HERE, "..", "..", "_backup_before_3dmodels_2026-11-23", "scripts", "fix_models.py")

# ref: (sheet file, stock library, footprint name)
PARTS = {
    "U2": ("MCU.kicad_sch", "Package_DFN_QFN", "QFN-80-1EP_10x10mm_P0.4mm_EP3.4x3.4mm"),
    "U10": ("power.kicad_sch", "Package_SON", "WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65_ThermalVias"),
    "U12": ("ADC_Driver.kicad_sch", "Package_DFN_QFN", "VQFN-16-1EP_3x3mm_P0.5mm_EP1.45x1.45mm"),
    "J3": ("Input.kicad_sch", "Connector_Coaxial", "BNC_TEConnectivity_1478035_Horizontal"),
}
LIB = "scope"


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


def library(proj, stock):
    for ref, (_, lib, name) in PARTS.items():
        src = os.path.join(stock, lib + ".pretty", name + ".kicad_mod")
        dst = os.path.join(proj, LIB + ".pretty", name + ".kicad_mod")
        if not os.path.exists(dst):
            write_atomic(dst, open(src).read())
            print(f"library: copied {lib}:{name}")
        subprocess.run([sys.executable, FIX, dst, dst, os.path.join(proj, "3dmodels")], check=True)


def schematic(proj):
    for ref, (sheet, lib, name) in PARTS.items():
        path = os.path.join(proj, sheet)
        s = open(path).read()
        new = f"{LIB}:{name}"
        n = 0
        pos = 0
        while True:
            a = s.find("\n\t(symbol\n", pos)
            if a < 0:
                break
            b = match_paren(s, a + 2)
            blk = s[a:b]
            pos = b
            if f'(property "Reference" "{ref}"' not in blk:
                continue
            m = re.search(r'\(property "Footprint" "((?:[^"\\]|\\.)*)"', blk)
            assert m and m.group(1) in (f"{lib}:{name}", new), (ref, m and m.group(1))
            if m.group(1) != new:
                blk2 = blk[:m.start(1)] + new + blk[m.end(1):]
                s = s[:a] + blk2 + s[b:]
                pos = a + len(blk2)
                n += 1
        if n:
            write_atomic(path, s)
        print(f"schematic: {ref} in {sheet}: {n} symbol unit(s) set to {new}")


def board(proj):
    path = os.path.join(proj, "oscilloscope.kicad_pcb")
    s = open(path).read()
    for ref, (_, lib, name) in PARTS.items():
        old, new = f'\n\t(footprint "{lib}:{name}"', f'\n\t(footprint "{LIB}:{name}"'
        pos = 0
        n = 0
        while True:
            a = s.find(old, pos)
            if a < 0:
                break
            b = match_paren(s, a + 2)
            if f'(property "Reference" "{ref}"' in s[a:b]:
                s = s[:a] + new + s[a + len(old):]
                n += 1
            pos = a + 1
        # same model path as the library copy; only these footprints are touched
        libfp = open(os.path.join(proj, LIB + ".pretty", name + ".kicad_mod")).read()
        model = re.search(r'\(model "([^"]+)"', libfp).group(1)
        a = 0
        m = 0
        while True:
            a = s.find(new, a)
            if a < 0:
                break
            b = match_paren(s, a + 2)
            blk = s[a:b]
            if f'(property "Reference" "{ref}"' in blk:
                blk2, k = re.subn(r'\(model "[^"]+"', lambda _: f'(model "{model}"', blk, count=1)
                assert k == 1, ref
                m += blk2 != blk
                s = s[:a] + blk2 + s[b:]
            a += 1
        print(f"board: {ref}: {n} footprint(s) renamed to {LIB}:{name}, {m} model path(s) set to {model}")
    write_atomic(path, s)


if __name__ == "__main__":
    proj, stock = sys.argv[1], sys.argv[2]
    library(proj, stock)
    schematic(proj)
    board(proj)
