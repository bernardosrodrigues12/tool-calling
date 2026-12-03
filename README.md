# Assistente de custo e uso de modelos com tool calling

Agente de linha de comando e interface web que responde perguntas sobre custo e uso de modelos Gemini. O modelo decide quando chamar uma ferramenta, o código executa a ferramenta e o resultado volta ao modelo para a resposta final.

## Funcionalidades

- **Custo por tokens:** calcula o custo estimado de processar uma quantidade de tokens em um modelo.
- **Histórico de uso:** consulta o histórico registrado em `data/cost.csv`.
- **Log de execução:** registra cada chamada de ferramenta em `logs/agent.log`.
- **Interface web:** mostra a resposta e as ferramentas chamadas em cada pergunta.

## Estrutura

```text
projeto-3-tool-calling/
├── app/
│   ├── agent.py            # loop de execução: modelo → ferramenta → modelo
│   ├── gemini_client.py    # adaptador do Gemini, retry e fallbacks
│   ├── server.py           # API FastAPI (rota POST /chat)
│   ├── main.py             # execução pelo terminal
│   └── tools/
│       ├── tool_cost.py    # ferramenta get_model_cost
│       └── tool_usage.py   # ferramenta get_model_usage
├── data/
│   └── cost.csv           # histórico de uso
├── tests/                  # testes com pytest
├── frontend/               # interface em React + Vite
├── pytest.ini
└── requirements.txt
```

## Pré-requisitos

- Python 3.13 ou superior
- Node.js 20 ou superior
- Chave de API do Gemini

## Configuração

1. Crie e ative o ambiente virtual na raiz:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Instale as dependências:

   ```powershell
   pip install -r requirements.txt
   ```

3. Crie o arquivo `.env` na raiz:

   ```text
   GEMINI_API_KEY=sua_chave_aqui
   ```

   O `.env` não deve ser enviado ao Git.

## Como executar

### Pelo terminal

```powershell
python -m app.main
```

### Pela API

```powershell
uvicorn app.server:app --reload
```

A documentação interativa fica em `http://localhost:8000/docs`.

### Pela interface web

Com a API rodando, em outro terminal:

```powershell
cd frontend
npm install
npm run dev
```

Abra `http://localhost:5173`.

## Testes

```powershell
pytest -v
```

Os testes não chamam a API do Gemini. O modelo é substituído por respostas simuladas, então podem rodar sem chave.

## Fallbacks

| Situação | Quem trata | Comportamento |
|---|---|---|
| Erro 503 ou 429 do Gemini | `gemini_client` | Retry com backoff exponencial, até 3 tentativas |
| Erro permanente do Gemini (400, 401) | `gemini_client` | Sem retry, vira `ModelUnavailableError` |
| Modelo falha após os retries | `main.py` e `server.py` | Mensagem amigável ao usuário (HTTP 503 na API) e log com o erro real |
| Ferramenta lança exceção | `agent.py` | Devolve `tool_failed` ao modelo, que responde sem a ferramenta |
| Histórico sem dados (`no_data`) | modelo | Informa que não há histórico e usa `get_model_cost` |
| CSV indisponível (`data_unavailable`) | modelo | Informa a indisponibilidade e não inventa números |
| Limite de iterações atingido | `agent.py` | Interrompe o loop com `max_iterations` |

## Limitações conhecidas

- **Uma ferramenta por rodada:** se o modelo pedir várias funções em paralelo, o adaptador executa apenas a primeira.
- **Sem memória entre perguntas:** cada requisição é independente. A API não guarda o histórico da conversa.
- **Histórico depende do CSV:** a ferramenta de uso só responde com dados presentes em `data/cost.csv`.

## Decisões técnicas

- **Loop explícito em vez de framework de agentes:** o fluxo modelo → ferramenta → modelo fica em `agent.py`, o que facilita testar e registrar cada passo.
- **Retry separado do loop:** o retry fica no adaptador do Gemini, então o agente não precisa saber sobre erros de rede ou limite de taxa.
- **Ferramentas com schema explícito:** cada ferramenta declara nome, descrição e parâmetros, e os argumentos são validados antes da execução.

## Próximos passos

- Adicionar execução de várias ferramentas em paralelo.
- Persistir o histórico de conversa no servidor.
- Criar uma suíte de evals para verificar as respostas do modelo.