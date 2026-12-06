"""P1 Viec 3-7 (EXPLORATORY; design: P1/DESIGN_P1_O15.md, sha256 in P1/DESIGN_P1_O15.sha256).
Data: _data/O15/factors_2019_2022.parquet, profiles_2019_2022.parquet, s3_eia_2019_2022.parquet, oge_fuel_hourly_2019_2022.parquet,
      plants_hourly_p1.parquet ; P1/s4_by_year.csv, P1/gate_by_year.csv. 10 S0 BAs x local years 2019-2022 only (asserted).
Deterministic. Usage: python p1_analysis.py [tag]   (tag '_rerun' writes every output with the suffix, for the hash comparison)"""
import itertools, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import spearmanr
from common import *
from b2_eia_egrid import FUELS, KEY
from p0_pilot import gshift, stats as p0_stats, UP, CP

P1 = ROOT / 'P1'; FIG = P1 / 'fig'
YEARS = [2019, 2020, 2021, 2022]
MAIN = ['S1', 'S2', 'S3r', 'S3o']           # hour mask (= S0 mask)
LAT = ['S3r', 'S3o', 'S2e', 'S2a', 'S2', 'S1']
BLOCKS = (2, 4, 6); FRACS = (0.10, 0.20); THRS = (0.10, 0.25)
ARCH = {'i_evening_to_night': (range(18, 22), range(0, 4)), 'ii_evening_to_midday': (range(18, 22), range(10, 14)),
        'iii_afternoon_to_morning': (range(14, 18), range(6, 10))}
HDR = '# EXPLORATORY (kham pha) - P1 discovery set: 10 S0 BAs x local years 2019-2022; not confirmatory. Design: P1/DESIGN_P1_O15.md\n'
XB = ['BPAT', 'LDWP']
GCOL = {f: 'gen_' + KEY[f] + '_' + f.split()[0].lower() for f in FUELS}


def wcsv(df, name, tag):
    with open(P1 / f'{name}{tag}.csv', 'w', newline='', encoding='utf-8') as f:
        f.write(HDR); df.to_csv(f, index=False, float_format='%.10g', lineterminator='\n')


def prep(ba, year, fac, prof):
    assert ba in BAS and year in YEARS
    F = fac[(fac.ba == ba) & (fac.year == year)].pivot(index='t_utc', columns='source', values='f')
    pr = prof[(prof.ba == ba) & (prof.year == year)].pivot(index='t_utc', columns='pid', values='load')
    F = F.reindex(pr.index)
    miss = F[MAIN].isna().any(axis=1)
    F = F[~miss]; pr = pr.loc[F.index]
    L = pr.to_numpy(float).T; L = L / L.sum(1, keepdims=True)
    lt = pd.DatetimeIndex(F.index).tz_localize('UTC').tz_convert(TZ[ba])
    assert set(lt.year) == {year}, (ba, year)               # local calendar year only; never 2023
    day = pd.factorize(lt.normalize().tz_localize(None))[0]
    return F, L, lt, day, int(miss.sum())


def mh_profile(fn, lt):
    """fn: H x S normalised factors -> 288 x S month-hour mean profile (rows ordered month 1..12, hour 0..23)."""
    df = pd.DataFrame(fn); df['m'] = lt.month.values; df['h'] = lt.hour.values
    g = df.groupby(['m', 'h']).mean()
    assert len(g) == 288
    return g.to_numpy()


def rms(x): return float(np.sqrt(np.mean(x ** 2)))


def gshift_sets(L, F, day, hour, A, B, frac):
    """Shift frac of daily energy from hour set A to hour set B (cap 0.9 of A), same formula as p0_pilot.gshift."""
    P = L.shape[0]; S = F.shape[1]; D = day.max() + 1
    out = []
    Ed = np.stack([np.bincount(day, L[p], minlength=D) for p in range(P)])
    I, E, N = {}, {}, {}
    for k, hs in (('a', A), ('b', B)):
        m = np.isin(hour, list(hs)); idx = day[m]
        E[k] = np.stack([np.bincount(idx, L[p, m], minlength=D) for p in range(P)])
        EF = np.stack([[np.bincount(idx, L[p, m] * F[m, s], minlength=D) for s in range(S)] for p in range(P)]).transpose(0, 2, 1)
        N[k] = np.bincount(idx, minlength=D)
        Fu = np.stack([np.bincount(idx, F[m, s], minlength=D) for s in range(S)], 1)
        with np.errstate(invalid='ignore', divide='ignore'):
            Ik = EF / E[k][..., None]; Iu = Fu / N[k][:, None]
        I[k] = np.where(E[k][..., None] > 0, Ik, Iu[None])
    ok = (N['a'] > 0) & (N['b'] > 0)
    ms = np.minimum(frac * Ed, 0.9 * E['a'])
    c = ms[..., None] * (I['a'] - I['b']); c[:, ~ok, :] = 0
    return np.nan_to_num(c).sum(1)                               # P x S


