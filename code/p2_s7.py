"""P2 Viec 2.3: S7 (EIA Hourly Electric Grid Monitor BA files, sheet 'Published Hourly Data'). After PREREG hash.
Per BA: download https://www.eia.gov/electricity/gridmonitor/knownissues/xls/{BA}.xlsx, keep hours with UTC begin in local years 2019-2023
(window UTC 2018-12-31 .. 2024-01-02, filtered to local year later), keep only needed columns, save _data/O15/s7/{BA}.parquet, delete the xlsx
(the file holds the full history 2015-now; other years are not stored). Units: CO2 metric tons; intensity lb/kWh -> kg/MWh x 453.59237.
Usage: python p2_s7.py BA [BA ...]"""
import sys, os
import pandas as pd
from common import DATA
from p2_download import fetch, access

COLS = ['UTC time', 'Time zone', 'Adjusted net generation', 'Adjusted demand', 'CO2 Emissions Generated', 'CO2 Emissions Consumed',
        'Positive Generation', 'Consumed Electricity', 'CO2 Emissions Intensity for Generated Electricity', 'CO2 Emissions Intensity for Consumed Electricity']


def one(ba):
    out = DATA / 's7' / f'{ba}.parquet'
    if out.exists(): return
    raw = DATA / 's7_raw' / f'{ba}.xlsx'
    if not raw.exists():
        code = fetch(f'https://www.eia.gov/electricity/gridmonitor/knownissues/xls/{ba}.xlsx', f'{ba}.xlsx', 's7_raw')
        if code != '200':
            print(ba, 'http', code, flush=True); return
    access('open', raw, 'S7 hourly sheet; keep 2019-2023 only')
    d = pd.read_excel(raw, 'Published Hourly Data', engine='calamine')
    miss = [c for c in COLS if c not in d.columns]
    d = d[[c for c in COLS if c in d.columns]]
    d['t_utc'] = pd.to_datetime(d['UTC time']) - pd.Timedelta(hours=1)
    d = d[(d.t_utc >= '2018-12-31') & (d.t_utc < '2024-01-02')].drop(columns='UTC time')
    d['ba'] = ba
    out.parent.mkdir(parents=True, exist_ok=True); d.to_parquet(out)
    os.remove(raw); access('deleted', raw, 'raw xlsx removed after extraction')
    print(ba, len(d), 'missing cols:', miss, flush=True)


if __name__ == '__main__':
    for b in sys.argv[1:]:
        try: one(b)
        except Exception as e: print(b, 'ERROR', repr(e)[:200], flush=True)
