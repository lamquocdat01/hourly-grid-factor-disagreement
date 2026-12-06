"""P3b Viec 4 — self-checks on P3b/paper using the P3 check functions (imported, not edited); all outputs go to P3b/.
  text    : word counts, figures/tables, forbidden words (P3 list + 'conflicting', 'pre-registered', 'preregistered'), long sentences,
            H2/H3(ii) paragraphs carry 'not supported'.                                  -> P3b/check_text.csv
  numbers : hand-typed digits in main/SI tex; PDF numeric tokens not in P3b/numbers.json.    -> P3b/check_numbers.csv
  refs    : DOI entries via Crossref/DataCite (verify_refs.remote, generic client name, no email); URL entries HTTP status
            (robots.txt of each host checked in earlier phases; zenodo Crawl-delay 10 s).   -> P3b/verify_refs_P3b.csv
Usage: python p3b_checks.py text|numbers|refs"""
import re, sys, json, time, difflib
import requests, pandas as pd
from common import ROOT
import p3_check_text as ct, p3_check_numbers as cn

P3B = ROOT / 'P3b'; PAP = P3B / 'paper'
ct.PAP = PAP; cn.PAP = PAP
FORBID = ct.FORBID + [r'\bconflicting\b', r'pre-?registered', r'\bpre-?registration\b']
EQUIV = dict(ct.EQUIV, **{'tab:m1': 300})


def text():
    M = ct.macros(); raw = (PAP / 'main.tex').read_text(encoding='utf-8')
    tabs = {k: (PAP / 'tables' / f'{k}.tex').read_text(encoding='utf-8') for k in ['table1_hypotheses', 'table2_m1']}
    ab = raw.split('%WC:abstract')[1].split('%WC:end')[0]
    body = raw.split('%WC:body')[1].split('%WC:endbody')[0]
    body_nofloat = re.sub(r'\\begin\{(figure\*?|table\*?)\}.*?\\end\{\1\}', ' ', body, flags=re.S)
    for k in tabs: body_nofloat = body_nofloat.replace('\\input{tables/%s.tex}' % k, ' ')
    caps = ct.captions(raw) + sum((ct.captions(v) for v in tabs.values()), [])
    A = ct.plain(ct.expand(ab, M)); Bd = ct.plain(ct.expand(body_nofloat, M)); C = [(l, ct.plain(ct.expand(c, M))) for l, c in caps]
    wa, wb, wc = ct.words(A), ct.words(Bd), sum(ct.words(c) for _, c in C)
    nfig = len(re.findall(r'\\begin\{figure\*?\}', raw)); ntab = sum(len(re.findall(r'\\begin\{table\*?\}', v)) for v in tabs.values())
    eq = sum(EQUIV.get(l, 300) for l, _ in C)
    rows = [('words_abstract', wa, '150-200'), ('words_body', wb, ''), ('words_captions', wc, ''),
            ('total_text (abstract+body+captions)', wa + wb + wc, '<= 5700'),
            ('total_with_equivalents (text + 300/600 per figure/table)', wa + wb + wc + eq, '<= 7000'),
            ('main_figures', nfig, '4'), ('main_tables', ntab, '2'), ('equivalents_words', eq, '')]
    si = ct.plain(ct.expand(re.sub(r'\\input\{[^}]*\}', ' ', (PAP / 'supplement.tex').read_text(encoding='utf-8')), M))
    si += ' ' + ' '.join(ct.plain(ct.expand(f.read_text(encoding='utf-8'), M)) for f in (PAP / 'tables').glob('si_*.tex'))
    full = ct.plain(ct.expand(raw, M)) + ' ' + ' '.join(ct.plain(ct.expand(v, M)) for v in tabs.values())
    hits = []
    for pat in FORBID:
        for src, txt in (('main', full), ('SI', si)):
            for m in re.finditer(pat, txt, re.I): hits.append(f'{src}: "{txt[max(0, m.start() - 40):m.end() + 40]}"')
    rows.append(('forbidden_hits', len(hits), '0'))
    code_names = [m.group(0) for m in re.finditer(r'common\.TZ|0e\+00|\$-\$0\.00\b|-0\.00\b|\b[a-z]+_[a-z_]+\b', si)]
    rows.append(('SI_code_names_or_negative_zero', len(code_names), '0'))
    conf_bad = [s for s in ct.sentences(A + ' ' + Bd) if re.search(r'\bconfirm', s, re.I) and re.search(r'H2|H3\(ii\)', s)]
    rows.append(('confirmed_with_H2_or_H3ii', len(conf_bad), '0'))
    long = [(len(s.split()), s) for s in ct.sentences(A + ' ' + Bd + ' ' + ' '.join(c for _, c in C)) if len(s.split()) > 35]
    rows.append(('sentences_gt_35_words', len(long), '0'))
    paras = [ct.plain(ct.expand(p, M)) for p in re.split(r'\n\s*\n', ab + '\n\n' + body_nofloat + '\n\n' + tabs['table1_hypotheses'])]
    miss = [p[:120] for p in paras if re.search(r'\bH2\b|H3\(ii\)', p) and not re.search(r'not supported', p)]
    rows.append(('H2_H3ii_paragraphs_without_not_supported', len(miss), '0'))
    ph = len(re.findall(r'post hoc', full, re.I)); rows.append(('post_hoc_labels_main', ph, '>= 1'))
    df = pd.DataFrame(rows, columns=['check', 'value', 'target']); df.to_csv(P3B / 'check_text.csv', index=False, encoding='utf-8')
    print(df.to_string(index=False))
    for h in hits: print('FORBIDDEN', h)
    for c in code_names: print('CODE/ZERO', c)
    for n, s in long: print('LONG', n, s[:160])
    for p in miss: print('H2/H3ii no "not supported":', p)
    for s in conf_bad: print('CONFIRMED near H2/H3ii:', s[:160])
    (P3B / 'abstract_plain.txt').write_text(A, encoding='utf-8')


