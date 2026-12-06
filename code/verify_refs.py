"""P0 Viec 7: verify lit/refs.bib. DOI entries: Crossref (api.crossref.org/works/{doi}); DataCite DOIs (arXiv 10.48550, Zenodo 10.5281)
via api.datacite.org. Match = normalised title equal or one contains the other (>= 0.9 SequenceMatcher) AND year in
{issued, published-print, published-online} (DataCite: publicationYear). URL entries: HTTP status only (reported, not in match rate).
No email/key sent. Output lit/verify_refs_O15.csv. PASS = 100 % of DOI entries match."""
import re, sys, time, difflib, unicodedata
import requests, pandas as pd
from common import ROOT
sys.stdout.reconfigure(encoding='utf-8')
UA = {'User-Agent': 'new60-research-script/0.1'}


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def parse(p):
    txt = p.read_text(encoding='utf-8')
    for m in re.finditer(r'@\w+\{([^,]+),(.*?)\n\}', txt, re.S):
        f = dict(re.findall(r'\s(\w+) = \{(.*)\},?', m.group(2)))
        yield {'key': m.group(1), **{k: f.get(k, '') for k in ('title', 'year', 'doi', 'url')}}


def remote(doi):
    for _ in range(3):
        if doi.startswith(('10.48550', '10.5281')):
            r = requests.get(f'https://api.datacite.org/dois/{doi}', headers=UA, timeout=30)
            if r.status_code == 200:
                a = r.json()['data']['attributes']
                return 'DataCite', a['titles'][0]['title'], {a.get('publicationYear')}
        else:
            r = requests.get(f'https://api.crossref.org/works/{doi}', headers=UA, timeout=30)
            if r.status_code == 200:
                m = r.json()['message']
                ys = {m[k]['date-parts'][0][0] for k in ('issued', 'published-print', 'published-online', 'published') if k in m and m[k]['date-parts'][0][0]}
                return 'Crossref', (m.get('title') or [''])[0], ys
        if r.status_code == 404: return 'NOT FOUND', '', set()
        time.sleep(2)
    return f'HTTP {r.status_code}', '', set()


def main():
    rows = []
    for e in parse(ROOT / 'lit' / 'refs.bib'):
        if e['doi']:
            src, t, ys = remote(e['doi'])
            a, b = norm(e['title']), norm(t)
            tm = bool(b) and (a == b or a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9)
            ym = int(e['year']) in {int(y) for y in ys if y}
            rows.append({**e, 'registry': src, 'remote_title': t, 'remote_years': sorted(ys), 'title_match': tm, 'year_match': ym, 'match': tm and ym})
        else:
            try: st = requests.get(e['url'], headers=UA, timeout=30).status_code
            except Exception as x: st = type(x).__name__
            rows.append({**e, 'registry': f'URL HTTP {st}', 'remote_title': '', 'remote_years': '', 'title_match': '', 'year_match': '', 'match': ''})
        time.sleep(0.3)
    d = pd.DataFrame(rows); d.to_csv(ROOT / 'lit' / 'verify_refs_O15.csv', index=False, encoding='utf-8')
    D = d[d.doi != '']
    rate = D['match'].astype(bool).mean()
    print(f"entries {len(d)}; with DOI {len(D)}; with DOI or URL {(d.doi != '').sum() + (d.url != '').sum()}; match {D['match'].astype(bool).sum()}/{len(D)} = {rate:.1%}")
    print(d[d['match'] != True][['key', 'registry', 'title_match', 'year_match', 'remote_title', 'remote_years', 'year']].to_string())
    print('PASS' if rate == 1 and len(d) >= 25 else 'FAIL')


if __name__ == '__main__':
    main()
