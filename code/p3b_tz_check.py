"""P3b Viec 1 — time-zone check (post hoc, added after review; does not change any confirmatory result).
Compares the time zone used for every BA (S0 rule: civil time with DST, PREREG_S0 s1 / common.TZ; P2 rule for unseen BAs: set of
(local - UTC) offsets in EIA-930 BALANCE 2019, PREREG_P2 s1 / P2/ba_timezones.csv) with
 (i) the offsets actually present in EIA-930 BALANCE 2019 and 2023, and
 (ii) the 'Time Zone' field of the EIA-930 reference table (EIA930_Reference_Tables.xlsx, BAs sheet; downloaded 2026-12-04, robots.txt allows
     /electricity/930-content/).
Also lists the civil zone of the main load area (author's lookup of IANA zones, not from an EIA file) to show where the EIA reporting
convention and civil time differ. All data are processed in UTC; the zone only sets the local calendar (month x hour cells, year cut,
placement of BDG2 profiles).
Output: P3b/tz_check.csv. Usage: python p3b_tz_check.py"""
import pandas as pd
import common
from common import DATA, ROOT, BAS

REF2TZ = {'Eastern': 'America/New_York', 'Central': 'America/Chicago', 'Mountain': 'America/Denver', 'Pacific': 'America/Los_Angeles',
          'Arizona': 'America/Phoenix'}
TZOFF = {'America/New_York': (-5, -4), 'America/Chicago': (-6, -5), 'America/Denver': (-7, -6), 'America/Los_Angeles': (-8, -7),
         'America/Phoenix': (-7,)}
CIVIL = {'EPE': 'America/Denver', 'PNM': 'America/Denver', 'WACM': 'America/Denver', 'IPCO': 'America/Boise',
         'MISO': 'America/Chicago (most load; part Eastern)', 'LGEE': 'America/New_York (Louisville) / America/Chicago (west Kentucky)'}


def offsets():
    R = []
    for y in (2019, 2023):
        for h in ('Jan_Jun', 'Jul_Dec'):
            d = pd.read_csv(DATA / f'EIA930_BALANCE_{y}_{h}.csv', usecols=['Balancing Authority', 'Local Time at End of Hour', 'UTC Time at End of Hour'],
                            low_memory=False)
            o = (pd.to_datetime(d['Local Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p') -
                 pd.to_datetime(d['UTC Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p')).dt.total_seconds() / 3600
            R.append(pd.DataFrame({'ba': d['Balancing Authority'], 'y': y, 'off': o.round().astype(int)}))
    d = pd.concat(R)
    return {(b, y): tuple(sorted(set(g.off))) for (b, y), g in d.groupby(['ba', 'y'])}


def main():
    ref = pd.read_excel(DATA / 'EIA930_Reference_Tables.xlsx', 'BAs').set_index('BA Code')
    tz = pd.read_csv(ROOT / 'P2' / 'ba_timezones.csv'); off = offsets()
    rows = [{'ba': b, 'set': 'S0 (discovery, set a)', 'rule': 'PREREG_S0 s1: civil time with DST (common.TZ)', 'tz_used': common.TZ[b]} for b in BAS]
    rows += [{'ba': r.ba, 'set': 'unseen (set b)', 'rule': 'PREREG_P2 s1: EIA-930 offsets 2019',
              'tz_used': (r.tz if isinstance(r.tz, str) else '(excluded: tz_unknown)')} for r in tz.itertuples()]
    out = []
    for r in rows:
        b = r['ba']; o19, o23 = off.get((b, 2019), ()), off.get((b, 2023), ())
        lab = ref.loc[b, 'Time Zone'] if b in ref.index else ''
        used = TZOFF.get(r['tz_used'])
        out.append({**r, 'eia930_offsets_2019': ';'.join(map(str, o19)), 'eia930_offsets_2023': ';'.join(map(str, o23)),
                    'eia930_ref_time_zone': lab, 'ref_label_as_iana': REF2TZ.get(lab, ''),
                    'used_matches_file_offsets': (used == o19) if used else '',
                    'used_matches_ref_label': (r['tz_used'] == REF2TZ.get(lab)) if used else '',
                    'civil_zone_main_load (author lookup)': CIVIL.get(b, REF2TZ.get(lab, '')),
                    'note': ''})
    d = pd.DataFrame(out)
    note = {'MISO': 'S0 rule chose civil Central time; EIA-930 reports MISO in fixed EST (-5) under label Eastern. Data in UTC: no misalignment between sources; local calendar follows civil time.',
            'LGEE': 'File shows fixed -5 under label Eastern: not in the P2 offset map, excluded as tz_unknown (pre-specified).',
            'EPE': 'Matches EIA-930 (label Arizona, fixed MST). Civil time observes DST: BDG2 placement 1 h off from civil clock in DST months.',
            'PNM': 'as EPE', 'WACM': 'as EPE',
            'IPCO': 'Matches EIA-930 (label Pacific). Main load area (Boise) is civil Mountain time: BDG2 placement 1 h off from civil clock.'}
    d['note'] = d.ba.map(note).fillna('')
    d.to_csv(ROOT / 'P3b' / 'tz_check.csv', index=False, encoding='utf-8')
    u = d[d.set.str.startswith('unseen') & (d.tz_used != '(excluded: tz_unknown)')]
    print(d[['ba', 'set', 'tz_used', 'eia930_offsets_2019', 'eia930_offsets_2023', 'eia930_ref_time_zone', 'used_matches_file_offsets', 'used_matches_ref_label']].to_string())
    print(f"unseen BAs with a zone: {len(u)}; match file offsets {u.used_matches_file_offsets.astype(bool).sum()}; match ref label {u.used_matches_ref_label.astype(bool).sum()}")
    s = d[d.set.str.startswith('S0')]
    print(f"S0 BAs: match file {s.used_matches_file_offsets.astype(bool).sum()}/10; match ref label {s.used_matches_ref_label.astype(bool).sum()}/10")
    print('2019 vs 2023 offsets identical for all used BAs:', all(d.eia930_offsets_2019 == d.eia930_offsets_2023))


if __name__ == '__main__':
    main()
