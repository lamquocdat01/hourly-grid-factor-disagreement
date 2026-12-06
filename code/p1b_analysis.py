"""P1b Viec 2-3 (EXPLORATORY; design P1b/DESIGN_P1b_O15.md). 10 S0 BAs x local years 2019-2022 only (asserted).
A1: S3h (EIA-930 gen x OGE fuel rates by local month x hour), S3d (hourly rates), S3h_gas, S3h_coal vs S3o; closure of CS(S2, .).
(d): split P1 residual r (S2a -> S2) into d = S2h - S2a and r' = S2 - S2h on the month x hour timing projection.
B1: resolution threshold per BA-year-block (largest benefit, % of annual E, among kept options with BD < 1).
Inputs: _data/O15/{factors,profiles,s3_eia,oge_fuel_hourly}_2019_2022.parquet ; P1/gate_by_year.csv, P1/e2_decomp_timing.csv, P1/e3_archetypes.csv
Usage: python p1b_analysis.py [tag]"""
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import *
from b2_eia_egrid import FUELS, KEY
from p0_pilot import gshift
from p1_analysis import prep, mh_profile, rms, YEARS, LAT

P1 = ROOT / 'P1'; P1B = ROOT / 'P1b'; FIG = P1B / 'fig'
BLOCKS = (2, 4, 6)
HDR = '# EXPLORATORY (kham pha) - P1b discovery set: 10 S0 BAs x local years 2019-2022; not confirmatory. Design: P1b/DESIGN_P1b_O15.md\n'
GCOL = {f: 'gen_' + KEY[f] + '_' + f.split()[0].lower() for f in FUELS}
OTHER_OGE = {'Coal': 'coal', 'Natural Gas': 'gas', 'All Petroleum Products': 'oil'}
ROBUST = False   # supplementary (design deviation): cell/hour valid only if gen >= 1 % of mean and rate <= 3 x annual rate


