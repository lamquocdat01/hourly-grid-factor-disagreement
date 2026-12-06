"""P2 Viec 2.4 (CONFIRMATORY build; PREREG P2/PREREG_P2_O15.md s1). Calls the hashed functions of p1_build / b2_eia_egrid / b3_profiles;
scope constants (BAS, YEARS, EGRID, TZ) are re-bound at run time here, no locked file is edited.
Usage: python p2_build.py tz                 -> P2/ba_timezones.csv (rule PREREG s1, from EIA-930 BALANCE 2019)
       python p2_build.py year Y [BA ...]    -> _data/O15/confirm/{factors,oge_fuel,s3,profiles}_{Y}.parquet + P2/build_{gate,s4,sources}_{Y}.csv
       python p2_build.py check2022          -> rebuild 10 S0 BAs x 2022 with this pipeline; compare with factors_2019_2022.parquet (P2/build_checks.csv)"""
import sys
import numpy as np, pandas as pd
import common
from common import ROOT, DATA, BAS as S0BAS, TZ
import p1_build as pb
from b2_eia_egrid import build_s3
from b3_profiles import qualifying, shape2017
from p2_download import access

P2 = ROOT / 'P2'; OUT = DATA / 'confirm'
UNSEEN = pd.read_csv(ROOT / 'P1' / 'unseen_ba_metadata.csv').ba.str.strip().tolist()
assert len(UNSEEN) == 43 and not set(UNSEEN) & set(S0BAS)
ALLY = [2019, 2020, 2021, 2022, 2023]
pb.EGRID[2023] = 'egrid2023_data_rev2.xlsx'
OFF2TZ = {(-5, -4): 'America/New_York', (-6, -5): 'America/Chicago', (-7, -6): 'America/Denver', (-8, -7): 'America/Los_Angeles',
          (-7,): 'America/Phoenix'}


