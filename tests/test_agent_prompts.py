from src.prompts.agents import ANALYSIS_AGENT_PROMPT, DATA_PREP_AGENT_PROMPT


def test_data_prep_prompt_marks_aggregate_requests_as_read_only_analysis() -> None:
    prompt = DATA_PREP_AGENT_PROMPT.lower()
    assert "what is the total revenue" in prompt
    assert "sum revenue" in prompt
    assert "average profit" in prompt
    assert "count the" in prompt
    assert "rows" in prompt
    assert "must not create or apply a transformation request" in prompt
    assert "should usually hand off to the analysis specialist" in prompt
    assert "read-only sql with select" in prompt
    assert "is not a transformation" in prompt


def test_analysis_prompt_keeps_aggregate_requests_on_read_only_path() -> None:
    prompt = ANALYSIS_AGENT_PROMPT.lower()
    assert "totals, counts, averages, comparisons, rankings, and trends" in prompt
    assert "must not trigger dataset-mutation confirmation" in prompt