def numbers():
    J = json.load(open(P3B / 'numbers.json', encoding='utf-8')); tok = set()
    for v in J.values(): tok.update(re.findall(r'\d+(?:\.\d+)?', str(v['text'])))
    hand = sum((cn.tex_hand_numbers(PAP / f) for f in ['main.tex', 'supplement.tex', 'tables/table1_hypotheses.tex', 'tables/table2_m1.tex']), [])
    bad = cn.pdf_check(PAP / 'main.pdf', tok)
    rows = [{'check': 'tex_hand_typed', 'file': f, 'line': i, 'token': s, 'context': l} for f, i, s, l in hand]
    rows += [{'check': 'pdf_not_in_numbers_json', 'file': f, 'line': '', 'token': s, 'context': c} for f, s, c in bad]
    df = pd.DataFrame(rows, columns=['check', 'file', 'line', 'token', 'context']); df.to_csv(P3B / 'check_numbers.csv', index=False, encoding='utf-8')
    print(f'tex hand-typed numbers: {len(hand)}; pdf tokens not in numbers.json: {len(bad)}')
    print(df.to_string(index=False)[:6000])


def refs():
    from verify_refs import parse, remote, norm, UA
    rows = []
    for e in parse(PAP / 'refs.bib'):
        if e['doi']:
            src, t, ys = remote(e['doi']); a, b = norm(e['title']), norm(t)
            tm = bool(b) and (a == b or a in b or b in a or difflib.SequenceMatcher(None, a, b).ratio() >= 0.9)
            ym = int(str(e['year'])[:4]) in {int(y) for y in ys if y}
            rows.append({**e, 'registry': src, 'remote_title': t, 'remote_years': sorted(ys), 'title_match': tm, 'year_match': ym, 'match': tm and ym})
        else:
            if 'zenodo.org' in e['url']: time.sleep(10)
            try: st = requests.get(e['url'], headers=UA, timeout=30).status_code
            except Exception as x: st = type(x).__name__
            rows.append({**e, 'registry': f'URL HTTP {st}', 'remote_title': '', 'remote_years': '', 'title_match': '', 'year_match': '', 'match': ''})
        time.sleep(0.5)
    d = pd.DataFrame(rows); d.to_csv(P3B / 'verify_refs_P3b.csv', index=False, encoding='utf-8')
    D = d[d.doi != '']
    print(f"entries {len(d)}; DOI {len(D)}; DOI match {D['match'].astype(bool).sum()}/{len(D)}; URL entries {len(d) - len(D)}")
    print(d[d['match'] != True][['key', 'registry', 'title_match', 'year_match', 'remote_years', 'year']].to_string())


if __name__ == '__main__':
    {'text': text, 'numbers': numbers, 'refs': refs}[sys.argv[1]]()
