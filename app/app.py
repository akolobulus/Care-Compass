"""Plain-English dashboard for simulated health-system training data."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.chat import answer_question
from backend.report import build_executive_report, describe_indicator


FACTS_PATH = ROOT / "facts.json"
PAGE_NAMES = [
    "Start here",
    "Nigeria at a glance",
    "Nigeria compared with other countries",
    "Who stayed stable",
    "Who struggled",
    "Nigeria then and now",
    "Nigeria's wider trends",
    "Workforce",
    "Supply chain and demand evidence",
    "Responsible resource use (SDG 12)",
    "Disease trends",
    "What Nigeria could move toward",
    "Ask the data",
    "Summary",
    "Glossary and method",
]
METRIC_TITLES = {
    "planned_wait_weeks": "Planned operation waiting time (weeks)",
    "emergency_within_four_hours_pct": "Emergency care completed within four hours (%)",
    "intensive_care_occupancy_pct": "Intensive care beds in use (%)",
    "emergency_readmissions_pct": "Emergency readmissions within thirty days (%)",
}
METRIC_SOURCES = {
    "planned_wait_weeks": "datasets/fact_health_performance.csv and datasets/date.csv",
    "emergency_within_four_hours_pct": "datasets/fact_health_performance.csv and datasets/date.csv",
    "intensive_care_occupancy_pct": "datasets/fact_health_performance.csv and datasets/date.csv",
    "emergency_readmissions_pct": "datasets/fact_health_performance.csv and datasets/date.csv",
}


st.set_page_config(page_title="Care-Compass | Global health planning", layout="wide")


def load_facts(path: str) -> dict:
    with open(path, encoding="utf-8") as facts_file:
        return json.load(facts_file)


if not FACTS_PATH.exists():
    st.error("Computed dashboard facts are missing. Run python scripts/compute_facts.py first.")
    st.stop()

facts = load_facts(str(FACTS_PATH))
nigeria = facts["nigeria"]
years = facts["period"]["years"]
st.sidebar.title("Care-Compass")
page = st.sidebar.radio("Choose a page", PAGE_NAMES)
st.sidebar.warning(facts["notice"])
st.title(page)
st.info(facts["notice"])


def chart_caption(description: str, source: str, data_notice: str | None = None) -> None:
    notice = data_notice or facts["notice"]
    st.caption(f"This chart shows {description}. Source: {source}. {notice}")


def frame(rows: list[dict], columns: dict[str, str]) -> pd.DataFrame:
    table = pd.DataFrame(rows)
    if table.empty:
        return table
    table = table.rename(columns=columns)
    return table


def line_chart(data: pd.DataFrame, title: str, source: str) -> None:
    st.subheader(title)
    chart_data = data.copy()
    chart_data["Year"] = chart_data["Year"].astype(str)
    st.line_chart(chart_data.set_index("Year"))
    chart_caption(title, source)


def yearly_pair(key: str, group: str) -> pd.DataFrame:
    series = facts["nigeria"]["yearly_measures"][key]
    country = pd.DataFrame(series["nigeria"]).rename(columns={"year": "Year", "value": "Nigeria"})
    other = pd.DataFrame(series[group]).rename(columns={"year": "Year", "value": "Comparison"})
    return country.merge(other, on="Year", validate="one_to_one")


def comparison_text(key: str) -> str:
    measure = nigeria["comparisons"][key]
    return (
        f"Nigeria: {measure['nigeria']:+.1f}; peer average: "
        f"{measure['peer_average']:+.1f}."
    )


if page == "Start here":
    st.write(
        "This global health-planning dashboard compares countries and offers a focused profile of Nigeria. "
        "It is for government health planners, hospital managers and readers who want a plain-English view "
        "of measured changes."
    )
    st.subheader("The problem")
    st.write(
        "Health planners need to protect care capacity, improve access and keep essential supplies "
        "available while using limited resources responsibly. The available evidence is split across "
        "datasets and time periods. It does not confirm whether supplies were on hand at care sites, "
        "whether stock expired or was wasted, or what environmental impact operations had."
    )
    st.subheader("Our solution")
    st.write(
        "Care-Compass brings the available evidence into one clear planning dashboard: country "
        "comparisons of capacity and recovery, a focused Nigeria profile, and a separate view of "
        "historical delivery timing and unverified demand records. An executive report, source-aware "
        "charts, glossary and facts-based question box help readers explore the findings. The dashboard "
        "keeps incompatible datasets separate and makes the evidence gaps clear."
    )
    st.write(
        "Every performance, workforce and spending figure is simulated. Country names and reference "
        "attributes are real; the figures are not real-world results and should not guide live decisions."
    )
    st.write(
        "Read each chart with its caption: it names the source files and repeats the simulated-data notice. "
        "A comparison shows measures moving together or apart; it does not explain why."
    )
    st.write(
        "A separate historical shipment file adds cross-country delivery timing, and a separate demand "
        "file is shown only as unverified scenario data. These files are not joined to the simulated "
        "health-system panel and do not measure stock-outs, waste or environmental impact."
    )
    st.write(f"The supplied files cover {facts['period']['first_year']} through {facts['period']['last_year']}.")
    st.write(
        "The dataset does not record policies. Here is what the measured numbers show. Policy records would "
        "need a separate, sourced check from official records such as WHO, OECD or the national health ministry."
    )

elif page == "Nigeria at a glance":
    st.metric(
        "Relative strain rank",
        f"{nigeria['strain_rank']} of {nigeria['strain_rank_total']}",
        help=nigeria["strain_rank_meaning"],
    )
    comparisons = nigeria["comparisons"]
    columns = st.columns(4)
    headlines = [
        ("Planned operation waiting time change (weeks)", comparisons["wait_change_2019_2024"]["nigeria"]),
        ("Emergency care within four hours change (points)", comparisons["ed_change_2019_2024"]["nigeria"]),
        ("Intensive care occupancy change in the acute phase (points)", comparisons["icu_acute_change"]["nigeria"]),
        ("Emergency readmission change within thirty days (points)", comparisons["readmission_change_2019_2024"]["nigeria"]),
    ]
    for column, (label, value) in zip(columns, headlines):
        column.metric(label, f"{value:+.1f}")
    st.caption(
        "Changes compare the measured values at the ends of the stated periods. "
        "They do not identify causes or policy decisions."
    )

elif page == "Nigeria compared with other countries":
    st.write(
        f"Nigeria's comparison group is other {nigeria['income_group'].lower()} countries in these files."
    )
    scores = pd.DataFrame(facts["country_scores"]).sort_values("strain_index")
    scores["Other countries"] = scores.apply(
        lambda row: row["strain_index"] if row["country"] != "Nigeria" else None, axis=1
    )
    scores["Nigeria"] = scores.apply(
        lambda row: row["strain_index"] if row["country"] == "Nigeria" else None, axis=1
    )
    st.subheader("Relative strain scores across countries")
    st.bar_chart(
        scores.set_index("country")[["Other countries", "Nigeria"]],
        horizontal=True,
        color=["#6b8e9b", "#d97706"],
    )
    chart_caption(
        "relative strain scores across the countries, with Nigeria highlighted",
        "datasets/fact_health_performance.csv, datasets/date.csv and datasets/country.csv",
    )

    comparison_labels = {
        "icu_acute_change": "Intensive care occupancy change in acute phase (points)",
        "ed_change_2019_2024": "Emergency care within four hours change (points)",
        "wait_change_2019_2024": "Planned operation waiting time change (weeks)",
        "readmission_change_2019_2024": "Emergency readmission change within thirty days (points)",
        "health_spending_growth_2019_2024_pct": "Health spending growth (percent)",
        "icu_surge_2020": "Intensive care occupancy change in the first pandemic year (points)",
    }
    rows = [
        {
            "Measure": label,
            "Nigeria": nigeria["comparisons"][key]["nigeria"],
            "Peer average": nigeria["comparisons"][key]["peer_average"],
        }
        for key, label in comparison_labels.items()
    ]
    st.subheader("Nigeria and the peer average")
    st.dataframe(pd.DataFrame(rows).round(2), hide_index=True)

elif page in ("Who stayed stable", "Who struggled"):
    stable_group = page == "Who stayed stable"
    group_key = "stable" if stable_group else "strained"
    names = facts["stable_countries"] if stable_group else facts["strained_countries"]
    st.write(
        ("These are the countries with the lowest relative strain scores." if stable_group else
         "These are the countries with the highest relative strain scores.")
    )
    st.write(", ".join(names))
    for key, title in METRIC_TITLES.items():
        rows = facts["nigeria"]["yearly_measures"][key]["by_country"]
        selected = pd.DataFrame([row for row in rows if row["country"] in names])
        selected = selected.pivot(index="year", columns="country", values="value").reset_index()
        selected = selected.rename(columns={"year": "Year"})
        line_chart(selected, title + " by year", METRIC_SOURCES[key])
    trait_labels = {
        "country": "Country",
        "elective_wait_weeks": "Planned operation waiting time (weeks)",
        "ed_4hr_pct": "Emergency care within four hours (%)",
        "icu_occupancy_pct": "Intensive care beds in use (%)",
        "readmission_30d_pct": "Emergency readmissions within thirty days (%)",
        "beds_per_1000": "Hospital beds per thousand people",
        "avg_length_of_stay_days": "Average hospital stay (days)",
        "health_spend_per_capita_usd": "Health spending per person (US dollars)",
    }
    st.subheader("Measured traits")
    st.dataframe(frame(facts["group_traits"][group_key], trait_labels).round(2), hide_index=True)

elif page == "Nigeria then and now":
    for key, title in METRIC_TITLES.items():
        pair = yearly_pair(key, "peer_average")
        line_chart(pair, title + " by year: Nigeria and peers", METRIC_SOURCES[key])
    col1, col2 = st.columns(2)
    for column, title, rows in (
        (col1, "What went right", nigeria["what_went_right"]),
        (col2, "What went wrong", nigeria["what_went_wrong"]),
    ):
        column.subheader(title)
        if rows:
            for item in rows:
                column.write(
                    f"{item['measure']}: Nigeria changed {item['nigeria_change']:+.1f}; "
                    f"the peer average changed {item['peer_average_change']:+.1f}."
                )
        else:
            column.write("No measured difference from peers for these comparisons.")
    st.caption("These are comparisons of measures, not explanations of causes or policy actions.")

elif page == "Nigeria's wider trends":
    indicators = nigeria["yearly_indicators"]
    indicator_key = st.selectbox(
        "Choose a measure",
        list(indicators),
        format_func=lambda key: indicators[key]["label"],
    )
    indicator = indicators[indicator_key]
    plotted = pd.DataFrame(indicator["nigeria"]).rename(
        columns={"year": "Year", "value": "Nigeria"}
    )
    for series_key, series_label in (
        ("peer_average", "Lower-middle-income peers"),
        ("stable_group_average", "Lowest-strain countries"),
    ):
        comparison = pd.DataFrame(indicator[series_key]).rename(
            columns={"year": "Year", "value": series_label}
        )
        plotted = plotted.merge(comparison, on="Year", validate="one_to_one")
    line_chart(
        plotted,
        f"{indicator['label']} over time",
        indicator["source_files"],
    )
    st.write(describe_indicator(indicator, years))
    st.subheader("Year-by-year values")
    st.dataframe(plotted, hide_index=True)
    st.caption(
        "Peer and stable-country lines are averages across countries. These comparisons show "
        "patterns, not causes or policy actions."
    )

elif page == "Workforce":
    workforce = facts["workforce"]
    all_regions = pd.DataFrame(workforce["all_regions_by_year"]).rename(
        columns={"year": "Year", "burnout_index": "All regions: staff burnout score",
                 "vacancy_rate_pct": "All regions: vacant clinical posts (%)"}
    )
    nigeria_workforce = pd.DataFrame(workforce["nigeria_by_year"]).rename(
        columns={"year": "Year", "burnout_index": "Nigeria: staff burnout score",
                 "vacancy_rate_pct": "Nigeria: vacant clinical posts (%)"}
    )
    combined = all_regions[["Year", "All regions: staff burnout score", "All regions: vacant clinical posts (%)"]]
    combined = combined.merge(
        nigeria_workforce[["Year", "Nigeria: staff burnout score", "Nigeria: vacant clinical posts (%)"]],
        on="Year",
        validate="one_to_one",
    )
    line_chart(
        combined[["Year", "All regions: staff burnout score", "Nigeria: staff burnout score"]],
        "Staff burnout score by year",
        "datasets/workforce.csv and datasets/country.csv",
    )
    line_chart(
        combined[["Year", "All regions: vacant clinical posts (%)", "Nigeria: vacant clinical posts (%)"]],
        "Vacant clinical posts by year",
        "datasets/workforce.csv and datasets/country.csv",
    )
    st.write(
        f"Across regions, the staff burnout score was highest in {workforce['burnout_peak']['year']} "
        f"at {workforce['burnout_peak']['value']:.1f}. The vacancy rate was highest in "
        f"{workforce['vacancy_peak']['year']} at {workforce['vacancy_peak']['value']:.1f} percent. "
        f"The correlation between vacancies and burnout was {workforce['vacancy_burnout_correlation']:.2f}; "
        "this is an association, not proof of cause."
    )
    workforce_labels = {
        "year": "Year",
        "doctors_per_1000": "Doctors per thousand people",
        "nurses_per_1000": "Nurses and midwives per thousand people",
        "vacancy_rate_pct": "Vacant clinical posts (%)",
        "burnout_index": "Staff burnout score",
    }
    st.subheader("Nigeria workforce measures")
    st.dataframe(frame(workforce["nigeria_by_year"], workforce_labels).round(2), hide_index=True)

elif page == "Supply chain and demand evidence":
    supply = facts["supply_chain"]
    shipments = supply["historical_shipments"]
    demand = supply["demand_scenario"]
    st.write(
        "This page keeps the supply datasets separate from the simulated health-system panel. "
        "Delivery timing is measured from shipment dates; it does not tell us whether a facility "
        "had the right item in stock when it was needed."
    )
    metric_columns = st.columns(3)
    metric_columns[0].metric(
        "Shipment lines delivered on or before schedule",
        f"{shipments['on_or_before_schedule_pct']:.1f}%",
    )
    metric_columns[1].metric(
        "Shipment lines delivered late",
        f"{shipments['late_pct']:.1f}%",
    )
    metric_columns[2].metric(
        "Nigeria lines delivered on or before schedule",
        f"{shipments['nigeria']['on_or_before_schedule_pct']:.1f}%",
    )
    st.caption(
        f"The shipment extract covers {shipments['period']['first_year']}–"
        f"{shipments['period']['last_year']} and {shipments['country_count']} countries. "
        "Early deliveries count as on or before schedule. It does not measure stock-outs, expiry, "
        "waste, utilities or emissions."
    )

    global_years = pd.DataFrame(shipments["by_year"]).rename(
        columns={
            "year": "Year",
            "on_or_before_schedule_pct": "All shipment lines",
        }
    )
    nigeria_years = pd.DataFrame(shipments["nigeria_by_year"]).rename(
        columns={
            "year": "Year",
            "on_or_before_schedule_pct": "Nigeria",
        }
    )
    delivery_chart = global_years[["Year", "All shipment lines"]].merge(
        nigeria_years[["Year", "Nigeria"]],
        on="Year",
        how="left",
        validate="one_to_one",
    )
    st.subheader("Deliveries on or before schedule by year")
    st.line_chart(delivery_chart.set_index("Year"))
    chart_caption(
        "the share of recorded shipment lines delivered on or before schedule, for all included countries and Nigeria",
        "datasets/SCMS Dataset.csv",
        (
            f"{facts['notice']} This separate shipment extract covers "
            f"{shipments['period']['first_year']}–{shipments['period']['last_year']}."
        ),
    )

    st.subheader("Delivery timing by shipment mode")
    mode_labels = {
        "shipment mode": "Shipment mode",
        "record_count": "Shipment lines",
        "on_or_before_schedule_pct": "On or before schedule (%)",
        "late_pct": "Late (%)",
        "median_days_from_schedule": "Median days from schedule",
    }
    st.dataframe(
        frame(shipments["by_shipment_mode"], mode_labels).round(2),
        hide_index=True,
    )
    st.subheader("Delivery timing by product group")
    product_labels = {**mode_labels, "product group": "Product group"}
    st.dataframe(
        frame(shipments["by_product_group"], product_labels).round(2),
        hide_index=True,
    )
    st.write(
        f"Freight cost is present for {shipments['freight_cost_reported_pct']:.1f}% of shipment "
        f"lines. The recorded freight amounts total "
        f"${shipments['freight_cost_sum_reported_usd']:,.2f}; this is incomplete because some "
        "lines have no freight value. Historical dollar amounts are not adjusted for inflation."
    )
    st.caption(shipments["interpretation_note"])

    st.subheader("Separate demand-scenario file")
    st.write(
        f"This file contains {demand['record_count']:,} rows and "
        f"{demand['medical_item_count']} medical-item labels. The mean recorded demand is "
        f"{demand['average_recorded_demand']:,.1f}, but its unit is not supplied. "
        f"{demand['delayed_status_pct']:.1f}% of rows carry a delayed status."
    )
    demand_series = pd.DataFrame(demand["by_year_and_item"])
    demand_chart = demand_series.pivot(
        index="year", columns="medical_item", values="average_recorded_demand"
    ).reset_index().rename(columns={"year": "Year"})
    st.subheader("Average recorded demand by item label")
    st.line_chart(demand_chart.set_index("Year"))
    chart_caption(
        "average recorded demand by item label and year; the unit is not supplied",
        "datasets/medical_dataset.csv",
        f"{facts['notice']} The demand file has no supplied unit or geographic field.",
    )
    demand_labels = {
        "medical_item": "Medical-item label",
        "record_count": "Rows with demand recorded",
        "average_recorded_demand": "Average recorded demand (unit not supplied)",
        "median_recorded_demand": "Median recorded demand (unit not supplied)",
        "delayed_status_pct": "Rows marked delayed (%)",
    }
    st.dataframe(
        frame(demand["by_medical_item"], demand_labels).round(2),
        hide_index=True,
    )
    st.caption(demand["interpretation_note"])

elif page == "Responsible resource use (SDG 12)":
    st.write(
        "These health-system measures are signals to review when planning resource use. They do "
        "not directly measure avoidable care, procurement efficiency, medicine waste or environmental impact."
    )
    resource_indicators = (
        ("average_hospital_stay_days", "Average hospital stay"),
        ("emergency_readmissions_pct", "Emergency readmissions within thirty days"),
        ("intensive_care_occupancy_pct", "Intensive care beds in use"),
        ("health_spending_per_person", "Health spending per person"),
    )
    for key, title in resource_indicators:
        indicator = nigeria["yearly_indicators"][key]
        chart_data = pd.DataFrame(indicator["nigeria"]).rename(
            columns={"year": "Year", "value": "Nigeria"}
        )
        for series_key, series_label in (
            ("peer_average", "Lower-middle-income peers"),
            ("stable_group_average", "Lowest-strain countries"),
        ):
            comparison = pd.DataFrame(indicator[series_key]).rename(
                columns={"year": "Year", "value": series_label}
            )
            chart_data = chart_data.merge(
                comparison, on="Year", validate="one_to_one"
            )
        line_chart(
            chart_data,
            f"{title}: Nigeria and comparison groups",
            ", ".join(indicator["source_files"]),
        )
    shipments = facts["supply_chain"]["historical_shipments"]
    st.subheader("Separate historical delivery signal")
    st.metric(
        "Shipment lines delivered on or before schedule",
        f"{shipments['on_or_before_schedule_pct']:.1f}%",
    )
    st.caption(
        f"Source: {shipments['canonical_source']}. This shipment extract covers "
        f"{shipments['period']['first_year']} to {shipments['period']['last_year']} and is "
        "not joined to the health-system panel. Delivery timing does not prove stock availability."
    )
    st.subheader("Evidence still needed")
    st.write(
        "Facility stock on hand, consumption, orders, stock-outs, expiry and disposal records "
        "would be needed to examine supply waste. Water, electricity, clinical-waste and emissions "
        "records would be needed to estimate environmental impact."
    )

elif page == "Disease trends":
    disease = facts["disease"]
    regions = pd.DataFrame(disease["by_who_region"])
    for key, title, caveat in (
        ("cardiovascular_prevalence_pct", "Recorded heart and circulation conditions (%)", disease["caveats"]["cardiovascular"]),
        ("diabetes_prevalence_pct", "Adult diabetes prevalence (%)", disease["caveats"]["diabetes"]),
    ):
        chart_data = regions.pivot(index="year", columns="who_region", values=key).reset_index()
        chart_data = chart_data.rename(columns={"year": "Year"})
        line_chart(
            chart_data,
            title + " by world health region",
            "datasets/fact_health_performance.csv, datasets/date.csv and datasets/country.csv",
        )
        st.caption("How to read this measure: " + caveat)
    cancer = pd.DataFrame(disease["cancer_by_income_group"])
    cancer_chart = cancer.pivot(index="year", columns="income_group", values="cancer_incidence_per_100k").reset_index()
    cancer_chart = cancer_chart.rename(columns={"year": "Year"})
    line_chart(
        cancer_chart,
        "Recorded new cancer diagnoses per hundred thousand people by income group",
        "datasets/fact_health_performance.csv, datasets/date.csv and datasets/country.csv",
    )
    st.caption("How to read this measure: " + disease["caveats"]["cancer"])

elif page == "What Nigeria could move toward":
    st.subheader("Measures to track")
    st.write(
        "This table highlights measured changes that differ most from the stable-group average. "
        "It is a comparison, not a policy prescription."
    )
    rows = nigeria.get("measures_to_track", [])
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Measure": row["measure"],
                    "Nigeria change": row["nigeria_change"],
                    "Stable-group average change": row["stable_group_average_change"],
                    "Difference": row["difference_from_stable_group"],
                }
                for row in rows
            ]
        ).round(2),
        hide_index=True,
    )
    st.subheader("Largest current differences from stable-country averages")
    st.write(
        "These current values are ranked after accounting for how much countries differ overall, "
        "so unlike units can be compared. They are review prompts, not target values."
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Measure": row["measure"],
                    "Year": row["year"],
                    "Nigeria": row["nigeria"],
                    "Stable-country average": row["stable_group_average"],
                    "Difference": row["difference"],
                    "Difference relative to country spread": row["standardised_difference"],
                    "Unit": row["unit"],
                }
                for row in nigeria["stable_group_gaps"][:5]
            ]
        ).round(2),
        hide_index=True,
    )

elif page == "Ask the data":
    st.write(
        "Answers use calculated facts and show which facts section was used. When Groq is "
        "configured, it receives only your question and the matched facts from this dashboard; "
        "it does not receive the source CSV files."
    )
    question = st.text_input("Your question", placeholder="For example: Where did Nigeria rank?")
    if question:
        try:
            try:
                groq_api_key = st.secrets.get("GROQ_API_KEY")
            except FileNotFoundError:
                groq_api_key = None
            result = answer_question(question, facts, api_key=groq_api_key)
        except RuntimeError as error:
            st.error(str(error))
        else:
            st.write(result.text)
            st.caption("Answer mode: " + result.provider)
            st.caption("Facts section used: " + (", ".join(result.sections) if result.sections else "No matching section"))

elif page == "Summary":
    report = build_executive_report(facts)
    st.write(
        "Executive report built from the calculated measures. Use it as a briefing on patterns "
        "to examine, not as evidence of policy causes or real-world performance."
    )
    for heading, body in report.items():
        st.subheader(heading)
        if body.startswith("- "):
            st.markdown(body)
        else:
            st.write(body)
    text = "\n\n".join(f"{heading}\n{body}" for heading, body in report.items())
    st.download_button(
        "Download the summary as a text file",
        data=text,
        file_name="health_system_summary.txt",
        mime="text/plain",
    )

elif page == "Glossary and method":
    st.subheader("Glossary")
    glossary = [
        ("Planned operation waiting time", "The typical number of weeks people wait for planned hospital treatment."),
        ("Emergency care completed within four hours", "The share of emergency patients admitted, transferred or discharged within four hours."),
        ("Intensive care beds in use", "The share of intensive care beds occupied."),
        ("Emergency readmissions within thirty days", "The share of discharged patients who return for emergency care within thirty days."),
        ("Vacant clinical posts", "The share of funded clinical jobs that are unfilled."),
        ("Staff burnout score", "A survey score describing reported staff burnout; it is not a diagnosis."),
        ("Relative strain score", facts["method"]["strain_definition"]),
        ("Association", "A relationship between measured values. It does not show that one measure caused another."),
        ("Crude all-age rate", "A rate that is not adjusted for differences in the age of populations."),
        ("Age-adjusted rate", "A rate adjusted to make population age differences less influential."),
        ("Delivered on or before schedule", "A shipment whose recorded delivery date was the scheduled date or earlier; it does not prove that the item was in stock at a care site."),
        ("Shipment line", "One recorded product-and-delivery entry in the historical shipment file."),
        ("Demand scenario", "Recorded demand values with no supplied unit or location; they are not verified clinical need."),
    ]
    for term, definition in glossary:
        st.markdown(f"**{term}:** {definition}")
    st.subheader("Method and limits")
    st.write(facts["method"]["acute_phase_definition"])
    st.write(facts["method"]["strain_definition"])
    st.write(facts["method"]["peer_definition"])
    st.write(facts["method"]["association_caution"])
    st.write("Association model, not a forecast for decisions.")
    if "model" in facts:
        model = facts["model"]
        st.write(
            f"When tested on countries it had not seen, the model's average error was "
            f"{model['association_model_mae_weeks']:.2f} weeks. Always guessing the training "
            f"average waiting time had an error of "
            f"{model['always_average_mae_weeks']:.2f} weeks. The model score was {model['r_squared']:.2f}."
        )
    else:
        st.info(
            "Training results are not included. Run the model script in an environment that can load "
            "scikit-learn's compiled components."
        )
    st.write("Source files: " + ", ".join(facts["sources"]))
    st.warning(facts["notice"])