def cs_stats(dE, thr, Ecore):
    """dE: P x J x 3. CS per kept option, per-profile medians, pooled shares, BD at consensus-best option."""
    cs_p, pool, bd, ben, dis = [], [], [], [], []
    for p in range(dE.shape[0]):
        X = dE[p]; m = np.abs(X).mean(1)
        keep = m >= thr * m.max()
        mu = X.mean(1); rg = X.max(1) - X.min(1)
        with np.errstate(invalid='ignore', divide='ignore'):
            cs = rg / np.abs(mu)
        cs_k = cs[keep]
        cs_p.append(np.median(cs_k)); pool.append(cs_k)
        j = int(np.argmax(mu)); ben.append(mu[j]); dis.append(rg[j]); bd.append(np.abs(mu[j]) / rg[j] if rg[j] > 0 else np.inf)
    pool = np.concatenate(pool)
    return {'CS_med': float(np.median(cs_p)), 'CS_p_q25': float(np.quantile(cs_p, .25)), 'CS_p_q75': float(np.quantile(cs_p, .75)),
            'share_CS_ge25': float(np.mean(pool >= 0.25)), 'share_CS_ge50': float(np.mean(pool >= 0.50)), 'n_opts_kept_pooled': int(len(pool)),
            'BD_best_med': float(np.median(bd)), 'benefit_best_med_kg': float(np.median(ben)), 'disagree_best_med_kg': float(np.median(dis)),
            'benefit_best_pct_E': float(np.median(np.array(ben) / Ecore))}


