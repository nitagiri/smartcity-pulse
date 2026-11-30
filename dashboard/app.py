
import os

import pandas as pd
import plotly.express as px
import streamlit as st
import requests

st.set_page_config(
    page_title="SmartCity Pulse",
    page_icon="🌍",
    layout="wide",
)


API_URL = os.getenv(
    "PULSE_API_URL",
    "http://pulse-api:8001"
)


@st.cache_data(ttl=60)
def get_options(field, params):
    response = requests.get(
        f"{API_URL}/api/options/{field}",
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["options"]


@st.cache_data(ttl=60)
def load_data(params):
    records = []
    offset = 0
    limit = 1000

    with requests.Session() as session:
        while True:
            response = session.get(
                f"{API_URL}/api/dashboard/readings",
                params={
                    **params,
                    "limit": limit,
                    "offset": offset,
                },
                timeout=60,
            )

            response.raise_for_status()
            data = response.json()

            batch = data["records"]
            records.extend(batch)
            offset += len(batch)

            if offset >= data["total_matching"]:
                break

            if not batch:
                raise RuntimeError(
                    "Incomplete paginated API response."
                )

    df = pd.DataFrame(records)

    for column in [
        "latitude",
        "longitude",
        "arithmetic_mean",
        "observation_count",
        "1st_max_value",
        "year",
    ]:
        if column in df.columns:
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            )

    return df


def choose_option(label, field, params, default=None):
    options = get_options(field, params)

    if not options:
        st.warning(f"No available options for {label}.")
        st.stop()

    index = options.index(default) if default in options else 0

    return st.selectbox(label, options, index=index)


st.title("🌍 SmartCity Pulse")
st.caption(
    "Interactive US Air Quality Monitoring & Analytics | EPA AirData"
)
st.caption("Powered by FastAPI REST services and MongoDB")

try:
    with st.sidebar:
        st.header("Explore Air Quality")

        if st.button("Refresh Data"):
            load_data.clear()
            get_options.clear()
            st.rerun()

        years = sorted(
            get_options("year", {}),
            reverse=True,
        )

        if not years:
            st.warning("No reporting years available.")
            st.stop()

        selected_year = st.selectbox(
            "Reporting Year", years
        )

        params = {"year": selected_year}

        if selected_year == 2026:
            st.info("2026 reporting may be incomplete.")

        states = get_options("state_name", params)

        selected_states = st.multiselect(
            "States",
            states,
            default=[],
            placeholder="All states",
        )

        if selected_states:
            params["states"] = selected_states

        selected_pollutant = choose_option(
            "Pollutant / Measurement",
            "parameter_name",
            params,
            default="PM2.5 - Local Conditions",
        )

        params["pollutant"] = selected_pollutant

        cities = get_options("city_name", params)

        selected_cities = st.multiselect(
            "Cities",
            cities,
            default=[],
            placeholder="All cities",
        )

        if selected_cities:
            params["cities"] = selected_cities

        st.divider()
        st.header("Advanced Filters")

        for field, parameter, label in [
            (
                "sample_duration",
                "sample_duration",
                "Sample Duration",
            ),
            (
                "pollutant_standard",
                "pollutant_standard",
                "Pollutant Standard",
            ),
            (
                "units_of_measure",
                "units",
                "Measurement Units",
            ),
        ]:
            params[parameter] = choose_option(
                label, field, params
            )

        complete_only = st.checkbox(
            "Complete reporting records only",
            value=False,
        )

        params["complete_only"] = complete_only

        st.caption(
            "Filters are processed by the FastAPI backend."
        )

    with st.spinner("Retrieving filtered records..."):
        filtered = load_data(params).copy()

    if filtered.empty:
        st.warning("No records match your filters.")
        st.stop()

    for column in [
        "sample_duration",
        "pollutant_standard",
        "units_of_measure",
    ]:
        filtered[column] = (
            filtered[column]
            .fillna("")
            .replace("", "Not specified")
        )

    units = filtered["units_of_measure"].unique().tolist()
    unit_label = units[0] if len(units) == 1 else "mixed units"

except requests.RequestException as error:
    st.error(f"API connection failed: {error}")
    st.stop()

except Exception as error:
    st.error(f"Data retrieval failed: {error}")
    st.stop()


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

st.subheader("Data Quality")

quality1, quality2, quality3 = st.columns(3)

complete = (
    filtered["completeness_indicator"] == "Y"
).sum()

incomplete = (
    filtered["completeness_indicator"] == "N"
).sum()

quality1.metric(
    "Complete Records", f"{complete:,}"
)

quality2.metric(
    "Incomplete Records", f"{incomplete:,}"
)

quality3.metric(
    "Complete Record Percentage",
    f"{complete / len(filtered) * 100:.1f}%"
)

st.caption(
    "Completeness is based on EPA reporting indicators "
    "and does not independently establish data accuracy."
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

st.subheader("Historical Air Quality Comparison")


historical_params = {
    key: value
    for key, value in params.items()
    if key != "year"
}

try:
    with st.spinner("Retrieving historical comparison..."):
        historical = load_data(historical_params).copy()
except Exception as error:
    st.error(f"Historical data retrieval failed: {error}")
    st.stop()

if historical.empty:
    historical = pd.DataFrame(columns=[
        "year",
        "arithmetic_mean",
        "state_code",
        "county_code",
        "site_num",
    ])

historical["year"] = pd.to_numeric(
    historical["year"], errors="coerce"
)

historical["arithmetic_mean"] = pd.to_numeric(
    historical["arithmetic_mean"], errors="coerce"
)

historical = historical.dropna(
    subset=["year", "arithmetic_mean"]
)

site_columns = [
    "state_code", "county_code", "site_num"
]

site_means = (
    historical.groupby(site_columns + ["year"])
    ["arithmetic_mean"].mean()
    .unstack("year")
)

if 2025 in site_means.columns and 2026 in site_means.columns:
    matched = site_means[[2025, 2026]].dropna()
else:
    matched = pd.DataFrame()

if not matched.empty:
    mean_2025 = matched[2025].mean()
    mean_2026 = matched[2026].mean()

    h1, h2, h3 = st.columns(3)

    h1.metric("2025 Mean", f"{mean_2025:.2f}")
    h2.metric("2026 Mean", f"{mean_2026:.2f}")
    h3.metric("Matched Monitoring Sites", len(matched))

    comparison = pd.DataFrame({
        "Year": ["2025", "2026"],
        "Mean": [mean_2025, mean_2026]
    })

    fig = px.bar(
        comparison,
        x="Year",
        y="Mean",
        color="Year",
        text_auto=".2f",
        labels={"Mean": f"Mean ({unit_label})"},
        title="Matched-Site Annual Summary Comparison"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Comparison uses monitoring sites present in both "
        "years, with equal weighting per site. "
        "2026 reporting may be incomplete. Differences "
        "do not establish a full-year air-quality trend."
    )
else:
    st.info(
        "Not enough matching monitoring sites across "
        "both years for this selection."
    )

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

