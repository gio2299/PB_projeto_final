# EquidadeJá Brasil
 
Painel de equidade de gênero no mercado de trabalho brasileiro. Projeto de Bloco: Inteligência Artificial Aplicada — Giovanna Silva.
 
- **Pilar ESG:** Social
- **ODS:** 5 (igualdade de gênero) e 8 (trabalho decente)
- **Repositório:** https://github.com/gio2299/PB_projeto_final
- **Execução:** local (com instruções abaixo)
 
## O que o projeto tem
 
- Aplicação Streamlit com múltiplas páginas (indicadores, notícias, nuvem de palavras, upload/download, API, painel integrado, sobre e Resumos IA)
- API com FastAPI (consulta e envio de dados), com Response Models e tratamento de erros HTTP
- Web scraping dinâmico com Selenium (texto completo das notícias)
- Corpus de dados preparado para uso com LLMs (TP4)
- Análise de sentimento com um modelo de linguagem da HuggingFace executado localmente e integrado à API (TP5)
- Sumarização automática das notícias com um LLM via API, avaliação dos resumos e página Resumos IA no dashboard (Final)
- Indicadores do Banco Mundial buscados por API (com cache e plano B local), upload/download mais robusto, painel que cruza indicadores e notícias, e validação do texto raspado antes de resumir
 
## Fluxo de dados
 
```
Google News (RSS) + Selenium ─┐
                              ├→ Data/ (CSV) → API FastAPI ─┐
API do Banco Mundial ─────────┘                             ├→ Dashboard Streamlit
                modelo local (sentimento) + Groq (resumos) ─┘
```
 
## Como instalar
 
```bash
git clone https://github.com/gio2299/PB_projeto_final.git
cd PB_projeto_final
python -m venv .venv
.venv\Scripts\Activate.ps1      # Mac/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```
 
O `requirements.txt` inclui `torch` e `transformers`, então a instalação pode levar alguns minutos. Na primeira execução da API, o modelo é baixado automaticamente (cerca de 541 MB); depois disso funciona offline, pelo cache local.
 
Testado com Python 3.14.7 (Windows 10).
 
## Variáveis de ambiente
 
Copie `.env.example` para `.env` e preencha o que for usar (o `.env` não vai para o GitHub):
 
| Variável | Para que serve | Padrão |
|---|---|---|
| `GROQ_API_KEY` | Gerar resumos novos e o briefing (opcional) | vazio |
| `GROQ_MODEL` | Modelo do Groq | `openai/gpt-oss-20b` |
| `API_URL` | Endereço da API FastAPI usado pelo Streamlit | `http://localhost:8000` |
| `ANTHROPIC_API_KEY` | Só para `llm_insights.py` (TP2, opcional; exige `pip install anthropic`) | vazio |
| `INDICADORES_FONTE` | `amostra` força o uso dos dados de `Sample Data/` em vez da API do Banco Mundial | vazio |
| `TIMEOUT_SEGUNDOS` | Tempo limite da inferência (usado para demonstrar o erro 504) | 15 segundos |
| `FORCAR_ERRO_500` | `1` provoca um erro 500 (usado para demonstrar o erro) | desligado |
 
## Como rodar
 
**Aplicação (Streamlit):**
 
```bash
streamlit run app.py
```
 
**API (FastAPI)**, em outro terminal (com a venv ativada nos dois):
 
```bash
python -m uvicorn api:app --reload --port 8000
```
 
Documentação interativa: http://localhost:8000/docs (ao iniciar, a API carrega o modelo de linguagem; aguarde `Application startup complete`).
 
**Scraping com Selenium** (requer Google Chrome instalado):
 
```bash
python scraping_selenium.py
```
 
**Preparar o corpus para LLM:**
 
```bash
python preparar_corpus.py
```
 
**Gerar os resumos com LLM (TP5):**
 
```bash
python resumidor.py
```
 
## Funcionamento sem chave, sem internet ou sem a API
 
- **Sem chave do Groq:** os resumos de `Data/LLM/resumos_llm.csv` aparecem normalmente; os botões que chamam o Groq ficam desativados, com aviso. O sentimento local continua funcionando.
- **API do Banco Mundial fora do ar:** `dados.py` usa toda a amostra de `Sample Data/` (nunca mistura as duas fontes) e as páginas avisam que estão usando a amostra.
- **API FastAPI desligada:** as páginas que dependem dela mostram uma mensagem explicando como ligar.
 
## Rotas da API
 
