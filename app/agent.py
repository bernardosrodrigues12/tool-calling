import json
import logging
import time
from typing import Callable
from pathlib import Path

from app.tools.tool_cost import TOOL_SCHEMA as COST_SCHEMA, get_model_cost
from app.tools.tool_usage import TOOL_SCHEMA as USAGE_SCHEMA, get_model_usage

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "agent.log"

logger = logging.getLogger("agent")

MAX_ITERATIONS = 5

TOOLS: dict[str, Callable[[dict], dict]] = {
    "get_model_cost": get_model_cost,
    "get_model_usage": get_model_usage    
} 

TOOL_SCHEMAS = [COST_SCHEMA, USAGE_SCHEMA]


def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    for name in ("agent", "tool_usage"):
        logger = logging.getLogger(name)
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)

def execute_tool(name: str, arguments: dict) -> dict:
    func = TOOLS.get(name)
    if func is None:
        logger.warning(json.dumps({"tool": name, "error": "unknown_tool"}))
        return {"error": "unknown_tool", "field": "name"}

    start = time.perf_counter()
    try:
        result = func(arguments)
    except Exception:
        logger.exception("tool %s raised", name)
        return {"error": "tool_failed", "field": name}

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    logger.info(json.dumps({
        "tool": name,
        "arguments": arguments,
        "result": result,
        "elapsed_ms": elapsed_ms    
    }))

    return result


def run_agent(user_message: str, call_model: Callable[[list, list], dict]) -> dict:
    messages = [{"role": "user", "content": user_message}]

    for _ in range(MAX_ITERATIONS):
        response = call_model(messages, TOOL_SCHEMAS)

        if response["type"] == "text":
            return {"success": True, "answer": response["text"], "messages": messages}
        if response.get("raw") is not None:
            messages.append({"role": "model_raw", "content": response["raw"]})

        result = execute_tool(response["name"], response["arguments"])
        messages.append({
                            "role": "tool_result",
                            "name": response["name"],
                            "arguments": response["arguments"],
                            "result": result
                        })

    logger.warning(json.dumps({"error": "max_iterations", "limit": MAX_ITERATIONS}))
    return {"error": "max_iterations", "field": "loop"}