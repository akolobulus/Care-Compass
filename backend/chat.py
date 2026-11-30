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
    "You explain health-system data to non-technical government readers. Use only the facts provided. "
    "Quote numbers exactly as given. If the facts do not answer the question, say so and name the data "
    "that would be needed. Never state what a country did as policy unless the facts include a policy "
    "record. Never claim causation. Keep answers under 150 words. End with the facts section used."
)
TOPICS = {
    "nigeria": {
        "keywords": {
            "nigeria", "rank", "stable", "strain", "peer", "peers", "waiting", "wait",
            "emergency", "icu", "right", "wrong", "improved", "worsened",
        },
        "sections": ["nigeria", "country_scores", "stable_countries", "strained_countries"],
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
    if "new zealand" in question.lower() or policy_action or funding_decision:
        return ["policy_records_not_available", "nigeria", "country_scores"]
    matched = []
    for topic in TOPICS.values():
        if words & topic["keywords"]:
            for section in topic["sections"]:
                if section in facts and section not in matched:
                    matched.append(section)
    return matched


def _plain_sentences(sections: list[str], matched: dict[str, Any], question: str) -> str:
    if sections == ["policy_records_not_available", "nigeria", "country_scores"]:
        return POLICY_RESPONSE
    words = set(re.findall(r"[a-z0-9]+", question.lower()))
    supply_terms = {
        "supply", "shipment", "shipments", "delivery", "deliveries", "late", "medicine",
        "medicines", "stock", "stocks", "procurement", "waste", "emissions", "demand", "freight",
    }
    if "supply_chain" in matched and words & supply_terms:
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
                indicator = matched["nigeria"]["yearly_indicators"][key]
                return describe_indicator(indicator, matched["period"]["years"])
        country_count = matched["nigeria"]["strain_rank_total"]
        return (
            f"Nigeria ranked {matched['nigeria']['strain_rank']} of {country_count} on the relative strain score. "
            f"The measure runs from {matched['period']['first_year']} through "
            f"{matched['period']['last_year']} in simulated training data."
        )
    if "stable_countries" in matched:
        names = ", ".join(matched["stable_countries"])
        return f"The countries with the lowest relative strain scores were {names}."
    if "strained_countries" in matched:
        names = ", ".join(matched["strained_countries"])
        return f"The countries with the highest relative strain scores were {names}."
    if "workforce" in matched:
        workforce = matched["workforce"]
        peak = workforce["burnout_peak"]
        vacancy_peak = workforce["vacancy_peak"]
        return (
            f"The staff burnout score was highest in {peak['year']} at {peak['value']}. "
            f"The vacancy rate was highest in {vacancy_peak['year']} at {vacancy_peak['value']} percent. "
            f"The association between vacancies and burnout was {workforce['vacancy_burnout_correlation']}."
        )
    if "united_kingdom_spending" in matched:
        comparison = matched["united_kingdom_spending"]
        if comparison["below_eu_average_every_year"]:
            return "United Kingdom health spending per person was below the European Union average in every year shown."
    if "disease" in matched:
        caveats = matched["disease"]["caveats"]
        return (
            "The available measures are recorded heart and circulation conditions, age-adjusted adult diabetes, "
            "and recorded new cancer diagnoses. " + " ".join(caveats.values())
        )
    if "model" in matched:
        if matched["model"]:
            model = matched["model"]
            return (
                f"{model['label']} Its average error was {model['association_model_mae_weeks']} weeks "
                f"when tested on countries the model had not seen. "
                f"Always guessing the training average waiting time had an error of "
                f"{model['always_average_mae_weeks']} weeks. The model score was {model['r_squared']}."
            )
        return "Model results are not available. The model must be trained before its validation results can be reported."
    if "method" in matched:
        return f"{matched['method']['association_caution']} {matched.get('notice', '')}".strip()
    if not sections:
        return (
            "The available facts do not answer that question. The data needed depends on the topic; "
            "for policy questions, separate official policy records are required."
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


def _ask_model(question: str, facts: dict[str, Any], sections: list[str]) -> str:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return ""
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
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
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(f"The configured language model could not answer: {error}") from error
    try:
        answer = result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as error:
        raise RuntimeError("The configured language model returned an unexpected response.") from error
    if not answer:
        raise RuntimeError("The configured language model returned an empty answer.")
    if len(answer.split()) > 150:
        return ""
    answer_numbers = set(re.findall(r"\d+(?:\.\d+)?", answer))
    if not answer_numbers.issubset(_numeric_tokens(facts)):
        return ""
    return f"{answer}\n\nFacts section used: {', '.join(sections)}"


def answer_question(question: str, facts: dict[str, Any] | None = None) -> ChatAnswer:
    facts = facts if facts is not None else load_facts()
    sections = _match_sections(question, facts)
    matched_facts = {section: facts[section] for section in sections if section in facts}
    if "policy_records_not_available" in sections:
        text = POLICY_RESPONSE
    else:
        load_dotenv(ROOT / ".env")
        text = _ask_model(question, matched_facts, sections) or _plain_sentences(
            sections, {**facts, **matched_facts}, question
        )
    return ChatAnswer(text=text, sections=sections, facts=matched_facts)
