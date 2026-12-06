"""P2 Viec 2 downloader (after PREREG hash, P2/PREREG_P2_O15.sha256). robots.txt read per host before fetching (column robots_rule_relevant).
Plain curl, no browser headers, no cookies, no proxy; crawl-delay respected. Every fetch is also written to P2/access_log.csv.
Usage: python p2_download.py oge2023 | eia930_2023 | url|destname [url|destname ...]"""
import csv, hashlib, subprocess, sys, time, datetime
from common import ROOT, DATA

P2 = ROOT / 'P2'
LOG = P2 / 'download_log.csv'; ACC = P2 / 'access_log.csv'
ROBOTS = {
    'zenodo.org': ('https://zenodo.org/robots.txt', 'Disallow /api except Allow /api/records/*/files; /records/*/files not disallowed; Crawl-delay 10', 11),
    'www.eia.gov': ('https://www.eia.gov/robots.txt', 'User-agent * : /electricity/ not disallowed', 2),
    'www.epa.gov': ('https://www.epa.gov/robots.txt', '/system/files/ not disallowed', 2),
}
MD5 = {'results_2023.zip': '61874c65f71bfd3c4d63cbac7822fa82'}   # https://zenodo.org/api/records/22052851/files, read 2026-12-04 15:17
GROUPS = {
    'oge2023': [('https://zenodo.org/records/22052851/files/results_2023.zip?download=1', 'results_2023.zip')],
    'eia930_2023': [(f'https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_2023_{h}.csv', f'EIA930_BALANCE_2023_{h}.csv')
                    for h in ('Jan_Jun', 'Jul_Dec')],
}


def now(): return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def access(what, path, note=''):
    new = not ACC.exists()
    with open(ACC, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new: w.writerow(['datetime_ict', 'action', 'path', 'note'])
        w.writerow([now(), what, str(path).replace('\\', '/').split('NEW60/')[-1], note])


def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
    return h.hexdigest()


def fetch(url, name, sub=''):
    host = url.split('/')[2]; rurl, rule, delay = ROBOTS[host]
    dest = DATA / sub / name; dest.parent.mkdir(parents=True, exist_ok=True)
    access('download_start', dest, url)
    tries = 20 if host == 'zenodo.org' else 3
    for k in range(tries):
        r = subprocess.run(['curl', '-s', '-L', '--retry', '3', '--retry-delay', '15', '-C', '-', '-o', str(dest), '-w', '%{http_code} %{size_download}', url],
                           capture_output=True, text=True)
        code, size = (r.stdout.split() + ['000', '0'])[:2]
        note = ''
        if name in MD5:
            m = md5(dest); ok = m == MD5[name]; note = f"md5 {m} {'OK' if ok else 'MISMATCH'} try {k + 1}"
            if not ok: time.sleep(30 * (1 + min(k, 4))); continue
        elif code not in ('200', '206', '416'):
            note = f'try {k + 1}'; time.sleep(15); continue
        break
    new = not LOG.exists()
    with open(LOG, 'a', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        if new: w.writerow(['host', 'robots_url', 'robots_rule_relevant', 'decision', 'url_fetched', 'http', 'bytes', 'dest', 'datetime_ict', 'note'])
        w.writerow([host, rurl, rule, 'ALLOWED', url, code, size, str(dest).replace('\\', '/').split('NEW60/')[-1], now(), note])
    access('download_end', dest, f'http {code} {note}')
    print(code, size, name, note, flush=True)
    time.sleep(delay)
    return code


if __name__ == '__main__':
    g = sys.argv[1]
    sub = ''
    if g in GROUPS: items = GROUPS[g]
    else:
        sub = sys.argv[2] if len(sys.argv) > 2 and '|' not in sys.argv[2] else ''
        items = [tuple(a.split('|')) for a in sys.argv[1:] if '|' in a]
    for u, n in items:
        fetch(u, n, sub)
