from agent import run_agent, setup_logging
from gemini_client import default_call_model

if __name__ == "__main__":
    setup_logging()
    call_model = default_call_model()
    question = input("Pergunta: ")
    result = run_agent(question, call_model)
    print(result.get("answer", result))