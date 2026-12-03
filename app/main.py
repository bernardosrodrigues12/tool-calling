from agent import run_agent, setup_logging
from gemini_client import ModelUnavailableError, default_call_model

FALLBACK_MESSAGE = "Não consegui consultar o modelo agora. Tente novamente em alguns minutos."


def main() -> None:
    setup_logging()
    call_model = default_call_model()
    question = input("Pergunta: ")
    try:
        result = run_agent(question, call_model)
    except ModelUnavailableError:
        print(FALLBACK_MESSAGE)
        return

    if "answer" in result:
        print(result["answer"])
    else:
        print(FALLBACK_MESSAGE)


if __name__ == "__main__":
    main()