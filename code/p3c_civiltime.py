"""P3c Viec 2 — POST HOC (added after review): sensitivity of H1 to the clock convention for the five BAs whose study zone differs from
civil time or from the EIA-930 convention (P3b tz_check). For each BA-year valid in P2, BDG2 profiles (local ISO week, weekday, hour)
and local hour blocks are rebuilt under ONE convention at a time; factors stay in UTC. Hours of the local year that fall outside the
stored UTC factor window (one hour at a year end when the offset changes) are dropped by the usual hour mask.
  MISO (set a):      used civil America/Chicago      | alternative EIA-930 convention Etc/GMT+5 (EST all year)
  EPE, PNM, WACM (b): used America/Phoenix (EIA)     | alternative civil America/Denver
  IPCO (b):          used America/Los_Angeles (EIA)  | alternative civil America/Boise
Check: the 'used' convention must reproduce P2 h1_a.csv / h1_b_years.csv CS values (<= 1e-10).
Output: P3c/sens_civiltime.csv (BA-year x convention), P3c/sens_civiltime_summary.csv. Usage: python p3c_civiltime.py"""
import sys
import numpy as np, pandas as pd
from common import ROOT, DATA, CORE, TZ, BAS as S0BAS
from p0_pilot import gshift
from p1_analysis import prep, cs_stats
from p2_analysis import set_tz, scope, load_conf, UNSEEN, ALLY, wilson
import p1_build as pb
from b3_profiles import qualifying, shape2017
import common

P3C = ROOT / 'P3c'; P2 = ROOT / 'P2'
HDR = '# POST HOC (added after review) - descriptive sensitivity; does not change PREREG P2 results (H1-H3). O15 P3c Viec 2\n'
BLOCKS = (2, 4, 6)
ALT = {'MISO': ('a', 'America/Chicago', 'Etc/GMT+5', 'civil', 'EIA'), 'EPE': ('b', 'America/Phoenix', 'America/Denver', 'EIA', 'civil'),
       'PNM': ('b', 'America/Phoenix', 'America/Denver', 'EIA', 'civil'), 'WACM': ('b', 'America/Phoenix', 'America/Denver', 'EIA', 'civil'),
       'IPCO': ('b', 'America/Los_Angeles', 'America/Boise', 'EIA', 'civil')}


