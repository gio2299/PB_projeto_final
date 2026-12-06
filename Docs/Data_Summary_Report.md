# Data Summary Report — EquidadeJá Brasil

**Projeto de Bloco:** Inteligência Artificial Aplicada
**Autora:** Giovanna Silva
**Etapa:** Projeto de Bloco Final (consolida os TP1 a TP5)
**Metodologia:** TDSP (Team Data Science Process)
**Última atualização:** 06/12/2026

---

## 1. Fontes de dados

| Fonte | Técnica | Arquivo gerado | Conteúdo |
|---|---|---|---|
| Feed RSS do Google News (busca: equidade de gênero e mercado de trabalho, pt-BR) | `requests` e Beautiful Soup (`coletor_noticias.py`) | `Data/Processed/noticias_equidade.csv` e `corpus_noticias.txt` | 15 manchetes: título, fonte, data e link |
| Páginas das matérias | Selenium com Chrome headless (`scraping_selenium.py`) | `Data/Processed/noticias_completas.csv` | URL final, texto e tamanho do texto |
| Indicadores de gênero e trabalho | **API do Banco Mundial** (`worldbank_api.py`, usada pelo dashboard via `dados.py`) | Cache em memória e `st.cache_data` | 3 indicadores, de 2000 a 2023 |
| Plano B dos indicadores | Arquivo local (`Sample Data/amostra_indicadores_genero.csv`), identificado como "World Bank / amostra local" | Corpus em `Data/LLM/corpus_llm.csv` | 24 registros transformados em frases |
| LLM `openai/gpt-oss-20b` (Groq) | Chamada de API (`resumidor.py`) | `Data/LLM/resumos_llm.csv` | Resumo, tema, ODS e relevância |

**Período das notícias:** de 09/03/2022 a 18/09/2026.
**Período dos indicadores:** de 2000 a 2023 pela API; de 2015 a 2022 na amostra local.

Os 3 indicadores são:
- Taxa de participação na força de trabalho, mulheres (%)
- Taxa de participação na força de trabalho, homens (%)
- Assentos ocupados por mulheres no parlamento (%)

Códigos usados na API do Banco Mundial (país: Brasil, `BRA`; consulta 2000 a 2023; tempo limite de 10 s por chamada, sem chave):

| Código | Indicador |
|---|---|
| `SL.TLF.CACT.FE.ZS` | Taxa de participação na força de trabalho, mulheres (%) |
| `SL.TLF.CACT.MA.ZS` | Taxa de participação na força de trabalho, homens (%) |
| `SG.GEN.PARL.ZS` | Assentos ocupados por mulheres no parlamento (%) |

**Regra de integração dos indicadores.** O dashboard tenta a API do Banco Mundial. Se qualquer uma das três chamadas falhar, usa **toda** a amostra local (nunca mistura as duas fontes) e mostra um aviso na tela. A variável `INDICADORES_FONTE=amostra` força o uso da amostra.

## 2. Fluxo dos dados

```mermaid
flowchart TD
    A["Google News RSS"] --> B["noticias_equidade.csv<br/>15 manchetes"]
    B --> C["Selenium<br/>texto completo"]
    C --> D["noticias_completas.csv"]
    D --> E["preparar_corpus.py"]
    F["Amostra local de indicadores<br/>2015 a 2022"] --> E
    E --> G["corpus_llm.csv<br/>15 notícias + 24 indicadores"]
    G --> V["Validação do texto<br/>texto_valido()"]
    V --> H["Sentimento<br/>modelo local HuggingFace"]
    V --> I["Resumo, tema, ODS e relevância<br/>LLM via API Groq"]
    H --> J["resumos_llm.csv"]
    I --> J
    W["API do Banco Mundial<br/>3 indicadores, 2000 a 2023"] --> L["dados.py<br/>com plano B local"]
    J --> K["Dashboard Streamlit<br/>Resumos IA e Painel integrado"]
    L --> K
    J --> M["API FastAPI"]
    L --> M
```

