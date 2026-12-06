"""P2 Viec 3-4 (CONFIRMATORY; PREREG P2/PREREG_P2_O15.md, sha256 in P2/PREREG_P2_O15.sha256).
Per BA-year tables use the loop bodies of p1_analysis.main (E1, E2, E3, M1/S4) and p1b_analysis.main (A1 closure, (d), B1 theta), calling the
hashed helper functions; scope constants are re-bound at run time.
Usage: python p2_analysis.py equiv [tag]   -> run on the discovery set (10 BA x 2019-2022) and compare with P1/P1b CSVs (P2/equiv_checks.csv)
       python p2_analysis.py run [tag]     -> confirmation BA-years: exclusions + per BA-year tables (P2/conf_*{tag}.csv)
       python p2_analysis.py hyp [tag]     -> H1(a), H1(b), H2, H3 (P2/h1_a, h1_b, h2, h3, hypotheses_summary{tag}.csv)"""
import sys, math
import numpy as np, pandas as pd
import common
from common import ROOT, DATA, CORE, LB2KG, TZ, BAS as S0BAS
from b2_eia_egrid import FUELS, KEY
from p0_pilot import gshift, stats as p0_stats, UP
import p1_analysis as pa
import p1b_analysis as pba
from p1_analysis import prep, mh_profile, rms, gshift_sets, cs_stats, MAIN, LAT, BLOCKS, FRACS, THRS, ARCH
from p1b_analysis import annual_rates, cell_rates, hourly_rates, factor, cs_pair

P2 = ROOT / 'P2'; CONF = DATA / 'confirm'
UNSEEN = pd.read_csv(ROOT / 'P1' / 'unseen_ba_metadata.csv').ba.str.strip().tolist()
ALLY = [2019, 2020, 2021, 2022, 2023]
HDR = '# CONFIRMATORY (xac nhan) - P2: PREREG P2/PREREG_P2_O15.md (sha256 eb8461dd...). Sets: (a) 10 S0 BAs x 2023; (b) 43 unseen BAs x 2019-2023\n'
GCOL = {f: 'gen_' + KEY[f] + '_' + f.split()[0].lower() for f in FUELS}