| Método | Rota | Função |
|---|---|---|
| GET | `/` | Verifica se a API está no ar |
| GET | `/indicadores` | Lista indicadores (filtros `ano_inicio`, `ano_fim`) |
| GET | `/noticias` | Lista notícias (filtros `fonte`, `limite`) |
| POST | `/noticias` | Cadastra uma notícia |
| GET | `/estatisticas` | Resumo dos dados |
| GET | `/status_modelo` (TP4) | Informa se o modelo local está carregado |
| POST | `/processar_texto` (TP4) | Analisa o sentimento de um texto com o modelo local |
 
Todas as rotas usam `response_model` (definidos em `schemas.py`). Quando não há dados, `/indicadores`, `/noticias` e `/estatisticas` respondem 404 com mensagem clara.
 
## Cache e session_state (dashboard)
 
- **`dados_st.py`:** `@st.cache_data` nos indicadores (ttl de 1 hora), nas notícias (ttl de 10 minutos) e nos resumos (o cache é invalidado quando o CSV muda).
- **`dados.py`:** cache em memória da chamada ao Banco Mundial (1 hora com a API, 5 minutos com a amostra).
- **`st.session_state`:** guarda o arquivo enviado na página de upload, o resultado do sentimento na página da API, o exemplo e os resultados na página Resumos IA e o briefing do painel integrado, para não se perderem ao trocar de página.
 
## Upload e download
 
Na página de upload: limite de 5 MB, arquivo vazio recusado, leitura em UTF-8 ou latin-1, validação das colunas, pré-visualização, botão de CSV modelo, gráfico com os dados enviados (com comparação opcional com os dados oficiais) e botão para remover o arquivo. Downloads disponíveis para os dados e para os resumos.
 
## Painel integrado
 
Página `7_Painel_Integrado.py`: gráfico de participação de mulheres e homens com seletor de período e métricas do gap, temas, sentimento e contagem de ODS 5 das notícias, e um briefing que o LLM gera cruzando indicadores e notícias (desativado sem chave). Esse painel responde ao pedido do TP5 de cruzar os indicadores com os resumos.
 
---
 
## TP4: Integração com LLM local (HuggingFace + FastAPI)
 
A API analisa o sentimento de textos (por exemplo, manchetes sobre equidade de gênero) com um modelo de linguagem que roda localmente, sem nuvem e sem chave de API.
 
### Modelo escolhido
 
`lxyuan/distilbert-base-multilingual-cased-sentiments-student` (HuggingFace Hub)
 
- **Tarefa:** classificação de sentimento (positivo, neutro, negativo), com suporte a português (12 idiomas)
- **Origem:** modelo destilado (professor: `MoritzLaurer/mDeBERTa-v3-base-mnli-xnli`; aluno: `distilbert-base-multilingual-cased`), treinado com o dataset `tyqiangz/multilingual-sentiments`
- **Tamanho:** cerca de 0,1 bilhão de parâmetros; arquivo de pesos (`model.safetensors`) de 541 MB
- **Licença:** Apache 2.0
- **Execução:** em CPU, tempo medido de 20 a 35 ms por texto
 
### Por que esse modelo (desempenho, custo e acessibilidade)
 
- **Desempenho:** multilíngue, com português, e classifica em três rótulos; o tempo por texto é baixo.
- **Custo computacional:** pequeno (0,1 B de parâmetros), roda em CPU comum, sem GPU.
- **Acessibilidade:** gratuito, licença Apache 2.0, sem chave de API e funciona offline depois do primeiro download.
- **Descartados:** `nlptown` (focado em avaliações de produtos por estrelas) e `Qwen2.5-0.5B` (modelo generativo, menos direto para classificação).
 
### Ambiente de teste
 
- Windows 10 Home Single Language, versão 22H2 (build 19045.6466), 64 bits, Python 3.14.7
- Intel Core i7-9750H 2.60 GHz, 16 GB de RAM (GPU NVIDIA RTX 2060 presente, mas não utilizada)
- torch 2.15.0+cpu, transformers 5.23.0, Streamlit 1.66.1, pandas 3.1.0
 
### Como a integração foi feita
 
- `llm.py` carrega o modelo com `pipeline("text-classification")` da biblioteca Transformers e expõe a função `classificar`.
- `schemas.py` define os Response Models (Pydantic).
- `api.py` carrega o modelo uma única vez no `lifespan` do FastAPI e expõe as rotas `/status_modelo` e `/processar_texto`.
- **Ajustes:** `truncation=True` e `max_length=512` (textos longos), `asyncio.to_thread` e `asyncio.wait_for` (a inferência não trava a API e tem limite de tempo) e PyTorch versão CPU (dispensa GPU).
 
