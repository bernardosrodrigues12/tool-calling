import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tool_cost import TOOL_SCHEMA as COST_SCHEMA
from tool_usage import TOOL_SCHEMA as USAGE_SCHEMA

load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"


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
        response = client.models.generate_content(
            model=model_name,
            contents=_to_contents(messages),
            config=config,
        )
        candidate = response.candidates[0].content
        calls = response.function_calls or []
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