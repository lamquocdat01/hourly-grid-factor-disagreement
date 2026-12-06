"""P3 Viec 3 — every number of the manuscript and SI, read from P1 / P1b / P2 CSVs and P3 Viec 2 files.
Writes P3/numbers.json, P3/paper/numbers.tex (\\newcommand macros), P3/NUMBER_TRACE_O15.csv.
No new analysis: only reading, counting, medians of already computed tables (as in P2 summaries).
Usage: python p3_numbers.py"""
import json, re
import numpy as np, pandas as pd
from common import ROOT

P1, P1b, P2, P3 = ROOT / 'P1', ROOT / 'P1b', ROOT / 'P2', ROOT / 'P3'
R = lambda p: pd.read_csv(p, comment='#')
M = {}   # name -> dict(value, text, src, col, filt, label)
S0 = ['CISO', 'ERCO', 'PJM', 'MISO', 'NYIS', 'ISNE', 'SWPP', 'BPAT', 'LDWP', 'PACE']
CONF, EXPL, DESC, DES = 'confirmatory', 'exploratory', 'descriptive', 'design'


def add(name, value, text, src, col, filt, label):
    assert re.fullmatch(r'[A-Za-z]+', name), name
    assert name not in M, name
    M[name] = dict(value=value if not isinstance(value, (np.floating, np.integer)) else value.item(), text=str(text), src=src, col=col, filt=filt, label=label)


def pc(x, d=0):            # proportion -> percent text
    return f'{100 * x:.{d}f}%'


def f2(x, d=2):
    return f'{x:.{d}f}'


def frac(k, n):
    return f'{k}/{n}'


def neg(t):                # typographic minus for LaTeX text
    return t.replace('-', '\u2212') if t.startswith('-') else t


def ci(s):                 # "[0.490, 0.943]" -> "0.49--0.94"
    a, b = [float(v) for v in s.strip('[]').split(',')]
    return a, b, f'{a:.2f}--{b:.2f}'