Em texto: Google News RSS → `noticias_equidade.csv` → Selenium (texto completo) → `noticias_completas.csv` → `preparar_corpus.py` → `corpus_llm.csv` → validação do texto → sentimento (modelo local) e resumo (LLM) → `resumos_llm.csv` → dashboard Streamlit. Em paralelo, os indicadores vêm da API do Banco Mundial (com plano B local) por `dados.py` e chegam ao dashboard e à API FastAPI.

## 3. Volume

| Item | Valor |
|---|---|
| `corpus_llm.csv` | 39 linhas (15 notícias e 24 indicadores) e 5 colunas |
| `resumos_llm.csv` | 15 linhas e 12 colunas (inclui `motivo_base`) [CONFERIR] |
| Indicadores pela API | 3 séries, 24 anos (2000 a 2023) |
| Fontes distintas de notícias | 15 |
| Tamanho dos textos das notícias | de 76 a 15.641 caracteres (mediana de cerca de 6.400) |

**Fontes das notícias:** viva.com.br, poder360.com.br, Universidade Federal do Paraná, FIA, ufop.br, Sapicuá, O Globo, Migalhas, Brasil de Fato, Blog do IBRE (FGV), Nova Escola, CartaCapital, FIEMG, Abramed e CNN Brasil.

[CONFERIR: se o total de linhas de `noticias_equidade.csv` continua 15 depois de apagar as notícias de teste do POST.]

## 4. Dicionário de dados

### 4.1 `Data/LLM/resumos_llm.csv`

| Coluna | Tipo | Descrição |
|---|---|---|
| `titulo` | texto | Manchete da notícia |
| `fonte` | texto | Veículo ou site de origem |
| `data` | texto | Data de publicação informada pelo feed |
| `base_resumo` | texto | "texto completo" ou "apenas manchete", conforme a validação `texto_valido()` |
| `motivo_base` | texto | Motivo pelo qual o texto foi reprovado (vazio quando aprovado) |
| `resumo` | texto | Resumo de até 3 frases gerado pelo LLM |
| `tema` | texto | Tema de 2 a 4 palavras atribuído pelo LLM |
| `ods` | texto | Números de ODS separados por vírgula (vazio quando não há) |
| `relevancia` | texto | alta, média ou baixa para a pauta de equidade de gênero no trabalho |
| `sentimento` | texto | `positive`, `neutral` ou `negative`, pelo modelo local |
| `confianca_sentimento` | número | Confiança do modelo, de 0 a 1 |
| `erro` | texto | Mensagem de erro da chamada ao LLM (vazio quando deu certo) |

### 4.2 `Data/LLM/corpus_llm.csv`

| Coluna | Tipo | Descrição |
|---|---|---|
| `tipo` | texto | "noticia" ou "indicador" |
| `titulo` | texto | Manchete (notícias) ou "Indicador" |
| `fonte` | texto | Veículo (notícias) ou "World Bank / amostra local" |
| `data` | texto ou número | Data de publicação (notícias) ou ano (indicadores) |
| `conteudo` | texto | Título e texto da matéria, ou o indicador escrito em uma frase |

## 5. Qualidade dos dados

| Aspecto | Resultado |
|---|---|
| Erros técnicos na geração dos resumos | 0 de 15 |
| Notícias aprovadas na validação do texto ("texto completo") | 13 de 15 |
| Notícias resumidas só com a manchete ("apenas manchete") | 2: UFOP e Nova Escola |
| `ods` vazio | 1 notícia (Nova Escola, resumida só com a manchete) |
| `tema` "não informado" | 0 |

**Validação do texto raspado (`texto_valido()` em `resumidor.py`).** No TP5, o campo `base_resumo` só olhava o tamanho do conteúdo e deixou passar um texto que era o menu do site (UFOP). Na versão final, a validação reprova o texto quando:
- é curto demais (menos de 400 caracteres, ou menos de título mais 300 caracteres);
- contém nome de arquivo de imagem (por exemplo, `destaque_2.jpg`);
- tem excesso de reticências (mais de 2 por 1.000 caracteres);
- tem menos de 3 frases completas.

