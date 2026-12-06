"""P2 Viec 4: secondary (descriptive) tables and figures from P2/conf_*.csv (+ P1/P1b discovery tables for comparison).
Usage: python p2_secondary.py [tag]"""
import sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from common import ROOT, BAS as S0BAS
from p2_analysis import P2, wcsv, UNSEEN

FIG = P2 / 'fig'
BLOCKS = (2, 4, 6)


def rd(n, tag=''): return pd.read_csv(P2 / f'{n}{tag}.csv', comment='#')


def main(tag=''):
    ex = rd('exclusions', tag); v = ex[~ex.excluded][['set', 'ba', 'year']]
    e1 = rd('conf_e1', tag).merge(v, on=['ba', 'year']); e3 = rd('conf_e3', tag).merge(v, on=['ba', 'year'])
    e3s = rd('conf_e3s', tag).merge(v, on=['ba', 'year']); e3a = rd('conf_e3a', tag).merge(v, on=['ba', 'year'])
    m1s4 = rd('conf_m1s4', tag).merge(v, on=['ba', 'year']); a1 = rd('conf_a1', tag).merge(v, on=['ba', 'year'])
    b1 = rd('conf_b1', tag).merge(v, on=['ba', 'year']); dd = rd('conf_dd', tag).merge(v, on=['ba', 'year'])
    e2t = rd('conf_e2t', tag).merge(v, on=['ba', 'year']); lv = rd('conf_lv', tag)
    # 1. level and Scope 2 total; S4
    flat = m1s4[m1s4.load == 'flat'][['ba', 'year', 'S4_within_core_range'] + [c for c in m1s4.columns if c.startswith('S4_vs_')]]
    lev = e1[['set', 'ba', 'year', 'L', 'mu_S1', 'mu_S2', 'mu_S3r', 'S4_ba'] + [c for c in e1.columns if c.startswith('rel_')]].merge(flat, on=['ba', 'year'])
    wcsv(lev, 'secondary_level_scope2', tag)
    # 2. timing descriptors
    main_ = e3[(e3.load == 'bdg2') & (e3['shift'] == 0.10) & (e3.threshold == 0.10)]
    sec = e3s[(e3s.load == 'bdg2') & (e3s['shift'] == 0.10) & (e3s.threshold == 0.10) & (e3s.block_h == 4)]
    tim = e1[['set', 'ba', 'year', 'T', 'timing_1_minus_tau']].merge(
        main_[main_.block_h == 4][['ba', 'year', 'CS_med', 'BD_best_med', 'benefit_best_pct_E']], on=['ba', 'year']).merge(
        sec[['ba', 'year', 'regret_rel_med', 'regret_abs_pct_E_med']], on=['ba', 'year'])
    ar = e3a[(e3a.load == 'bdg2') & (e3a['shift'] == 0.10)].pivot_table(index=['ba', 'year'], columns='archetype', values='CS_med').add_prefix('arch_CS_').reset_index()
    tim = tim.merge(ar, on=['ba', 'year']); wcsv(tim, 'secondary_timing', tag)
    # 3. A1 closure (negative finding of P1b): replicate?
    m = a1[(~a1.normalised) & (a1.block_h == 4) & (~a1.level_check_fail)]
    cl = m.groupby(['set', 'ba']).agg(closure_S3h_med=('closure_S3h', 'median'), closure_S3d_med=('closure_S3d', 'median'),
                                      closure_gas_med=('closure_S3h_gas', 'median'), closure_coal_med=('closure_S3h_coal', 'median'), n_years=('year', 'size')).reset_index()
    nl = a1[(~a1.normalised) & (a1.block_h == 4)].groupby('ba').level_check_fail.sum().rename('n_level_check_fail')
    cl = cl.merge(nl, left_on='ba', right_index=True, how='left'); wcsv(cl, 'secondary_a1_closure', tag)
    dsh = dd.groupby(['set', 'ba'])[['contrib_a', 'contrib_b', 'contrib_c', 'contrib_d', 'contrib_r_prime', 'share_d_of_abs']].median().reset_index()
    wcsv(dsh, 'secondary_d_decomp', tag)
    # 4. theta
    t4 = b1[(b1.load == 'bdg2') & (b1.block_h == 4)]
    th = t4.groupby(['set', 'ba']).theta_pctE_med.agg(['median', 'min', 'max', 'mean', 'std', 'size']).reset_index()
    th['cv'] = np.where(th['mean'] > 0, th['std'].fillna(0) * np.sqrt((th['size'] - 1).clip(lower=0) / th['size'].clip(lower=1)) / th['mean'].where(th['mean'] > 0, 1), 0.0)
    th['range_pp'] = (th['max'] - th['min']) * 100; th['stable_cv'] = th.cv <= 0.5; th['stable_abs_0p5pp'] = th.range_pp <= 0.5
    wcsv(th, 'secondary_theta', tag)
    # 5. M1
    M = []
    for (ba, y), d in main_.groupby(['ba', 'year']):
        Lv = float(e1[(e1.ba == ba) & (e1.year == y)].L.iloc[0]); nb = int((d.CS_med >= 0.25).sum())
        hiL, hiT = Lv >= 0.05, nb >= 2
        cell = {(False, False): 'one source suffices', (True, False): 'report range for Scope 2 total',
                (False, True): 'report range for load-shift claims', (True, True): 'both'}[(hiL, hiT)]
        M.append({'set': d.set.iloc[0], 'ba': ba, 'year': y, 'L': Lv, 'n_blocks_CS_ge25': nb, 'cell': cell})
    m1 = pd.DataFrame(M); m1['cell_stable'] = m1.ba.map(m1.groupby('ba').cell.nunique().eq(1)); wcsv(m1, 'secondary_m1', tag)
    # summary lines
    S = []
    S.append({'item': 'A1 replicate: BAs with median closure_S3h >= 0.5 (4 h)', 'value': f"{int((cl.closure_S3h_med >= 0.5).sum())}/{len(cl)}",
              'detail': f"max {cl.closure_S3h_med.max():.3f} ({cl.loc[cl.closure_S3h_med.idxmax(), 'ba']}); median {cl.closure_S3h_med.median():.3f}; S3d max {cl.closure_S3d_med.max():.3f}"})
    S.append({'item': 'theta stable by CV<=0.5 (BAs with >=3 valid years)', 'value': f"{int(th[th['size'] >= 3].stable_cv.sum())}/{int((th['size'] >= 3).sum())}",
              'detail': f"abs range<=0.5pp: {int(th[th['size'] >= 3].stable_abs_0p5pp.sum())}/{int((th['size'] >= 3).sum())}"})
    S.append({'item': 'M1 cells (valid conf. BA-years)', 'value': '; '.join(f'{k}: {v}' for k, v in m1.cell.value_counts().items()),
              'detail': f"BAs with same cell in all valid years: {int(m1.groupby('ba').cell.nunique().eq(1).sum())}/{m1.ba.nunique()}"})
    S.append({'item': 'S4 within core range (flat load)', 'value': f"{int(lev.S4_within_core_range.sum())}/{len(lev)}", 'detail': ''})
    S.append({'item': 'L >= 5 % (valid conf. BA-years)', 'value': f"{int((lev.L >= 0.05).sum())}/{len(lev)}", 'detail': f"median L {lev.L.median():.3f}"})
    S.append({'item': 'BD at consensus-best option < 1 (4 h)', 'value': f"{int((tim.BD_best_med < 1).sum())}/{len(tim)}", 'detail': f"median BD {tim.BD_best_med.median():.2f}; median benefit {tim.benefit_best_pct_E.median() * 100:.2f} % E"})
    wcsv(pd.DataFrame(S), 'secondary_summary', tag)
    if not tag: figures(main_, m1, lev)