def wcsv(df, name, tag='', hdr=HDR):
    with open(P2 / f'{name}{tag}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(hdr); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def scope(bas, years):
    pa.BAS = list(bas); pa.YEARS = list(years)


def set_tz():
    t = pd.read_csv(P2 / 'ba_timezones.csv')
    for r in t.itertuples():
        if not r.tz_unknown: TZ[r.ba] = r.tz
    return t


def exclusion_flags(ba, year, fac, prof, gate_row):
    """PREREG s2: low_mean, missing_hours, gate_fail, few_options."""
    F = fac[(fac.ba == ba) & (fac.year == year)].pivot(index='t_utc', columns='source', values='f')
    lt = pd.date_range(f'{year}-01-01', f'{year + 1}-01-01', freq='h', tz=TZ[ba], inclusive='left')
    N = len(lt); allh = pd.DatetimeIndex(lt.tz_convert('UTC').tz_localize(None))
    Fa = F.reindex(allh)
    r = {'ba': ba, 'year': year, 'hours_local_year': N}
    for s in CORE:
        col = Fa[s] if s in Fa else pd.Series(np.nan, index=allh)
        r[f'mean_{s}'] = float(col.mean()); r[f'missing_share_{s}'] = float(col.isna().mean())
    r['low_mean'] = bool(any(not (r[f'mean_{s}'] >= 20) for s in CORE))
    r['missing_hours'] = bool(any(r[f'missing_share_{s}'] > 0.05 for s in CORE))
    rel = gate_row.get('rel_diff', np.nan) if gate_row is not None else np.nan
    r['gate_rel_diff'] = float(rel) if rel is not None else np.nan
    r['gate_fail'] = bool(not (abs(rel) <= 0.10)) if rel is not None else True
    try:
        Fp, L, ltp, day, _ = prep(ba, year, fac, prof)
        dE, _, _ = gshift(L, Fp[CORE].to_numpy(float), day, ltp.hour.values, 4, 0.10)
        m = np.abs(dE).mean(2); nk = (m >= 0.10 * m.max(1, keepdims=True)).sum(1)
        r['kept_opts_4h_med'] = float(np.median(nk)); r['few_options'] = bool(np.median(nk) < 5)
    except Exception as e:
        r['kept_opts_4h_med'] = np.nan; r['few_options'] = True; r['few_options_error'] = repr(e)[:120]
    r['excluded'] = bool(r['low_mean'] or r['missing_hours'] or r['gate_fail'] or r['few_options'])
    return r


def analyze(ba, year, fac, prof, s3, ofh, gf, s4row, out, e2t_r_for_check=None):
    """One BA-year. Body copied from p1_analysis.main (E1, E2, E3, M1/S4) and p1b_analysis.main (A1, d, B1)."""
    F, L, lt, day, ndrop = prep(ba, year, fac, prof)
    hour = lt.hour.values; H = len(F)
    Fc = F[CORE].to_numpy(float)
    # ---------------- E1
    mu = {s: float(F[s].mean()) for s in MAIN}
    mc = np.array([mu[s] for s in CORE])
    Lv = float((mc.max() - mc.min()) / mc.mean())
    Fn = Fc / Fc.mean(0)
    Pm = mh_profile(Fn, lt)
    T = max(rms(Pm[:, a] - Pm[:, b]) for a, b in UP)
    Tpair = {f'T_{CORE[a]}_{CORE[b]}': rms(Pm[:, a] - Pm[:, b]) for a, b in UP}
    corr = np.corrcoef(Fc.T); cmin = min(corr[a, b] for a, b in UP)
    rmsh = max(rms(Fn[:, a] - Fn[:, b]) for a, b in UP)
    bn, _, _ = gshift(L, Fn, day, hour, 4, 0.10); tau_n = p0_stats(bn).tau_min.median()
    S4ba = s4row['egrid_ba_c2erta_lb'] * LB2KG; S4sr = s4row['egrid_sr_c2erta_lb'] * LB2KG
    Ereal = L @ Fc
    r = {'ba': ba, 'year': year, 'gate_fail': gf, 'hours': H, 'hours_dropped': ndrop, 'L': Lv, 'T': T, **Tpair,
         'hourly_corr_min': cmin, 'timing_rms_norm_max': rmsh, 'timing_1_minus_tau': 1 - tau_n,
         'D1_real_med': float(np.median((Ereal.max(1) - Ereal.min(1)) / Ereal.mean(1))),
         **{f'mu_{s}': mu[s] for s in MAIN}, 'S4_ba': S4ba, 'S4_sr': S4sr}
    for a, b in UP:
        r[f'L_{CORE[a]}_{CORE[b]}'] = abs(mc[a] - mc[b]) / ((mc[a] + mc[b]) / 2)
    for s in CORE: r[f'rel_{s}_vs_S4ba'] = mu[s] / S4ba - 1
    out['e1'].append(r)
    # ---------------- E2 level + timing
    F2 = F[LAT].dropna(); extra = len(F) - len(F2)
    lt2 = pd.DatetimeIndex(F2.index).tz_localize('UTC').tz_convert(TZ[ba])
    m2 = F2.mean(); mbar = float(m2[CORE].mean()); x = (m2 / mbar).to_dict()
    b_ = 0.5 * ((x['S3o'] - x['S3r']) + (x['S2a'] - x['S2e'])); c_ = 0.5 * ((x['S2e'] - x['S3r']) + (x['S2a'] - x['S3o']))
    inter = (x['S2a'] - x['S2e']) - (x['S3o'] - x['S3r']); r_ = x['S2'] - x['S2a']; a_ = x['S1'] - x['S2']
    Dl = x['S1'] - x['S3r']
    ES = (abs(a_) + abs(b_) + abs(c_)) / (abs(a_) + abs(b_) + abs(c_) + abs(r_))
    out['e2l'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'extra_hours_dropped': extra, 'mu_bar': mbar,
                       **{f'x_{s}': x[s] for s in LAT}, 'Delta_S1_minus_S3r': Dl, 'a_basis': a_, 'b_fuel_factor': b_, 'c_gen_data': c_,
                       'interaction_bc': inter, 'r_residual': r_, 'sum_check': a_ + b_ + c_ + r_ - Dl, 'ES': ES, 'L': Lv})
    Fn2 = F2.to_numpy(float) / F2.to_numpy(float).mean(0)
    P2m = mh_profile(Fn2, lt2); P2d = {s: P2m[:, i] for i, s in enumerate(LAT)}
    V = P2d['S1'] - P2d['S3r']
    vb = 0.5 * ((P2d['S3o'] - P2d['S3r']) + (P2d['S2a'] - P2d['S2e'])); vc = 0.5 * ((P2d['S2e'] - P2d['S3r']) + (P2d['S2a'] - P2d['S3o']))
    vr = P2d['S2'] - P2d['S2a']; va = P2d['S1'] - P2d['S2']; nV = rms(V)
    ct = {k: float(np.mean(v * V) / nV) for k, v in (('a', va), ('b', vb), ('c', vc), ('r', vr))}
    out['e2t'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'rmsV_S1_vs_S3r': nV, **{f'contrib_{k}': v for k, v in ct.items()},
                       'sum_check': sum(ct.values()) - nV, **{f'norm_v_{k}': rms(v) for k, v in (('a', va), ('b', vb), ('c', vc), ('r', vr))},
                       'ES_T': (abs(ct['a']) + abs(ct['b']) + abs(ct['c'])) / sum(abs(v) for v in ct.values())})
    # ---------------- E3
    flat = np.full((1, H), 1.0 / H)
    for load, LL, FF in (('bdg2', L, Fc), ('flat', flat, Fc), ('bdg2_normalised', L, Fn)):
        Ec = (LL @ FF).mean(1); Es = LL @ FF
        for bh in BLOCKS:
            for frac in FRACS:
                dE, opts, cap = gshift(LL, FF, day, hour, bh, frac)
                for thr in THRS:
                    st = cs_stats(dE, thr, Ec)
                    out['e3'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'block_h': bh, 'shift': frac, 'threshold': thr,
                                      'n_opts': len(opts), 'capped_day_opts': cap, **st})
                    sec = p0_stats(dE, thr); bests = dE.max(1)
                    out['e3s'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'block_h': bh, 'shift': frac, 'threshold': thr,
                                       'tau_min_med': sec.tau_min.median(), 'flip_max_mean': sec.flip_max.mean(), 'best_all_share': sec.best_all.mean(),
                                       'regret_rel_med': sec.regret_max.median(), 'regret_abs_med_kg': sec.regret_abs_max.median(),
                                       'regret_abs_pct_E_med': float(np.median(sec.regret_abs_max.to_numpy() / Ec)),
                                       **{f'best_{s}_med_kg': float(np.median(bests[:, i])) for i, s in enumerate(CORE)},
                                       **{f'best_{s}_pct_E_med': float(np.median(bests[:, i] / Es[:, i])) for i, s in enumerate(CORE)}})
        for frac in FRACS:
            for nm, (A, B) in ARCH.items():
                X = gshift_sets(LL, FF, day, hour, A, B, frac)
                mu_ = X.mean(1); rg = X.max(1) - X.min(1)
                with np.errstate(invalid='ignore', divide='ignore'):
                    cs = rg / np.abs(mu_)
                out['e3a'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'archetype': nm, 'shift': frac,
                                   'dE_mean_med_kg': float(np.median(mu_)), 'dE_mean_pct_E_med': float(np.median(mu_ / Ec)),
                                   **{f'dE_{s}_med_kg': float(np.median(X[:, i])) for i, s in enumerate(CORE)},
                                   'CS_med': float(np.median(cs)), 'share_CS_ge25': float(np.mean(cs >= .25)), 'share_CS_ge50': float(np.mean(cs >= .5)),
                                   'sign_disagree_share': float(np.mean((X.max(1) > 0) & (X.min(1) < 0)))})
    for load, LL in (('bdg2', L), ('flat', flat)):
        Es = LL @ Fc; med = np.median(Es, 0) if load == 'bdg2' else Es[0]
        out['m1s4'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'S4_ba_kg': S4ba,
                            **{f'E_{s}': float(med[i]) for i, s in enumerate(CORE)},
                            **{f'S4_vs_{s}': float(S4ba / med[i] - 1) for i, s in enumerate(CORE)},
                            'S4_within_core_range': bool(med.min() <= S4ba <= med.max()),
                            'S4_share_profiles_within': float(np.mean((Es.min(1) <= S4ba) & (S4ba <= Es.max(1))))})
    # ---------------- P1b: A1 closure, (d), B1
    o = ofh[(ofh.ba == ba) & (ofh.year == year)].set_index('t_utc')
    e = s3[(s3.ba == ba) & (s3.year == year)].set_index('t_utc')
    gen_all = o[[f'gen|{f}' for f in FUELS]].set_axis(FUELS, axis=1); co2_all = o[[f'co2e_kg|{f}' for f in FUELS]].set_axis(FUELS, axis=1)
    ann = annual_rates(gen_all, co2_all)
    lt_all = pd.DatetimeIndex(o.index).tz_localize('UTC').tz_convert(TZ[ba]); assert set(lt_all.year) == {year}
    Rmh_all = cell_rates(gen_all, co2_all, lt_all.month.values, lt_all.hour.values, ann)
    Rd_all = hourly_rates(gen_all, co2_all, Rmh_all)
    pos = o.index.get_indexer(F.index); assert (pos >= 0).all()
    Rmh, Rd = Rmh_all[pos], Rd_all[pos]
    GE = np.column_stack([e[GCOL[f]].reindex(F.index).clip(lower=0).to_numpy() for f in FUELS])
    GO = gen_all.clip(lower=0).to_numpy()[pos]
    S3o = factor(GE, ann.to_numpy()); S3h = factor(GE, Rmh); S3d = factor(GE, Rd)
    src = {'S3o': S3o, 'S3h': S3h, 'S3d': S3d}
    for fu, nm in (('Natural Gas', 'S3h_gas'), ('Coal', 'S3h_coal')):
        R = np.tile(ann.to_numpy(), (len(F), 1)); j = FUELS.index(fu); R[:, j] = Rmh[:, j]; src[nm] = factor(GE, R)
    S2h = factor(GO, Rmh)
    out['ck'].append({'ba': ba, 'year': year, 'check': 'S3o_rebuilt_vs_factors_maxabs', 'value': float(np.nanmax(np.abs(S3o - F.S3o.to_numpy())))})
    keep_h = np.all([np.isfinite(v) for v in src.values()], axis=0)
    gw = GE.sum(1)
    lvl = {k: float(np.nansum(v * gw) / gw[np.isfinite(v)].sum()) for k, v in src.items()}
    lfail = {k: abs(lvl[k] / lvl['S3o'] - 1) > 0.01 for k in ('S3h', 'S3d')}
    out['lv'].append({'ba': ba, 'year': year, **{f'genw_{k}': v for k, v in lvl.items()},
                      'rel_S3h_vs_S3o': lvl['S3h'] / lvl['S3o'] - 1, 'rel_S3d_vs_S3o': lvl['S3d'] / lvl['S3o'] - 1,
                      'level_check_fail': bool(lfail['S3h'] or lfail['S3d']), 'hours_dropped_extra': int((~keep_h).sum())})
    lf = out['lv'][-1]['level_check_fail']
    Lk = L[:, keep_h]; dk = pd.factorize(day[keep_h])[0]; hk = hour[keep_h]
    M = np.column_stack([F.S2.to_numpy()[keep_h]] + [src[k][keep_h] for k in ('S3o', 'S3h', 'S3d', 'S3h_gas', 'S3h_coal')])
    names = ['S2', 'S3o', 'S3h', 'S3d', 'S3h_gas', 'S3h_coal']
    for norm in (False, True):
        MM = M / M.mean(0) if norm else M
        for bh in BLOCKS:
            dE, opts, _ = gshift(Lk, MM, dk, hk, bh, 0.10)
            m = np.abs(dE[:, :, 0]); keep = m >= 0.10 * m.max(1, keepdims=True)
            cs = {n: cs_pair(dE[:, :, 0], dE[:, :, i], keep) for i, n in enumerate(names) if i > 0}
            out['a1'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'level_check_fail': lf, 'normalised': norm, 'block_h': bh,
                              **{f'CS_S2_{n}': v for n, v in cs.items()},
                              **{f'closure_{n}': 1 - cs[n] / cs['S3o'] for n in ('S3h', 'S3d', 'S3h_gas', 'S3h_coal')}})
    Fd = F[LAT].copy(); Fd['S2h'] = S2h; Fd['S3h'] = S3h; Fd = Fd.dropna()
    ltd = pd.DatetimeIndex(Fd.index).tz_localize('UTC').tz_convert(TZ[ba])
    X = Fd.to_numpy(float); Pm = mh_profile(X / X.mean(0), ltd); P = {s: Pm[:, i] for i, s in enumerate(Fd.columns)}
    V = P['S1'] - P['S3r']; nV = rms(V)
    vec = {'a': P['S1'] - P['S2'], 'b': 0.5 * ((P['S3o'] - P['S3r']) + (P['S2a'] - P['S2e'])),
           'c': 0.5 * ((P['S2e'] - P['S3r']) + (P['S2a'] - P['S3o'])), 'd': P['S2h'] - P['S2a'], 'r_prime': P['S2'] - P['S2h']}
    ctd = {k: float(np.mean(v * V) / nV) for k, v in vec.items()}
    out['dd'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'rmsV': nV, **{f'contrib_{k}': v for k, v in ctd.items()},
                      'sum_check': sum(ctd.values()) - nV, 'share_d_of_abs': abs(ctd['d']) / sum(abs(v) for v in ctd.values()),
                      'norm_d_eia_S3h_minus_S3o': rms(P['S3h'] - P['S3o']), 'norm_d_oge_S2h_minus_S2a': rms(vec['d']), 'norm_rprime': rms(vec['r_prime'])})
    for load, LL in (('bdg2', L), ('flat', flat)):
        Ep = (LL @ Fc).mean(1)
        for bh in BLOCKS:
            dE, opts, _ = gshift(LL, Fc, day, hour, bh, 0.10)
            th, nres = [], []
            for p in range(dE.shape[0]):
                Xp = dE[p]; mm = np.abs(Xp).mean(1); keep = mm >= 0.10 * mm.max()
                mu2 = Xp.mean(1); rg = Xp.max(1) - Xp.min(1)
                with np.errstate(invalid='ignore', divide='ignore'):
                    bd = np.abs(mu2) / rg
                b = mu2 / Ep[p]; bad = keep & (b > 0) & (bd < 1)
                th.append(float(b[bad].max()) if bad.any() else 0.0)
                nres.append(float(np.mean(bd[keep & (b > 0)] >= 1)) if (keep & (b > 0)).any() else np.nan)
            out['b1'].append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'block_h': bh, 'theta_pctE_med': float(np.median(th)),
                              'theta_q25': float(np.quantile(th, .25)), 'theta_q75': float(np.quantile(th, .75)),
                              'share_positive_kept_resolved_med': float(np.nanmedian(nres)),
                              'best_benefit_pctE_med': float(np.median([(dE[p].mean(1) / Ep[p]).max() for p in range(dE.shape[0])]))})


