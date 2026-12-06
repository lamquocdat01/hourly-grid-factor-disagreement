"""P3c Viec 4 — self-checks on P3c/paper: the functions of code/p3b_checks.py (imported unchanged) with their folder re-bound to P3c.
Outputs P3c/check_text.csv, P3c/check_numbers.csv, P3c/verify_refs_P3b.csv (file name kept by the imported function).
Usage: python p3c_checks.py text|numbers|refs"""
import sys
from common import ROOT
import p3b_checks as c

P3C = ROOT / 'P3c'
c.P3B = P3C; c.PAP = P3C / 'paper'; c.ct.PAP = c.PAP; c.cn.PAP = c.PAP

if __name__ == '__main__':
    {'text': c.text, 'numbers': c.numbers, 'refs': c.refs}[sys.argv[1]]()
