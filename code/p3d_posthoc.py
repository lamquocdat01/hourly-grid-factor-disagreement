"""P3d Viec 2 — POST HOC (added after review R2b), descriptive. Does not change PREREG P2 results (H1-H3).
Imports old code only (p0_pilot, p1_analysis, p2_analysis, p2_build, p3b_posthoc); writes only to P3d/.
Subcommands:
  filters -> P3d/posthoc2_filters_bayear.csv : CS_med of the core {S1,S2,S3r} under three option filters (2.2):
             'meanabs' (pre-specified: mean_s|dE| >= 10 % of max), 'absmean' (|mean_s dE| >= 10 % of max),
             'samesign' (pre-specified filter AND all three sources of the same sign). Check: 'meanabs' vs P2 h1_a / h1_b_years (<= 1e-10).
  lgee    -> P3d/posthoc2_lgee.csv : LGEE 2019-2023 built with civil Eastern time (America/New_York) as in SI N (2.5).
             Access to input files is logged to P3d/access_log_p3d.csv (the P2 access log is not touched).
  summ    -> P3d/posthoc2_*.csv summaries (2.1 equal source count, 2.2 filter H1, 2.3 sign by BA, 2.4 S2 outside S1-S3r,
             2.5 LGEE, 2.6 relaxed-rule classes, 2.7 CISO benefit)
Usage: python p3d_posthoc.py filters | lgee | summ"""
import sys
import numpy as np, pandas as pd
from common import ROOT, DATA, CORE, TZ, BAS as S0BAS
from p0_pilot import gshift
from p1_analysis import prep, cs_stats
from p2_analysis import set_tz, scope, load_conf, UNSEEN, ALLY, wilson, exclusion_flags
import p3b_posthoc as ph

P3D = ROOT / 'P3d'; P2 = ROOT / 'P2'; P3B = ROOT / 'P3b'; P3C = ROOT / 'P3c'
HDR = '# POST HOC (added after review R2b) - descriptive; does not change PREREG P2 results (H1-H3). O15 P3d Viec 2\n'
BLOCKS = (2, 4, 6); FILTERS = ('meanabs', 'absmean', 'samesign')


