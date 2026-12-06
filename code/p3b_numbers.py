"""P3b — every number of the revised manuscript and SI. Reuses code/p3_numbers.py unchanged (import; its P3 path is re-bound to P3b, into
which the three P3 Viec 2 result files were copied unchanged), then adds the post hoc numbers of P3b Viec 1-2 and the macros of the revision.
Writes P3b/numbers.json, P3b/paper/numbers.tex, P3b/NUMBER_TRACE_O15.csv. Usage: python p3b_numbers.py"""
import json, math
import numpy as np, pandas as pd
import p3_numbers as pn
from p3_numbers import add, pc, f2, ci, neg, R, M, CONF, EXPL, DESC, DES
from p2_analysis import wilson
from common import ROOT

P2, P3B = ROOT / 'P2', ROOT / 'P3b'
PH = 'post hoc'
pn.P3 = P3B                       # inputs abs_disagreement*.csv are byte copies of P3 files; outputs go to P3b


def wci(k, n):
    a, b = wilson(k, n); return [a, b], f'{a:.2f}--{b:.2f}'


def main():
    pn.main()                     # builds M and writes once to P3b (overwritten below)
    # ---- revisions of existing texts (values unchanged) ----
    M['adCheck']['text'] = '0' if M['adCheck']['value'] == 0 else M['adCheck']['text']
    hs = R(P2 / 'hypotheses_summary.csv'); src = 'P2/hypotheses_summary.csv'
    add('HoneBshareP', M['HoneBshare']['value'], f2(M['HoneBshare']['value']), src, 'value', 'H1(b) share as proportion', CONF)
    add('HtwoShareP', M['HtwoShare']['value'], f2(M['HtwoShare']['value']), src, 'value', 'H2 share', CONF)
    add('HthreeIIshareP', M['HthreeIIshare']['value'], f2(M['HthreeIIshare']['value']), src, 'value', 'H3(ii) share', CONF)
    for nm, k, n in [('HthreeIci', M['HthreeIk']['value'], M['HthreeIn']['value']), ('HthreeIIci', M['HthreeIIk']['value'], M['HthreeIIn']['value'])]:
        v, t = wci(int(k), int(n)); add(nm, v, t, src + ' (k/n)', 'Wilson 95% computed from k, n', nm, CONF)
    for nm, t in [('thrHoneAplain', 'at least 5 of the 10 discovery BAs meet the CS criterion in 2023 (BA-year: CS\\textsubscript{med} at least 25\\% for at least 2 of 3 block sizes; excluded BA-years count as not meeting it)'),
                  ('thrHoneBplain', 'at least 40\\% of unseen BAs meet it (BA: at least 3 qualifying years; denominator: BAs with at least 3 valid years)'),
                  ('thrHtwoPlain', 'R within 0.8--1.25 (4 h blocks) in at least 80\\% of valid BA-years with $L <$ 50\\%'),
                  ('thrHthreeIplain', 'ES at least 0.8 in at least 80\\% of BAs (median over valid years)'),
                  ('thrHthreeIIplain', 'ES\\textsubscript{T} below 0.5 in at least 80\\% of thermal BAs (median eGRID thermal share at least 60\\%)')]:
        M[nm] = dict(value=t, text=t, src='P2/PREREG_P2_O15.md §3', col='threshold restated in words', filt='', label=DES)
    tm = R(P2 / 'secondary_timing.csv')
    add('BDhigh', int((tm.BD_best_med >= 1).sum()), int((tm.BD_best_med >= 1).sum()), 'P2/secondary_timing.csv', 'BD_best_med', '>= 1', DESC)
    s7 = R(P2 / 'secondary_s7.csv'); s7c = s7[(s7.status == 'ok') & (s7.set != 'discovery')]
    add('sevCSaP', s7c.CS_med_4h_core.median(), pc(s7c.CS_med_4h_core.median()), 'P2/secondary_s7.csv', 'CS_med_4h_core', 'median, status ok, confirmation', DESC)
    add('sevCSbP', s7c.CS_med_4h_with_S7.median() if 'CS_med_4h_with_S7' in s7c else M['sevCSb']['value'], pc(M['sevCSb']['value']), 'P2/secondary_s7.csv', 'CS with S7', 'median', DESC)
    # ---- P3b Viec 1: time zones ----
    tz = R(P3B / 'tz_check.csv'); u = tz[tz.set.str.startswith('unseen') & (tz.tz_used != '(excluded: tz_unknown)')]
    add('tzUnseenN', len(u), len(u), 'P3b/tz_check.csv', 'rows', 'unseen with a zone', PH)
    add('tzUnseenMatch', int(u.used_matches_ref_label.astype(bool).sum()), int(u.used_matches_ref_label.astype(bool).sum()), 'P3b/tz_check.csv', 'used_matches_ref_label', 'unseen', PH)
    s0 = tz[tz.set.str.startswith('S0')]
    add('tzSzeroMatch', int(s0.used_matches_ref_label.astype(bool).sum()), int(s0.used_matches_ref_label.astype(bool).sum()), 'P3b/tz_check.csv', 'used_matches_ref_label', 'S0', PH)
    # ---- 2.1 generation-only ----
    go = R(P3B / 'posthoc_gen_only.csv'); g = go[go.k.notna()]
    for core, cn in [('orig', 'O'), ('gen2', 'G'), ('gen3', 'GO')]:
        for st, sn in [('discovery', 'D'), ('a', 'A'), ('b', 'B')]:
            r = g[(g.core == core) & (g.set == st)].iloc[0]
            add(f'go{cn}{sn}k', int(r.k), int(r.k), 'P3b/posthoc_gen_only.csv', 'k', f'core={core}, set={st}', PH)
            add(f'go{cn}{sn}n', int(r.n), int(r.n), 'P3b/posthoc_gen_only.csv', 'n', f'core={core}, set={st}', PH)
            add(f'go{cn}{sn}share', r.share, f2(r.share), 'P3b/posthoc_gen_only.csv', 'share', f'core={core}, set={st}', PH)
            add(f'go{cn}{sn}ci', [r.wilson_lo, r.wilson_hi], f'{r.wilson_lo:.2f}--{r.wilson_hi:.2f}', 'P3b/posthoc_gen_only.csv', 'wilson', f'core={core}, set={st}', PH)
    d = R(P3B / 'posthoc_core_bayear.csv'); d4 = d[(d.block_h == 4) & d.set.isin(['a', 'b'])]
    add('goCSorig', d4.CS_med_orig.median(), pc(d4.CS_med_orig.median()), 'P3b/posthoc_core_bayear.csv', 'CS_med_orig', '4 h, sets a+b, median', PH)
    add('goCSgen', d4.CS_med_gen2.median(), pc(d4.CS_med_gen2.median()), 'P3b/posthoc_core_bayear.csv', 'CS_med_gen2', '4 h, sets a+b, median', PH)
    rat = d4.CS_med_gen2 / d4.CS_med_orig
    add('goRatio', rat.median(), f2(rat.median()), 'P3b/posthoc_core_bayear.csv', 'CS_med_gen2/CS_med_orig', '4 h, a+b, median', PH)
    add('goLower', int((rat < 1).sum()), int((rat < 1).sum()), 'P3b/posthoc_core_bayear.csv', 'gen2 < orig', '4 h, a+b', PH)
    add('goNby', len(d4), len(d4), 'P3b/posthoc_core_bayear.csv', 'rows', '4 h, a+b', PH)
    # ---- 2.2 threshold curve ----
    tc = R(P3B / 'posthoc_threshold_curve.csv')
    for thr, tn in [(.5, 'Fifty'), (1.0, 'Hundred')]:
        for core, cn in [('orig', 'O'), ('gen2', 'G')]:
            r = tc[(tc.threshold.round(2) == thr) & (tc.core == core) & (tc.set == 'b')].iloc[0]
            add(f'tc{cn}B{tn}', r.share, f2(r.share), 'P3b/posthoc_threshold_curve.csv', 'share', f'set b, core={core}, thr={thr}', PH)
            add(f'tc{cn}B{tn}k', int(r.k), int(r.k), 'P3b/posthoc_threshold_curve.csv', 'k', f'set b, core={core}, thr={thr}', PH)
    # ---- 2.3 sign ----
    sg = R(P3B / 'posthoc_sign.csv')
    for core, cn in [('orig', 'O'), ('gen2', 'G')]:
        r = sg[(sg.core == core) & (sg.set == 'all_valid_confirmation')].iloc[0]
        add(f'sgSame{cn}', r.same_sign_share_med, pc(r.same_sign_share_med), 'P3b/posthoc_sign.csv', 'same_sign_share_med', f'{core}, a+b', PH)
        add(f'sgSameIQR{cn}', [r.same_sign_share_q25, r.same_sign_share_q75], f'{pc(r.same_sign_share_q25)}--{pc(r.same_sign_share_q75)}', 'P3b/posthoc_sign.csv', 'q25-q75', f'{core}, a+b', PH)
        add(f'sgMin{cn}', r.min_dE_best_pctE_med, pc(r.min_dE_best_pctE_med, 1), 'P3b/posthoc_sign.csv', 'min_dE_best_pctE_med', f'{core}, a+b', PH)
        add(f'sgPos{cn}', int(r.n_ba_years_min_dE_best_pos), int(r.n_ba_years_min_dE_best_pos), 'P3b/posthoc_sign.csv', 'n_ba_years_min_dE_best_pos', f'{core}, a+b', PH)
        add(f'sgN{cn}', int(r.n_ba_years), int(r.n_ba_years), 'P3b/posthoc_sign.csv', 'n_ba_years', f'{core}, a+b', PH)
    # ---- 2.4 bootstrap H2 ----
    bt = R(P3B / 'posthoc_h2_bootstrap.csv').iloc[0]
    add('HtwoBoot', [bt.cluster_boot_lo, bt.cluster_boot_hi], f'{bt.cluster_boot_lo:.2f}--{bt.cluster_boot_hi:.2f}', 'P3b/posthoc_h2_bootstrap.csv', 'cluster_boot_lo/hi', 'B=2000, seed 20261203', PH)
    add('HtwoBootB', int(bt.B), f'{int(bt.B):,}', 'P3b/posthoc_h2_bootstrap.csv', 'B', '', PH)
    add('HtwoBas', int(bt.n_bas), int(bt.n_bas), 'P3b/posthoc_h2_bootstrap.csv', 'n_bas', '', PH)
    # ---- 2.5 signed decomposition ----
    sd = R(P3B / 'posthoc_signed_decomp.csv'); sc = sd[sd.set.isin(['a', 'b'])]
    add('sdOpp', int(sc.opposite_axes_ge1pct.sum()), int(sc.opposite_axes_ge1pct.sum()), 'P3b/posthoc_signed_decomp.csv', 'opposite_axes_ge1pct', 'sets a+b, per set-BA', PH)
    add('sdN', len(sc), len(sc), 'P3b/posthoc_signed_decomp.csv', 'rows', 'sets a+b', PH)
    for ax_, nm in [('a_basis', 'A'), ('b_fuel_factor', 'B'), ('c_gen_data', 'C')]:
        add(f'sdLargest{nm}', int((sc.largest_axis == ax_).sum()), int((sc.largest_axis == ax_).sum()), 'P3b/posthoc_signed_decomp.csv', 'largest_axis', f'== {ax_}', PH)
    add('sdAneg', int((sc.a_basis_med < 0).sum()), int((sc.a_basis_med < 0).sum()), 'P3b/posthoc_signed_decomp.csv', 'a_basis_med', '< 0', PH)
    # ---- 2.6 gas share ----
    gs = R(P3B / 'posthoc_gas_share_by_ba.csv'); cl = R(P2 / 'secondary_a1_closure.csv').merge(gs, on='ba', how='left')
    hi = cl[cl.closure_S3h_med >= .5]; lo = cl[cl.closure_S3h_med < .5]
    add('gasHiMed', hi.gas_share.median(), pc(hi.gas_share.median()), 'P3b/posthoc_gas_share_by_ba.csv + P2/secondary_a1_closure.csv', 'gas_share', 'K >= 0.5, median', PH)
    add('gasLoMed', lo.gas_share.median(), pc(lo.gas_share.median()), 'P3b/posthoc_gas_share_by_ba.csv + P2/secondary_a1_closure.csv', 'gas_share', 'K < 0.5, median', PH)
    add('gasHiMaj', int((hi.gas_share >= .5).sum()), int((hi.gas_share >= .5).sum()), 'P3b/posthoc_gas_share_by_ba.csv', 'gas_share >= 0.5', 'K >= 0.5', PH)
    add('gasLoMaj', int((lo.gas_share >= .5).sum()), int((lo.gas_share >= .5).sum()), 'P3b/posthoc_gas_share_by_ba.csv', 'gas_share >= 0.5', 'K < 0.5', PH)
    add('gasLoN', len(lo), len(lo), 'P3b/posthoc_gas_share_by_ba.csv', 'rows', 'K < 0.5', PH)
    add('gasHiN', len(hi), len(hi), 'P3b/posthoc_gas_share_by_ba.csv', 'rows', 'K >= 0.5', PH)
    rho = cl[['closure_S3h_med', 'gas_share']].corr(method='spearman').iloc[0, 1]
    add('gasRho', rho, f2(rho), 'P3b/posthoc_gas_share_by_ba.csv + P2/secondary_a1_closure.csv', 'Spearman', 'K vs gas share, 41 BAs', PH)
    # ---- 2.7 M1 multi-year ----
    mm = R(P3B / 'posthoc_m1_multiyear.csv').iloc[0]
    add('mMultiN', int(mm.bas_ge2_years), int(mm.bas_ge2_years), 'P3b/posthoc_m1_multiyear.csv', 'bas_ge2_years', '', PH)
    add('mMultiSame', int(mm.bas_ge2_years_same_cell), int(mm.bas_ge2_years_same_cell), 'P3b/posthoc_m1_multiyear.csv', 'bas_ge2_years_same_cell', '', PH)
    add('mOneYear', int(mm.bas_one_year), int(mm.bas_one_year), 'P3b/posthoc_m1_multiyear.csv', 'bas_one_year', '', PH)
    # ---- 2.8 BA list ----
    bl = R(P3B / 'posthoc_ba_list.csv')
    add('baAll', len(bl), len(bl), 'P3b/posthoc_ba_list.csv', 'rows', 'EIA-930 reference BAs', PH)
    for nm, key in [('baNonUS', 'non-US'), ('baNoEIA', 'EIA-930 net generation missing'), ('baNoOGE', 'no OGE hourly consumed')]:
        v = int(bl.reason.str.contains(key).sum()); add(nm, v, v, 'P3b/posthoc_ba_list.csv', 'reason', key, PH)
    add('baStudy', int(bl.reason.str.startswith('in study').sum()), int(bl.reason.str.startswith('in study').sum()), 'P3b/posthoc_ba_list.csv', 'reason', 'in study', PH)
    # ---- small additions for R2 fixes ----
    hb = R(P2 / 'h1_b.csv').set_index('ba')
    assert (hb.loc['NEVP', ['n_valid', 'n_pass']] == hb.loc['SCEG', ['n_valid', 'n_pass']]).all()
    add('nevpPass', int(hb.loc['NEVP', 'n_pass']), int(hb.loc['NEVP', 'n_pass']), 'P2/h1_b.csv', 'n_pass', 'ba=NEVP (= SCEG)', CONF)
    add('nevpValid', int(hb.loc['NEVP', 'n_valid']), int(hb.loc['NEVP', 'n_valid']), 'P2/h1_b.csv', 'n_valid', 'ba=NEVP (= SCEG)', CONF)
    add('srpPass', int(hb.loc['SRP', 'n_pass']), int(hb.loc['SRP', 'n_pass']), 'P2/h1_b.csv', 'n_pass', 'ba=SRP', CONF)
    add('srpValid', int(hb.loc['SRP', 'n_valid']), int(hb.loc['SRP', 'n_valid']), 'P2/h1_b.csv', 'n_valid', 'ba=SRP', CONF)
    add('aTwoRead', 8, '8', 'P1b/a2_methods_survey.md', 'bảng', '10 sources minus 2 UNVERIFIED', EXPL)
    add('csFifty', .5, '50%', 'P3b/posthoc_threshold_curve.csv', 'threshold', '0.50', PH)
    add('millerTab', 3, '3', 'lit/READ_Miller2023_ERL.md', 'Bảng 3', 'table number in Miller 2023', 'source')
    add('millerPgTab', 9, '9', 'lit/READ_Miller2023_ERL.md', 'tr. 9', 'page of Table 3', 'source')
    add('millerPgQuote', 5, '5', 'lit/READ_Miller2023_ERL.md', 'tr. 5', 'page of the quoted sentence', 'source')
    add('bdgValid', .99, '99%', 'code/b3_profiles.py', 'qualifying(): share >= 0.99', 'S0 selection rule', DES)
    add('bdgYear', 2017, '2017', 'code/b3_profiles.py', 'shape2017()', 'BDG2 meter year', DES)
    add('bdgRun', 168, '168', 'code/b3_profiles.py', 'qualifying(): run <= 168', 'longest constant run (h)', DES)
    add('levelCheck', .01, '1%', 'P1b/DESIGN_P1b_O15.md', 'line 15', '|S3h or S3d - S3o| <= 1% of annual mean', DES)
    add('sdMinPct', .01, '1%', 'code/p3b_posthoc.py', 'opposite_axes_ge1pct', 'two terms >= 1% of core mean, opposite signs', PH)
    add('tcMin', .10, '10%', 'P3b/posthoc_threshold_curve.csv', 'threshold', 'min', PH)
    add('tcMax', 1.0, '100%', 'P3b/posthoc_threshold_curve.csv', 'threshold', 'max', PH)
    add('tzAccess', 20261204, '4 December 2026', '_data/O15/EIA930_Reference_Tables.xlsx', 'download time', 'HTTP 200, 45,259 bytes', PH)
    add('tzYrs', 0, '2019 and 2023', 'P3b/tz_check.csv', 'offsets_2019, offsets_2023', 'years compared', PH)
    # ---- checks ----
    ck = R(P3B / 'posthoc_checks.csv')
    add('phCheck', float(ck.max_abs_dev.max()), '0' if ck.max_abs_dev.max() == 0 else f'{ck.max_abs_dev.max():.1e}', 'P3b/posthoc_checks.csv', 'max_abs_dev', 'max', PH)
    write()


