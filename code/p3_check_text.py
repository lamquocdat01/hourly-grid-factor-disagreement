"""P3 Viec 6 — text checks on P3/paper/main.tex (and supplement.tex for forbidden words):
word counts (abstract, body, captions; totals by two methods), number of main figures/tables, forbidden words/claims,
sentences > 35 words, every mention of H2 / H3(ii) carries 'not supported'. Writes P3/check_text.csv and prints a summary.
Usage: python p3_check_text.py"""
import re, json
import pandas as pd
from common import ROOT

PAP = ROOT / 'P3' / 'paper'
FORBID = [r'\bfirst\b', r'\bnovel\b', r'no prior stud', r'independent axes', r'avoided emissions', r'\bvalidated\b',
          r'timing effect', r'within[- ]fuel group', r'within-fuel variation dominates', r'within[- ]fuel']
EQUIV = {'fig:schematic': 300, 'fig:cs': 600, 'fig:decomp': 300, 'fig:m1': 300, 'tab:hyp': 600}   # one column 300, two column 600


def macros():
    M = {}
    for l in (PAP / 'numbers.tex').read_text(encoding='utf-8').splitlines():
        m = re.match(r'\\newcommand\{\\(\w+)\}\{(.*)\}$', l)
        if m: M[m.group(1)] = m.group(2)
    M.update({'CO': 'CO2', 'COe': 'CO2e'})
    return M


def expand(t, M):
    t = re.sub(r'(?<!\\)%.*', '', t)
    for _ in range(3):
        t = re.sub(r'\\([A-Za-z]+)(\{\})?', lambda m: M[m.group(1)] if m.group(1) in M else m.group(0), t)
    return t


def plain(t):
    t = re.sub(r'\\(cite|ref|label|includegraphics)(\[[^\]]*\])?\{[^}]*\}', '', t)
    t = re.sub(r'~', ' ', t)
    t = re.sub(r'\$[^$]*\$', ' X ', t)                       # inline math = one token
    t = re.sub(r'\\(textsubscript|textbf|emph|texttt)\{([^}]*)\}', r'\2', t)
    t = re.sub(r'\\begin\{[^}]*\}(\[[^\]]*\])?|\\end\{[^}]*\}', ' ', t)
    t = re.sub(r'\\[A-Za-z]+\*?(\[[^\]]*\])?', ' ', t)
    t = t.replace('{', '').replace('}', '').replace('\\%', '%').replace('\\', ' ').replace('--', '\u2013').replace('``', '"').replace("''", '"')
    return re.sub(r'\s+', ' ', t).strip()


def words(t):
    return len([w for w in t.split() if re.search(r'[A-Za-z0-9]', w)])


def captions(t):
    out = []
    for m in re.finditer(r'\\caption\{', t):
        i = m.end(); d = 1; j = i
        while d: d += {'{': 1, '}': -1}.get(t[j], 0); j += 1
        lab = re.search(r'\\label\{([^}]*)\}', t[j:j + 200]); out.append((lab.group(1) if lab else '?', t[i:j - 1]))
    return out


def sentences(t):
    t = re.sub(r'\b(et al|e\.g|i\.e|vs|Fig)\.', lambda m: m.group(0).replace('.', '\u2024'), t)
    return [s.strip() for s in re.split(r'(?<=[.?!])\s+(?=[A-Z(\\])', t) if s.strip()]


def main():
    M = macros(); raw = (PAP / 'main.tex').read_text(encoding='utf-8')
    tab = (PAP / 'tables' / 'table1_hypotheses.tex').read_text(encoding='utf-8')
    ab = raw.split('%WC:abstract')[1].split('%WC:end')[0]
    body = raw.split('%WC:body')[1].split('%WC:endbody')[0]
    body_nofloat = re.sub(r'\\begin\{(figure\*?|table\*?)\}.*?\\end\{\1\}', ' ', body, flags=re.S).replace('\\input{tables/table1_hypotheses.tex}', ' ')
    caps = captions(raw) + captions(tab)
    A = plain(expand(ab, M)); Bd = plain(expand(body_nofloat, M)); C = [(l, plain(expand(c, M))) for l, c in caps]
    wa, wb, wc = words(A), words(Bd), sum(words(c) for _, c in C)
    nfig = len(re.findall(r'\\begin\{figure\*?\}', raw)); ntab = len(re.findall(r'\\begin\{table\*?\}', tab)) + len(re.findall(r'\\begin\{table\*?\}', raw))
    eq = sum(EQUIV.get(l, 300) for l, _ in C)
    rows = [('words_abstract', wa, '150-200'), ('words_body', wb, ''), ('words_captions', wc, ''),
            ('total_text (abstract+body+captions)', wa + wb + wc, '<= 5700'),
            ('total_with_equivalents (text + 300/600 per figure/table)', wa + wb + wc + eq, '<= 7000'),
            ('main_figures', nfig, '4'), ('main_tables', ntab, '1'), ('equivalents_words', eq, '')]
    # forbidden words (main + SI, expanded)
    si = plain(expand((PAP / 'supplement.tex').read_text(encoding='utf-8'), M))
    full = plain(expand(raw, M)) + ' ' + plain(expand(tab, M))
    hits = []
    for pat in FORBID:
        for src, txt in (('main', full), ('SI', si)):
            for m in re.finditer(pat, txt, re.I): hits.append(f'{src}: "{txt[max(0, m.start() - 40):m.end() + 40]}"')
    rows.append(('forbidden_hits', len(hits), '0'))
    # 'confirmed' only for H1 / H3(i)
    conf_bad = [s for s in sentences(A + ' ' + Bd) if re.search(r'\bconfirm', s, re.I) and re.search(r'H2|H3\(ii\)', s)]
    rows.append(('confirmed_with_H2_or_H3ii', len(conf_bad), '0'))
    # long sentences (abstract + body + captions)
    long = [(len(s.split()), s) for s in sentences(A + ' ' + Bd + ' ' + ' '.join(c for _, c in C)) if len(s.split()) > 35]
    rows.append(('sentences_gt_35_words', len(long), '0'))
    # H2 / H3(ii) mentions -> paragraph contains 'not supported'
    paras = [plain(expand(p, M)) for p in re.split(r'\n\s*\n', ab + '\n\n' + body_nofloat + '\n\n' + tab)]
    miss = [p[:120] for p in paras if re.search(r'\bH2\b|H3\(ii\)', p) and not re.search(r'not supported', p)]
    rows.append(('H2_H3ii_paragraphs_without_not_supported', len(miss), '0'))
    df = pd.DataFrame(rows, columns=['check', 'value', 'target'])
    df.to_csv(ROOT / 'P3' / 'check_text.csv', index=False, encoding='utf-8')
    print(df.to_string(index=False))
    for h in hits: print('FORBIDDEN', h)
    for n, s in long: print('LONG', n, s[:160])
    for p in miss: print('H2/H3ii no "not supported":', p)
    for s in conf_bad: print('CONFIRMED near H2/H3ii:', s[:160])
    (ROOT / 'P3' / 'abstract_plain.txt').write_text(A, encoding='utf-8')


if __name__ == '__main__':
    main()
