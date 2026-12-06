"""P3d — numbers of manuscript v4. Reuses code/p3c_numbers.py (and through it p3b_numbers.py, p3_numbers.py) unchanged by import;
their folders are re-bound to P3d, into which the P3c inputs are byte-copied first (sha256 checked). Nothing is written to P3b or P3c.
Adds the post hoc numbers of P3d Viec 2 (R2b) and writes K (closure) macros as decimals (R2b point 15).
Writes P3d/numbers.json, P3d/paper/numbers.tex, P3d/NUMBER_TRACE_O15.csv. Usage: python p3d_numbers.py"""
import shutil, hashlib
import numpy as np, pandas as pd
from common import ROOT
import p3_numbers as pn
import p3b_numbers as pb3
import p3c_numbers as pc3
from p3_numbers import add, M

P3C, P3D = ROOT / 'P3c', ROOT / 'P3d'
PH = 'post hoc'
COPY = pc3.COPY + ['sens_relaxed.csv', 'sens_relaxed_checks.csv', 'sens_relaxed_summary.csv', 'sens_civiltime.csv', 'sens_civiltime_summary.csv']
R = lambda p: pd.read_csv(p, comment='#')


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def pct(v, d=0): return f'{100 * v:.{d}f}%'


def retext(name, text, note):
    """Change only the printed form of an existing macro (value and source unchanged)."""
    M[name]['text'] = text; M[name]['filt'] = f"{M[name]['filt']}; {note}"


