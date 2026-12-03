from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.agent import run_agent, setup_logging
from app.gemini_client import ModelUnavailableError, default_call_model

UNAVAILABLE_MESSAGE = "Não consegui consultar o modelo agora. Tente novamente em alguns minutos."
INCOMPLETE_MESSAGE = "Não consegui concluir a resposta. Tente reformular a pergunta."


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ToolCallOut(BaseModel):
    name: str
    arguments: dict
    result: dict


class ChatResponse(BaseModel):
    answer: str
    tool_calls: list[ToolCallOut]


def create_app(call_model=None) -> FastAPI:
    if call_model is None:
        setup_logging()

    app = FastAPI(title="Agente de custo e uso de modelos")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )
    state = {"call_model": call_model}

    @app.post("/chat", response_model=ChatResponse)
    def chat(body: ChatRequest):
        if state["call_model"] is None:
            try:
                state["call_model"] = default_call_model()
            except RuntimeError:
                raise HTTPException(status_code=500, detail="Configuração ausente no servidor")

        try:
            result = run_agent(body.message, state["call_model"])
        except ModelUnavailableError:
            raise HTTPException(status_code=503, detail=UNAVAILABLE_MESSAGE)

        if "answer" not in result:
            raise HTTPException(status_code=503, detail=INCOMPLETE_MESSAGE)

        tool_calls = [
            ToolCallOut(name=m["name"], arguments=m["arguments"], result=m["result"])
            for m in result["messages"]
            if m["role"] == "tool_result"    
        ]
        return ChatResponse(answer=result["answer"], tool_calls=tool_calls)

    return app

app = create_app()