def figures(main_, m1, lev):
    FIG.mkdir(exist_ok=True)
    disc = pd.read_csv(ROOT / 'P1' / 'e3_claim_spread.csv', comment='#')
    disc = disc[(disc.load == 'bdg2') & (disc['shift'] == 0.10) & (disc.threshold == 0.10) & (disc.block_h == 4)]
    c4 = main_[main_.block_h == 4]
    g = c4.groupby(['set', 'ba']).CS_med.median().reset_index().sort_values('CS_med', ascending=False)
    fig, ax = plt.subplots(figsize=(13, 4.8))
    x = np.arange(len(g)); col = np.where(g.set == 'a', '#1f77b4', '#ff7f0e')
    ax.bar(x, g.CS_med * 100, color=col)
    dm = disc.groupby('ba').CS_med.median()
    for i, r in enumerate(g.itertuples()):
        if r.ba in dm.index: ax.plot(i, dm[r.ba] * 100, 'k_', ms=12, mew=2)
    ax.axhline(25, color='grey', ls='--', lw=0.8); ax.set_yscale('log'); ax.set_xticks(x); ax.set_xticklabels(g.ba, rotation=90, fontsize=7)
    ax.set_ylabel('claim spread CS (%, log), 4 h block\nmedian over valid years')
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    ax.legend(handles=[Patch(color='#1f77b4', label='(a) S0 BAs, 2023'), Patch(color='#ff7f0e', label='(b) unseen BAs, 2019-2023'),
                       Line2D([], [], color='k', marker='_', ls='', ms=12, mew=2, label='discovery 2019-2022 (P1)')], fontsize=8)
    ax.set_title('CS by BA: confirmation vs discovery (BDG2, shift 10 %, materiality 10 %) - CONFIRMATORY', fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / 'cs_by_ba.png', dpi=150); plt.close(fig)
    cells = ['one source suffices', 'report range for Scope 2 total', 'report range for load-shift claims', 'both']
    tab = m1.groupby('ba').cell.agg(lambda s: s.value_counts().idxmax()).rename('modal_cell').to_frame()
    tab['share_modal'] = m1.groupby('ba').cell.agg(lambda s: s.value_counts().iloc[0] / len(s)); tab['L_med'] = m1.groupby('ba').L.median()
    tab['k'] = tab.modal_cell.map({c: i for i, c in enumerate(cells)}); tab = tab.sort_values(['k', 'L_med'])
    fig, ax = plt.subplots(figsize=(6, 11))
    cmap = ['#cfe8cf', '#fde0a6', '#a6c8fd', '#f4a6a6']
    for i, r in enumerate(tab.itertuples()):
        ax.barh(i, 1, color=cmap[r.k]); ax.text(0.02, i, f'{r.Index}  ({r.share_modal:.0%} of years; L {r.L_med * 100:.1f} %)', va='center', fontsize=7)
    ax.set_yticks([]); ax.set_xticks([]); ax.set_ylim(-0.5, len(tab) - 0.5)
    ax.legend(handles=[Patch(color=cmap[i], label=c) for i, c in enumerate(cells)], fontsize=7, loc='upper center', bbox_to_anchor=(0.5, -0.01))
    ax.set_title('M1 reporting cell by BA (modal over valid confirmation years) - CONFIRMATORY', fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / 'm1_cells.png', dpi=150); plt.close(fig)
    p7 = P2 / 'secondary_s7.csv'
    if p7.exists():
        s7 = pd.read_csv(p7, comment='#'); s7 = s7[s7.status == 'ok']
        fig, axs = plt.subplots(1, 2, figsize=(12, 5))
        ax = axs[0]
        lo = s7[['mu_S1', 'mu_S2', 'mu_S3r']].min(1); hi = s7[['mu_S1', 'mu_S2', 'mu_S3r']].max(1); mid = (lo + hi) / 2
        o = np.argsort(mid.to_numpy()); xx = np.arange(len(s7))
        ax.vlines(xx, lo.to_numpy()[o], hi.to_numpy()[o], color='grey', lw=2, label='core range S1-S3r (CO2e)')
        ax.scatter(xx, s7.S7g_e_mu.to_numpy()[o], s=6, color='r', label='S7 generated x CO2e/CO2', zorder=3)
        ax.set_xlabel('BA-year (sorted)'); ax.set_ylabel('annual mean (kg/MWh)'); ax.legend(fontsize=8); ax.set_title('S7 vs core range: level', fontsize=9)
        ax = axs[1]
        ax.scatter(s7.T_core, s7.S7g_rms_to_nearest, s=8, c=np.where(s7.set == 'discovery', 'k', np.where(s7.set == 'a', '#1f77b4', '#ff7f0e')))
        ax.plot([0, s7.T_core.max()], [0, s7.T_core.max()], 'k--', lw=0.7)
        ax.set_xlabel('timing gap T among core'); ax.set_ylabel('RMS distance of S7 profile to nearest core profile'); ax.set_title('S7 vs core: timing (black = discovery BA-years)', fontsize=9)
        fig.suptitle('S7 (EIA hourly CO2, fixed annual fuel factors) vs core sources - secondary', fontsize=9)
        fig.tight_layout(); fig.savefig(FIG / 's7_vs_core.png', dpi=150); plt.close(fig)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
