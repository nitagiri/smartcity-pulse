import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Import cleaned EPA monitoring data into MongoDB."
)

parser.add_argument("--year", type=int, required=True)
args = parser.parse_args()

csv_file = Path(
    f"data/epa/cleaned_epa_{args.year}.csv"
)

if not csv_file.exists():
    raise SystemExit(f"Missing dataset: {csv_file}")

container_id = subprocess.check_output(
    ["docker", "compose", "ps", "-q", "mongodb"],
    text=True
).strip()

if not container_id:
    raise SystemExit("MongoDB is not running.")

check_script = f'''
const target = db.getSiblingDB("smartcity_pulse");
print(target.epa_air_quality.countDocuments({{
    year: {{ $in: [{args.year}, "{args.year}"] }}
}}));
'''

count = subprocess.check_output(
    [
        "docker", "compose", "exec", "-T",
        "mongodb", "sh", "-c",
        'mongosh --quiet '
        '-u "$MONGO_INITDB_ROOT_USERNAME" '
        '-p "$MONGO_INITDB_ROOT_PASSWORD" '
        '--authenticationDatabase admin '
        '--eval "$1"',
        "sh", check_script
    ],
    text=True
).strip()

if int(count) > 0:
    print(f"Year {args.year} already contains {count} records.")
    print("Import skipped to prevent duplicate records.")
    raise SystemExit(0)

subprocess.run(
    [
        "docker", "cp", str(csv_file),
        f"{container_id}:/tmp/epa_import.csv"
    ],
    check=True
)

try:
    subprocess.run(
        [
            "docker", "compose", "exec", "-T",
            "mongodb", "sh", "-c",
            'mongoimport '
            '--username "$MONGO_INITDB_ROOT_USERNAME" '
            '--password "$MONGO_INITDB_ROOT_PASSWORD" '
            '--authenticationDatabase admin '
            '--db smartcity_pulse '
            '--collection epa_air_quality '
            '--type csv --headerline --stopOnError '
            '--file /tmp/epa_import.csv'
        ],
        check=True
    )
finally:
    subprocess.run(
        [
            "docker", "compose", "exec", "-T",
            "mongodb", "rm", "-f", "/tmp/epa_import.csv"
        ],
        check=True
    )

print(f"EPA {args.year} import completed.")
