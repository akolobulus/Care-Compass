"""Answer dashboard questions using only computed facts."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from dotenv import load_dotenv

from backend.report import describe_indicator


ROOT = Path(__file__).resolve().parents[1]
FACTS_PATH = ROOT / "facts.json"
POLICY_RESPONSE = (
    "The dataset does not record policies. Here is what the measured numbers show. "
    "Policy records would need a separate, sourced check from official records such as WHO, "
    "OECD or the national health ministry."
)
SYSTEM_PROMPT = (
    "You explain health-system data to non-technical government readers. Answer the user's actual "
    "question using only the supplied calculated facts. Do not default to a country rank unless the "
    "question asks for rank. Quote numbers exactly as given. If the facts do not answer the question, "
    "say so and name the data that would be needed. Never state what a country did as policy unless "
    "the facts include a policy record. Never claim causation. Keep answers under 150 words. Do not "
    "repeat or invent a facts citation; the application adds it."
)
TOPICS = {
    "nigeria": {
        "keywords": {"nigeria", "nigerian"},
        "sections": ["nigeria"],
    },
    "workforce": {
        "keywords": {"workforce", "staff", "burnout", "vacancy", "vacancies", "doctor", "nurse"},
        "sections": ["workforce"],
    },
    "disease": {
        "keywords": {"disease", "cancer", "diabetes", "cardiovascular", "heart", "prevalence", "incidence"},
        "sections": ["disease"],
    },
    "spending": {
        "keywords": {"spend", "spending", "cost", "funding", "budget", "eu", "britain", "uk"},
        "sections": ["united_kingdom_spending", "country_scores"],
    },
    "stable": {
        "keywords": {"stable", "stability", "stable"},
        "sections": ["stable_countries", "country_scores", "group_traits"],
    },
    "strained": {
        "keywords": {"strained", "struggled", "strain", "worst"},
        "sections": ["strained_countries", "country_scores", "group_traits"],
    },
    "model": {
        "keywords": {"model", "forecast", "predict", "prediction"},
        "sections": ["model"],
    },
    "supply": {
        "keywords": {
            "supply", "shipment", "shipments", "delivery", "deliveries", "late",
            "medicine", "medicines", "stock", "stocks", "procurement", "waste",
            "emissions", "demand", "freight",
        },
        "sections": ["supply_chain"],
    },
    "method": {
        "keywords": {"method", "source", "sources", "data", "cause", "causation"},
        "sections": ["method", "sources", "notice"],
    },
}
NIGERIA_INDICATOR_TERMS = {
    "emergency_readmissions_pct": {"readmission", "readmissions"},
    "planned_wait_weeks": {"wait", "waiting", "backlog", "elective", "operation"},
    "emergency_within_four_hours_pct": {"emergency", "access", "ed"},
    "intensive_care_occupancy_pct": {"icu", "intensive", "occupancy"},
    "hospital_beds_per_1000": {"bed", "beds"},
    "average_hospital_stay_days": {"stay", "length"},
    "health_spending_per_person": {"spend", "spending"},
    "excess_deaths_per_100k": {"excess"},
    "all_cause_death_rate": {"mortality", "death", "deaths"},
    "recorded_heart_and_circulation_conditions": {"heart", "cardiovascular", "circulation"},
    "age_adjusted_adult_diabetes": {"diabetes"},
    "recorded_new_cancer_diagnoses": {"cancer", "diagnosis", "diagnoses"},
    "respiratory_illness_consultations": {"respiratory"},
    "doctors_per_1000": {"doctor", "doctors"},
    "nurses_per_1000": {"nurse", "nurses"},
    "vacant_clinical_posts_pct": {"vacancy", "vacancies"},
    "staff_burnout_score": {"burnout"},
}


@dataclass(frozen=True)
class ChatAnswer:
    text: str
    sections: list[str]
    facts: dict[str, Any]
    provider: str = "Computed facts"


def load_facts(path: Path = FACTS_PATH) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Computed facts were not found at {path}. Run scripts/compute_facts.py first.")
    return json.loads(path.read_text(encoding="utf-8"))


def _match_sections(question: str, facts: dict[str, Any]) -> list[str]:
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    asks_country_action = bool(
        re.search(r"\bwhat\s+(?:was|were|did)\b.*\b(?:doing|do)\b", question.lower())
        and any(
            row["country"].lower() in question.lower()
            for row in facts.get("country_scores", [])
        )
    )
    policy_action = bool(
        words
        & {
            "policy", "policies", "adopt", "adopted", "implement", "implemented",
            "intervention", "interventions",
        }
    ) or asks_country_action
    funding_decision = "funding" in words and bool(
        words & {"decision", "decisions", "received", "allocated", "allocation"}
    )
    if policy_action or funding_decision:
        return ["policy_records_not_available", "nigeria", "country_scores"]
    matched = []
    for topic in TOPICS.values():
        if words & topic["keywords"]:
            for section in topic["sections"]:
                if section in facts and section not in matched:
                    matched.append(section)
    if "stable" in words and "nigeria" not in words and "stable_countries" in facts:
        for section in ("stable_countries", "country_scores", "group_traits"):
            if section in facts and section not in matched:
                matched.append(section)
    if (
        words & {"strained", "struggled", "strain"}
        and "nigeria" not in words
        and "strained_countries" in facts
    ):
        for section in ("strained_countries", "country_scores", "group_traits"):
            if section in facts and section not in matched:
                matched.append(section)
    return matched


def _nigeria_overview(facts: dict[str, Any]) -> str:
    nigeria = facts["nigeria"]
    comparisons = nigeria["comparisons"]
    return (
        f"Across the measured comparisons in this simulated dataset, from 2019 to 2024, "
        f"Nigeria's planned operation waiting time changed by "
        f"{comparisons['wait_change_2019_2024']['nigeria']:+.1f} "
        f"weeks versus {comparisons['wait_change_2019_2024']['peer_average']:+.1f} for peers; "
        f"emergency care within four hours changed by "
        f"{comparisons['ed_change_2019_2024']['nigeria']:+.1f} points versus "
        f"{comparisons['ed_change_2019_2024']['peer_average']:+.1f}; and readmissions changed by "
        f"{comparisons['readmission_change_2019_2024']['nigeria']:+.1f} points versus "
        f"{comparisons['readmission_change_2019_2024']['peer_average']:+.1f}. "
        f"During the acute pandemic phase, intensive-care occupancy changed by "
        f"{comparisons['icu_acute_change']['nigeria']:+.1f} points. These are associations and "
        "comparisons in simulated data, not explanations of causes or policy actions."
    )


def _is_rank_question(words: set[str], question: str) -> bool:
    return bool(words & {"rank", "ranking", "position"}) or bool(
        re.search(r"\bwhere\s+(?:does|did|is|was)\s+nigeria\b", question.lower())
    )


def _plain_sentences(sections: list[str], matched: dict[str, Any], question: str) -> str:
    if "policy_records_not_available" in sections:
        return POLICY_RESPONSE
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    if words & {"why", "cause", "causes", "caused"}:
        return (
            "The measured data can show changes and associations, but it cannot establish why "
            "they happened. Answering that would need dated official policy or intervention records "
            "and local service context."
        )
    if "stable" in words and "nigeria" not in words and "stable_countries" in matched:
        return (
            "The countries with the lowest relative strain scores were "
            + ", ".join(matched["stable_countries"])
            + "."
        )
    if (
        words & {"strained", "struggled", "strain", "worst"}
        and "nigeria" not in words
        and "strained_countries" in matched
    ):
        return (
            "The countries with the highest relative strain scores were "
            + ", ".join(matched["strained_countries"])
            + "."
        )
    if "supply_chain" in matched:
        supply = matched["supply_chain"]
        shipments = supply["historical_shipments"]
        demand = supply["demand_scenario"]
        if words & {"demand"}:
            return (
                f"The separate demand file has {demand['record_count']} rows from "
                f"{demand['period']['first_year']} to {demand['period']['last_year']}, with "
                f"average recorded demand of {demand['average_recorded_demand']} in an unspecified unit. "
                "It has no country or facility field, so it cannot be tied to Nigeria or establish "
                "clinical need or stock availability."
            )
        if "nigeria" in words and shipments["nigeria"]:
            country = shipments["nigeria"]
            return (
                f"In the historical shipment file, Nigeria has {country['record_count']} dated lines "
                f"from {shipments['period']['first_year']} to {shipments['period']['last_year']}; "
                f"{country['on_or_before_schedule_pct']} percent arrived on or before schedule. "
                "These records do not show on-hand stock, stock-outs, waste or emissions and do not "
                "overlap the simulated health-panel years."
            )
        return (
            f"The historical shipment file has {shipments['record_count']} dated lines across "
            f"{shipments['country_count']} countries from {shipments['period']['first_year']} to "
            f"{shipments['period']['last_year']}; {shipments['on_or_before_schedule_pct']} percent "
            "arrived on or before schedule. Shipment lines do not measure facility stock, stock-outs, "
            "expiry, waste or emissions."
        )
    if "model" in matched:
        if not matched["model"]:
            return "Model results are not available. Run the model training script before asking about its validation results."
        model = matched["model"]
        return (
            f"{model['label']} Its average error was {model['association_model_mae_weeks']} weeks "
            f"when tested on countries the model had not seen, compared with "
            f"{model['always_average_mae_weeks']} weeks for the average baseline. "
            f"The model score was {model['r_squared']}."
        )
    if "workforce" in matched:
        workforce = matched["workforce"]
        if "nigeria" in words:
            rows = workforce["nigeria_by_year"]
            first, last = rows[0], rows[-1]
            return (
                f"For Nigeria, vacant clinical posts changed from "
                f"{first['vacancy_rate_pct']:.1f}% in {first['year']} to "
                f"{last['vacancy_rate_pct']:.1f}% in {last['year']}; the staff burnout score "
                f"changed from {first['burnout_index']:.1f} to {last['burnout_index']:.1f}. "
                f"In {last['year']}, Nigeria recorded {last['doctors_per_1000']:.2f} doctors and "
                f"{last['nurses_per_1000']:.2f} nurses and midwives per thousand people."
            )
        peak = workforce["burnout_peak"]
        vacancy_peak = workforce["vacancy_peak"]
        return (
            f"Across regions, the staff burnout score was highest in {peak['year']} at "
            f"{peak['value']}. Vacant clinical posts were highest in {vacancy_peak['year']} "
            f"at {vacancy_peak['value']} percent. Vacancy and burnout were associated "
            f"(r = {workforce['vacancy_burnout_correlation']}), but this does not show that one caused the other."
        )
    if "disease" in matched:
        if "nigeria" in words:
            indicator_key = next(
                (key for key, terms in NIGERIA_INDICATOR_TERMS.items() if words & terms),
                None,
            )
            if indicator_key:
                return describe_indicator(
                    matched["nigeria"]["yearly_indicators"][indicator_key],
                    matched["period"]["years"],
                )
        caveats = matched["disease"]["caveats"]
        return (
            "The available measures are recorded heart and circulation conditions, "
            "age-adjusted adult diabetes, and recorded new cancer diagnoses. "
            + " ".join(caveats.values())
        )
    if "united_kingdom_spending" in matched:
        comparison = matched["united_kingdom_spending"]
        if comparison["below_eu_average_every_year"]:
            return (
                "United Kingdom health spending per person was below the European Union average "
                "in every year shown."
            )
    if "nigeria" in matched and "strain_rank" in matched["nigeria"]:
        if words & {"right", "wrong", "improved", "worsened"}:
            section = "what_went_right" if words & {"right", "improved"} else "what_went_wrong"
            items = matched["nigeria"][section]
            if items:
                details = "; ".join(
                    f"{item['measure']}: Nigeria changed {item['nigeria_change']:+.1f}, "
                    f"compared with {item['peer_average_change']:+.1f} for peers"
                    for item in items
                )
                return f"Compared with peers, the measured changes were: {details}."
            return "The computed comparisons show no measures in this category."
        for key, terms in NIGERIA_INDICATOR_TERMS.items():
            if words & terms:
                return describe_indicator(
                    matched["nigeria"]["yearly_indicators"][key],
                    matched["period"]["years"],
                )
        if _is_rank_question(words, question):
            return (
                f"Nigeria ranked {matched['nigeria']['strain_rank']} of "
                f"{matched['nigeria']['strain_rank_total']} on the relative strain score. "
                "One is the lowest relative strain score."
            )
        return _nigeria_overview(matched)
    if "method" in matched:
        return f"{matched['method']['association_caution']} {matched.get('notice', '')}".strip()
    if not sections:
        return (
            "The available facts do not answer that question. For policy questions, separate "
            "official policy records are needed; for supply availability, facility stock and "
            "consumption records are needed."
        )
    return (
        "The matched facts do not contain enough detail to answer that question. "
        "More topic-specific, sourced data would be needed."
    )


def _numeric_tokens(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set().union(*(_numeric_tokens(item) for item in value.values())) if value else set()
    if isinstance(value, (list, tuple)):
        return set().union(*(_numeric_tokens(item) for item in value)) if value else set()
    if isinstance(value, (int, float)):
        return set(re.findall(r"\d+(?:\.\d+)?", str(value)))
    if isinstance(value, str):
        return set(re.findall(r"\d+(?:\.\d+)?", value))
    return set()


def _ask_groq(question: str, facts: dict[str, Any], sections: list[str], api_key: str) -> str | None:
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    {"question": question, "facts": facts, "facts_sections_used": sections},
                    ensure_ascii=False,
                ),
            },
        ],
        "temperature": 0,
    }
    request = Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        try:
            error_body = json.loads(error.read().decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            error_body = {}
        error_object = error_body.get("error") if isinstance(error_body, dict) else None
        detail = error_object.get("message", "") if isinstance(error_object, dict) else ""
        if not isinstance(detail, str):
            detail = ""
        if api_key:
            detail = detail.replace(api_key, "[redacted]")
        detail = detail[:300]
        if error.code == 401:
            guidance = "Check that GROQ_API_KEY is active and copied correctly."
        elif error.code == 403:
            guidance = (
                "Check that the Groq project and key are permitted to use the configured model "
                f"({model}); verify the model is enabled for your account."
            )
        else:
            guidance = "Check the Groq API status and request configuration."
        message = f"Groq rejected the request (HTTP {error.code}). {guidance}"
        if detail:
            message += f" Provider detail: {detail}"
        raise RuntimeError(message) from error
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Groq could not answer the question: {error}") from error
    try:
        answer = result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise RuntimeError("Groq returned an unexpected response.") from error
    if not answer:
        raise RuntimeError("Groq returned an empty answer.")
    if len(answer.split()) > 150:
        return None
    answer_numbers = set(re.findall(r"\d+(?:\.\d+)?", answer))
    if not answer_numbers.issubset(_numeric_tokens(facts)):
        return None
    return answer


def answer_question(
    question: str,
    facts: dict[str, Any] | None = None,
    api_key: str | None = None,
) -> ChatAnswer:
    facts = facts if facts is not None else load_facts()
    sections = _match_sections(question, facts)
    matched_facts = {section: facts[section] for section in sections if section in facts}
    if "policy_records_not_available" in sections:
        text = POLICY_RESPONSE
        provider = "Computed facts"
    else:
        load_dotenv(ROOT / ".env")
        api_key = api_key or os.getenv("GROQ_API_KEY")
        plain_facts = {
            **matched_facts,
            "period": facts.get("period", {}),
            "notice": facts.get("notice", ""),
        }
        plain_answer = _plain_sentences(sections, plain_facts, question)
        model_facts = {section: facts[section] for section in sections if section in facts}
        if api_key:
            model_answer = _ask_groq(question, model_facts, sections, api_key)
            if model_answer is None:
                text = plain_answer
                provider = "Computed facts (Groq response not used)"
            else:
                text = model_answer
                provider = (
                    f"Groq ({os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')}) "
                    "using computed facts"
                )
        else:
            text = plain_answer
            provider = "Computed facts (no Groq key configured)"
    return ChatAnswer(text=text, sections=sections, facts=matched_facts, provider=provider)
