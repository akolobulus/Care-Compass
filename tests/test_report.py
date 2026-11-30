import json
from pathlib import Path

from backend.report import build_executive_report


ROOT = Path(__file__).resolve().parents[1]


def test_yearly_indicators_cover_nigeria_and_both_comparison_groups():
    facts = json.loads((ROOT / "facts.json").read_text(encoding="utf-8"))
    indicators = facts["nigeria"]["yearly_indicators"]

    assert len(indicators) >= 15
    for indicator in indicators.values():
        assert len(indicator["nigeria"]) == len(facts["period"]["years"])
        assert len(indicator["peer_average"]) == len(facts["period"]["years"])
        assert len(indicator["stable_group_average"]) == len(facts["period"]["years"])
        assert indicator["source_files"]


def test_executive_report_covers_all_requested_topics_and_trends():
    facts = json.loads((ROOT / "facts.json").read_text(encoding="utf-8"))
    report = build_executive_report(facts)
    text = "\n".join(report.values())

    assert {
        "Executive assessment",
        "What happened",
        "Nigeria's measured performance",
        "Capacity and hospital resources",
        "Workforce and spending",
        "Health outcomes and recorded disease",
        "Who stayed stable",
        "What Nigeria was doing",
        "What went right",
        "What went wrong",
        "What to move toward",
        "Historical shipment and delivery evidence",
        "Demand scenario: what it can and cannot show",
        "Responsible resource use (SDG 12)",
        "What the data cannot tell us",
        "Method and sources",
    }.issubset(report)
    assert len(text.split()) > 800
    assert f"Nigeria ranked {facts['nigeria']['strain_rank']} of {facts['nigeria']['strain_rank_total']}" in text
    assert "do not establish why the measures changed" in text
    assert "these shipment records cover" in report["Historical shipment and delivery evidence"]
    assert "unit is not supplied" in report["Demand scenario: what it can and cannot show"]
    assert "not direct measures of avoidable care" in report["Responsible resource use (SDG 12)"]
    assert facts["notice"] in text