### Exemplo de uso
 
Requisição `POST /processar_texto`:
 
```json
{"texto": "Brasil avança na igualdade salarial e mais mulheres chegam à liderança"}
```
 
Resposta (200):
 
```json
{
  "texto_original": "Brasil avança na igualdade salarial e mais mulheres chegam à liderança",
  "tipo_analise": "analise_de_sentimento",
  "modelo": "lxyuan/distilbert-base-multilingual-cased-sentiments-student",
  "resultado": {"rotulo": "positive", "rotulo_pt": "positivo", "confianca": 0.7829},
  "tempo_processamento_ms": 21.34
}
```
 
Na página API do dashboard há uma seção para testar essa rota sem sair do Streamlit.
 
### Tratamento de erros
 
| Código | Cenário | Origem |
|---|---|---|
| 400 | Texto contém apenas espaços | HTTPException na rota |
| 404 | Sem dados em `/indicadores`, `/noticias` ou `/estatisticas` | HTTPException na rota |
| 409 | Notícia já cadastrada (`POST /noticias`) | HTTPException na rota |
| 422 | Texto vazio, curto (< 3) ou longo (> 5000 caracteres) | Validação Pydantic |
| 500 | Erro inesperado durante a inferência | HTTPException na rota |
| 503 | Modelo não carregado | HTTPException na rota |
| 504 | Processamento excedeu o tempo limite | HTTPException na rota |
 
Prints dos erros: `Docs/img/` (inclui `erro500.png` e `erro504.png`). Esses dois erros foram provocados de propósito para a demonstração:
 
```powershell
$env:TIMEOUT_SEGUNDOS="0.001"; python -m uvicorn api:app   # provoca o 504
$env:FORCAR_ERRO_500="1"; python -m uvicorn api:app        # provoca o 500
```
 
Depois, feche a API e remova a variável (`Remove-Item Env:TIMEOUT_SEGUNDOS`).
 
### Arquivos novos do TP4
 
- `llm.py`: carrega o modelo e classifica textos
- `schemas.py`: Response Models
- `api.py`: rotas atualizadas, com `lifespan`
 
### Problemas encontrados na instalação
 
- O índice do PyTorch CPU (`--index-url`) não contém o `transformers`; os pacotes foram instalados em comandos separados.
- O aviso do `huggingface_hub` sobre symlinks no Windows não afeta o funcionamento (apenas usa mais disco no cache).
 
### Limitações
 
O modelo erra mais em frases mistas (ex.: "presença feminina cresce, mas desigualdades persistem" saiu como negativo com 50,8% de confiança). Confiança baixa indica incerteza. Os resultados são sugestões e devem ser revisados.
 
---
 
## TP5: Sumarização com LLM e dashboard
 
Nesta etapa o projeto ganhou uma camada de sumarização automática das notícias com um LLM, integrada a uma nova página do dashboard Streamlit. O ciclo completo fica assim:
 
```
Google News (RSS) → Selenium (texto completo) → preparar_corpus.py → corpus_llm.csv
→ validação do texto → sentimento (modelo local, TP4) + resumo/tema/ODS/relevância (LLM via API)
→ resumos_llm.csv → dashboard (página "Resumos IA")
```
 
### O que a página "Resumos IA" faz
 
- **Resumos:** lista os resumos das notícias, com filtro por relevância e detalhes de tema, ODS e sentimento. Resumos baseados só na manchete aparecem com um aviso amarelo.
- **Gráficos:** sentimento das manchetes, temas mais frequentes e ODS associados.
- **Briefing executivo:** o LLM resume todos os resumos em um texto único, com tendências, riscos e recomendações.
- **Resumir novo texto:** o usuário cola um texto (ou clica em "Usar exemplo") e recebe resumo, tema, ODS e relevância em tempo real.
- **Download** dos resumos.
 
### Como configurar e rodar

> **Atenção:** os dados já estão no repositório (pasta `Data/`), então o dashboard roda sem refazer a coleta. Rodar `coletor_noticias.py` troca as 15 notícias (o feed do Google News muda) e rodar `resumidor.py` sobrescreve os resumos; assim, `resumos_llm.csv` e `avaliacao_resumos.csv` deixam de corresponder às notícias. Execute os passos 3 e 4 abaixo só se quiser gerar uma base nova.
 
