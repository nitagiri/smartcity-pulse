
import os
import subprocess
from pathlib import Path

import pandas as pd

CSV_FILE = Path("data/epa/cleaned_epa_2026.csv")
DATABASE = "smartcity_pulse"
COLLECTION = "epa_air_quality"

if not CSV_FILE.exists():
    raise SystemExit(f"Missing dataset: {CSV_FILE}")

df = pd.read_csv(CSV_FILE, low_memory=False)

# Convert missing values into MongoDB-compatible nulls.
df = df.astype(object).where(pd.notna(df), None)

records = df.to_dict(orient="records")

# Use the MongoDB container directly, avoiding exposed ports.
container_id = subprocess.check_output(
    ["docker", "compose", "ps", "-q", "mongodb"],
    text=True
).strip()

if not container_id:
    raise SystemExit("SmartCity Pulse MongoDB is not running.")

# Copy the CSV into the MongoDB container.
subprocess.run(
    ["docker", "cp", str(CSV_FILE), f"{container_id}:/tmp/epa.csv"],
    check=True
)

# Import the CSV using mongoimport.
# The MongoDB image may not include mongoimport, so we check first.
result = subprocess.run(
    ["docker", "exec", container_id, "sh", "-c", "command -v mongoimport"],
    capture_output=True,
    text=True
)

if result.returncode != 0:
    raise SystemExit(
        "mongoimport is not installed in the MongoDB container. "
        "We'll use a Python-based import instead."
    )

print(f"Prepared {len(records):,} records.")
print("MongoDB container:", container_id)
