import subprocess
import json
from dotenv import dotenv_values

config = dotenv_values(".env")

username = config.get("PULSE_DB_USERNAME")
password = config.get("PULSE_DB_PASSWORD")

if not username or not password:
    raise SystemExit("Missing restricted database credentials.")

script = """
const target = db.getSiblingDB("smartcity_pulse");

const username = %s;
const password = %s;

if (!target.getUser(username)) {
    target.createUser({
        user: username,
        pwd: password,
        roles: [
            {role: "read", db: "smartcity_pulse"}
        ]
    });

    print("Read-only database user created.");
} else {
    print("Database user already exists.");
}

const collection = target.epa_air_quality;

collection.createIndex({state_name: 1});
collection.createIndex({parameter_name: 1});
collection.createIndex({city_name: 1});

collection.createIndex({
    year: 1,
    parameter_name: 1,
    state_name: 1,
    _id: 1
});

collection.createIndex({
    year: 1,
    state_name: 1,
    city_name: 1
});

print("Database indexes ready.");
print("Total records: " + collection.countDocuments({}));
""" % (json.dumps(username), json.dumps(password))

subprocess.run(
    [
        "docker", "compose", "exec", "-T",
        "mongodb", "sh", "-c",
        'mongosh --quiet '
        '-u "$MONGO_INITDB_ROOT_USERNAME" '
        '-p "$MONGO_INITDB_ROOT_PASSWORD" '
        '--authenticationDatabase admin '
        '--file /dev/stdin'
    ],
    input=script,
    text=True,
    check=True
)

print("Database initialization completed.")