def wcsv(df, name):
    with open(P3C / f'{name}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def rd(p): return pd.read_csv(p, comment='#')


def profiles(v, sel, ba, year):
    t, L = pb.map_year(v, ba, year)
    df = pd.DataFrame(L, columns=sel.pid.values); df['t_utc'] = t
    df = df.melt(id_vars='t_utc', var_name='pid', value_name='load'); df['ba'] = ba; df['year'] = year; df['pid'] = df.pid.astype(int)
    return df


def main():
    P3C.mkdir(exist_ok=True)
    set_tz(); scope(S0BAS + UNSEEN, ALLY)
    ex = rd(P2 / 'exclusions.csv'); valid = ex[~ex.excluded.astype(bool) & ex.ba.isin(ALT)]
    fac, _, *_ = load_conf()
    fac = pd.concat([fac, pd.read_parquet(DATA / 'factors_2019_2022.parquet')])
    y, q, _, _ = qualifying(); sel = pd.read_csv(common.S0 / 'profiles_selected.csv'); v = shape2017(y, list(sel.meter))
    R = []
    for r in valid.itertuples():
        st, used, alt, lu, la = ALT[r.ba]
        assert TZ[r.ba] == used, (r.ba, TZ[r.ba])
        for conv, zone, lab in (('used', used, lu), ('alternative', alt, la)):
            TZ[r.ba] = zone
            try:
                pr = profiles(v, sel, r.ba, r.year)
                F, L, lt, day, ndrop = prep(r.ba, r.year, fac[(fac.ba == r.ba) & (fac.year == r.year)], pr)
                Fc = F[CORE].to_numpy(float); Ec = (L @ Fc).mean(1)
                row = {'set': st, 'ba': r.ba, 'year': r.year, 'convention': conv, 'label': lab, 'zone': zone, 'hours_used': len(F), 'hours_dropped': ndrop}
                for bh in BLOCKS:
                    dE, _, _ = gshift(L, Fc, day, lt.hour.values, bh, 0.10)
                    row[f'CS_med_{bh}h'] = cs_stats(dE, 0.10, Ec)['CS_med']
                row['pass'] = bool(sum(row[f'CS_med_{b}h'] >= 0.25 for b in BLOCKS) >= 2)
                R.append(row)
            finally:
                TZ[r.ba] = used
        print(r.ba, r.year, file=sys.stderr, flush=True)
    d = pd.DataFrame(R)
    # ---- check: used convention reproduces P2 ----
    ha = rd(P2 / 'h1_a.csv'); hb = rd(P2 / 'h1_b_years.csv').dropna(subset=['CS_med_4h'])
    ref = pd.concat([ha[['ba', 'year'] + [f'CS_med_{b}h' for b in BLOCKS]], hb[['ba', 'year'] + [f'CS_med_{b}h' for b in BLOCKS]]])
    u = d[d.convention == 'used'].merge(ref, on=['ba', 'year'], suffixes=('', '_p2'))
    r10 = np.vectorize(lambda x: float('%.10g' % x))                      # P2 CSVs store '%.10g'
    dev = max(float(np.max(np.abs(r10(u[f'CS_med_{b}h'].to_numpy()) - u[f'CS_med_{b}h_p2'].to_numpy()))) for b in BLOCKS)
    assert len(u) == (d.convention == 'used').sum()
    # ---- H1 under each convention ----
    p2b = rd(P2 / 'h1_b.csv'); p2a = rd(P2 / 'h1_a.csv')
    S = [{'item': 'check: used convention vs P2 h1_a/h1_b_years CS (2/4/6 h)', 'value': dev, 'note': f'n = {len(u)} BA-years; ok = {dev <= 1e-10}'}]
    for ba in ALT:
        x = d[d.ba == ba]
        for conv in ('used', 'alternative'):
            xx = x[x.convention == conv]
            S.append({'item': f'{ba} {conv} ({xx.label.iloc[0]}, {xx.zone.iloc[0]})', 'value': int(xx['pass'].sum()), 'n': len(xx),
                      'note': 'median CS 4h ' + f'{xx.CS_med_4h.median():.4f}'})
    changed = []
    for ba in ALT:
        x = d[d.ba == ba].pivot(index='year', columns='convention', values='pass')
        for yr, rr in x.iterrows():
            if rr['used'] != rr['alternative']: changed.append(f'{ba} {yr}: {rr.used} -> {rr.alternative}')
    S.append({'item': 'BA-years whose pass status changes', 'value': len(changed), 'note': '; '.join(changed) or 'none'})
    # H1(a): MISO alternative (EIA) ; H1(b): four BAs civil
    for scen, conv_a, conv_b in (('civil time for every BA', 'used', 'alternative'), ('EIA-930 convention for every BA', 'alternative', 'used')):
        miso = bool(d[(d.ba == 'MISO') & (d.convention == conv_a)]['pass'].iloc[0])
        ka = int(p2a[p2a.ba != 'MISO'].pass_year.astype(bool).sum()) + int(miso); lo, hi = wilson(ka, 10)
        S.append({'item': f'H1(a) under {scen}', 'value': ka, 'n': 10, 'lo': lo, 'hi': hi})
        t = p2b.copy().set_index('ba')
        for ba in ['EPE', 'PNM', 'WACM', 'IPCO']:
            x = d[(d.ba == ba) & (d.convention == conv_b)]
            t.loc[ba, 'n_pass'] = int(x['pass'].sum()); t.loc[ba, 'ba_pass'] = bool(t.loc[ba, 'in_denominator'] and x['pass'].sum() >= 3)
        kb, nb = int(t.ba_pass.astype(bool).sum()), int(t.in_denominator.astype(bool).sum()); lo, hi = wilson(kb, nb)
        S.append({'item': f'H1(b) under {scen}', 'value': kb, 'n': nb, 'lo': lo, 'hi': hi})
    wcsv(d, 'sens_civiltime'); wcsv(pd.DataFrame(S), 'sens_civiltime_summary')
    print(pd.DataFrame(S).to_string())


if __name__ == '__main__':
    main()
