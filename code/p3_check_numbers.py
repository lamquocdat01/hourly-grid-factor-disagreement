"""P3 Viec 6 — numbers check.
(1) TeX level: in main.tex and supplement.tex (comments removed, \\input tables excluded), any digit outside a macro is reported unless it
    matches a whitelisted label pattern (source names S1..S7/S2e/S3r..., hypothesis names H1(a)..H3(ii), Scope 2, CO$_2$, 24/7, EIA-930,
    SHA-256, ORCID, \\tfrac12, LaTeX lengths/options). Table 1 must use macros only; SI tables are generated from CSVs by p3_figs.py.
(2) PDF level: every numeric token in main.pdf before 'References' (after removing whitelisted labels) must equal a token of numbers.json
    text values, or be a citation/figure/table/page number (integer <= max(#refs, #pages)).
Writes P3/check_numbers.csv. Usage: python p3_check_numbers.py"""
import re, json, subprocess
import pandas as pd
from common import ROOT

PAP = ROOT / 'P3' / 'paper'
WL = [r'S[1-7](?:[a-z]{1,2}|_?h|_?d)?\b', r'H[123](?:\((?:a|b|i|ii)\))?', r'Scope 2', r'CO\$_2\$e?', r'CO_?2e?', r'CO2e?', r'24/7', r'EIA-930',
      r'SHA-256', r'0009-0004-5432-9343', r'\\tfrac12', r'secnumdepth\}\{1\}', r'\d+(?:\.\d+)?in\b', r'\d+pt', r'onecolumn', r'version=4', r'T1',
      r'\(\\?u2212\)', r'[A-Z]{2,}\d', r'\\begin\{[^}]*\}\[[^\]]*\]', r'Genome Project 2', r'\bM1\b', r'\d+(?:\.\d+)?cm']
FIGTICKS = {'300', '100', '25', '10', '0.00', '0.25', '0.50', '0.75', '1.00', '2019', '2020', '2021', '2022', '2023'}   # tick and year labels drawn inside figures


def tex_hand_numbers(path):
    t = path.read_text(encoding='utf-8')
    t = re.sub(r'(?<!\\)%.*', '', t)
    t = re.sub(r'\\input\{[^}]*\}', '', t)
    t = re.sub(r'\\(cite|ref|label|includegraphics|bibliography|documentclass|usepackage)(\[[^\]]*\])?\{[^}]*\}', '', t)
    t = re.sub(r'\\[A-Za-z]+', '', t)                       # macros (numbers.tex values never appear literally)
    t = re.sub(r'\$[^$]*\$', ' ', t)                        # formula constants inside math (1 - ratio, 1/2) are not data
    for w in WL: t = re.sub(w, ' ', t)
    out = []
    for i, line in enumerate(t.splitlines(), 1):
        for m in re.finditer(r'\d+(?:[.,]\d+)?', line): out.append((path.name, i, m.group(0), line.strip()[:100]))
    return out


def json_tokens():
    J = json.load(open(ROOT / 'P3' / 'numbers.json', encoding='utf-8'))
    tok = set()
    for v in J.values():
        tok.update(re.findall(r'\d+(?:\.\d+)?', str(v['text'])))
    return tok


def pdf_check(pdf, J):
    txt = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True).stdout.decode('utf-8', 'replace')
    txt = txt.replace('\r', ''); body = re.split(r'\n\s*References\s*\n', txt)[0]
    pages = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', str(pdf)], capture_output=True).stdout.decode()).group(1))
    nref = len(re.findall(r'@\w+\{', (PAP / 'refs.bib').read_text(encoding='utf-8')))
    for w in WL: body = re.sub(w, ' ', body)
    body = re.sub(r'\[EMAIL[^\]]*\]', ' ', body)
    bad = []
    for m in re.finditer(r'\d+(?:\.\d+)?', body):
        s = m.group(0)
        if s in J or s in FIGTICKS: continue
        if re.fullmatch(r'\d{4}\.\d', s) and s.split('.')[0] in J: continue   # year followed by a citation superscript
        if '.' not in s and int(s) <= max(nref, pages): continue
        bad.append((pdf.name, s, body[max(0, m.start() - 50):m.end() + 30].replace('\n', ' ')))
    return bad


def main():
    rows = []
    hand = tex_hand_numbers(PAP / 'main.tex') + tex_hand_numbers(PAP / 'supplement.tex') + tex_hand_numbers(PAP / 'tables' / 'table1_hypotheses.tex')
    J = json_tokens(); bad = pdf_check(PAP / 'main.pdf', J)
    for f, i, s, l in hand: rows.append({'check': 'tex_hand_typed', 'file': f, 'line': i, 'token': s, 'context': l})
    for f, s, c in bad: rows.append({'check': 'pdf_not_in_numbers_json', 'file': f, 'line': '', 'token': s, 'context': c})
    df = pd.DataFrame(rows, columns=['check', 'file', 'line', 'token', 'context'])
    df.to_csv(ROOT / 'P3' / 'check_numbers.csv', index=False, encoding='utf-8')
    print(f'tex hand-typed numbers: {len(hand)}; pdf tokens not in numbers.json: {len(bad)}')
    print(df.to_string(index=False)[:4000])


if __name__ == '__main__':
    main()
