"""P3c — numbers of manuscript v3. Reuses code/p3b_numbers.py and code/p3_numbers.py unchanged (import); their output/input folder is re-bound
to P3c, into which the P3b input CSVs are byte-copied first (sha256 checked), so nothing is written to P3b. Adds the post hoc numbers of
P3c Viec 1 (relaxed exclusion rules) and Viec 2 (clock convention).
Writes P3c/numbers.json, P3c/paper/numbers.tex, P3c/NUMBER_TRACE_O15.csv. Usage: python p3c_numbers.py"""
import shutil, hashlib
import numpy as np, pandas as pd
from common import ROOT
import p3_numbers as pn
import p3b_numbers as pb3
from p3_numbers import add, f2, R, M

P3B, P3C = ROOT / 'P3b', ROOT / 'P3c'
PH = 'post hoc'
COPY = ['abs_disagreement.csv', 'abs_disagreement_checks.csv', 'abs_disagreement_summary.csv', 'tz_check.csv', 'posthoc_ba_list.csv',
        'posthoc_checks.csv', 'posthoc_core_bayear.csv', 'posthoc_gas_share_by_ba.csv', 'posthoc_gen_only.csv', 'posthoc_h2_bootstrap.csv',
        'posthoc_m1_multiyear.csv', 'posthoc_sign.csv', 'posthoc_signed_decomp.csv', 'posthoc_threshold_curve.csv']


def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def pct(v, d=0): return f'{100 * v:.{d}f}%'


