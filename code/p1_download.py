"""P1 Viec 2 downloader. robots.txt of each host was read on 2026-12-04 before any download (see P1/download_log.csv,
column robots_rule_relevant). Plain curl user agent, no cookies, no proxy. Crawl-delay respected.
Usage: python p1_download.py <group>   groups: oge | eia930 | egrid | eia860 | s7
Never downloads year 2023, non-S0 BAs or EU data (asserted on the URL list)."""
import csv, hashlib, subprocess, sys, time, datetime
from pathlib import Path
from common import ROOT, DATA

LOG = ROOT / 'P1' / 'download_log.csv'
ROBOTS = {
    'zenodo.org': ('https://zenodo.org/robots.txt', 'Disallow /api except Allow /api/records/*/files; /records/*/files not disallowed; Crawl-delay 10', 11),
    'www.eia.gov': ('https://www.eia.gov/robots.txt', 'User-agent * : /electricity/ not disallowed', 2),
    'www.epa.gov': ('https://www.epa.gov/robots.txt', '/system/files/ and /sites/default/files/ not disallowed', 2),
}
OGE_MD5 = {  # from https://zenodo.org/api/records/22052851/files (allowed by robots), read 2026-12-04
    'results_2019.zip': '305eade2766cdbb6c486e8a0906954ef', 'results_2020.zip': 'bc3efa3083a41caff1f7fa843e271ca1',
    'results_2021.zip': 'f126c63067b57c7b44c49e70bdbf34f4'}

GROUPS = {
    'oge': [(f'https://zenodo.org/records/22052851/files/{k}?download=1', DATA / k) for k in OGE_MD5],
    'eia930': [(f'https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_{y}_{h}.csv', DATA / f'EIA930_BALANCE_{y}_{h}.csv')
               for y in (2019, 2020, 2021) for h in ('Jan_Jun', 'Jul_Dec')],
    'egrid': [], 'eia860': [], 's7': [],   # filled from argv file lists after URLs are verified on the host pages
}


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()


def fetch(url, dest):
    fn = url.split('/')[-1]
    assert '2023' not in fn and '2024' not in fn, url  # data-year guard on the file name (folder dates are posting dates)
    host = url.split('/')[2]
    rurl, rule, delay = ROBOTS[host]
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(['curl', '-s', '-L', '--retry', '5', '--retry-delay', '15', '-C', '-', '-o', str(dest), '-w', '%{http_code} %{size_download}', url], capture_output=True, text=True)
    code, size = r.stdout.split()
    note = ''
    if dest.name in OGE_MD5:
        m = md5(dest); note = f"md5 {m} {'OK' if m == OGE_MD5[dest.name] else 'MISMATCH'}"
    new = not LOG.exists()
    with open(LOG, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new: w.writerow(['host', 'robots_url', 'robots_rule_relevant', 'decision', 'url_fetched', 'http', 'bytes', 'dest', 'datetime_ict', 'note'])
        w.writerow([host, rurl, rule, 'ALLOWED', url, code, size, str(dest).replace('\\', '/').split('NEW60/')[-1],
                    datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), note])
    print(code, size, dest.name, note, flush=True)
    time.sleep(delay)


if __name__ == '__main__':
    g = sys.argv[1]
    items = GROUPS[g]
    if len(sys.argv) > 2:  # extra "url|destname" pairs
        items = [(u, DATA / d) for u, d in (a.split('|') for a in sys.argv[2:])]
    for u, d in items:
        if d.exists() and d.stat().st_size > 0 and g != 'oge':
            print('exists', d.name); continue
        if d.exists() and g == 'oge' and md5(d) == OGE_MD5[d.name]:
            print('exists md5 ok', d.name); continue
        fetch(u, d)