def main(tag=''):
    fac = pd.read_parquet(DATA / 'factors_2019_2022.parquet'); prof = pd.read_parquet(DATA / 'profiles_2019_2022.parquet')
    s3 = pd.read_parquet(DATA / 's3_eia_2019_2022.parquet'); ofh = pd.read_parquet(DATA / 'oge_fuel_hourly_2019_2022.parquet')
    plants = pd.read_parquet(DATA / 'plants_hourly_p1.parquet')
    assert set(fac.ba) <= set(BAS) and set(fac.year) <= set(YEARS) and set(prof.ba) <= set(BAS) and set(prof.year) <= set(YEARS)
    s4 = pd.read_csv(P1 / 's4_by_year.csv').set_index(['ba', 'year'])
    gate = pd.read_csv(P1 / 'gate_by_year.csv').set_index(['ba', 'year'])
    E1, E2L, E2T, E3, E3A, E3S, M1S4, CK, MH, PJM, PJMH, PL = ([] for _ in range(12))
    for year in YEARS:
        for ba in BAS:
            F, L, lt, day, ndrop = prep(ba, year, fac, prof)
            gf = not bool(gate.loc[(ba, year), 'pass_10pct'])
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
            S4ba = s4.loc[(ba, year), 'egrid_ba_c2erta_lb'] * LB2KG; S4sr = s4.loc[(ba, year), 'egrid_sr_c2erta_lb'] * LB2KG
            Ereal = L @ Fc
            r = {'ba': ba, 'year': year, 'gate_fail': gf, 'hours': H, 'hours_dropped': ndrop, 'L': Lv, 'T': T, **Tpair,
                 'hourly_corr_min': cmin, 'timing_rms_norm_max': rmsh, 'timing_1_minus_tau': 1 - tau_n,
                 'D1_real_med': float(np.median((Ereal.max(1) - Ereal.min(1)) / Ereal.mean(1))),
                 **{f'mu_{s}': mu[s] for s in MAIN}, 'S4_ba': S4ba, 'S4_sr': S4sr}
            for a, b in UP:
                r[f'L_{CORE[a]}_{CORE[b]}'] = abs(mc[a] - mc[b]) / ((mc[a] + mc[b]) / 2)
            for s in CORE: r[f'rel_{s}_vs_S4ba'] = mu[s] / S4ba - 1
            E1.append(r)
            mh = pd.DataFrame(Pm, columns=CORE); mh['month'] = np.repeat(range(1, 13), 24); mh['hour'] = np.tile(range(24), 12)
            mh['ba'] = ba; mh['year'] = year; MH.append(mh)
            # ---------------- E2 level + timing on the lattice
            F2 = F[LAT].dropna(); extra = len(F) - len(F2)
            lt2 = pd.DatetimeIndex(F2.index).tz_localize('UTC').tz_convert(TZ[ba])
            m2 = F2.mean(); mbar = float(m2[CORE].mean()); x = (m2 / mbar).to_dict()
            b_ = 0.5 * ((x['S3o'] - x['S3r']) + (x['S2a'] - x['S2e'])); c_ = 0.5 * ((x['S2e'] - x['S3r']) + (x['S2a'] - x['S3o']))
            inter = (x['S2a'] - x['S2e']) - (x['S3o'] - x['S3r']); r_ = x['S2'] - x['S2a']; a_ = x['S1'] - x['S2']
            Dl = x['S1'] - x['S3r']
            ES = (abs(a_) + abs(b_) + abs(c_)) / (abs(a_) + abs(b_) + abs(c_) + abs(r_))
            mc2 = {s: float(m2[s]) for s in CORE}; hi = max(mc2, key=mc2.get); lo = min(mc2, key=mc2.get); pair = tuple(sorted((hi, lo)))
            steps = {('S1', 'S2'): ['a'], ('S2', 'S3r'): ['b', 'c', 'r'], ('S1', 'S3r'): ['a', 'b', 'c', 'r']}[pair]
            parts = {'a': a_, 'b': b_, 'c': c_, 'r': r_}
            ESL = sum(abs(parts[k]) for k in steps if k != 'r') / sum(abs(parts[k]) for k in steps) if sum(abs(parts[k]) for k in steps) > 0 else np.nan
            E2L.append({'ba': ba, 'year': year, 'gate_fail': gf, 'extra_hours_dropped': extra, 'mu_bar': mbar,
                        **{f'x_{s}': x[s] for s in LAT}, 'Delta_S1_minus_S3r': Dl, 'a_basis': a_, 'b_fuel_factor': b_, 'c_gen_data': c_,
                        'interaction_bc': inter, 'r_residual': r_, 'sum_check': a_ + b_ + c_ + r_ - Dl,
                        'path_b_S3r_to_S3o': x['S3o'] - x['S3r'], 'path_cr_S3o_to_S2': x['S2'] - x['S3o'], 'path_a_S2_to_S1': a_,
                        'ES': ES, 'L': Lv, 'abs_r_over_L': abs(r_) / Lv, 'L_pair': f'{pair[0]}-{pair[1]}', 'ES_Lpair': ESL})
            Fn2 = F2.to_numpy(float) / F2.to_numpy(float).mean(0)
            P2 = mh_profile(Fn2, lt2); P2 = {s: P2[:, i] for i, s in enumerate(LAT)}
            V = P2['S1'] - P2['S3r']
            vb = 0.5 * ((P2['S3o'] - P2['S3r']) + (P2['S2a'] - P2['S2e'])); vc = 0.5 * ((P2['S2e'] - P2['S3r']) + (P2['S2a'] - P2['S3o']))
            vr = P2['S2'] - P2['S2a']; va = P2['S1'] - P2['S2']; nV = rms(V)
            ct = {k: float(np.mean(v * V) / nV) for k, v in (('a', va), ('b', vb), ('c', vc), ('r', vr))}
            E2T.append({'ba': ba, 'year': year, 'gate_fail': gf, 'rmsV_S1_vs_S3r': nV, **{f'contrib_{k}': v for k, v in ct.items()},
                        'sum_check': sum(ct.values()) - nV, **{f'norm_v_{k}': rms(v) for k, v in (('a', va), ('b', vb), ('c', vc), ('r', vr))},
                        'interaction_bc_norm': rms((P2['S2a'] - P2['S2e']) - (P2['S3o'] - P2['S3r'])),
                        'ES_T': (abs(ct['a']) + abs(ct['b']) + abs(ct['c'])) / sum(abs(v) for v in ct.values())})
            # ---------------- E2 PJM by fuel (method of p0_diag.py) and hour of day
            if ba == 'PJM':
                o = ofh[(ofh.ba == ba) & (ofh.year == year)].set_index('t_utc').reindex(F.index)
                e = s3[(s3.ba == ba) & (s3.year == year)].set_index('t_utc').reindex(F.index)
                Gt_o = o[[f'gen|{f}' for f in FUELS]].clip(lower=0).sum(axis=1); Gt_e = e.gen_total_mw
                terms = {}
                for f in FUELS:
                    rate = 0.0 if KEY[f] in ('zero', 'other') else s4.loc[(ba, year), 'sr_' + KEY[f]] * LB2KG
                    terms[f] = (o[f'co2e_kg|{f}'] / Gt_o - e[GCOL[f]].clip(lower=0) * rate / Gt_e).fillna(0)
                TT = pd.DataFrame(terms); tot = TT.sum(axis=1); td = tot - tot.mean()
                for f in FUELS:
                    PJM.append({'year': year, 'fuel': f, 'var_share': float(((TT[f] - TT[f].mean()) * td).mean() / td.var(ddof=0)),
                                'recon_corr': float(np.corrcoef(tot, F.S2 - F.S3r)[0, 1])})
                N = F[CORE] / F[CORE].mean(); hr = N.groupby(hour).mean()
                for h in range(24):
                    PJMH.append({'year': year, 'hour': h, 'S2_minus_S3r_norm': hr.S2.iloc[h] - hr.S3r.iloc[h], 'S1_minus_S3r_norm': hr.S1.iloc[h] - hr.S3r.iloc[h]})
            # ---------------- E2 plants: move Centralia / Intermountain out
            if ba in ('BPAT', 'LDWP'):
                pid = 3845 if ba == 'BPAT' else 6481
                pp = plants[(plants.ba == ba) & (plants.year == year) & (plants.plant_id_eia == pid)].set_index('t_utc').reindex(F.index).fillna(0)
                o = ofh[(ofh.ba == ba) & (ofh.year == year)].set_index('t_utc').reindex(F.index)
                e = s3[(s3.ba == ba) & (s3.year == year)].set_index('t_utc').reindex(F.index)
                Go = o[[f'gen|{f}' for f in FUELS]].sum(axis=1); Eo = o[[f'co2e_kg|{f}' for f in FUELS]].sum(axis=1)
                coal_o = float(o['gen|Coal'].sum()); share_coal = float(pp.gen_mwh.sum() / coal_o) if coal_o > 0 else np.nan
                with np.errstate(invalid='ignore', divide='ignore'):
                    S2p = ((Eo - pp.co2e_kg) / (Go - pp.gen_mwh)).to_numpy()
                    S2chk = (Eo / Go).to_numpy()
                rate = {f: (0.0 if KEY[f] in ('zero', 'other') else s4.loc[(ba, year), 'sr_' + KEY[f]] * LB2KG) for f in FUELS}
                G = np.column_stack([e[GCOL[f]].clip(lower=0).to_numpy() for f in FUELS]); efv = np.array([rate[f] for f in FUELS])
                sole = bool(share_coal >= 0.99)
                Gp = G.copy()
                if sole: Gp[:, FUELS.index('Coal')] = 0
                with np.errstate(invalid='ignore', divide='ignore'):
                    S3p = (Gp * efv).sum(1) / Gp.sum(1)
                mS2, mS3, mS1 = float(F.S2.mean()), float(F.S3r.mean()), float(F.S1.mean())
                mS2p, mS3p = float(np.nanmean(S2p)), float(np.nanmean(S3p))
                core_b = np.array([mS1, mS2, mS3]); core_a = np.array([mS1, mS2p, mS3p])
                PL.append({'ba': ba, 'year': year, 'plant_id_eia': pid, 'plant_gen_TWh': pp.gen_mwh.sum() / 1e6, 'plant_co2e_Mt': pp.co2e_kg.sum() / 1e9,
                           'plant_share_of_OGE_coal_gen': share_coal, 'plant_share_of_OGE_co2e': float(pp.co2e_kg.sum() / Eo.sum()),
                           'eia930_coal_TWh': float(e[GCOL['Coal']].clip(lower=0).sum() / 1e6), 'eia930_coal_removed': sole,
                           'S2_check_fuelsum_vs_file_maxabs': float(np.nanmax(np.abs(S2chk - F.S2.to_numpy()))),
                           'mu_S1': mS1, 'mu_S2': mS2, 'mu_S3r': mS3, 'mu_S2_noplant': mS2p, 'mu_S3r_noplant': mS3p,
                           'L_gen_before': abs(mS2 - mS3) / ((mS2 + mS3) / 2), 'L_gen_after': abs(mS2p - mS3p) / ((mS2p + mS3p) / 2),
                           'L_core_before': (core_b.max() - core_b.min()) / core_b.mean(),
                           'L_core_after_S1_unchanged': (core_a.max() - core_a.min()) / core_a.mean()})
            # ---------------- E3
            flat = np.full((1, H), 1.0 / H)
            # 'bdg2_normalised' = supplementary (design deviation, not used for G2/M1): factors divided by own annual mean -> timing-only CS
            for load, LL, FF in (('bdg2', L, Fc), ('flat', flat, Fc), ('bdg2_normalised', L, Fn)):
                Ec = (LL @ FF).mean(1)                                   # core-mean annual E per profile
                Es = LL @ FF
                for bh in BLOCKS:
                    for frac in FRACS:
                        dE, opts, cap = gshift(LL, FF, day, hour, bh, frac)
                        if load == 'bdg2' and bh == 4 and frac == 0.10 and year == 2022:
                            s0 = p0_stats(dE, 0.0); pr = pd.read_csv(ROOT / 'P0' / 'pilot_regret.csv'); pr = pr[(pr.ba == ba) & (pr.threshold == 0)].iloc[0]
                            CK.append({'ba': ba, 'year': year, 'check': 'tau_min_med_vs_pilot_regret', 'value': float(s0.tau_min.median() - pr.tau_min_med)})
                            CK.append({'ba': ba, 'year': year, 'check': 'regret_med_vs_pilot_regret', 'value': float(s0.regret_max.median() - pr.regret_med)})
                            # archetype function == gshift for an aligned option (20-24 -> 0-4)
                            j = opts.index((5, 0)); ga = gshift_sets(LL, Fc, day, hour, range(20, 24), range(0, 4), frac)
                            CK.append({'ba': ba, 'year': year, 'check': 'gshift_sets_equals_gshift(5->0)', 'value': float(np.max(np.abs(ga - dE[:, j, :])))})
                        for thr in THRS:
                            st = cs_stats(dE, thr, Ec)
                            E3.append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'block_h': bh, 'shift': frac, 'threshold': thr,
                                       'n_opts': len(opts), 'capped_day_opts': cap, **st})
                            sec = p0_stats(dE, thr)
                            bests = dE.max(1)                                # P x 3 best saving per source
                            E3S.append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'block_h': bh, 'shift': frac, 'threshold': thr,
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
                        E3A.append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'archetype': nm, 'shift': frac,
                                    'dE_mean_med_kg': float(np.median(mu_)), 'dE_mean_pct_E_med': float(np.median(mu_ / Ec)),
                                    **{f'dE_{s}_med_kg': float(np.median(X[:, i])) for i, s in enumerate(CORE)},
                                    'CS_med': float(np.median(cs)), 'share_CS_ge25': float(np.mean(cs >= .25)), 'share_CS_ge50': float(np.mean(cs >= .5)),
                                    'sign_disagree_share': float(np.mean((X.max(1) > 0) & (X.min(1) < 0)))})
            # ---------------- M1 / S4
            for load, LL in (('bdg2', L), ('flat', flat)):
                Es = LL @ Fc; med = np.median(Es, 0) if load == 'bdg2' else Es[0]
                M1S4.append({'ba': ba, 'year': year, 'gate_fail': gf, 'load': load, 'S4_ba_kg': S4ba,
                             **{f'E_{s}': float(med[i]) for i, s in enumerate(CORE)},
                             **{f'S4_vs_{s}': float(S4ba / med[i] - 1) for i, s in enumerate(CORE)},
                             'S4_within_core_range': bool(med.min() <= S4ba <= med.max()),
                             'S4_share_profiles_within': float(np.mean((Es.min(1) <= S4ba) & (S4ba <= Es.max(1))))})
            print(year, ba, 'done', file=sys.stderr)
    e1 = pd.DataFrame(E1); e2l = pd.DataFrame(E2L); e2t = pd.DataFrame(E2T); e3 = pd.DataFrame(E3); e3a = pd.DataFrame(E3A)
    e3s = pd.DataFrame(E3S); ms4 = pd.DataFrame(M1S4); mh = pd.concat(MH); pjm = pd.DataFrame(PJM); pjmh = pd.DataFrame(PJMH); pl = pd.DataFrame(PL)
    # ---------------- checks vs P0 level/timing (2022)
    plt_ = pd.read_csv(ROOT / 'P0' / 'pilot_level_timing.csv').set_index('ba')
    e22 = e1[e1.year == 2022].set_index('ba')
    for a, b in (('L', 'level_gap_D1flat'), ('hourly_corr_min', 'hourly_corr_min'), ('timing_rms_norm_max', 'timing_rms_norm_max'),
                 ('timing_1_minus_tau', 'timing_gap_1_minus_tau')):
        CK.append({'ba': 'ALL', 'year': 2022, 'check': f'{a}_vs_pilot_level_timing', 'value': float(np.max(np.abs(e22[a] - plt_.loc[e22.index, b])))})
    CK.append({'ba': 'ALL', 'year': 0, 'check': 'E2_level_sum_identity_maxabs', 'value': float(e2l.sum_check.abs().max())})
    CK.append({'ba': 'ALL', 'year': 0, 'check': 'E2_timing_sum_identity_maxabs', 'value': float(e2t.sum_check.abs().max())})
    # ---------------- stability (G1)
    ST = []
    for sub, bas in (('all10', BAS), ('excl_BPAT_LDWP', [b for b in BAS if b not in XB])):
        for ax in ('L', 'T'):
            for y1, y2 in zip(YEARS[:-1], YEARS[1:]):
                a = e1[(e1.year == y1) & e1.ba.isin(bas)].set_index('ba')[ax]; b = e1[(e1.year == y2) & e1.ba.isin(bas)].set_index('ba')[ax].reindex(a.index)
                ST.append({'subset': sub, 'kind': f'adjacent_{ax}', 'years': f'{y1}-{y2}', 'spearman': spearmanr(a, b).statistic, 'n': len(a)})
        for y in YEARS:
            d = e1[(e1.year == y) & e1.ba.isin(bas)]
            ST.append({'subset': sub, 'kind': 'cross_L_T', 'years': str(y), 'spearman': spearmanr(d.L, d['T']).statistic, 'n': len(d)})
    stab = pd.DataFrame(ST)
    # ---------------- gates
    G = []
    for sub in ('all10', 'excl_BPAT_LDWP'):
        s = stab[stab.subset == sub]
        okL = int((s[s.kind == 'adjacent_L'].spearman >= 0.7).sum()); okT = int((s[s.kind == 'adjacent_T'].spearman >= 0.7).sum())
        okX = int((s[s.kind == 'cross_L_T'].spearman.abs() < 0.5).sum())
        G.append({'gate': 'G1', 'subset': sub, 'value': f'adjL>=0.7: {okL}/3; adjT>=0.7: {okT}/3; |rho(L,T)|<0.5: {okX}/4',
                  'pass': bool(okL >= 2 and okT >= 2 and okX >= 3)})
    main_ = e3[(e3.load == 'bdg2') & (e3['shift'] == 0.10) & (e3.threshold == 0.10)]
    def g2_count(df, bas):
        res = {}
        for ba in bas:
            yrs = 0
            for y in YEARS:
                d = df[(df.ba == ba) & (df.year == y)]
                yrs += int((d.CS_med >= 0.25).sum() >= 2)
            res[ba] = yrs
        return res
    for nm, df in (('main bdg2/10%/thr10', main_), ('flat/10%/thr10', e3[(e3.load == 'flat') & (e3['shift'] == 0.10) & (e3.threshold == 0.10)]),
                   ('bdg2/20%/thr10', e3[(e3.load == 'bdg2') & (e3['shift'] == 0.20) & (e3.threshold == 0.10)]),
                   ('bdg2/10%/thr25', e3[(e3.load == 'bdg2') & (e3['shift'] == 0.10) & (e3.threshold == 0.25)])):
        yrs = g2_count(df, BAS); passed = [b for b, v in yrs.items() if v >= 3]
        G.append({'gate': 'G2', 'subset': nm, 'value': f'{len(passed)} BA: {",".join(passed)} | years-ok per BA: ' + ';'.join(f'{b}:{v}' for b, v in yrs.items()),
                  'pass': len(passed)})
        q7 = all(sum(int((df[(df.ba == b) & (df.year == y)].CS_med < 0.25).sum() >= 2) for y in YEARS) >= 3 for b in ('PJM', 'MISO', 'ERCO', 'ISNE'))
        G.append({'gate': 'Q7_review_rule', 'subset': nm, 'value': 'all four of PJM,MISO,ERCO,ISNE low CS' if q7 else 'not triggered', 'pass': not q7})
    esm = e2l.groupby('ba').ES.median()
    for sub, bas in (('all10', BAS), ('excl_BPAT_LDWP', [b for b in BAS if b not in XB])):
        n = int((esm[bas] >= 0.8).sum())
        G.append({'gate': 'G3', 'subset': sub, 'value': f'{n}/{len(bas)} BA with median ES>=0.80 | ' + ';'.join(f'{b}:{esm[b]:.3f}' for b in bas),
                  'pass': bool(n >= (7 if sub == 'all10' else 6))})
    G.append({'gate': 'G4', 'subset': 'all10', 'value': 'chua do (S7 not downloaded: EIA BA files contain 2023+; see P1/download_log.csv)', 'pass': 'n/a'})
    gates = pd.DataFrame(G)
    # ---------------- M1 cells
    M = []
    for (ba, y), d in main_.groupby(['ba', 'year']):
        Lv = float(e1[(e1.ba == ba) & (e1.year == y)].L.iloc[0]); nb = int((d.CS_med >= 0.25).sum())
        hiL, hiT = Lv >= 0.05, nb >= 2
        cell = {(False, False): 'one source suffices', (True, False): 'report range for Scope 2 total',
                (False, True): 'report range for load-shift claims', (True, True): 'both'}[(hiL, hiT)]
        M.append({'ba': ba, 'year': y, 'L': Lv, 'n_blocks_CS_ge25': nb, 'level_high': hiL, 'timing_high': hiT, 'cell': cell})
    m1 = pd.DataFrame(M)
    stable = m1.groupby('ba').cell.nunique().eq(1)
    m1['cell_stable_4y'] = m1.ba.map(stable)
    # ---------------- write
    wcsv(e1, 'e1_level_timing', tag); wcsv(stab, 'e1_stability', tag); wcsv(mh, 'e1_monthhour_profiles', tag)
    wcsv(e2l, 'e2_decomp_level', tag); wcsv(e2t, 'e2_decomp_timing', tag); wcsv(pl, 'e2_plants', tag)
    wcsv(pjm, 'e2_pjm_fuel', tag); wcsv(pjmh, 'e2_pjm_hour', tag)
    wcsv(e3, 'e3_claim_spread', tag); wcsv(e3a, 'e3_archetypes', tag); wcsv(e3s, 'e3_secondary', tag)
    wcsv(m1, 'm1_reporting_rule', tag); wcsv(ms4, 'm1_s4_baseline', tag)
    wcsv(gates, 'gates_p1', tag); wcsv(pd.DataFrame(CK), 'p1_checks', tag)
    if not tag: figures(e1, mh, e2l, e2t, e3)
    print(gates.to_string()); print(pd.DataFrame(CK).groupby('check').value.apply(lambda v: np.max(np.abs(v))).to_string())


