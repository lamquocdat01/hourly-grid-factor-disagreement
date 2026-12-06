"""B3: D1, D2, K2 decomposition, bootstrap CIs, zone-hours, cross-checks. Deterministic (seed in common.SEED).
Inputs: _data/O15/factors_2022.parquet, _data/O15/profiles_2022.parquet, s0/profiles_selected.csv
Outputs: s0/d1_scope2.csv, d1_summary_by_ba.csv, d1_decomposition.csv, d2_ranking.csv, d2_summary_by_ba.csv,
         zone_hours.csv, missing_hours_by_ba.csv, crosscheck.csv, d1_aux.csv"""
import itertools, sys
import numpy as np, pandas as pd
from scipy.stats import kendalltau, spearmanr
from common import *

EXTRA = ['S1u', 'S2u', 'S3r_of', 'S3n_of']           # sensitivity sources (not used for masking)
PAIRS = list(itertools.combinations(HOURLY, 2))
CORE_PAIRS = list(itertools.combinations(CORE, 2))
OPTS = [(a, b) for a in range(6) for b in range(6) if a != b]   # 30 ordered options
NB = 2000


def d1(E, cols):
    x = E[:, cols]
    return (x.max(1) - x.min(1)) / x.mean(1)


def shift_delta(L, F, day, blk, month):
    """L: P x H loads, F: H x S factors. Returns dE[P, 13 periods(0=year,1..12), 30 opts, S]"""
    P, H = L.shape; S = F.shape[1]
    D = day.max() + 1
    Eb = np.zeros((P, D, 6)); EFb = np.zeros((P, D, 6, S)); Fb = np.zeros((D, 6, S)); nb = np.zeros((D, 6))
    for k in range(6):
        m = blk == k
        idx = day[m]
        for p in range(P):
            Eb[p, :, k] = np.bincount(idx, L[p, m], minlength=D)
            for s in range(S):
                EFb[p, :, k, s] = np.bincount(idx, L[p, m] * F[m, s], minlength=D)
        nb[:, k] = np.bincount(idx, minlength=D)
        for s in range(S):
            Fb[:, k, s] = np.bincount(idx, F[m, s], minlength=D)
    with np.errstate(invalid='ignore', divide='ignore'):
        I = EFb / Eb[..., None]                                   # load-weighted mean factor in block
        Iu = Fb / nb[..., None]                                    # unweighted (block with zero load)
    I = np.where(Eb[..., None] > 0, I, Iu[None])
    Ed = Eb.sum(2)                                                 # P x D
    dmonth = np.zeros(D, int)
    for dd, mm in zip(day, month): dmonth[dd] = mm
    out = np.zeros((P, 13, len(OPTS), S)); capped = 0
    for j, (a, b) in enumerate(OPTS):
        ok = (nb[:, a] > 0) & (nb[:, b] > 0)                       # both blocks have retained hours that day
        mshift = np.minimum(0.1 * Ed, 0.9 * Eb[:, :, a])
        capped += int(((0.1 * Ed > 0.9 * Eb[:, :, a]) & ok[None]).sum())
        contrib = mshift[..., None] * (I[:, :, a, :] - I[:, :, b, :])
        contrib[:, ~ok, :] = 0
        contrib = np.nan_to_num(contrib)
        out[:, 0, j, :] = contrib.sum(1)
        for mm in range(1, 13):
            out[:, mm, j, :] = contrib[:, dmonth == mm, :].sum(1)
    return out, capped


def rank_stats(x, y):
    t = kendalltau(x, y).statistic
    flip = np.mean(np.sign(x) != np.sign(y))
    best = int(np.argmax(x) == np.argmax(y))
    return t, flip, best


def boot_ci(v, rng):
    v = np.asarray(v, float); n = len(v)
    idx = rng.integers(0, n, (NB, n))
    med = np.median(v[idx], axis=1)
    return np.median(v), np.percentile(med, 2.5), np.percentile(med, 97.5)


