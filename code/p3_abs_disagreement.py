"""P3 Viec 2 — DESCRIPTIVE, added after P2, not pre-registered. Absolute disagreement of load-shifting claims.
For every valid BA-year (discovery 10 BA x 2019-2022; confirmation BA-years with excluded == False in P2/exclusions.csv), blocks 2/4/6 h,
BDG2 (50 profiles) + flat load, shift 10 %, materiality 10 % (same kept options as CS), core sources {S1, S2, S3r}:
  AD_j = max_s dE_js - min_s dE_js  (kg CO2e per MWh-year of load, as dE of p0_pilot.gshift)
  reported as (i) % of annual E (AD_j / core-mean annual E of the profile) and (ii) kg CO2e per MWh of load shifted
  (AD_j / shifted energy of option j, shifted energy = sum over valid days of min(0.1 * daily E, 0.9 * block-a E), same rule as gshift).
Per profile: median over kept options; per BA-year-block-load: median over profiles (flat: one profile).
Check: CS recomputed from the same dE equals P1/e3_claim_spread.csv and P2/conf_e3.csv CS_med (after '%.10g' rounding; <= 1e-10).
Usage: python p3_abs_disagreement.py [tag]"""
import sys
import numpy as np, pandas as pd
from common import ROOT, DATA, CORE, TZ, BAS as S0BAS
from p0_pilot import gshift
import p1_analysis as pa
from p1_analysis import prep, cs_stats
from p2_analysis import set_tz, scope, load_conf, UNSEEN, ALLY

P3 = ROOT / 'P3'
HDR = '# DESCRIPTIVE — added after P2, not pre-registered. O15 P3 Viec 2 (absolute disagreement of load-shifting claims)\n'
BLOCKS = (2, 4, 6)