def main():
    # ---------------- design constants (PREREG §1-3, DESIGN P1 §3-6, DESIGN P1b) ----------------
    pr = 'P2/PREREG_P2_O15.md'; d1 = 'P1/DESIGN_P1_O15.md'; d1b = 'P1b/DESIGN_P1b_O15.md'
    for n, v, t, s, c in [('nProf', 50, '50', pr, '§1 Tải'), ('shiftPct', .10, '10%', pr, '§3'), ('matPct', .10, '10%', pr, '§3'),
                          ('csThr', .25, '25%', pr, '§3'), ('blkA', 2, '2', pr, '§3'), ('blkB', 4, '4', pr, '§3'), ('blkC', 6, '6', pr, '§3'),
                          ('nOptA', 132, '132', d1, '§5'), ('nOptB', 30, '30', d1, '§5'), ('nOptC', 12, '12', d1, '§5'), ('capPct', .9, '90%', d1, '§5'),
                          ('lowMeanThr', 20, '20', pr, '§2 low_mean'), ('missThr', .05, '5%', pr, '§2 missing_hours'), ('gateThr', .10, '10%', pr, '§2 gate_fail'),
                          ('fewOptThr', 5, '5', pr, '§2 few_options'), ('minValidYrs', 3, '3', pr, '§2'), ('HoneAthrK', 5, '5', pr, '§3 H1(a)'),
                          ('HoneBthr', .40, '40%', pr, '§3 H1(b)'), ('HtwoLo', .8, '0.8', pr, '§3 H2'), ('HtwoHi', 1.25, '1.25', pr, '§3 H2'),
                          ('HtwoShareThr', .8, '80%', pr, '§3 H2'), ('HtwoLmax', .5, '50%', pr, '§3 H2'), ('HthreeESthr', .8, '0.8', pr, '§3 H3'),
                          ('HthreeShareThr', .8, '80%', pr, '§3 H3'), ('HthreeESTthr', .5, '0.5', pr, '§3 H3'), ('thermalThr', .6, '60%', pr, '§3 H3'),
                          ('Lthr', .05, '5%', d1, '§6 M1'), ('nCells', 288, '288', d1, '§3'), ('nFuel', 9, '9', d1b, '§1'),
                          ('closeThr', .5, '50%', d1b, '§3 A1'), ('sSevenCov', .95, '95%', 'P2/P2_REPORT_O15.md', '§4 lệch 3'),
                          ('nUnseen', 43, '43', pr, '§0 (b)'), ('nDisc', 10, '10', pr, '§0 (a)'), ('lbKg', 0.45359237, '0.45359237', 's0/PREREG', 'đổi đơn vị'),
                          ('hiShiftPct', .20, '20%', d1, '§5 độ nhạy'), ('hiMatPct', .25, '25%', d1, '§5 độ nhạy')]:
        add(n, v, t, s, c, '', DES)
    for n, t in [('discYears', '2019--2022'), ('confYear', '2023'), ('confYears', '2019--2023'), ('egridYr', '2023')]:
        add(n, t, t, pr, '§0', '', DES)
    # hashes and times
    for n, f in [('hDesOne', P1 / 'DESIGN_P1_O15.sha256'), ('hDesOneB', P1b / 'DESIGN_P1b_O15.sha256'), ('hPrereg', P2 / 'PREREG_P2_O15.sha256')]:
        L = f.read_text().splitlines(); h = L[0].split()[0]; t = L[1].split()[2]
        add(n, h, h[:8], str(f.relative_to(ROOT)), 'sha256', 'dòng 1', DES); add(n + 'Full', h, h, str(f.relative_to(ROOT)), 'sha256', 'dòng 1', DES)
        add(n + 'Time', t, t, str(f.relative_to(ROOT)), 'hashed', 'dòng 2', DES)
    acc = R(P2 / 'access_log.csv'); t0 = acc.datetime_ict.iloc[0].split()[1]
    add('firstAccess', t0, t0, 'P2/access_log.csv', 'datetime_ict', 'dòng đầu', DES)
    add('hashDate', '2026-12-04', '4 December 2026', 'P2/PREREG_P2_O15.sha256', 'hashed', '', DES)

    # ---------------- confirmatory: hypotheses ----------------
    hs = R(P2 / 'hypotheses_summary.csv'); g = lambda h, s: hs[(hs.hypothesis == h) & (hs.subset == s)].iloc[0]
    src = 'P2/hypotheses_summary.csv'
    r = g('H1(a)', 'all10'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    a, b, t = ci(r.ci95_wilson)
    add('HoneAk', k, k, src, 'value', 'H1(a) all10', CONF); add('HoneAn', n, n, src, 'value', 'H1(a) all10', CONF)
    add('HoneAci', [a, b], t, src, 'ci95_wilson', 'H1(a) all10', CONF); add('HoneAres', r.result, 'supported', src, 'result', 'H1(a)', CONF)
    r = g('H1(b)', 'unseen'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    a, b, t = ci(r.ci95_wilson)
    add('HoneBk', k, k, src, 'value', 'H1(b)', CONF); add('HoneBn', n, n, src, 'value', 'H1(b)', CONF)
    add('HoneBshare', k / n, pc(k / n), src, 'value', 'H1(b)', CONF); add('HoneBci', [a, b], t, src, 'ci95_wilson', 'H1(b)', CONF)
    add('HoneBciPct', [a, b], f'{100*a:.0f}--{100*b:.0f}%', src, 'ci95_wilson', 'H1(b)', CONF)
    for nm, sub in [('Htwo', 'pooled (a)+(b)'), ('HtwoA', '(a)'), ('HtwoB', '(b)'), ('HtwoEx', 'pooled excl_BPAT_LDWP')]:
        r = g('H2', sub); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
        add(nm + 'k', k, k, src, 'value', f'H2 {sub}', CONF); add(nm + 'n', n, n, src, 'value', f'H2 {sub}', CONF)
        if nm == 'Htwo':
            add('HtwoShare', k / n, f2(k / n), src, 'value', 'H2 pooled', CONF); a, b, t = ci(r.ci95_wilson); add('HtwoCi', [a, b], t, src, 'ci95_wilson', 'H2 pooled', CONF)
    r = g('H3(i)', 'pooled (a)+(b)'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    add('HthreeIk', k, k, src, 'value', 'H3(i)', CONF); add('HthreeIn', n, n, src, 'value', 'H3(i)', CONF)
    r = g('H3(ii)', 'pooled (a)+(b)'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    add('HthreeIIk', k, k, src, 'value', 'H3(ii)', CONF); add('HthreeIIn', n, n, src, 'value', 'H3(ii)', CONF)
    add('HthreeIIshare', k / n, f2(k / n), src, 'value', 'H3(ii)', CONF); add('HthreeIIpass', n - k, n - k, src, 'value', 'H3(ii): n - k (ES_T >= 0.5)', CONF)
    r = g('H1(a)', 'excl_BPAT_LDWP'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    add('HoneAexk', k, k, src, 'value', 'H1(a) excl', CONF); add('HoneAexn', n, n, src, 'value', 'H1(a) excl', CONF)
    r = g('H3(ii)', 'excl_BPAT_LDWP'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    add('HthreeIIexk', k, k, src, 'value', 'H3(ii) excl', CONF); add('HthreeIIexn', n, n, src, 'value', 'H3(ii) excl', CONF)
    r = g('H3(i)', 'excl_BPAT_LDWP'); k, n = [int(v) for v in re.match(r'(\d+)/(\d+)', r.value).groups()]
    add('HthreeIexk', k, k, src, 'value', 'H3(i) excl', CONF); add('HthreeIexn', n, n, src, 'value', 'H3(i) excl', CONF)
    add('HtwoExShare', M['HtwoExk']['value'] / M['HtwoExn']['value'], f2(M['HtwoExk']['value'] / M['HtwoExn']['value']), src, 'value', 'H2 pooled excl', CONF)
    # verbatim thresholds (Table 1)
    for nm, h, s in [('thrHoneA', 'H1(a)', 'all10'), ('thrHoneB', 'H1(b)', 'unseen'), ('thrHtwo', 'H2', 'pooled (a)+(b)'), ('thrHthreeI', 'H3(i)', 'pooled (a)+(b)'), ('thrHthreeII', 'H3(ii)', 'pooled (a)+(b)')]:
        tx = g(h, s).threshold_verbatim.replace('>=', '≥').replace('<=', '≤')
        add(nm, tx, tx, src, 'threshold_verbatim', f'{h} {s}', CONF)
    # H1(a) per BA, 2023
    h1a = R(P2 / 'h1_a.csv').set_index('ba')
    for ba in S0:
        add(f'csA{ba}', h1a.loc[ba, 'CS_med_4h'], pc(h1a.loc[ba, 'CS_med_4h']), 'P2/h1_a.csv', 'CS_med_4h', f'ba={ba}, 2023', CONF)
    fa = sorted(h1a.index[~h1a.pass_year]); add('HoneAfail', fa, ' and '.join(fa), 'P2/h1_a.csv', 'pass_year', 'False', CONF)
    h1b = R(P2 / 'h1_b.csv'); fb = sorted(h1b[h1b.in_denominator & ~h1b.ba_pass.astype(bool)].ba)
    add('HoneBfail', fb, ', '.join(fb[:-1]) + ' and ' + fb[-1], 'P2/h1_b.csv', 'ba_pass', 'in_denominator & not pass', CONF)
    add('HoneBpool', len(h1b), len(h1b), 'P2/h1_b.csv', 'rows', '', CONF)
    add('HoneBout', int((~h1b.in_denominator).sum()), int((~h1b.in_denominator).sum()), 'P2/h1_b.csv', 'in_denominator', 'False', CONF)
    # H2 median R
    h2 = R(P2 / 'h2.csv'); hh = h2[~h2.L_ge_50.astype(bool)]
    assert len(hh) == M['Htwon']['value']
    add('HtwoMedR', hh.R.median(), f2(hh.R.median()), 'P2/h2.csv', 'R', 'L_ge_50 == False', CONF)
    add('HtwoLbig', int(h2.L_ge_50.astype(bool).sum()), int(h2.L_ge_50.astype(bool).sum()), 'P2/h2.csv', 'L_ge_50', 'True', CONF)
    # H3 per BA
    h3 = R(P2 / 'h3.csv')
    th = h3[h3.thermal == True]; lo = th[th.ES_T < 0.5].sort_values('ES_T')
    add('HthreeIInames', list(lo.ba), ', '.join(list(lo.ba)[:-1]) + ' and ' + list(lo.ba)[-1], 'P2/h3.csv', 'ES_T', 'thermal & ES_T < 0.5', CONF)
    add('HthreeThermal', len(th), len(th), 'P2/h3.csv', 'thermal', 'True', CONF)
    add('HthreeESmin', h3.ES.min(), f2(h3.ES.min()), 'P2/h3.csv', 'ES', 'min over 42 BAs', CONF)
    add('HthreeESTmedTh', th.ES_T.median(), f2(th.ES_T.median()), 'P2/h3.csv', 'ES_T', 'thermal, median', CONF)
    h3a = h3[h3.set == 'a'].set_index('ba')
    for ba in ['ERCO', 'PJM', 'SWPP', 'MISO']:
        add(f'estA{ba}', h3a.loc[ba, 'ES_T'], f2(h3a.loc[ba, 'ES_T']), 'P2/h3.csv', 'ES_T', f'set=a, ba={ba} (2023)', CONF)

    add('HtwoOut', M['Htwon']['value'] - M['Htwok']['value'], M['Htwon']['value'] - M['Htwok']['value'], src, 'value', 'H2 pooled: n - k (R outside band)', CONF)
    add('ciLevel', .95, '95%', pr, '§3 Wilson', '', DES)
    add('ogeRecord', 22052851, '22052851', pr, '§0 OGE', '', DES); add('ogeVersion', 'v0.8.0', 'v0.8.0', pr, '§0 OGE', '', DES)
    add('ghgpDate', 'Q2 2027', 'Q2 2027', 'lit/READ_GHGP2026_Scope2-Workshop.md', 'tr. 2', 'consultation planned', DES)
    # ---------------- descriptive: exclusions ----------------
    ex = R(P2 / 'exclusions.csv'); exb = ex[ex.set == 'b']; exa = ex[ex.set == 'a']
    add('exAk', int(exa.excluded.sum()), int(exa.excluded.sum()), 'P2/exclusions.csv', 'excluded', 'set=a', CONF)
    add('exBk', int(exb.excluded.sum()), int(exb.excluded.sum()), 'P2/exclusions.csv', 'excluded', 'set=b', CONF)
    add('exBn', len(exb), len(exb), 'P2/exclusions.csv', 'rows', 'set=b', CONF)
    add('exBpct', exb.excluded.mean(), pc(exb.excluded.mean()), 'P2/exclusions.csv', 'excluded', 'set=b mean', CONF)
    for nm, cols in [('exTz', ['tz_unknown']), ('exLow', ['low_mean']), ('exGate', ['gate_fail']), ('exFew', ['few_options']), ('exMiss', ['missing_hours'])]:
        m = ex[cols].fillna(False).astype(bool).any(axis=1)
        add(nm + 'k', int(m.sum()), int(m.sum()), 'P2/exclusions.csv', '+'.join(cols), 'True (BA-years)', CONF)
        add(nm + 'ba', int(ex[m].ba.nunique()), int(ex[m].ba.nunique()), 'P2/exclusions.csv', '+'.join(cols), 'True (distinct BAs)', CONF)
    lm = sorted(ex[ex.low_mean.fillna(False).astype(bool)].ba.unique()); add('exLowNames', lm, ', '.join(lm), 'P2/exclusions.csv', 'low_mean', 'True', CONF)
    v = ex[~ex.excluded]
    add('nValid', len(v), len(v), 'P2/exclusions.csv', 'excluded', 'False', CONF)
    add('nValidA', int((v.set == 'a').sum()), int((v.set == 'a').sum()), 'P2/exclusions.csv', 'excluded', 'False & set=a', CONF)
    add('nValidB', int((v.set == 'b').sum()), int((v.set == 'b').sum()), 'P2/exclusions.csv', 'excluded', 'False & set=b', CONF)
    add('nBAconf', int(v.ba.nunique()), int(v.ba.nunique()), 'P2/exclusions.csv', 'ba', 'valid, distinct', CONF)

    # ---------------- descriptive: P2 secondary ----------------
    lv = R(P2 / 'secondary_level_scope2.csv')
    add('Lmedb', lv[lv.set == 'b'].L.median(), pc(lv[lv.set == 'b'].L.median(), 1), 'P2/secondary_level_scope2.csv', 'L', 'set=b median', DESC)
    add('Lmeda', lv[lv.set == 'a'].L.median(), pc(lv[lv.set == 'a'].L.median(), 1), 'P2/secondary_level_scope2.csv', 'L', 'set=a median', DESC)
    add('Lgefive', int((lv.L >= .05).sum()), int((lv.L >= .05).sum()), 'P2/secondary_level_scope2.csv', 'L', '>= 0.05', DESC)
    add('Lmax', lv.L.max(), pc(lv.L.max()), 'P2/secondary_level_scope2.csv', 'L', 'max', DESC)
    add('Lmaxba', lv.loc[lv.L.idxmax(), 'ba'], lv.loc[lv.L.idxmax(), 'ba'], 'P2/secondary_level_scope2.csv', 'ba', 'argmax L', DESC)
    add('Lmaxyr', int(lv.loc[lv.L.idxmax(), 'year']), int(lv.loc[lv.L.idxmax(), 'year']), 'P2/secondary_level_scope2.csv', 'year', 'argmax L', DESC)
    add('Sfourin', int(lv.S4_within_core_range.sum()), int(lv.S4_within_core_range.sum()), 'P2/secondary_level_scope2.csv', 'S4_within_core_range', 'True', DESC)
    tm = R(P2 / 'secondary_timing.csv')
    add('BDlow', int((tm.BD_best_med < 1).sum()), int((tm.BD_best_med < 1).sum()), 'P2/secondary_timing.csv', 'BD_best_med', '< 1', DESC)
    add('BDmed', tm.BD_best_med.median(), f2(tm.BD_best_med.median(), 1), 'P2/secondary_timing.csv', 'BD_best_med', 'median', DESC)
    add('benMed', tm.benefit_best_pct_E.median(), pc(tm.benefit_best_pct_E.median(), 1), 'P2/secondary_timing.csv', 'benefit_best_pct_E', 'median', DESC)
    add('csConfMed', tm.CS_med.median(), pc(tm.CS_med.median()), 'P2/secondary_timing.csv', 'CS_med (4 h)', 'median, 158 BA-years', DESC)
    m1 = R(P2 / 'secondary_m1.csv'); vc = m1.cell.value_counts()
    for nm, c in [('mBoth', 'both'), ('mLS', 'report range for load-shift claims'), ('mOne', 'one source suffices'), ('mScope', 'report range for Scope 2 total')]:
        add(nm, int(vc[c]), int(vc[c]), 'P2/secondary_m1.csv', 'cell', f'== {c}', DESC)
    st = m1.groupby('ba').cell_stable.first()
    add('mStable', int(st.sum()), int(st.sum()), 'P2/secondary_m1.csv', 'cell_stable', 'per BA', DESC); add('mNba', len(st), len(st), 'P2/secondary_m1.csv', 'ba', 'distinct', DESC)
    add('mN', len(m1), len(m1), 'P2/secondary_m1.csv', 'rows', '', DESC)
    ac = R(P2 / 'secondary_a1_closure.csv'); acv = ac.dropna(subset=['closure_S3h_med'])
    add('clN', len(acv), len(acv), 'P2/secondary_a1_closure.csv', 'closure_S3h_med', 'not NaN', DESC)
    add('clK', int((acv.closure_S3h_med >= .5).sum()), int((acv.closure_S3h_med >= .5).sum()), 'P2/secondary_a1_closure.csv', 'closure_S3h_med', '>= 0.5', DESC)
    add('clMed', acv.closure_S3h_med.median(), pc(acv.closure_S3h_med.median()), 'P2/secondary_a1_closure.csv', 'closure_S3h_med', 'median', DESC)
    add('clDmax', acv.closure_S3d_med.max(), f2(acv.closure_S3d_med.max()), 'P2/secondary_a1_closure.csv', 'closure_S3d_med', 'max', DESC)
    ix = acv.set_index(acv.ba + acv.set)
    for ba in ['JEA', 'TAL', 'SOCO', 'EPE', 'TIDC', 'AVA']:
        x = ix.loc[ba + 'b', 'closure_S3h_med']; add(f'cl{ba}', x, neg(f2(x)), 'P2/secondary_a1_closure.csv', 'closure_S3h_med', f'ba={ba}', DESC)
    x = ix.loc['LDWPa', 'closure_S3h_med']; add('clLDWPa', x, f2(x), 'P2/secondary_a1_closure.csv', 'closure_S3h_med', 'ba=LDWP set=a', DESC)
    hi = acv[acv.closure_S3h_med >= .5].sort_values('closure_S3h_med', ascending=False)
    add('clHiNames', list(hi.ba), ', '.join(hi.ba), 'P2/secondary_a1_closure.csv', 'closure_S3h_med', '>= 0.5', DESC)
    th_hi = h3.set_index(h3.ba + h3.set).loc[hi.ba + hi.set, 'thermal']
    add('clHiThermal', int((th_hi == True).sum()), int((th_hi == True).sum()), 'P2/secondary_a1_closure.csv + P2/h3.csv', 'thermal', 'closure >= 0.5 & thermal', DESC)
    tt = R(P2 / 'secondary_theta.csv'); t3 = tt[tt['size'] >= 3]
    add('thN', len(t3), len(t3), 'P2/secondary_theta.csv', 'size', '>= 3', DESC)
    add('thCV', int(t3.stable_cv.sum()), int(t3.stable_cv.sum()), 'P2/secondary_theta.csv', 'stable_cv', 'True', DESC)
    add('thAbs', int(t3.stable_abs_0p5pp.sum()), int(t3.stable_abs_0p5pp.sum()), 'P2/secondary_theta.csv', 'stable_abs_0p5pp', 'True', DESC)
    s7 = R(P2 / 'secondary_s7.csv'); s7c = s7[(s7.set != 'discovery') & (s7.status == 'ok')]
    add('sevN', len(s7c), len(s7c), 'P2/secondary_s7.csv', 'status', "ok & set != discovery", DESC)
    add('sevNear', int((s7c.S7g_nearest_core_profile == 'S3r').sum()), int((s7c.S7g_nearest_core_profile == 'S3r').sum()), 'P2/secondary_s7.csv', 'S7g_nearest_core_profile', '== S3r', DESC)
    add('sevSkip', int(((s7.set != 'discovery') & (s7.status != 'ok')).sum()), int(((s7.set != 'discovery') & (s7.status != 'ok')).sum()), 'P2/secondary_s7.csv', 'status', '!= ok (confirmation)', DESC)
    q = s7c.S7g_vs_S2co2.quantile([.25, .5, .75])
    add('sevLvMed', q[.5], neg(pc(q[.5], 1)), 'P2/secondary_s7.csv', 'S7g_vs_S2co2', 'median', DESC)
    add('sevLvIQR', [q[.25], q[.75]], f'{neg(pc(q[.25], 1))} to {"+" if q[.75] > 0 else ""}{pc(q[.75], 1)}', 'P2/secondary_s7.csv', 'S7g_vs_S2co2', 'q25, q75', DESC)
    add('sevCorr', s7c.corr_S7g_S2co2.median(), f2(s7c.corr_S7g_S2co2.median()), 'P2/secondary_s7.csv', 'corr_S7g_S2co2', 'median', DESC)
    add('sevIn', s7c.S7g_in_core_range_mu.mean(), pc(s7c.S7g_in_core_range_mu.mean()), 'P2/secondary_s7.csv', 'S7g_in_core_range_mu', 'mean', DESC)
    add('sevCSa', s7c.CS_med_4h_core.median(), f2(s7c.CS_med_4h_core.median()), 'P2/secondary_s7.csv', 'CS_med_4h_core', 'median', DESC)
    add('sevCSb', s7c.CS_med_4h_core_plus_S7g.median(), f2(s7c.CS_med_4h_core_plus_S7g.median()), 'P2/secondary_s7.csv', 'CS_med_4h_core_plus_S7g', 'median', DESC)

    # ---------------- exploratory: P1, P1b ----------------
    g1 = R(P1 / 'gates_p1.csv'); g2 = g1[(g1.gate == 'G2') & (g1.subset == 'main bdg2/10%/thr10')].iloc[0]
    names = g2.value.split('|')[0].split(':')[1].strip().split(',')
    add('gTwoK', len(names), len(names), 'P1/gates_p1.csv', 'value', 'G2 main', EXPL); add('gTwoNames', names, ', '.join(names), 'P1/gates_p1.csv', 'value', 'G2 main', EXPL)
    e1 = R(P1 / 'e1_level_timing.csv'); Lm = e1.groupby('ba').L.median()
    for ba in ['MISO', 'NYIS', 'BPAT', 'LDWP', 'ERCO', 'PJM']:
        add(f'Ld{ba}', Lm[ba], pc(Lm[ba], 1) if Lm[ba] < .995 else pc(Lm[ba]), 'P1/e1_level_timing.csv', 'L', f'ba={ba}, median 2019-2022', EXPL)
    e3 = R(P1 / 'e3_claim_spread.csv'); e3 = e3[(e3.load == 'bdg2') & (e3['shift'] == .1) & (e3.threshold == .1) & (e3.block_h == 4)]
    Cm = e3.groupby('ba').CS_med.median()
    for ba in ['MISO', 'NYIS', 'ERCO', 'PJM', 'SWPP', 'PACE']:
        add(f'csD{ba}', Cm[ba], pc(Cm[ba]), 'P1/e3_claim_spread.csv', 'CS_med', f'ba={ba}, bdg2, 4 h, 10%/10%, median 2019-2022', EXPL)
    el = R(P1 / 'e2_decomp_level.csv'); ESm = el.groupby('ba').ES.median()
    add('gThreeMin', ESm.min(), f2(ESm.min()), 'P1/e2_decomp_level.csv', 'ES', 'min over BA of median 2019-2022', EXPL)
    et = R(P1 / 'e2_decomp_timing.csv'); ETm = et.groupby('ba').ES_T.median()
    for ba in ['ERCO', 'PJM', 'MISO', 'SWPP']:
        add(f'estD{ba}', ETm[ba], f2(ETm[ba]), 'P1/e2_decomp_timing.csv', 'ES_T', f'ba={ba}, median 2019-2022', EXPL)
    Lv = el.groupby('ba')[['a_basis', 'c_gen_data']].median()
    add('ecBPAT', Lv.loc['BPAT', 'c_gen_data'], pc(Lv.loc['BPAT', 'c_gen_data']), 'P1/e2_decomp_level.csv', 'c_gen_data', 'ba=BPAT, median 2019-2022 (share of core mean)', EXPL)
    add('eaBPAT', Lv.loc['BPAT', 'a_basis'], pc(Lv.loc['BPAT', 'a_basis']), 'P1/e2_decomp_level.csv', 'a_basis', 'ba=BPAT, median 2019-2022', EXPL)
    add('eaLDWP', Lv.loc['LDWP', 'a_basis'], neg(pc(Lv.loc['LDWP', 'a_basis'])), 'P1/e2_decomp_level.csv', 'a_basis', 'ba=LDWP, median 2019-2022', EXPL)
    rows_ = re.findall(r'\| BPAT (\d{4})[^|]*\|[^|]*\|[^|]*\|[^|]*\| \**(\d+) %\**', (P1 / 'e2_plants.md').read_text(encoding='utf-8'))
    sh = [int(v) for _, v in rows_]; assert len(sh) >= 3, rows_
    add('centLo', min(sh) / 100, f'{min(sh)}%', 'P1/e2_plants.md', '§3 Phần L_gen giải thích', f'BPAT years {[y for y, _ in rows_]}', EXPL)
    add('centHi', max(sh) / 100, f'{max(sh)}%', 'P1/e2_plants.md', '§3 Phần L_gen giải thích', 'BPAT max', EXPL)
    for nm, sub in [('gTwoFlat', 'flat/10%/thr10'), ('gTwoShift', 'bdg2/20%/thr10'), ('gTwoThr', 'bdg2/10%/thr25')]:
        v = int(g1[(g1.gate == 'G2') & (g1.subset == sub)].iloc[0]['pass']); add(nm, v, v, 'P1/gates_p1.csv', 'pass', f'G2 {sub}', EXPL)
    a1 = R(P1b / 'a1_fixed_factor.csv'); a1 = a1[(a1.block_h == 4) & (~a1.normalised) & (~a1.level_check_fail)]
    K = a1.groupby('ba').closure_S3h.median()
    add('aOneK', int((K >= .5).sum()), int((K >= .5).sum()), 'P1b/a1_fixed_factor.csv', 'closure_S3h', '4 h, raw, excl level_check_fail; median >= 0.5', EXPL)
    add('aOneN', len(K), len(K), 'P1b/a1_fixed_factor.csv', 'ba', 'BAs with valid years', EXPL)
    add('aOneMax', K.max(), pc(K.max()), 'P1b/a1_fixed_factor.csv', 'closure_S3h', 'max over BA', EXPL); add('aOneMaxBA', K.idxmax(), K.idxmax(), 'P1b/a1_fixed_factor.csv', 'ba', 'argmax', EXPL)
    add('aTwoK', 6, '6', 'P1b/a2_methods_survey.md', 'Kết luận A2', 'fixed-factor sources', EXPL)
    add('aTwoN', 10, '10', 'P1b/a2_methods_survey.md', 'bảng', 'sources surveyed', EXPL)

    # ---------------- descriptive: P3 Viec 2 ----------------
    ad = R(P3 / 'abs_disagreement.csv'); s4 = ad[(ad.load == 'bdg2') & (ad.block_h == 4)]
    for nm, st_ in [('Disc', ['discovery']), ('A', ['a']), ('B', ['b']), ('All', ['discovery', 'a', 'b'])]:
        x = s4[s4.set.isin(st_)]
        qq = x.AD_pctE_med.quantile([.25, .5, .75]); kk = x.AD_kg_per_MWh_shifted_med.quantile([.25, .5, .75])
        add(f'adPct{nm}', qq[.5], pc(qq[.5], 1), 'P3/abs_disagreement.csv', 'AD_pctE_med', f'bdg2, 4 h, set in {st_}; median over BA-years', DESC)
        add(f'adPctIQR{nm}', [qq[.25], qq[.75]], f'{pc(qq[.25], 1)}--{pc(qq[.75], 1)}', 'P3/abs_disagreement.csv', 'AD_pctE_med', f'bdg2, 4 h, {st_}; q25-q75', DESC)
        add(f'adKg{nm}', kk[.5], f'{kk[.5]:.0f}', 'P3/abs_disagreement.csv', 'AD_kg_per_MWh_shifted_med', f'bdg2, 4 h, {st_}; median', DESC)
        add(f'adKgIQR{nm}', [kk[.25], kk[.75]], f'{kk[.25]:.0f}--{kk[.75]:.0f}', 'P3/abs_disagreement.csv', 'AD_kg_per_MWh_shifted_med', f'bdg2, 4 h, {st_}; q25-q75', DESC)
        add(f'adN{nm}', len(x), len(x), 'P3/abs_disagreement.csv', 'rows', f'bdg2, 4 h, {st_}', DESC)
    for ba in ['PGE', 'PSEI', 'SEC']:
        x = s4[s4.ba == ba]
        add(f'adCS{ba}', x.CS_med_recomputed.median(), pc(x.CS_med_recomputed.median()), 'P3/abs_disagreement.csv', 'CS_med_recomputed', f'ba={ba}, bdg2, 4 h, median over valid years', DESC)
        add(f'adPct{ba}', x.AD_pctE_med.median(), pc(x.AD_pctE_med.median(), 1), 'P3/abs_disagreement.csv', 'AD_pctE_med', f'ba={ba}, bdg2, 4 h, median', DESC)
        add(f'adKg{ba}', x.AD_kg_per_MWh_shifted_med.median(), f'{x.AD_kg_per_MWh_shifted_med.median():.0f}', 'P3/abs_disagreement.csv', 'AD_kg_per_MWh_shifted_med', f'ba={ba}, bdg2, 4 h, median', DESC)
        add(f'adBen{ba}', x.benefit_best_pct_E.median(), pc(x.benefit_best_pct_E.median(), 1), 'P3/abs_disagreement.csv', 'benefit_best_pct_E', f'ba={ba}, bdg2, 4 h, median', DESC)
        add(f'adPctRank{ba}', float((s4.AD_pctE_med < x.AD_pctE_med.median()).mean()), pc((s4.AD_pctE_med < x.AD_pctE_med.median()).mean()), 'P3/abs_disagreement.csv', 'AD_pctE_med', f'share of all BA-years below {ba} median', DESC)
    ck = R(P3 / 'abs_disagreement_checks.csv')
    add('adCheck', float(ck.max_abs_dev.max()), f'{ck.max_abs_dev.max():.0e}', 'P3/abs_disagreement_checks.csv', 'max_abs_dev', 'max', DESC)
    add('adCheckPass', bool(ck['pass_1e-10'].all()), str(bool(ck['pass_1e-10'].all())), 'P3/abs_disagreement_checks.csv', 'pass_1e-10', 'all', DESC)

    # ---------------- write ----------------
    (P3 / 'paper').mkdir(exist_ok=True)
    json.dump({k: {'value': v['value'], 'text': v['text'].replace('--', '\u2013').replace('\\', ''), 'label': v['label']} for k, v in M.items()},
              open(P3 / 'numbers.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    with open(P3 / 'paper' / 'numbers.tex', 'w', encoding='utf-8') as f:
        f.write('% generated by code/p3_numbers.py from P1/P1b/P2/P3 CSVs - do not edit\n')
        for k, v in M.items():
            t = v['text'].replace('%', '\\%').replace('\u2212', '$-$').replace('\u2265', '$\\geq$').replace('\u2264', '$\\leq$')
            t = t.replace('_', '\\_').replace(' < ', ' $<$ ').replace('[', '{[}').replace(']', '{]}')
            f.write(f'\\newcommand{{\\{k}}}{{{t}}}\n')
    pd.DataFrame([{'macro': '\\' + k, 'value': json.dumps(v['value'], default=str), 'text': v['text'], 'source_file': v['src'], 'column_or_key': v['col'],
                   'filter': v['filt'], 'evidence_label': v['label']} for k, v in M.items()]).to_csv(P3 / 'NUMBER_TRACE_O15.csv', index=False, encoding='utf-8')
    print(len(M), 'macros')


if __name__ == '__main__':
    main()
