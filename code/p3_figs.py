"""P3 Viec 4 — figures (PDF vector + PNG 300 dpi), TOC graphic, Table 1 and SI tables (LaTeX), all read from P1/P1b/P2/P3 CSVs.
Palette: Okabe-Ito subset #0072B2 #E69F00 #009E73 #CC79A7 (validated with dataviz validate_palette.js: pass; CVD 7.6 between
#CC79A7/#009E73 -> every colour is paired with a marker shape or a letter, so figures read in greyscale). Text >= 8 pt.
Usage: python p3_figs.py"""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
from common import ROOT

P1, P1b, P2, P3 = ROOT / 'P1', ROOT / 'P1b', ROOT / 'P2', ROOT / 'P3'
OUT = P3 / 'paper' / 'figs'; TAB = P3 / 'paper' / 'tables'
R = lambda p: pd.read_csv(p, comment='#')
BLUE, ORANGE, GREEN, PINK, GREY, INK = '#0072B2', '#E69F00', '#009E73', '#CC79A7', '#9a9a9a', '#222222'
S0 = ['CISO', 'ERCO', 'PJM', 'MISO', 'NYIS', 'ISNE', 'SWPP', 'BPAT', 'LDWP', 'PACE']
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'], 'font.size': 8, 'axes.titlesize': 8,
                     'axes.labelsize': 8, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8, 'axes.linewidth': .6,
                     'xtick.major.width': .6, 'ytick.major.width': .6, 'pdf.fonttype': 42, 'axes.spines.top': False, 'axes.spines.right': False})
ONE, TWO = 3.33, 7.0


def save(fig, name):
    fig.savefig(OUT / f'{name}.pdf', bbox_inches='tight', pad_inches=.03); fig.savefig(OUT / f'{name}.png', dpi=300, bbox_inches='tight', pad_inches=.03); plt.close(fig)