def main():
    for f in COPY:
        if not (P3C / f).exists(): shutil.copyfile(P3B / f, P3C / f)
        assert sha(P3B / f) == sha(P3C / f), f
    pb3.P3B = P3C; pn.P3 = P3C
    pb3.main()                                   # writes P3c/numbers.json, P3c/paper/numbers.tex (overwritten below)
    # ---- Viec 1: relaxed exclusion rules ----
    s = R(P3C / 'sens_relaxed_summary.csv'); src = 'P3c/sens_relaxed_summary.csv'
    g = lambda m, r='relaxed': s[(s.metric == m) & (s.rule == r)].iloc[0]
    for k, rule, nm in [('orig', 'relaxed', 'rlxO'), ('gen2', 'relaxed', 'rlxG'), ('orig', 'original', 'rlxOzero'), ('gen2', 'original', 'rlxGzero')]:
        x = g(f'H1(b) {k}', rule)
        add(nm + 'k', int(x.k), int(x.k), src, 'k', f'{rule}, H1(b) {k}', PH); add(nm + 'n', int(x.n), int(x.n), src, 'n', f'{rule}, H1(b) {k}', PH)
        add(nm + 'share', x.value, f2(x.value), src, 'value', f'{rule}, H1(b) {k}', PH)
        add(nm + 'ci', [x.lo, x.hi], f'{x.lo:.2f}--{x.hi:.2f}', src, 'lo, hi', f'{rule}, H1(b) {k}, Wilson 95%', PH)
    for k, nm in [('orig', 'rlxNZO'), ('gen2', 'rlxNZG')]:
        x = g(f'H1(b) {k}', 'relaxed_nonzero')
        add(nm + 'k', int(x.k), int(x.k), src, 'k', f'relaxed, no identically-zero core source, H1(b) {k}', PH)
        add(nm + 'n', int(x.n), int(x.n), src, 'n', f'relaxed, no identically-zero core source, H1(b) {k}', PH)
        add(nm + 'ci', [x.lo, x.hi], f'{x.lo:.2f}--{x.hi:.2f}', src, 'lo, hi', f'relaxed_nonzero, H1(b) {k}, Wilson 95%', PH)
    x = g('BA-years', 'relaxed_nonzero'); add('rlxNZY', int(x.k), int(x.k), src, 'k', 'relaxed_nonzero: valid BA-years', PH)
    x = g('AD % E 4h', 'relaxed_nonzero'); add('rlxNZAD', x.value, pct(x.value, 1), src, 'value', 'relaxed_nonzero: median AD % E 4h', PH)
    for rule, nm in [('original', 'rlxYzero'), ('relaxed', 'rlxY')]:
        x = g('BA-years', rule); add(nm, int(x.k), int(x.k), src, 'k', f'{rule}: valid BA-years in set (b)', PH)
    add('rlxAdd', int(g('BA-years').k - g('BA-years', 'original').k), int(g('BA-years').k - g('BA-years', 'original').k), src, 'k', 'relaxed - original BA-years', PH)
    for c, nm in [('AD % E 4h', 'rlxAD'), ('CS_med orig 4h', 'rlxCS')]:
        for rule, suf in [('relaxed', ''), ('original', 'zero')]:
            x = g(c, rule); add(nm + suf, x.value, pct(x.value, 1 if 'AD' in c else 0), src, 'value', f'{rule}: median {c}', PH)
    x = g('AD kg/MWh shifted 4h'); add('rlxKg', x.value, f'{x.value:.0f}', src, 'value', 'relaxed: median AD kg/MWh shifted 4h', PH)
    d = R(P3C / 'sens_relaxed.csv'); src2 = 'P3c/sens_relaxed.csv'
    a4 = d[(d.status == 'added') & (d.block_h == 4)]
    add('rlxAddBA', a4.ba.nunique(), a4.ba.nunique(), src2, 'ba', 'status == added, distinct BAs', PH)
    for why, nm in [('low_mean', 'rlxFreedLow'), ('gate_fail', 'rlxFreedGate')]:
        v = int(a4.freed_by.str.contains(why).sum()); add(nm, v, v, src2, 'freed_by', f'added BA-years freed (also) by {why}', PH)
    lowm = a4[a4.low_mean_BA]; zero = a4[a4.zero_core_sources != 'none']
    add('rlxLowN', len(lowm), len(lowm), src2, 'low_mean_BA', 'added BA-years in low-mean BAs', PH)
    add('rlxLowBAs', ', '.join(sorted(lowm.ba.unique())), ', '.join(sorted(lowm.ba.unique())), src2, 'ba', 'added low-mean BAs', PH)
    add('rlxZeroN', len(zero), len(zero), src2, 'zero_core_sources', 'added BA-years with a core source identically 0', PH)
    if len(lowm):
        add('rlxLowCS', lowm.CS_med_orig.median(), pct(lowm.CS_med_orig.median()), src2, 'CS_med_orig', 'median, added low-mean BA-years, 4 h', PH)
        add('rlxLowAD', lowm.AD_pctE_med.median(), pct(lowm.AD_pctE_med.median(), 1), src2, 'AD_pctE_med', 'median, added low-mean BA-years, 4 h', PH)
    oth = a4[~a4.low_mean_BA]
    add('rlxOthN', len(oth), len(oth), src2, 'low_mean_BA', 'added BA-years in other BAs', PH)
    if len(oth): add('rlxOthCS', oth.CS_med_orig.median(), pct(oth.CS_med_orig.median()), src2, 'CS_med_orig', 'median, added other BA-years, 4 h', PH)
    ne = d[d.status.isin(['not_evaluable', 'still_excluded_few_options'])].drop_duplicates(['ba', 'year'])
    add('rlxStillOut', len(ne), len(ne), src2, 'status', 'candidates still out (not evaluable or < 5 options)', PH)
    add('rlxStillBAs', ', '.join(sorted(ne.ba.unique())), ', '.join(sorted(ne.ba.unique())), src2, 'ba', 'candidates still out', PH)
    add('csIdentity', 3.0, '300%', 'definition of CS (SI B)', 'range/|mean|', 'one non-zero source x of three: |x| / (|x|/3)', PH)
    ck = R(P3C / 'sens_relaxed_checks.csv'); add('rlxCheck', float(ck.max_abs_dev.max()), '0' if ck.max_abs_dev.max() == 0 else f'{ck.max_abs_dev.max():.1e}',
                                                   'P3c/sens_relaxed_checks.csv', 'max_abs_dev', 'original rule vs P2', PH)
    # ---- Viec 2: clock convention ----
    c = R(P3C / 'sens_civiltime_summary.csv'); src3 = 'P3c/sens_civiltime_summary.csv'; cv = R(P3C / 'sens_civiltime.csv')
    add('civN', int((cv.convention == 'used').sum()), int((cv.convention == 'used').sum()), 'P3c/sens_civiltime.csv', 'rows', 'BA-years compared', PH)
    x = c[c.item == 'BA-years whose pass status changes'].iloc[0]; add('civChanged', int(x.value), int(x.value), src3, 'value', x.item, PH)
    for it, nm in [('H1(a) under civil time for every BA', 'civHoneA'), ('H1(b) under civil time for every BA', 'civHoneB'),
                   ('H1(a) under EIA-930 convention for every BA', 'eiaHoneA'), ('H1(b) under EIA-930 convention for every BA', 'eiaHoneB')]:
        x = c[c.item == it].iloc[0]; add(nm, int(x.value), int(x.value), src3, 'value', it, PH)
    x = c[c.item.str.startswith('check')].iloc[0]
    add('civCheck', float(x.value), '0' if x.value == 0 else f'{x.value:.1e}', src3, 'value', 'used convention vs P2', PH)
    for ba in ['MISO', 'WACM']:
        for conv, suf in [('used', 'U'), ('alternative', 'A')]:
            v = cv[(cv.ba == ba) & (cv.convention == conv)].CS_med_4h.median(); add(f'civ{ba}{suf}', v, pct(v), 'P3c/sens_civiltime.csv', 'CS_med_4h', f'{ba} {conv}, median', PH)
    pb3.write()
    print(len(M), 'macros')


if __name__ == '__main__':
    main()
