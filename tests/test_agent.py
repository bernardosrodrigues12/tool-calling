import logging

from app.agent import MAX_ITERATIONS, TOOLS, run_agent


def scripted_model(responses):
    queue = list(responses)

    def call_model(messages, tools):
        return queue.pop(0)

    return call_model


def test_text_response_ends_loop():
    model = scripted_model([{"type": "text", "text": "Done"}])
    result = run_agent("hi", model)
    assert result["success"] is True
    assert result["answer"] == "Done"


def test_tool_call_result_is_sent_back_to_model():
    model = scripted_model([
        {"type": "tool_call", "name": "get_model_cost",
        "arguments": {"model": "gemini-3.5-flash", "tokens": 1000}},
        {"type": "text", "text": "Costs about $0.002"},
    ])
    result = run_agent("how much?", model)
    tool_results = [m for m in result["messages"] if m["role"] == "tool_result"]
    assert tool_results[0]["result"]["success"] is True
    assert result["answer"] == "Costs about $0.002"


def test_invalid_arguments_are_returned_to_model():
    model = scripted_model([
        {"type": "tool_call", "name": "get_model_cost",
         "arguments": {"model": "gemini-3.5-flash", "tokens": "thousand"}},
        {"type": "text", "text": "ok"},
    ])
    result = run_agent("x", model)
    tool_results = [m for m in result["messages"] if m["role"] == "tool_result"]
    assert tool_results[0]["result"] == {"error": "invalid_type", "field": "tokens"}


def test_unknown_tool_returns_error():
    model = scripted_model([
        {"type": "tool_call", "name": "delete_everything", "arguments": {}},
        {"type": "text", "text": "ok"},
    ])
    result = run_agent("x", model)
    tool_results = [m for m in result["messages"] if m["role"] == "tool_result"]
    assert tool_results[0]["result"] == {"error": "unknown_tool", "field": "name"}


def test_loop_stops_at_max_iterations():
    def always_calls_tool(messages, tools):
        return {"type": "tool_call", "name": "get_model_cost",
                "arguments": {"model": "gemini-3.5-flash", "tokens": 1}}

    result = run_agent("x", always_calls_tool)
    assert result == {"error": "max_iterations", "field": "loop"}


def test_tool_exception_is_logged_and_loop_continues(monkeypatch, caplog):
    def broken(arguments):
        raise RuntimeError("disk on fire")

    monkeypatch.setitem(TOOLS, "get_model_cost", broken)
    model = scripted_model([
        {"type": "tool_call", "name": "get_model_cost",
         "arguments": {"model": "gemini-3.5-flash", "tokens": 1}},
        {"type": "text", "text": "ok"},
    ])
    with caplog.at_level(logging.ERROR, logger="agent"):
        result = run_agent("x", model)

    tool_results = [m for m in result["messages"] if m["role"] == "tool_result"]
    assert tool_results[0]["result"] == {"error": "tool_failed", "field": "get_model_cost"}
    assert "disk on fire" in caplog.text