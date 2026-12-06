"""P2 Viec 4 (secondary, descriptive; PREREG s6): S7 (EIA hourly CO2) vs OGE CO2 versions and vs the core CO2e range (old gate G4).
BA-years: valid confirmation BA-years (P2/exclusions.csv) + the 10 S0 BAs x 2019-2022 (discovery hours; set = 'discovery').
S7g = 'CO2 Emissions Intensity for Generated Electricity' (lb/kWh) x 453.59237 = kg CO2/MWh ; S7c = '... Consumed Electricity'.
OGE CO2 versions: S2co2 = generated_co2_rate_lb_per_mwh_for_electricity_adjusted (fuel_category total), S1co2 = consumed_co2_rate_..._adjusted.
CO2e/CO2 ratio (for placing S7 in the CO2e core range) = OGE annual co2e_mass / co2_mass for electricity (adjusted), total, same BA-year.
Usage: python p2_s7_compare.py [tag]"""
import sys, zipfile
import numpy as np, pandas as pd
import common
from common import ROOT, DATA, CORE, LB2KG, TZ, BAS as S0BAS
from p0_pilot import gshift, UP
import p1_analysis as pa
from p1_analysis import prep, mh_profile, rms, cs_stats
from p2_analysis import set_tz, scope, wcsv, load_conf, UNSEEN, ALLY, P2
from p2_download import access

LBKWH2KG = 453.59237


def oge_co2(year, ba, z):
    ca = pd.read_csv(z.open(f'carbon_accounting/hourly/us_units/{ba}.csv'), usecols=['datetime_utc', 'consumed_co2_rate_lb_per_mwh_for_electricity_adjusted'])
    ps = pd.read_csv(z.open(f'power_sector_data/hourly/us_units/{ba}.csv'),
                     usecols=['datetime_utc', 'fuel_category', 'generated_co2_rate_lb_per_mwh_for_electricity_adjusted', 'co2_mass_lb_for_electricity_adjusted', 'co2e_mass_lb_for_electricity_adjusted'])
    ps = ps[ps.fuel_category == 'total']
    for d in (ca, ps): d['t_utc'] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_localize(None)
    o = pd.DataFrame({'S1co2': ca.set_index('t_utc').consumed_co2_rate_lb_per_mwh_for_electricity_adjusted * LB2KG})
    o = o.join(pd.DataFrame({'S2co2': ps.set_index('t_utc').generated_co2_rate_lb_per_mwh_for_electricity_adjusted * LB2KG}), how='outer')
    lm = pd.DatetimeIndex(ps.t_utc).tz_localize('UTC').tz_convert(TZ[ba]).year == year
    ratio = float(ps.co2e_mass_lb_for_electricity_adjusted[lm].sum() / ps.co2_mass_lb_for_electricity_adjusted[lm].sum())
    return o, ratio