KEYS = ['e1', 'e2l', 'e2t', 'e3', 'e3s', 'e3a', 'm1s4', 'lv', 'a1', 'dd', 'b1', 'ck']


def equiv(tag=''):
    scope(S0BAS, [2019, 2020, 2021, 2022])
    fac = pd.read_parquet(DATA / 'factors_2019_2022.parquet'); prof = pd.read_parquet(DATA / 'profiles_2019_2022.parquet')
    s3 = pd.read_parquet(DATA / 's3_eia_2019_2022.parquet'); ofh = pd.read_parquet(DATA / 'oge_fuel_hourly_2019_2022.parquet')
    s4 = pd.read_csv(ROOT / 'P1' / 's4_by_year.csv').set_index(['ba', 'year']); gate = pd.read_csv(ROOT / 'P1' / 'gate_by_year.csv').set_index(['ba', 'year'])
    out = {k: [] for k in KEYS}
    for year in [2019, 2020, 2021, 2022]:
        for ba in S0BAS:
            analyze(ba, year, fac, prof, s3, ofh, not bool(gate.loc[(ba, year), 'pass_10pct']), s4.loc[(ba, year)], out)
    D = {k: pd.DataFrame(v) for k, v in out.items()}
    rd = lambda p: pd.read_csv(p, comment='#')
    pairs = [('e1', ROOT / 'P1/e1_level_timing.csv', ['ba', 'year']), ('e2l', ROOT / 'P1/e2_decomp_level.csv', ['ba', 'year']),
             ('e2t', ROOT / 'P1/e2_decomp_timing.csv', ['ba', 'year']), ('e3', ROOT / 'P1/e3_claim_spread.csv', ['ba', 'year', 'load', 'block_h', 'shift', 'threshold']),
             ('e3s', ROOT / 'P1/e3_secondary.csv', ['ba', 'year', 'load', 'block_h', 'shift', 'threshold']),
             ('e3a', ROOT / 'P1/e3_archetypes.csv', ['ba', 'year', 'load', 'archetype', 'shift']), ('m1s4', ROOT / 'P1/m1_s4_baseline.csv', ['ba', 'year', 'load']),
             ('a1', ROOT / 'P1b/a1_fixed_factor.csv', ['ba', 'year', 'normalised', 'block_h']), ('dd', ROOT / 'P1b/a1_decomp_timing_d.csv', ['ba', 'year']),
             ('b1', ROOT / 'P1b/b1_resolution.csv', ['ba', 'year', 'load', 'block_h']), ('lv', ROOT / 'P1b/a1_level_check.csv', ['ba', 'year'])]
    CK = []
    for k, p, key in pairs:
        old = rd(p); new = D[k]
        m = new.merge(old, on=key, suffixes=('', '_old'))
        num = [c for c in new.columns if c not in key and c + '_old' in m and pd.api.types.is_numeric_dtype(new[c]) and new[c].dtype != bool]
        r10 = np.vectorize(lambda v: float('%.10g' % v) if np.isfinite(v) else v)   # P1/P1b CSVs are written with '%.10g'
        dev = max((float(np.nanmax(np.abs(r10(m[c].astype(float).to_numpy()) - m[c + '_old'].astype(float).to_numpy()))) if m[c].notna().any() else 0.0) for c in num)
        CK.append({'table': k, 'p1_file': str(p).split('O15_Hourly-grid-factor-source-disagreement')[-1], 'rows_new': len(new), 'rows_old': len(old),
                   'rows_matched': len(m), 'n_numeric_cols': len(num), 'max_abs_dev': dev, 'pass_1e-9': bool(dev <= 1e-9 and len(m) == len(old))})
    ck = pd.DataFrame(CK); ck.to_csv(P2 / f'equiv_checks{tag}.csv', index=False); print(ck.to_string())


