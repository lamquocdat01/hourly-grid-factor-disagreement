# hourly-grid-factor-disagreement

Code and derived data for the manuscript *How disagreement among public hourly grid emission factors reaches Scope 2 totals and load-shifting claims* by Dat Lam Quoc (submitted).

The study compares public hourly average grid emission factors for US balancing authorities (BAs): OGE consumption-based (S1), OGE generation-based (S2) and EIA-930 generation mixes with eGRID fuel rates (S3r), with variants. It measures how far they disagree on location-based Scope 2 totals and on the savings claimed for shifting load in time.

**Repository URL:** https://github.com/lamquocdat01/hourly-grid-factor-disagreement

## Timeline and the analysis plans
- This repository was **made public after the analysis was complete**.
- The plans were **hashed locally** (SHA-256, with the time of hashing) before the analyses they govern; they were **not deposited** with a third-party registry. Hash files sit next to each plan:

| Plan | Role | Hashed (ICT, UTC+7) |
|---|---|---|
| `P1/DESIGN_P1_O15.md` | discovery design (exploratory) | 2026-12-04 10:48:33 |
| `P1b/DESIGN_P1b_O15.md` | discovery design, part 2 (exploratory) | 2026-12-04 14:45:47 |
| `P2/PREREG_P2_O15.md` | confirmatory plan (hypotheses H1-H3) | 2026-12-04 15:18:27 |
| `P3b/TITLE_RULE.md` | rule for choosing the title from the results | see `P3b/TITLE_RULE.sha256` |

`P2/access_log.csv` and `P2/download_log.csv` record that the confirmation data were downloaded after the P2 plan was hashed. `P3d/TITLE_DEVIATION.md` explains why the final title departs from the title rule. The plan documents are written in Vietnamese, the author's working language; the hashes printed in the manuscript refer to these files.

To check a hash: `sha256sum P2/PREREG_P2_O15.md` (or `certutil -hashfile P2\PREREG_P2_O15.md SHA256` on Windows) and compare with the first line of `P2/PREREG_P2_O15.sha256`. `MANIFEST.md` lists the SHA-256 of every file in the repository.

## Layout
| Folder | Content | Evidence label |
|---|---|---|
| `code/` | all analysis code (Python) | - |
| `s0/` | scoping run, 10 BAs, 2022; list of the 50 BDG2 meter IDs (`profiles_selected.csv`) | exploratory |
| `P1/`, `P1b/` | discovery set: 10 BAs x 2019-2022 | exploratory |
| `P2/` | confirmation sets: (a) the 10 BAs in 2023, (b) unseen BAs 2019-2023; H1-H3 | confirmatory (+ descriptive secondary tables) |
| `P3/`, `P3b/`, `P3c/`, `P3d/` | analyses added after the confirmation run or after review; numbers of the manuscript (`numbers.json`, `NUMBER_TRACE_O15.csv`) | descriptive / post hoc |

Many CSVs start with a comment line (`#`) giving the evidence label; the folder table above applies to the rest. Read with `pandas.read_csv(path, comment='#')`.

## Environment
Python 3.11.9 with the packages in `requirements.txt`:
```
python -m venv .venv
.venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
```
`code/common.py` takes three paths from environment variables, with defaults inside the repository:

| Variable | Default | Meaning |
|---|---|---|
| `O15_ROOT` | the repository root | where the phase folders are |
| `O15_DATA` | `_data/O15/` | raw data (not in the repository) |
| `O15_BDG2` | `_data/bdg2_electricity_wide.parquet` | BDG2 electricity meters, wide format |

Run the scripts from `code/` (`cd code; python <script>.py`).

## Reproduce the manuscript numbers without raw data
Every number in the manuscript and its Supporting Information comes from `P3d/numbers.json`, which is built from the derived tables in this repository only:
```
mkdir P3/paper P3b/paper P3c/paper P3d/paper     # output folders for numbers.tex (the manuscript is not in this repository)
cd code
python p3d_numbers.py
```
This rewrites `P3d/numbers.json` and `P3d/NUMBER_TRACE_O15.csv`; their SHA-256 should equal those in `MANIFEST.md`. `NUMBER_TRACE_O15.csv` gives, for every number, the source file, column and filter.

