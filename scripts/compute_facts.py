"""Compute dashboard facts and CSV exports from the supplied training data."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "datasets"
FACTS_PATH = ROOT / "facts.json"
EXPORT_DIR = ROOT / "exports"
NOTICE = (
    "Simulated training data: performance, workforce and spending figures are not "
    "real-world results."
)
METRICS = {
    "wait_change": "elective_wait_weeks",
    "emergency_change": "ed_4hr_pct",
    "readmission_change": "readmission_30d_pct",
    "spending_growth": "health_spend_per_capita_usd",
    "icu_surge": "icu_occupancy_pct",
}
TRAIT_COLUMNS = [
    "elective_wait_weeks",
    "ed_4hr_pct",
    "icu_occupancy_pct",
    "readmission_30d_pct",
    "beds_per_1000",
    "avg_length_of_stay_days",
    "health_spend_per_capita_usd",
]
ANNUAL_INDICATORS = {
    "planned_wait_weeks": {
        "label": "Planned operation waiting time",
        "unit": "weeks",
        "source": "performance",
        "column": "elective_wait_weeks",
    },
    "emergency_within_four_hours_pct": {
        "label": "Emergency care completed within four hours",
        "unit": "percent",
        "source": "performance",
        "column": "ed_4hr_pct",
    },
    "intensive_care_occupancy_pct": {
        "label": "Intensive care beds in use",
        "unit": "percent",
        "source": "performance",
        "column": "icu_occupancy_pct",
    },
    "emergency_readmissions_pct": {
        "label": "Emergency readmissions within thirty days",
        "unit": "percent",
        "source": "performance",
        "column": "readmission_30d_pct",
    },
    "hospital_beds_per_1000": {
        "label": "Hospital beds per thousand people",
        "unit": "beds per thousand people",
        "source": "performance",
        "column": "beds_per_1000",
    },
    "average_hospital_stay_days": {
        "label": "Average hospital stay",
        "unit": "days",
        "source": "performance",
        "column": "avg_length_of_stay_days",
    },
    "health_spending_per_person": {
        "label": "Health spending per person",
        "unit": "US dollars per person",
        "source": "performance",
        "column": "health_spend_per_capita_usd",
    },
    "excess_deaths_per_100k": {
        "label": "Deaths above the pre-pandemic expected level",
        "unit": "deaths per hundred thousand people",
        "source": "performance",
        "column": "excess_mortality_per_100k",
    },
    "all_cause_death_rate": {
        "label": "All-cause death rate",
        "unit": "deaths per thousand people",
        "source": "performance",
        "column": "mortality_per_1000",
    },
    "recorded_heart_and_circulation_conditions": {
        "label": "Recorded heart and circulation conditions",
        "unit": "percent",
        "source": "performance",
        "column": "cardiovascular_prevalence_pct",
    },
    "age_adjusted_adult_diabetes": {
        "label": "Age-adjusted adult diabetes",
        "unit": "percent",
        "source": "performance",
        "column": "diabetes_prevalence_pct",
    },
    "recorded_new_cancer_diagnoses": {
        "label": "Recorded new cancer diagnoses",
        "unit": "diagnoses per hundred thousand people",
        "source": "performance",
        "column": "cancer_incidence_per_100k",
    },
    "respiratory_illness_consultations": {
        "label": "Respiratory illness consultations",
        "unit": "percent",
        "source": "performance",
        "column": "respiratory_illness_pct",
    },
    "doctors_per_1000": {
        "label": "Doctors per thousand people",
        "unit": "doctors per thousand people",
        "source": "workforce",
        "column": "doctors_per_1000",
    },
    "nurses_per_1000": {
        "label": "Nurses and midwives per thousand people",
        "unit": "nurses per thousand people",
        "source": "workforce",
        "column": "nurses_per_1000",
    },
    "vacant_clinical_posts_pct": {
        "label": "Vacant clinical posts",
        "unit": "percent",
        "source": "workforce",
        "column": "vacancy_rate_pct",
    },
    "staff_burnout_score": {
        "label": "Staff burnout score",
        "unit": "score points",
        "source": "workforce",
        "column": "burnout_index",
    },
}


def _read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name, encoding="utf-8-sig")


def _rounded(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _country_year(performance: pd.DataFrame, column: str) -> pd.DataFrame:
    return (
        performance.groupby(["country_name", "year"], as_index=False)[column]
        .mean()
        .sort_values(["country_name", "year"])
    )


def _series_rows(frame: pd.DataFrame, value_column: str, label_column: str) -> list[dict]:
    return [
        {"year": int(row.year), label_column: row[label_column], "value": _rounded(row[value_column])}
        for _, row in frame.iterrows()
    ]


def _comparison_series(
    frame: pd.DataFrame,
    value_column: str,
    year_column: str,
    country_names: list[str],
) -> list[dict]:
    grouped = (
        frame.loc[frame.country_name.isin(country_names)]
        .groupby(["country_name", year_column])[value_column]
        .mean()
        .rename("value")
        .reset_index()
        .groupby(year_column)["value"]
        .mean()
    )
    return [
        {"year": int(year), "value": _rounded(value)}
        for year, value in grouped.items()
    ]


def _normalised_text(value: object) -> str:
    if pd.isna(value):
        return ""
    text = unicodedata.normalize("NFKD", str(value))
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]", "", text)


def _shipment_dates(values: pd.Series) -> pd.Series:
    text = values.astype("string").str.strip()
    parsed = pd.to_datetime(text, format="%d-%m-%Y", errors="coerce")
    alternate = pd.to_datetime(text, format="%d-%b-%y", errors="coerce")
    return parsed.fillna(alternate)


def _shipment_group_rows(frame: pd.DataFrame, column: str) -> list[dict]:
    rows = []
    for label, group in frame.groupby(column, dropna=False, sort=True):
        rows.append(
            {
                column: "(not recorded)" if pd.isna(label) else str(label),
                "record_count": int(len(group)),
                "on_or_before_schedule_pct": _rounded(group["on_or_before_schedule"].mean() * 100, 2),
                "late_pct": _rounded(group["late"].mean() * 100, 2),
                "median_days_from_schedule": _rounded(group["days_from_schedule"].median(), 2),
            }
        )
    return rows


def _supply_facts(country_names: list[str], health_years: list[int]) -> tuple[dict, dict[str, pd.DataFrame]]:
    shipments = _read_csv("SCMS Dataset.csv")
    alternate = _read_csv("Suppy_Chain_Shipment_Data.csv")
    shipments.columns = shipments.columns.str.strip().str.lower()
    alternate.columns = alternate.columns.str.strip().str.lower()

    required = {
        "id",
        "country",
        "product group",
        "line item value",
        "freight cost (usd)",
        "weight (kilograms)",
        "scheduled delivery date",
        "delivered to client date",
        "shipment mode",
    }
    if missing := required - set(shipments.columns):
        raise ValueError(f"The canonical shipment file is missing required columns: {sorted(missing)}")
    if not {"id", *required.difference({"id"})}.issubset(alternate.columns):
        raise ValueError("The alternate shipment file does not contain the canonical shipment fields.")
    if shipments["id"].duplicated().any() or alternate["id"].duplicated().any():
        raise ValueError("Shipment record IDs must be unique in both supplied shipment files.")

    canonical = shipments.set_index(shipments["id"].astype(str), drop=False)
    alternate_indexed = alternate.set_index(alternate["id"].astype(str), drop=False)
    common_ids = canonical.index.intersection(alternate_indexed.index)
    same_ids = set(canonical.index) == set(alternate_indexed.index)
    comparison_fields = [
        "country",
        "product group",
        "line item value",
        "freight cost (usd)",
        "weight (kilograms)",
        "scheduled delivery date",
        "delivered to client date",
        "shipment mode",
    ]
    row_matches = pd.Series(True, index=common_ids)
    date_fields = {"scheduled delivery date", "delivered to client date"}
    numeric_fields = {"line item value", "freight cost (usd)", "weight (kilograms)"}
    for column in comparison_fields:
        left = canonical.loc[common_ids, column]
        right = alternate_indexed.loc[common_ids, column]
        if column in date_fields:
            left_values = _shipment_dates(left).dt.strftime("%Y-%m-%d").fillna("")
            right_values = _shipment_dates(right).dt.strftime("%Y-%m-%d").fillna("")
        elif column in numeric_fields:
            left_values = pd.to_numeric(left, errors="coerce").round(6).fillna(-999999)
            right_values = pd.to_numeric(right, errors="coerce").round(6).fillna(-999999)
        else:
            left_values = left.map(_normalised_text)
            right_values = right.map(_normalised_text)
        row_matches &= left_values.eq(right_values)

    shipments["scheduled_date"] = _shipment_dates(shipments["scheduled delivery date"])
    shipments["delivered_date"] = _shipment_dates(shipments["delivered to client date"])
    shipments["days_from_schedule"] = (
        shipments["delivered_date"] - shipments["scheduled_date"]
    ).dt.days
    valid = shipments.dropna(subset=["scheduled_date", "delivered_date", "days_from_schedule"]).copy()
    if valid.empty:
        raise ValueError("No shipment records have both a scheduled and delivered date.")
    valid["on_or_before_schedule"] = valid["days_from_schedule"] <= 0
    valid["late"] = valid["days_from_schedule"] > 0
    valid["scheduled_year"] = valid["scheduled_date"].dt.year
    valid["line_item_value_usd"] = pd.to_numeric(valid["line item value"], errors="coerce")
    valid["freight_cost_usd"] = pd.to_numeric(valid["freight cost (usd)"], errors="coerce")
    valid["weight_kg"] = pd.to_numeric(valid["weight (kilograms)"], errors="coerce")

    annual_rows = []
    for year, group in valid.groupby("scheduled_year", sort=True):
        annual_rows.append(
            {
                "year": int(year),
                "record_count": int(len(group)),
                "on_or_before_schedule_pct": _rounded(group["on_or_before_schedule"].mean() * 100, 2),
                "late_pct": _rounded(group["late"].mean() * 100, 2),
                "median_days_from_schedule": _rounded(group["days_from_schedule"].median(), 2),
            }
        )
    nigeria_shipments = valid.loc[
        valid["country"].map(_normalised_text).eq("nigeria")
    ]
    nigeria_annual_rows = []
    for year, group in nigeria_shipments.groupby("scheduled_year", sort=True):
        nigeria_annual_rows.append(
            {
                "year": int(year),
                "record_count": int(len(group)),
                "on_or_before_schedule_pct": _rounded(
                    group["on_or_before_schedule"].mean() * 100, 2
                ),
                "late_pct": _rounded(group["late"].mean() * 100, 2),
                "median_days_from_schedule": _rounded(
                    group["days_from_schedule"].median(), 2
                ),
            }
        )
    country_rows = _shipment_group_rows(valid, "country")
    mode_rows = _shipment_group_rows(valid, "shipment mode")
    product_rows = _shipment_group_rows(valid, "product group")
    shared_countries = {
        _normalised_text(name) for name in country_names
    } & {
        _normalised_text(name) for name in valid["country"].dropna().unique()
    }
    demand = _read_csv("medical_dataset.csv")
    demand.columns = demand.columns.str.strip().str.lower()
    demand_date = pd.to_datetime(demand["date"], errors="coerce")
    demand["year"] = demand_date.dt.year
    demand["demand_value"] = pd.to_numeric(demand["demand"], errors="coerce")
    demand["supply_status"] = demand["supply_chain_info"].fillna("(not recorded)")
    demand["medical_item"] = demand["medical_item"].fillna("(not recorded)")
    demand_by_item = []
    for item, group in demand.groupby("medical_item", sort=True):
        demand_by_item.append(
            {
                "medical_item": str(item),
                "record_count": int(group["demand_value"].count()),
                "average_recorded_demand": _rounded(group["demand_value"].mean(), 2),
                "median_recorded_demand": _rounded(group["demand_value"].median(), 2),
                "delayed_status_pct": _rounded(
                    (group["supply_status"].eq("Delayed").mean()) * 100, 2
                ),
            }
        )
    demand_by_year = []
    for (year, item), group in demand.dropna(subset=["year"]).groupby(
        ["year", "medical_item"], sort=True
    ):
        demand_by_year.append(
            {
                "year": int(year),
                "medical_item": str(item),
                "record_count": int(group["demand_value"].count()),
                "average_recorded_demand": _rounded(group["demand_value"].mean(), 2),
                "delayed_status_pct": _rounded(
                    group["supply_status"].eq("Delayed").mean() * 100, 2
                ),
            }
        )
    location_columns = [
        column for column in demand.columns
        if re.search(r"country|region|facility|hospital|site", column)
    ]
    demand_valid_dates = demand_date.dropna()
    freight_recorded = valid["freight_cost_usd"].dropna()
    line_value_recorded = valid["line_item_value_usd"].dropna()
    shipment_period = {
        "first_year": int(valid["scheduled_year"].min()),
        "last_year": int(valid["scheduled_year"].max()),
    }
    demand_period = {
        "first_year": int(demand_valid_dates.dt.year.min()),
        "last_year": int(demand_valid_dates.dt.year.max()),
    }
    facts = {
        "historical_shipments": {
            "canonical_source": "datasets/SCMS Dataset.csv",
            "comparison_source": "datasets/Suppy_Chain_Shipment_Data.csv",
            "record_count": int(len(valid)),
            "records_with_delivery_dates": int(len(valid)),
            "country_count": int(valid["country"].nunique()),
            "period": shipment_period,
            "on_or_before_schedule_count": int(valid["on_or_before_schedule"].sum()),
            "on_or_before_schedule_pct": _rounded(valid["on_or_before_schedule"].mean() * 100, 2),
            "late_count": int(valid["late"].sum()),
            "late_pct": _rounded(valid["late"].mean() * 100, 2),
            "early_count": int((valid["days_from_schedule"] < 0).sum()),
            "on_schedule_count": int((valid["days_from_schedule"] == 0).sum()),
            "median_days_from_schedule": _rounded(valid["days_from_schedule"].median(), 2),
            "average_late_days": _rounded(valid.loc[valid["late"], "days_from_schedule"].mean(), 2),
            "nigeria": next(
                (row for row in country_rows if _normalised_text(row["country"]) == "nigeria"),
                None,
            ),
            "nigeria_by_year": nigeria_annual_rows,
            "shared_country_count_with_health_panel": len(shared_countries),
            "time_period_overlaps_health_panel": (
                shipment_period["first_year"] <= max(health_years)
                and shipment_period["last_year"] >= min(health_years)
            ),
            "alternate_file_validation": {
                "canonical_record_count": int(len(shipments)),
                "alternate_record_count": int(len(alternate)),
                "same_record_ids": bool(same_ids),
                "matching_record_ids": int(len(common_ids)),
                "records_matching_selected_fields": int(row_matches.sum()),
            },
            "freight_cost_reported_count": int(freight_recorded.count()),
            "freight_cost_reported_pct": _rounded(
                freight_recorded.count() / len(valid) * 100, 2
            ),
            "freight_cost_sum_reported_usd": _rounded(freight_recorded.sum(), 2),
            "line_item_value_reported_count": int(line_value_recorded.count()),
            "line_item_value_reported_pct": _rounded(
                line_value_recorded.count() / len(valid) * 100, 2
            ),
            "line_item_value_sum_reported_usd": _rounded(
                line_value_recorded.sum(), 2
            ),
            "weight_reported_count": int(valid["weight_kg"].count()),
            "weight_reported_pct": _rounded(
                valid["weight_kg"].count() / len(valid) * 100, 2
            ),
            "by_year": annual_rows,
            "by_country": country_rows,
            "by_shipment_mode": mode_rows,
            "by_product_group": product_rows,
            "interpretation_note": (
                "These are historical shipment-line delivery and recorded-cost measures. "
                "They do not measure facility stock, stock-outs, expiry, waste or emissions."
            ),
        },
        "demand_scenario": {
            "source": "datasets/medical_dataset.csv",
            "record_count": int(len(demand)),
            "records_with_demand": int(demand["demand_value"].count()),
            "period": {
                "first_year": int(demand_valid_dates.dt.year.min()),
                "last_year": int(demand_valid_dates.dt.year.max()),
            },
            "medical_item_count": int(demand["medical_item"].nunique()),
            "item_description_category_count": int(demand["itemdescription"].nunique()),
            "recorded_demand_unit": None,
            "geographic_fields": location_columns,
            "average_recorded_demand": _rounded(demand["demand_value"].mean(), 2),
            "delayed_status_pct": _rounded(
                demand["supply_status"].eq("Delayed").mean() * 100, 2
            ),
            "supply_status_counts": [
                {"status": str(status), "record_count": int(count)}
                for status, count in demand["supply_status"].value_counts(dropna=False).items()
            ],
            "by_medical_item": demand_by_item,
            "by_year_and_item": demand_by_year,
            "interpretation_note": (
                "The file has no supplied demand unit or country, facility or site field. "
                "Its free-text item descriptions are not documented as a mapping to the medical-item labels. "
                "Treat demand and supply-status values as unverified scenario records, not measured clinical "
                "need, stock availability or proof of a shortage."
            ),
        },
    }
    exports = {
        "shipment_by_year.csv": pd.DataFrame(annual_rows),
        "shipment_by_country.csv": pd.DataFrame(country_rows),
        "shipment_by_mode.csv": pd.DataFrame(mode_rows),
        "shipment_by_product_group.csv": pd.DataFrame(product_rows),
        "medical_demand_by_item.csv": pd.DataFrame(demand_by_item),
        "medical_demand_by_year.csv": pd.DataFrame(demand_by_year),
    }
    return facts, exports


def compute_facts() -> dict:
    countries = _read_csv("country.csv")
    dates = _read_csv("date.csv")
    health_systems = _read_csv("health_system.csv")
    performance = _read_csv("fact_health_performance.csv")
    workforce = _read_csv("workforce.csv")

    system_links = health_systems[["system_id", "country_id"]].rename(
        columns={"country_id": "system_country_id"}
    )
    performance = performance.merge(system_links, on="system_id", validate="many_to_one")
    if not performance["country_id"].equals(performance["system_country_id"]):
        raise ValueError("A performance record does not match its health-system region's country.")
    performance = performance.drop(columns="system_country_id")
    performance = (
        performance.merge(dates, on="date_id", validate="many_to_one")
        .merge(countries, on="country_id", validate="many_to_one")
    )
    workforce = workforce.merge(
        countries[["country_id", "country_name", "income_group", "who_region"]],
        on="country_id",
        validate="many_to_one",
    )

    annual = performance.groupby(["country_name", "year"]).mean(numeric_only=True)

    def country_year(country: str, year: int, column: str) -> float:
        return float(annual.loc[(country, year), column])

    country_names = countries["country_name"].tolist()
    score_rows = []
    for country in country_names:
        pre_icu = performance.loc[
            (performance.country_name == country)
            & (performance.year.between(2018, 2020))
            & ((performance.year < 2020) | (performance.quarter == 1)),
            "icu_occupancy_pct",
        ].mean()
        acute_icu = performance.loc[
            (performance.country_name == country)
            & performance.is_acute_pandemic.astype(bool),
            "icu_occupancy_pct",
        ].mean()
        values = {
            "country": country,
            "icu_acute_change": acute_icu - pre_icu,
            "ed_change_2019_2024": country_year(country, 2024, "ed_4hr_pct")
            - country_year(country, 2019, "ed_4hr_pct"),
            "wait_change_2019_2024": country_year(country, 2024, "elective_wait_weeks")
            - country_year(country, 2019, "elective_wait_weeks"),
            "readmission_change_2019_2024": country_year(country, 2024, "readmission_30d_pct")
            - country_year(country, 2019, "readmission_30d_pct"),
            "health_spending_growth_2019_2024_pct": (
                country_year(country, 2024, "health_spend_per_capita_usd")
                / country_year(country, 2019, "health_spend_per_capita_usd")
                - 1
            )
            * 100,
            "icu_surge_2020": country_year(country, 2020, "icu_occupancy_pct")
            - country_year(country, 2019, "icu_occupancy_pct"),
        }
        score_rows.append(values)
    scores = pd.DataFrame(score_rows).set_index("country")
    for column in ("wait_change_2019_2024", "ed_change_2019_2024", "icu_surge_2020"):
        scores[f"{column}_standard_score"] = (scores[column] - scores[column].mean()) / scores[column].std()
    scores["strain_index"] = (
        scores["wait_change_2019_2024_standard_score"]
        - scores["ed_change_2019_2024_standard_score"]
        + scores["icu_surge_2020_standard_score"]
    ) / 3
    scores = scores.sort_values(["strain_index", "country"])
    scores["strain_rank"] = range(1, len(scores) + 1)

    country_records = []
    for country, row in scores.iterrows():
        country_records.append(
            {
                "country": country,
                **{column: _rounded(row[column]) for column in scores.columns if column != "strain_rank"},
                "strain_rank": int(row.strain_rank),
            }
        )

    stable = scores.head(5).index.tolist()
    strained = scores.tail(5).sort_values("strain_index", ascending=False).index.tolist()
    nigeria = "Nigeria"
    nigeria_info = countries.loc[countries.country_name == nigeria].iloc[0]
    peers = countries.loc[
        (countries.income_group == nigeria_info.income_group) & (countries.country_name != nigeria),
        "country_name",
    ].tolist()

    metrics_by_country = {
        "icu_acute_change": "icu_acute_change",
        "ed_change_2019_2024": "ed_change_2019_2024",
        "wait_change_2019_2024": "wait_change_2019_2024",
        "readmission_change_2019_2024": "readmission_change_2019_2024",
        "health_spending_growth_2019_2024_pct": "health_spending_growth_2019_2024_pct",
        "icu_surge_2020": "icu_surge_2020",
    }
    ng = scores.loc[nigeria]
    peer_comparison = {
        key: {
            "nigeria": _rounded(ng[column]),
            "peer_average": _rounded(scores.loc[peers, column].mean()),
            "difference_from_peers": _rounded(ng[column] - scores.loc[peers, column].mean()),
        }
        for key, column in metrics_by_country.items()
    }

    yearly_values: dict[str, dict[str, list[dict]]] = {}
    for display_name, column in {
        "planned_wait_weeks": "elective_wait_weeks",
        "emergency_within_four_hours_pct": "ed_4hr_pct",
        "intensive_care_occupancy_pct": "icu_occupancy_pct",
        "emergency_readmissions_pct": "readmission_30d_pct",
    }.items():
        grouped = _country_year(performance, column)
        yearly_values[display_name] = {
            "nigeria": _series_rows(
                grouped.loc[grouped.country_name == nigeria], column, "country_name"
            ),
            "peer_average": [
                {"year": int(year), "value": _rounded(value)}
                for year, value in performance.loc[performance.country_name.isin(peers)]
                .groupby("year")[column]
                .mean()
                .items()
            ],
            "stable_group": [
                {"year": int(year), "value": _rounded(value)}
                for year, value in performance.loc[performance.country_name.isin(stable)]
                .groupby("year")[column]
                .mean()
                .items()
            ],
            "strained_group": [
                {"year": int(year), "value": _rounded(value)}
                for year, value in performance.loc[performance.country_name.isin(strained)]
                .groupby("year")[column]
                .mean()
                .items()
            ],
            "by_country": [
                {"country": country, "year": int(year), "value": _rounded(value)}
                for (country, year), value in performance.loc[
                    performance.country_name.isin(stable + strained)
                ].groupby(["country_name", "year"])[column].mean().items()
            ],
        }

    trait_values = performance.groupby("country_name")[TRAIT_COLUMNS].mean()
    group_tables = {
        group_name: [
            {"country": country, **{column: _rounded(trait_values.loc[country, column]) for column in TRAIT_COLUMNS}}
            for country in group
        ]
        for group_name, group in (("stable", stable), ("strained", strained))
    }

    workforce_all = workforce.groupby("survey_year").agg(
        vacancy_rate_pct=("vacancy_rate_pct", "mean"),
        burnout_index=("burnout_index", "mean"),
        doctors_per_1000=("doctors_per_1000", "mean"),
        nurses_per_1000=("nurses_per_1000", "mean"),
    )
    workforce_nigeria = workforce.loc[workforce.country_name == nigeria].groupby("survey_year").agg(
        vacancy_rate_pct=("vacancy_rate_pct", "mean"),
        burnout_index=("burnout_index", "mean"),
        doctors_per_1000=("doctors_per_1000", "mean"),
        nurses_per_1000=("nurses_per_1000", "mean"),
    )

    disease_by_region = performance.groupby(["who_region", "year"]).agg(
        cardiovascular_prevalence_pct=("cardiovascular_prevalence_pct", "mean"),
        diabetes_prevalence_pct=("diabetes_prevalence_pct", "mean"),
    )
    disease_by_income = performance.groupby(["income_group", "year"])[
        "cancer_incidence_per_100k"
    ].mean()

    yearly_indicators = {}
    yearly_indicator_export = []
    stable_group_gaps = []
    for key, definition in ANNUAL_INDICATORS.items():
        is_workforce = definition["source"] == "workforce"
        source_frame = workforce if is_workforce else performance
        year_column = "survey_year" if is_workforce else "year"
        value_column = definition["column"]
        country_year = (
            source_frame.groupby(["country_name", year_column])[value_column]
            .mean()
            .rename("value")
            .reset_index()
        )
        indicator = {
            **definition,
            "source_files": (
                "datasets/workforce.csv and datasets/country.csv"
                if is_workforce
                else "datasets/fact_health_performance.csv, datasets/date.csv and datasets/country.csv"
            ),
            "nigeria": _comparison_series(source_frame, value_column, year_column, [nigeria]),
            "peer_average": _comparison_series(source_frame, value_column, year_column, peers),
            "stable_group_average": _comparison_series(source_frame, value_column, year_column, stable),
        }
        yearly_indicators[key] = indicator
        for year in sorted(country_year[year_column].unique()):
            year_rows = country_year.loc[country_year[year_column] == year]
            stable_value = year_rows.loc[
                year_rows.country_name.isin(stable), "value"
            ].mean()
            nigeria_value = year_rows.loc[
                year_rows.country_name == nigeria, "value"
            ].iloc[0]
            peer_value = year_rows.loc[
                year_rows.country_name.isin(peers), "value"
            ].mean()
            yearly_indicator_export.append(
                {
                    "indicator": key,
                    "label": definition["label"],
                    "unit": definition["unit"],
                    "year": int(year),
                    "nigeria": _rounded(nigeria_value),
                    "peer_average": _rounded(peer_value),
                    "stable_group_average": _rounded(stable_value),
                }
            )
        latest_year = int(country_year[year_column].max())
        latest_rows = country_year.loc[country_year[year_column] == latest_year]
        latest_nigeria = float(
            latest_rows.loc[latest_rows.country_name == nigeria, "value"].iloc[0]
        )
        latest_stable = float(
            latest_rows.loc[latest_rows.country_name.isin(stable), "value"].mean()
        )
        country_spread = float(latest_rows["value"].std(ddof=0))
        difference = latest_nigeria - latest_stable
        stable_group_gaps.append(
            {
                "indicator": key,
                "measure": definition["label"],
                "unit": definition["unit"],
                "year": latest_year,
                "nigeria": _rounded(latest_nigeria),
                "stable_group_average": _rounded(latest_stable),
                "difference": _rounded(difference),
                "standardised_difference": _rounded(
                    difference / country_spread if country_spread else 0
                ),
            }
        )
    stable_group_gaps.sort(
        key=lambda item: abs(item["standardised_difference"]), reverse=True
    )

    uk_spend = annual.loc["United Kingdom", "health_spend_per_capita_usd"]
    eu_countries = countries.loc[countries.is_eu_member.astype(bool), "country_name"]
    eu_spend = annual.loc[eu_countries.tolist()].groupby(level="year")[
        "health_spend_per_capita_usd"
    ].mean()
    spending_comparison = [
        {
            "year": int(year),
            "united_kingdom": _rounded(uk_spend.loc[year]),
            "eu_average": _rounded(eu_spend.loc[year]),
            "below_eu_average": bool(uk_spend.loc[year] < eu_spend.loc[year]),
        }
        for year in uk_spend.index
    ]

    # Outcome changes are compared with the lower-middle-income peer average.
    improvements = []
    setbacks = []
    for key, label, direction in (
        ("wait_change_2019_2024", "Planned operation waiting time", -1),
        ("ed_change_2019_2024", "Emergency care completed within four hours", 1),
        ("icu_acute_change", "Intensive care occupancy change during the acute phase", -1),
        ("readmission_change_2019_2024", "Emergency readmissions within thirty days", -1),
    ):
        comparison = peer_comparison[key]
        difference = direction * comparison["difference_from_peers"]
        row = {
            "measure": label,
            "nigeria_change": comparison["nigeria"],
            "peer_average_change": comparison["peer_average"],
            "relative_difference": _rounded(difference),
            "assessment": "more favourable" if difference > 0 else "less favourable",
        }
        (improvements if difference > 0 else setbacks).append(row)

    supply_facts, supply_exports = _supply_facts(
        country_names, sorted(int(year) for year in dates.year.unique())
    )
    facts = {
        "notice": NOTICE,
        "sources": [
            "datasets/country.csv",
            "datasets/date.csv",
            "datasets/health_system.csv",
            "datasets/fact_health_performance.csv",
            "datasets/workforce.csv",
            "datasets/DATA_DICTIONARY.md",
            "datasets/SCMS Dataset.csv",
            "datasets/Suppy_Chain_Shipment_Data.csv",
            "datasets/medical_dataset.csv",
        ],
        "period": {
            "first_year": int(dates.year.min()),
            "last_year": int(dates.year.max()),
            "years": sorted(int(year) for year in dates.year.unique()),
            "country_count": int(countries.country_name.nunique()),
        },
        "country_scores": country_records,
        "stable_countries": stable,
        "strained_countries": strained,
        "nigeria": {
            "strain_rank": int(scores.loc[nigeria, "strain_rank"]),
            "strain_index": _rounded(scores.loc[nigeria, "strain_index"]),
            "strain_rank_total": len(scores),
            "strain_rank_meaning": "One is the lowest relative strain score.",
            "income_group": str(nigeria_info.income_group),
            "peer_countries": peers,
            "comparisons": peer_comparison,
            "yearly_measures": yearly_values,
            "yearly_indicators": yearly_indicators,
            "stable_group_gaps": stable_group_gaps,
            "what_went_right": improvements,
            "what_went_wrong": setbacks,
        },
        "group_traits": group_tables,
        "workforce": {
            "all_regions_by_year": [
                {"year": int(year), **{key: _rounded(value) for key, value in row.items()}}
                for year, row in workforce_all.iterrows()
            ],
            "nigeria_by_year": [
                {"year": int(year), **{key: _rounded(value) for key, value in row.items()}}
                for year, row in workforce_nigeria.iterrows()
            ],
            "vacancy_burnout_correlation": _rounded(
                workforce[["vacancy_rate_pct", "burnout_index"]].corr().iloc[0, 1]
            ),
            "burnout_peak": {
                "year": int(workforce_all.burnout_index.idxmax()),
                "value": _rounded(workforce_all.burnout_index.max()),
            },
            "vacancy_peak": {
                "year": int(workforce_all.vacancy_rate_pct.idxmax()),
                "value": _rounded(workforce_all.vacancy_rate_pct.max()),
            },
        },
        "disease": {
            "by_who_region": [
                {
                    "who_region": region,
                    "year": int(year),
                    "cardiovascular_prevalence_pct": _rounded(row.cardiovascular_prevalence_pct),
                    "diabetes_prevalence_pct": _rounded(row.diabetes_prevalence_pct),
                }
                for (region, year), row in disease_by_region.iterrows()
            ],
            "cancer_by_income_group": [
                {
                    "income_group": group,
                    "year": int(year),
                    "cancer_incidence_per_100k": _rounded(value),
                }
                for (group, year), value in disease_by_income.items()
            ],
            "caveats": {
                "cardiovascular": "Recorded all-age prevalence is crude and can reflect population age.",
                "diabetes": "Adult diabetes prevalence is age-adjusted.",
                "cancer": "Recorded all-age cancer incidence is crude and also reflects screening and diagnosis.",
            },
        },
        "united_kingdom_spending": {
            "yearly_comparison": spending_comparison,
            "below_eu_average_every_year": all(item["below_eu_average"] for item in spending_comparison),
        },
        "supply_chain": supply_facts,
        "method": {
            "acute_phase_definition": "The date table marks the acute phase from 2020 Q2 through 2021 Q3.",
            "strain_definition": (
                "The average of country-standardised planned-wait change, inverted emergency-care change, "
                "and intensive-care surge. A higher score means greater relative strain."
            ),
            "peer_definition": "Lower-middle-income countries in this dataset other than Nigeria.",
            "association_caution": "Associations do not establish causes. The CSVs contain no policy records.",
        },
    }

    facts["nigeria"]["icu_acute_rank"] = int(
        scores["icu_acute_change"].rank(method="min", ascending=False).loc[nigeria]
    )
    facts["nigeria"]["icu_acute_rank_total"] = len(scores)
    stable_comparisons = []
    for key, label in (
        ("wait_change_2019_2024", "Planned operation waiting time"),
        ("ed_change_2019_2024", "Emergency care completed within four hours"),
        ("icu_acute_change", "Intensive care occupancy change during the acute phase"),
        ("readmission_change_2019_2024", "Emergency readmissions within thirty days"),
    ):
        nigeria_value = float(scores.loc[nigeria, key])
        stable_average = float(scores.loc[stable, key].mean())
        stable_comparisons.append(
            {
                "measure": label,
                "nigeria_change": _rounded(nigeria_value),
                "stable_group_average_change": _rounded(stable_average),
                "difference_from_stable_group": _rounded(nigeria_value - stable_average),
            }
        )
    facts["nigeria"]["measures_to_track"] = sorted(
        stable_comparisons,
        key=lambda item: abs(item["difference_from_stable_group"]),
        reverse=True,
    )

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    scores.reset_index().to_csv(EXPORT_DIR / "country_metrics.csv", index=False, encoding="utf-8-sig")
    performance.groupby(["country_name", "year"], as_index=False).mean(numeric_only=True).to_csv(
        EXPORT_DIR / "country_year_metrics.csv", index=False, encoding="utf-8-sig"
    )
    workforce_all.reset_index().to_csv(
        EXPORT_DIR / "workforce_yearly_metrics.csv", index=False, encoding="utf-8-sig"
    )
    pd.DataFrame(yearly_indicator_export).to_csv(
        EXPORT_DIR / "nigeria_yearly_indicators.csv", index=False, encoding="utf-8-sig"
    )
    for filename, export in supply_exports.items():
        export.to_csv(EXPORT_DIR / filename, index=False, encoding="utf-8-sig")
    FACTS_PATH.write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return facts


if __name__ == "__main__":
    result = compute_facts()
    print(f"Wrote {FACTS_PATH} and exports to {EXPORT_DIR}")
    print(
        f"Nigeria strain rank: {result['nigeria']['strain_rank']} of "
        f"{result['nigeria']['strain_rank_total']}"
    )
