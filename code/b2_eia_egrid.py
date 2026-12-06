"""B2 part 1: S3r/S3n hourly factors from EIA-930 x eGRID2022 fuel rates; S4 annual; net-import ratio.
Outputs (in _data/O15): eia930_ba.parquet, egrid_fuel_rates.csv, s3_eia_factors.parquet; s0/ba_import_ratio.csv"""
import numpy as np, pandas as pd
from common import *

FUELS = ['Coal', 'Natural Gas', 'Nuclear', 'All Petroleum Products', 'Hydropower and Pumped Storage',
         'Solar', 'Wind', 'Other Fuel Sources', 'Unknown Fuel Sources']
KEY = {'Coal': 'coal', 'Natural Gas': 'gas', 'All Petroleum Products': 'oil', 'Unknown Fuel Sources': 'fossil',
       'Other Fuel Sources': 'other', 'Nuclear': 'zero', 'Hydropower and Pumped Storage': 'zero', 'Solar': 'zero', 'Wind': 'zero'}
ALL_BA = BAS + RESERVE


def load_eia():
    fs = [DATA / 'EIA930_BALANCE_2022_Jan_Jun.csv', DATA / 'EIA930_BALANCE_2022_Jul_Dec.csv']
    cols = ['Balancing Authority', 'UTC Time at End of Hour', 'Demand (MW) (Adjusted)', 'Net Generation (MW) (Adjusted)',
            'Total Interchange (MW) (Adjusted)'] + [f'Net Generation (MW) from {f} (Adjusted)' for f in FUELS]
    d = pd.concat([pd.read_csv(f, usecols=cols, thousands=',', low_memory=False) for f in fs])
    d = d[d['Balancing Authority'].isin(ALL_BA)].copy()
    d['t_utc'] = pd.to_datetime(d['UTC Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p') - pd.Timedelta(hours=1)
    d = d.rename(columns={'Balancing Authority': 'ba'}).drop(columns='UTC Time at End of Hour')
    return d


def egrid_rates():
    x = pd.ExcelFile(DATA / 'egrid2022_data.xlsx')
    ba = pd.read_excel(x, 'BA22', header=1); sr = pd.read_excel(x, 'SRL22', header=1); us = pd.read_excel(x, 'US22', header=1)
    pl = pd.read_excel(x, 'PLNT22', header=1, usecols=['BACODE', 'SUBRGN', 'PLGENACL', 'PLGENAOL', 'PLGENAGS', 'PLGENAOF', 'PLNGENAN'])
    rate_cols = {'coal': 'CC2ERT', 'oil': 'OC2ERT', 'gas': 'GC2ERT', 'fossil': 'FSC2ERT'}
    usr = {k: float(us['US' + v].iloc[0]) for k, v in rate_cols.items()}
    srr = sr.set_index('SUBRGN')[['SR' + v for v in rate_cols.values()]]
    srr.columns = list(rate_cols)
    wcol = {'coal': 'PLGENACL', 'oil': 'PLGENAOL', 'gas': 'PLGENAGS', 'fossil': None}
    rows = []
    for b in ALL_BA:
        p = pl[pl.BACODE == b]
        r = {'ba': b}
        for k in rate_cols:
            r[f'nat_{k}'] = usr[k]
            if k == 'fossil':
                w = p[['PLGENACL', 'PLGENAOL', 'PLGENAGS', 'PLGENAOF']].clip(lower=0).sum(axis=1)
            else:
                w = p[wcol[k]].clip(lower=0)
            g = w.groupby(p.SUBRGN).sum()
            g = g[g > 0]
            if g.empty:  # no gen of that fuel in BA: dominant subregion by total generation
                g = p.PLNGENAN.clip(lower=0).groupby(p.SUBRGN).sum(); g = g[g == g.max()]
            v = srr.loc[g.index, k].astype(float)
            ok = v.notna() & (v > 0)
            r[f'sr_{k}'] = float((v[ok] * g[ok]).sum() / g[ok].sum()) if ok.any() else usr[k]
            r[f'sr_{k}_subregions'] = ';'.join(f'{s}:{g[s]/g.sum():.3f}' for s in g.index)
        bb = ba[ba.BACODE == b]
        r['egrid_ba_c2erta_lb'] = float(bb.BAC2ERTA.iloc[0]) if len(bb) else np.nan
        r['egrid_ba_ngen_mwh'] = float(bb.BANGENAN.iloc[0]) if len(bb) else np.nan
        # subregion annual total rate (generation-weighted over the BA's subregions)
        gt = p.PLNGENAN.clip(lower=0).groupby(p.SUBRGN).sum(); gt = gt[gt > 0]
        srt = sr.set_index('SUBRGN').loc[gt.index, 'SRC2ERTA'].astype(float)
        r['egrid_sr_c2erta_lb'] = float((srt * gt).sum() / gt.sum()) if len(gt) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def build_s3(d, rates):
    out = []
    for b, g in d.groupby('ba'):
        r = rates.set_index('ba').loc[b]
        G = g[[f'Net Generation (MW) from {f} (Adjusted)' for f in FUELS]].to_numpy(float)
        allnan = np.isnan(G).all(axis=1)
        G = np.nan_to_num(G).clip(min=0)
        tot = G.sum(axis=1)
        res = {'ba': b, 't_utc': g.t_utc.to_numpy(), 'gen_total_mw': tot}
        for tag, pref in [('S3r', 'sr_'), ('S3n', 'nat_')]:
            ef = np.array([0.0 if KEY[f] in ('zero', 'other') else r[pref + KEY[f]] for f in FUELS]) * LB2KG
            with np.errstate(invalid='ignore', divide='ignore'):
                v = (G * ef).sum(axis=1) / tot
            v[allnan | (tot <= 0)] = np.nan
            res[tag] = v
            # sensitivity: Other -> fossil rate
            ef2 = np.array([0.0 if KEY[f] == 'zero' else r[pref + ('fossil' if KEY[f] == 'other' else KEY[f])] for f in FUELS]) * LB2KG
            with np.errstate(invalid='ignore', divide='ignore'):
                v2 = (G * ef2).sum(axis=1) / tot
            v2[allnan | (tot <= 0)] = np.nan
            res[tag + '_otherfossil'] = v2
        for f in FUELS:
            res['gen_' + KEY[f] + '_' + f.split()[0].lower()] = G[:, FUELS.index(f)]
        out.append(pd.DataFrame(res))
    return pd.concat(out, ignore_index=True)


if __name__ == '__main__':
    d = load_eia()
    d.to_parquet(DATA / 'eia930_ba.parquet')
    rates = egrid_rates(); rates.to_csv(DATA / 'egrid_fuel_rates.csv', index=False)
    s3 = build_s3(d, rates)
    s3 = s3[(s3.t_utc >= '2021-12-31') & (s3.t_utc < '2023-01-02')]
    s3.to_parquet(DATA / 's3_eia_factors.parquet')
    # net import ratio over local calendar 2022 approximated by UTC 2022
    y = d[(d.t_utc >= '2022-01-01') & (d.t_utc < '2023-01-01')]
    imp = y.groupby('ba').apply(lambda g: pd.Series({
        'demand_mwh': g['Demand (MW) (Adjusted)'].sum(), 'interchange_mwh': g['Total Interchange (MW) (Adjusted)'].sum(),
        'net_import_ratio': -g['Total Interchange (MW) (Adjusted)'].sum() / g['Demand (MW) (Adjusted)'].sum(),
        'hours': len(g)}), include_groups=False)
    imp.to_csv(S0 / 'ba_import_ratio.csv')
    print(rates.filter(regex='ba$|sr_(coal|gas|oil|fossil)$|egrid').round(1).to_string())
    print(imp.round(3).to_string())
    print(s3.groupby('ba')[['S3r', 'S3n']].agg(['count', 'mean']).round(1).to_string())