```bash
# 1. Ambiente (Windows PowerShell; Mac/Linux: source .venv/bin/activate)
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
 
# 2. Chave de API: copie .env.example para .env e preencha a chave
#    (o arquivo .env NÃO vai para o GitHub)
 
# 3. Coletar e preparar os dados
python coletor_noticias.py
python scraping_selenium.py
python preparar_corpus.py
 
# 4. Gerar os resumos (cria Data/LLM/resumos_llm.csv)
python resumidor.py
 
# Para refazer só os resumos de texto inválido:
python resumidor.py --so-invalidos
 
# 5. Abrir o dashboard
streamlit run app.py
```
 
Conteúdo do `.env.example` (copie para `.env` e preencha a chave):
 
```
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
API_URL=http://localhost:8000
ANTHROPIC_API_KEY=
```
 
A chave gratuita do Groq é criada em console.groq.com.
 
### Arquivos novos do TP5
 
- `resumidor.py`: gera os resumos e o briefing com o LLM e junta o sentimento do modelo local
- `pages/8_Resumos_IA.py`: página do dashboard
- `Data/LLM/resumos_llm.csv`: saída do LLM (15 notícias)
- `avaliacao_resumos.csv`: avaliação manual dos resumos
- `.env.example`: modelo de configuração, sem chave
 
### Modelos usados
 
| Tarefa | Modelo | Onde roda |
|---|---|---|
| Sentimento das manchetes | `lxyuan/distilbert-base-multilingual-cased-sentiments-student` | Local (HuggingFace) |
| Resumo, tema, ODS, relevância e briefing | `openai/gpt-oss-20b` | API do Groq (plano gratuito) |
 
### Por que o openai/gpt-oss-20b no Groq
 
- **Desempenho:** gera JSON estruturado e resumos em português; na avaliação manual, nenhum resumo saiu errado.
- **Custo computacional:** o processamento é na nuvem do Groq, então o computador não precisa de GPU nem de muita memória.
- **Acessibilidade:** plano gratuito, resposta rápida e chave simples de criar.
- **Descartados:** Gemini (erro 403) e `llama-3.3-70b-versatile` (erro 404 na conta).
 
### Engenharia de prompt
 
- **Papel:** analista de políticas públicas e ESG, especialista em equidade de gênero no trabalho.
- **Regras anti-alucinação:** usar somente o texto, escrever "não informado" quando faltar informação e nunca inventar números, nomes ou datas.
- **Saída estruturada:** JSON com `resumo` (até 3 frases), `tema`, `ods` e `relevancia`.
- **Few-shot:** um exemplo de saída no prompt.
- **Temperatura baixa:** 0,2 para o resumo e 0,3 para o briefing.
- **Limite de entrada:** no máximo 4.000 caracteres de cada notícia são enviados ao modelo.
- **Validação antes do prompt:** `texto_valido()` reprova texto curto (menos de 400 caracteres), nome de arquivo de imagem, excesso de reticências e textos com menos de 3 frases completas. Nesses casos o resumo é feito só com a manchete e marcado como "apenas manchete".
 
### Colunas de resumos_llm.csv
 
`titulo`, `fonte`, `data`, `base_resumo`, `resumo`, `tema`, `ods`, `relevancia`, `sentimento`, `confianca_sentimento`, `erro` (e `motivo_base`, que explica por que um texto foi reprovado).
 
### Resultados e avaliação
 
| Avaliação | Quantidade |
|---|---|
| Correto | 9 |
| Parcial | 4 |
| Errado | 0 |
| Sem base para verificar | 2 |
 
As duas notícias "sem base" são a da UFOP (texto coletado era só o menu do site) e a da Nova Escola (só havia a manchete). Hoje as duas são resumidas como "apenas manchete".
 
- Resumos gerados sem erro técnico: **15 de 15**.
- Base do resumo: 13 com texto completo e 2 só com a manchete (UFOP e Nova Escola).
- Mais citados: ODS 8 em 14 de 15 notícias e ODS 5 em 12 de 15 (a UFOP e a Nova Escola foram classificadas só pela manchete).
- Tema mais frequente: remuneração (igualdade, desigualdade ou disparidade salarial), em 8 de 15.
- Sentimento das manchetes: 11 negativo, 4 positivo e nenhum neutro; 5 com confiança abaixo de 0,50.
 
### Problemas encontrados
 
