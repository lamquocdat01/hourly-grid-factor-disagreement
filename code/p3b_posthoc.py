"""P3b Viec 2 — POST HOC (added after review), descriptive. Does not change any confirmatory result of PREREG P2 (H1-H3).
Same valid BA-years (discovery 10 S0 BAs x 2019-2022; confirmation BA-years with excluded == False in P2/exclusions.csv), same dE function
(p0_pilot.gshift), same materiality rule (p1_analysis.cs_stats: keep options with mean_s|dE| >= 10 % of the max), BDG2 50 profiles, shift 10 %.
Sign convention: dE > 0 means the shifted load has LOWER accounted emissions (a saving).
Subcommands:
  core   -> P3b/posthoc_core_bayear.csv  (CS_med for cores orig {S1,S2,S3r}, gen2 {S2,S3r}, gen3 {S2,S3r,S3o}; sign statistics) + check vs P1/P2
  summ   -> P3b/posthoc_*.csv summaries (2.1 generation-only H1, 2.2 threshold curve, 2.3 sign, 2.4 cluster bootstrap H2, 2.5 signed decomposition,
            2.6 gas share, 2.7 M1 multi-year, 2.8 BA list)
Usage: python p3b_posthoc.py core | summ"""
import sys, math, zipfile, re
import numpy as np, pandas as pd
from common import ROOT, DATA, BAS as S0BAS
from p0_pilot import gshift
from p1_analysis import prep, cs_stats
from p2_analysis import set_tz, scope, load_conf, UNSEEN, ALLY, wilson
import p1_build as pb

P3B = ROOT / 'P3b'
HDR = '# POST HOC (added after review) - descriptive; does not change PREREG P2 results. O15 P3b Viec 2\n'
BLOCKS = (2, 4, 6); SRC = ['S1', 'S2', 'S3r', 'S3o']
CORES = {'orig': [0, 1, 2], 'gen2': [1, 2], 'gen3': [1, 2, 3]}
SEED = 20261203


