"""P3d Viec 4 — self-checks on P3d/paper: the functions of code/p3b_checks.py (imported unchanged) with their folder re-bound to P3d and
the forbidden list extended for R2b ('same method', 'built the same way', 'held fixed').
Outputs P3d/check_text.csv, P3d/check_numbers.csv, P3d/verify_refs_P3b.csv (file name kept by the imported function).
Usage: python p3d_checks.py text|numbers|refs"""
import sys
from common import ROOT
import p3b_checks as c

P3D = ROOT / 'P3d'
c.P3B = P3D; c.PAP = P3D / 'paper'; c.ct.PAP = c.PAP; c.cn.PAP = c.PAP
c.FORBID = c.FORBID + [r'same method', r'built the same way', r'held fixed']

if __name__ == '__main__':
    {'text': c.text, 'numbers': c.numbers, 'refs': c.refs}[sys.argv[1]]()