def figures(e1, mh, e2l, e2t, e3):
    FIG.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    for ba, d in e1.groupby('ba'):
        d = d.sort_values('year'); ln = ax.plot(d.L * 100, d['T'], '-', lw=1)[0]
        ax.scatter(d.L * 100, d['T'], s=[10 + 8 * (y - 2019) for y in d.year], color=ln.get_color())
        ax.annotate(ba, (d.L.iloc[-1] * 100, d['T'].iloc[-1]), fontsize=8)
    ax.set_xscale('log'); ax.set_xlabel('level gap L (%, log; flat load = annual Scope 2 gap)'); ax.set_ylabel('timing gap T (RMS, month x hour, normalised)')
    ax.set_title('E1 level vs timing, 10 BAs x 2019-2022 (marker grows with year) - EXPLORATORY', fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / 'e1_level_timing_map.png', dpi=150); plt.close(fig)
    fig, axs = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for ax, ba in zip(axs, ('PJM', 'ISNE', 'CISO')):
        d = mh[mh.ba == ba].groupby(['month', 'hour'])[['S2', 'S3r']].mean(); z = (d.S2 - d.S3r).unstack().to_numpy() * 100
        v = np.abs(z).max(); im = ax.imshow(z, aspect='auto', cmap='RdBu_r', vmin=-v, vmax=v, origin='lower', extent=[-0.5, 23.5, 0.5, 12.5])
        ax.set_title(f'{ba}: S2/mean - S3r/mean (%), mean 2019-22', fontsize=8); ax.set_xlabel('local hour'); fig.colorbar(im, ax=ax)
    axs[0].set_ylabel('month'); fig.suptitle('EXPLORATORY', fontsize=8); fig.tight_layout(); fig.savefig(FIG / 'e1_heatmap_month_hour.png', dpi=150); plt.close(fig)
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5))
    md = e2l.groupby('ba')[['a_basis', 'b_fuel_factor', 'c_gen_data', 'r_residual']].median().reindex(BAS) * 100
    md.plot.bar(ax=axs[0], stacked=False); axs[0].set_ylabel('% of core mean (median of 4 years)'); axs[0].set_title('E2 level parts (S3r -> S1)', fontsize=9)
    mt = e2t.groupby('ba')[['contrib_a', 'contrib_b', 'contrib_c', 'contrib_r']].median().reindex(BAS)
    mt.plot.bar(ax=axs[1]); axs[1].set_title('E2 timing contributions (projection on S1 - S3r)', fontsize=9)
    fig.suptitle('EXPLORATORY', fontsize=8); fig.tight_layout(); fig.savefig(FIG / 'e2_decomposition.png', dpi=150); plt.close(fig)
    m = e3[(e3.load == 'bdg2') & (e3['shift'] == 0.10) & (e3.threshold == 0.10)]
    fig, ax = plt.subplots(figsize=(10, 4.5)); w = 0.25
    for k, bh in enumerate(BLOCKS):
        d = m[m.block_h == bh].groupby('ba').CS_med; med = d.median().reindex(BAS); lo = d.min().reindex(BAS); hi = d.max().reindex(BAS)
        xx = np.arange(len(BAS)) + (k - 1) * w
        ax.bar(xx, med * 100, w, label=f'{bh} h'); ax.errorbar(xx, med * 100, yerr=[(med - lo) * 100, (hi - med) * 100], fmt='none', ecolor='k', lw=0.8)
    ax.axhline(25, color='grey', ls='--', lw=0.8); ax.set_xticks(range(len(BAS))); ax.set_xticklabels(BAS); ax.set_yscale('log')
    ax.set_ylabel('claim spread CS (%, log)\nbar = median of 4 years, whisker = range'); ax.legend(title='block')
    ax.set_title('E3 claim spread by BA and block size (BDG2, shift 10 %, materiality 10 %) - EXPLORATORY', fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / 'e3_claim_spread.png', dpi=150); plt.close(fig)
    d = m[m.block_h == 4]
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    for ba, g in d.groupby('ba'):
        ax.scatter(g.disagree_best_med_kg, g.benefit_best_med_kg, s=18, label=ba)
    lim = [1e-2, max(d.benefit_best_med_kg.max(), d.disagree_best_med_kg.max()) * 1.5]
    ax.plot(lim, lim, 'k--', lw=0.7); ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_xlabel('disagreement at consensus-best option (max-min dE, kg/MWh-yr)'); ax.set_ylabel('benefit (mean dE, kg/MWh-yr)')
    ax.legend(fontsize=7, ncol=2); ax.set_title('E3 benefit vs disagreement, 4 h blocks, one point per BA-year - EXPLORATORY', fontsize=8)
    fig.tight_layout(); fig.savefig(FIG / 'e3_benefit_vs_disagreement.png', dpi=150); plt.close(fig)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '')