def main(tag=''):
    fac = pd.read_parquet(DATA / 'factors_2022.parquet')
    prof = pd.read_parquet(DATA / 'profiles_2022.parquet')
    sel = pd.read_csv(S0 / 'profiles_selected.csv')
    bas = [b for b in pd.read_csv(S0 / 'ba_final.csv').ba]
    srcs = HOURLY + [e for e in EXTRA if e in fac.source.unique()]
    s4 = pd.read_csv(DATA / 'egrid_fuel_rates.csv').set_index('ba')
    rng = np.random.default_rng(SEED)
    rows_d1, rows_d2, rows_miss, rows_zone, rows_cc = [], [], [], [], []
    for ba in bas:
        F = fac[fac.ba == ba].pivot(index='t_utc', columns='source', values='f')
        pr = prof[prof.ba == ba].pivot(index='t_utc', columns='pid', values='load')
        F = F.reindex(pr.index)
        miss_any = F[HOURLY].isna().any(axis=1)
        rows_miss.append({'ba': ba, 'hours': len(F), 'dropped': int(miss_any.sum()), 'drop_share': miss_any.mean(),
                          **{f'miss_{s}': int(F[s].isna().sum()) for s in srcs}})
        F = F[~miss_any]; pr = pr.loc[F.index]
        Fm = F[srcs].to_numpy(float)
        # extra sources missing where core present -> fill not allowed: track
        L = pr.to_numpy(float).T; L = L / L.sum(1, keepdims=True)          # 1 MWh per profile
        E = L @ np.nan_to_num(Fm)                                           # kg per MWh-year
        si = {s: i for i, s in enumerate(srcs)}
        core_i = [si[s] for s in CORE]
        D1 = d1(E, core_i)
        D1n = d1(E, [si['S1'], si['S2'], si['S3n']])
        gen = np.abs(E[:, si['S2']] - E[:, si['S3r']]) / E[:, [si['S2'], si['S3r']]].mean(1)
        res = np.abs(E[:, si['S2']] - E[:, si['S3o']]) / E[:, [si['S2'], si['S3o']]].mean(1)
        cons_gen = np.abs(E[:, si['S1']] - E[:, si['S2']]) / E[:, [si['S1'], si['S2']]].mean(1)
        for p in range(L.shape[0]):
            r = {'ba': ba, 'pid': p, 'btype': sel.btype[p], 'D1_core': D1[p], 'D1_S3n': D1n[p], 'D1_gen_S2_S3r': gen[p],
                 'D1_resid_S2_S3o': res[p], 'D1_S1_S2': cons_gen[p]}
            for s in srcs: r['E_' + s] = E[p, si[s]]
            r['E_S4_ba'] = s4.loc[ba, 'egrid_ba_c2erta_lb'] * LB2KG
            r['E_S4_sr'] = s4.loc[ba, 'egrid_sr_c2erta_lb'] * LB2KG
            for s in CORE: r[f'rel_{s}_vs_S4ba'] = E[p, si[s]] / r['E_S4_ba'] - 1
            rows_d1.append(r)
        # flat-load cross-check + aux
        flat = np.full((1, len(F)), 1.0 / len(F)); Ef = flat @ np.nan_to_num(Fm)
        rows_cc.append({'ba': ba, 'check': 'flat_E_equals_mean_factor', 'max_rel_err': float(np.max(np.abs(Ef[0] / np.nanmean(Fm, 0) - 1))),
                        'D1_flat_core': float(d1(Ef, core_i)[0])})
        perm = core_i[::-1]
        rows_cc.append({'ba': ba, 'check': 'D1_invariant_to_order', 'max_rel_err': float(np.max(np.abs(d1(E, perm) - D1)))})
        rows_cc.append({'ba': ba, 'check': 'identical_sources_D1_zero', 'max_rel_err': float(np.max(d1(E, [si['S2'], si['S2']])))})
        # D2
        lt = pd.DatetimeIndex(F.index).tz_localize('UTC').tz_convert(TZ[ba])
        dates = lt.normalize().tz_localize(None)
        day = pd.factorize(dates)[0]; blk = lt.hour.values // 4; month = lt.month.values
        dE, capped = shift_delta(L, np.nan_to_num(Fm), day, blk, month)
        tau_id = []
        for p in range(L.shape[0]):
            for per in range(13):
                rec = {'ba': ba, 'pid': p, 'period': 'year' if per == 0 else f'm{per:02d}'}
                taus = []
                for s, t in PAIRS:
                    tt, fl, be = rank_stats(dE[p, per, :, si[s]], dE[p, per, :, si[t]])
                    rec[f'tau_{s}_{t}'] = tt; rec[f'flip_{s}_{t}'] = fl; rec[f'best_{s}_{t}'] = be
                    if (s, t) in CORE_PAIRS: taus.append((tt, fl, be))
                rec['tau_min_core'] = min(x[0] for x in taus)
                rec['flip_max_core'] = max(x[1] for x in taus)
                rec['best_all_core'] = int(all(x[2] for x in taus))
                if per == 0:
                    for j, (a, b) in enumerate(OPTS):
                        for s in CORE + ['S3o']: rec[f'dE_{s}_{a}to{b}'] = dE[p, 0, j, si[s]]
                    tid = rank_stats(dE[p, 0, :, si['S2']], dE[p, 0, :, si['S2']])
                    tau_id.append(tid[0])
                rows_d2.append(rec)
        rows_cc.append({'ba': ba, 'check': 'identical_sources_tau_one', 'max_rel_err': float(np.max(np.abs(np.array(tau_id) - 1)))})
        rows_cc.append({'ba': ba, 'check': 'shift_capped_day_options', 'max_rel_err': float(capped)})
        # zone hours
        z = F[srcs].copy(); z['month'] = month; z['hour'] = lt.hour.values
        g = z.groupby(['month', 'hour'])[CORE].mean()
        zr = (g.max(axis=1) - g.min(axis=1)) / g.mean(axis=1)
        zz = g.add_prefix('mean_').assign(range_rel_core=zr, flag_gt10=(zr > 0.10).astype(int), ba=ba).reset_index()
        rows_zone.append(zz)
        print(ba, 'done', file=sys.stderr)
    d1df = pd.DataFrame(rows_d1); d2df = pd.DataFrame(rows_d2)
    d1df.to_csv(S0 / f'd1_scope2{tag}.csv', index=False)
    d2df.to_csv(S0 / f'd2_ranking{tag}.csv', index=False)
    pd.DataFrame(rows_miss).to_csv(S0 / f'missing_hours_by_ba{tag}.csv', index=False)
    pd.concat(rows_zone).to_csv(S0 / f'zone_hours{tag}.csv', index=False)
    pd.DataFrame(rows_cc).to_csv(S0 / f'crosscheck{tag}.csv', index=False)
    # summaries with bootstrap (order fixed: ba order, then metric order)
    summ, dec, s2 = [], [], []
    for ba in bas:
        a = d1df[d1df.ba == ba]; b = d2df[(d2df.ba == ba) & (d2df.period == 'year')]; bm = d2df[(d2df.ba == ba) & (d2df.period != 'year')]
        m, lo, hi = boot_ci(a.D1_core, rng)
        tm, tlo, thi = boot_ci(b.tau_min_core, rng)
        gm, glo, ghi = boot_ci(a.D1_gen_S2_S3r, rng)
        rm, rlo, rhi = boot_ci(a.D1_resid_S2_S3o, rng)
        trm, trlo, trhi = boot_ci(b['tau_S2_S3o'], rng)
        tgm, tglo, tghi = boot_ci(b['tau_S2_S3r'], rng)
        summ.append({'ba': ba, 'D1_med': m, 'D1_lo': lo, 'D1_hi': hi, 'D1_p5': a.D1_core.quantile(.05), 'D1_p95': a.D1_core.quantile(.95),
                     'tau_min_med': tm, 'tau_min_lo': tlo, 'tau_min_hi': thi,
                     **{f'tau_{s}_{t}_med': b[f'tau_{s}_{t}'].median() for s, t in PAIRS},
                     'flip_max_core_mean': b.flip_max_core.mean(), 'best_all_core_share': b.best_all_core.mean(),
                     'tau_min_month_med': bm.tau_min_core.median(), 'flip_max_core_month_mean': bm.flip_max_core.mean(),
                     'best_all_core_month_share': bm.best_all_core.mean(),
                     'D1_S3n_med': a.D1_S3n.median(), 'D1_S1_S2_med': a.D1_S1_S2.median(),
                     **{f'rel_{s}_vs_S4ba_med': a[f'rel_{s}_vs_S4ba'].median() for s in CORE},
                     'K1_cond': (hi < 0.05) and (tlo > 0.9)})
        dec.append({'ba': ba, 'D1_core_med': m, 'D1_gen_med': gm, 'D1_gen_lo': glo, 'D1_gen_hi': ghi,
                    'D1_resid_med': rm, 'D1_resid_lo': rlo, 'D1_resid_hi': rhi,
                    'part_cons_vs_gen': m - gm, 'part_fuel_factor': gm - rm, 'part_residual': rm,
                    'tau_gen_med': tgm, 'tau_gen_lo': tglo, 'tau_resid_med': trm, 'tau_resid_lo': trlo, 'tau_resid_hi': trhi,
                    'K2_cond': (rm < 0.02) and (trm > 0.95)})
    summ = pd.DataFrame(summ); dec = pd.DataFrame(dec)
    imp = pd.read_csv(S0 / 'ba_import_ratio.csv').set_index('ba')
    summ['net_import_ratio'] = summ.ba.map(imp.net_import_ratio)
    summ.to_csv(S0 / f'd1_summary_by_ba{tag}.csv', index=False)
    dec.to_csv(S0 / f'd1_decomposition{tag}.csv', index=False)
    d2s = summ[['ba', 'tau_min_med', 'tau_min_lo', 'tau_min_hi'] + [c for c in summ.columns if c.startswith('tau_S') or 'flip' in c or 'best' in c]]
    d2s.to_csv(S0 / f'd2_summary_by_ba{tag}.csv', index=False)
    # aux
    aux = d1df.groupby('btype')[['D1_core']].median().rename(columns={'D1_core': 'D1_med'}).reset_index().assign(kind='btype')
    rho = spearmanr(summ.D1_med, summ.net_import_ratio)
    aux = pd.concat([aux, pd.DataFrame([{'kind': 'spearman_D1med_vs_netimport', 'btype': '', 'D1_med': rho.statistic, 'p': rho.pvalue}])])
    aux.to_csv(S0 / f'd1_aux{tag}.csv', index=False)
    n_k1 = int((~summ.K1_cond).sum())
    verdict = 'BO (K1)' if n_k1 == 0 else ('THU HEP (K1: chi %d BA vuot)' % n_k1 if n_k1 <= 2 else 'khong cham K1 (%d BA vuot)' % n_k1)
    k2 = 'THU HEP (K2)' if dec.K2_cond.all() else 'khong cham K2 (%d BA co phan du >= nguong)' % int((~dec.K2_cond).sum())
    print(summ[['ba', 'D1_med', 'D1_lo', 'D1_hi', 'tau_min_med', 'tau_min_lo', 'flip_max_core_mean', 'best_all_core_share', 'net_import_ratio']].round(3).to_string())
    print(dec.round(3).to_string())
    print('K1:', verdict, '| K2:', k2)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
