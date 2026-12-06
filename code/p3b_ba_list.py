"""P3b Viec 2.8 — POST HOC (added after review), descriptive. Every BA in the EIA-930 reference table (BAs sheet) with the reason it is or is
not among the 53 study BAs. Rule used in P1 (P1_REPORT s5; unseen_ba_metadata.csv): a BA enters the confirmation set (b) if OGE provides hourly
consumed (carbon_accounting/hourly) and generated (power_sector_data/hourly) files AND EIA-930 BALANCE has the BA in every year 2019-2022;
the 10 S0 BAs were chosen in S0. Only file NAMES inside the OGE zips are read (no data). Output P3b/posthoc_ba_list.csv.
Usage: python p3b_ba_list.py"""
import zipfile, re
import pandas as pd
from common import DATA, ROOT, BAS as S0BAS

HDR = '# POST HOC (added after review) - descriptive; does not change PREREG P2 results. O15 P3b Viec 2.8\n'


def oge_bas(y):
    n = zipfile.ZipFile(DATA / f'results_{y}.zip').namelist()
    pick = lambda pre: {re.sub(r'\.csv$', '', x.split('/')[-1]) for x in n if x.startswith(pre) and x.endswith('.csv')}
    return pick('carbon_accounting/hourly/us_units/'), pick('power_sector_data/hourly/us_units/')


def main():
    ref = pd.read_excel(DATA / 'EIA930_Reference_Tables.xlsx', 'BAs')
    unseen = set(pd.read_csv(ROOT / 'P1' / 'unseen_ba_metadata.csv').ba.str.strip())
    e930 = {}
    for y in (2019, 2020, 2021, 2022):
        s = set()
        for h in ('Jan_Jun', 'Jul_Dec'):
            d = pd.read_csv(DATA / f'EIA930_BALANCE_{y}_{h}.csv', usecols=['Balancing Authority', 'Net Generation (MW) (Adjusted)'], low_memory=False)
            s |= set(d[pd.to_numeric(d['Net Generation (MW) (Adjusted)'].astype(str).str.replace(',', ''), errors='coerce').notna()]['Balancing Authority'])
        e930[y] = s
    oc = {y: oge_bas(y) for y in (2019, 2020, 2021, 2022)}
    R = []
    for r in ref.itertuples():
        b = r[1]; us = r[8] == 'Yes'; gen_only = r[6] == 'Yes'
        has_c = all(b in oc[y][0] for y in oc); has_g = all(b in oc[y][1] for y in oc); has_e = all(b in e930[y] for y in e930)
        if b in S0BAS: why = 'in study: S0 discovery BA (selected in S0)'
        elif b in unseen: why = 'in study: unseen confirmation BA (set b)'
        elif not us: why = 'out: non-US BA (Canada or Mexico)'
        elif not has_e: why = 'out: EIA-930 net generation missing in at least one year 2019-2022 (activated, retired or merged)'
        elif not has_c: why = 'out: no OGE hourly consumed (S1) file in every year 2019-2022' + (' (generation-only BA)' if gen_only else '')
        elif not has_g: why = 'out: no OGE hourly generated (S2) file in every year 2019-2022'
        else: why = 'CHECK: meets the rule but not in the list'
        R.append({'ba': b, 'ba_name': r[2], 'time_zone': r[3], 'region': r[5], 'us_ba': us, 'generation_only': gen_only, 'active': r[9] == 'Yes',
                  'activation': r[10], 'retirement': r[11], 'eia930_all_2019_2022': has_e, 'oge_consumed_all_2019_2022': has_c,
                  'oge_generated_all_2019_2022': has_g, 'reason': why})
    d = pd.DataFrame(R)
    with open(ROOT / 'P3b' / 'posthoc_ba_list.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); d.to_csv(f, index=False, lineterminator='\n')
    print(d.reason.value_counts().to_string()); print(d[d.reason.str.startswith('CHECK')].to_string())
    print('S0 + unseen in list:', int(d.reason.str.startswith('in study').sum()))


if __name__ == '__main__':
    main()
