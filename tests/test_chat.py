from backend.chat import POLICY_RESPONSE, answer_question


def test_nigeria_rank_answer_reads_computed_facts():
    result = answer_question("Where did Nigeria rank?")
    assert "27 of 32" in result.text
    assert "nigeria" in result.sections


def test_policy_question_uses_policy_records_refusal():
    result = answer_question("What policy did New Zealand adopt?")
    assert result.text == POLICY_RESPONSE
    assert "The dataset does not record policies." in result.text
    assert result.sections


def test_country_action_question_does_not_infer_what_nigeria_did():
    result = answer_question("What was Nigeria doing during the pandemic?")

    assert result.text == POLICY_RESPONSE


def test_nigeria_indicator_question_uses_yearly_facts():
    result = answer_question("How did hospital beds change in Nigeria?")

    assert "hospital beds per thousand people" in result.text
    assert "in 2018 to" in result.text
    assert "in 2024" in result.text
    assert "peer average" in result.text


def test_supply_question_uses_separate_historical_shipment_facts():
    result = answer_question("How were Nigeria's shipment deliveries?")

    assert "historical shipment file" in result.text
    assert "on or before schedule" in result.text
    assert "do not show on-hand stock" in result.text
    assert "supply_chain" in result.sections