def main(tag=''):
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    ex = pd.read_csv(P2 / 'exclusions.csv', comment='#')
    units = [(r.set, r.ba, r.year) for r in ex[~ex.excluded].itertuples()] + [('discovery', b, y) for b in S0BAS for y in (2019, 2020, 2021, 2022)]
    fac, prof, _, _, _, _, _ = load_conf()
    fd = pd.read_parquet(DATA / 'factors_2019_2022.parquet'); pdd = pd.read_parquet(DATA / 'profiles_2019_2022.parquet')
    fac = pd.concat([fac, fd]); prof = pd.concat([prof, pdd])
    R = []; zs = {}
    for st, ba, year in sorted(units, key=lambda u: (u[2], u[1])):
        p7 = DATA / 's7' / f'{ba}.parquet'
        if not p7.exists(): R.append({'set': st, 'ba': ba, 'year': year, 'status': 'S7 file missing'}); continue
        s7 = pd.read_parquet(p7).drop_duplicates('t_utc').set_index('t_utc')
        if year not in zs:
            access('open', DATA / f'results_{year}.zip', 'S7 compare: CO2 (not CO2e) columns'); zs[year] = zipfile.ZipFile(DATA / f'results_{year}.zip')
        oc, ratio = oge_co2(year, ba, zs[year])
        F, L, lt, day, _ = prep(ba, year, fac, prof)
        X = F[CORE].copy()
        X['S7g'] = s7['CO2 Emissions Intensity for Generated Electricity'].reindex(F.index) * LBKWH2KG
        X['S7c'] = s7['CO2 Emissions Intensity for Consumed Electricity'].reindex(F.index) * LBKWH2KG
        X = X.join(oc.reindex(F.index))
        ok = X[['S7g', 'S7c']].notna().all(axis=1) & np.isfinite(X[['S7g', 'S7c']]).all(axis=1)
        r = {'set': st, 'ba': ba, 'year': year, 'status': 'ok', 'hours_mask': len(F), 'hours_S7': int(ok.sum()), 'co2e_co2_ratio': ratio}
        if ok.mean() < 0.95:
            r['status'] = 'S7 coverage < 95 % of masked hours'; R.append(r); continue
        X = X[ok]; Lk = L[:, ok.to_numpy()]; Lk = Lk / Lk.sum(1, keepdims=True)
        ltk = lt[ok.to_numpy()]; dk = pd.factorize(ltk.normalize().tz_localize(None))[0]; hk = ltk.hour.values
        mu = X.mean()
        r.update({f'mu_{c}': float(mu[c]) for c in X.columns})
        r['S7g_vs_S2co2'] = mu.S7g / mu.S2co2 - 1; r['S7c_vs_S1co2'] = mu.S7c / mu.S1co2 - 1
        r['corr_S7g_S2co2'] = float(np.corrcoef(X.S7g, X.S2co2)[0, 1]); r['corr_S7c_S1co2'] = float(np.corrcoef(X.S7c, X.S1co2)[0, 1])
        core = mu[CORE].to_numpy()
        for s in ('S7g', 'S7c'):
            v = mu[s] * ratio
            r[f'{s}_e_mu'] = v; r[f'{s}_in_core_range_mu'] = bool(core.min() <= v <= core.max())
            r[f'{s}_rel_to_core_mean'] = v / core.mean() - 1
            r[f'{s}_nearest_core_mu'] = CORE[int(np.argmin(np.abs(core - v)))]
        Z = X[CORE + ['S7g', 'S7c']].to_numpy(float); Pm = mh_profile(Z / Z.mean(0), ltk)
        T3 = max(rms(Pm[:, a] - Pm[:, b]) for a, b in UP)
        for j, s in ((3, 'S7g'), (4, 'S7c')):
            d = {c: rms(Pm[:, j] - Pm[:, i]) for i, c in enumerate(CORE)}
            r[f'{s}_nearest_core_profile'] = min(d, key=d.get); r[f'{s}_rms_to_nearest'] = min(d.values())
            inside = (Pm[:, j] >= Pm[:, :3].min(1)) & (Pm[:, j] <= Pm[:, :3].max(1)); r[f'{s}_share_cells_in_core_band'] = float(inside.mean())
            r[f'T_core_plus_{s}'] = max(T3, max(d.values()))
        r['T_core'] = T3
        # L and CS (BDG2, 4 h, 10 %, thr 10 %) with S7g (CO2e-scaled) added to the core
        C3 = X[CORE].to_numpy(float); C4 = np.column_stack([C3, X.S7g.to_numpy() * ratio])
        for nm, C in (('core', C3), ('core_plus_S7g', C4)):
            m_ = C.mean(0); r[f'L_{nm}'] = float((m_.max() - m_.min()) / m_.mean())
            dE, _, _ = gshift(Lk, C, dk, hk, 4, 0.10); r[f'CS_med_4h_{nm}'] = cs_stats(dE, 0.10, (Lk @ C).mean(1))['CS_med']
        R.append(r)
        print(st, ba, year, file=sys.stderr, flush=True)
    wcsv(pd.DataFrame(R), 'secondary_s7', tag)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
