"""P3b Viec 3 (references) — look up DOIs in OpenAlex (robots.txt: Allow /; generic client name, no email) to (i) complete volume/issue/pages
of existing entries, (ii) verify candidate entries suggested by the reviewer or found by search, and read their abstracts.
Output: P3b/refs_lookup.csv, P3b/refs_abstracts.md (abstract text reconstructed from OpenAlex inverted index; for reading only).
Usage: python p3b_refs_lookup.py doi [doi ...]   |   python p3b_refs_lookup.py search "query" """
import sys, time, json
import requests, pandas as pd
from common import ROOT

UA = {'User-Agent': 'research-script/1.0'}
OUT = ROOT / 'P3b'


def abstract(inv):
    if not inv: return ''
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return ' '.join(w for _, w in pos)


def work(doi):
    r = requests.get(f'https://api.openalex.org/works/doi:{doi}', headers=UA, timeout=30)
    if r.status_code != 200: return {'doi': doi, 'status': r.status_code}
    w = r.json(); b = w.get('biblio') or {}; src = ((w.get('primary_location') or {}).get('source') or {})
    return {'doi': doi, 'status': 200, 'title': w.get('title'), 'year': w.get('publication_year'), 'venue': src.get('display_name'),
            'volume': b.get('volume'), 'issue': b.get('issue'), 'first_page': b.get('first_page'), 'last_page': b.get('last_page'),
            'authors': '; '.join(a['author']['display_name'] for a in w.get('authorships', [])), 'type': w.get('type'),
            'abstract': abstract(w.get('abstract_inverted_index'))}


def main():
    if sys.argv[1] == 'search':
        r = requests.get('https://api.openalex.org/works', params={'search': sys.argv[2], 'per-page': 12, 'sort': 'relevance_score:desc'}, headers=UA, timeout=30)
        for w in r.json().get('results', []):
            print(w.get('publication_year'), '|', w.get('cited_by_count'), '|', w.get('doi'), '|', w.get('title'))
        return
    rows = []
    for doi in sys.argv[2:] if sys.argv[1] == 'doi' else []:
        rows.append(work(doi)); time.sleep(0.3)
    d = pd.DataFrame(rows)
    f = OUT / 'refs_lookup.csv'
    if f.exists(): d = pd.concat([pd.read_csv(f), d]).drop_duplicates('doi', keep='last')
    d.to_csv(f, index=False, encoding='utf-8')
    with open(OUT / 'refs_abstracts.md', 'w', encoding='utf-8') as fh:
        fh.write('# Abstracts read for P3b references (OpenAlex; reading copy, not for redistribution)\n\n')
        for r in d.itertuples():
            fh.write(f'## {r.doi} — {r.title} ({r.year}, {r.venue}; vol {r.volume}, iss {r.issue}, pp {r.first_page}-{r.last_page})\n{r.abstract}\n\n')
    print(d.drop(columns=['abstract', 'authors']).to_string())


if __name__ == '__main__':
    main()
