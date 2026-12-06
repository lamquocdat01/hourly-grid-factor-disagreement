"""P3b Viec 3 — figures and tables revised after review R2 (PDF vector + PNG 300 dpi; TOC PDF/TIF/PNG). Reads P1/P1b/P2/P3/P3b CSVs.
Changes from code/p3_figs.py (unchanged, not imported for the figures): Fig 1 shows both Shapley paths (S3o->S2a, S2e->S2a);
Fig 2 darker reference line and range bars, legend in every panel; Fig 3 split into ES/ES_T and K panels, sorted by the median
eGRID thermal share over valid years (the same column as P2/h3.csv), thermal BAs in bold; Fig 4 kept, plus Table 2 (2 x 2 counts);
new TOC (not a reuse of Fig 2); SI: Figure S2 threshold curve, tables with plain headers (no code names), methods survey, all-BA list,
generation-only test, sign statistics, signed decomposition, gas share.
Palette Okabe-Ito #0072B2 #E69F00 #009E73 #CC79A7 (validated in P3); every colour is paired with a marker shape, a letter or bold text.
Usage: python p3b_figs.py"""
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Polygon
from matplotlib.lines import Line2D
from common import ROOT

P1, P1b, P2, P3, P3B = ROOT / 'P1', ROOT / 'P1b', ROOT / 'P2', ROOT / 'P3', ROOT / 'P3b'
OUT = P3B / 'paper' / 'figs'; TAB = P3B / 'paper' / 'tables'
R = lambda p: pd.read_csv(p, comment='#')
BLUE, ORANGE, GREEN, PINK, GREY, DARK, INK = '#0072B2', '#E69F00', '#009E73', '#CC79A7', '#9a9a9a', '#555555', '#222222'
S0 = ['CISO', 'ERCO', 'PJM', 'MISO', 'NYIS', 'ISNE', 'SWPP', 'BPAT', 'LDWP', 'PACE']
plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'DejaVu Sans'], 'font.size': 8, 'axes.titlesize': 8,
                     'axes.labelsize': 8, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 8, 'axes.linewidth': .6,
                     'xtick.major.width': .6, 'ytick.major.width': .6, 'pdf.fonttype': 42, 'axes.spines.top': False, 'axes.spines.right': False})
ONE, TWO = 3.33, 7.0


def save(fig, name):
    fig.savefig(OUT / f'{name}.pdf', bbox_inches='tight', pad_inches=.03); fig.savefig(OUT / f'{name}.png', dpi=300, bbox_inches='tight', pad_inches=.03); plt.close(fig)


