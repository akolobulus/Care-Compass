import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def facts():
    return json.loads((ROOT / "facts.json").read_text(encoding="utf-8"))


def test_expected_country_comparisons(facts):
    nigeria = facts["nigeria"]
    comparison = nigeria["comparisons"]
    assert nigeria["strain_rank"] == 27
    assert nigeria["strain_rank_total"] == 32
    assert facts["stable_countries"] == [
        "New Zealand", "Finland", "Australia", "Norway", "Sweden"
    ]
    assert facts["strained_countries"][:3] == ["Rwanda", "Austria", "Egypt"]
    assert nigeria["icu_acute_rank"] == 2
    assert round(comparison["icu_acute_change"]["nigeria"], 1) == 18.4
    egypt = next(row for row in facts["country_scores"] if row["country"] == "Egypt")
    assert round(egypt["icu_acute_change"], 1) == 19.9
    assert egypt["icu_acute_change"] == max(
        row["icu_acute_change"] for row in facts["country_scores"]
    )
    assert round(comparison["wait_change_2019_2024"]["nigeria"], 1) == 2.9
    assert round(comparison["wait_change_2019_2024"]["peer_average"], 1) == 3.1
    assert round(comparison["ed_change_2019_2024"]["nigeria"], 1) == -10.1
    assert round(comparison["ed_change_2019_2024"]["peer_average"], 1) == -10.0
    assert round(comparison["readmission_change_2019_2024"]["nigeria"], 1) == -0.7
    assert round(comparison["readmission_change_2019_2024"]["peer_average"], 1) == 0.2


def test_expected_united_kingdom_and_workforce_values(facts):
    united_kingdom = next(row for row in facts["country_scores"] if row["country"] == "United Kingdom")
    assert round(united_kingdom["wait_change_2019_2024"], 1) == 7.7
    assert united_kingdom["wait_change_2019_2024"] == max(
        row["wait_change_2019_2024"] for row in facts["country_scores"]
    )
    assert facts["united_kingdom_spending"]["below_eu_average_every_year"]
    assert len(facts["united_kingdom_spending"]["yearly_comparison"]) == 7
    workforce = facts["workforce"]
    assert workforce["burnout_peak"]["year"] == 2022
    assert round(workforce["burnout_peak"]["value"], 1) == 72.3
    assert workforce["vacancy_peak"]["year"] == 2022
    assert round(workforce["vacancy_peak"]["value"], 1) == 11.1
    nigeria_2022 = next(row for row in workforce["nigeria_by_year"] if row["year"] == 2022)
    assert round(nigeria_2022["vacancy_rate_pct"], 1) == 10.5
    assert round(workforce["vacancy_burnout_correlation"], 2) == 0.58


def test_association_model_validation_metrics(facts):
    if "model" not in facts:
        pytest.skip(
            "Model metrics were not generated because Windows blocked the scikit-learn native extension."
        )
    model = facts["model"]
    assert model["fold_count"] == 4
    assert model["association_model_mae_weeks"] == pytest.approx(3.33, abs=0.25)
    assert model["always_average_mae_weeks"] == pytest.approx(3.65, abs=0.25)
    assert model["r_squared"] == pytest.approx(0.11, abs=0.12)


def test_supply_facts_keep_historical_shipments_separate_and_reconcile_sources(facts):
    supply = facts["supply_chain"]["historical_shipments"]
    versions = supply["alternate_file_validation"]

    assert supply["record_count"] == 10_324
    assert supply["period"] == {"first_year": 2006, "last_year": 2015}
    assert supply["country_count"] == 43
    assert supply["on_or_before_schedule_pct"] == pytest.approx(88.51, abs=0.01)
    assert supply["record_count"] == versions["canonical_record_count"]
    assert versions["canonical_record_count"] == versions["alternate_record_count"]
    assert versions["same_record_ids"]
    assert versions["matching_record_ids"] == versions["canonical_record_count"]
    assert versions["records_matching_selected_fields"] == versions["canonical_record_count"]
    assert supply["on_or_before_schedule_pct"] + supply["late_pct"] == pytest.approx(100, abs=0.02)
    assert supply["time_period_overlaps_health_panel"] is False
    assert supply["period"]["last_year"] < facts["period"]["first_year"]
    assert supply["nigeria"]["record_count"] > 0
    assert supply["nigeria"]["record_count"] == 1_194
    assert supply["nigeria"]["on_or_before_schedule_pct"] == pytest.approx(88.11, abs=0.01)


def test_demand_file_is_marked_unverified_and_not_geographically_joined(facts):
    demand = facts["supply_chain"]["demand_scenario"]

    assert demand["record_count"] > 0
    assert demand["recorded_demand_unit"] is None
    assert demand["geographic_fields"] == []
    assert demand["item_description_category_count"] > demand["medical_item_count"]
    assert "not measured clinical need" in demand["interpretation_note"]