def main():
    for f in COPY:
        if not (P3D / f).exists(): shutil.copyfile(P3C / f, P3D / f)
        assert sha(P3C / f) == sha(P3D / f), f
    pc3.P3C = P3D; pc3.P3B = P3D                 # p3c_numbers copies from P3B into P3C: both point to P3d (files already there)
    _w = pb3.write; pb3.write = lambda: None     # write once, at the end
    pc3.main()
    pb3.write = _w
    # K as decimals (R2b 15)
    for k in ('closeThr', 'aOneMax', 'clMed'):
        retext(k, f"{M[k]['value']:.2f}", 'printed as decimal (P3d)')
    S = R(P3D / 'posthoc2_summary.csv'); src = 'P3d/posthoc2_summary.csv'
    it = lambda i, **kw: S[(S.item == i) & np.logical_and.reduce([S[c] == v for c, v in kw.items()] or [True])].iloc[0]
    # 2.1 equal source count
    x = it('2.1 median CS 4h, valid confirmation BA-years', core='gen3'); add('goCSgenThree', x.value, pct(x.value), src, 'value', 'gen3 core, 4 h, 158 BA-years', PH)
    x = it('2.1 BA-years with gen3 CS < orig CS (4h)'); add('goLowerThree', int(x.k), int(x.k), src, 'k', 'gen3 < orig, 4 h', PH)
    # 2.2 filters
    for f, nm in (('absmean', 'flAbs'), ('samesign', 'flSame'), ('meanabs', 'flPre')):
        for st in ('a', 'b'):
            x = it('2.2 H1 under option filter', core=f, set=st); tag = nm + st.upper()
            add(tag + 'k', int(x.k), int(x.k), src, 'k', f'{f}, set {st}', PH); add(tag + 'n', int(x.n), int(x.n), src, 'n', f'{f}, set {st}', PH)
            add(tag + 'ci', [x.lo, x.hi], f'{x.lo:.2f}--{x.hi:.2f}', src, 'lo, hi', f'{f}, set {st}, Wilson 95%', PH)
        x = it('2.2 median CS 4h, valid confirmation BA-years', core=f); add(nm + 'CS', x.value, pct(x.value), src, 'value', f'{f}, median 4 h', PH)
        x = it('2.2 BA-years (4h) with a profile without option', core=f); add(nm + 'Empty', int(x.k), int(x.k), src, 'k', f'{f}: BA-years with a profile without option', PH)
    ck = R(P3D / 'posthoc2_filters_checks.csv'); v = float(ck.max_abs_dev.max())
    add('flCheck', v, '0' if v == 0 else f'{v:.1e}', 'P3d/posthoc2_filters_checks.csv', 'max_abs_dev', 'pre-specified filter vs P2', PH)
    # 2.3 sign by BA
    x = it('2.3 median same-sign share in BAs with CS > 300%')
    add('sgHiN', int(x.n), int(x.n), src, 'n', 'BAs with median CS > 300%', PH)
    add('sgHiBAs', x.note.replace(', TIDC', ' and TIDC'), x.note.replace(', TIDC', ' and TIDC'), src, 'note', 'BAs with median CS > 300%', PH)
    add('sgHiLo', x.lo, pct(x.lo), src, 'lo', 'min of BA median same-sign share, CS > 300%', PH)
    add('sgHiHi', x.hi, pct(x.hi), src, 'hi', 'max of BA median same-sign share, CS > 300%', PH)
    x = it('2.3 lowest BA median same-sign share', set='discovery'); add('sgDiscMin', x.value, pct(x.value), src, 'value', 'lowest BA median, discovery', PH)
    sb = R(P3D / 'posthoc2_sign_by_ba.csv'); o = sb[(sb.set != 'discovery') & ~sb.CS_gt_300]
    add('sgOthMin', o.same_sign_med.min(), pct(o.same_sign_med.min()), 'P3d/posthoc2_sign_by_ba.csv', 'same_sign_med', 'min over other confirmation BAs', PH)
    # 2.4 S2 outside S1-S3r
    for st, nm in (('conf', 'so'), ('discovery', 'soD')):
        x = it('2.4 BA-years with S2 outside S1-S3r', set=st); add(nm + 'Y', int(x.k), int(x.k), src, 'k', f'{st}: BA-years S2 outside', PH)
        add(nm + 'Yn', int(x.n), int(x.n), src, 'n', f'{st}: BA-years', PH)
        x = it('2.4 BAs with S2 outside S1-S3r in most valid years', set=st); add(nm + 'B', int(x.k), int(x.k), src, 'k', f'{st}: BAs S2 outside in most years', PH)
        add(nm + 'Bn', int(x.n), int(x.n), src, 'n', f'{st}: BAs', PH)
    # 2.5 LGEE
    x = it('2.5 LGEE valid years (civil Eastern)'); add('lgValid', int(x.k), int(x.k), src, 'k', 'LGEE valid years', PH); add('lgYears', int(x.n), int(x.n), src, 'n', 'LGEE years', PH)
    x = it('2.5 LGEE passing valid years'); add('lgPass', int(x.k), int(x.k), src, 'k', 'LGEE passing years', PH)
    add('lgCS', x.value, pct(x.value), src, 'value', 'LGEE median CS 4 h', PH)
    lg = R(P3D / 'posthoc2_lgee.csv'); add('lgLmed', lg.L.median(), pct(lg.L.median()), 'P3d/posthoc2_lgee.csv', 'L', 'LGEE median L', PH)
    kb = int(M['HoneBk']['value']) + int(x.k >= 3); nb = int(M['HoneBn']['value']) + 1
    add('lgHoneBk', kb, kb, 'P2/h1_b.csv + P3d/posthoc2_lgee.csv', 'k', 'H1(b) count if LGEE were added', PH); add('lgHoneBn', nb, nb, 'P2/h1_b.csv + P3d/posthoc2_lgee.csv', 'n', 'H1(b) n if LGEE added', PH)
    # 2.6 relaxed classes
    for nz, nm in ((1, 'rcOne'), (2, 'rcTwo'), (0, 'rcNone')):
        x = it(f'2.6 added BA-years with {nz} zero core source(s)')
        add(nm + 'N', int(x.k), int(x.k), src, 'k', f'added BA-years with {nz} zero sources', PH); add(nm + 'BAn', int(x.n), int(x.n), src, 'n', 'BAs', PH)
        add(nm + 'BAs', x.note.replace(', ' + x.note.split(', ')[-1], ' and ' + x.note.split(', ')[-1]) if ',' in x.note else x.note, '', src, 'note', 'BAs', PH)
        M[nm + 'BAs']['text'] = M[nm + 'BAs']['value']
        if nz:
            add(nm + 'Lo', x.lo, pct(x.lo), src, 'lo', 'min CS', PH); add(nm + 'Hi', x.hi, pct(x.hi), src, 'hi', 'max CS', PH)
    x = it('2.6 added BA-years flagged few_options in P2 (all from S3o-mask error)'); add('rcFew', int(x.k), int(x.k), src, 'k', 'added BA-years flagged few options in P2', PH)
    add('csTwoIdentity', 2.0, '200%', 'definition of CS (SI B)', 'range/|mean|', 'two sources, one zero: |x| / (|x|/2)', PH)
    add('csOneZeroLo', 1.5, '150%', 'definition of CS (SI B)', 'range/|mean|', 'three same-sign sources, one zero: lower bound', PH)
    pb3.write()


if __name__ == '__main__':
    main()