def write():
    json.dump({k: {'value': v['value'], 'text': v['text'].replace('--', '\u2013').replace('\\textsubscript{med}', '_med').replace('\\textsubscript{T}', '_T').replace('\\', ''), 'label': v['label']}
               for k, v in M.items()}, open(P3B / 'numbers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    with open(P3B / 'paper' / 'numbers.tex', 'w', encoding='utf-8') as f:
        f.write('% generated by code/p3b_numbers.py from P1/P1b/P2/P3/P3b CSVs - do not edit\n')
        for k, v in M.items():
            if k.endswith('plain') or k.endswith('Plain'): f.write(f'\\newcommand{{\\{k}}}{{{v["text"]}}}\n'); continue
            t = v['text'].replace('%', '\\%').replace('\u2212', '$-$').replace('\u2265', '$\\geq$').replace('\u2264', '$\\leq$')
            t = t.replace('_', '\\_').replace(' < ', ' $<$ ').replace('[', '{[}').replace(']', '{]}')
            f.write(f'\\newcommand{{\\{k}}}{{{t}}}\n')
    pd.DataFrame([{'macro': '\\' + k, 'value': json.dumps(v['value'], default=str), 'text': v['text'], 'source_file': v['src'], 'column_or_key': v['col'],
                   'filter': v['filt'], 'evidence_label': v['label']} for k, v in M.items()]).to_csv(P3B / 'NUMBER_TRACE_O15.csv', index=False, encoding='utf-8')
    print(len(M), 'macros')


if __name__ == '__main__':
    main()
