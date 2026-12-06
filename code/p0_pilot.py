"""P0 Viec 8 — exploratory pilot tests 1, 2, 4 on S0 data ONLY (factors_2022.parquet, profiles_2022.parquet, 10 S0 BAs, 2022).
Data prep identical to b3_compute.main (drop hours with any HOURLY source missing; profiles normalised to 1 MWh).
 T1 regret + materiality threshold  -> P0/pilot_regret.csv, P0/fig/pilot_regret.png
 T2 level vs timing                  -> P0/pilot_level_timing.csv, P0/fig/pilot_level_timing.png
 T4 design sensitivity               -> P0/pilot_design.csv
 Checks                              -> P0/pilot_checks.csv  (match to s0/d2_summary_by_ba.csv; identical-source regret = 0;
                                        generalised shift == b3_compute.shift_delta at 4 h / 10 %)
Deterministic (no randomness). Usage: python p0_pilot.py [tag]"""
import itertools, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import *
from b3_compute import shift_delta, rank_stats, d1

P0 = ROOT / 'P0'; FIG = P0 / 'fig'
CP = list(itertools.permutations(range(3), 2))      # ordered core pairs (A picks, B scores)
UP = list(itertools.combinations(range(3), 2))      # unordered core pairs


def prep(ba, fac, prof):
    F = fac[fac.ba == ba].pivot(index='t_utc', columns='source', values='f')
    pr = prof[prof.ba == ba].pivot(index='t_utc', columns='pid', values='load')
    F = F.reindex(pr.index)
    F = F[~F[HOURLY].isna().any(axis=1)]; pr = pr.loc[F.index]
    L = pr.to_numpy(float).T; L = L / L.sum(1, keepdims=True)
    lt = pd.DatetimeIndex(F.index).tz_localize('UTC').tz_convert(TZ[ba])
    day = pd.factorize(lt.normalize().tz_localize(None))[0]
    return F, L, lt, day


def gshift(L, F, day, hour, bh, frac):
    """Generalised year-total shift: blocks of bh hours, move frac of daily energy from block a to b (cap 0.9 of block a).
    Same formula as b3_compute.shift_delta. Returns dE[P, n_opts, S] (kg saved per MWh-year profile), opts."""
    nbk = 24 // bh; blk = hour // bh
    P = L.shape[0]; S = F.shape[1]; D = day.max() + 1
    Eb = np.zeros((P, D, nbk)); EFb = np.zeros((P, D, nbk, S)); Fb = np.zeros((D, nbk, S)); nb = np.zeros((D, nbk))
    for k in range(nbk):
        m = blk == k; idx = day[m]
        for p in range(P):
            Eb[p, :, k] = np.bincount(idx, L[p, m], minlength=D)
            for s in range(S):
                EFb[p, :, k, s] = np.bincount(idx, L[p, m] * F[m, s], minlength=D)
        nb[:, k] = np.bincount(idx, minlength=D)
        for s in range(S):
            Fb[:, k, s] = np.bincount(idx, F[m, s], minlength=D)
    with np.errstate(invalid='ignore', divide='ignore'):
        I = EFb / Eb[..., None]; Iu = Fb / nb[..., None]
    I = np.where(Eb[..., None] > 0, I, Iu[None])
    Ed = Eb.sum(2)
    opts = [(a, b) for a in range(nbk) for b in range(nbk) if a != b]
    out = np.zeros((P, len(opts), S)); capped = 0
    for j, (a, b) in enumerate(opts):
        ok = (nb[:, a] > 0) & (nb[:, b] > 0)
        ms = np.minimum(frac * Ed, 0.9 * Eb[:, :, a])
        capped += int(((frac * Ed > 0.9 * Eb[:, :, a]) & ok[None]).sum())
        c = ms[..., None] * (I[:, :, a, :] - I[:, :, b, :]); c[:, ~ok, :] = 0
        out[:, j, :] = np.nan_to_num(c).sum(1)
    return out, opts, capped


