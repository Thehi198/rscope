#!/usr/bin/env python3
"""Add Samsung CL31B104KCFNNNE (0.1 uF 100 V X7R 1206) to scope.kicad_sym and assign it to C28.

usage: add_cl31.py <project_dir> [--lib-only]
Idempotent. Run with the KiCad project closed.
"""
import re
import sys
import os

NAME = "CL31B104KCFNNNE"
LIB = "scope"
REF = "C28"
SHEET = "Input.kicad_sch"
VALUE = "0.1u 100V"
FOOTPRINT = "Capacitor_SMD:C_1206_3216Metric"
DATASHEET = "https://product.samsungsem.com/mlcc/CL31B104KCFNNN.do"
DESCRIPTION = "0.1uF 10% 100V X7R MLCC, 1206 (3216 metric), 1.25mm thick, Samsung"
EXTRA = [("Manufacturer", "Samsung Electro-Mechanics"), ("MPN", NAME)]


def prop(name, value, at, hide, justify=None):
    out = [f'(property "{name}" "{value}"', f'\t(at {at})', '\t(show_name no)', '\t(do_not_autoplace no)']
    if hide:
        out.append('\t(hide yes)')
    out += ['\t(effects', '\t\t(font', '\t\t\t(size 1.27 1.27)', '\t\t)']
    if justify:
        out.append(f'\t\t(justify {justify})')
    out += ['\t)', ')']
    return out


def pin(num, at):
    return [f'(pin passive line', f'\t(at {at})', '\t(length 2.794)',
            '\t(name ""', '\t\t(effects', '\t\t\t(font', '\t\t\t\t(size 1.27 1.27)', '\t\t\t)', '\t\t)', '\t)',
            f'\t(number "{num}"', '\t\t(effects', '\t\t\t(font', '\t\t\t\t(size 1.27 1.27)', '\t\t\t)', '\t\t)', '\t)',
            ')']


def plate(y):
    return ['(polyline', '\t(pts', f'\t\t(xy -2.032 {y}) (xy 2.032 {y})', '\t)',
            '\t(stroke', '\t\t(width 0.508)', '\t\t(type default)', '\t)',
            '\t(fill', '\t\t(type none)', '\t)', ')']


def symbol(top_name, indent):
    """Same graphics and pins as Device:C, with the part's fields filled in."""
    body = [f'(symbol "{top_name}"',
            '\t(pin_numbers', '\t\t(hide yes)', '\t)',
            '\t(pin_names', '\t\t(offset 0.254)', '\t)',
            '\t(exclude_from_sim no)', '\t(in_bom yes)', '\t(on_board yes)', '\t(in_pos_files yes)',
            '\t(duplicate_pin_numbers_are_jumpers no)']
    props = (prop("Reference", "C", "0.635 2.54 0", False, "left")
             + prop("Value", VALUE, "0.635 -2.54 0", False, "left")
             + prop("Footprint", FOOTPRINT, "0.9652 -3.81 0", True)
             + prop("Datasheet", DATASHEET, "0 0 0", True)
             + prop("Description", DESCRIPTION, "0 0 0", True))
    for k, v in EXTRA:
        props += prop(k, v, "0 0 0", True)
    props += prop("ki_keywords", "cap capacitor MLCC X7R 100V 1206", "0 0 0", True)
    props += prop("ki_fp_filters", "C_1206_*", "0 0 0", True)
    body += ['\t' + l for l in props]
    body += [f'\t(symbol "{NAME}_0_1"'] + ['\t\t' + l for l in plate("0.762") + plate("-0.762")] + ['\t)']
    body += [f'\t(symbol "{NAME}_1_1"'] + ['\t\t' + l for l in pin("1", "0 3.81 270") + pin("2", "0 -3.81 90")] + ['\t)']
    body += ['\t(embedded_fonts no)', ')']
    return '\n'.join(indent + l for l in body) + '\n'


def match_paren(s, i):
    """Index just past the list that opens at s[i] == '('."""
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


def add_to_library(path):
    s = open(path).read()
    if f'\n\t(symbol "{NAME}"' in s:
        print("library: symbol already present")
        return
    end = s.rstrip().rfind(')')
    assert s[:end].endswith('\n'), "unexpected library tail"
    # keep library-level (embedded_fonts ...) last if present
    m = re.search(r'\n\t\(embedded_fonts [a-z]+\)\n\)\s*$', s)
    cut = m.start() + 1 if m else end
    s = s[:cut] + symbol(NAME, '\t') + s[cut:]
    open(path, 'w').write(s)
    print("library: added", NAME)


def set_prop(block, name, value):
    pat = re.compile(r'(\(property "%s" ")((?:[^"\\]|\\.)*)(")' % re.escape(name))
    assert pat.search(block), name
    return pat.sub(lambda m: m.group(1) + value + m.group(3), block, count=1)


def assign(path):
    s = open(path).read()
    lib_id = f"{LIB}:{NAME}"
    # 1. embedded copy in lib_symbols
    i = s.index('\t(lib_symbols')
    j = match_paren(s, i + 1)
    if f'\t\t(symbol "{lib_id}"' not in s[i:j]:
        close = s.rfind('\n\t)', i, j) + 1
        s = s[:close] + symbol(lib_id, '\t\t') + s[close:]
        print("schematic: embedded", lib_id)
    # 2. the placed instance
    k = s.index(f'(property "Reference" "{REF}"')
    a = s.rfind('\n\t(symbol\n', 0, k) + 1
    b = match_paren(s, a + 1)
    blk = s[a:b]
    assert blk.count('(property "Reference"') == 1
    old_id = re.search(r'\(lib_id "([^"]+)"\)', blk).group(1)
    assert old_id in ("Device:C", lib_id), old_id
    blk = blk.replace(f'(lib_id "{old_id}")', f'(lib_id "{lib_id}")', 1)
    for name, value in (("Value", VALUE), ("Footprint", FOOTPRINT), ("Datasheet", DATASHEET), ("Description", DESCRIPTION)):
        blk = set_prop(blk, name, value)
    at = re.search(r'\n\t\t\(at ([-\d.]+) ([-\d.]+)', blk)
    for name, value in EXTRA:
        if f'(property "{name}"' in blk:
            blk = set_prop(blk, name, value)
            continue
        new = '\n'.join('\t\t' + l for l in prop(name, value, f"{at.group(1)} {at.group(2)} 0", True)) + '\n'
        p = blk.index('\t\t(pin "1"')
        blk = blk[:p] + new + blk[p:]
    s = s[:a] + blk + s[b:]
    open(path, 'w').write(s)
    print(f"schematic: {REF} {old_id} -> {lib_id}, value {VALUE}, footprint {FOOTPRINT}")


if __name__ == "__main__":
    proj = sys.argv[1]
    add_to_library(os.path.join(proj, f"{LIB}.kicad_sym"))
    if "--lib-only" not in sys.argv:
        assign(os.path.join(proj, SHEET))