def box(ax, x, y, w, h, txt, ec=INK, lw=.8, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.01,rounding_size=0.02', ec=ec, fc='white', lw=lw))
    ax.text(x + w / 2, y + h / 2, txt, ha='center', va='center', fontsize=8, fontweight='bold' if bold else 'normal', color=INK)


def arrow(ax, x0, y0, x1, y1, lab='', off=(0, 0)):
    ax.annotate('', (x1, y1), (x0, y0), arrowprops=dict(arrowstyle='-|>', lw=.8, color=INK, shrinkA=0, shrinkB=0))
    if lab: ax.text((x0 + x1) / 2 + off[0], (y0 + y1) / 2 + off[1], lab, fontsize=8, ha='center', va='center', color=INK, style='italic', fontweight='bold')


def fig1():
    fig, ax = plt.subplots(figsize=(ONE, 3.5)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis('off')
    ax.text(0, 1.0, 'Hourly factor = generation by fuel × fuel rate', fontsize=8, fontweight='bold', va='top')
    ax.text(.27, .90, 'eGRID\nannual rate', fontsize=8, ha='center', va='top'); ax.text(.53, .90, 'OGE\nannual rate', fontsize=8, ha='center', va='top')
    ax.text(.86, .90, 'OGE plant\nhourly rates', fontsize=8, ha='center', va='top')
    ax.text(0, .685, 'EIA-930', fontsize=8, va='center'); ax.text(0, .515, 'OGE', fontsize=8, va='center')
    box(ax, .2, .63, .14, .11, 'S3r', ec=BLUE, lw=1.8, bold=True); box(ax, .46, .63, .14, .11, 'S3o')
    box(ax, .2, .46, .14, .11, 'S2e'); box(ax, .46, .46, .14, .11, 'S2a')
    arrow(ax, .34, .685, .46, .685, 'b', (0, .035)); arrow(ax, .34, .515, .46, .515, 'b', (0, .035))
    arrow(ax, .27, .63, .27, .57, 'c', (-.035, 0)); arrow(ax, .53, .63, .53, .57, 'c', (-.035, 0))
    box(ax, .75, .46, .22, .11, 'S2', ec=BLUE, lw=1.8, bold=True); arrow(ax, .60, .515, .75, .515, 'r', (0, .035))
    box(ax, .75, .26, .22, .11, 'S1', ec=BLUE, lw=1.8, bold=True); arrow(ax, .86, .46, .86, .37, 'a', (-.035, 0))
    ax.text(.86, .245, 'consumption basis', fontsize=8, ha='center', va='top')
    ax.text(0, .40, 'a  basis (generation/consumption)\nb  fuel rate (two paths, averaged)\nc  generation data (two paths)\nr  hourly plant rates,\n    fuel grouping', fontsize=8, va='top')
    ax.plot([0, 1], [.15, .15], color=GREY, lw=.6)
    ax.text(0, .12, 'Profile + shift option j → ΔE$_{j,s}$ (saving), s in {S1, S2, S3r}', fontsize=8, va='top')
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
    fig = plt.figure(figsize=(TWO, 5.1)); gs = fig.add_gridspec(2, 2, hspace=.6, wspace=.1)
    axs = [fig.add_subplot(gs[0, 0])]; axs.append(fig.add_subplot(gs[0, 1], sharey=axs[0])); axs.append(fig.add_subplot(gs[1, :], sharey=axs[0]))
    bb = b[b.n_valid > 0]
    panels = [('(a) Discovery: 10 BAs, 2019–2022 (exploratory)', d, d['pass'], pd.Series(True, index=d.index)),
              ('(b) Confirmation set (a): same 10 BAs, 2023', a, a.pass_year.astype(bool), pd.Series(True, index=a.index)),
              ('(c) Confirmation set (b): unseen BAs with valid years, 2019–2023', bb, bb.ba_pass.fillna(False).astype(bool), bb.in_denominator.astype(bool))]
    for ax, (title, t, ok, den) in zip(axs, panels):
        t = t.copy(); t['ok'] = ok; t['den'] = den; t = t.sort_values('CS_med_4h', ascending=False); x = np.arange(len(t))
        y = t.CS_med_4h.to_numpy(float); lo = np.fmin(t.CS_med_2h, t.CS_med_6h).to_numpy(float); hi = np.fmax(t.CS_med_2h, t.CS_med_6h).to_numpy(float)
        ax.axhline(.25, color=INK, lw=1.2, ls='--', zorder=1)
        ax.vlines(x, np.fmin(lo, y), np.fmax(hi, y), color=DARK, lw=1.8, zorder=2)
        m1 = t.ok.to_numpy() & t.den.to_numpy(); m2 = ~t.ok.to_numpy() & t.den.to_numpy(); m3 = ~t.den.to_numpy()
        ax.scatter(x[m1], y[m1], s=20, marker='o', color=BLUE, ec='white', lw=.5, zorder=3)
        ax.scatter(x[m2], y[m2], s=28, marker='X', color=ORANGE, ec=INK, lw=.4, zorder=3)
        if m3.any(): ax.scatter(x[m3], y[m3], s=18, marker='o', facecolor='white', ec=INK, lw=.6, zorder=3)
        ax.set_xticks(x); ax.set_xticklabels(t.index, rotation=90, fontsize=8)
        ax.set_title(title, loc='left'); ax.set_yscale('log'); ax.set_xlim(-.7, len(t) - .3)
        ax.tick_params(axis='x', length=0)
        hnd = [Line2D([], [], marker='o', ls='', color=BLUE, mec='white', ms=5, label='meets criterion'),
               Line2D([], [], marker='X', ls='', color=ORANGE, mec=INK, ms=6, label='does not'),
               Line2D([], [], color=DARK, lw=1.8, label='2–6 h range'), Line2D([], [], color=INK, lw=1.2, ls='--', label='25%')]
        if m3.any(): hnd.insert(2, Line2D([], [], marker='o', ls='', mfc='white', mec=INK, ms=5, label='< 3 valid years'))
        ax.legend(handles=hnd, loc='upper right', frameon=False, ncol=3 if ax is axs[2] else 2, handletextpad=.2, columnspacing=.7, fontsize=8)
    for ax in (axs[0], axs[2]): ax.set_ylabel('Claim spread CS, 4 h blocks')
    axs[0].set_ylim(.05, 12); axs[0].set_yticks([.1, .25, 1, 3]); axs[0].set_yticklabels(['10%', '25%', '100%', '300%'])
    axs[0].yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    plt.setp(axs[1].get_yticklabels(), visible=False)
    save(fig, 'fig2_cs_by_ba')
    return d, a, b


def fig3():
    h3 = R(P2 / 'h3.csv'); cl = R(P2 / 'secondary_a1_closure.csv')
    t = h3.merge(cl[['set', 'ba', 'closure_S3h_med']], on=['set', 'ba'], how='left').sort_values(['thermal_share', 'ba'], ascending=True).reset_index(drop=True)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(ONE, 6.4), sharey=True, gridspec_kw={'width_ratios': [1.25, 1], 'wspace': .18})
    y = np.arange(len(t))
    for i, r in t.iterrows():
        if r.thermal == True:
            for z in (ax, bx): z.axhspan(i - .5, i + .5, color='#e8e8e8', lw=0, zorder=0)
    ax.axvline(.8, color=INK, lw=.7, ls=':'); ax.axvline(.5, color=INK, lw=.7, ls='--')
    ax.scatter(t.ES, y, s=18, marker='o', color=BLUE, label='ES (level)', zorder=3)
    ax.scatter(t.ES_T, y, s=24, marker='^', color=ORANGE, ec=INK, lw=.3, label='ES$_T$ (timing)', zorder=4)
    ax.set_xlim(0, 1.05); ax.set_xticks([0, .5, .8, 1]); ax.set_xticklabels(['0', '0.5', '0.8', '1']); ax.set_xlabel('Share explained by\nthe method axes')
    k = t.closure_S3h_med; kc = k.clip(lower=-.55)
    bx.axvline(0, color=GREY, lw=.6); bx.axvline(.5, color=INK, lw=.7, ls='--')
    bx.scatter(kc, y, s=20, marker='D', facecolor='white', ec=GREEN, lw=1.1, label='K', zorder=3)
    for i in np.where(k < -.55)[0]: bx.text(-.42, i, 'K = −' + f'{abs(k[i]):.2f}' + ' (off scale)', color=INK, fontsize=8, ha='left', va='center', zorder=5, bbox=dict(fc='white', ec='none', pad=.5))
    for i in np.where(k.isna())[0]: bx.text(.25, i, 'not evaluable', color=DARK, fontsize=8, ha='center', va='center', zorder=5, bbox=dict(fc='white', ec='none', pad=.5))
    bx.set_xlim(-.6, 1.0); bx.set_xticks([-.5, 0, .5, 1]); bx.set_xticklabels(['−0.5', '0', '0.5', '1']); bx.set_xlabel('Closure K by\nmonth×hour rates')
    lab = [f'{b}*' if s == 'a' else b for b, s in zip(t.ba, t.set)]
    ax.set_yticks(y); ax.set_yticklabels(lab); ax.set_ylim(-.6, len(t) - .4)
    for tl, th in zip(ax.get_yticklabels(), t.thermal): tl.set_fontweight('bold' if th == True else 'normal')
    ax.set_title('(a)', loc='left'); bx.set_title('(b)', loc='left'); bx.tick_params(axis='y', length=0)
    h, l = ax.get_legend_handles_labels(); h2, l2 = bx.get_legend_handles_labels()
    h += h2 + [Rectangle((0, 0), 1, 1, color='#e8e8e8')]; l += ['K (closure)', 'thermal BA (bold)']
    ax.legend(h, l, loc='lower left', bbox_to_anchor=(-.35, 1.03), frameon=False, ncol=2, columnspacing=.6, handletextpad=.3)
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
                ax.text(j + .5, i + .5, '–', ha='center', va='center', fontsize=8, color=DARK)
    ax.set_xlim(0, 5); ax.set_ylim(len(bas), 0); ax.set_xticks(np.arange(5) + .5); ax.set_xticklabels(yrs); ax.xaxis.tick_top()
    ax.set_yticks(np.arange(len(bas)) + .5); ax.set_yticklabels([f'{x}*' if x in S0 else x for x in bas]); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    ax.text(0, len(bas) + .6, 'B  both ranges      C  claim range only\nT  total range only   O  one source\n–  excluded             *  discovery BA (2023 only)', fontsize=8, va='top')
    save(fig, 'fig4_m1_cells')


def toc():
    """TOC: three hourly factor profiles of one BA-year and the saving each one gives for the same load shift (drawn from the data).
    BA-year: discovery BA-year whose CS_med (4 h) is closest to the median over valid confirmation BA-years; option: kept option
    (median profile) whose CS is closest to that BA-year's CS_med."""
    import p1_analysis as pa
    from p0_pilot import gshift
    from common import DATA
    ph = R(P3B / 'posthoc_core_bayear.csv'); h4 = ph[ph.block_h == 4]
    target = h4[h4.set.isin(['a', 'b'])].CS_med_orig.median(); dsc = h4[h4.set == 'discovery'].copy()
    r = dsc.iloc[(dsc.CS_med_orig - target).abs().argsort().iloc[0]]; ba, yr = r.ba, int(r.year)
    fac = pd.read_parquet(DATA / 'factors_2019_2022.parquet'); prof = pd.read_parquet(DATA / 'profiles_2019_2022.parquet')
    F, L, lt, day, _ = pa.prep(ba, yr, fac, prof); Fc = F[['S1', 'S2', 'S3r']].to_numpy(float)
    prof_h = pd.DataFrame(Fc, index=lt.hour).groupby(level=0).mean()
    dE, opts, _ = gshift(L, Fc, day, lt.hour.values, 4, .10)
    Ec = (L @ Fc).mean(1); rel = np.median(dE / Ec[:, None, None], 0) * 100
    m = np.abs(rel).mean(1); mu = rel.mean(1); keep = (m >= .1 * m.max()) & (mu > 0)
    cs = (rel.max(1) - rel.min(1)) / np.abs(mu); cand = np.where(keep)[0]; j = cand[np.argmin(np.abs(cs[cand] - r.CS_med_orig))]
    sav = rel[j]
    fig = plt.figure(figsize=(3.25, 1.75)); cols = [BLUE, ORANGE, GREEN]; mk = ['o', 's', '^']; nm = ['S1', 'S2', 'S3r']
    ax = fig.add_axes([.17, .22, .4, .48])
    for s in range(3): ax.plot(prof_h.index, prof_h[s], color=cols[s], lw=1.2, marker=mk[s], ms=2.5, markevery=3, label=nm[s])
    ax.set_xlabel('hour of day', labelpad=1); ax.set_ylabel('kg CO$_2$e/MWh', labelpad=1); ax.set_xticks([0, 12, 23])
    ax.legend(frameon=False, fontsize=8, ncol=3, loc='lower left', bbox_to_anchor=(-.05, .98), handlelength=1.2, columnspacing=.6, handletextpad=.3)
    a0, b0 = opts[j]
    bx = fig.add_axes([.7, .22, .28, .48])
    bx.bar(range(3), sav, color=cols, edgecolor=INK, lw=.5)
    for s in range(3): bx.text(s, sav[s], f'{sav[s]:.2f}', ha='center', va='bottom', fontsize=8)
    bx.set_xticks(range(3)); bx.set_xticklabels(nm); bx.set_ylim(0, sav.max() * 1.3); bx.set_yticks([]); bx.spines['left'].set_visible(False)
    fig.text(.02, .97, f'Hourly grid factors, {ba} {yr}', fontsize=8, fontweight='bold', va='top')
    fig.text(.58, .97, 'Same shift: claimed\nsaving (% of E)', fontsize=8, fontweight='bold', va='top')
    ic = fig.add_axes([.9, .74, .08, .16]); ic.axis('off'); ic.set_xlim(0, 1); ic.set_ylim(0, 1)
    ic.add_patch(Rectangle((.3, 0), .25, .55, color=DARK)); ic.add_patch(Rectangle((0, 0), .9, .18, color=DARK))
    for cx, cy, r_ in [(.45, .7, .13), (.62, .82, .16), (.8, .93, .12)]: ic.add_patch(matplotlib.patches.Circle((cx, cy), r_, color=GREY))
    fig.savefig(OUT / 'toc.pdf'); fig.savefig(OUT / 'toc.tif', dpi=600); fig.savefig(OUT / 'toc.png', dpi=300); plt.close(fig)
    return {'ba': ba, 'year': yr, 'CS_med': float(r.CS_med_orig), 'target': float(target), 'option_blocks': (int(a0), int(b0)), 'saving_pct': [round(float(v), 3) for v in sav]}


def fig_s7():
    s7 = R(P2 / 'secondary_s7.csv'); s7 = s7[s7.status == 'ok'].copy()
    lo = s7[['mu_S1', 'mu_S2', 'mu_S3r']].min(axis=1); hi = s7[['mu_S1', 'mu_S2', 'mu_S3r']].max(axis=1); o = np.argsort(s7.S7g_e_mu.to_numpy()); xx = np.arange(len(s7))
    fig, axs = plt.subplots(1, 2, figsize=(TWO, 2.8), gridspec_kw={'wspace': .3})
    ax = axs[0]; ax.vlines(xx, lo.to_numpy()[o], hi.to_numpy()[o], color=DARK, lw=1, label='core range (S1, S2, S3r)')
    ax.scatter(xx, s7.S7g_e_mu.to_numpy()[o], s=6, color=BLUE, label='S7 generated \u00d7 CO$_2$e/CO$_2$', zorder=3)
    ax.set_xlabel('BA-year (sorted by S7)'); ax.set_ylabel('annual mean (kg CO$_2$e/MWh)'); ax.legend(frameon=False, loc='upper left')
    ax = axs[1]; dis = (s7.set == 'discovery').to_numpy()
    ax.scatter(s7.T_core[~dis], s7.S7g_rms_to_nearest[~dis], s=8, color=BLUE, marker='o', label='confirmation')
    ax.scatter(s7.T_core[dis], s7.S7g_rms_to_nearest[dis], s=10, color=ORANGE, marker='s', ec=INK, lw=.3, label='discovery')
    ax.plot([0, s7.T_core.max()], [0, s7.T_core.max()], color=GREY, lw=.6, ls='--')
    ax.set_xlabel('timing gap T among core sources'); ax.set_ylabel('RMS distance, S7 to nearest core'); ax.legend(frameon=False)
    save(fig, 'figS1_s7_vs_core')


def fig_s2():
    tc = R(P3B / 'posthoc_threshold_curve.csv')
    fig, axs = plt.subplots(1, 3, figsize=(TWO, 2.4), sharey=True, gridspec_kw={'wspace': .12})
    nm = {'discovery': '(a) Discovery, 10 BAs', 'a': '(b) Set (a), 10 BAs, 2023', 'b': '(c) Set (b), BAs with ≥ 3 valid years'}
    for ax, st in zip(axs, ['discovery', 'a', 'b']):
        for core, col, mk, lab in [('orig', BLUE, 'o', 'S1, S2, S3r'), ('gen2', ORANGE, 's', 'S2, S3r (generation basis)')]:
            x = tc[(tc.set == st) & (tc.core == core)]
            ax.plot(100 * x.threshold, x.share, color=col, marker=mk, ms=3.5, lw=1.2, label=lab)
        ax.axvline(25, color=INK, lw=1, ls='--'); ax.set_title(nm[st], loc='left'); ax.set_xlabel('CS threshold (%)'); ax.set_xticks([10, 25, 50, 75, 100])
        ax.grid(color='#e5e5e5', lw=.5)
    axs[0].set_ylabel('share of BAs meeting the criterion'); axs[0].set_ylim(0, 1.02); axs[0].legend(frameon=False, loc='lower left')
    save(fig, 'figS2_threshold_curve')


def tex_table(df, cols, heads, fmt, path, caption, label, size='\\footnotesize', longtab=False, align=None):
    head = ' & '.join(heads) + ' \\\\'
    rows = []
    for _, r in df.iterrows():
        cells = []
        for c, f in zip(cols, fmt):
            v = r[c]
            if isinstance(v, (float, np.floating)) and not np.isfinite(v): cells.append('--')
            elif f and isinstance(v, (float, int, np.floating, np.integer)) and not isinstance(v, (bool, np.bool_)):
                s = f.format(v)
                if s.lstrip('-').replace('0', '').replace('.', '') == '': s = s.lstrip('-')          # no "-0.00"
                cells.append(s.replace('-', '$-$'))
            else: cells.append(str(v).replace('_', ' ').replace('%', '\\%').replace('&', '\\&'))
        rows.append(' & '.join(cells) + ' \\\\')
    al = align or ('l' + 'r' * (len(cols) - 1))
    al = al.replace('p{', '>{\\raggedright\\arraybackslash}p{')
    if longtab:
        s = (f'{size}\n\\begin{{longtable}}{{{al}}}\n\\caption{{{caption}}}\\label{{{label}}}\\\\\n\\hline\n{head}\n\\hline\n\\endfirsthead\n'
             f'\\hline\n{head}\n\\hline\n\\endhead\n' + '\n'.join(rows) + '\n\\hline\n\\end{longtable}\n\\normalsize\n')
    else:
        s = (f'\\begin{{table}}[htbp]\n\\centering\n\\caption{{{caption}}}\\label{{{label}}}\n{size}\n\\begin{{tabular}}{{{al}}}\n\\hline\n{head}\n\\hline\n'
             + '\n'.join(rows) + '\n\\hline\n\\end{tabular}\n\\end{table}\n')
    (TAB / path).write_text('% generated by code/p3b_figs.py - do not edit\n' + s, encoding='utf-8')


def tables():
    hs = R(P2 / 'hypotheses_summary.csv')
    assert list(hs[hs.subset.isin(['all10', 'unseen', 'pooled (a)+(b)'])].result) == ['ĐẠT', 'ĐẠT', 'TRƯỢT', 'ĐẠT', 'TRƯỢT', 'TRƯỢT']
    rows = [('H1(a)', '\\thrHoneAplain', '\\HoneAk/\\HoneAn', '\\HoneAci', 'supported'),
            ('H1(b)', '\\thrHoneBplain', '\\HoneBk/\\HoneBn{} (\\HoneBshareP)', '\\HoneBci', 'supported'),
            ('H2', '\\thrHtwoPlain', '\\Htwok/\\Htwon{} (\\HtwoShareP)', '\\HtwoCi', '\\textbf{not supported}'),
            ('H3(i)', '\\thrHthreeIplain', '\\HthreeIk/\\HthreeIn', '\\HthreeIci', 'held (largely by construction)'),
            ('H3(ii)', '\\thrHthreeIIplain', '\\HthreeIIk/\\HthreeIIn{} (\\HthreeIIshareP)', '\\HthreeIIci', '\\textbf{not supported}'),
            ('H3', 'H3(i) and H3(ii)', '--', '--', '\\textbf{not supported}')]
    s = ('\\begin{table*}[t]\n\\centering\n\\caption{Hypotheses of the pre-specified, locally hashed plan (confirmatory). Thresholds restate the plan; '
         'the wording of the plan is in Supporting Information section~I. '
         'CS\\textsubscript{med}: median claim spread over \\nProf{} BDG2 profiles; R: ratio of CS on self-normalised to raw factors; '
         'ES and ES\\textsubscript{T}: shares of the level and timing gap explained by the method axes. CI: Wilson \\ciLevel{} interval of the share.}\\label{tab:hyp}\n\\footnotesize\n'
         '\\begin{tabular}{l >{\\raggedright\\arraybackslash}p{5.6cm} l l >{\\raggedright\\arraybackslash}p{2.2cm}}\n\\hline\nHypothesis & Threshold & Result & CI & Outcome \\\\\n\\hline\n'
         + '\n'.join(' & '.join(r) + ' \\\\' for r in rows) + '\n\\hline\n\\end{tabular}\n\\end{table*}\n')
    (TAB / 'table1_hypotheses.tex').write_text('% generated by code/p3b_figs.py from P2/hypotheses_summary.csv (numbers are macros of numbers.tex)\n' + s, encoding='utf-8')
    # Table 2: 2 x 2 reporting cells
    s = ('\\begin{table}[tbp]\n\\centering\n\\caption{Reporting cells of the \\nValid{} valid confirmation BA-years (descriptive). '
         'Level gap $L$ against the \\Lthr{} cut; claim spread against the pre-specified CS criterion.}\\label{tab:m1}\n\\footnotesize\n'
         '\\begin{tabular}{lcc}\n\\hline\n & CS criterion met & not met \\\\\n\\hline\n'
         '$L \\geq$ \\Lthr{} & \\mBoth{} (range for total and claims) & \\mScope{} (range for total) \\\\\n'
         '$L <$ \\Lthr{} & \\mLS{} (range for claims) & \\mOne{} (one source) \\\\\n\\hline\n\\end{tabular}\n\\end{table}\n')
    (TAB / 'table2_m1.tex').write_text('% generated by code/p3b_figs.py (numbers are macros)\n' + s, encoding='utf-8')
    # SI: without BPAT, LDWP
    x = hs[hs.subset.str.contains('excl')][['hypothesis', 'subset', 'value', 'ci95_wilson']].copy()
    x['subset'] = x.subset.str.replace('excl_BPAT_LDWP', 'without BPAT and LDWP').str.replace('pooled ', 'pooled, ')
    x['value'] = x.value.str.replace('; ', ', ').str.replace('share of valid', 'share of valid BA-years'); x['ci95_wilson'] = x.ci95_wilson.fillna('--')
    tex_table(x, ['hypothesis', 'subset', 'value', 'ci95_wilson'], ['Hypothesis', 'Subset', 'Result', 'Wilson 95\\% CI'], [None] * 4,
              'si_excl_bpat_ldwp.tex', 'Hypothesis tests repeated without BPAT and LDWP (descriptive; decisions use the full sets).', 'tab:si-excl', align='lp{3.6cm}p{5.6cm}l')
    # SI: BA list (study BAs), zones, thermal share over valid years (as Figure 3)
    ex = R(P2 / 'exclusions.csv'); tzc = R(P3B / 'tz_check.csv'); h3 = R(P2 / 'h3.csv')
    ba = ex.groupby(['set', 'ba']).agg(years=('year', 'count'), valid=('excluded', lambda s: int((~s.astype(bool)).sum()))).reset_index()
    ba = ba.merge(h3[['set', 'ba', 'thermal_share']], on=['set', 'ba'], how='left')
    ba = ba.merge(R(P2 / 'h1_b.csv')[['ba', 'in_denominator']], on='ba', how='left'); ba['in_denominator'] = ba.in_denominator.map({True: 'yes', False: 'no'}).fillna('n/a')
    z = tzc.drop_duplicates('ba').set_index('ba')
    ba['zone'] = [('civil, ' if s == 'a' else '') + str(z.loc[b, 'tz_used']).replace('America/', '').replace('(excluded: tz_unknown)', 'unmapped') for s, b in zip(ba.set, ba.ba)]
    ba['eia'] = [z.loc[b, 'eia930_ref_time_zone'] for b in ba.ba]
    ba['set'] = ba.set.map({'a': '(a) 2023', 'b': '(b) unseen'})
    tex_table(ba, ['set', 'ba', 'zone', 'eia', 'years', 'valid', 'thermal_share', 'in_denominator'],
              ['Set', 'BA', 'Zone used', 'EIA-930 label', 'BA-years', 'Valid', 'Thermal share', 'In H1(b)'],
              [None, None, None, None, '{:d}', '{:d}', '{:.3f}', None], 'si_ba_list.tex',
              'Balancing authorities of the confirmation sets: local time zone used, time-zone label of the EIA-930 reference table, BA-years, valid BA-years, median eGRID thermal share over valid years (the sorting key of Figure 3), and membership of the H1(b) denominator. Set (a) uses civil time with daylight saving (rule of the discovery plan); set (b) uses the EIA-930 offsets.', 'tab:si-ba', longtab=True, align='llllrrrl', size='\\scriptsize')
    # SI: exclusions by BA-year
    e = ex[ex.excluded.astype(bool)].copy()
    rs = {'tz_unknown': 'unmapped zone', 'no_data': 'no data', 'low_mean': 'low mean', 'missing_hours': 'missing hours', 'gate_fail': 'eGRID gate', 'few_options': 'few options'}
    e['reasons'] = e[list(rs)].fillna(False).astype(bool).apply(lambda r: ', '.join(v for c, v in rs.items() if r[c]), axis=1)
    eg = e.groupby(['ba', 'reasons']).year.apply(lambda s: ', '.join(str(v) for v in sorted(s))).reset_index()
    tex_table(eg, ['ba', 'reasons', 'year'], ['BA', 'Reasons', 'Years'], [None, None, None], 'si_exclusions.tex',
              'Excluded BA-years by reason (pre-specified rules; a BA-year can have several reasons).', 'tab:si-ex', longtab=True, align='lll')
    # SI: closure by BA and fuel + gas share
    cl = R(P2 / 'secondary_a1_closure.csv'); gs = R(P3B / 'posthoc_gas_share_by_ba.csv')
    cl = cl.merge(gs, on='ba', how='left'); cl['set'] = cl.set.map({'a': '(a)', 'b': '(b)'})
    tex_table(cl.sort_values('closure_S3h_med', ascending=False), ['set', 'ba', 'closure_S3h_med', 'closure_S3d_med', 'closure_gas_med', 'closure_coal_med', 'gas_share', 'coal_share', 'n_years'],
              ['Set', 'BA', 'K month$\\times$hour', 'K hourly', 'K gas only', 'K coal only', 'Gas share', 'Coal share', 'Years'],
              [None, None, '{:.2f}', '{:.2f}', '{:.2f}', '{:.2f}', '{:.2f}', '{:.2f}', '{:d}'], 'si_closure.tex',
              'Closure K of the claim spread between S2 and S3o when annual OGE fuel rates are replaced by month$\\times$hour rates, hourly rates, or month$\\times$hour rates for gas only or coal only (4 h blocks, median over valid years; descriptive). Gas and coal shares: eGRID BA net generation, same years, median over valid years (post hoc, added after review). CPLE is absent because its month$\\times$hour rebuild failed the 1\\% level check in every year.', 'tab:si-cl', size='\\scriptsize', longtab=True)
    # SI: theta
    th = R(P2 / 'secondary_theta.csv'); th = th[th['size'] >= 3].copy(); th['median_pct'] = 100 * th['median']
    th['set'] = th.set.map({'a': '(a)', 'b': '(b)'}).fillna(th.set); th['stable_cv'] = th.stable_cv.map({True: 'yes', False: 'no'}); th['stable_abs_0p5pp'] = th.stable_abs_0p5pp.map({True: 'yes', False: 'no'})
    tex_table(th.sort_values('median_pct', ascending=False), ['set', 'ba', 'median_pct', 'cv', 'range_pp', 'stable_cv', 'stable_abs_0p5pp', 'size'],
              ['Set', 'BA', '$\\theta$ (\\%)', 'CV', 'Range (pp)', 'Stable (CV)', 'Stable (range)', 'Years'],
              [None, None, '{:.2f}', '{:.2f}', '{:.2f}', None, None, '{:d}'], 'si_theta.tex',
              'Resolution threshold $\\theta$ (\\% of annual emissions, 4 h blocks) for BAs with at least three valid years; stability by coefficient of variation ($\\leq$ 0.5) and by absolute range ($\\leq$ 0.5 percentage points) (descriptive).', 'tab:si-theta', longtab=True)
    # SI: absolute disagreement by BA, discovery and 2023 separated
    ad = R(P3 / 'abs_disagreement.csv'); ad = ad[(ad.load == 'bdg2') & (ad.block_h == 4)]
    g = ad.groupby(['set', 'ba']).agg(n=('year', 'size'), CS=('CS_med_recomputed', 'median'), ben=('benefit_best_pct_E', 'median'),
                                     adp=('AD_pctE_med', 'median'), adk=('AD_kg_per_MWh_shifted_med', 'median')).reset_index()
    g['CS'] *= 100; g['ben'] *= 100; g['adp'] *= 100; g['set'] = g.set.map({'discovery': 'discovery', 'a': '(a) 2023', 'b': '(b)'})
    tex_table(g.sort_values(['set', 'CS'], ascending=[True, False]), ['set', 'ba', 'n', 'CS', 'ben', 'adp', 'adk'],
              ['Set', 'BA', 'BA-years', 'CS (\\%)', 'Benefit (\\% E)', 'Absolute (\\% E)', 'kg/MWh shifted'],
              [None, None, '{:d}', '{:.0f}', '{:.2f}', '{:.2f}', '{:.0f}'], 'si_absdis.tex',
              'Absolute disagreement of load-shifting claims by set and BA (descriptive, added after the confirmation run): median CS, consensus-best benefit (\\% of annual emissions), (max$-$min) $\\Delta E$ across S1, S2, S3r as \\% of annual emissions and in kg CO$_2$e per MWh shifted; BDG2 profiles, 4 h blocks, 10\\% shift, median over valid years. Discovery years (2019--2022) and 2023 are shown separately.', 'tab:si-ad', longtab=True)
    # SI: methods survey (P1b A2)
    sv = pd.DataFrame([
        ('EIA hourly CO$_2$ estimate (S7)', 'fixed annual, by BA and fuel', 'direct', 'both'),
        ('gridemissions (de Chalendar)', 'fixed, one national set (IPCC)', 'life cycle', 'both'),
        ('Electricity Maps', 'fixed by technology; US: eGRID-based', 'both', 'consumption'),
        ('WattTime AOER', 'fixed annual by fuel (as documented)', 'direct', 'consumption'),
        ('Wattnet (Ferreira et al.)', 'fixed by technology', 'both', 'consumption'),
        ('Khepri (Nicolaysen)', 'fixed by technology (IPCC AR5)', 'life cycle', 'generation'),
        ('OGE (S1, S2)', 'not fixed: measured unit-level hourly emissions', 'direct', 'both'),
        ('NREL hourly emission factors', 'not fixed: dispatch model, month$\\times$hour', 'direct', 'generation'),
        ('NREL Cambium', 'unverified (site did not respond)', '--', '--'),
        ('Ember', 'unverified (robots.txt not readable)', '--', '--')], columns=['src', 'rate', 'scope', 'basis'])
    tex_table(sv, ['src', 'rate', 'scope', 'basis'], ['Source', 'Fuel or technology rate', 'Direct or life cycle', 'Basis'], [None] * 4, 'si_survey.tex',
              'Methods of public hourly factor sources, read from their documentation on 4 December 2026 (exploratory survey of the discovery phase). Of the eight sources whose documentation could be read, six combine a generation or consumption mix with fixed rates and two do not; two could not be read.', 'tab:si-survey', align='p{4.2cm}p{5.2cm}ll')
    # SI: all EIA-930 BAs
    bl = R(P3B / 'posthoc_ba_list.csv')
    bl['reason'] = bl.reason.str.replace('in study: ', 'in: ').str.replace('out: ', 'out: ')
    tex_table(bl.sort_values(['reason', 'ba']), ['ba', 'region', 'reason'], ['BA', 'EIA-930 region', 'In or out of the 53 study BAs, and why'], [None] * 3,
              'si_all_bas.tex', 'All balancing authorities of the EIA-930 reference table (post hoc, added after review). A BA enters the study if OGE provides hourly consumed and generated files and EIA-930 reports net generation in every year 2019--2022; the ten discovery BAs were chosen in the scoping phase.', 'tab:si-allba', longtab=True, size='\\scriptsize', align='llp{9cm}')
    # SI: post hoc generation-only test and sign
    go = R(P3B / 'posthoc_gen_only.csv'); go = go[go.k.notna()].copy()
    go['core'] = go.core.map({'orig': 'S1, S2, S3r', 'gen2': 'S2, S3r', 'gen3': 'S2, S3r, S3o'})
    go['set'] = go.set.map({'discovery': 'discovery', 'a': '(a) 2023', 'b': '(b) unseen'})
    go['res'] = [f'{int(k)}/{int(n)}' for k, n in zip(go.k, go.n)]; go['ci'] = [f'{a:.2f}--{b:.2f}' for a, b in zip(go.wilson_lo, go.wilson_hi)]
    tex_table(go, ['core', 'set', 'res', 'share', 'ci'], ['Sources', 'Set', 'BAs meeting criterion', 'Share', 'Wilson 95\\% CI'],
              [None, None, None, '{:.2f}', None], 'si_genonly.tex',
              'H1 criteria applied to the generation-basis cores (post hoc, added after review; does not change the confirmatory result). Discovery uses the persistence rule of the discovery plan (at least 2 of 3 block sizes in at least 3 of 4 years).', 'tab:si-gen', align='lllrl')
    sg = R(P3B / 'posthoc_sign.csv')
    sg['core'] = sg.core.map({'orig': 'S1, S2, S3r', 'gen2': 'S2, S3r'}); sg['set'] = sg.set.map({'discovery': 'discovery', 'a': '(a)', 'b': '(b)', 'all_valid_confirmation': '(a)+(b)'})
    for c in ['same_sign_share_med', 'min_dE_best_pctE_med', 'benefit_best_pctE_med']: sg[c] = 100 * sg[c]
    tex_table(sg, ['core', 'set', 'n_ba_years', 'same_sign_share_med', 'benefit_best_pctE_med', 'min_dE_best_pctE_med', 'n_ba_years_min_dE_best_pos'],
              ['Sources', 'Set', 'BA-years', 'Same sign (\\% of options)', 'Mean benefit (\\% E)', 'Smallest source benefit (\\% E)', 'BA-years with smallest $>$ 0'],
              [None, None, '{:d}', '{:.0f}', '{:.2f}', '{:.2f}', '{:d}'], 'si_sign.tex',
              'Sign agreement of load-shifting claims (post hoc, added after review; 4 h blocks, BDG2, medians over profiles then BA-years). Same sign: share of kept options for which every source gives a saving or every source gives an increase. Smallest source benefit: $\\min_s \\Delta E$ at the consensus-best option.', 'tab:si-sign', align='llrp{2cm}p{1.8cm}p{2.2cm}p{2.2cm}')

    # SI: signed decomposition (post hoc)
    sd = R(P3B / 'posthoc_signed_decomp.csv')
    for c in ['a_basis_med', 'b_fuel_factor_med', 'c_gen_data_med', 'r_residual_med', 'Delta_S1_minus_S3r_med']: sd[c] = 100 * sd[c]
    sd['set'] = sd.set.map({'a': '(a)', 'b': '(b)'}); sd['opp'] = sd.opposite_axes_ge1pct.map({True: 'yes', False: 'no'})
    sd['largest'] = sd.largest_axis.map({'a_basis': 'a', 'b_fuel_factor': 'b', 'c_gen_data': 'c', 'r_residual': 'r'}).fillna(sd.largest_axis)
    tex_table(sd.sort_values(['set', 'ba']), ['set', 'ba', 'n_years', 'Delta_S1_minus_S3r_med', 'a_basis_med', 'b_fuel_factor_med', 'c_gen_data_med', 'r_residual_med', 'opp', 'largest'],
              ['Set', 'BA', 'Years', 'S1$-$S3r', '$a$', '$b$', '$c$', '$r$', 'Opposite signs', 'Largest'],
              [None, None, '{:d}', '{:.1f}', '{:.1f}', '{:.1f}', '{:.1f}', '{:.1f}', None, None], 'si_signed.tex',
              'Signed decomposition of the level gap between S1 and S3r (post hoc, added after review; \\% of the core mean, median over valid years). $a$ basis, $b$ fuel rate, $c$ generation data, $r$ residual (hourly plant rates and fuel grouping). Opposite signs: two terms of at least 1\\% with opposite signs. Largest: method step (a, b or c) with the largest absolute value.',
              'tab:si-signed', longtab=True, align='llrrrrrrll', size='\\scriptsize')


def main():
    OUT.mkdir(parents=True, exist_ok=True); TAB.mkdir(parents=True, exist_ok=True)
    fig1(); fig2(); fig3(); fig4(); info = toc(); fig_s7(); fig_s2(); tables(); print('ok', info)


if __name__ == '__main__':
    main()
