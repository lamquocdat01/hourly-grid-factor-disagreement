"""P3c Viec 1 — POST HOC (added after review): sensitivity of set (b) to relaxed exclusion rules.
PREREG P2 s2 rules kept: no_data, tz_unknown, missing_hours (> 5 %), few_options (< 5 kept options at 4 h). Rules dropped: low_mean
(< 20 kg/MWh for a core source) and gate_fail (|S2/eGRID - 1| > 10 % or no eGRID BA rate).
- Original valid BA-years (P2 exclusions.csv excluded == False): same prep as P2 (hour mask S1, S2, S3r, S3o) -> check vs P2 h1_b_years.csv.
- Added BA-years: hour mask on the core only (S1, S2, S3r), because the lattice variant S3o is undefined when a BA has no fossil
  generation (this made P2's few_options step fail with an assertion for those BA-years). few_options is recomputed on the core.
Metrics per BA-year and block (2, 4, 6 h): CS_med for core orig {S1,S2,S3r} and gen2 {S2,S3r}; absolute disagreement (max-min dE over the
core, median over kept options and profiles) as % of annual core-mean E and kg CO2e per MWh shifted (P3 definitions).
Outputs: P3c/sens_relaxed.csv (BA-year), P3c/sens_relaxed_summary.csv, P3c/sens_relaxed_checks.csv. Usage: python p3c_relaxed.py [post]   (post: checks from the stored CSV + variant without identically-zero core sources)"""
import sys
import numpy as np, pandas as pd
from common import ROOT, CORE, BAS as S0BAS
from p0_pilot import gshift
import p1_analysis as pa
from p1_analysis import prep, cs_stats
from p2_analysis import set_tz, scope, load_conf, UNSEEN, ALLY, wilson
from p3_abs_disagreement import shifted_energy

P3C = ROOT / 'P3c'; P2 = ROOT / 'P2'
HDR = '# POST HOC (added after review) - descriptive sensitivity; does not change PREREG P2 results (H1-H3). O15 P3c Viec 1\n'
BLOCKS = (2, 4, 6); CORES = {'orig': [0, 1, 2], 'gen2': [1, 2]}
KEEP_RULES = ['tz_unknown', 'no_data', 'missing_hours']