def wcsv(df, name):
    with open(P3B / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def rd(p):
    return pd.read_csv(p, comment='#')


def sign_stats(dE, Ec, thr=0.10):
    """per profile: share of kept options where all sources have the same sign; at consensus-best option (argmax mean): min_s dE (% E)."""
    same, mn, mnpos = [], [], []
    for p in range(dE.shape[0]):
        X = dE[p]; m = np.abs(X).mean(1); keep = m >= thr * m.max()
        s = (np.all(X[keep] > 0, 1) | np.all(X[keep] < 0, 1)); same.append(s.mean())
        j = int(np.argmax(X.mean(1))); mn.append(X[j].min() / Ec[p]); mnpos.append(X[j].min() > 0)
    return float(np.median(same)), float(np.median(mn)), float(np.mean(mnpos))


def core():
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    ex = rd(ROOT / 'P2' / 'exclusions.csv')
    fac, prof, _, _, _, _, _ = load_conf()
    fac = pd.concat([fac, pd.read_parquet(DATA / 'factors_2019_2022.parquet')]); prof = pd.concat([prof, pd.read_parquet(DATA / 'profiles_2019_2022.parquet')])
    assert set(SRC) <= set(fac.source.unique())
    units = [('discovery', b, y) for y in (2019, 2020, 2021, 2022) for b in S0BAS] + [(r.set, r.ba, r.year) for r in ex[~ex.excluded].itertuples()]
    R = []
    for st, ba, year in units:
        F, L, lt, day, _ = prep(ba, year, fac, prof); hour = lt.hour.values
        Fa = F[SRC].to_numpy(float)
        for bh in BLOCKS:
            dE, _, _ = gshift(L, Fa, day, hour, bh, 0.10)
            row = {'set': st, 'ba': ba, 'year': year, 'block_h': bh}
            for k, ix in CORES.items():
                Ec = (L @ Fa[:, ix]).mean(1); s = cs_stats(dE[..., ix], 0.10, Ec)
                row[f'CS_med_{k}'] = s['CS_med']; row[f'benefit_best_pctE_{k}'] = s['benefit_best_pct_E']
                if k != 'gen3':
                    a, b, c = sign_stats(dE[..., ix], Ec)
                    row[f'same_sign_share_{k}'] = a; row[f'min_dE_best_pctE_{k}'] = b; row[f'profiles_min_dE_best_pos_{k}'] = c
            R.append(row)
        print(st, ba, year, file=sys.stderr, flush=True)
    d = pd.DataFrame(R); wcsv(d, 'posthoc_core_bayear')
    # check: orig core CS equals P1 e3 / P2 conf_e3 (CSV '%.10g')
    r10 = np.vectorize(lambda v: float('%.10g' % v))
    ref = pd.concat([rd(ROOT / 'P1' / 'e3_claim_spread.csv'), rd(ROOT / 'P2' / 'conf_e3.csv')])
    ref = ref[(ref['shift'] == 0.10) & (ref.threshold == 0.10) & (ref.load == 'bdg2')]
    m = d.merge(ref[['ba', 'year', 'block_h', 'CS_med']], on=['ba', 'year', 'block_h'], how='left')
    dev = float(np.nanmax(np.abs(r10(m.CS_med_orig.to_numpy()) - m.CS_med.to_numpy())))
    h1a = rd(ROOT / 'P2' / 'h1_a.csv'); hb = rd(ROOT / 'P2' / 'h1_b_years.csv')
    da = max(float(np.nanmax(np.abs(r10(d[(d.set == 'a') & (d.block_h == b)].set_index('ba').loc[h1a.ba, 'CS_med_orig'].to_numpy()) - h1a[f'CS_med_{b}h'].to_numpy()))) for b in BLOCKS)
    vb = hb.dropna(subset=['CS_med_4h'])
    db = max(float(np.nanmax(np.abs(r10(d[(d.set == 'b') & (d.block_h == b)].set_index(['ba', 'year']).loc[list(zip(vb.ba, vb.year)), 'CS_med_orig'].to_numpy())
                                       - vb[f'CS_med_{b}h'].to_numpy()))) for b in BLOCKS)
    ck = pd.DataFrame([{'check': 'CS orig core vs P1 e3 + P2 conf_e3 (bdg2, 10 %/10 %)', 'n': len(m), 'n_unmatched': int(m.CS_med.isna().sum()), 'max_abs_dev': dev},
                       {'check': 'CS orig core vs P2 h1_a.csv', 'n': len(h1a), 'n_unmatched': 0, 'max_abs_dev': da},
                       {'check': 'CS orig core vs P2 h1_b_years.csv', 'n': len(vb), 'n_unmatched': 0, 'max_abs_dev': db}])
    ck['pass_1e-10'] = (ck.max_abs_dev <= 1e-10) & (ck.n_unmatched == 0)
    wcsv(ck, 'posthoc_checks'); print(ck.to_string())


# ---------------------------------------------------------------- summaries
def h1_by_core(d, ex, thr, col):
    """H1 rules of PREREG P2 applied to column col at CS threshold thr. Returns dict of (k, n) for discovery (G2 rule), (a), (b)."""
    py = d.groupby(['set', 'ba', 'year']).apply(lambda g: int((g[col] >= thr).sum()) >= 2, include_groups=False).rename('pass_year').reset_index()
    out = {}
    di = py[py.set == 'discovery'].groupby('ba').pass_year.sum()
    out['discovery'] = (int((di >= 3).sum()), 10)                                  # P1 G2: >= 3 of 4 years
    a = ex[ex.set == 'a'][['ba', 'year', 'excluded']].merge(py[py.set == 'a'], on=['ba', 'year'], how='left')
    a['p'] = a.pass_year.fillna(False).astype(bool) & ~a.excluded
    out['a'] = (int(a.p.sum()), 10)
    b = ex[ex.set == 'b'][['ba', 'year', 'excluded']].merge(py[py.set == 'b'], on=['ba', 'year'], how='left')
    b['p'] = b.pass_year.fillna(False).astype(bool) & ~b.excluded
    bb = b.groupby('ba').agg(nv=('excluded', lambda s: int((~s).sum())), np_=('p', 'sum'))
    den = bb[bb.nv >= 3]; out['b'] = (int((den.np_ >= 3).sum()), len(den))
    return out


def summ():
    d = rd(P3B / 'posthoc_core_bayear.csv'); ex = rd(ROOT / 'P2' / 'exclusions.csv')
    # 2.1 generation-only cores
    S = []
    for k in CORES:
        r = h1_by_core(d, ex, 0.25, f'CS_med_{k}')
        for st, (kk, n) in r.items():
            lo, hi = wilson(kk, n)
            S.append({'core': k, 'set': st, 'k': kk, 'n': n, 'share': kk / n, 'wilson_lo': lo, 'wilson_hi': hi,
                      'rule': {'discovery': 'P1 G2 (>= 3 of 4 years)', 'a': 'H1(a) rule', 'b': 'H1(b) rule (>= 3 passing of >= 3 valid years)'}[st]})
    g = d[d.block_h == 4]
    for k in CORES:
        for st in ('discovery', 'a', 'b'):
            x = g[g.set == st][f'CS_med_{k}']
            S.append({'core': k, 'set': st, 'k': np.nan, 'n': len(x), 'share': np.nan, 'wilson_lo': np.nan, 'wilson_hi': np.nan,
                      'rule': f'median CS_med (4 h) over BA-years = {x.median():.10g}; IQR {x.quantile(.25):.10g}-{x.quantile(.75):.10g}'})
    for st in ('discovery', 'a', 'b'):
        x = g[g.set == st]; ratio = (x.CS_med_gen2 / x.CS_med_orig)
        S.append({'core': 'gen2/orig', 'set': st, 'k': np.nan, 'n': len(x), 'share': np.nan, 'wilson_lo': np.nan, 'wilson_hi': np.nan,
                  'rule': f'median ratio CS gen2/orig (4 h) = {ratio.median():.10g}; share of BA-years with gen2 < orig = {(ratio < 1).mean():.10g}'})
    wcsv(pd.DataFrame(S), 'posthoc_gen_only')
    # 2.2 threshold curve
    T = []
    for thr in np.round(np.arange(0.10, 1.0001, 0.05), 2):
        for k in ('orig', 'gen2'):
            for st, (kk, n) in h1_by_core(d, ex, thr, f'CS_med_{k}').items():
                T.append({'threshold': thr, 'core': k, 'set': st, 'k': kk, 'n': n, 'share': kk / n})
    wcsv(pd.DataFrame(T), 'posthoc_threshold_curve')
    # 2.3 sign (4 h, orig and gen2)
    G = []
    for k in ('orig', 'gen2'):
        for st in ('discovery', 'a', 'b', 'all_valid_confirmation'):
            x = g[g.set.isin(['a', 'b'])] if st == 'all_valid_confirmation' else g[g.set == st]
            G.append({'core': k, 'set': st, 'n_ba_years': len(x),
                      'same_sign_share_med': x[f'same_sign_share_{k}'].median(), 'same_sign_share_q25': x[f'same_sign_share_{k}'].quantile(.25),
                      'same_sign_share_q75': x[f'same_sign_share_{k}'].quantile(.75),
                      'min_dE_best_pctE_med': x[f'min_dE_best_pctE_{k}'].median(), 'min_dE_best_pctE_q25': x[f'min_dE_best_pctE_{k}'].quantile(.25),
                      'min_dE_best_pctE_q75': x[f'min_dE_best_pctE_{k}'].quantile(.75),
                      'n_ba_years_min_dE_best_pos': int((x[f'min_dE_best_pctE_{k}'] > 0).sum()),
                      'benefit_best_pctE_med': x[f'benefit_best_pctE_{k}'].median()})
    wcsv(pd.DataFrame(G), 'posthoc_sign')
    # 2.4 cluster bootstrap for H2
    h2 = rd(ROOT / 'P2' / 'h2.csv'); h2 = h2[~h2.L_ge_50]
    rng = np.random.default_rng(SEED); bas = h2.ba.unique(); grp = {b: h2[h2.ba == b].in_band.to_numpy() for b in bas}
    bs = []
    for _ in range(2000):
        pick = rng.choice(bas, len(bas), replace=True); v = np.concatenate([grp[b] for b in pick]); bs.append(v.mean())
    bs = np.array(bs); k, n = int(h2.in_band.sum()), len(h2); lo, hi = wilson(k, n)
    wcsv(pd.DataFrame([{'k': k, 'n_ba_years': n, 'n_bas': len(bas), 'share': k / n, 'wilson_lo': lo, 'wilson_hi': hi,
                        'cluster_boot_lo': np.quantile(bs, .025), 'cluster_boot_hi': np.quantile(bs, .975), 'B': 2000, 'seed': SEED,
                        'R_median': h2.R.median(), 'note': 'percentile interval, resampling BAs with replacement; H2 remains not supported (PREREG threshold 0.8)'}]),
         'posthoc_h2_bootstrap')
    # 2.5 signed decomposition (level: a, b, c, r as shares of the core mean; timing: contributions)
    e2l = pd.concat([rd(ROOT / 'P1' / 'e2_decomp_level.csv').assign(set='discovery'),
                     rd(ROOT / 'P2' / 'conf_e2l.csv').merge(ex[~ex.excluded][['ba', 'year', 'set']], on=['ba', 'year'])])
    e2l = e2l[~e2l.gate_fail]
    ax = ['a_basis', 'b_fuel_factor', 'c_gen_data', 'r_residual']
    D = []
    for (st, ba), x in e2l.groupby(['set', 'ba']):
        med = x[ax].median()
        big = med[['a_basis', 'b_fuel_factor', 'c_gen_data']]; big = big[big.abs() >= 0.01]
        D.append({'set': st, 'ba': ba, 'n_years': len(x), **{f'{c}_med': med[c] for c in ax}, 'Delta_S1_minus_S3r_med': x.Delta_S1_minus_S3r.median(),
                  'opposite_axes_ge1pct': bool((big > 0).any() and (big < 0).any()),
                  'largest_axis': med[['a_basis', 'b_fuel_factor', 'c_gen_data']].abs().idxmax()})
    D = pd.DataFrame(D); wcsv(D, 'posthoc_signed_decomp')
    # 2.6 gas share (eGRID BA sheet, same year) for BAs with K
    gs = []
    for y in ALLY:
        yy = str(y)[2:]
        b = pd.read_excel(DATA / {**pb.EGRID, 2023: 'egrid2023_data_rev2.xlsx'}[y], 'BA' + yy, header=1,
                          usecols=['BACODE', 'BANGENAN', 'BAGENAGS', 'BAGENACL'])
        gs.append(b.assign(year=y, gas_share=b.BAGENAGS / b.BANGENAN, coal_share=b.BAGENACL / b.BANGENAN))
    gs = pd.concat(gs).rename(columns={'BACODE': 'ba'})
    valid = ex[~ex.excluded][['set', 'ba', 'year']]
    gv = valid.merge(gs[['ba', 'year', 'gas_share', 'coal_share']], on=['ba', 'year'], how='left').groupby('ba')[['gas_share', 'coal_share']].median().reset_index()
    wcsv(gv, 'posthoc_gas_share_by_ba')
    # 2.7 M1 multi-year
    m1 = rd(ROOT / 'P2' / 'secondary_m1.csv')
    mm = m1.groupby('ba').agg(n_years=('year', 'size'), n_cells=('cell', 'nunique')).reset_index()
    multi = mm[mm.n_years >= 2]
    wcsv(pd.DataFrame([{'bas_total': len(mm), 'bas_ge2_years': len(multi), 'bas_ge2_years_same_cell': int((multi.n_cells == 1).sum()),
                        'bas_one_year': int((mm.n_years == 1).sum())}]), 'posthoc_m1_multiyear')
    print(pd.DataFrame(S).to_string()); print(pd.DataFrame(G).to_string())


if __name__ == '__main__':
    {'core': core, 'summ': summ}[sys.argv[1]]()
