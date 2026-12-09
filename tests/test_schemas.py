from formalpilot.agent.schemas import FormalResult


def test_formal_result_defaults():
    result = FormalResult(status="UNKNOWN", summary="Not run")
    assert result.limitations == []