- **Gemini:** a chave gerou erro 403 (plano gratuito indisponível para o projeto), então a solução passou para o Groq e o Gemini foi removido do código.
- **Groq:** o modelo `llama-3.3-70b-versatile` retornou erro 404 (não disponível na conta) e foi trocado por `openai/gpt-oss-20b`.
- **Biblioteca openai:** causou o erro "client has been closed" neste ambiente; a chamada ao Groq passou a usar `requests` diretamente.
 
### Limitações
 
- **Amostra pequena (15 notícias):** os números não devem ser generalizados.
- **Resumos parciais (4 de 13):** dado numérico mal interpretado (40,6%), fato trocado (a diferença de participação aumentou na pandemia, e o resumo disse que estagnou), causa simplificada e ODS atribuídos a um texto que não os cita.
- **Falha de coleta (corrigida):** no TP5, o texto coletado de uma notícia era o menu do site e o campo `base_resumo` marcou "texto completo" por engano. Na versão final, `texto_valido()` reprova esse tipo de texto e o resumo passa a ser "apenas manchete", com aviso na tela.
- **Texto misturado:** em algumas fontes (UFPR, Abramed) ainda sobram blocos de "leia mais" dentro do texto raspado.
- **Truncamento:** textos maiores que 4.000 caracteres são resumidos só a partir do começo.
- **Sentimento:** o modelo mede o tom das palavras da manchete, não o impacto para a equidade (por exemplo, uma notícia com avanço saiu como negativa).
- **Sem deploy online:** o modelo local de sentimento (~541 MB) e a API FastAPI podem não rodar em hospedagem gratuita, então a aplicação roda localmente, com instruções neste README. As páginas que dependem da API mostram uma mensagem explicando como ligá-la.
- Os resultados são sugestões e devem ser revisados por uma pessoa.
 
---
 
## Melhorias a partir do feedback
 
| Entrega | Feedback do professor | O que foi feito | Onde |
|---|---|---|---|
| TP1 | Entregar o projeto (zip ou link do GitHub) junto com o relatório, e não só o PDF | Código versionado no GitHub e link no PDF de entrega, com instruções para rodar localmente | este repositório, `requirements.txt`, `.env.example` e `Sample Data/` |
| TP2 | O Project Charter não listava os stakeholders (quem usa, quem decide, quem é afetado) | Seção de stakeholders no Charter final | `Docs/Project_Charter.md` |
| TP3 | URL da API por variável de ambiente | `API_URL` lida com `os.getenv` | `pages/5_API.py`, `.env.example` |
| TP3 | Pasta `Docs/` com D maiúsculo no README | Referências corrigidas | este README |
| TP4 | Prints dos erros 500 e 504 | Erros provocados por variáveis de ambiente e prints salvos | `Docs/img/` |
| TP4 | Ligar `/processar_texto` ao Streamlit | Seção de sentimento na página da API | `pages/5_API.py` |
| TP5 | Validar o texto raspado (caso da UFOP) | `texto_valido()` e rótulo "apenas manchete" | `resumidor.py` |
| TP5 | Valores de exemplo na aba "Resumir novo texto" | Botão "Usar exemplo" | `pages/8_Resumos_IA.py` |
| TP5 | Cruzar indicadores e resumos | Painel integrado com briefing | `pages/7_Painel_Integrado.py` |
| TP5 | Ligar o Banco Mundial ao app | Indicadores por API, com cache e plano B local | `dados.py`, `dados_st.py` |
 
## Documentação
 
Veja a pasta `Docs/`:
 
- `Project_Charter.md`: problema, escopo, stakeholders, metas, ODS, métricas e riscos (versão final)
- `Data_Summary_Report.md`: fontes, fluxo, volume, qualidade e limitações (versão final)
- `CRISP-DM.md`: as seis fases do CRISP-DM aplicadas ao projeto
- `Justificativa_Modelos.md`: escolha dos modelos (desempenho, custo e acessibilidade) e integração local
- `Apresentacao_Solucao_Final.md`: apresentação e argumentação da solução final, com os prints do dashboard
- `img/`: prints do dashboard e dos erros da API
 
## Uso de IA
 
**Em tempo de execução:** a aplicação usa um modelo de linguagem local da HuggingFace para o sentimento e o modelo `openai/gpt-oss-20b`, via API do Groq, para resumo, tema, ODS, relevância e briefing. Portanto, gerar resumos novos depende de uma API de IA em nuvem; o dashboard consegue exibir o `resumos_llm.csv` já gerado sem chamar a API.