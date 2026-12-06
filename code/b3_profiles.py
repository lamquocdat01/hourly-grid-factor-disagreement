"""Select 50 BDG2 meters (prereg §3) and map their 2017 shape onto 2022 local hours of each BA.
Output: _data/O15/profiles_2022.parquet (ba, t_utc, pid, load) ; s0/profiles_selected.csv"""
import numpy as np, pandas as pd
from common import *


def qualifying():
    d = pd.read_parquet(BDG2)
    y = d.loc['2017-01-01':'2017-12-31 23:00']
    assert len(y) == 8760, len(y)
    valid = y.notna() & (y > 0)
    share = valid.mean()
    keep = []
    for c in y.columns[share >= 0.99]:
        v = y[c].where(valid[c])
        # longest run of identical consecutive valid values
        s = v.dropna()
        grp = (s != s.shift()).cumsum()
        run = s.groupby(grp).size().max()
        if run <= 168:
            keep.append(c)
    q = pd.DataFrame({'meter': keep, 'valid_share': share[keep].values})
    q['btype'] = q.meter.str.split('_').str[1]
    return y, q, len(y.columns), int((share >= 0.99).sum())


def select(q):
    cnt = q.btype.value_counts()
    top = sorted(cnt.sort_values(ascending=False, kind='stable').index[:5])
    # tie check at 5th place
    rng = np.random.default_rng(SEED)
    rows = []
    for t in top:
        ms = sorted(q.meter[q.btype == t])
        pick = rng.choice(ms, 10, replace=False)
        rows += [{'btype': t, 'meter': m, 'n_type_qualifying': len(ms)} for m in pick]
    sel = pd.DataFrame(rows); sel.insert(0, 'pid', range(len(sel)))
    return sel, cnt


def shape2017(y, meters):
    v = y[meters].where(y[meters] > 0).interpolate(limit_direction='both')
    iso = v.index.isocalendar()
    v = v[iso.year.values == 2017]
    iso = v.index.isocalendar()
    key = pd.MultiIndex.from_arrays([iso.week.values, iso.day.values, v.index.hour], names=['w', 'd', 'h'])
    v.index = key
    assert v.index.is_unique
    return v


def map_2022(v, ba, ncols):
    lt = pd.date_range('2022-01-01', '2023-01-01', freq='h', tz=TZ[ba], inclusive='left')
    # UTC hours whose local time lies in 2022 (handles DST: use UTC range)
    t_utc = pd.date_range(lt[0].tz_convert('UTC'), lt[-1].tz_convert('UTC'), freq='h')
    loc = t_utc.tz_convert(TZ[ba])
    iso = loc.isocalendar()
    wk = np.minimum(iso.week.values, 52)
    k = pd.MultiIndex.from_arrays([wk, iso.day.values, loc.hour])
    L = v.reindex(k).to_numpy()
    assert not np.isnan(L).any()
    return t_utc.tz_localize(None), L


if __name__ == '__main__':
    y, q, n_all, n99 = qualifying()
    sel, cnt = select(q)
    sel.to_csv(S0 / 'profiles_selected.csv', index=False)
    v = shape2017(y, list(sel.meter))
    out = []
    for ba in BAS + RESERVE:
        t, L = map_2022(v, ba, len(sel))
        df = pd.DataFrame(L, columns=sel.pid.values); df['t_utc'] = t
        df = df.melt(id_vars='t_utc', var_name='pid', value_name='load'); df['ba'] = ba
        out.append(df)
    out = pd.concat(out, ignore_index=True)
    out['pid'] = out.pid.astype(int)
    out.to_parquet(DATA / 'profiles_2022.parquet')
    print('meters total', n_all, '>=99% valid', n99, 'qualifying (no run>168h)', len(q))
    print(cnt.head(8).to_string())
    print(sel.groupby('btype').size())
