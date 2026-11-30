"""Build a plain-English executive report from calculated dashboard facts."""

from __future__ import annotations

from typing import Any


PERFORMANCE_INDICATORS = (
    "planned_wait_weeks",
    "emergency_within_four_hours_pct",
    "intensive_care_occupancy_pct",
    "emergency_readmissions_pct",
)
CAPACITY_INDICATORS = (
    "hospital_beds_per_1000",
    "average_hospital_stay_days",
)
RESOURCE_INDICATORS = (
    "health_spending_per_person",
    "doctors_per_1000",
    "nurses_per_1000",
    "vacant_clinical_posts_pct",
    "staff_burnout_score",
)
HEALTH_INDICATORS = (
    "excess_deaths_per_100k",
    "all_cause_death_rate",
    "recorded_heart_and_circulation_conditions",
    "age_adjusted_adult_diabetes",
    "recorded_new_cancer_diagnoses",
    "respiratory_illness_consultations",
)


def _series_map(rows: list[dict[str, Any]]) -> dict[int, float]:
    return {int(row["year"]): float(row["value"]) for row in rows}


def _precision(unit: str) -> int:
    return 2 if "thousand people" in unit else 1


def _number(value: float, unit: str) -> str:
    digits = _precision(unit)
    while value and round(value, digits) == 0 and digits < 4:
        digits += 1
    return f"{value:,.{digits}f}"


def _change_unit(unit: str) -> str:
    return "percentage points" if unit == "percent" else unit


def describe_indicator(indicator: dict[str, Any], years: list[int]) -> str:
    nigeria = _series_map(indicator["nigeria"])
    peers = _series_map(indicator["peer_average"])
    first_year, last_year = years[0], years[-1]
    start, end = nigeria[first_year], nigeria[last_year]
    peer_start, peer_end = peers[first_year], peers[last_year]
    change = end - start
    change_word = "increased" if change > 0 else "decreased" if change < 0 else "did not change"
    peak_year = max(nigeria, key=nigeria.get)
    low_year = min(nigeria, key=nigeria.get)
    gap = end - peer_end
    gap_phrase = (
        f"{_number(abs(gap), _change_unit(indicator['unit']))} above"
        if gap > 0
        else f"{_number(abs(gap), _change_unit(indicator['unit']))} below"
        if gap < 0
        else "equal to"
    )
    return (
        f"Nigeria's {indicator['label'].lower()} moved from "
        f"{_number(start, indicator['unit'])} {indicator['unit']} in {first_year} to "
        f"{_number(end, indicator['unit'])} {indicator['unit']} in {last_year}; it "
        f"{change_word} by {_number(abs(change), _change_unit(indicator['unit']))} "
        f"{_change_unit(indicator['unit'])}. "
        f"It was highest in {peak_year} at {_number(nigeria[peak_year], indicator['unit'])} "
        f"and lowest in {low_year} at {_number(nigeria[low_year], indicator['unit'])}. "
        f"The peer average moved from {_number(peer_start, indicator['unit'])} to "
        f"{_number(peer_end, indicator['unit'])}; Nigeria's latest value was {gap_phrase} "
        f"the peer average."
    )


def _comparison_items(rows: list[dict[str, Any]]) -> str:
    return "\n".join(
        f"- {row['measure']}: Nigeria changed {row['nigeria_change']:+.1f}; "
        f"the peer average changed {row['peer_average_change']:+.1f}. "
        f"This was {row['assessment']} relative to peers."
        for row in rows
    ) or "- No measure in this comparison set moved more favourably or less favourably than peers."


