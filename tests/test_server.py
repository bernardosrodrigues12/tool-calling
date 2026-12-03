from fastapi.testclient import TestClient

from app.gemini_client import ModelUnavailableError
from app.server import create_app


def scripted(responses):
    queue = list(responses)
    return lambda messages, tools: queue.pop(0)


def test_chat_returns_answer_and_tool_calls():
    model = scripted([
        {"type": "tool_call", "name": "get_model_cost",
        "arguments": {"model": "gemini-3.5-flash-lite", "tokens": 50000}},
        {"type": "text", "text": "Custa cerca de $0,10"},
    ])
    client = TestClient(create_app(model))

    r = client.post("/chat", json={"message": "quanto custa 50 mil tokens?"})

    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "Custa cerca de $0,10"
    assert body["tool_calls"][0]["name"] == "get_model_cost"
    assert body["tool_calls"][0]["arguments"]["tokens"] == 50000
    assert body["tool_calls"][0]["result"]["success"] is True


def test_chat_without_tools_returns_empty_list():
    model = scripted([{"type": "text", "text": "Olá"}])
    client = TestClient(create_app(model))

    body = client.post("/chat", json={"message": "oi"}).json()

    assert body == {"answer": "Olá", "tool_calls": []}


def test_empty_message_is_rejected():
    client = TestClient(create_app(scripted([])))
    r = client.post("/chat", json={"message": ""})
    assert r.status_code == 422


def test_model_unavailable_returns_503_with_user_message():
    def failing(messages, tools):
        raise ModelUnavailableError("boom")

    client = TestClient(create_app(failing))
    r = client.post("/chat", json={"message": "x"})

    assert r.status_code == 503
    assert "Tente novamente" in r.json()["detail"]