def tz_rule():
    rows = []
    for h in ('Jan_Jun', 'Jul_Dec'):
        f = DATA / f'EIA930_BALANCE_2019_{h}.csv'; access('open', f, 'unseen BA rows: Local/UTC time columns only (time zone rule)')
        d = pd.read_csv(f, usecols=['Balancing Authority', 'Local Time at End of Hour', 'UTC Time at End of Hour'], low_memory=False)
        rows.append(d[d['Balancing Authority'].isin(UNSEEN)])
    d = pd.concat(rows)
    off = (pd.to_datetime(d['Local Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p') -
           pd.to_datetime(d['UTC Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p')).dt.total_seconds() / 3600
    R = []
    for ba in UNSEEN:
        s = tuple(sorted(set(off[d['Balancing Authority'] == ba].round().astype(int)))) if (d['Balancing Authority'] == ba).any() else ()
        R.append({'ba': ba, 'offsets': ';'.join(map(str, s)), 'tz': OFF2TZ.get(s, ''), 'tz_unknown': s not in OFF2TZ,
                  'common_TZ_reserve': TZ.get(ba, '')})
    R = pd.DataFrame(R); R.to_csv(P2 / 'ba_timezones.csv', index=False); print(R.to_string()); return R


def set_tz():
    t = pd.read_csv(P2 / 'ba_timezones.csv')
    for r in t.itertuples():
        if not r.tz_unknown: TZ[r.ba] = r.tz          # common.TZ is shared by p1_build / p1_analysis / p1b_analysis
    return [r.ba for r in t.itertuples() if not r.tz_unknown]


def thermal(year, bas):
    yy = str(year)[2:]
    b = pd.read_excel(DATA / pb.EGRID[year], 'BA' + yy, header=1, usecols=['BACODE', 'BANGENAN', 'BAGENACL', 'BAGENAOL', 'BAGENAGS'])
    b = b[b.BACODE.isin(bas)].set_index('BACODE')
    return ((b.BAGENACL.clip(lower=0) + b.BAGENAOL.clip(lower=0) + b.BAGENAGS.clip(lower=0)) / b.BANGENAN).rename('thermal_share')


def build_year(year, bas, write=True):
    pb.YEARS = ALLY; pb.BAS = list(bas)
    for f in (f'EIA930_BALANCE_{year}_Jan_Jun.csv', f'EIA930_BALANCE_{year}_Jul_Dec.csv', pb.EGRID[year], f'results_{year}.zip'):
        access('open', DATA / f, f'build year {year}, {len(bas)} BAs')
    d = pb.load_eia(year)
    eg = pb.egrid_rates(year)
    th = thermal(year, bas); eg['thermal_share'] = eg.ba.map(th)
    s3 = build_s3(d, eg.drop(columns=['year', 'thermal_share']))
    s3y = pd.concat([g[pb.local_year_mask(b, year, g.t_utc)] for b, g in s3.groupby('ba')]) if len(s3) else s3; s3y['year'] = year
    R, FH, GT, SR, ND = [], [], [], [], []
    y, q, _, _ = qualifying(); sel = pd.read_csv(common.S0 / 'profiles_selected.csv'); v = shape2017(y, list(sel.meter))
    PR = []
    for ba in bas:
        pb.BAS = [ba]
        try:
            recs, fuelh, gate, _, _ = pb.oge_year(year, s3, eg, SR)
            R += recs; FH += fuelh; GT += gate
        except (AssertionError, KeyError) as e:
            ND.append({'ba': ba, 'year': year, 'reason': 'no_data', 'detail': repr(e)[:150]}); continue
        t, L = pb.map_year(v, ba, year); pb.guard(ba, year, t)
        df = pd.DataFrame(L, columns=sel.pid.values); df['t_utc'] = t
        df = df.melt(id_vars='t_utc', var_name='pid', value_name='load'); df['ba'] = ba; df['year'] = year; df['pid'] = df.pid.astype(int); PR.append(df)
    res = {'factors': pd.concat(R, ignore_index=True), 'oge_fuel': pd.concat(FH, ignore_index=True), 's3': s3y, 'profiles': pd.concat(PR, ignore_index=True)}
    if write:
        OUT.mkdir(exist_ok=True)
        for k, df in res.items(): df.to_parquet(OUT / f'{k}_{year}.parquet')
        pd.DataFrame(GT).to_csv(P2 / f'build_gate_{year}.csv', index=False)
        eg[eg.ba.isin(bas)].to_csv(P2 / f'build_s4_{year}.csv', index=False)
        pd.DataFrame(SR).to_csv(P2 / f'build_sources_{year}.csv', index=False)
        pd.DataFrame(ND, columns=['ba', 'year', 'reason', 'detail']).to_csv(P2 / f'build_nodata_{year}.csv', index=False)
    return res, pd.DataFrame(GT)


def check2022():
    res, gt = build_year(2022, S0BAS, write=False)
    f = res['factors']; old = pd.read_parquet(DATA / 'factors_2019_2022.parquet'); old = old[old.year == 2022]
    m = f.merge(old, on=['ba', 'year', 't_utc', 'source'], how='outer', suffixes=('', '_p1'), indicator=True)
    both = m[m._merge == 'both']
    nanmis = int((both.f.isna() != both.f_p1.isna()).sum())
    ck = [{'check': 'factors_2022_p2_vs_p1_maxabs (S1,S2,S3r,S3o,S2e,S2a)', 'value': float(np.nanmax(np.abs(both.f - both.f_p1))),
           'n_unmatched_rows': int((m._merge != 'both').sum()), 'nan_pattern_mismatch': nanmis}]
    o = res['oge_fuel']; o0 = pd.read_parquet(DATA / 'oge_fuel_hourly_2019_2022.parquet'); o0 = o0[o0.year == 2022]
    mm = o.merge(o0, on=['ba', 'year', 't_utc'], suffixes=('', '_p1'))
    cols = [c for c in o.columns if '|' in c]
    ck.append({'check': 'oge_fuel_2022_p2_vs_p1_maxabs', 'value': float(max(np.nanmax(np.abs(mm[c] - mm[c + '_p1'])) for c in cols)),
               'n_unmatched_rows': len(o) - len(mm), 'nan_pattern_mismatch': 0})
    p = res['profiles']; p0 = pd.read_parquet(DATA / 'profiles_2019_2022.parquet'); p0 = p0[p0.year == 2022]
    pm = p.merge(p0, on=['ba', 'year', 't_utc', 'pid'], suffixes=('', '_p1'))
    ck.append({'check': 'profiles_2022_p2_vs_p1_maxabs', 'value': float(np.max(np.abs(pm.load - pm.load_p1))), 'n_unmatched_rows': len(p) - len(pm), 'nan_pattern_mismatch': 0})
    g1 = pd.read_csv(ROOT / 'P1' / 'gate_by_year.csv'); g1 = g1[g1.year == 2022].set_index('ba'); gt = gt.set_index('ba')
    ck.append({'check': 'gate_2022_rel_diff_p2_vs_p1', 'value': float(np.max(np.abs(gt.rel_diff - g1.loc[gt.index, 'rel_diff']))), 'n_unmatched_rows': 0, 'nan_pattern_mismatch': 0})
    ck = pd.DataFrame(ck); ck.to_csv(P2 / 'build_checks.csv', index=False); print(ck.to_string())


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'tz': tz_rule()
    elif cmd == 'check2022': check2022()
    elif cmd == 'year':
        ok = set_tz(); year = int(sys.argv[2])
        bas = sys.argv[3:] or ((S0BAS + ok) if year == 2023 else ok)
        assert all(b in S0BAS + UNSEEN for b in bas)
        if year < 2023: assert not set(bas) & set(S0BAS), 'discovery BA-years are not rebuilt as confirmation'
        build_year(year, bas)