def load_conf():
    fs = lambda k: pd.concat([pd.read_parquet(p) for p in sorted(CONF.glob(f'{k}_*.parquet'))], ignore_index=True)
    fac, prof, s3, ofh = fs('factors'), fs('profiles'), fs('s3'), fs('oge_fuel')
    gate = pd.concat([pd.read_csv(p) for p in sorted(P2.glob('build_gate_*.csv'))]).set_index(['ba', 'year'])
    s4 = pd.concat([pd.read_csv(p) for p in sorted(P2.glob('build_s4_*.csv'))]).set_index(['ba', 'year'])
    nod = pd.concat([pd.read_csv(p) for p in sorted(P2.glob('build_nodata_*.csv'))])
    return fac, prof, s3, ofh, gate, s4, nod


def conf_units():
    """Confirmation BA-years: (a) 10 S0 x 2023, (b) 43 unseen x 2019-2023. No discovery BA-year."""
    return [('a', b, 2023) for b in S0BAS] + [('b', b, y) for b in UNSEEN for y in ALLY]


def run(tag=''):
    tz = set_tz(); bad_tz = set(tz[tz.tz_unknown].ba)
    scope(S0BAS + UNSEEN, ALLY)
    fac, prof, s3, ofh, gate, s4, nod = load_conf()
    nodk = set(zip(nod.ba, nod.year)); have = set(zip(fac.ba, fac.year))
    out = {k: [] for k in KEYS}; EX = []
    for st, ba, year in conf_units():
        assert not (ba in S0BAS and year < 2023)
        r = {'set': st, 'ba': ba, 'year': year}
        if ba in bad_tz: EX.append({**r, 'tz_unknown': True, 'no_data': True, 'excluded': True}); continue
        if (ba, year) in nodk or (ba, year) not in have: EX.append({**r, 'tz_unknown': False, 'no_data': True, 'excluded': True}); continue
        g = gate.loc[(ba, year)].to_dict() if (ba, year) in gate.index else None
        fl = exclusion_flags(ba, year, fac, prof, g)
        EX.append({**r, 'tz_unknown': False, 'no_data': False, **{k: v for k, v in fl.items() if k not in ('ba', 'year')},
                   'thermal_share': float(s4.loc[(ba, year), 'thermal_share']) if (ba, year) in s4.index else np.nan})
        if fl['excluded']: continue
        analyze(ba, year, fac, prof, s3, ofh, False, s4.loc[(ba, year)], out)
        print(st, ba, year, 'done', file=sys.stderr, flush=True)
    ex = pd.DataFrame(EX)
    for c in ('low_mean', 'missing_hours', 'gate_fail', 'few_options'):
        ex[c] = ex[c].fillna(False).astype(bool)
    wcsv(ex, 'exclusions', tag)
    for k in KEYS: wcsv(pd.DataFrame(out[k]), f'conf_{k}', tag)