def wcsv(df, name):
    with open(P3D / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def rd(p): return pd.read_csv(p, comment='#')


def cs_filtered(dE, kind, thr=0.10):
    """dE: P x J x S. Returns CS_med (median over profiles of per-profile median CS over kept options) and share of profiles without option."""
    cp, empty = [], 0
    for p in range(dE.shape[0]):
        X = dE[p]; mu = X.mean(1); rg = X.max(1) - X.min(1)
        m = np.abs(X).mean(1) if kind in ('meanabs', 'samesign') else np.abs(mu)
        keep = m >= thr * m.max()
        if kind == 'samesign': keep &= (np.all(X > 0, 1) | np.all(X < 0, 1))
        if not keep.any(): cp.append(np.nan); empty += 1; continue
        with np.errstate(invalid='ignore', divide='ignore'):
            cp.append(np.median(rg[keep] / np.abs(mu[keep])))
    return float(np.nanmedian(cp)) if np.isfinite(cp).any() else np.nan, empty / dE.shape[0]


def filters():
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    ex = rd(P2 / 'exclusions.csv')
    fac, prof, *_ = load_conf()
    fac = pd.concat([fac, pd.read_parquet(DATA / 'factors_2019_2022.parquet')]); prof = pd.concat([prof, pd.read_parquet(DATA / 'profiles_2019_2022.parquet')])
    units = [('discovery', b, y) for y in (2019, 2020, 2021, 2022) for b in S0BAS] + [(r.set, r.ba, r.year) for r in ex[~ex.excluded].itertuples()]
    R = []
    for st, ba, year in units:
        F, L, lt, day, _ = prep(ba, year, fac, prof); Fc = F[CORE].to_numpy(float)
        for bh in BLOCKS:
            dE, _, _ = gshift(L, Fc, day, lt.hour.values, bh, 0.10)
            row = {'set': st, 'ba': ba, 'year': year, 'block_h': bh}
            for k in FILTERS:
                row[f'CS_med_{k}'], row[f'no_option_share_{k}'] = cs_filtered(dE, k)
            row['CS_med_cs_stats'] = cs_stats(dE, 0.10, (L @ Fc).mean(1))['CS_med']
            R.append(row)
        print(st, ba, year, file=sys.stderr, flush=True)
    d = pd.DataFrame(R)
    r10 = np.vectorize(lambda v: float('%.10g' % v))
    ha = rd(P2 / 'h1_a.csv'); hb = rd(P2 / 'h1_b_years.csv').dropna(subset=['CS_med_4h'])
    ref = pd.concat([ha[['ba', 'year'] + [f'CS_med_{b}h' for b in BLOCKS]], hb[['ba', 'year'] + [f'CS_med_{b}h' for b in BLOCKS]]])
    c = d[d.set != 'discovery']
    dev = max(float(np.max(np.abs(r10(c[c.block_h == b].set_index(['ba', 'year']).loc[list(zip(ref.ba, ref.year)), 'CS_med_meanabs'].to_numpy())
                                  - ref[f'CS_med_{b}h'].to_numpy()))) for b in BLOCKS)
    dev2 = float(np.max(np.abs(d.CS_med_meanabs - d.CS_med_cs_stats)))
    ck = pd.DataFrame([{'check': "filter 'meanabs' vs P2 h1_a + h1_b_years (2/4/6 h)", 'n': len(ref), 'max_abs_dev': dev, 'ok': dev <= 1e-10},
                       {'check': "filter 'meanabs' vs p1_analysis.cs_stats (all units)", 'n': len(d), 'max_abs_dev': dev2, 'ok': dev2 <= 1e-10}])
    wcsv(d, 'posthoc2_filters_bayear'); wcsv(ck, 'posthoc2_filters_checks'); print(ck.to_string())


def lgee():
    import p2_download, p2_build as b2
    p2_download.ACC = P3D / 'access_log_p3d.csv'                    # log P3d accesses here; P2/access_log.csv stays unchanged
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    TZ['LGEE'] = 'America/New_York'
    R = []
    for year in ALLY:
        res, gt = b2.build_year(year, ['LGEE'], write=False)
        fac, prof = res['factors'], res['profiles']
        g = gt.set_index('ba').loc['LGEE'].to_dict() if len(gt) else None
        fl = exclusion_flags('LGEE', year, fac, prof, g)
        row = {'ba': 'LGEE', 'year': year, 'zone': 'America/New_York', **{k: v for k, v in fl.items() if k not in ('ba', 'year')}}
        F, L, lt, day, nd = prep('LGEE', year, fac, prof); Fc = F[CORE].to_numpy(float)
        for bh in BLOCKS:
            dE, _, _ = gshift(L, Fc, day, lt.hour.values, bh, 0.10)
            row[f'CS_med_{bh}h'] = cs_stats(dE, 0.10, (L @ Fc).mean(1))['CS_med']
        row['pass_year'] = bool(sum(row[f'CS_med_{b}h'] >= 0.25 for b in BLOCKS) >= 2)
        mu = F[CORE].mean(); row['L'] = float((mu.max() - mu.min()) / mu.mean())
        R.append(row); print(row, file=sys.stderr, flush=True)
    d = pd.DataFrame(R); wcsv(d, 'posthoc2_lgee'); print(d.to_string())


def summ():
    ex = rd(P2 / 'exclusions.csv'); S = []
    # 2.1 equal source count: cores orig (3), gen3 {S2,S3r,S3o} (3), gen2 {S2,S3r} (2)
    core = rd(P3B / 'posthoc_core_bayear.csv'); go = rd(P3B / 'posthoc_gen_only.csv')
    g4 = core[core.block_h == 4]; conf = g4[g4.set.isin(['a', 'b'])]
    for k in ('orig', 'gen3', 'gen2'):
        for st in ('a', 'b'):
            x = go[(go.core == k) & (go.set == st) & go.k.notna()].iloc[0]
            S.append({'item': '2.1 H1 count', 'core': k, 'set': st, 'k': int(x.k), 'n': int(x.n), 'value': x.share, 'lo': x.wilson_lo, 'hi': x.wilson_hi})
        S.append({'item': '2.1 median CS 4h, valid confirmation BA-years', 'core': k, 'set': 'a+b', 'n': len(conf), 'value': conf[f'CS_med_{k}'].median(),
                  'lo': conf[f'CS_med_{k}'].quantile(.25), 'hi': conf[f'CS_med_{k}'].quantile(.75)})
    S.append({'item': '2.1 BA-years with gen3 CS < orig CS (4h)', 'core': 'gen3', 'set': 'a+b', 'k': int((conf.CS_med_gen3 < conf.CS_med_orig).sum()), 'n': len(conf)})
    # 2.2 filters
    fb = P3D / 'posthoc2_filters_bayear.csv'
    if fb.exists():
        f = rd(fb)
        for k in FILTERS:
            r = ph.h1_by_core(f, ex, 0.25, f'CS_med_{k}')
            for st in ('a', 'b'):
                kk, n = r[st]; lo, hi = wilson(kk, n)
                S.append({'item': '2.2 H1 under option filter', 'core': k, 'set': st, 'k': kk, 'n': n, 'value': kk / n, 'lo': lo, 'hi': hi})
            x = f[(f.block_h == 4) & f.set.isin(['a', 'b'])]
            S.append({'item': '2.2 median CS 4h, valid confirmation BA-years', 'core': k, 'set': 'a+b', 'n': len(x), 'value': x[f'CS_med_{k}'].median(),
                      'lo': x[f'CS_med_{k}'].quantile(.25), 'hi': x[f'CS_med_{k}'].quantile(.75)})
            S.append({'item': '2.2 BA-years (4h) with a profile without option', 'core': k, 'set': 'a+b', 'k': int((x[f'no_option_share_{k}'] > 0).sum()), 'n': len(x)})
    # 2.3 sign by BA (orig core, 4h, median over valid years) joined to abs-disagreement table (Table S8)
    sg = g4.groupby(['set', 'ba']).agg(n_years=('year', 'size'), same_sign_med=('same_sign_share_orig', 'median'),
                                       same_sign_min=('same_sign_share_orig', 'min'), CS_med=('CS_med_orig', 'median')).reset_index()
    sg['CS_gt_300'] = sg.CS_med > 3
    wcsv(sg, 'posthoc2_sign_by_ba')
    for st in ('discovery', 'a', 'b'):
        x = sg[sg.set == st]
        S.append({'item': '2.3 BAs with median CS > 300% (4h)', 'core': 'orig', 'set': st, 'k': int(x.CS_gt_300.sum()), 'n': len(x),
                  'note': ', '.join(x[x.CS_gt_300].ba)})
        S.append({'item': '2.3 BAs with median same-sign share < 50%', 'core': 'orig', 'set': st, 'k': int((x.same_sign_med < 0.5).sum()), 'n': len(x),
                  'note': ', '.join(x[x.same_sign_med < 0.5].ba)})
        S.append({'item': '2.3 lowest BA median same-sign share', 'core': 'orig', 'set': st, 'value': x.same_sign_med.min(), 'n': len(x),
                  'note': x.loc[x.same_sign_med.idxmin(), 'ba']})
    hi = sg[sg.CS_gt_300]
    S.append({'item': '2.3 median same-sign share in BAs with CS > 300%', 'core': 'orig', 'set': 'all', 'value': hi.same_sign_med.median(), 'n': len(hi),
              'lo': hi.same_sign_med.min(), 'hi': hi.same_sign_med.max(), 'note': ', '.join(hi.ba)})
    # 2.4 S2 outside the S1-S3r interval (level): a = x_S1 - x_S2 and (b + c + r) = x_S2 - x_S3r of opposite sign
    e2l = pd.concat([rd(ROOT / 'P1' / 'e2_decomp_level.csv').assign(set='discovery'),
                     rd(P2 / 'conf_e2l.csv').merge(ex[~ex.excluded][['ba', 'year', 'set']], on=['ba', 'year'])])
    e2l = e2l[~e2l.gate_fail].copy()
    e2l['s2_minus_s3r'] = e2l.b_fuel_factor + e2l.c_gen_data + e2l.r_residual
    e2l['S2_outside'] = (e2l.a_basis * e2l.s2_minus_s3r) < 0
    e2l['L_over_S1S3r'] = (e2l[['a_basis', 's2_minus_s3r']].abs().max(1) + 0) / e2l.Delta_S1_minus_S3r.abs()
    for st in ('discovery', 'conf'):
        x = e2l[e2l.set == 'discovery'] if st == 'discovery' else e2l[e2l.set != 'discovery']
        S.append({'item': '2.4 BA-years with S2 outside S1-S3r', 'core': 'orig', 'set': st, 'k': int(x.S2_outside.sum()), 'n': len(x)})
        bb = x.groupby('ba').S2_outside.mean()
        S.append({'item': '2.4 BAs with S2 outside S1-S3r in most valid years', 'core': 'orig', 'set': st, 'k': int((bb > 0.5).sum()), 'n': len(bb),
                  'note': ', '.join(bb[bb > 0.5].index)})
    wcsv(e2l[['set', 'ba', 'year', 'a_basis', 'b_fuel_factor', 'c_gen_data', 'r_residual', 'Delta_S1_minus_S3r', 's2_minus_s3r', 'S2_outside']], 'posthoc2_s2_outside')
    # 2.5 LGEE
    lg = P3D / 'posthoc2_lgee.csv'
    if lg.exists():
        l = rd(lg); v = l[~l.excluded.astype(bool)]
        S.append({'item': '2.5 LGEE valid years (civil Eastern)', 'core': 'orig', 'set': 'b', 'k': len(v), 'n': len(l),
                  'note': '; '.join(f"{r.year}: {'excluded' if r.excluded else 'valid'} CS4h {r.CS_med_4h:.3f} pass {r.pass_year}" for r in l.itertuples())})
        S.append({'item': '2.5 LGEE passing valid years', 'core': 'orig', 'set': 'b', 'k': int(v.pass_year.astype(bool).sum()), 'n': len(v),
                  'value': v.CS_med_4h.median() if len(v) else np.nan, 'note': 'H1(b) BA criterion: >= 3 passing of >= 3 valid years'})
    # 2.6 relaxed-rule classes (P3c)
    rl = rd(P3C / 'sens_relaxed.csv'); a4 = rl[(rl.status == 'added') & (rl.block_h == 4)].copy()
    a4['n_zero'] = a4.zero_core_sources.map(lambda z: 0 if z == 'none' else len(str(z).split(',')))
    p2few = ex[ex.set == 'b'].set_index(['ba', 'year'])
    a4['P2_few_options'] = [bool(p2few.loc[(r.ba, r.year), 'few_options']) for r in a4.itertuples()]
    a4['P2_few_options_error'] = [isinstance(p2few.loc[(r.ba, r.year)].get('few_options_error', np.nan), str) for r in a4.itertuples()]
    for nz in (0, 1, 2):
        x = a4[a4.n_zero == nz]
        S.append({'item': f'2.6 added BA-years with {nz} zero core source(s)', 'core': 'orig', 'set': 'b', 'k': len(x), 'n': x.ba.nunique(),
                  'value': x.CS_med_orig.median() if len(x) else np.nan, 'lo': x.CS_med_orig.min() if len(x) else np.nan,
                  'hi': x.CS_med_orig.max() if len(x) else np.nan, 'note': ', '.join(sorted(x.ba.unique()))})
        S.append({'item': f'2.6 gen2 CS range, {nz} zero source(s)', 'core': 'gen2', 'set': 'b', 'k': len(x),
                  'lo': x.CS_med_gen2.min() if len(x) else np.nan, 'hi': x.CS_med_gen2.max() if len(x) else np.nan})
    S.append({'item': '2.6 added BA-years flagged few_options in P2 (all from S3o-mask error)', 'core': 'orig', 'set': 'b', 'k': int(a4.P2_few_options.sum()),
              'n': len(a4), 'value': int(a4.P2_few_options_error.sum()), 'note': ', '.join(sorted(a4[a4.P2_few_options].ba.unique()))})
    rlx = rd(P3C / 'sens_relaxed_summary.csv')
    wcsv(a4[['ba', 'year', 'freed_by', 'zero_core_sources', 'n_zero', 'CS_med_orig', 'CS_med_gen2', 'P2_few_options', 'P2_few_options_error']], 'posthoc2_relaxed_classes')
    # 2.7 CISO benefit (Table S8 vs discovery median)
    ad = rd(P3B / 'abs_disagreement.csv')
    c = ad[(ad.ba == 'CISO')]
    S.append({'item': '2.7 CISO rows in abs_disagreement.csv', 'core': 'orig', 'set': 'all', 'n': len(c), 'note': c.to_csv(index=False, float_format='%.4g')[:600]})
    wcsv(pd.DataFrame(S), 'posthoc2_summary'); print(pd.DataFrame(S).drop(columns=['note']).to_string())


if __name__ == '__main__':
    {'filters': filters, 'lgee': lgee, 'summ': summ}[sys.argv[1]]()
