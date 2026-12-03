from app.tools.tool_cost import get_model_cost


def test_valid_call():
    result = get_model_cost({"model": "gemini-3.5-flash", "tokens": 1000})
    assert result["success"] is True


def test_missing_required_field():
    result = get_model_cost({"tokens": 1000})
    assert result == {"error": "missing_field", "field": "model"}


def test_wrong_type():
    result = get_model_cost({"model": "gemini-3.5-flash", "tokens": "thousand"})
    assert result == {"error": "invalid_type", "field": "tokens"}


def test_value_out_of_range():
    result = get_model_cost({"model": "gemini-3.5-flash", "tokens": 0})
    assert result == {"error": "out_of_range", "field": "tokens"}


def test_unknown_option():
    result = get_model_cost({"model": "gemini-6.7-flash-lite", "tokens": 1000})
    assert result == {"error": "invalid_option", "field": "model"}


def test_success_returns_cost():
    result = get_model_cost({"model": "gemini-3.5-flash-lite", "tokens": 100_000})
    assert result["success"] is True
    assert result["cost_usd"] == 0.2


def test_value_above_upper_bound():
    result = get_model_cost({"model": "gemini-3.5-flash-lite", "tokens": 500_000})
    assert result == {"error": "out_of_range", "field": "tokens"}