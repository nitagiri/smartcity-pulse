
from pathlib import Path
import pandas as pd

SOURCE = Path("data/epa/annual_conc_by_monitor_2026.csv")
OUTPUT = Path("data/epa/cleaned_epa_2026.csv")

df = pd.read_csv(SOURCE, low_memory=False)

# Standardize column names.
df.columns = (
    df.columns.str.strip()
    .str.lower()
    .str.replace(r"[^a-z0-9]+", "_", regex=True)
    .str.strip("_")
)

# Remove fully duplicated rows.
df = df.drop_duplicates()

# Convert numeric fields.
numeric_columns = [
    "latitude",
    "longitude",
    "arithmetic_mean",
    "first_max_value",
    "observation_count",
]

for column in numeric_columns:
    if column in df.columns:
        df[column] = pd.to_numeric(
            df[column], errors="coerce"
        )

# Keep valid monitoring locations.
df = df.dropna(subset=["latitude", "longitude"])

# Preserve annual summary records.
# Do not interpret them as individual sensor events.
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT, index=False)

print("Original records:", len(pd.read_csv(SOURCE)))
print("Cleaned records:", len(df))
print("Saved to:", OUTPUT)
print("Columns:", list(df.columns))
