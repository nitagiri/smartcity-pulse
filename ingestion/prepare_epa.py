import argparse
from pathlib import Path

import pandas as pd

parser = argparse.ArgumentParser(
    description="Prepare EPA annual monitoring data"
)
parser.add_argument("--year", type=int, required=True)
args = parser.parse_args()

year = args.year

data_dir = Path("data/epa")
input_file = data_dir / f"annual_conc_by_monitor_{year}.csv"
output_file = data_dir / f"cleaned_epa_{year}.csv"

if not input_file.exists():
    raise FileNotFoundError(input_file)

df = pd.read_csv(input_file, low_memory=False)

original_count = len(df)

# Standardize column names
df.columns = (
    df.columns.str.strip()
    .str.lower()
    .str.replace(r"[^a-z0-9]+", "_", regex=True)
    .str.strip("_")
)

# Remove duplicate records
df = df.drop_duplicates()

# Convert numeric fields
numeric_columns = [
    "year",
    "latitude",
    "longitude",
    "arithmetic_mean",
    "arithmetic_standard_dev",
    "observation_count",
    "observation_percent",
    "1st_max_value",
]

for column in numeric_columns:
    if column in df.columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

# Validate year and geographic coordinates
df = df[
    (df["year"] == year)
    & df["latitude"].between(-90, 90)
    & df["longitude"].between(-180, 180)
].copy()

df.to_csv(output_file, index=False)

print("=" * 45)
print("SmartCity Pulse - EPA Data Pipeline")
print("=" * 45)
print(f"Year: {year}")
print(f"Original records: {original_count:,}")
print(f"Cleaned records: {len(df):,}")
print(f"Removed records: {original_count - len(df):,}")
print(f"Columns: {len(df.columns)}")
print(f"Monitoring sites: {df[['state_code', 'county_code', 'site_num']].drop_duplicates().shape[0]:,}")
print(f"Measurements: {df['parameter_name'].nunique()}")
print(f"Output size: {output_file.stat().st_size / 1024**2:.2f} MB")
print(f"Saved to: {output_file}")
print("=" * 45)