def build_executive_report(facts: dict[str, Any]) -> dict[str, str]:
    nigeria = facts["nigeria"]
    comparisons = nigeria["comparisons"]
    indicators = nigeria["yearly_indicators"]
    years = facts["period"]["years"]
    workforce = facts["workforce"]
    acute_country = max(facts["country_scores"], key=lambda row: row["icu_acute_change"])
    wait = indicators["planned_wait_weeks"]
    emergency = indicators["emergency_within_four_hours_pct"]
    burnout = indicators["staff_burnout_score"]
    vacancy = indicators["vacant_clinical_posts_pct"]
    beds = indicators["hospital_beds_per_1000"]
    latest = years[-1]
    wait_values = _series_map(wait["nigeria"])
    emergency_values = _series_map(emergency["nigeria"])
    burnout_values = _series_map(burnout["nigeria"])
    vacancy_values = _series_map(vacancy["nigeria"])
    beds_values = _series_map(beds["nigeria"])
    acute = comparisons["icu_acute_change"]
    wait_change = comparisons["wait_change_2019_2024"]
    emergency_change = comparisons["ed_change_2019_2024"]
    readmission_change = comparisons["readmission_change_2019_2024"]
    nigeria_workforce_peak = max(workforce["nigeria_by_year"], key=lambda row: row["burnout_index"])
    vacancy_peak = max(workforce["nigeria_by_year"], key=lambda row: row["vacancy_rate_pct"])
    stable_names = ", ".join(facts["stable_countries"])

    assessment = "\n".join(
        [
            f"- Nigeria ranked {nigeria['strain_rank']} of {nigeria['strain_rank_total']} "
            "countries on the combined relative-strain measure. This is a comparison within "
            "this simulated dataset, not an absolute health-system rating.",
            f"- Intensive-care occupancy increased by {acute['nigeria']:.1f} percentage points "
            f"from the pre-pandemic comparison period to the acute phase. Nigeria ranked "
            f"{nigeria['icu_acute_rank']} of {nigeria['icu_acute_rank_total']} for the size of "
            f"that increase; {acute_country['country']} had the largest at "
            f"{acute_country['icu_acute_change']:.1f} points.",
            f"- Planned waiting time rose by {wait_change['nigeria']:.1f} weeks from 2019 to "
            f"{latest}, then eased from its annual high of {_number(max(wait_values.values()), wait['unit'])} "
            f"in {max(wait_values, key=wait_values.get)}. The total increase was slightly smaller "
            f"than the peer average increase of {wait_change['peer_average']:.1f} weeks.",
            f"- Emergency care completed within four hours fell by "
            f"{abs(emergency_change['nigeria']):.1f} percentage points from 2019 to {latest}; "
            "the yearly series shows a low followed by a partial recovery. The overall change "
            f"was close to the peer change of {emergency_change['peer_average']:.1f} points.",
            f"- Emergency readmissions changed by {readmission_change['nigeria']:+.1f} points, "
            f"compared with {readmission_change['peer_average']:+.1f} points for peers. "
            f"Nigeria's workforce vacancy rate peaked at {vacancy_peak['vacancy_rate_pct']:.1f}% "
            f"in {vacancy_peak['year']} and was {vacancy_values[latest]:.1f}% in {latest}.",
            f"- The wider picture is mixed: average hospital-bed availability moved from "
            f"{_number(beds_values[years[0]], beds['unit'])} to "
            f"{_number(beds_values[latest], beds['unit'])} beds per thousand people, while "
            "recorded disease and death measures follow distinct trends described below.",
        ]
    )

    performance_detail = "\n\n".join(
        describe_indicator(indicators[key], years) for key in PERFORMANCE_INDICATORS
    )
    capacity_detail = "\n\n".join(
        describe_indicator(indicators[key], years) for key in CAPACITY_INDICATORS
    )
    resource_detail = "\n\n".join(
        describe_indicator(indicators[key], years) for key in RESOURCE_INDICATORS
    )
    health_detail = "\n\n".join(
        describe_indicator(indicators[key], years) for key in HEALTH_INDICATORS
    )

    comparison_years = f"{years[0]} to {latest}"
    observations = (
        f"During {years[0]}–{latest}, planned waiting time reached its annual high in "
        f"{max(wait_values, key=wait_values.get)} and was lower by {latest}, but the "
        f"{latest} value remained {_number(wait_values[latest] - wait_values[years[1]], wait['unit'])} "
        f"weeks above {years[1]}. Emergency access reached its annual low in "
        f"{min(emergency_values, key=emergency_values.get)} and then improved by "
        f"{_number(emergency_values[latest] - min(emergency_values.values()), 'percent')} "
        f"percentage points by {latest}. Intensive-care occupancy was elevated in the acute "
        "pandemic period and later moved back toward its earlier annual levels. These are "
        "observed sequences; they do not establish why the measures changed."
    )
    measured_context = (
        f"The workforce survey shows Nigeria's burnout score highest in "
        f"{nigeria_workforce_peak['year']} at {nigeria_workforce_peak['burnout_index']:.1f}, "
        f"then at {burnout_values[latest]:.1f} in {latest}. Across all regions, burnout peaked "
        f"in {workforce['burnout_peak']['year']} at {workforce['burnout_peak']['value']:.1f}; "
        f"vacancies peaked in {workforce['vacancy_peak']['year']} at "
        f"{workforce['vacancy_peak']['value']:.1f}%. Vacancy and burnout were associated "
        f"(r = {workforce['vacancy_burnout_correlation']:.2f}) across region-years, but this "
        "does not show that one caused the other."
    )
    stable_context = (
        f"The countries with the lowest relative strain scores were {stable_names}. "
        "They provide a comparison group, not a proven template or a set of policy choices. "
        "Their measured conditions differ across resources, access and outcomes."
    )
    gap_lines = "\n".join(
        f"- {item['measure']}: Nigeria was "
        f"{_number(abs(item['difference']), _change_unit(item['unit']))} "
        f"{_change_unit(item['unit'])} "
        f"{'higher' if item['difference'] > 0 else 'lower'} than the stable-country average "
        f"({_number(item['nigeria'], item['unit'])} compared with "
        f"{_number(item['stable_group_average'], item['unit'])})."
        for item in nigeria["stable_group_gaps"][:5]
    )
    track_context = (
        f"The largest current differences from the stable-country averages ({latest}):\n{gap_lines}\n\n"
        "The gaps are ranked after accounting for how much countries differ overall; they are "
        "not ideal target values. Use the yearly charts and peer comparisons to review planned "
        "waiting time, emergency access, intensive-care occupancy, readmissions, vacant posts, "
        "staff burnout, bed availability, and mortality and disease measures. Review both the "
        "current level and its direction over time. An improving change does not necessarily "
        "mean the current level is favourable. These are questions for follow-up, not policy prescriptions."
    )
    supply = facts["supply_chain"]
    shipments = supply["historical_shipments"]
    nigeria_shipments = shipments["nigeria"]
    annual_delivery = min(
        shipments["by_year"], key=lambda row: row["on_or_before_schedule_pct"]
    )
    mode_rows = [
        row for row in shipments["by_shipment_mode"]
        if row["shipment mode"] != "(not recorded)"
    ]
    best_mode = max(mode_rows, key=lambda row: row["on_or_before_schedule_pct"])
    lowest_mode = min(mode_rows, key=lambda row: row["on_or_before_schedule_pct"])
    freight_missing = shipments["record_count"] - shipments["freight_cost_reported_count"]
    shipment_context = (
        f"The separate historical shipment file contains {shipments['record_count']:,} dated "
        f"shipment lines across {shipments['country_count']} countries from "
        f"{shipments['period']['first_year']} to {shipments['period']['last_year']}. "
        f"{shipments['on_or_before_schedule_pct']:.1f}% arrived on or before the scheduled date; "
        f"{shipments['late_pct']:.1f}% arrived late. The median difference from schedule was "
        f"{shipments['median_days_from_schedule']:.0f} days. These are line-level delivery records, "
        "not proof that supplies were available at a facility when patients needed them.\n\n"
        f"Nigeria has {nigeria_shipments['record_count']:,} dated lines in the same historical file; "
        f"{nigeria_shipments['on_or_before_schedule_pct']:.1f}% arrived on or before schedule, "
        f"compared with {shipments['on_or_before_schedule_pct']:.1f}% across all included countries. "
        f"Across recorded years, the lowest on-or-before-schedule share was "
        f"{annual_delivery['on_or_before_schedule_pct']:.1f}% in {annual_delivery['year']}; "
        "the number of records differs by year, so this is a descriptive pattern rather than a trend "
        "adjusted for changing shipment mix. Delivery shares also differed by shipment mode: "
        f"{best_mode['shipment mode']} was {best_mode['on_or_before_schedule_pct']:.1f}% and "
        f"{lowest_mode['shipment mode']} was {lowest_mode['on_or_before_schedule_pct']:.1f}%. "
        "This is an association in the recorded lines, not evidence that the mode caused the difference.\n\n"
        f"Freight cost is recorded for {shipments['freight_cost_reported_pct']:.1f}% of lines "
        f"({shipments['freight_cost_reported_count']:,} of {shipments['record_count']:,}); "
        f"the recorded amounts sum to ${shipments['freight_cost_sum_reported_usd']:,.2f}. "
        f"The other {freight_missing:,} lines have no freight value, so that sum is incomplete. "
        "The file's dollar amounts are historical and have not been adjusted for inflation. "
        f"The health panel covers {facts['period']['first_year']}–{facts['period']['last_year']}; "
        f"these shipment records cover {shipments['period']['first_year']}–"
        f"{shipments['period']['last_year']}, so the two sources are not joined."
    )
    demand = supply["demand_scenario"]
    demand_context = (
        f"A separate demand file contains {demand['record_count']:,} rows from "
        f"{demand['period']['first_year']} to {demand['period']['last_year']} and "
        f"{demand['medical_item_count']} medical-item labels. Its mean recorded demand is "
        f"{demand['average_recorded_demand']:,.1f}, but the unit is not supplied. "
        f"The file marks {demand['delayed_status_pct']:.1f}% of rows as delayed. "
        "It has no country or facility field, and its free-text item descriptions are not documented "
        "as a mapping to the medical-item labels. These rows cannot establish clinical demand, "
        "stock availability or a medicine shortage."
    )
    responsible_resource_use = "\n\n".join(
        describe_indicator(indicators[key], years)
        for key in (
            "average_hospital_stay_days",
            "emergency_readmissions_pct",
            "intensive_care_occupancy_pct",
            "health_spending_per_person",
        )
    )
    responsible_resource_use += (
        "\n\nThese measures are indicators for review, not direct measures of avoidable care, "
        "waste, procurement efficiency or environmental impact. The separate historical shipment "
        f"file records {shipments['on_or_before_schedule_pct']:.1f}% of dated lines arriving on "
        "or before schedule, but it does not establish facility stock availability. The supplied "
        "files contain no facility stock, expiry, disposal, utility or emissions records."
    )
    limitations = (
        "The files contain no policy, funding-decision or intervention records, so they cannot "
        "say what Nigeria or another country chose to do. Health-system performance, workforce "
        "and spending figures are simulated and cannot be used as real-world performance evidence. "
        "The provenance of the separately supplied shipment and demand files has not been independently "
        "verified. Associations do not establish causes. "
        "Recorded cardiovascular prevalence and cancer incidence are crude all-age measures; "
        "they can reflect population age, screening and diagnosis. Diabetes prevalence is "
        "age-adjusted. All-cause mortality is crude and not age-standardised. The dataset does "
        "not explain differences in data collection, access to diagnosis or local conditions. "
        "The historical shipment records do not measure on-hand stock, stock-outs, expiry, waste, "
        "utilities or emissions, and their period does not overlap the health panel. The separate "
        "demand file has no supplied unit or geography and its item-description mapping is unclear."
    )

    model_detail = "No association-model results are available."
    if "model" in facts:
        model = facts["model"]
        error_difference = (
            model["always_average_mae_weeks"] - model["association_model_mae_weeks"]
        )
        model_detail = (
            "The association model is not a forecast for decisions. When tested on countries "
            f"it had not seen, its average error was {model['association_model_mae_weeks']:.2f} "
            f"weeks, compared with {model['always_average_mae_weeks']:.2f} weeks from always "
            f"guessing the training average. That is an error difference of {error_difference:.2f} "
            f"weeks; the model score was {model['r_squared']:.2f}."
        )

    return {
        "Executive assessment": assessment,
        "What happened": observations,
        "Nigeria's measured performance": performance_detail,
        "Capacity and hospital resources": capacity_detail,
        "Workforce and spending": resource_detail + "\n\n" + measured_context,
        "Health outcomes and recorded disease": health_detail,
        "Who stayed stable": stable_context,
        "What Nigeria was doing": (
            "The dataset records measured conditions, not government or hospital actions. "
            "It cannot identify policies adopted during these years. The results describe "
            "service performance, resources, workforce measures and recorded health outcomes only."
        ),
        "What went right": _comparison_items(nigeria["what_went_right"]),
        "What went wrong": _comparison_items(nigeria["what_went_wrong"]),
        "What to move toward": track_context,
        "Historical shipment and delivery evidence": shipment_context,
        "Demand scenario: what it can and cannot show": demand_context,
        "Responsible resource use (SDG 12)": responsible_resource_use,
        "What the data cannot tell us": limitations,
        "Association model": model_detail,
        "Method and sources": (
            f"Performance figures are annual averages from {comparison_years}; workforce "
            f"figures are annual survey averages for the same years. Peers are other "
            f"{nigeria['income_group'].lower()} countries in these files. The strain rank is "
            f"calculated from country-standardised planned-wait change, emergency-care change "
            "and intensive-care surge. Changes are comparisons, not causal estimates. "
            f"Sources: {', '.join(facts['sources'])}. {facts['notice']}"
        ),
    }
