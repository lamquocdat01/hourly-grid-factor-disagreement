"""P3c — SI tables of the two post hoc sensitivity analyses (P3c Viec 1, 2). Reuses tex_table of code/p3b_figs.py (import; output folder
re-bound to P3c/paper/tables). Usage: python p3c_tables.py"""
import numpy as np, pandas as pd
from common import ROOT
import p3b_figs as pf

P3C = ROOT / 'P3c'; pf.TAB = P3C / 'paper' / 'tables'
R = lambda p: pd.read_csv(p, comment='#')


def main():
    s = R(P3C / 'sens_relaxed_summary.csv')
    rows = []
    for rule in ('original', 'relaxed'):
        g = lambda m: s[(s.rule == rule) & (s.metric == m)].iloc[0]
        o, n2, by = g('H1(b) orig'), g('H1(b) gen2'), g('BA-years')
        cs, ad, kg = g('CS_med orig 4h'), g('AD % E 4h'), g('AD kg/MWh shifted 4h')
        rows.append({'rule': {'original': 'pre-specified rules', 'relaxed': 'without low-mean and eGRID gate rules'}[rule],
                     'by': int(by.k), 'o': f'{int(o.k)}/{int(o.n)} ({o.lo:.2f}--{o.hi:.2f})', 'g': f'{int(n2.k)}/{int(n2.n)} ({n2.lo:.2f}--{n2.hi:.2f})',
                     'cs': f'{100 * cs.value:.0f} ({100 * cs.lo:.0f}--{100 * cs.hi:.0f})', 'ad': f'{100 * ad.value:.2f} ({100 * ad.lo:.2f}--{100 * ad.hi:.2f})',
                     'kg': f'{kg.value:.0f} ({kg.lo:.0f}--{kg.hi:.0f})'})
    pf.tex_table(pd.DataFrame(rows), ['rule', 'by', 'o', 'g', 'cs', 'ad', 'kg'],
                 ['Rules', 'Valid BA-years', 'H1(b), S1, S2, S3r', 'H1(b), S2, S3r', 'CS (\\%)', 'Absolute (\\% E)', 'kg/MWh shifted'], [None] * 7,
                 'si_relaxed.tex', 'Set (b) under the pre-specified exclusion rules and without the low-mean and eGRID gate rules (post hoc, added after review). '
                 'H1(b): BAs meeting the criterion / BAs with at least three valid years (Wilson 95\\% interval). CS and absolute disagreement: '
                 'median (interquartile range) over valid BA-years, 4 h blocks, S1, S2 and S3r.', 'tab:si-relaxed',
                 size='\scriptsize', align='p{2.6cm}p{1.2cm}p{2.2cm}p{2.2cm}p{1.6cm}p{1.8cm}p{1.6cm}')
    d = R(P3C / 'sens_relaxed.csv'); d = d[d.status != 'valid_P2']
    d4 = d[d.block_h == 4].copy()
    d4['status'] = d4.status.map({'added': 'added', 'still_excluded_few_options': 'fewer than 5 options', 'not_evaluable': 'not evaluable'})
    d4['freed_by'] = d4.freed_by.str.replace('low_mean', 'low mean').str.replace('gate_fail', 'eGRID gate').str.replace('+', ', ', regex=False)
    d4['zero'] = d4.zero_core_sources.replace({'none': '--'}).str.replace(',', ', ')
    for c in ['CS_med_orig', 'CS_med_gen2', 'AD_pctE_med']: d4[c] = 100 * d4[c]
    pf.tex_table(d4.sort_values(['status', 'ba', 'year']), ['ba', 'year', 'freed_by', 'status', 'CS_med_orig', 'CS_med_gen2', 'AD_pctE_med', 'E_core_med', 'zero'],
                 ['BA', 'Year', 'Rule waived', 'Status', 'CS (\\%)', 'CS without S1 (\\%)', 'Absolute (\\% E)', 'Mean E (kg/MWh)', 'Core source $\\equiv$ 0'],
                 [None, '{:d}', None, None, '{:.0f}', '{:.0f}', '{:.2f}', '{:.0f}', None], 'si_relaxed_bayears.tex',
                 'BA-years of set (b) excluded only by the low-mean or eGRID gate rule (post hoc). Status under the relaxed rules; other rules (missing hours, '
                 'fewer than five options, time zone, no data) still apply. 4 h blocks. A core source identically zero makes the claim spread a fixed '
                 'value: with one non-zero source out of three, CS equals 300\\%.', 'tab:si-relaxed-by', size='\\scriptsize', longtab=True,
                 align='lrp{1.6cm}p{1.5cm}p{0.9cm}p{1.3cm}p{1.4cm}p{1.5cm}p{1.3cm}')
    c = R(P3C / 'sens_civiltime.csv')
    c['zone'] = c.zone.str.replace('America/', '').str.replace('Etc/GMT+5', 'EST (fixed)', regex=False)
    c['label'] = c.label.map({'civil': 'civil', 'EIA': 'EIA-930'}); c['pass'] = c['pass'].map({True: 'yes', False: 'no'})
    c['convention'] = c.convention.map({'used': 'study', 'alternative': 'alternative'})
    for b in (2, 4, 6): c[f'CS_med_{b}h'] = 100 * c[f'CS_med_{b}h']
    pf.tex_table(c.sort_values(['ba', 'year', 'convention'], ascending=[True, True, False]),
                 ['ba', 'year', 'convention', 'label', 'zone', 'CS_med_2h', 'CS_med_4h', 'CS_med_6h', 'pass'],
                 ['BA', 'Year', 'Clock', 'Convention', 'Zone', 'CS 2 h (\\%)', 'CS 4 h (\\%)', 'CS 6 h (\\%)', 'Meets criterion'],
                 [None, '{:d}', None, None, None, '{:.0f}', '{:.0f}', '{:.0f}', None], 'si_civil.tex',
                 'Claim spread of valid BA-years under the study clock and under the alternative convention (post hoc, added after review). '
                 'Load profiles and hour blocks follow the stated clock; factors stay in UTC.', 'tab:si-civil', size='\\scriptsize', longtab=True,
                 align='lrlllrrrl')
    print('ok')


if __name__ == '__main__':
    main()
