import json
from io import BytesIO
from urllib.error import HTTPError

import pytest

import backend.chat as chat
from backend.chat import POLICY_RESPONSE, answer_question


@pytest.fixture(autouse=True)
def prevent_live_groq_calls(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")


def test_nigeria_rank_answer_reads_computed_facts():
    result = answer_question("Where did Nigeria rank?")
    assert "27 of 32" in result.text
    assert "nigeria" in result.sections


def test_generic_nigeria_question_returns_a_multi_measure_summary():
    result = answer_question("How did Nigeria perform overall?")

    assert "planned operation waiting time" in result.text
    assert "emergency care" in result.text
    assert "ranked" not in result.text


def test_stable_country_question_is_not_routed_to_nigeria_rank():
    result = answer_question("Which countries stayed stable?")

    assert "New Zealand" in result.text
    assert "ranked 27 of 32" not in result.text
    assert "stable_countries" in result.sections


def test_worst_country_question_returns_the_highest_strain_group():
    result = answer_question("Which countries had the worst strain?")

    assert "Rwanda" in result.text
    assert "Egypt" in result.text
    assert "ranked 27 of 32" not in result.text


def test_why_question_does_not_infer_a_cause():
    result = answer_question("Why did Nigeria's emergency access change?")

    assert "cannot establish why" in result.text
    assert "policy or intervention records" in result.text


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


def test_groq_uses_only_matched_facts_and_returns_a_useful_answer(monkeypatch):
    class MockResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "Nigeria's waiting time changed over the period compared with its peers."}}]}
            ).encode()

    def mock_urlopen(request, timeout):
        assert request.full_url == "https://api.groq.com/openai/v1/chat/completions"
        assert request.get_header("Authorization") == "Bearer test-key"
        payload = json.loads(request.data)
        assert payload["model"] == "openai/gpt-oss-120b"
        provided_facts = json.loads(payload["messages"][1]["content"])["facts"]
        assert set(provided_facts) == {"nigeria"}
        assert "country_scores" not in provided_facts
        assert timeout == 30
        return MockResponse()

    monkeypatch.delenv("GROQ_MODEL", raising=False)
    monkeypatch.setattr(chat, "urlopen", mock_urlopen)
    result = answer_question(
        "How did planned waits change for Nigeria?",
        api_key="test-key",
    )

    assert "waiting time changed over the period" in result.text
    assert result.provider == "Groq (openai/gpt-oss-120b) using computed facts"


def test_groq_answer_with_unmatched_figures_is_replaced_by_computed_answer(monkeypatch):
    class MockResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "Nigeria ranked 999 of 999."}}]}
            ).encode()

    monkeypatch.setattr(chat, "urlopen", lambda *_args, **_kwargs: MockResponse())
    result = answer_question("Where did Nigeria rank?", api_key="test-key")

    assert "27 of 32" in result.text
    assert result.provider == "Computed facts (Groq response not used)"


def test_groq_403_shows_permission_guidance_without_leaking_the_key(monkeypatch):
    api_key = "test-secret-key"
    response_body = json.dumps(
        {"error": {"message": f"Permission denied for {api_key}"}}
    ).encode()
    error = HTTPError(
        "https://api.groq.com/openai/v1/chat/completions",
        403,
        "Forbidden",
        {},
        BytesIO(response_body),
    )

    def raise_http_error(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(chat, "urlopen", raise_http_error)
    with pytest.raises(RuntimeError) as raised:
        answer_question("Where did Nigeria rank?", api_key=api_key)

    assert "HTTP 403" in str(raised.value)
    assert "permitted to use the configured model" in str(raised.value)
    assert "[redacted]" in str(raised.value)
    assert api_key not in str(raised.value)
