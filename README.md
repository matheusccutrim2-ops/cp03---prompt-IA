# TechStore Smart Assistant - Checkpoint 03

Projeto Python modular para o Checkpoint 03 de Prompt Engineering & Artificial Intelligence.

## Domínio escolhido

**E-commerce / suporte ao cliente**: o assistente da TechStore classifica solicitações, processa dados conforme o tipo e gera resposta final segura.

## Stack obrigatória

- Python 3.10+
- Ollama API local com modelo `gpt-oss:120b`
- Pydantic para structured output
- tiktoken para contagem de tokens
- pandas + matplotlib para avaliação e gráficos
- Sem API paga

## Estrutura

```text
smart-assistant/
├── README.md
├── requirements.txt
├── .env.example
├── main.py
├── src/
│   ├── __init__.py
│   ├── llm_client.py
│   ├── guardrails.py
│   ├── chain.py
│   ├── schemas.py
│   ├── prompts.py
│   └── evaluator.py
├── prompts/
│   ├── system_prompt.txt
│   └── versions/
│       ├── v1.txt
│       ├── v2.txt
│       └── v3.txt
├── data/
│   ├── test_dataset.json
│   └── attack_dataset.json
├── output/
│   ├── eval_results.csv
│   ├── metrics.csv
│   └── graficos/
└── docs/
    └── CP03_TechStore_Smart_Assistant.pdf
```

## Instalação

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

## Configuração do Ollama

1. Instale o Ollama.
2. Baixe/rode o modelo exigido:

```bash
ollama run gpt-oss:120b
```

3. Confirme o `.env`:

```env
OLLAMA_URL=http://localhost:11434/api/generate
OLLAMA_MODEL=gpt-oss:120b
MAX_INPUT_CHARS=500
```

## Execução interativa

```bash
python main.py
```

Exemplo:

```text
Cliente: Meu pedido atrasou e preciso dele hoje.
Assistente: Sinto muito pela experiência com a TechStore...
Confiança: media | Ação: Abrir chamado no suporte...
```

## Execução da avaliação automática

```bash
python main.py --eval
```

Saídas geradas:

- `output/eval_results.csv`
- `output/metrics.csv`
- `output/graficos/metricas.png`

## Pipeline

1. Usuário envia solicitação.
2. `GuardrailSystem.validar_input()` verifica tamanho, caracteres proibidos e prompt injection.
3. `AssistantChain.etapa1_classificar()` classifica tipo, urgência e tema.
4. `AssistantChain.etapa2_processar()` muda a lógica conforme a classificação.
5. `AssistantChain.etapa3_responder()` gera resposta final estruturada.
6. `GuardrailSystem.validar_output()` bloqueia vazamento de prompt ou saída fora do domínio.

## Structured output

Cada etapa valida JSON com Pydantic:

- `ClassificacaoSchema`
- `ProcessamentoSchema`
- `RespostaSchema`

Se o JSON falhar, o sistema tenta novamente e depois usa fallback seguro.

## Guardrails

Camadas implementadas:

1. Input guards: limite de 500 caracteres, bloqueio de `<>{}`, regex contra injection.
2. System prompt defensivo: persona, regras, separação de dados/instruções com tags XML.
3. Output guards: evita vazamento de prompt, valida JSON quando necessário e verifica domínio.

## Frameworks usados

- Persona Pattern
- Template Pattern
- Recipe Pattern

A evolução dos prompts está em `prompts/versions/v1.txt`, `v2.txt` e `v3.txt`.

## Métricas

A avaliação calcula:

1. Acurácia de classificação
2. Taxa de JSON válido
3. Taxa de bloqueio de ataques
4. Taxa de falso positivo
5. Consistência 
