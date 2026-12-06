"""P3 Viec 6 — verify P3/paper/refs.bib: DOI entries via Crossref / DataCite (functions of verify_refs.py, generic client name, no email);
URL entries: HTTP status (robots.txt of each host checked in earlier phases or in P3 Viec 0; zenodo Crawl-delay 10 s respected).
Output P3/verify_refs_P3.csv. Usage: python p3_verify_refs.py"""
import time, difflib
import requests, pandas as pd
from common import ROOT
from verify_refs import parse, remote, norm, UA


def main():
    rows = []
    for e in parse(ROOT / 'P3' / 'paper' / 'refs.bib'):
        if e['doi']:
            src, t, ys = remote(e['doi']); a, b = norm(e['title']), norm(t)
            tm = bool(b) and (a == b or a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9)
            ym = int(e['year']) in {int(y) for y in ys if y}
            rows.append({**e, 'registry': src, 'remote_title': t, 'remote_years': sorted(ys), 'title_match': tm, 'year_match': ym, 'match': tm and ym})
        else:
            if 'zenodo.org' in e['url']: time.sleep(10)
            try: st = requests.get(e['url'], headers=UA, timeout=30).status_code
            except Exception as x: st = type(x).__name__
            rows.append({**e, 'registry': f'URL HTTP {st}', 'remote_title': '', 'remote_years': '', 'title_match': '', 'year_match': '', 'match': ''})
        time.sleep(0.5)
    d = pd.DataFrame(rows); d.to_csv(ROOT / 'P3' / 'verify_refs_P3.csv', index=False, encoding='utf-8')
    D = d[d.doi != '']
    print(f"entries {len(d)}; DOI {len(D)}; DOI match {D['match'].astype(bool).sum()}/{len(D)}; URL entries {len(d) - len(D)}")
    print(d[d['match'] != True][['key', 'registry', 'title_match', 'year_match', 'remote_years', 'year']].to_string())


if __name__ == '__main__':
    main()
