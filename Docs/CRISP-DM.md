# CRISP-DM: EquidadeJá Brasil

Mapeamento das seis fases do CRISP-DM para o projeto. As fases foram revisitadas ao longo dos TP1 a TP5, então o ciclo é iterativo.

## 1. Entendimento do negócio

- **Problema:** desigualdade de gênero no mercado de trabalho brasileiro e dificuldade de acompanhar, em um só lugar, indicadores oficiais e notícias sobre o tema.
- **ESG/ODS:** pilar Social; ODS 5 (igualdade de gênero) e ODS 8 (trabalho decente).
- **Objetivos:**
  1. Reunir indicadores e notícias de fontes abertas.
  2. Medir o tom das notícias (sentimento) e resumi-las com LLM.
  3. Cruzar indicadores e notícias em um painel para apoio à decisão.
- **Critérios de sucesso:** dados coletados por scraping e API; API documentada; dashboard replicável localmente; resumos avaliados manualmente.

## 2. Entendimento dos dados

| Fonte | Método | Conteúdo |
|---|---|---|
| Portais de notícias | RSS + Beautiful Soup | manchetes e links |
| Páginas dinâmicas | Selenium | texto das matérias |
| Banco Mundial | API | 3 indicadores, 2000 a 2023 |

- Volume: 15 notícias; 14 com texto; 13 com texto útil.
- Problemas encontrados: textos curtos ou truncados, listas de destaques e nomes de imagem misturados ao texto (caso da UFOP), blocos "leia mais" (UFPR, Abramed).
- Detalhes em `Data_Summary_Report.md`.

## 3. Preparação dos dados

- `preparar_corpus.py` consolida as notícias em `Data/LLM/corpus_llm.csv`.
- Truncamento do texto em 4.000 caracteres.
- `texto_valido()` (em `resumidor.py`): reprova texto com menos de 400 caracteres, nome de arquivo de imagem, excesso de reticências ou menos de 3 frases completas.
- `dados.normalizar_indicadores()`: aceita formato longo ou largo e dá erro claro se faltar coluna.
- `dados.calcular_gap()`: calcula a diferença entre participação de mulheres e de homens.

## 4. Modelagem

- **Sentimento:** `lxyuan/distilbert-base-multilingual-cased-sentiments-student`, local, em CPU.
- **Resumo e briefing:** `openai/gpt-oss-20b` via Groq, com saída JSON estruturada e regra para não inventar informações.
- Modelos descartados e motivos em `Justificativa_Modelos.md`.

## 5. Avaliação

- Avaliação manual dos resumos (`avaliacao_resumos.csv`): 13 avaliáveis, com 9 corretos, 4 parciais e 0 errados. A UFOP e a Nova Escola ficaram como "sem base" (texto coletado inadequado) e hoje são resumidas como "apenas manchete".
- Latência do sentimento local: 20 a 33 ms por texto.
- Testes da API: respostas 200, 400, 404, 409, 422, 500, 503 e 504 verificadas (prints em `Docs/img/`).
- Limitações: amostra pequena; sentimento mede o tom da manchete.

## 6. Implantação (Deploy)

- Execução local documentada no `README.md`, com `requirements.txt`, `.env.example` e dados de amostra.
- Repositório: https://github.com/gio2299/PB_projeto_final
- Aplicação online: não implantada. O modelo local de ~541 MB e a API FastAPI podem não rodar em hospedagem gratuita; motivos no `README.md`.
- Operação: API FastAPI (`uvicorn api:app`) e dashboard Streamlit (`streamlit run app.py`).
