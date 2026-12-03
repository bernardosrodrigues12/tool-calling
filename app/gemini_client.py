import logging
import os
import random
import time
from typing import Callable, TypeVar

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from app.tools.tool_cost import TOOL_SCHEMA as COST_SCHEMA
from app.tools.tool_usage import TOOL_SCHEMA as USAGE_SCHEMA

load_dotenv()

logger = logging.getLogger("gemini_client")

MODEL_NAME = "gemini-3.5-flash-lite"
MAX_ATTEMPTS = 3
BASE_DELAY_S = 2.0

T = TypeVar("T")


class ModelUnavailableError(RuntimeError):
    """The model kept failing after retries. main.py turns this into a user message."""


def is_transient(exc: Exception) -> bool:
    if isinstance(exc, errors.ServerError):
        return True
    if isinstance(exc, errors.ClientError):
        code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
        return code == 429
    return False


def with_retry(
    fn: Callable[[], T],
    should_retry: Callable[[Exception], bool] = is_transient,
    attempts: int = MAX_ATTEMPTS,
    base_delay: float = BASE_DELAY_S,
    sleep: Callable[[float], None] = time.sleep,
) -> T:
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception as exc:
            if attempt == attempts or not should_retry(exc):
                raise
            delay = base_delay * (2 ** (attempt - 1)) + random.uniform(0, 0.5)
            logger.warning(
                "model call failed (attempt %d/%d, %s); retrying in %.1fs",
                attempt, attempts, type(exc).__name__, delay,
            )
            sleep(delay)
    raise RuntimeError("unreachable")


def _make_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Defina GEMINI_API_KEY no arquivo .env")
    return genai.Client(api_key=api_key)


def _declarations(schemas: list[dict]) -> list[types.FunctionDeclaration]:
    return [
        types.FunctionDeclaration(
            name=s["name"],
            description=s["description"],
            parameters_json_schema=s["parameters"],
        )
        for s in schemas
    ]


def _to_contents(messages: list[dict]) -> list[types.Content]:
    contents: list[types.Content] = []
    pending_parts: list[types.Part] = []

    def flush():
        if pending_parts:
            contents.append(types.Content(role="user", parts=list(pending_parts)))
            pending_parts.clear()

    for m in messages:
        if m["role"] == "tool_result":
            pending_parts.append(
                types.Part.from_function_response(name=m["name"], response=m["result"])
            )
            continue
        flush()
        if m["role"] == "user":
            contents.append(types.Content(role="user", parts=[types.Part(text=m["content"])]))
        elif m["role"] == "model_raw":
            contents.append(m["content"])  
    flush()
    return contents


def make_gemini_call_model(schemas: list[dict], model_name: str = MODEL_NAME, client=None):
    client = client or _make_client()
    config = types.GenerateContentConfig(
        tools=[types.Tool(function_declarations=_declarations(schemas))]
    )

    def call_model(messages, tools):
        contents = _to_contents(messages)
        try:
            response = with_retry(
                lambda: client.models.generate_content(
                    model=model_name, contents=contents, config=config
                )
            )
        except errors.APIError as exc:
            logger.error("model call failed permanently: %s", exc)
            raise ModelUnavailableError(str(exc)) from exc

        if not response.candidates or response.candidates[0].content is None:
            logger.error("model returned no candidates (possibly blocked)")
            raise ModelUnavailableError("empty response")

        candidate = response.candidates[0].content
        calls = response.function_calls or []
        if len(calls) > 1:
            logger.warning("model requested %d tools; executing only the first", len(calls))
        if calls:
            call = calls[0]
            return {
                "type": "tool_call",
                "name": call.name,
                "arguments": dict(call.args or {}),
                "raw": candidate,
            }
        return {"type": "text", "text": response.text or ""}

    return call_model


def default_call_model():
    return make_gemini_call_model([COST_SCHEMA, USAGE_SCHEMA])