def wcsv(df, name, tag=''):
    with open(P3 / f'{name}{tag}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def shifted_energy(L, day, hour, bh, frac):
    """MWh shifted per profile and option (same cap rule and valid-day rule as p0_pilot.gshift)."""
    nbk = 24 // bh; blk = hour // bh; P = L.shape[0]; D = day.max() + 1
    Eb = np.zeros((P, D, nbk)); nb = np.zeros((D, nbk))
    for k in range(nbk):
        m = blk == k; idx = day[m]
        for p in range(P): Eb[p, :, k] = np.bincount(idx, L[p, m], minlength=D)
        nb[:, k] = np.bincount(idx, minlength=D)
    Ed = Eb.sum(2); opts = [(a, b) for a in range(nbk) for b in range(nbk) if a != b]
    out = np.zeros((P, len(opts)))
    for j, (a, b) in enumerate(opts):
        ok = (nb[:, a] > 0) & (nb[:, b] > 0)
        ms = np.minimum(frac * Ed, 0.9 * Eb[:, :, a]); ms[:, ~ok] = 0
        out[:, j] = ms.sum(1)
    return out, opts


def one(st, ba, year, fac, prof, rows, ck):
    F, L, lt, day, _ = prep(ba, year, fac, prof)
    hour = lt.hour.values; Fc = F[CORE].to_numpy(float); H = len(F)
    flat = np.full((1, H), 1.0 / H)
    for load, LL in (('bdg2', L), ('flat', flat)):
        Ec = (LL @ Fc).mean(1)
        for bh in BLOCKS:
            dE, opts, _ = gshift(LL, Fc, day, hour, bh, 0.10)
            sh, opts2 = shifted_energy(LL, day, hour, bh, 0.10); assert opts2 == opts
            ad_pct, ad_kgmwh, ad_kg, cs_chk = [], [], [], []
            for p in range(dE.shape[0]):
                X = dE[p]; m = np.abs(X).mean(1); keep = m >= 0.10 * m.max()
                ad = X.max(1) - X.min(1)
                ad_kg.append(np.median(ad[keep])); ad_pct.append(np.median(ad[keep] / Ec[p]))
                with np.errstate(invalid='ignore', divide='ignore'):
                    ad_kgmwh.append(np.median(ad[keep] / sh[p, keep]))
            st_ = cs_stats(dE, 0.10, Ec)
            rows.append({'set': st, 'ba': ba, 'year': year, 'load': load, 'block_h': bh,
                         'AD_pctE_med': float(np.median(ad_pct)), 'AD_pctE_q25': float(np.quantile(ad_pct, .25)), 'AD_pctE_q75': float(np.quantile(ad_pct, .75)),
                         'AD_kg_per_MWh_shifted_med': float(np.median(ad_kgmwh)), 'AD_kg_per_MWh_shifted_q25': float(np.quantile(ad_kgmwh, .25)),
                         'AD_kg_per_MWh_shifted_q75': float(np.quantile(ad_kgmwh, .75)), 'AD_kg_per_MWhyr_med': float(np.median(ad_kg)),
                         'E_core_kg_per_MWhyr_med': float(np.median(Ec)), 'CS_med_recomputed': st_['CS_med'],
                         'benefit_best_pct_E': st_['benefit_best_pct_E']})


def main(tag=''):
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    ex = pd.read_csv(ROOT / 'P2' / 'exclusions.csv', comment='#')
    fac, prof, _, _, _, _, _ = load_conf()
    fac = pd.concat([fac, pd.read_parquet(DATA / 'factors_2019_2022.parquet')]); prof = pd.concat([prof, pd.read_parquet(DATA / 'profiles_2019_2022.parquet')])
    units = [('discovery', b, y) for y in (2019, 2020, 2021, 2022) for b in S0BAS] + [(r.set, r.ba, r.year) for r in ex[~ex.excluded].itertuples()]
    rows, ck = [], []
    for st, ba, year in units:
        one(st, ba, year, fac, prof, rows, ck); print(st, ba, year, file=sys.stderr, flush=True)
    d = pd.DataFrame(rows)
    # check CS vs P1 / P2 (CSV values are '%.10g')
    r10 = np.vectorize(lambda v: float('%.10g' % v))
    e1 = pd.read_csv(ROOT / 'P1' / 'e3_claim_spread.csv', comment='#'); e2 = pd.read_csv(ROOT / 'P2' / 'conf_e3.csv', comment='#')
    ref = pd.concat([e1, e2]); ref = ref[(ref['shift'] == 0.10) & (ref.threshold == 0.10) & ref.load.isin(['bdg2', 'flat'])]
    m = d.merge(ref[['ba', 'year', 'load', 'block_h', 'CS_med']], on=['ba', 'year', 'load', 'block_h'], how='left')
    dev = np.abs(r10(m.CS_med_recomputed.to_numpy()) - m.CS_med.to_numpy())
    h1a = pd.read_csv(ROOT / 'P2' / 'h1_a.csv', comment='#')
    ma = d[(d.set == 'a') & (d.load == 'bdg2')].pivot(index='ba', columns='block_h', values='CS_med_recomputed')
    dev_a = max(float(np.max(np.abs(r10(ma.loc[h1a.ba, b].to_numpy()) - h1a[f'CS_med_{b}h'].to_numpy()))) for b in BLOCKS)
    chk = pd.DataFrame([{'check': 'CS_recomputed_vs_P1_e3_and_P2_conf_e3 (rounded %.10g)', 'n': int(len(m)), 'n_unmatched': int(m.CS_med.isna().sum()),
                         'max_abs_dev': float(np.nanmax(dev)), 'pass_1e-10': bool(np.nanmax(dev) <= 1e-10 and m.CS_med.notna().all())},
                        {'check': 'CS_recomputed_vs_P2_h1_a (rounded %.10g)', 'n': int(len(h1a)), 'n_unmatched': 0, 'max_abs_dev': dev_a, 'pass_1e-10': bool(dev_a <= 1e-10)}])
    wcsv(d, 'abs_disagreement', tag); wcsv(chk, 'abs_disagreement_checks', tag)
    # summary: by set and by BA (BDG2, 4 h primary; all blocks kept)
    S = []
    for (st, load, bh), g in d.assign(set=d.set.where(d.set == 'discovery', 'confirm_' + d.set)).groupby(['set', 'load', 'block_h']):
        S.append({'level': 'set', 'key': st, 'load': load, 'block_h': bh, 'n_ba_years': len(g),
                  'AD_pctE_med': g.AD_pctE_med.median(), 'AD_pctE_q25': g.AD_pctE_med.quantile(.25), 'AD_pctE_q75': g.AD_pctE_med.quantile(.75),
                  'AD_kgMWhs_med': g.AD_kg_per_MWh_shifted_med.median(), 'AD_kgMWhs_q25': g.AD_kg_per_MWh_shifted_med.quantile(.25),
                  'AD_kgMWhs_q75': g.AD_kg_per_MWh_shifted_med.quantile(.75), 'CS_med_med': g.CS_med_recomputed.median()})
    for (ba, load, bh), g in d.groupby(['ba', 'load', 'block_h']):
        S.append({'level': 'ba', 'key': ba, 'set': g.set.iloc[0] if g.set.nunique() == 1 else 'discovery+a', 'load': load, 'block_h': bh, 'n_ba_years': len(g),
                  'AD_pctE_med': g.AD_pctE_med.median(), 'AD_pctE_q25': g.AD_pctE_med.quantile(.25), 'AD_pctE_q75': g.AD_pctE_med.quantile(.75),
                  'AD_kgMWhs_med': g.AD_kg_per_MWh_shifted_med.median(), 'AD_kgMWhs_q25': g.AD_kg_per_MWh_shifted_med.quantile(.25),
                  'AD_kgMWhs_q75': g.AD_kg_per_MWh_shifted_med.quantile(.75), 'CS_med_med': g.CS_med_recomputed.median(),
                  'benefit_best_pct_E_med': g.benefit_best_pct_E.median()})
    wcsv(pd.DataFrame(S), 'abs_disagreement_summary', tag); print(chk.to_string())


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