def wilson(k, n, z=1.959963984540054):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def hyp(tag=''):
    rd = lambda n: pd.read_csv(P2 / f'{n}{tag}.csv', comment='#')
    ex = rd('exclusions'); e3 = rd('conf_e3'); e1 = rd('conf_e1'); e2l = rd('conf_e2l'); e2t = rd('conf_e2t')
    valid = ex[~ex.excluded][['set', 'ba', 'year', 'thermal_share']]
    main_ = e3[(e3.load == 'bdg2') & (e3['shift'] == 0.10) & (e3.threshold == 0.10)]
    py = main_.groupby(['ba', 'year']).apply(lambda d: pd.Series({'n_blocks_CS_ge25': int((d.CS_med >= 0.25).sum()),
                                                                   **{f'CS_med_{b}h': float(d[d.block_h == b].CS_med.iloc[0]) for b in BLOCKS}}),
                                             include_groups=False).reset_index()
    py['pass_year'] = py.n_blocks_CS_ge25 >= 2
    S = []
    # H1(a)
    a = ex[ex.set == 'a'][['ba', 'year', 'excluded']].merge(py, on=['ba', 'year'], how='left')
    a['pass_year'] = a.pass_year.fillna(False).astype(bool) & ~a.excluded
    na = int(a.pass_year.sum()); nva = int((~a.excluded).sum())
    lo, hi = wilson(na, 10)
    wcsv(a, 'h1_a', tag)
    for sub, d in (('all10', a), ('excl_BPAT_LDWP', a[~a.ba.isin(['BPAT', 'LDWP'])])):
        n_ = int(d.pass_year.sum()); need = 5 if sub == 'all10' else 4
        S.append({'hypothesis': 'H1(a)', 'subset': sub, 'threshold_verbatim': '>= 5/10 S0 BAs pass in 2023 (BA-year pass: CS_med >= 25 % on >= 2/3 block sizes; excluded = not pass)' if sub == 'all10'
                  else 'descriptive (8 BAs; 4/8 shown for reference)', 'value': f'{n_}/{len(d)} pass; valid {int((~d.excluded).sum())}; share of valid {n_ / max(1, int((~d.excluded).sum())):.3f}',
                  'ci95_wilson': f'[{wilson(n_, len(d))[0]:.3f}, {wilson(n_, len(d))[1]:.3f}]', 'result': ('ĐẠT' if n_ >= need else 'TRƯỢT') if sub == 'all10' else 'mô tả'})
    # H1(b)
    b = ex[ex.set == 'b'][['ba', 'year', 'excluded']].merge(py, on=['ba', 'year'], how='left')
    b['pass_year'] = b.pass_year.fillna(False).astype(bool) & ~b.excluded
    bb = b.groupby('ba').agg(n_valid=('excluded', lambda s: int((~s).sum())), n_pass=('pass_year', 'sum')).reset_index()
    bb['in_denominator'] = bb.n_valid >= 3; bb['ba_pass'] = bb.in_denominator & (bb.n_pass >= 3)
    N = int(bb.in_denominator.sum()); k = int(bb.ba_pass.sum()); lo, hi = wilson(k, N)
    wcsv(b, 'h1_b_years', tag); wcsv(bb, 'h1_b', tag)
    S.append({'hypothesis': 'H1(b)', 'subset': 'unseen', 'threshold_verbatim': '>= 40 % of unseen BAs pass (BA pass: >= 3 passing years among valid 2019-2023; denominator: BAs with >= 3 valid years)',
              'value': f'{k}/{N} = {k / N if N else np.nan:.3f}', 'ci95_wilson': f'[{lo:.3f}, {hi:.3f}]', 'result': ('ĐẠT' if N and k / N >= 0.40 else 'TRƯỢT')})
    # H2
    nrm = e3[(e3.load == 'bdg2_normalised') & (e3['shift'] == 0.10) & (e3.threshold == 0.10) & (e3.block_h == 4)][['ba', 'year', 'CS_med']]
    raw = main_[main_.block_h == 4][['ba', 'year', 'CS_med']]
    h2 = valid.merge(raw, on=['ba', 'year']).merge(nrm, on=['ba', 'year'], suffixes=('_raw', '_norm')).merge(e1[['ba', 'year', 'L']], on=['ba', 'year'])
    h2['R'] = h2.CS_med_norm / h2.CS_med_raw; h2['in_band'] = h2.R.between(0.8, 1.25); h2['L_ge_50'] = h2.L >= 0.5
    wcsv(h2, 'h2', tag)
    for sub, d in (('pooled (a)+(b)', h2), ('(a)', h2[h2.set == 'a']), ('(b)', h2[h2.set == 'b']), ('pooled excl_BPAT_LDWP', h2[~h2.ba.isin(['BPAT', 'LDWP'])])):
        d = d[~d.L_ge_50]; sh = d.in_band.mean() if len(d) else np.nan
        S.append({'hypothesis': 'H2', 'subset': sub, 'threshold_verbatim': 'R = CS_norm/CS_raw (4 h) in [0.8, 1.25] in >= 80 % of valid BA-years with L < 50 % (decision on pooled)',
                  'value': f'{int(d.in_band.sum())}/{len(d)} = {sh:.3f}', 'ci95_wilson': f'[{wilson(int(d.in_band.sum()), len(d))[0]:.3f}, {wilson(int(d.in_band.sum()), len(d))[1]:.3f}]',
                  'result': ('ĐẠT' if sh >= 0.8 else 'TRƯỢT') if sub == 'pooled (a)+(b)' else 'mô tả'})
    # H3
    h3y = valid.merge(e2l[['ba', 'year', 'ES']], on=['ba', 'year']).merge(e2t[['ba', 'year', 'ES_T']], on=['ba', 'year'])
    h3 = h3y.groupby(['set', 'ba']).agg(ES=('ES', 'median'), ES_T=('ES_T', 'median'), thermal_share=('thermal_share', 'median'), n_years=('year', 'size')).reset_index()
    h3['thermal'] = pd.Series(np.where(h3.thermal_share.isna(), None, h3.thermal_share >= 0.60), index=h3.index, dtype=object)
    wcsv(h3, 'h3', tag)
    for sub, d in (('pooled (a)+(b)', h3), ('excl_BPAT_LDWP', h3[~h3.ba.isin(['BPAT', 'LDWP'])])):
        s1 = (d.ES >= 0.8).mean(); th = d[d.thermal == True]; s2 = (th.ES_T < 0.5).mean() if len(th) else np.nan
        S.append({'hypothesis': 'H3(i)', 'subset': sub, 'threshold_verbatim': 'ES (level) >= 0.8 in >= 80 % of BAs (median over valid confirmation years)',
                  'value': f'{int((d.ES >= 0.8).sum())}/{len(d)} = {s1:.3f}', 'ci95_wilson': '', 'result': ('ĐẠT' if s1 >= 0.8 else 'TRƯỢT') if sub.startswith('pooled') else 'mô tả'})
        S.append({'hypothesis': 'H3(ii)', 'subset': sub, 'threshold_verbatim': 'ES_T < 0.5 in >= 80 % of thermal BAs (median eGRID thermal share >= 60 %)',
                  'value': f'{int((th.ES_T < 0.5).sum())}/{len(th)} = {s2:.3f}; unclassified {int(d.thermal.isna().sum())}', 'ci95_wilson': '',
                  'result': ('ĐẠT' if s2 >= 0.8 else 'TRƯỢT') if sub.startswith('pooled') else 'mô tả'})
    s = pd.DataFrame(S)
    h3r = s[(s.hypothesis.str.startswith('H3')) & (s.subset.str.startswith('pooled'))].result
    s = pd.concat([s, pd.DataFrame([{'hypothesis': 'H3', 'subset': 'pooled (a)+(b)', 'threshold_verbatim': 'H3(i) and H3(ii)', 'value': '',
                                     'ci95_wilson': '', 'result': 'ĐẠT' if (h3r == 'ĐẠT').all() else 'TRƯỢT'}])], ignore_index=True)
    wcsv(s, 'hypotheses_summary', tag); print(s[['hypothesis', 'subset', 'value', 'ci95_wilson', 'result']].to_string())


if __name__ == '__main__':
    cmd = sys.argv[1]; tag = sys.argv[2] if len(sys.argv) > 2 else ''
    {'equiv': equiv, 'run': run, 'hyp': hyp}[cmd](tag)