def wcsv(df, name, tag):
    with open(P1B / f'{name}{tag}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def annual_rates(gen, co2):
    """gen, co2: DataFrames (hours x 9 fuel groups), OGE unclipped. Rule of b2_oge.py efmap."""
    G = gen.sum(); C = co2.sum()
    fos = ['Coal', 'Natural Gas', 'All Petroleum Products']
    r_fossil = C[fos].sum() / G[fos].sum()
    out = {}
    for f in FUELS:
        if f == 'Unknown Fuel Sources': out[f] = r_fossil
        elif f == 'Other Fuel Sources': out[f] = C[f] / G[f] if G[f] > 0 else 0.0
        else:
            v = C[f] / G[f] if G[f] > 0 else np.nan
            out[f] = v if np.isfinite(v) else (r_fossil if f in fos else 0.0)
    return pd.Series(out)


def cell_rates(gen, co2, month, hour, ann):
    """r_f(m,h) per hour (H x 9); empty cell -> annual rate. Unknown -> pooled fossil per cell."""
    fos = ['Coal', 'Natural Gas', 'All Petroleum Products']
    key = month * 24 + hour
    G = gen.groupby(key).sum(); C = co2.groupby(key).sum()
    R = pd.DataFrame(index=G.index)
    for f in FUELS:
        if f == 'Unknown Fuel Sources':
            g = G[fos].sum(axis=1); c = C[fos].sum(axis=1)
        else:
            g = G[f]; c = C[f]
        with np.errstate(invalid='ignore', divide='ignore'):
            v = c / g
        ok = (g > 0) & np.isfinite(v)
        if ROBUST:
            ok &= (g >= 0.01 * g.clip(lower=0).mean()) & ((v <= 3 * ann[f]) | (ann[f] <= 0)) & (v >= 0)
        R[f] = v.where(ok, ann[f])
    return R.reindex(key).to_numpy()


def hourly_rates(gen, co2, Rmh):
    with np.errstate(invalid='ignore', divide='ignore'):
        v = co2.to_numpy() / gen.to_numpy()
    fos = [FUELS.index(f) for f in ('Coal', 'Natural Gas', 'All Petroleum Products')]
    gu = gen.to_numpy()[:, fos].sum(1); cu = co2.to_numpy()[:, fos].sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        v[:, FUELS.index('Unknown Fuel Sources')] = cu / gu
        gu_ok = gu > 0
    ok = (gen.to_numpy() > 0) & np.isfinite(v)
    ok[:, FUELS.index('Unknown Fuel Sources')] = gu_ok & np.isfinite(v[:, FUELS.index('Unknown Fuel Sources')])
    if ROBUST:
        g2 = gen.to_numpy().copy(); g2[:, FUELS.index('Unknown Fuel Sources')] = gu
        mean_g = np.clip(g2, 0, None).mean(0)
        with np.errstate(invalid='ignore'):
            ok &= (g2 >= 0.01 * mean_g) & (v >= 0) & (v <= np.where(ANN_CUR.to_numpy() > 0, 3 * ANN_CUR.to_numpy(), np.inf)[None])
    return np.where(ok, v, Rmh)


def factor(G, R):
    """G: H x 9 clipped generation, R: 9 (annual) or H x 9 rates."""
    tot = G.sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.where(tot > 0, (G * R).sum(1) / tot, np.nan)


def cs_pair(dE_ref, dE_x, keep):
    """dE_*: P x J; keep: P x J bool. CS per option (2 sources), per-profile median, median over profiles."""
    with np.errstate(invalid='ignore', divide='ignore'):
        cs = np.abs(dE_ref - dE_x) / np.abs((dE_ref + dE_x) / 2)
    return float(np.median([np.median(cs[p, keep[p]]) for p in range(cs.shape[0])]))


def main(tag=''):
    fac = pd.read_parquet(DATA / 'factors_2019_2022.parquet'); prof = pd.read_parquet(DATA / 'profiles_2019_2022.parquet')
    s3 = pd.read_parquet(DATA / 's3_eia_2019_2022.parquet'); ofh = pd.read_parquet(DATA / 'oge_fuel_hourly_2019_2022.parquet')
    for d in (fac, prof, s3, ofh):
        assert set(d.ba) <= set(BAS) and set(d.year) <= set(YEARS)
    gate = pd.read_csv(P1 / 'gate_by_year.csv').set_index(['ba', 'year'])
    e2t = pd.read_csv(P1 / 'e2_decomp_timing.csv', comment='#').set_index(['ba', 'year'])
    arch = pd.read_csv(P1 / 'e3_archetypes.csv', comment='#')
    arch = arch[(arch.load == 'bdg2') & (arch['shift'] == 0.10)]
    A1, AF, DD, B1, CK, LV = [], [], [], [], [], []
    for year in YEARS:
        for ba in BAS:
            F, L, lt, day, _ = prep(ba, year, fac, prof)
            hour = lt.hour.values; month = lt.month.values
            o = ofh[(ofh.ba == ba) & (ofh.year == year)].set_index('t_utc')
            e = s3[(s3.ba == ba) & (s3.year == year)].set_index('t_utc')
            # rates from the full local year of OGE (as S3o in P1), evaluated on retained hours
            gen_all = o[[f'gen|{f}' for f in FUELS]].set_axis(FUELS, axis=1); co2_all = o[[f'co2e_kg|{f}' for f in FUELS]].set_axis(FUELS, axis=1)
            ann = annual_rates(gen_all, co2_all); global ANN_CUR; ANN_CUR = ann
            lt_all = pd.DatetimeIndex(o.index).tz_localize('UTC').tz_convert(TZ[ba]); assert set(lt_all.year) == {year}
            Rmh_all = cell_rates(gen_all, co2_all, lt_all.month.values, lt_all.hour.values, ann)
            Rd_all = hourly_rates(gen_all, co2_all, Rmh_all)
            pos = o.index.get_indexer(F.index); assert (pos >= 0).all()
            Rmh, Rd = Rmh_all[pos], Rd_all[pos]
            GE = np.column_stack([e[GCOL[f]].reindex(F.index).clip(lower=0).to_numpy() for f in FUELS])
            GO = gen_all.clip(lower=0).to_numpy()[pos]
            S3o = factor(GE, ann.to_numpy()); S3h = factor(GE, Rmh); S3d = factor(GE, Rd)
            src = {'S3o': S3o, 'S3h': S3h, 'S3d': S3d}
            for fu, nm in (('Natural Gas', 'S3h_gas'), ('Coal', 'S3h_coal')):
                R = np.tile(ann.to_numpy(), (len(F), 1)); j = FUELS.index(fu); R[:, j] = Rmh[:, j]; src[nm] = factor(GE, R)
            S2h = factor(GO, Rmh)
            CK.append({'ba': ba, 'year': year, 'check': 'S3o_vs_P1_maxabs', 'value': float(np.nanmax(np.abs(S3o - F.S3o.to_numpy())))})
            keep_h = np.all([np.isfinite(v) for v in src.values()], axis=0)
            gw = GE.sum(1)
            lvl = {k: float(np.nansum(v * gw) / gw[np.isfinite(v)].sum()) for k, v in src.items()}
            lfail = {k: abs(lvl[k] / lvl['S3o'] - 1) > 0.01 for k in ('S3h', 'S3d')}
            LV.append({'ba': ba, 'year': year, **{f'genw_{k}': v for k, v in lvl.items()},
                       'rel_S3h_vs_S3o': lvl['S3h'] / lvl['S3o'] - 1, 'rel_S3d_vs_S3o': lvl['S3d'] / lvl['S3o'] - 1,
                       'level_check_fail': bool(lfail['S3h'] or lfail['S3d']), 'hours_dropped_extra': int((~keep_h).sum())})
            gf = not bool(gate.loc[(ba, year), 'pass_10pct']); lf = LV[-1]['level_check_fail']
            # ---- A1 closure
            Lk = L[:, keep_h]; dk = pd.factorize(day[keep_h])[0]; hk = hour[keep_h]
            M = np.column_stack([F.S2.to_numpy()[keep_h]] + [src[k][keep_h] for k in ('S3o', 'S3h', 'S3d', 'S3h_gas', 'S3h_coal')])
            names = ['S2', 'S3o', 'S3h', 'S3d', 'S3h_gas', 'S3h_coal']
            for norm in (False, True):
                MM = M / M.mean(0) if norm else M
                for bh in BLOCKS:
                    dE, opts, _ = gshift(Lk, MM, dk, hk, bh, 0.10)
                    m = np.abs(dE[:, :, 0]); keep = m >= 0.10 * m.max(1, keepdims=True)
                    cs = {n: cs_pair(dE[:, :, 0], dE[:, :, i], keep) for i, n in enumerate(names) if i > 0}
                    row = {'ba': ba, 'year': year, 'gate_fail': gf, 'level_check_fail': lf, 'normalised': norm, 'block_h': bh,
                           **{f'CS_S2_{n}': v for n, v in cs.items()},
                           **{f'closure_{n}': 1 - cs[n] / cs['S3o'] for n in ('S3h', 'S3d', 'S3h_gas', 'S3h_coal')}}
                    (A1 if True else None).append(row)
            # ---- (d) on the timing projection (same hours as P1 E2: LAT complete) + S2h
            F2 = F[LAT].copy(); F2['S2h'] = S2h; F2['S3h'] = S3h; F2 = F2.dropna()
            lt2 = pd.DatetimeIndex(F2.index).tz_localize('UTC').tz_convert(TZ[ba])
            X = F2.to_numpy(float); Pm = mh_profile(X / X.mean(0), lt2); P = {s: Pm[:, i] for i, s in enumerate(F2.columns)}
            V = P['S1'] - P['S3r']; nV = rms(V)
            vec = {'a': P['S1'] - P['S2'], 'b': 0.5 * ((P['S3o'] - P['S3r']) + (P['S2a'] - P['S2e'])),
                   'c': 0.5 * ((P['S2e'] - P['S3r']) + (P['S2a'] - P['S3o'])), 'd': P['S2h'] - P['S2a'], 'r_prime': P['S2'] - P['S2h']}
            ct = {k: float(np.mean(v * V) / nV) for k, v in vec.items()}
            DD.append({'ba': ba, 'year': year, 'gate_fail': gf, 'rmsV': nV, **{f'contrib_{k}': v for k, v in ct.items()},
                       'sum_check': sum(ct.values()) - nV, 'P1_contrib_r': float(e2t.loc[(ba, year), 'contrib_r']),
                       'd_plus_rprime_minus_P1_r': ct['d'] + ct['r_prime'] - float(e2t.loc[(ba, year), 'contrib_r']),
                       'share_d_of_abs': abs(ct['d']) / sum(abs(v) for v in ct.values()),
                       'norm_d_eia_S3h_minus_S3o': rms(P['S3h'] - P['S3o']), 'norm_d_oge_S2h_minus_S2a': rms(vec['d']),
                       'norm_rprime': rms(vec['r_prime'])})
            # ---- B1 resolution threshold (core sources, P1 mask)
            Fc = F[CORE].to_numpy(float); flat = np.full((1, L.shape[1]), 1.0 / L.shape[1])
            for load, LL in (('bdg2', L), ('flat', flat)):
                Ep = (LL @ Fc).mean(1)
                for bh in BLOCKS:
                    dE, opts, _ = gshift(LL, Fc, day, hour, bh, 0.10)
                    th, nres = [], []
                    for p in range(dE.shape[0]):
                        Xp = dE[p]; mm = np.abs(Xp).mean(1); keep = mm >= 0.10 * mm.max()
                        mu = Xp.mean(1); rg = Xp.max(1) - Xp.min(1)
                        with np.errstate(invalid='ignore', divide='ignore'):
                            bd = np.abs(mu) / rg
                        b = mu / Ep[p]
                        bad = keep & (b > 0) & (bd < 1)
                        th.append(float(b[bad].max()) if bad.any() else 0.0)
                        nres.append(float(np.mean(bd[keep & (b > 0)] >= 1)) if (keep & (b > 0)).any() else np.nan)
                    B1.append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'block_h': bh, 'theta_pctE_med': float(np.median(th)),
                               'theta_q25': float(np.quantile(th, .25)), 'theta_q75': float(np.quantile(th, .75)),
                               'share_positive_kept_resolved_med': float(np.nanmedian(nres)),
                               'best_benefit_pctE_med': float(np.median([(dE[p].mean(1) / Ep[p]).max() for p in range(dE.shape[0])]))})
            print(year, ba, 'done', file=sys.stderr)
    a1 = pd.DataFrame(A1); dd = pd.DataFrame(DD); b1 = pd.DataFrame(B1); lv = pd.DataFrame(LV); ck = pd.DataFrame(CK)
    # archetype vs threshold (4 h, bdg2)
    t4 = b1[(b1.load == 'bdg2') & (b1.block_h == 4)].set_index(['ba', 'year']).theta_pctE_med
    for nm in sorted(arch.archetype.unique()):
        a = arch[arch.archetype == nm].set_index(['ba', 'year']).dE_mean_pct_E_med
        b1.loc[(b1.load == 'bdg2') & (b1.block_h == 4), f'arch_{nm}_pctE'] = [a.loc[(r.ba, r.year)] for r in b1[(b1.load == 'bdg2') & (b1.block_h == 4)].itertuples()]
        b1.loc[(b1.load == 'bdg2') & (b1.block_h == 4), f'arch_{nm}_above_threshold'] = [bool(a.loc[(r.ba, r.year)] > t4.loc[(r.ba, r.year)]) for r in b1[(b1.load == 'bdg2') & (b1.block_h == 4)].itertuples()]
    # gates
    G = []
    m = a1[(~a1.normalised) & (a1.block_h == 4) & (~a1.level_check_fail)]
    med = m.groupby('ba')[['closure_S3h', 'closure_S3d', 'closure_S3h_gas', 'closure_S3h_coal']].median()
    nyr = m.groupby('ba').size()
    passed = [b for b in BAS if b in med.index and med.loc[b, 'closure_S3h'] >= 0.5]
    G.append({'gate': 'A1', 'subset': 'all10 (4 h, raw, excl. level_check_fail)', 'value': f'{len(passed)} BA: {",".join(passed)} | ' +
              ';'.join(f'{b}:{med.loc[b, "closure_S3h"]:.3f}(n={nyr.get(b, 0)})' for b in BAS if b in med.index), 'pass': len(passed) >= 3})
    px = [b for b in passed if b not in ('BPAT', 'LDWP')]
    G.append({'gate': 'A1', 'subset': 'excl_BPAT_LDWP', 'value': f'{len(px)} BA: {",".join(px)}', 'pass': len(px) >= 3})
    cv = {}
    for b in BAS:
        t = t4.xs(b, level='ba'); mu_ = t.mean(); cv[b] = 0.0 if mu_ == 0 else float(t.std(ddof=0) / mu_)
    st = [b for b in BAS if cv[b] <= 0.5]
    G.append({'gate': 'B1', 'subset': 'all10 (4 h, bdg2)', 'value': f'{len(st)}/10 stable: {",".join(st)} | CV ' + ';'.join(f'{b}:{cv[b]:.3f}' for b in BAS),
              'pass': len(st) >= 7})
    CK.append({'ba': 'ALL', 'year': 0, 'check': 'd_sum_identity_maxabs', 'value': float(dd.sum_check.abs().max())})
    CK.append({'ba': 'ALL', 'year': 0, 'check': 'd_plus_rprime_equals_P1_r_maxabs', 'value': float(dd.d_plus_rprime_minus_P1_r.abs().max())})
    ck = pd.DataFrame(CK); gates = pd.DataFrame(G)
    b1cv = pd.DataFrame({'ba': BAS, 'theta4h_mean_pctE': [t4.xs(b, level='ba').mean() for b in BAS],
                         'theta4h_min': [t4.xs(b, level='ba').min() for b in BAS], 'theta4h_max': [t4.xs(b, level='ba').max() for b in BAS],
                         'cv_4y': [cv[b] for b in BAS], 'stable': [cv[b] <= 0.5 for b in BAS]})
    wcsv(a1, 'a1_fixed_factor', tag); wcsv(a1[['ba', 'year', 'gate_fail', 'level_check_fail', 'normalised', 'block_h', 'CS_S2_S3o', 'CS_S2_S3h_gas',
                                             'CS_S2_S3h_coal', 'closure_S3h_gas', 'closure_S3h_coal']], 'a1_by_fuel', tag)
    wcsv(lv, 'a1_level_check', tag); wcsv(dd, 'a1_decomp_timing_d', tag); wcsv(b1, 'b1_resolution', tag); wcsv(b1cv, 'b1_stability', tag)
    wcsv(gates, 'gates_p1b', tag); wcsv(ck, 'p1b_checks', tag)
    if not tag or tag == '_robust': figures(a1, b1, tag)
    print(gates.to_string()); print(ck.groupby('check').value.apply(lambda v: np.max(np.abs(v))).to_string())