def wcsv(df, name):
    with open(P3C / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def rd(p): return pd.read_csv(p, comment='#')


def unit(ba, year, fac, prof, core_mask):
    old = pa.MAIN
    if core_mask: pa.MAIN = list(CORE)
    try:
        F, L, lt, day, _ = prep(ba, year, fac, prof)
    finally:
        pa.MAIN = old
    hour = lt.hour.values; Fc = F[CORE].to_numpy(float)
    rows = []
    for bh in BLOCKS:
        dE, opts, _ = gshift(L, Fc, day, hour, bh, 0.10)
        r = {'ba': ba, 'year': year, 'block_h': bh}
        m = np.abs(dE).mean(2); nk = (m >= 0.10 * m.max(1, keepdims=True)).sum(1); r['kept_opts_med'] = float(np.median(nk))
        for k, ix in CORES.items():
            Ec = (L @ Fc[:, ix]).mean(1)
            with np.errstate(invalid='ignore', divide='ignore'):
                r[f'CS_med_{k}'] = cs_stats(dE[..., ix], 0.10, Ec)['CS_med']
        Ec = (L @ Fc).mean(1); sh, opts2 = shifted_energy(L, day, hour, bh, 0.10); assert opts2 == opts
        adp, adk = [], []
        for p in range(dE.shape[0]):
            X = dE[p]; mm = np.abs(X).mean(1); keep = mm >= 0.10 * mm.max(); ad = X.max(1) - X.min(1)
            adp.append(np.median(ad[keep] / Ec[p]))
            with np.errstate(invalid='ignore', divide='ignore'): adk.append(np.median(ad[keep] / sh[p, keep]))
        r['AD_pctE_med'] = float(np.median(adp)); r['AD_kg_per_MWh_shifted_med'] = float(np.median(adk))
        r['E_core_med'] = float(np.median(Ec))
        r['zero_core_sources'] = ','.join(s for s in CORE if np.all(F[s].to_numpy(float) == 0)) or 'none'
        rows.append(r)
    return rows


def pass_year(g, k):
    return int((g[f'CS_med_{k}'] >= 0.25).sum() >= 2)


def h1b(d, k):
    rows = []
    for ba, g in d.groupby('ba'):
        yrs = g.groupby('year').apply(lambda x: pass_year(x, k))
        rows.append({'ba': ba, 'n_valid': len(yrs), 'n_pass': int(yrs.sum())})
    t = pd.DataFrame(rows); t['in_den'] = t.n_valid >= 3; t['ba_pass'] = t.in_den & (t.n_pass >= 3)
    return t


def main():
    P3C.mkdir(exist_ok=True)
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    ex = rd(P2 / 'exclusions.csv'); ex = ex[ex.set == 'b'].copy()
    for c in ['tz_unknown', 'no_data', 'low_mean', 'missing_hours', 'gate_fail', 'few_options']: ex[c] = ex[c].fillna(False).astype(bool)
    fac, prof, *_ = load_conf()
    valid = ex[~ex.excluded.astype(bool)]
    cand = ex[ex.excluded.astype(bool) & ~ex[KEEP_RULES].any(axis=1)
              & (~ex.few_options | ex.few_options_error.notna())]            # few_options only via the S3o assertion -> recompute
    R = []
    for r in valid.itertuples():
        for x in unit(r.ba, r.year, fac, prof, False): R.append({**x, 'status': 'valid_P2', 'freed_by': ''})
        print('valid', r.ba, r.year, file=sys.stderr, flush=True)
    for r in cand.itertuples():
        why = '+'.join(w for w, f in (('low_mean', r.low_mean), ('gate_fail', r.gate_fail)) if f)
        try:
            xs = unit(r.ba, r.year, fac, prof, True)
        except Exception as e:
            R.append({'ba': r.ba, 'year': r.year, 'block_h': 4, 'status': 'not_evaluable', 'freed_by': why, 'error': repr(e)[:100]}); continue
        k4 = [x for x in xs if x['block_h'] == 4][0]['kept_opts_med']
        st = 'added' if k4 >= 5 else 'still_excluded_few_options'
        for x in xs: R.append({**x, 'status': st, 'freed_by': why})
        print('cand', r.ba, r.year, st, file=sys.stderr, flush=True)
    d = pd.DataFrame(R)
    hydro_lowmean = sorted(set(ex[ex.low_mean].ba))
    d['low_mean_BA'] = d.ba.isin(hydro_lowmean)
    wcsv(d, 'sens_relaxed')
    # ---- check: original rule reproduces P2 ----
    hb = rd(P2 / 'h1_b_years.csv').dropna(subset=['CS_med_4h']); v = d[d.status == 'valid_P2']
    r10 = np.vectorize(lambda x: float('%.10g' % x))                      # P2 CSVs store '%.10g'
    dev = max(float(np.nanmax(np.abs(r10(v[v.block_h == b].set_index(['ba', 'year']).loc[list(zip(hb.ba, hb.year)), 'CS_med_orig'].to_numpy())
                                     - hb[f'CS_med_{b}h'].to_numpy()))) for b in BLOCKS)
    t0 = h1b(v, 'orig'); p2b = rd(P2 / 'h1_b.csv')
    m = t0.merge(p2b[p2b.in_denominator][['ba', 'n_valid', 'n_pass', 'ba_pass']], on='ba', suffixes=('', '_p2'))
    agg_ok = bool((m.n_valid == m.n_valid_p2).all() and (m.n_pass == m.n_pass_p2).all() and (m.ba_pass == m.ba_pass_p2).all()
                  and t0.in_den.sum() == len(m))
    ck = pd.DataFrame([{'check': 'CS orig core, original rule vs P2 h1_b_years.csv (2/4/6 h)', 'n': len(hb), 'max_abs_dev': dev, 'ok': dev <= 1e-10},
                       {'check': 'H1(b) BA table, original rule vs P2 h1_b.csv', 'n': len(m), 'max_abs_dev': 0.0 if agg_ok else np.nan, 'ok': agg_ok}])
    wcsv(ck, 'sens_relaxed_checks'); print(ck.to_string())
    # ---- summary ----
    S = []
    rel = d[d.status.isin(['valid_P2', 'added'])]
    for rule, dd in (('original', v), ('relaxed', rel)):
        for k in CORES:
            t = h1b(dd, k); kk, nn = int(t.ba_pass.sum()), int(t.in_den.sum()); lo, hi = wilson(kk, nn)
            S.append({'rule': rule, 'metric': f'H1(b) {k}', 'k': kk, 'n': nn, 'value': kk / nn, 'lo': lo, 'hi': hi})
        x = dd[dd.block_h == 4]
        S.append({'rule': rule, 'metric': 'BA-years', 'k': x[['ba', 'year']].drop_duplicates().shape[0], 'n': x.ba.nunique()})
        for c, nm in (('CS_med_orig', 'CS_med orig 4h'), ('AD_pctE_med', 'AD % E 4h'), ('AD_kg_per_MWh_shifted_med', 'AD kg/MWh shifted 4h')):
            S.append({'rule': rule, 'metric': nm, 'value': x[c].median(), 'lo': x[c].quantile(.25), 'hi': x[c].quantile(.75), 'n': len(x)})
    a4 = d[(d.status == 'added') & (d.block_h == 4)]
    for grp, x in (('added, low-mean BAs', a4[a4.low_mean_BA]), ('added, other BAs', a4[~a4.low_mean_BA])):
        S.append({'rule': 'relaxed', 'metric': f'{grp}: BA-years', 'k': len(x), 'n': x.ba.nunique(), 'value': np.nan})
        for c, nm in (('CS_med_orig', 'CS_med orig 4h'), ('CS_med_gen2', 'CS_med gen2 4h'), ('AD_pctE_med', 'AD % E 4h'), ('E_core_med', 'E core kg/MWh-yr')):
            if len(x): S.append({'rule': 'relaxed', 'metric': f'{grp}: {nm}', 'value': x[c].median(), 'lo': x[c].quantile(.25), 'hi': x[c].quantile(.75), 'n': len(x)})
    for st in ['added', 'still_excluded_few_options', 'not_evaluable']:
        x = d[d.status == st].drop_duplicates(['ba', 'year'])
        for why, g in x.groupby('freed_by'):
            S.append({'rule': 'relaxed', 'metric': f'{st} by {why}', 'k': len(g), 'n': g.ba.nunique(), 'value': np.nan,
                      'note': ';'.join(f'{b} {y}' for b, y in zip(g.ba, g.year))})
    wcsv(pd.DataFrame(S), 'sens_relaxed_summary')
    print(pd.DataFrame(S).to_string())


def post():
    """Recompute checks from the written CSV ('%.10g', same format as P2) and add the variant without BA-years in which a core source
    is identically zero (claim spread fixed by construction)."""
    d = rd(P3C / 'sens_relaxed.csv'); v = d[d.status == 'valid_P2']
    hb = rd(P2 / 'h1_b_years.csv').dropna(subset=['CS_med_4h'])
    dev = max(float(np.nanmax(np.abs(v[v.block_h == b].set_index(['ba', 'year']).loc[list(zip(hb.ba, hb.year)), 'CS_med_orig'].to_numpy()
                                     - hb[f'CS_med_{b}h'].to_numpy()))) for b in BLOCKS)
    t0 = h1b(v, 'orig'); p2b = rd(P2 / 'h1_b.csv')
    m = t0.merge(p2b[p2b.in_denominator][['ba', 'n_valid', 'n_pass', 'ba_pass']], on='ba', suffixes=('', '_p2'))
    agg_ok = bool((m.n_valid == m.n_valid_p2).all() and (m.n_pass == m.n_pass_p2).all() and (m.ba_pass == m.ba_pass_p2).all() and t0.in_den.sum() == len(m))
    ck = pd.DataFrame([{'check': 'CS orig core, original rule vs P2 h1_b_years.csv (2/4/6 h), both stored as %.10g', 'n': len(hb), 'max_abs_dev': dev, 'ok': dev <= 1e-10},
                       {'check': 'H1(b) BA table, original rule vs P2 h1_b.csv', 'n': len(m), 'max_abs_dev': 0.0 if agg_ok else np.nan, 'ok': agg_ok}])
    wcsv(ck, 'sens_relaxed_checks'); print(ck.to_string())
    S = rd(P3C / 'sens_relaxed_summary.csv'); S = S[S.rule != 'relaxed_nonzero']
    nz = d[d.status.isin(['valid_P2', 'added'])]; bad = nz[nz.zero_core_sources != 'none'][['ba', 'year']].drop_duplicates()
    nz = nz.merge(bad.assign(z=1), on=['ba', 'year'], how='left'); nz = nz[nz.z.isna()]
    rows = []
    for k in CORES:
        t = h1b(nz, k); kk, nn = int(t.ba_pass.sum()), int(t.in_den.sum()); lo, hi = wilson(kk, nn)
        rows.append({'rule': 'relaxed_nonzero', 'metric': f'H1(b) {k}', 'k': kk, 'n': nn, 'value': kk / nn, 'lo': lo, 'hi': hi})
    x = nz[nz.block_h == 4]
    rows.append({'rule': 'relaxed_nonzero', 'metric': 'BA-years', 'k': len(x), 'n': x.ba.nunique()})
    for c, nm in (('CS_med_orig', 'CS_med orig 4h'), ('AD_pctE_med', 'AD % E 4h'), ('AD_kg_per_MWh_shifted_med', 'AD kg/MWh shifted 4h')):
        rows.append({'rule': 'relaxed_nonzero', 'metric': nm, 'value': x[c].median(), 'lo': x[c].quantile(.25), 'hi': x[c].quantile(.75), 'n': len(x)})
    S = pd.concat([S, pd.DataFrame(rows)], ignore_index=True); wcsv(S, 'sens_relaxed_summary'); print(pd.DataFrame(rows).to_string())


if __name__ == '__main__':
    post() if sys.argv[1:] == ['post'] else main()
