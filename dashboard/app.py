
import os

import pandas as pd
import plotly.express as px
import streamlit as st
from pymongo import MongoClient

st.set_page_config(
    page_title="SmartCity Pulse",
    page_icon="🌍",
    layout="wide",
)

DB_NAME = os.getenv("MONGO_DATABASE", "smartcity_pulse")
COLLECTION = os.getenv("MONGO_COLLECTION", "epa_air_quality")


@st.cache_resource
def get_database():
    return MongoClient(
        host=os.getenv("MONGO_HOST", "mongodb"),
        port=27017,
        username=os.environ["MONGO_ROOT_USERNAME"],
        password=os.environ["MONGO_ROOT_PASSWORD"],
        authSource="admin",
        serverSelectionTimeoutMS=10000,
    )


@st.cache_data(ttl=60)
def load_data():
    collection = get_database()[DB_NAME][COLLECTION]
    records = list(collection.find({}, {"_id": 0}))
    return pd.DataFrame(records)


st.title("🌍 SmartCity Pulse")
st.caption("Interactive US Air Quality Monitoring & Analytics | EPA 2026")

try:
    df = load_data()
except Exception as error:
    st.error(f"Database connection failed: {error}")
    st.stop()

if df.empty:
    st.warning("No air-quality records found.")
    st.stop()

# MongoDB CSV imports may store numeric fields as strings.
numeric_columns = [
    "latitude",
    "longitude",
    "arithmetic_mean",
    "observation_count",
    "1st_max_value",
]

for column in numeric_columns:
    if column in df.columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

with st.sidebar:
    st.header("Explore Air Quality")

    if st.button("Refresh Data"):
        load_data.clear()
        st.rerun()

    states = sorted(df["state_name"].dropna().unique().tolist())
    selected_states = st.multiselect(
        "States",
        states,
        default=[],
        placeholder="All states",
    )

    available = df
    if selected_states:
        available = available[
            available["state_name"].isin(selected_states)
        ]

    pollutants = sorted(
        available["parameter_name"].dropna().unique().tolist()
    )

    selected_pollutant = st.selectbox(
        "Pollutant / Measurement",
        pollutants,
        index=pollutants.index("PM2.5 - Local Conditions")
        if "PM2.5 - Local Conditions" in pollutants else 0,
    )

    cities = sorted(
        available.loc[
            available["parameter_name"] == selected_pollutant,
            "city_name",
        ].dropna().unique().tolist()
    )

    selected_cities = st.multiselect(
        "Cities",
        cities,
        default=[],
        placeholder="All cities",
    )

filtered = available[
    available["parameter_name"] == selected_pollutant
].copy()

if selected_cities:
    filtered = filtered[
        filtered["city_name"].isin(selected_cities)
    ]

if filtered.empty:
    st.warning("No records match your filters.")
    st.stop()

units = filtered["units_of_measure"].dropna().unique().tolist()
unit_label = units[0] if len(units) == 1 else "mixed units"

st.subheader("Air Quality Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Matching Records", f"{len(filtered):,}")
c2.metric(
    "Monitoring Sites",
    f"{filtered[['state_code', 'county_code', 'site_num']].drop_duplicates().shape[0]:,}",
)
c3.metric(
    "Average of Monitor Means",
    f"{filtered['arithmetic_mean'].mean():.2f}",
)
c4.metric(
    "States / Territories",
    filtered["state_name"].nunique(),
)

st.caption(
    f"Selected measurement: {selected_pollutant} | "
    f"Units: {unit_label}. Monitor means are not "
    "population-weighted or AQI values."
)

st.divider()

st.subheader("Monitoring Station Map")

map_data = filtered.dropna(
    subset=["latitude", "longitude", "arithmetic_mean"]
).copy()

if not map_data.empty:
    map_data["site_label"] = (
        map_data["local_site_name"].fillna("Monitoring station")
    )

    fig = px.scatter_mapbox(
        map_data,
        lat="latitude",
        lon="longitude",
        color="arithmetic_mean",
        hover_name="site_label",
        hover_data=[
            "state_name",
            "city_name",
            "arithmetic_mean",
            "units_of_measure",
        ],
        zoom=3,
        height=520,
        mapbox_style="open-street-map",
        color_continuous_scale="Viridis",
    )

    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    st.plotly_chart(fig, use_container_width=True)

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("Average by State")

    state_stats = (
        filtered.groupby("state_name", as_index=False)
        ["arithmetic_mean"].mean()
        .sort_values("arithmetic_mean", ascending=False)
        .head(15)
    )

    fig = px.bar(
        state_stats,
        x="arithmetic_mean",
        y="state_name",
        orientation="h",
        labels={
            "arithmetic_mean": f"Mean ({unit_label})",
            "state_name": "State",
        },
    )

    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Measurement Distribution")

    fig = px.histogram(
        filtered.dropna(subset=["arithmetic_mean"]),
        x="arithmetic_mean",
        nbins=40,
        labels={
            "arithmetic_mean": f"Monitor mean ({unit_label})"
        },
    )

    st.plotly_chart(fig, use_container_width=True)

st.divider()

st.subheader("Explore Monitoring Records")

display_columns = [
    "state_name",
    "county_name",
    "city_name",
    "local_site_name",
    "parameter_name",
    "sample_duration",
    "arithmetic_mean",
    "units_of_measure",
    "observation_count",
    "1st_max_value",
]

display_columns = [
    col for col in display_columns if col in filtered.columns
]

st.dataframe(
    filtered[display_columns],
    use_container_width=True,
    hide_index=True,
)

st.download_button(
    "Download Filtered CSV",
    data=filtered.to_csv(index=False).encode("utf-8"),
    file_name="smartcity_pulse_air_quality.csv",
    mime="text/csv",
)

st.caption(
    "Source: US EPA AirData annual monitoring summaries. "
    "This dashboard shows historical summary data, not "
    "live sensor measurements."
)

