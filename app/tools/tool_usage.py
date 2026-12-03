import csv
from pathlib import Path
from typing import get_args

from pydantic import BaseModel, ValidationError

from app.tools.tool_cost import ERROR_CODES, ModelName

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_FILE = PROJECT_ROOT / "data" / "cost.csv"
SUCCESS_STATUS = "ok"  

TOOL_SCHEMA = {
    "name": "get_model_usage",
    "description": (
        "Retorna o histórico de uso de um modelo Gemini registrado em chamadas anteriores: "
        "número de chamadas, custo médio, latência média e taxa de erro. "
        "Use quando o usuário perguntar sobre o desempenho ou o custo real de um modelo."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "model": {"type": "string", "enum": list(get_args(ModelName))},
        },
        "required": ["model"],
    },
}


class GetModelUsageArgs(BaseModel):
    model: ModelName


def validate_arguments(data: dict) -> tuple[GetModelUsageArgs | None, dict | None]:
    try:
        return GetModelUsageArgs(**data), None
    except ValidationError as exc:
        first = exc.errors()[0]
        field = str(first["loc"][0]) if first["loc"] else "unknown"
        code = ERROR_CODES.get(first["type"], "invalid_argument")
        return None, {"error": code, "field": field}


def get_model_usage(arguments: dict, data_file: Path = DATA_FILE) -> dict:
    args, error = validate_arguments(arguments)
    if error:
        return error

    try:
        with data_file.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["model"] == args.model]

        if not rows:
            return {"error": "no_data", "field": "model"}

        ok_rows = [r for r in rows if r["status"] == SUCCESS_STATUS]
        calls = len(rows)
        error_rate = round((calls - len(ok_rows)) / calls, 4)

        costs = [float(r["costUsd"]) for r in ok_rows if r["costUsd"]]
        latencies = [float(r["latencyMs"]) for r in ok_rows if r["latencyMs"]]

        avg_cost = round(sum(costs) / len(costs), 6) if costs else None
        avg_latency = round(sum(latencies) / len(latencies), 1) if latencies else None

    except (OSError, ValueError, KeyError, csv.Error):
        return {"error": "data_unavailable", "field": "data"}

    return {
        "success": True,
        "model": args.model,
        "calls": calls,
        "avg_cost_usd": avg_cost,
        "avg_latency_ms": avg_latency,
        "error_rate": error_rate,
    }