## Raw data (download from the original sources)
Raw data are not redistributed here. Put them in `_data/O15/` (or point `O15_DATA` elsewhere). Exact URLs, dates and HTTP results of every download are in `s0/download_log.csv`, `P1/download_log.csv`, `P2/download_log.csv` and `P2/access_log.csv`.

| Data | Files | Source |
|---|---|---|
| Open Grid Emissions (OGE) v0.8.0 | `results_2019.zip` ... `results_2023.zip` | https://zenodo.org/records/22052851 |
| EIA-930 hourly balance | `EIA930_BALANCE_{year}_Jan_Jun.csv`, `..._Jul_Dec.csv`, 2019-2023 | https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/ |
| EIA-930 reference tables | `EIA930_Reference_Tables.xlsx` | https://www.eia.gov/electricity/930-content/EIA930_Reference_Tables.xlsx |
| EPA eGRID | `egrid2019_data.xlsx`, `egrid2020_data_v2.xlsx`, `egrid2021_data.xlsx`, `egrid2022_data.xlsx`, `egrid2023_data_rev2.xlsx` | https://www.epa.gov/egrid (file URLs in the download logs) |
| EIA hourly CO2 (S7) | one file per BA, fetched by `code/p2_s7.py` | https://www.eia.gov/electricity/gridmonitor/knownissues/xls/{BA}.xlsx |
| Building Data Genome Project 2 (BDG2) | `data/meters/cleaned/electricity_cleaned.csv` | https://github.com/buds-lab/building-data-genome-project-2 |

BDG2: convert the electricity file to a parquet file with a `timestamp` index (hourly, 2016-2017) and one float column per meter, then save it as `O15_BDG2`. `code/b3_profiles.py` selects the 50 meters listed in `s0/profiles_selected.csv`.

## Full run order (needs the raw data)
| Phase | Scripts, in order |
|---|---|
| s0 | `b2_eia_egrid.py`, `b2_oge.py`, `b3_profiles.py`, `b3_compute.py`, `b3_figures.py`, `p0_pilot.py` |
| P1 | `p1_download.py`, `p1_build.py`, `p1_analysis.py`, `p1_extra.py` |
| P1b | `p1b_analysis.py` |
| P2 | `p2_download.py`, `p2_build.py`, `p2_s7.py`, `p2_analysis.py`, `p2_secondary.py`, `p2_s7_compare.py` |
| P3 | `p3_abs_disagreement.py`, `p3_numbers.py`, `p3_figs.py` |
| P3b | `p3b_tz_check.py`, `p3b_ba_list.py`, `p3b_posthoc.py`, `p3b_numbers.py`, `p3b_figs.py` |
| P3c | `p3c_relaxed.py`, `p3c_civiltime.py`, `p3c_numbers.py`, `p3c_tables.py` |
| P3d | `p3d_posthoc.py filters`, `p3d_posthoc.py lgee`, `p3d_posthoc.py summ`, `p3d_numbers.py`, `p3d_tables.py` |

The docstring at the top of each script states its inputs, outputs and arguments. Scripts named `*_checks.py`, `*_check_*.py` and `*verify_refs.py` check the manuscript text and references and need the manuscript source, which is not included. The download scripts (`p1_download.py`, `p2_download.py`) read `robots.txt` first and use no browser headers, cookies or proxy. The random seed is 20261203 (`code/common.py`).

## Licence and credit
Code: MIT (`LICENSE`). Derived tables and plan documents: CC BY 4.0, with credit to OGE (CC BY 4.0), EIA (public domain), EPA eGRID and BDG2 (CC BY-SA 4.0); see `LICENSE-DATA.md`.

## Citation
Lam Quoc, D. How disagreement among public hourly grid emission factors reaches Scope 2 totals and load-shifting claims. Manuscript submitted, 2026.
