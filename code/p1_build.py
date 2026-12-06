"""P1 Viec 2 (EXPLORATORY): build hourly factors for the 10 S0 BAs x local calendar years 2019-2022.
Sources (rules of PREREG S0 s2, year Y in place of 2022): S1, S2 (OGE results_Y.zip), S3r (EIA-930 BALANCE Y x eGRID Y subregion
fuel rates), S3o (EIA-930 x OGE annual fuel rates), S2e (OGE hourly gen by fuel x eGRID fuel rates), S2a (OGE hourly gen by fuel x
OGE annual fuel rates); S4 (eGRID Y BA / subregion annual).
Outputs: _data/O15/factors_2019_2022.parquet (ba, year, t_utc, source, f) ; _data/O15/oge_fuel_hourly_2019_2022.parquet ;
         _data/O15/s3_eia_2019_2022.parquet ; _data/O15/plants_hourly_p1.parquet (Centralia 3845, Intermountain 6481) ; _data/O15/profiles_2019_2022.parquet ;
         P1/sources_by_year.csv, P1/gate_by_year.csv, P1/s4_by_year.csv, P1/build_checks.csv, P1/plant_ba_codes.csv
Only members of the 10 BAs are read from the zips. No 2023, no non-S0 BA, no EU."""
import zipfile, hashlib, sys
import numpy as np, pandas as pd
from common import *
from b2_eia_egrid import FUELS, KEY, build_s3
from b3_profiles import qualifying, shape2017

P1 = ROOT / 'P1'
YEARS = [2019, 2020, 2021, 2022]
OGE2EIA = {'coal': 'Coal', 'natural_gas': 'Natural Gas', 'petroleum': 'All Petroleum Products',
           'nuclear': 'Nuclear', 'hydro': 'Hydropower and Pumped Storage', 'solar': 'Solar', 'wind': 'Wind'}
EGRID = {2019: 'egrid2019_data.xlsx', 2020: 'egrid2020_data_v2.xlsx', 2021: 'egrid2021_data.xlsx', 2022: 'egrid2022_data.xlsx'}
PLANTS = {3845: 'BPAT', 6481: 'LDWP'}
NEED_CA = ['consumed_co2e_rate_lb_per_mwh_for_electricity_adjusted', 'consumed_co2e_rate_lb_per_mwh_for_electricity']
NEED_PS = ['fuel_category', 'datetime_utc', 'net_generation_mwh', 'co2e_mass_lb_for_electricity_adjusted',
           'generated_co2e_rate_lb_per_mwh_for_electricity_adjusted']
GCOL = {f: 'gen_' + KEY[f] + '_' + f.split()[0].lower() for f in FUELS}


def guard(ba, year, t_utc):
    assert ba in BAS, ba
    assert year in YEARS, year
    lt = pd.DatetimeIndex(t_utc).tz_localize('UTC').tz_convert(TZ[ba])
    assert set(lt.year) == {year}, (ba, year, set(lt.year))


def local_year_mask(ba, year, t_utc):
    return pd.DatetimeIndex(t_utc).tz_localize('UTC').tz_convert(TZ[ba]).year == year


