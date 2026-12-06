"""B3 figures (PNG + data CSV) from s0 outputs."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import *
FIG = S0 / 'fig'; FIG.mkdir(exist_ok=True)
d1 = pd.read_csv(S0 / 'd1_scope2.csv'); d2 = pd.read_csv(S0 / 'd2_ranking.csv'); dec = pd.read_csv(S0 / 'd1_decomposition.csv')
z = pd.read_csv(S0 / 'zone_hours.csv'); summ = pd.read_csv(S0 / 'd1_summary_by_ba.csv')
bas = list(summ.ba)
# 1 D1 box
fig, ax = plt.subplots(figsize=(8, 4))
ax.boxplot([d1[d1.ba == b].D1_core * 100 for b in bas], tick_labels=bas)
ax.axhline(5, color='k', ls='--', lw=1); ax.set_yscale('log'); ax.set_ylabel('D1 (%) S1,S2,S3r, log scale'); ax.set_title('Annual Scope 2 spread across hourly sources (50 profiles/BA)')
fig.tight_layout(); fig.savefig(FIG / 'fig1_D1_by_BA.png', dpi=150); d1[['ba', 'pid', 'btype', 'D1_core']].to_csv(FIG / 'fig1_data.csv', index=False)
# 2 tau by BA and pair
y = d2[d2.period == 'year']; pairs = ['tau_S1_S2', 'tau_S1_S3r', 'tau_S2_S3r', 'tau_S2_S3o']
med = y.groupby('ba')[pairs].median().reindex(bas)
fig, ax = plt.subplots(figsize=(9, 4)); w = 0.2; x = np.arange(len(bas))
for i, p in enumerate(pairs): ax.bar(x + (i - 1.5) * w, med[p], w, label=p.replace('tau_', ''))
ax.axhline(0.9, color='k', ls='--', lw=1); ax.set_xticks(x, bas); ax.set_ylim(0, 1.02); ax.set_ylabel('median Kendall tau (30 shift options)'); ax.legend(fontsize=8, ncol=4)
fig.tight_layout(); fig.savefig(FIG / 'fig2_tau_by_BA_pair.png', dpi=150); med.to_csv(FIG / 'fig2_data.csv')
# 3 decomposition
dd = dec.set_index('ba').reindex(bas)
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(bas, dd.D1_core_med * 100, color='lightgrey', label='D1 core (S1,S2,S3r)')
ax.plot(bas, dd.D1_gen_med * 100, 'o', label='same basis: S2 vs S3r')
ax.plot(bas, dd.D1_resid_med * 100, 's', label='+ same fuel factors: S2 vs S3o (residual)')
ax.axhline(2, color='k', ls=':', lw=1); ax.set_yscale('log'); ax.set_ylabel('median D1 (%)'); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(FIG / 'fig3_K2_decomposition.png', dpi=150); dd.to_csv(FIG / 'fig3_data.csv')
# 4 heatmaps for 2 BAs with largest median D1
top = list(summ.sort_values('D1_med', ascending=False).ba[:2])
fig, axs = plt.subplots(1, 2, figsize=(11, 4))
for ax, b in zip(axs, top):
    m = z[z.ba == b].pivot(index='month', columns='hour', values='range_rel_core') * 100
    im = ax.imshow(m, aspect='auto', cmap='viridis'); ax.set_title(f'{b}: (max-min)/mean of S1,S2,S3r (%)')
    ax.set_xlabel('local hour'); ax.set_ylabel('month'); ax.set_yticks(range(12), range(1, 13)); fig.colorbar(im, ax=ax)
fig.tight_layout(); fig.savefig(FIG / 'fig4_zone_heatmap_top2.png', dpi=150); z[z.ba.isin(top)].to_csv(FIG / 'fig4_data.csv', index=False)
print('figs ok', top)
