"""P1 supplementary (design deviation, exploratory): G1-style stability of the alternative timing axis 1 - tau_min
(P0 definition, column timing_1_minus_tau of P1/e1_level_timing.csv). Output P1/e1_stability_alt_tau.csv. Deterministic."""
import pandas as pd
from scipy.stats import spearmanr
from common import ROOT
P1 = ROOT / 'P1'
e = pd.read_csv(P1 / 'e1_level_timing.csv', comment='#')
rows = []
for sub, ex in (('all10', []), ('excl_BPAT_LDWP', ['BPAT', 'LDWP'])):
    d0 = e[~e.ba.isin(ex)]
    for y1, y2 in ((2019, 2020), (2020, 2021), (2021, 2022)):
        a = d0[d0.year == y1].set_index('ba').timing_1_minus_tau; b = d0[d0.year == y2].set_index('ba').timing_1_minus_tau.reindex(a.index)
        rows.append({'subset': sub, 'kind': 'adjacent_1-tau', 'years': f'{y1}-{y2}', 'spearman': spearmanr(a, b).statistic, 'n': len(a)})
    for y in (2019, 2020, 2021, 2022):
        d = d0[d0.year == y]
        rows.append({'subset': sub, 'kind': 'cross_L_1-tau', 'years': str(y), 'spearman': spearmanr(d.L, d.timing_1_minus_tau).statistic, 'n': len(d)})
with open(P1 / 'e1_stability_alt_tau.csv', 'w', newline='', encoding='utf-8') as f:
    f.write('# EXPLORATORY (kham pha) - supplementary, not in DESIGN; alternative timing axis 1 - tau_min\n')
    pd.DataFrame(rows).to_csv(f, index=False, float_format='%.10g', lineterminator='\n')
print(pd.DataFrame(rows).round(3).to_string())
