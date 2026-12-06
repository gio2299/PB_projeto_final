# Justificativa dos modelos e integração local

## 1. Visão geral

| Tarefa | Modelo | Onde roda |
|---|---|---|
| Sentimento de textos | `lxyuan/distilbert-base-multilingual-cased-sentiments-student` | Local (CPU), via `llm.py` |
| Resumos e briefing | `openai/gpt-oss-20b` | API da Groq, via `resumidor.py` |

A escolha seguiu três critérios: **desempenho**, **custo computacional** e **acessibilidade**.

## 2. Modelo local de sentimento

**Escolhido:** `lxyuan/distilbert-base-multilingual-cased-sentiments-student`.

- **Desempenho:** multilíngue (inclui português), classificação em positivo, neutro e negativo. Tempo medido de 20 a 33 ms por texto.
- **Custo computacional:** cerca de 0,1B de parâmetros e ~541 MB em disco. Roda em CPU comum, sem GPU. Máquina de teste: Windows 10, i7-9750H, 16 GB de RAM.
- **Acessibilidade:** licença Apache 2.0, gratuito, sem chave, funciona offline depois do primeiro download.

**Descartados:**

- `nlptown` (modelo de avaliações em estrelas, menos adequado para o tom de manchetes jornalísticas).
- `Qwen2.5-0.5B` (modelo generativo; mais pesado e menos direto para classificação do que um classificador dedicado).

**Limitação:** o sentimento é calculado sobre a manchete, então mede o tom do título e não o da matéria inteira.

## 3. Modelo de resumo (API)

**Escolhido:** `openai/gpt-oss-20b` na Groq.

- **Desempenho:** gera resumos em português e devolve JSON estruturado, o que facilita validar e exibir os campos. Na avaliação manual, 9 resumos foram corretos e 4 parciais, sem resumos errados, em 13 avaliáveis. Outras duas notícias (UFOP e Nova Escola) ficaram sem base para verificação.
- **Custo computacional:** o processamento ocorre na nuvem da Groq, então o computador do usuário não precisa de GPU nem de muita memória.
- **Acessibilidade:** plano gratuito, resposta rápida e chave simples de obter. Sem chave, o app continua funcionando com os resumos já gerados.

**Descartados:**

- Gemini: erro 403 na conta usada.
- Llama 3.3 70B na Groq: erro 404 (modelo indisponível no momento do teste).

**Cuidados no uso do LLM (prompt engineering):**

- O texto raspado passa por `texto_valido()` antes de ser enviado. Texto ruim vira "apenas manchete", com aviso na tela, em vez de gerar um resumo inventado.
- Os prompts pedem saída em JSON e proíbem acrescentar informação que não esteja no texto.
- No briefing integrado, os indicadores e as notícias entram no prompt como contexto, com regra contra alucinação.
- Retentativas só em erros temporários (429, 5xx e falhas de rede).

## 4. Integração local: ambiente e bibliotecas

**Ambiente testado:**

- Windows 10, Intel i7-9750H, 16 GB de RAM; GPU não utilizada.
- Python 3.14.7.
- Pacotes principais: Torch 2.15.0, Transformers 5.23.0, Streamlit 1.66.1, pandas 3.1.0, FastAPI e Uvicorn.

**Passos:**

1. Criar a venv e instalar `requirements.txt`.
2. Copiar `.env.example` para `.env` (a chave da Groq é opcional).
3. Subir a API (`uvicorn api:app --reload`) e o dashboard (`streamlit run app.py`).
4. No primeiro uso do sentimento, o modelo é baixado do HuggingFace (~541 MB) e fica em cache local.

**Ajustes de hardware:** o modelo roda em CPU, sem quantização e sem GPU, porque o tempo de 20 a 33 ms por texto já é suficiente para o uso do dashboard.

## 5. Problemas encontrados e soluções

| Problema | Solução |
|---|---|
| O índice de PyTorch para CPU não traz o `transformers` | Instalar `torch` e `transformers` separadamente a partir do `requirements.txt` |
| Venv copiada de outra pasta guardava caminhos antigos | Apagar e recriar a venv na pasta atual |
| Aviso de symlinks do HuggingFace no Windows | Aviso inofensivo; o modelo funciona (pode-se silenciar com variável de ambiente do HuggingFace) |

## 6. Tratamento de erros HTTP na API

| Código | Quando ocorre |
|---|---|
| 400 | Texto com apenas espaços (3 ou mais caracteres), barrado na rota |
| 404 | Indicadores, notícias ou estatísticas sem dados |
| 409 | Notícia repetida no POST |
| 422 | Entrada fora das regras do modelo de entrada `TextoEntrada` (texto de 3 a 5000 caracteres), validada pelo Pydantic |
| 500 | Erro interno (demonstrado com `FORCAR_ERRO_500=1`) |
| 503 | Modelo indisponível |
| 504 | Tempo limite excedido (demonstrado com `TIMEOUT_SEGUNDOS`) |

Prints: `Docs/img/erro500.png` e `Docs/img/erro504.png` (e os de 400, 422 e 503 em `Docs/img/`). Os erros 500 e 504 dos prints foram **provocados por variáveis de ambiente** para demonstração.