def load_eia(year):
    fs = [DATA / f'EIA930_BALANCE_{year}_Jan_Jun.csv', DATA / f'EIA930_BALANCE_{year}_Jul_Dec.csv']
    cols = ['Balancing Authority', 'UTC Time at End of Hour'] + [f'Net Generation (MW) from {f} (Adjusted)' for f in FUELS]
    d = pd.concat([pd.read_csv(f, usecols=cols, thousands=',', low_memory=False) for f in fs])
    d = d[d['Balancing Authority'].isin(BAS)].copy()
    d['t_utc'] = pd.to_datetime(d['UTC Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p') - pd.Timedelta(hours=1)
    return d.rename(columns={'Balancing Authority': 'ba'}).drop(columns='UTC Time at End of Hour')


def egrid_rates(year):
    yy = str(year)[2:]
    x = pd.ExcelFile(DATA / EGRID[year])
    ba = pd.read_excel(x, 'BA' + yy, header=1); sr = pd.read_excel(x, 'SRL' + yy, header=1)
    pl = pd.read_excel(x, 'PLNT' + yy, header=1, usecols=['BACODE', 'SUBRGN', 'PLGENACL', 'PLGENAOL', 'PLGENAGS', 'PLGENAOF', 'PLNGENAN'])
    rate_cols = {'coal': 'CC2ERT', 'oil': 'OC2ERT', 'gas': 'GC2ERT', 'fossil': 'FSC2ERT'}
    us = pd.read_excel(x, 'US' + yy, header=1); usr = {k: float(us['US' + v].iloc[0]) for k, v in rate_cols.items()}
    srr = sr.set_index('SUBRGN')[['SR' + v for v in rate_cols.values()]]; srr.columns = list(rate_cols)
    wcol = {'coal': 'PLGENACL', 'oil': 'PLGENAOL', 'gas': 'PLGENAGS'}
    rows = []
    for b in BAS:
        p = pl[pl.BACODE == b]; r = {'ba': b, 'year': year}
        for k in rate_cols:
            r[f'nat_{k}'] = usr[k]
            w = p[['PLGENACL', 'PLGENAOL', 'PLGENAGS', 'PLGENAOF']].clip(lower=0).sum(axis=1) if k == 'fossil' else p[wcol[k]].clip(lower=0)
            g = w.groupby(p.SUBRGN).sum(); g = g[g > 0]
            if g.empty:
                g = p.PLNGENAN.clip(lower=0).groupby(p.SUBRGN).sum(); g = g[g == g.max()]
            v = srr.loc[g.index, k].astype(float); ok = v.notna() & (v > 0)
            r[f'sr_{k}'] = float((v[ok] * g[ok]).sum() / g[ok].sum()) if ok.any() else usr[k]
            r[f'sr_{k}_subregions'] = ';'.join(f'{s}:{g[s]/g.sum():.3f}' for s in g.index)
        bb = ba[ba.BACODE == b]
        r['egrid_ba_c2erta_lb'] = float(bb.BAC2ERTA.iloc[0]) if len(bb) and pd.notna(bb.BAC2ERTA.iloc[0]) else np.nan
        r['egrid_ba_ngen_mwh'] = float(bb.BANGENAN.iloc[0]) if len(bb) else np.nan
        gt = p.PLNGENAN.clip(lower=0).groupby(p.SUBRGN).sum(); gt = gt[gt > 0]
        srt = sr.set_index('SUBRGN').loc[gt.index, 'SRC2ERTA'].astype(float)
        r['egrid_sr_c2erta_lb'] = float((srt * gt).sum() / gt.sum()) if len(gt) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def oge_year(year, s3, eg, srcrows):
    zp = DATA / f'results_{year}.zip'
    z = zipfile.ZipFile(zp); names = set(z.namelist())
    st = pd.read_csv(z.open('plant_data/plant_static_attributes.csv'))
    plant_codes = [{'year': year, 'plant_id_eia': pid, 'plant_name_eia': st.loc[st.plant_id_eia == pid, 'plant_name_eia'].iloc[0],
                    'ba_code': st.loc[st.plant_id_eia == pid, 'ba_code'].iloc[0], 'ba_code_physical': st.loc[st.plant_id_eia == pid, 'ba_code_physical'].iloc[0],
                    'state': st.loc[st.plant_id_eia == pid, 'state'].iloc[0], 'data_availability': st.loc[st.plant_id_eia == pid, 'data_availability'].iloc[0],
                    'retirement': st.loc[st.plant_id_eia == pid, 'plant_retirement_date'].iloc[0]} for pid in PLANTS if (st.plant_id_eia == pid).any()]
    pla = pd.read_csv(z.open('plant_data/annual/us_units/plant_data.csv'))
    recs, fuelh, gate, plants = [], [], [], []
    for ba in BAS:
        fca, fps = f'carbon_accounting/hourly/us_units/{ba}.csv', f'power_sector_data/hourly/us_units/{ba}.csv'
        assert fca in names and fps in names, (year, ba)
        ca = pd.read_csv(z.open(fca)); ps = pd.read_csv(z.open(fps))
        srcrows.append({'year': year, 'ba': ba, 'zip': zp.name, 'ca_cols_ok': all(c in ca.columns for c in NEED_CA),
                        'ps_cols_ok': all(c in ps.columns for c in NEED_PS), 'n_ca_cols': len(ca.columns), 'n_ps_cols': len(ps.columns),
                        'fuel_categories': ';'.join(sorted(ps.fuel_category.unique())), 'rows_ca': len(ca)})
        for d in (ca, ps):
            d['t_utc'] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_localize(None)
        ca = ca[local_year_mask(ba, year, ca.t_utc)]; ps = ps[local_year_mask(ba, year, ps.t_utc)]
        tot = ps[ps.fuel_category == 'total'].set_index('t_utc'); c = ca.set_index('t_utc')
        f = pd.DataFrame(index=c.index.union(tot.index))
        f['S1'] = c['consumed_co2e_rate_lb_per_mwh_for_electricity_adjusted'] * LB2KG
        f['S2'] = tot['generated_co2e_rate_lb_per_mwh_for_electricity_adjusted'] * LB2KG
        g = tot['net_generation_mwh']; e = tot['co2e_mass_lb_for_electricity_adjusted']
        ann = e.sum() / g.sum() * LB2KG
        s3b = s3[(s3.ba == ba)]; s3b = s3b[local_year_mask(ba, year, s3b.t_utc)]
        egb = eg.set_index('ba').loc[ba]
        egba = egb.egrid_ba_c2erta_lb * LB2KG
        s3w = (s3b.S3r * s3b.gen_total_mw).sum() / s3b.gen_total_mw[s3b.S3r.notna()].sum()
        gate.append({'ba': ba, 'year': year, 'S2_genweighted_kg': ann, 'eGRID_BA_kg': egba, 'rel_diff': ann / egba - 1,
                     'pass_10pct': bool(abs(ann / egba - 1) <= 0.10), 'OGE_gen_TWh': g.sum() / 1e6,
                     'eGRID_gen_TWh': egb.egrid_ba_ngen_mwh / 1e6, 'EIA930_gen_TWh': s3b.gen_total_mw.sum() / 1e6,
                     'S3r_genweighted_kg': s3w, 'S3r_rel_eGRID': s3w / egba - 1})
        # OGE annual fuel rates (as b2_oge.py) -> efmap over EIA-930 fuel groups
        byf = ps[ps.fuel_category != 'total'].groupby('fuel_category')[['net_generation_mwh', 'co2e_mass_lb_for_electricity_adjusted']].sum()
        fr = {cat: (row.co2e_mass_lb_for_electricity_adjusted / row.net_generation_mwh * LB2KG if row.net_generation_mwh > 0 else np.nan)
              for cat, row in byf.iterrows()}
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
        ef_o = np.array([efmap[fu] for fu in FUELS])
        ef_e = np.array([0.0 if KEY[fu] in ('zero', 'other') else egb['sr_' + KEY[fu]] for fu in FUELS]) * LB2KG
        # S3o on EIA-930 generation
        G = np.column_stack([s3b[GCOL[fu]].to_numpy() for fu in FUELS])
        with np.errstate(invalid='ignore', divide='ignore'):
            s3o = (G * ef_o).sum(1) / G.sum(1)
        s3o[np.isnan(s3b.S3r.to_numpy())] = np.nan
        s3f = s3b.set_index('t_utc')[['S3r']].copy(); s3f['S3o'] = s3o
        # OGE hourly generation by EIA-930 fuel group -> S2e, S2a
        pf = ps[ps.fuel_category != 'total'].copy(); pf['grp'] = pf.fuel_category.map(OGE2EIA).fillna('Other Fuel Sources')
        og = pf.pivot_table(index='t_utc', columns='grp', values='net_generation_mwh', aggfunc='sum').reindex(columns=FUELS).fillna(0.0)
        oc = pf.pivot_table(index='t_utc', columns='grp', values='co2e_mass_lb_for_electricity_adjusted', aggfunc='sum').reindex(columns=FUELS).fillna(0.0) * LB2KG
        Go = og.clip(lower=0).to_numpy(); tot_o = Go.sum(1)
        with np.errstate(invalid='ignore', divide='ignore'):
            s2e = np.where(tot_o > 0, (Go * ef_e).sum(1) / tot_o, np.nan)
            s2a = np.where(tot_o > 0, (Go * ef_o).sum(1) / tot_o, np.nan)
        o2 = pd.DataFrame({'S2e': s2e, 'S2a': s2a}, index=og.index)
        f = f.join(s3f, how='outer').join(o2, how='outer')
        f = f[local_year_mask(ba, year, f.index)]
        guard(ba, year, f.index)
        fl = f.reset_index().rename(columns={'index': 't_utc'}).melt(id_vars='t_utc', var_name='source', value_name='f')
        fl['ba'] = ba; fl['year'] = year; recs.append(fl)
        fh = pd.concat({'gen': og, 'co2e_kg': oc}, axis=1); fh.columns = [f'{a}|{b}' for a, b in fh.columns]
        fh = fh.reset_index(); fh['ba'] = ba; fh['year'] = year; fuelh.append(fh)
        # plants (hourly), CO2e scaled from hourly CO2 by the plant's annual CO2e/CO2 ratio
        for pid, pba in PLANTS.items():
            if pba != ba: continue
            ph = pd.read_csv(z.open(f'plant_data/hourly/us_units/{ba}.csv'), usecols=['plant_id_eia', 'datetime_utc', 'net_generation_mwh', 'co2_mass_lb_for_electricity_adjusted'])
            ph = ph[ph.plant_id_eia == pid].copy()
            pa = pla[(pla.plant_id_eia == pid)]
            ratio = float(pa.co2e_mass_lb_for_electricity_adjusted.sum() / pa.co2_mass_lb_for_electricity_adjusted.sum()) if len(pa) and pa.co2_mass_lb_for_electricity_adjusted.sum() > 0 else np.nan
            ph['t_utc'] = pd.to_datetime(ph.datetime_utc, utc=True).dt.tz_localize(None)
            ph = ph[local_year_mask(ba, year, ph.t_utc)]
            plants.append(pd.DataFrame({'ba': ba, 'year': year, 'plant_id_eia': pid, 't_utc': ph.t_utc.values,
                                        'gen_mwh': ph.net_generation_mwh.values,
                                        'co2e_kg': ph.co2_mass_lb_for_electricity_adjusted.values * ratio * LB2KG, 'co2e_co2_ratio': ratio,
                                        'annual_ba_code': pa.ba_code.iloc[0] if len(pa) and 'ba_code' in pa else ''}))
        print(year, ba, 'ok', file=sys.stderr)
    return recs, fuelh, gate, plants, plant_codes


def map_year(v, ba, year):
    lt = pd.date_range(f'{year}-01-01', f'{year + 1}-01-01', freq='h', tz=TZ[ba], inclusive='left')
    t_utc = pd.date_range(lt[0].tz_convert('UTC'), lt[-1].tz_convert('UTC'), freq='h')
    loc = t_utc.tz_convert(TZ[ba]); iso = loc.isocalendar()
    wk = np.minimum(iso.week.values, 52)
    L = v.reindex(pd.MultiIndex.from_arrays([wk, iso.day.values, loc.hour])).to_numpy()
    assert not np.isnan(L).any()
    return t_utc.tz_localize(None), L


def build_profiles():
    y, q, _, _ = qualifying()
    sel = pd.read_csv(S0 / 'profiles_selected.csv')
    v = shape2017(y, list(sel.meter))
    out = []
    for year in YEARS:
        for ba in BAS:
            t, L = map_year(v, ba, year); guard(ba, year, t)
            df = pd.DataFrame(L, columns=sel.pid.values); df['t_utc'] = t
            df = df.melt(id_vars='t_utc', var_name='pid', value_name='load'); df['ba'] = ba; df['year'] = year
            out.append(df)
    out = pd.concat(out, ignore_index=True); out['pid'] = out.pid.astype(int)
    out.to_parquet(DATA / 'profiles_2019_2022.parquet')
    p22 = pd.read_parquet(DATA / 'profiles_2022.parquet'); p22 = p22[p22.ba.isin(BAS)]
    m = out[out.year == 2022].merge(p22, on=['ba', 't_utc', 'pid'], how='outer', suffixes=('', '_s0'), indicator=True)
    return {'check': 'profiles_2022_equal_s0', 'value': float(np.nanmax(np.abs(m.load - m.load_s0))), 'n_unmatched': int((m._merge != 'both').sum())}


def main():
    checks, srcrows, R, FH, GT, PL, PC, S4, S3 = [], [], [], [], [], [], [], [], []
    checks.append(build_profiles())
    for year in YEARS:
        d = load_eia(year)
        eg = egrid_rates(year)
        S4.append(eg)
        s3 = build_s3(d, eg.drop(columns='year'))
        s3y = pd.concat([g[local_year_mask(b, year, g.t_utc)] for b, g in s3.groupby('ba')]); s3y['year'] = year; S3.append(s3y)
        recs, fuelh, gate, plants, pc = oge_year(year, s3, eg, srcrows)
        R += recs; FH += fuelh; GT += gate; PL += plants; PC += pc
    fac = pd.concat(R, ignore_index=True); fac.to_parquet(DATA / 'factors_2019_2022.parquet')
    pd.concat(FH, ignore_index=True).to_parquet(DATA / 'oge_fuel_hourly_2019_2022.parquet')
    pd.concat(S3, ignore_index=True).to_parquet(DATA / 's3_eia_2019_2022.parquet')
    pd.concat(PL, ignore_index=True).to_parquet(DATA / 'plants_hourly_p1.parquet')
    pd.DataFrame(PC).to_csv(P1 / 'plant_ba_codes.csv', index=False)
    gate = pd.DataFrame(GT); gate.to_csv(P1 / 'gate_by_year.csv', index=False)
    s4 = pd.concat(S4, ignore_index=True); s4.to_csv(P1 / 's4_by_year.csv', index=False)
    pd.DataFrame(srcrows).to_csv(P1 / 'sources_by_year.csv', index=False)
    # 2022 checks vs S0
    f22 = pd.read_parquet(DATA / 'factors_2022.parquet'); f22 = f22[f22.ba.isin(BAS) & f22.source.isin(['S1', 'S2', 'S3r', 'S3o'])]
    new = fac[(fac.year == 2022) & fac.source.isin(['S1', 'S2', 'S3r', 'S3o'])]
    m = new.merge(f22, on=['ba', 't_utc', 'source'], how='left', suffixes=('', '_s0'))
    checks.append({'check': 'factors_2022_equal_s0 (S1,S2,S3r,S3o; local-2022 hours)', 'value': float(np.nanmax(np.abs(m.f - m.f_s0))),
                   'n_unmatched': int(m.f_s0.isna().sum() - m.f.isna().sum())})
    g0 = pd.read_csv(S0 / 'gate_reproducibility.csv').set_index('ba')
    g2 = gate[gate.year == 2022].set_index('ba')
    checks.append({'check': 'gate_2022_rel_diff_equal_s0', 'value': float(np.max(np.abs(g2.rel_diff - g0.loc[g2.index, 'rel_diff'])))})
    checks.append({'check': 'gate_2022_S3r_rel_equal_s0', 'value': float(np.max(np.abs(g2.S3r_rel_eGRID - g0.loc[g2.index, 'S3r_rel_eGRID'])))})
    ck = pd.DataFrame(checks); ck.to_csv(P1 / 'build_checks.csv', index=False)
    print(ck.to_string()); print(gate[['ba', 'year', 'rel_diff', 'pass_10pct', 'S3r_rel_eGRID']].round(3).to_string())


if __name__ == '__main__':
    main()
