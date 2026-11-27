"""Fourth batch: stock KiCad tact-switch footprint (E-Switch TL3301, gullwing) on S1 and S2. No library table change."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from edit import Ed
from apply2 import set_prop
FP = 'Button_Switch_SMD:SW_Push_1P1T_NO_E-Switch_TL3301NxxxxxG'
def main(d):
    os.chdir(d)
    ed = Ed('MCU.kicad_sch')
    for ref in ('S1', 'S2'): set_prop(ed, ref, 'Footprint', FP)
    for l in ed.apply(): print('[MCU.kicad_sch]', l)
if __name__ == '__main__': main(sys.argv[1])