def figures(a1, b1, tag=''):
    FIG.mkdir(exist_ok=True)
    m = a1[(~a1.normalised) & (~a1.level_check_fail)]
    fig, ax = plt.subplots(figsize=(10, 4.5)); w = 0.25
    for k, bh in enumerate(BLOCKS):
        g = m[m.block_h == bh].groupby('ba').closure_S3h; md = g.median().reindex(BAS); lo = g.min().reindex(BAS); hi = g.max().reindex(BAS)
        xx = np.arange(len(BAS)) + (k - 1) * w
        ax.bar(xx, md * 100, w, label=f'{bh} h'); ax.errorbar(xx, md * 100, yerr=[(md - lo) * 100, (hi - md) * 100], fmt='none', ecolor='k', lw=0.8)
    ax.axhline(50, color='grey', ls='--', lw=0.8); ax.axhline(0, color='k', lw=0.5)
    ax.set_xticks(range(len(BAS))); ax.set_xticklabels(BAS); ax.set_ylabel('share of CS(S2,S3o) closed by S3h (%)\nbar = median of years, whisker = range')
    ax.legend(title='block'); ax.set_title('A1: month x hour fuel rates close the S2-S3o claim spread - EXPLORATORY', fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / f'a1_closure{tag}.png', dpi=150); plt.close(fig)
    d = b1[(b1.load == 'bdg2')]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for k, bh in enumerate(BLOCKS):
        g = d[d.block_h == bh].groupby('ba').theta_pctE_med; md = g.median().reindex(BAS); lo = g.min().reindex(BAS); hi = g.max().reindex(BAS)
        xx = np.arange(len(BAS)) + (k - 1) * 0.25
        ax.bar(xx, md * 100, 0.25, label=f'{bh} h'); ax.errorbar(xx, md * 100, yerr=[(md - lo) * 100, (hi - md) * 100], fmt='none', ecolor='k', lw=0.8)
    ax.set_xticks(range(len(BAS))); ax.set_xticklabels(BAS); ax.set_ylabel('resolution threshold (% of annual E)\nbar = median of years, whisker = range')
    ax.legend(title='block'); ax.set_title('B1: smallest claim (% of annual emissions) above which all claims resolve (BD >= 1) - EXPLORATORY', fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / f'b1_threshold{tag}.png', dpi=150); plt.close(fig)


if __name__ == '__main__':
    tag = sys.argv[1] if len(sys.argv) > 1 else ''
    if 'robust' in tag: ROBUST = True
    main(tag)