Rodapé, aviso de cookies e "leia também" **não** invalidam o texto, porque a CNN, por exemplo, é uma notícia legítima mesmo com esses elementos. A regra foi calibrada com os dados reais: UFOP reprovada; CNN, UFPR e Abramed aprovadas. O comando `python resumidor.py --so-invalidos` refaz apenas os resumos dos textos reprovados.

**Tratamento aplicado** (em `preparar_corpus.py` e `dados.py`):
- Remoção de espaços repetidos nos textos.
- Junção de título e texto em um único campo.
- Conversão dos indicadores em frases, porque LLMs interpretam texto melhor que tabelas.
- Normalização dos indicadores (formato longo ou largo) com mensagem de erro clara quando falta coluna.
- Cálculo do gap entre a participação de mulheres e de homens.

**Limitações:**
- Amostra pequena (15 notícias), que não permite generalizar os resultados.
- Truncamento em 4.000 caracteres por notícia no envio ao LLM, que afeta os textos mais longos.
- Blocos de "leia mais" ficam misturados ao texto de algumas fontes (UFPR e Abramed).
- Os indicadores do Banco Mundial são anuais e podem ter defasagem de publicação; o corpus de texto continua usando a amostra local de 2015 a 2022.
- Quando a API do Banco Mundial falha, o painel usa a amostra local e avisa isso na tela.

## 6. Integração dos dados

Os dados de RSS (manchetes), de Selenium (texto completo) e dos indicadores foram unificados em um único corpus (`corpus_llm.csv`). Sobre ele, o modelo local acrescentou o sentimento e o LLM acrescentou resumo, tema, ODS e relevância, gerando o `resumos_llm.csv`. É esse arquivo que alimenta os gráficos e as tabelas do dashboard, sem depender de novas chamadas à API.

Os indicadores do Banco Mundial seguem um caminho paralelo: `dados.py` busca as séries pela API, aplica o plano B da amostra local e guarda o resultado em cache (1 hora com a API, 5 minutos com a amostra). `dados_st.py` aplica o `st.cache_data` por cima. O **painel integrado** junta, na mesma tela, o gap entre mulheres e homens, os temas, o sentimento e a contagem de notícias do ODS 5.

## 7. Resultados da análise

| Resultado | Valor |
|---|---|
| Notícias associadas ao ODS 8 | 14 de 15 |
| Notícias associadas ao ODS 5 | 12 de 15 |
| Tema mais frequente | Remuneração (igualdade, desigualdade ou disparidade salarial): 8 de 15 |
| Relevância atribuída pelo LLM | 14 alta, 1 média |
| Sentimento das manchetes | 11 negativo, 4 positivo, 0 neutro |
| Sentimentos com confiança abaixo de 0,50 | 5 de 15 |
| Qualidade dos resumos (13 avaliáveis) | 9 corretos, 4 parciais, 0 errados |

A UFOP e a Nova Escola foram resumidas só com a manchete ("apenas manchete"), então a classificação delas em ODS e relevância vem do título e não do texto da matéria. Nenhuma das duas entra na avaliação manual ("sem base").

O detalhe da avaliação de cada resumo está em `avaliacao_resumos.csv`.

## 8. Indicadores de sucesso do projeto

| Indicador | Meta | Situação |
|---|---|---|
| Indicadores do Banco Mundial integrados | Pelo menos 2 | 3 integrados, com plano B local |
| Manchetes por atualização via scraping | Pelo menos 10 | 15 |
| Insight sem dados fora do prompt | O LLM usa só o texto fornecido | Regras anti-alucinação no prompt; nenhum resumo errado na avaliação |
| Ambiente reprodutível | `requirements.txt`, `.env.example` e amostras | Instalação limpa testada com Python 3.14.7 |

## 9. Ferramentas

Python, pandas, requests, Beautiful Soup, Selenium, Transformers (HuggingFace), FastAPI, Uvicorn, Streamlit, Plotly e API do Groq (`openai/gpt-oss-20b`).

## 10. Uso de IA

O sentimento é calculado por um modelo local da HuggingFace. O resumo, o tema, os ODS, a relevância e o briefing são gerados pelo modelo `openai/gpt-oss-20b` via API do Groq.