def box(ax, x, y, w, h, txt, ec=INK, lw=.8, fc='white', bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.01,rounding_size=0.02', ec=ec, fc=fc, lw=lw))
    ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', fontsize=8, fontweight='bold' if bold else 'normal', color=INK)


def arrow(ax, x0, y0, x1, y1, lab='', off=(0, 0), color=INK):
    ax.annotate('', (x1, y1), (x0, y0), arrowprops=dict(arrowstyle='-|>', lw=.8, color=color, shrinkA=0, shrinkB=0))
    if lab: ax.text((x0 + x1) / 2 + off[0], (y0 + y1) / 2 + off[1], lab, fontsize=8, ha='center', va='center', color=INK, style='italic', fontweight='bold')


def fig1():
    fig, ax = plt.subplots(figsize=(ONE, 3.5)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    ax.text(0, 1.0, 'Hourly factor = generation by fuel × fuel rate', fontsize=8, fontweight='bold', va='top')
    ax.text(.245, .90, 'eGRID\nannual rate', fontsize=8, ha='center', va='top'); ax.text(.53, .90, 'OGE\nannual rate', fontsize=8, ha='center', va='top')
    ax.text(.86, .90, 'OGE plant\nhourly rates', fontsize=8, ha='center', va='top')
    ax.text(0, .685, 'EIA-930', fontsize=8, va='center'); ax.text(0, .515, 'OGE', fontsize=8, va='center')
    box(ax, .165, .63, .16, .11, 'S3r', ec=BLUE, lw=1.8, bold=True); box(ax, .45, .63, .16, .11, 'S3o')
    box(ax, .165, .46, .16, .11, 'S2e'); box(ax, .45, .46, .16, .11, 'S2a')
    arrow(ax, .325, .685, .45, .685, 'b', (0, .035)); arrow(ax, .245, .63, .245, .57, 'c', (-.035, 0))
    box(ax, .75, .46, .22, .11, 'S2', ec=BLUE, lw=1.8, bold=True); arrow(ax, .61, .515, .75, .515, 'r', (0, .035))
    box(ax, .75, .26, .22, .11, 'S1', ec=BLUE, lw=1.8, bold=True); arrow(ax, .86, .46, .86, .37, 'a', (-.035, 0))
    ax.text(.86, .245, 'consumption basis', fontsize=8, ha='center', va='top')
    ax.text(0, .40, 'a  basis (generation/consumption)\nb  fuel rate\nc  generation data\nr  within-fuel hourly rates,\n    fuel grouping', fontsize=8, va='top')
    ax.plot([0, 1], [.15, .15], color=GREY, lw=.6)
    ax.text(0, .12, 'Profile + shift option j → ΔE$_{j,s}$, s in {S1, S2, S3r} (blue)', fontsize=8, va='top')
    ax.text(0, .04, 'CS$_j$ = (max$_s$ ΔE$_{j,s}$ − min$_s$ ΔE$_{j,s}$) / |mean$_s$ ΔE$_{j,s}$|', fontsize=8, va='top')
    save(fig, 'fig1_schematic')


def cs_tables():
    e3 = R(P1 / 'e3_claim_spread.csv'); e3 = e3[(e3.load == 'bdg2') & (e3['shift'] == .1) & (e3.threshold == .1)]
    d = e3.pivot_table(index=['ba', 'year'], columns='block_h', values='CS_med').groupby('ba').median()
    a = R(P2 / 'h1_a.csv').set_index('ba')[['CS_med_2h', 'CS_med_4h', 'CS_med_6h', 'pass_year']]
    by = R(P2 / 'h1_b_years.csv'); byv = by[~by.excluded.astype(bool)]
    b = byv.groupby('ba')[['CS_med_2h', 'CS_med_4h', 'CS_med_6h']].median()
    hb = R(P2 / 'h1_b.csv').set_index('ba'); b = b.join(hb[['in_denominator', 'ba_pass', 'n_valid']], how='right')
    d.columns = ['CS_med_2h', 'CS_med_4h', 'CS_med_6h']
    g2 = R(P1 / 'gates_p1.csv'); g2 = g2[(g2.gate == 'G2') & (g2.subset == 'main bdg2/10%/thr10')].iloc[0].value
    d['pass'] = [ba in g2.split('|')[0] for ba in d.index]
    return d, a, b


def fig2():
    d, a, b = cs_tables()
    fig = plt.figure(figsize=(TWO, 4.9)); gs = fig.add_gridspec(2, 2, hspace=.55, wspace=.1)
    axs = [fig.add_subplot(gs[0, 0])]; axs.append(fig.add_subplot(gs[0, 1], sharey=axs[0])); axs.append(fig.add_subplot(gs[1, :], sharey=axs[0]))
    bb = b[b.n_valid > 0]
    panels = [('(a) Discovery: 10 BAs, 2019–2022 (exploratory)', d, d['pass'], pd.Series(True, index=d.index)),
              ('(b) Confirmation set (a): same 10 BAs, 2023', a, a.pass_year.astype(bool), pd.Series(True, index=a.index)),
              ('(c) Confirmation set (b): unseen BAs with valid years, 2019–2023', bb, bb.ba_pass.fillna(False).astype(bool), bb.in_denominator.astype(bool))]
    for ax, (title, t, ok, den) in zip(axs, panels):
        t = t.copy(); t['ok'] = ok; t['den'] = den; t = t.sort_values('CS_med_4h', ascending=False); x = np.arange(len(t))
        y = t.CS_med_4h.to_numpy(float); lo = np.fmin(t.CS_med_2h, t.CS_med_6h).to_numpy(float); hi = np.fmax(t.CS_med_2h, t.CS_med_6h).to_numpy(float)
        ax.axhline(.25, color=INK, lw=.8, ls='--', zorder=1)
        ax.vlines(x, np.fmin(lo, y), np.fmax(hi, y), color=GREY, lw=1.2, zorder=2)
        m1 = t.ok.to_numpy() & t.den.to_numpy(); m2 = ~t.ok.to_numpy() & t.den.to_numpy()
        ax.scatter(x[m1], y[m1], s=18, marker='o', color=BLUE, ec='white', lw=.5, zorder=3, label='passes')
        ax.scatter(x[m2], y[m2], s=26, marker='X', color=ORANGE, ec=INK, lw=.4, zorder=3, label='fails')
        ax.set_xticks(x); ax.set_xticklabels(t.index, rotation=90, fontsize=8)
        ax.set_title(title, loc='left'); ax.set_yscale('log'); ax.set_xlim(-.7, len(t) - .3)
        ax.grid(axis='y', color='#e5e5e5', lw=.5); ax.tick_params(axis='x', length=0)
    for ax in (axs[0], axs[2]): ax.set_ylabel('Claim spread CS, 4 h')
    axs[0].set_ylim(.05, 6); axs[0].set_yticks([.1, .25, 1, 3]); axs[0].set_yticklabels(['10%', '25%', '100%', '300%'])
    plt.setp(axs[1].get_yticklabels(), visible=False)
    h, l = axs[2].get_legend_handles_labels(); axs[2].legend(h, l, loc='upper right', frameon=False, ncol=2, handletextpad=.2, columnspacing=.8)
    save(fig, 'fig2_cs_by_ba')
    return d, a, b


def fig3():
    h3 = R(P2 / 'h3.csv'); cl = R(P2 / 'secondary_a1_closure.csv')
    t = h3.merge(cl[['set', 'ba', 'closure_S3h_med']], on=['set', 'ba'], how='left').sort_values(['thermal_share'], ascending=True).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(ONE, 6.2)); y = np.arange(len(t))
    for i, r in t.iterrows():
        if r.thermal == True: ax.add_patch(Rectangle((-0.62, i - .5), 1.64, 1, color='#efefef', lw=0, zorder=0))
    ax.axvline(.8, color=INK, lw=.6, ls=':'); ax.axvline(.5, color=INK, lw=.6, ls='--'); ax.axvline(0, color=GREY, lw=.5)
    ax.scatter(t.ES, y, s=18, marker='o', color=BLUE, label='ES (level)', zorder=3)
    ax.scatter(t.ES_T, y, s=24, marker='^', color=ORANGE, ec=INK, lw=.3, label='ES$_T$ (timing)', zorder=4)
    k = t.closure_S3h_med.clip(lower=-.6)
    ax.scatter(k, y, s=20, marker='D', facecolor='white', ec=GREEN, lw=1, label='closure K (month×hour rates)', zorder=3)
    for i in np.where(t.closure_S3h_med < -.6)[0]: ax.text(-.53, i, 'K = −' + f'{abs(t.closure_S3h_med[i]):.2f}', color=INK, fontsize=8, ha='left', va='center')
    lab = [f'{b}*' if s == 'a' else b for b, s in zip(t.ba, t.set)]
    ax.set_yticks(y); ax.set_yticklabels(lab); ax.set_ylim(-.6, len(t) - .4); ax.set_xlim(-.62, 1.02)
    ax.set_xlabel('Share of the gap explained by the method axes\n(ES, ES$_T$) or closed by month×hour rates (K)')
    h, l = ax.get_legend_handles_labels(); h.append(Rectangle((0, 0), 1, 1, color='#efefef')); l.append('thermal share ≥ 60%')
    ax.legend(h, l, loc='lower left', bbox_to_anchor=(-.28, 1.0), frameon=False, ncol=2, columnspacing=.6, handletextpad=.3)
    save(fig, 'fig3_decomposition'); return t


def fig4():
    m1 = R(P2 / 'secondary_m1.csv'); ex = R(P2 / 'exclusions.csv')
    code = {'both': ('B', BLUE), 'report range for load-shift claims': ('C', ORANGE), 'report range for Scope 2 total': ('T', PINK), 'one source suffices': ('O', GREEN)}
    order = m1.groupby('ba').cell.apply(lambda s: (s == 'both').mean()).sort_values(ascending=False, kind='stable')
    bas = list(order.index); yrs = [2019, 2020, 2021, 2022, 2023]
    fig, ax = plt.subplots(figsize=(ONE, 6.6))
    for i, ba in enumerate(bas):
        for j, yr in enumerate(yrs):
            r = m1[(m1.ba == ba) & (m1.year == yr)]
            if len(r):
                c, col = code[r.cell.iloc[0]]
                ax.add_patch(Rectangle((j + .04, i + .06), .92, .88, color=col, lw=0, alpha=.9))
                ax.text(j + .5, i + .5, c, ha='center', va='center', fontsize=8, color='white' if c in 'BO' else INK, fontweight='bold')
            elif len(ex[(ex.ba == ba) & (ex.year == yr)]):
                ax.text(j + .5, i + .5, '–', ha='center', va='center', fontsize=8, color=GREY)
    ax.set_xlim(0, 5); ax.set_ylim(len(bas), 0); ax.set_xticks(np.arange(5) + .5); ax.set_xticklabels(yrs); ax.xaxis.tick_top()
    ax.set_yticks(np.arange(len(bas)) + .5); ax.set_yticklabels([f'{x}*' if x in S0 else x for x in bas]); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    ax.text(0, len(bas) + .6, 'B  both ranges      C  claim range only\nT  total range only   O  one source\n–  excluded             *  discovery BA (2023 only)', fontsize=8, va='top')
    save(fig, 'fig4_m1_cells')


def toc():
    d, a, b = cs_tables(); t = b[b.in_denominator.astype(bool)].sort_values('CS_med_4h', ascending=False)
    fig = plt.figure(figsize=(3.25, 1.75)); ax = fig.add_axes([.2, .2, .38, .64])
    x = np.arange(len(t)); ok = t.ba_pass.astype(bool).to_numpy()
    ax.axhline(.25, color=INK, lw=.8, ls='--'); ax.scatter(x[ok], t.CS_med_4h[ok], s=9, color=BLUE); ax.scatter(x[~ok], t.CS_med_4h[~ok], s=14, marker='X', color=ORANGE, ec=INK, lw=.3)
    ax.set_yscale('log'); ax.set_yticks([.1, .25, 1, 3]); ax.set_yticklabels(['10%', '25%', '100%', '300%']); ax.set_xticks([]); ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
    ax.set_xlabel('US balancing authorities'); ax.set_ylabel('claim spread')
    fig.text(.62, .88, 'Same method,\ndifferent data', fontsize=9, fontweight='bold', va='top')
    fig.text(.62, .58, 'Public hourly grid\nfactors disagree on\nload-shifting claims', fontsize=8, va='top')
    fig.text(.62, .12, 'Report a range', fontsize=8, va='bottom', color=BLUE, fontweight='bold')
    fig.savefig(OUT / 'toc.pdf'); fig.savefig(OUT / 'toc.tif', dpi=600); fig.savefig(OUT / 'toc.png', dpi=300); plt.close(fig)



def fig_s7():
    s7 = R(P2 / 'secondary_s7.csv'); s7 = s7[s7.status == 'ok'].copy()
    lo = s7[['mu_S1', 'mu_S2', 'mu_S3r']].min(axis=1); hi = s7[['mu_S1', 'mu_S2', 'mu_S3r']].max(axis=1); o = np.argsort(s7.S7g_e_mu.to_numpy()); xx = np.arange(len(s7))
    fig, axs = plt.subplots(1, 2, figsize=(TWO, 2.8), gridspec_kw={'wspace': .3})
    ax = axs[0]; ax.vlines(xx, lo.to_numpy()[o], hi.to_numpy()[o], color=GREY, lw=1, label='core range (S1, S2, S3r)')
    ax.scatter(xx, s7.S7g_e_mu.to_numpy()[o], s=6, color=BLUE, label='S7 generated \u00d7 CO$_2$e/CO$_2$', zorder=3)
    ax.set_xlabel('BA-year (sorted by S7)'); ax.set_ylabel('annual mean (kg CO$_2$e/MWh)'); ax.legend(frameon=False, loc='upper left')
    ax = axs[1]; dis = (s7.set == 'discovery').to_numpy()
    ax.scatter(s7.T_core[~dis], s7.S7g_rms_to_nearest[~dis], s=8, color=BLUE, marker='o', label='confirmation')
    ax.scatter(s7.T_core[dis], s7.S7g_rms_to_nearest[dis], s=10, color=ORANGE, marker='s', ec=INK, lw=.3, label='discovery')
    ax.plot([0, s7.T_core.max()], [0, s7.T_core.max()], color=GREY, lw=.6, ls='--')
    ax.set_xlabel('timing gap T among core sources'); ax.set_ylabel('RMS distance, S7 to nearest core'); ax.legend(frameon=False)
    save(fig, 'figS1_s7_vs_core')


def tex_table(df, cols, fmt, path, caption, label, size='\\footnotesize', longtab=False):
    head = ' & '.join(c.replace('_', '\\_').replace('%', '\\%') for c in cols) + ' \\\\'
    rows = []
    for _, r in df.iterrows():
        cells = []
        for c, f in zip(cols, fmt):
            v = r[c]
            if isinstance(v, (float, np.floating)) and not np.isfinite(v): cells.append('--')
            elif f: cells.append(f.format(v).replace('-', '$-$') if isinstance(v, (float, int, np.floating, np.integer)) else str(v))
            else: cells.append(str(v).replace('_', '\\_').replace('%', '\\%'))
        rows.append(' & '.join(cells) + ' \\\\')
    al = 'l' + 'r' * (len(cols) - 1)
    if longtab:
        s = (f'{size}\n\\begin{{longtable}}{{{al}}}\n\\caption{{{caption}}}\\label{{{label}}}\\\\\n\\hline\n{head}\n\\hline\n\\endfirsthead\n'
             f'\\hline\n{head}\n\\hline\n\\endhead\n' + '\n'.join(rows) + '\n\\hline\n\\end{longtable}\n\\normalsize\n')
    else:
        s = (f'\\begin{{table}}[htbp]\n\\centering\n\\caption{{{caption}}}\\label{{{label}}}\n{size}\n\\begin{{tabular}}{{{al}}}\n\\hline\n{head}\n\\hline\n'
             + '\n'.join(rows) + '\n\\hline\n\\end{tabular}\n\\end{table}\n')
    (TAB / path).write_text('% generated by code/p3_figs.py - do not edit\n' + s, encoding='utf-8')


def tables(d, a, b, t3):
    # Table 1 (main): hypotheses
    hs = R(P2 / 'hypotheses_summary.csv')
    rows = [('H1(a)', '\\thrHoneA', '\\HoneAk/\\HoneAn', '\\HoneAci', 'supported'),
            ('H1(b)', '\\thrHoneB', '\\HoneBk/\\HoneBn{} (\\HoneBshare)', '\\HoneBci', 'supported'),
            ('H2', '\\thrHtwo', '\\Htwok/\\Htwon{} (\\HtwoShare)', '\\HtwoCi', '\\textbf{not supported}'),
            ('H3(i)', '\\thrHthreeI', '\\HthreeIk/\\HthreeIn', '--', 'supported'),
            ('H3(ii)', '\\thrHthreeII', '\\HthreeIIk/\\HthreeIIn{} (\\HthreeIIshare)', '--', '\\textbf{not supported}'),
            ('H3', 'H3(i) and H3(ii)', '--', '--', '\\textbf{not supported}')]
    assert list(hs[hs.subset.isin(['all10', 'unseen', 'pooled (a)+(b)'])].result) == ['ĐẠT', 'ĐẠT', 'TRƯỢT', 'ĐẠT', 'TRƯỢT', 'TRƯỢT']
    s = ('\\begin{table*}[t]\n\\centering\n\\caption{Pre-registered hypotheses (confirmatory). Thresholds are copied verbatim from the pre-registration. '
         'CS\\_med is the median claim spread over \\nProf{} BDG2 profiles; R is the ratio of CS on self-normalised to raw factors. '
         'ES and ES\\_T are the shares of the level and timing gap explained by the method axes. CI: Wilson \\ciLevel{} interval of the share.}\\label{tab:hyp}\n\\footnotesize\n'
         '\\begin{tabular}{l p{8.3cm} l l l}\n\\hline\nHypothesis & Threshold (verbatim) & Result & CI & Outcome \\\\\n\\hline\n'
         + '\n'.join(' & '.join(r) + ' \\\\' for r in rows) + '\n\\hline\n\\end{tabular}\n\\end{table*}\n')
    (TAB / 'table1_hypotheses.tex').write_text('% generated by code/p3_figs.py from P2/hypotheses_summary.csv (numbers are macros of numbers.tex)\n' + s, encoding='utf-8')
    # SI: without BPAT, LDWP
    x = hs[hs.subset.str.contains('excl')][['hypothesis', 'subset', 'value', 'ci95_wilson']].copy()
    x['value'] = x.value.str.replace('; ', ', '); x['ci95_wilson'] = x.ci95_wilson.fillna('--')
    tex_table(x, ['hypothesis', 'subset', 'value', 'ci95_wilson'], [None] * 4, 'si_excl_bpat_ldwp.tex', 'Hypothesis tests repeated without BPAT and LDWP (descriptive; decisions use the full sets).', 'tab:si-excl')
    # SI: BA list, sets, time zones, thermal share, validity
    ex = R(P2 / 'exclusions.csv'); tz = R(P2 / 'ba_timezones.csv')
    ba = ex.groupby(['set', 'ba']).agg(years=('year', 'count'), valid=('excluded', lambda s: int((~s.astype(bool)).sum())), thermal=('thermal_share', 'median')).reset_index()
    ba = ba.merge(R(P2 / 'h1_b.csv')[['ba', 'in_denominator']], on='ba', how='left'); ba['in_denominator'] = ba.in_denominator.map({True: 'yes', False: 'no'}).fillna('n/a')
    tzc = [c for c in tz.columns if 'tz' in c.lower() and c != 'ba']
    if tzc: ba = ba.merge(tz[['ba', tzc[0]]].rename(columns={tzc[0]: 'time_zone'}), on='ba', how='left')
    ba['time_zone'] = ba.get('time_zone', pd.Series(index=ba.index, dtype=object)).fillna('common.TZ').astype(str).str.replace('America/', '')
    ba['set'] = ba.set.map({'a': '(a) 2023', 'b': '(b) unseen'})
    tex_table(ba, ['set', 'ba', 'time_zone', 'years', 'valid', 'thermal', 'in_denominator'], [None, None, None, '{:d}', '{:d}', '{:.2f}', None],
              'si_ba_list.tex', 'Balancing authorities of the confirmation sets: local time zone, BA-years, valid BA-years, median eGRID thermal share, and membership of the H1(b) denominator.', 'tab:si-ba', longtab=True)
    # SI: exclusions by BA-year
    e = ex[ex.excluded.astype(bool)].copy()
    rs = ['tz_unknown', 'no_data', 'low_mean', 'missing_hours', 'gate_fail', 'few_options']
    e['reasons'] = e[rs].fillna(False).astype(bool).apply(lambda r: ', '.join(c for c in rs if r[c]).replace('_', '\\_'), axis=1)
    eg = e.groupby(['ba', 'reasons']).year.apply(lambda s: ', '.join(str(v) for v in sorted(s))).reset_index()
    tex_table(eg, ['ba', 'reasons', 'year'], [None, '{}', None], 'si_exclusions.tex', 'Excluded BA-years by reason (pre-registered rules; a BA-year can have several reasons).', 'tab:si-ex', longtab=True)
    # SI: fixed factors (closure) by BA and fuel
    cl = R(P2 / 'secondary_a1_closure.csv')
    tex_table(cl.sort_values('closure_S3h_med', ascending=False), ['set', 'ba', 'closure_S3h_med', 'closure_S3d_med', 'closure_gas_med', 'closure_coal_med', 'n_years'],
              [None, None, '{:.2f}', '{:.2f}', '{:.2f}', '{:.2f}', '{:d}'], 'si_closure.tex',
              'Closure K of the claim spread between S2 and S3o when annual OGE fuel rates are replaced by month$\\times$hour rates (S3h), hourly rates (S3d), or month$\\times$hour rates for gas only or coal only; 4 h blocks, median over valid years (descriptive).', 'tab:si-cl', longtab=True)
    # SI: theta
    th = R(P2 / 'secondary_theta.csv'); th = th[th['size'] >= 3].copy(); th['median_pct'] = 100 * th['median']; th['range_pp'] = th.range_pp
    tex_table(th.sort_values('median_pct', ascending=False), ['set', 'ba', 'median_pct', 'cv', 'range_pp', 'stable_cv', 'stable_abs_0p5pp', 'size'],
              [None, None, '{:.2f}', '{:.2f}', '{:.2f}', None, None, '{:d}'], 'si_theta.tex',
              'Resolution threshold $\\theta$ (\\% of annual emissions, 4 h blocks) for BAs with at least three valid years; stability by coefficient of variation and by absolute range (descriptive).', 'tab:si-theta', longtab=True)
    # SI: absolute disagreement by BA
    ad = R(P3 / 'abs_disagreement_summary.csv'); ad = ad[(ad.level == 'ba') & (ad.load == 'bdg2') & (ad.block_h == 4)].copy()
    ad['AD_pctE_med'] *= 100; ad['CS_med_med'] *= 100; ad['benefit'] = 100 * ad.benefit_best_pct_E_med
    tex_table(ad.sort_values('CS_med_med', ascending=False).rename(columns={'key': 'BA'}), ['BA', 'n_ba_years', 'CS_med_med', 'benefit', 'AD_pctE_med', 'AD_kgMWhs_med'],
              [None, '{:d}', '{:.0f}', '{:.2f}', '{:.2f}', '{:.0f}'], 'si_absdis.tex',
              'Absolute disagreement of load-shifting claims by BA (descriptive, added after the confirmation run, not pre-registered): median CS (\\%), consensus-best benefit (\\% of annual emissions), (max$-$min) $\\Delta E$ across S1, S2, S3r as \\% of annual emissions and in kg CO$_2$e per MWh shifted; BDG2 profiles, 4 h blocks, 10\\% shift, median over valid years.', 'tab:si-ad', longtab=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)
    fig1(); d, a, b = fig2(); t3 = fig3(); fig4(); toc(); fig_s7(); tables(d, a, b, t3); print('ok')


if __name__ == '__main__':
    main()
