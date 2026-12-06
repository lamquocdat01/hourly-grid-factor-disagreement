# Licence of the derived tables

- **Code** (`code/`): MIT licence, see `LICENSE`.
- **Derived tables** (all CSV and JSON files in `s0/`, `P1/` ... `P3d/`) and the plan documents: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/.

The derived tables are aggregates computed from the following public data. Please credit them when you reuse the tables.

| Data | Licence or terms | Credit |
|---|---|---|
| Open Grid Emissions (OGE) v0.8.0, Zenodo record 22052851 | CC BY 4.0 | Singularity Energy, Open Grid Emissions dataset, https://zenodo.org/records/22052851 |
| EIA-930 hourly balance data; EIA Hourly Electric Grid Monitor CO2 files | U.S. government work, public domain | Source: U.S. Energy Information Administration (Form EIA-930; Hourly Electric Grid Monitor) |
| EPA eGRID2019-eGRID2023 (eGRID2023 rev2) | EPA general copyright statement: may be freely distributed and used for non-commercial, scientific and educational purposes | Source: U.S. Environmental Protection Agency, eGRID |
| Building Data Genome Project 2 (BDG2) | CC BY-SA 4.0 | Miller et al. 2020, Scientific Data, https://doi.org/10.1038/s41597-020-00712-x |

No BDG2 load profile is included. `s0/profiles_selected.csv` lists only the IDs of the 50 BDG2 meters used; the profiles are rebuilt from BDG2 by `code/b3_profiles.py`.