def regret(x_pick, y_score):
    j = int(np.argmax(x_pick)); best = y_score.max()
    return (best - y_score[j]) / best if best > 0 else np.nan, best - y_score[j]


def stats(dE, thr=0.0):
    """dE: P x J x 3 (core). Returns per-profile tau_min, flip_max, best_all, regret_max (rel), regret_abs_max, n_kept."""
    rows = []
    for p in range(dE.shape[0]):
        X = dE[p]
        m = np.abs(X).mean(1)
        keep = m >= thr * m.max() if thr > 0 else np.ones(len(m), bool)
        Xk = X[keep]
        r = {'n_kept': int(keep.sum())}
        if keep.sum() >= 3:
            st = [rank_stats(Xk[:, a], Xk[:, b]) for a, b in UP]
            r.update(tau_min=min(s[0] for s in st), flip_max=max(s[1] for s in st), best_all=int(all(s[2] for s in st)))
        else:
            r.update(tau_min=np.nan, flip_max=np.nan, best_all=np.nan)
        rg = [regret(Xk[:, a], Xk[:, b]) for a, b in CP]
        r['regret_max'] = max(g[0] for g in rg); r['regret_abs_max'] = max(g[1] for g in rg)
        rows.append(r)
    return pd.DataFrame(rows)


