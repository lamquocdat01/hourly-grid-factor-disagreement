"""O15 S0 shared constants."""
from pathlib import Path

import os
# Paths: the repository root, and raw data outside it (see README, 'Raw data').
ROOT = Path(os.environ.get('O15_ROOT', Path(__file__).resolve().parents[1]))
S0 = ROOT / 's0'
DATA = Path(os.environ.get('O15_DATA', ROOT / '_data' / 'O15'))
BDG2 = Path(os.environ.get('O15_BDG2', ROOT / '_data' / 'bdg2_electricity_wide.parquet'))
SEED = 20261203
LB2KG = 0.45359237

BAS = ['CISO', 'ERCO', 'PJM', 'MISO', 'NYIS', 'ISNE', 'SWPP', 'BPAT', 'LDWP', 'PACE']
RESERVE = ['SOCO', 'DUK', 'TVA', 'AZPS']
TZ = {'CISO': 'America/Los_Angeles', 'LDWP': 'America/Los_Angeles', 'BPAT': 'America/Los_Angeles',
      'PACE': 'America/Denver', 'ERCO': 'America/Chicago', 'MISO': 'America/Chicago', 'SWPP': 'America/Chicago',
      'PJM': 'America/New_York', 'NYIS': 'America/New_York', 'ISNE': 'America/New_York',
      'SOCO': 'America/Chicago', 'DUK': 'America/New_York', 'TVA': 'America/Chicago', 'AZPS': 'America/Phoenix'}

CORE = ['S1', 'S2', 'S3r']          # D1 core set (S5 not available in S0)
HOURLY = ['S1', 'S2', 'S3r', 'S3n', 'S3o']
