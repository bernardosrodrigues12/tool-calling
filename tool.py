from typing import Literal

from pydantic import BaseModel, Field, ValidationError

ALLOWED_MODELS = ("model-a", "model-b")


ERROR_CODES = {
    "missing": "missing_field",    
    "int_type": "invalid_type",    
    "int_parsing": "invalid_type",    
    "literal_error": "invalid_option",
    "greater_than_equal": "out_of_range",    
    "less_than_equal": "out_of_range",    
}


class GetModelCostArgs(BaseModel):
    model: Literal["model-a", "model-b"]
    tokens: int = Field(ge=1, le=100_000)


def validate_arguments(data: dict) -> tuple[GetModelCostArgs | None, dict | None]:
    try:
        return GetModelCostArgs(**data), None
    except ValidationError as exc:
        first = exc.errors()[0]
        field = str(first["loc"][0] if first["loc"] else "unknown")
        code = ERROR_CODES.get(first["type"], "invalid_argument")
        return None, {"error": code, "field": field}


def get_model_cost(**data) -> dict:
    args, error = validate_arguments(data)
    if error:
        return error


    cost = args.tokens * 0.000002
    return {"success": True, "model": args.model, "cost_usd": round(cost, 6)}