def main(tag=''):
    fac = pd.read_parquet(DATA / 'factors_2022.parquet'); prof = pd.read_parquet(DATA / 'profiles_2022.parquet')
    bas = list(pd.read_csv(S0 / 'ba_final.csv').ba)
    assert set(bas) <= set(BAS), 'non-S0 BA'                       # validation set must stay unseen
    s0 = pd.read_csv(S0 / 'd2_summary_by_ba.csv').set_index('ba')
    FIG.mkdir(parents=True, exist_ok=True)
    R1, R2, R4, CK = [], [], [], []
    for ba in bas:
        F, L, lt, day = prep(ba, fac, prof)
        assert set(lt.year) == {2022}   # local calendar year 2022 only (UTC spills to 2023-01-01 07:00 = local 2022-12-31)
        Fc = F[CORE].to_numpy(float); hour = lt.hour.values
        # --- check: generalised shift == b3 shift_delta (year period) at 4 h / 10 %
        ref, _ = shift_delta(L, Fc, day, hour // 4, lt.month.values)
        base, opts, _ = gshift(L, Fc, day, hour, 4, 0.10)
        CK.append({'ba': ba, 'check': 'gshift_equals_b3_shift_delta', 'value': float(np.max(np.abs(ref[:, 0] - base)))})
        # --- T1: regret and materiality threshold
        for thr in (0.0, 0.10, 0.25):
            s = stats(base, thr)
            R1.append({'ba': ba, 'threshold': thr, 'n_opts_kept_med': s.n_kept.median(), 'tau_min_med': s.tau_min.median(),
                       'flip_max_mean': s.flip_max.mean(), 'best_all_share': s.best_all.mean(),
                       'regret_med': s.regret_max.median(), 'regret_p90': s.regret_max.quantile(0.9),
                       'share_regret_gt0': (s.regret_max > 1e-12).mean(), 'share_regret_gt10pct': (s.regret_max > 0.10).mean(),
                       'regret_abs_med_kg': s.regret_abs_max.median(), 'best_saving_med_kg': np.median(base.max(1).min(1))})
            if thr == 0:
                CK += [{'ba': ba, 'check': 'tau_min_med_vs_s0', 'value': float(s.tau_min.median() - s0.loc[ba, 'tau_min_med'])},
                       {'ba': ba, 'check': 'flip_max_mean_vs_s0', 'value': float(s.flip_max.mean() - s0.loc[ba, 'flip_max_core_mean'])},
                       {'ba': ba, 'check': 'best_all_share_vs_s0', 'value': float(s.best_all.mean() - s0.loc[ba, 'best_all_core_share'])}]
        same = stats(np.repeat(base[:, :, [1]], 3, axis=2))
        CK.append({'ba': ba, 'check': 'identical_sources_regret_zero', 'value': float(np.nanmax(np.abs(same.regret_max)))})
        # --- T2: level vs timing
        mu = Fc.mean(0); Fn = Fc / mu
        level = float((mu.max() - mu.min()) / mu.mean())
        corr = np.corrcoef(Fc.T); cmin = min(corr[a, b] for a, b in UP)
        rms = max(float(np.sqrt(np.mean((Fn[:, a] - Fn[:, b]) ** 2))) for a, b in UP)
        bn, _, _ = gshift(L, Fn, day, hour, 4, 0.10)
        sn = stats(bn); sr = stats(base)
        R2.append({'ba': ba, 'level_gap_D1flat': level, 'hourly_corr_min': cmin, 'timing_rms_norm_max': rms,
                   'tau_min_med_normalised': sn.tau_min.median(), 'tau_min_med_raw': sr.tau_min.median(),
                   'timing_gap_1_minus_tau': 1 - sn.tau_min.median(), 'regret_med_normalised': sn.regret_max.median(),
                   'regret_med_raw': sr.regret_max.median(), 'D1_core_real_med': float(np.median(d1(L @ Fc, [0, 1, 2])))})
        CK.append({'ba': ba, 'check': 'tau_scale_invariant(normalised-raw)', 'value': float(np.nanmax(np.abs(sn.tau_min - sr.tau_min)))})
        # --- T4: design sensitivity, full grid blocks {2,4,6} h x shift {5,10,20} % x load {real, flat}
        flat = np.full((1, L.shape[1]), 1.0 / L.shape[1])
        for load, LL in (('real', L), ('flat', flat)):
            for bh in (2, 4, 6):
                for frac in (0.05, 0.10, 0.20):
                    dE, op, cap = gshift(LL, Fc, day, hour, bh, frac)
                    s = stats(dE)
                    R4.append({'ba': ba, 'load': load, 'block_h': bh, 'shift': frac, 'n_opts': len(op), 'capped_day_opts': cap,
                               'tau_min_med': s.tau_min.median(), 'flip_max_mean': s.flip_max.mean(),
                               'best_all_share': s.best_all.mean(), 'regret_med': s.regret_max.median()})
        print(ba, 'done', file=sys.stderr)
    r1, r2, r4, ck = map(pd.DataFrame, (R1, R2, R4, CK))
    r1.to_csv(P0 / f'pilot_regret{tag}.csv', index=False); r2.to_csv(P0 / f'pilot_level_timing{tag}.csv', index=False)
    r4.to_csv(P0 / f'pilot_design{tag}.csv', index=False); ck.to_csv(P0 / f'pilot_checks{tag}.csv', index=False)
    if not tag:
        fig, ax = plt.subplots(figsize=(7, 4))
        for thr, mk in ((0.0, 'o'), (0.10, 's'), (0.25, '^')):
            d = r1[r1.threshold == thr]; ax.plot(d.ba, d.regret_med * 100, mk + '-', label=f'threshold {int(thr*100)} %')
        ax.set_ylabel('median max regret across core pairs (%)'); ax.set_title('T1: pick by source A, score by source B (exploratory, 2022)')
        ax.legend(); fig.tight_layout(); fig.savefig(FIG / 'pilot_regret.png', dpi=150); plt.close(fig)
        fig, ax = plt.subplots(figsize=(6, 5))
        ax.scatter(r2.level_gap_D1flat * 100, r2.timing_gap_1_minus_tau)
        for r in r2.itertuples(): ax.annotate(r.ba, (r.level_gap_D1flat * 100, r.timing_gap_1_minus_tau), fontsize=8)
        ax.set_xscale('log'); ax.set_xlabel('level gap: (max-min)/mean of annual means, % (log)')
        ax.set_ylabel('timing gap: 1 - median tau_min (normalised factors)')
        ax.set_title('T2: level vs timing, one point per BA (2022)'); fig.tight_layout(); fig.savefig(FIG / 'pilot_level_timing.png', dpi=150); plt.close(fig)
    print(ck.groupby('check').value.apply(lambda v: np.max(np.abs(v))).to_string())


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
