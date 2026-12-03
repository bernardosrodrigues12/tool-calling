import csv
from pathlib import Path

from app.tools.tool_usage import get_model_usage

FIELDNAMES = [
    "timestamp", "model", "promptTokens", "completionTokens", "thoughtTokens",
    "totalTokens", "costUsd", "latencyMs", "status", "errorCode", "errorMessage",
]


def write_csv(path: Path, rows: list[dict]) -> Path:
    """Write a test CSV with the same header as the Project 1 file."""
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in rows:
            full = {name: "" for name in FIELDNAMES}
            full.update(row)
            writer.writerow(full)
    return path


def make_row(model: str, cost: str, latency: str, status: str = "ok") -> dict:
    return {"model": model, "costUsd": cost, "latencyMs": latency, "status": status}


def test_valid_call_aggregates_ok_rows_and_counts_errors(tmp_path):
    csv_file = write_csv(tmp_path / "cost.csv", [
        make_row("gemini-3.5-flash", "0.001", "1000"),
        make_row("gemini-3.5-flash", "0.003", "2000"),
        make_row("gemini-3.5-flash", "", "500", status="error"),
    ])
    result = get_model_usage({"model": "gemini-3.5-flash"}, data_file=csv_file)
    assert result == {
        "success": True,
        "model": "gemini-3.5-flash",
        "calls": 3,
        "avg_cost_usd": 0.002,
        "avg_latency_ms": 1500.0,
        "error_rate": 0.3333,
    }


def test_error_rows_do_not_affect_averages(tmp_path):
    csv_file = write_csv(tmp_path / "cost.csv", [
        make_row("gemini-3.5-flash-lite", "0.010", "800"),
        make_row("gemini-3.5-flash-lite", "9.999", "99999", status="error"),
    ])
    result = get_model_usage({"model": "gemini-3.5-flash-lite"}, data_file=csv_file)
    assert result["avg_cost_usd"] == 0.01
    assert result["avg_latency_ms"] == 800.0
    assert result["error_rate"] == 0.5


def test_only_error_rows_returns_null_averages(tmp_path):
    csv_file = write_csv(tmp_path / "cost.csv", [
        make_row("gemini-3.5-flash", "", "", status="error"),
    ])
    result = get_model_usage({"model": "gemini-3.5-flash"}, data_file=csv_file)
    assert result["calls"] == 1
    assert result["avg_cost_usd"] is None
    assert result["avg_latency_ms"] is None
    assert result["error_rate"] == 1.0


def test_model_without_rows_returns_no_data(tmp_path):
    csv_file = write_csv(tmp_path / "cost.csv", [
        make_row("gemini-3.5-flash", "0.001", "1000"),
    ])
    result = get_model_usage({"model": "gemini-3.5-flash-lite"}, data_file=csv_file)
    assert result == {"error": "no_data", "field": "model"}


def test_missing_file_returns_data_unavailable(tmp_path):
    result = get_model_usage({"model": "gemini-3.5-flash"}, data_file=tmp_path / "missing.csv")
    assert result == {"error": "data_unavailable", "field": "data"}


def test_missing_required_field():
    result = get_model_usage({})
    assert result == {"error": "missing_field", "field": "model"}


def test_unknown_option(tmp_path):
    result = get_model_usage({"model": "gemini-6.7-flash-lite"}, data_file=tmp_path / "cost.csv")
    assert result == {"error": "invalid_option", "field": "model"}