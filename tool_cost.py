from typing import Literal, get_args

from pydantic import BaseModel, Field, ValidationError

ModelName = Literal["gemini-3.5-flash", "gemini-3.5-flash-lite"]

MAX_TOKENS = 100_000
COST_PER_TOKEN_USD = 0.000002

ERROR_CODES = {
    "missing": "missing_field",    
    "int_type": "invalid_type",    
    "int_parsing": "invalid_type",    
    "int_from_float": "invalid_type",  
    "literal_error": "invalid_option",
    "greater_than_equal": "out_of_range",    
    "less_than_equal": "out_of_range",  
}

TOOL_SCHEMA = {
    "name": "get_model_cost",
    "description": (
        "Estima o custo em USD de uma chamada a um modelo, a partir do número de tokens. "
        "Use quando o usuário perguntar quanto custa processar um texto em um modelo específico. "
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "model": {"type": "string", "enum": list(get_args(ModelName))},
            "tokens": {"type": "integer", "minimum": 1, "maximum": MAX_TOKENS}
        },
        "required": ["model", "tokens"],
    }    
}


class GetModelCostArgs(BaseModel):
    model: ModelName
    tokens: int = Field(ge=1, le=MAX_TOKENS)


def validate_arguments(data: dict) -> tuple[GetModelCostArgs | None, dict | None]:
    try:
        return GetModelCostArgs(**data), None
    except ValidationError as exc:
        first = exc.errors()[0]
        field = str(first["loc"][0] if first["loc"] else "unknown")
        code = ERROR_CODES.get(first["type"], "invalid_argument")
        return None, {"error": code, "field": field}


def get_model_cost(arguments: dict) -> dict:
    args, error = validate_arguments(arguments)
    if error:
        return error
    cost = args.tokens * 0.000002
    return {"success": True, "model": args.model, "cost_usd": round(cost, 6)}