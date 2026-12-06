"""B2 part 2: OGE S1/S2 (+unadjusted sensitivity), OGE fuel rates -> S3o, merge -> factors_2022.parquet,
factor_summary.csv, reproducibility gate, sources.csv rows for OGE. Reads only needed members of results_2022.zip."""
import zipfile, itertools, hashlib
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from common import *
from b2_eia_egrid import FUELS, KEY

ZIP = DATA / 'results_2022.zip'
# OGE fuel_category -> EIA-930 fuel column group
OGE2EIA = {'coal': 'Coal', 'natural_gas': 'Natural Gas', 'petroleum': 'All Petroleum Products',
           'nuclear': 'Nuclear', 'hydro': 'Hydropower and Pumped Storage', 'solar': 'Solar', 'wind': 'Wind'}


def oge_ba(z, ba):
    ca = pd.read_csv(z.open(f'carbon_accounting/hourly/us_units/{ba}.csv'))
    ps = pd.read_csv(z.open(f'power_sector_data/hourly/us_units/{ba}.csv'))
    for d in (ca, ps):
        d['t_utc'] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_localize(None)
    return ca, ps


def main():
    z = zipfile.ZipFile(ZIP)
    names = set(z.namelist())
    s3 = pd.read_parquet(DATA / 's3_eia_factors.parquet')
    eg = pd.read_csv(DATA / 'egrid_fuel_rates.csv').set_index('ba')
    final, swaps, recs, gate, fuelrates, cats = [], [], [], [], [], set()
    cand = BAS + RESERVE
    for ba in BAS:
        ok = all(f'{p}/hourly/us_units/{ba}.csv' in names for p in ['carbon_accounting', 'power_sector_data']) and ba in set(s3.ba)
        if ok: final.append(ba)
        else: swaps.append(ba)
    for r in RESERVE:
        if len(final) >= 10: break
        if all(f'{p}/hourly/us_units/{r}.csv' in names for p in ['carbon_accounting', 'power_sector_data']) and r in set(s3.ba):
            final.append(r)
    pd.DataFrame({'ba': final}).to_csv(S0 / 'ba_final.csv', index=False)
    print('final BAs', final, 'swapped out', swaps)
    for ba in final:
        ca, ps = oge_ba(z, ba)
        cats |= set(ps.fuel_category.unique())
        tot = ps[ps.fuel_category == 'total'].set_index('t_utc')
        c = ca.set_index('t_utc')
        f = pd.DataFrame(index=c.index.union(tot.index))
        f['S1'] = c['consumed_co2e_rate_lb_per_mwh_for_electricity_adjusted'] * LB2KG
        f['S1u'] = c['consumed_co2e_rate_lb_per_mwh_for_electricity'] * LB2KG
        f['S2'] = tot['generated_co2e_rate_lb_per_mwh_for_electricity_adjusted'] * LB2KG
        f['S2u'] = tot['generated_co2e_rate_lb_per_mwh_for_electricity'] * LB2KG
        # gate: generation-weighted annual S2 (local-year file) vs eGRID BA
        g = tot['net_generation_mwh']; e = tot['co2e_mass_lb_for_electricity_adjusted']
        ann = e.sum() / g.sum() * LB2KG
        s3b = s3[s3.ba == ba]
        s3w = (s3b.S3r * s3b.gen_total_mw).sum() / s3b.gen_total_mw[s3b.S3r.notna()].sum()
        egba = eg.loc[ba, 'egrid_ba_c2erta_lb'] * LB2KG
        gate.append({'ba': ba, 'S2_genweighted_kg': ann, 'eGRID_BA_kg': egba, 'rel_diff': ann / egba - 1,
                     'pass_10pct': abs(ann / egba - 1) <= 0.10, 'OGE_gen_TWh': g.sum() / 1e6,
                     'eGRID_gen_TWh': eg.loc[ba, 'egrid_ba_ngen_mwh'] / 1e6, 'EIA930_gen_TWh': s3b.gen_total_mw.sum() / 1e6,
                     'S3r_genweighted_kg': s3w, 'S3r_rel_eGRID': s3w / egba - 1})
        # OGE annual fuel-specific generated CO2e rate for this BA -> S3o
        fr = {}
        byf = ps[ps.fuel_category != 'total'].groupby('fuel_category')[['net_generation_mwh', 'co2e_mass_lb_for_electricity_adjusted']].sum()
        for cat, row in byf.iterrows():
            fr[cat] = row.co2e_mass_lb_for_electricity_adjusted / row.net_generation_mwh * LB2KG if row.net_generation_mwh > 0 else np.nan
        fossil = byf.loc[[k for k in ['coal', 'natural_gas', 'petroleum'] if k in byf.index]].sum()
        fr_fossil = fossil.co2e_mass_lb_for_electricity_adjusted / fossil.net_generation_mwh * LB2KG
        oth = byf.loc[[k for k in byf.index if k not in OGE2EIA]].sum()
        fr_other = oth.co2e_mass_lb_for_electricity_adjusted / oth.net_generation_mwh * LB2KG if oth.net_generation_mwh > 0 else 0.0
        efmap = {}
        for fu in FUELS:
            k = [o for o, e2 in OGE2EIA.items() if e2 == fu]
            if fu == 'Other Fuel Sources': efmap[fu] = fr_other
            elif fu == 'Unknown Fuel Sources': efmap[fu] = fr_fossil
            else:
                v = fr.get(k[0], np.nan)
                efmap[fu] = v if np.isfinite(v) else (fr_fossil if KEY[fu] in ('coal', 'gas', 'oil') else 0.0)
        fuelrates.append({'ba': ba, **{f'oge_{KEY[k]}_{k.split()[0].lower()}': v for k, v in efmap.items()},
                          'other_categories': ';'.join(k for k in byf.index if k not in OGE2EIA)})
        G = np.column_stack([s3b['gen_' + KEY[fu] + '_' + fu.split()[0].lower()].to_numpy() for fu in FUELS])
        ef = np.array([efmap[fu] for fu in FUELS])
        with np.errstate(invalid='ignore', divide='ignore'):
            s3o = (G * ef).sum(1) / G.sum(1)
        s3o[np.isnan(s3b.S3r.to_numpy())] = np.nan
        s3f = s3b.set_index('t_utc')[['S3r', 'S3n', 'S3r_otherfossil', 'S3n_otherfossil']].rename(
            columns={'S3r_otherfossil': 'S3r_of', 'S3n_otherfossil': 'S3n_of'})
        s3f['S3o'] = s3o
        f = f.join(s3f, how='outer')
        f = f.reset_index().rename(columns={'index': 't_utc'}).melt(id_vars='t_utc', var_name='source', value_name='f')
        f['ba'] = ba
        recs.append(f)
    fac = pd.concat(recs, ignore_index=True)
    fac.to_parquet(DATA / 'factors_2022.parquet')
    pd.DataFrame(gate).to_csv(S0 / 'gate_reproducibility.csv', index=False)
    pd.DataFrame(fuelrates).to_csv(S0 / 'oge_fuel_rates_S3o.csv', index=False)
    print('OGE fuel categories:', sorted(cats))
    # factor_summary on the common hour set (hours of each BA's local 2022 present in all hourly sources)
    prof = pd.read_parquet(DATA / 'profiles_2022.parquet', columns=['ba', 't_utc', 'pid'])
    rows = []
    for ba in final:
        hrs = prof[(prof.ba == ba) & (prof.pid == 0)].t_utc
        F = fac[fac.ba == ba].pivot(index='t_utc', columns='source', values='f').reindex(hrs)
        for s in F.columns:
            v = F[s].dropna()
            rows.append({'ba': ba, 'source': s, 'pair': '', 'n_valid': len(v), 'mean': v.mean(), 'p5': v.quantile(.05),
                         'p50': v.median(), 'p95': v.quantile(.95)})
        Fc = F[HOURLY].dropna()
        for a, b in itertools.combinations(HOURLY, 2):
            rows.append({'ba': ba, 'source': '', 'pair': f'{a}~{b}', 'n_valid': len(Fc), 'pearson': Fc[a].corr(Fc[b]),
                         'spearman': spearmanr(Fc[a], Fc[b]).statistic, 'mape_b_vs_a': float(np.mean(np.abs(Fc[b] / Fc[a] - 1)))})
    pd.DataFrame(rows).to_csv(S0 / 'factor_summary.csv', index=False)
    print(pd.DataFrame(gate).round(3).to_string())


if __name__ == '__main__':
    main()
