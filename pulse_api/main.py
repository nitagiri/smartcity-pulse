
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Query, HTTPException
from pymongo import MongoClient
from pymongo.errors import PyMongoError


@asynccontextmanager
async def lifespan(app: FastAPI):
    client = MongoClient(
        host=os.getenv("MONGO_HOST", "mongodb"),
        port=27017,
        username=os.environ["PULSE_DB_USERNAME"],
        password=os.environ["PULSE_DB_PASSWORD"],
        authSource="smartcity_pulse",
        serverSelectionTimeoutMS=5000,
    )

    client.admin.command("ping")

    app.state.client = client
    app.state.collection = client[
        "smartcity_pulse"
    ]["epa_air_quality"]

    yield

    client.close()


app = FastAPI(
    title="SmartCity Pulse API",
    description="REST API for EPA environmental monitoring data.",
    version="1.0.0",
    lifespan=lifespan,
)


def get_collection():
    return app.state.collection


@app.get("/")
def home():
    return {
        "application": "SmartCity Pulse",
        "version": "1.0.0",
        "documentation": "/docs",
        "source": "US EPA AirData",
    }


@app.get("/health")
def health():
    try:
        app.state.client.admin.command("ping")
        return {
            "status": "healthy",
            "database": "connected",
        }
    except PyMongoError:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )


@app.get("/api/summary")
def summary():
    collection = get_collection()

    records_by_year = list(collection.aggregate([
        {
            "$group": {
                "_id": "$year",
                "records": {"$sum": 1},
            }
        },
        {"$sort": {"_id": 1}},
    ]))

    return {
        "total_records": collection.count_documents({}),
        "reporting_years": [
            {
                "year": item["_id"],
                "records": item["records"],
            }
            for item in records_by_year
        ],
        "source": "EPA annual monitoring summaries",
    }


@app.get("/api/years")
def years():
    return {
        "years": sorted(
            get_collection().distinct("year")
        )
    }


@app.get("/api/states")
def states(year: int | None = None):
    filters = {}

    if year is not None:
        filters["year"] = year

    return {
        "states": sorted(
            get_collection().distinct(
                "state_name", filters
            )
        )
    }


@app.get("/api/pollutants")
def pollutants(year: int | None = None):
    filters = {}

    if year is not None:
        filters["year"] = year

    return {
        "pollutants": sorted(
            get_collection().distinct(
                "parameter_name", filters
            )
        )
    }


@app.get("/api/readings")
def readings(
    year: int | None = None,
    state: str | None = None,
    city: str | None = None,
    pollutant: str | None = None,
    sample_duration: str | None = None,
    pollutant_standard: str | None = None,
    units: str | None = None,
    complete_only: bool = False,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    filters = {}

    parameters = {
        "year": year,
        "state_name": state,
        "city_name": city,
        "parameter_name": pollutant,
        "sample_duration": sample_duration,
        "pollutant_standard": pollutant_standard,
        "units_of_measure": units,
    }

    for key, value in parameters.items():
        if value is not None:
            filters[key] = value

    if complete_only:
        filters["completeness_indicator"] = "Y"

    collection = get_collection()

    total = collection.count_documents(filters)

    records = list(
        collection.find(filters, {"_id": 0})
        .sort("_id", 1)
        .skip(offset)
        .limit(limit)
    )

    return {
        "total_matching": total,
        "returned": len(records),
        "limit": limit,
        "offset": offset,
        "filters": filters,
        "records": records,
    }



def build_filters(
    year=None,
    states=None,
    cities=None,
    pollutant=None,
    sample_duration=None,
    pollutant_standard=None,
    units=None,
    complete_only=False,
):
    filters = {}

    if year is not None:
        filters["year"] = year

    if states:
        filters["state_name"] = {"$in": states}

    if cities:
        filters["city_name"] = {"$in": cities}

    if pollutant is not None:
        filters["parameter_name"] = pollutant

    for field, value in {
        "sample_duration": sample_duration,
        "pollutant_standard": pollutant_standard,
        "units_of_measure": units,
    }.items():
        if value == "Not specified":
            filters[field] = {"$in": ["", None]}
        elif value is not None:
            filters[field] = value

    if complete_only:
        filters["completeness_indicator"] = "Y"

    return filters


@app.get("/api/options/{field}")
def filter_options(
    field: str,
    year: int | None = None,
    states: list[str] | None = Query(default=None),
    cities: list[str] | None = Query(default=None),
    pollutant: str | None = None,
    sample_duration: str | None = None,
    pollutant_standard: str | None = None,
    units: str | None = None,
):
    allowed_fields = {
        "year",
        "state_name",
        "city_name",
        "parameter_name",
        "sample_duration",
        "pollutant_standard",
        "units_of_measure",
    }

    if field not in allowed_fields:
        raise HTTPException(
            status_code=400,
            detail="Invalid filter field",
        )

    filters = build_filters(
        year=year,
        states=states,
        cities=cities,
        pollutant=pollutant,
        sample_duration=sample_duration,
        pollutant_standard=pollutant_standard,
        units=units,
    )

    values = get_collection().distinct(field, filters)

    if field in {
        "sample_duration",
        "pollutant_standard",
        "units_of_measure",
    }:
        if get_collection().count_documents(
            {**filters, field: {"$in": ["", None]}},
            limit=1,
        ):
            values.append("Not specified")

        values = [
            "Not specified" if v in ("", None) else v
            for v in values
        ]
    else:
        values = [v for v in values if v not in ("", None)]

    return {
        "field": field,
        "options": sorted(set(values)),
    }


@app.get("/api/dashboard/readings")
def dashboard_readings(
    year: int | None = None,
    states: list[str] | None = Query(default=None),
    cities: list[str] | None = Query(default=None),
    pollutant: str | None = None,
    sample_duration: str | None = None,
    pollutant_standard: str | None = None,
    units: str | None = None,
    complete_only: bool = False,
    limit: int = Query(default=1000, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    filters = build_filters(
        year=year,
        states=states,
        cities=cities,
        pollutant=pollutant,
        sample_duration=sample_duration,
        pollutant_standard=pollutant_standard,
        units=units,
        complete_only=complete_only,
    )

    collection = get_collection()

    total = collection.count_documents(filters)

    records = list(
        collection.find(filters, {"_id": 0})
        .sort("_id", 1)
        .skip(offset)
        .limit(limit)
    )

    return {
        "total_matching": total,
        "returned": len(records),
        "limit": limit,
        "offset": offset,
        "records": records,
    }
