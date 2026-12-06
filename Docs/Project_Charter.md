# Project Charter — EquidadeJá Brasil

**Projeto de Bloco:** Inteligência Artificial Aplicada
**Autora:** Giovanna Silva
**Etapa:** Projeto de Bloco Final (consolida os TP1 a TP5)
**Metodologia:** TDSP (Team Data Science Process), com leitura cruzada com o CRISP-DM (seção 12)
**Última atualização:** 06/12/2026
**Repositório:** https://github.com/gio2299/PB_projeto_final

---

## 1. Contexto e problema de negócio

A desigualdade de gênero no mercado de trabalho brasileiro é acompanhada por indicadores oficiais, relatórios de transparência salarial e por uma produção contínua de notícias e artigos. Esse volume é grande, vem de fontes diferentes e está em texto livre, o que dificulta a leitura sistemática por quem precisa tomar decisões com base nele.

**Problema de negócio:** como transformar rapidamente textos jornalísticos e institucionais sobre equidade de gênero no trabalho em informação resumida, classificada e comparável, apoiando decisões de ESG e de políticas de diversidade?

## 2. Objetivos

**Objetivo geral:** automatizar a sumarização de notícias sobre equidade de gênero no trabalho com um LLM, classificando cada uma por tema, ODS, relevância e sentimento, e apresentar o resultado, junto com os indicadores oficiais, em um dashboard interativo.

**Objetivos específicos:**
1. Coletar notícias por RSS e web scraping e organizá-las em um corpus junto com indicadores de gênero.
2. Gerar, com um LLM e engenharia de prompts, resumo, tema, ODS e relevância de cada notícia.
3. Combinar essa saída com o sentimento calculado por um modelo local (TP4).
4. Disponibilizar tudo em um dashboard com dados, gráficos e interação em tempo real com o modelo.
5. Avaliar a qualidade dos resumos comparando-os com os textos originais.
6. Buscar os indicadores direto da API do Banco Mundial e cruzá-los com as notícias em um painel integrado.
7. Expor os dados e o modelo local por uma API FastAPI documentada, com Response Models e tratamento de erros HTTP.

## 3. Escopo

**Dentro do escopo**
- 15 notícias do Google News (RSS), com texto completo extraído por Selenium.
- Indicadores de gênero e trabalho (3 indicadores) buscados na API do Banco Mundial (2000 a 2023), com a amostra local (2015 a 2022) como plano B quando a API falha.
- Resumo individual, tema, ODS, relevância e sentimento de cada notícia.
- Validação automática do texto raspado antes de resumir; texto inadequado vira resumo "apenas manchete", com aviso.
- Briefing executivo gerado a partir de todos os resumos e, no painel integrado, cruzando notícias e indicadores.
- Resumo em tempo real de um texto colado pelo usuário.
- API FastAPI com 7 rotas, Response Models e erros 400, 404, 409, 422, 500, 503 e 504.
- Dashboard Streamlit multipágina (8 páginas) com cache, `session_state` e upload/download.
- Escolha do TP5: **Opção 2, automação de sumarização de textos com LLMs.**

**Fora do escopo**
- Previsão de tendências.
- Relatórios de sustentabilidade em PDF.
- Qualquer decisão automática sem revisão humana. Os resultados são sugestões.

## 4. Stakeholders

| Papel | Quem | Interesse |
|---|---|---|
| **Quem usa** | Analistas de ESG e de RH | Acompanhar a pauta sem ler todos os textos |
| **Quem usa** | Estudantes e pesquisadores | Explorar os dados e os resumos no painel |
| **Quem decide** | Gestores de diversidade e inclusão e de sustentabilidade | Usar o briefing e o painel integrado para priorizar ações e metas |
| **Quem decide** | Formuladores de políticas públicas e de programas de equidade | Embasar a discussão com indicadores e notícias reunidos |
| **Quem é afetado** | Trabalhadoras brasileiras | Beneficiárias de decisões mais bem informadas sobre salário e liderança |
| **Quem é afetado** | Empresas que acompanham a Lei 14.611/2023 | Precisam demonstrar transparência salarial |
| **Equipe e avaliação** | Giovanna Silva (desenvolvimento) e professor (avaliação) | Entrega e avaliação do projeto de bloco |

## 5. Evolução do projeto

O projeto foi construído em etapas, e cada uma alimenta a seguinte:

| Etapa | Entrega |
|---|---|
| Dashboard | Aplicação Streamlit com múltiplas páginas: indicadores, notícias, nuvem de palavras, upload e download, API e sobre |
| API | API FastAPI para consulta e envio de dados (indicadores, notícias e estatísticas) |
| Web scraping | Coleta de manchetes por RSS (Beautiful Soup) e do texto completo das matérias por Selenium |
| Corpus | Preparação de um corpus em CSV para uso com LLMs, com notícias e indicadores transformados em frases |
| TP4 | Análise de sentimento com modelo de linguagem local (HuggingFace), integrada à API |
| TP5 | Sumarização com LLM, avaliação dos resumos e página "Resumos IA" no dashboard |
| **Final** | **Indicadores do Banco Mundial por API, validação do texto raspado, painel integrado, upload robusto, cache, `session_state` e erros HTTP documentados** |

## 6. Como os dados, a IA e a engenharia de prompts resolvem o problema

**Dados.** As manchetes vêm do feed RSS do Google News (requests e Beautiful Soup). O texto completo de cada matéria foi extraído com Selenium. Esses textos, junto com os indicadores de gênero transformados em frases, formam o corpus usado pelo LLM. Para o painel, os indicadores são buscados na API do Banco Mundial.

**Por que um LLM.** Notícias são texto livre. Em uma única chamada, o LLM resume o texto, extrai o tema, associa os ODS e estima a relevância, devolvendo tudo em JSON. Uma regra tradicional não faria isso.

**Combinação de modelos.**

| Tarefa | Modelo | Onde roda |
|---|---|---|
| Sentimento das manchetes | `lxyuan/distilbert-base-multilingual-cased-sentiments-student` | Local (HuggingFace), sem custo e sem internet |
| Resumo, tema, ODS, relevância e briefing | `openai/gpt-oss-20b` | API do Groq, plano gratuito |

Antes dessa escolha, duas opções não funcionaram: o Gemini (plano gratuito indisponível para o projeto, erro 403) e o `llama-3.3-70b-versatile` (erro 404, modelo não disponível na conta). A justificativa completa dos modelos (desempenho, custo computacional e acessibilidade) está em `Justificativa_Modelos.md`.

**Engenharia de prompt.** O prompt usa cinco técnicas:
1. **Papel (system prompt):** analista de políticas públicas e ESG, especialista em equidade de gênero no trabalho.
2. **Regras anti-alucinação:** usar somente o texto, escrever "não informado" quando faltar informação e nunca inventar números, nomes ou datas.
3. **Saída estruturada em JSON** com as chaves `resumo` (até 3 frases), `tema`, `ods` e `relevancia`.
4. **Few-shot:** um exemplo de saída dentro do prompt.
5. **Temperatura baixa:** 0,2 para o resumo e 0,3 para o briefing, para respostas mais estáveis.

**Validação antes do prompt.** A função `texto_valido()` reprova texto curto (menos de 400 caracteres), nome de arquivo de imagem, excesso de reticências e texto com menos de 3 frases completas. Nesses casos, o resumo usa só a manchete e o dashboard mostra um aviso.

**Reprodutibilidade e custo.** Os resumos são gerados em lote e gravados em `Data/LLM/resumos_llm.csv`. O dashboard lê esse arquivo, então somente o briefing e o resumo de um texto novo chamam a API em tempo real. Sem chave do Groq, os resumos já gerados continuam visíveis.

## 7. Alinhamento com os ODS e com o ESG

- **ODS 5 (Igualdade de gênero):** a solução acompanha a participação de mulheres na liderança e a igualdade de oportunidades.
- **ODS 8 (Trabalho decente e crescimento econômico):** a solução acompanha a igualdade de remuneração para trabalho de igual valor.
- **ESG:** o pilar Social (equidade e inclusão) e o pilar de Governança (transparência salarial, exigida pela Lei 14.611/2023) aparecem em quase todas as notícias analisadas.

## 8. Metas, métricas de sucesso e resultados

### 8.1 Metas e status

| Meta | Métrica | Resultado | Status |
|---|---|---|---|
| Coletar dados por scraping e API | Fontes funcionando | RSS, Selenium e API do Banco Mundial (3 indicadores, 2000 a 2023) | Atingida |
| Atualizar notícias por coleta | Notícias por atualização | 15 notícias | Atingida (amostra pequena) |
| Dashboard multipágina | Páginas com gráficos, upload/download, cache e `session_state` | 8 páginas | Atingida |
| API documentada | Rotas, Response Models e erros HTTP | 7 rotas; erros 400, 404, 409, 422, 500, 503 e 504 testados | Atingida |
| Sentimento local | Tempo por texto em CPU | 20 a 35 ms | Atingida |
| Resumos confiáveis | Avaliação manual | 9 corretos, 4 parciais, 0 errados em 13 avaliáveis (69% corretos) | Parcialmente atingida |
| Insights apenas com dados do prompt | Regras anti-alucinação e conferência com as fontes | Nenhum resumo errado; 4 parciais com falhas de interpretação | Parcialmente atingida |
| Ambiente reprodutível | `requirements.txt`, `.env.example`, amostras e README | Instalação limpa testada (Python 3.14.7) | Atingida |
| Aplicação online | Link público | Não publicada; roda localmente, com instruções no README | Não atingida (decisão justificada: o modelo local de ~541 MB e a API não rodam em hospedagem gratuita) |

### 8.2 Resultados da análise

| Métrica | Resultado |
|---|---|
| Resumos gerados sem erro técnico | 15 de 15 |
| Notícias com texto útil para resumir | 13 de 15 |
| Qualidade dos resumos (avaliação manual das 13 avaliáveis) | 9 corretos, 4 parciais, 0 errados (69% corretos) |
| Notícias associadas ao ODS 8 / ao ODS 5 | 14 de 15 / 12 de 15 |
| Tema mais frequente | Remuneração (igualdade, desigualdade ou disparidade salarial): 8 de 15 |
| Relevância atribuída pelo LLM | 14 alta, 1 média |
| Sentimento das manchetes (modelo local) | 11 negativo, 4 positivo, 0 neutro; 5 com confiança abaixo de 0,50 |

**Método da avaliação.** Cada resumo foi comparado com o texto original e classificado como correto, parcial ou errado. Duas notícias ficaram fora da conta por não terem base para verificação (uma só com a manchete e outra cujo texto coletado era o menu do site). O detalhe de cada nota está em `avaliacao_resumos.csv`.

**Erros encontrados nos resumos parciais:**
- Dado numérico mal interpretado: o texto dizia que a participação feminina subiu *para* 40,6%, e o resumo disse que *aumentou* 40,6%.
- Fato trocado: a diferença de participação aumentou na pandemia, e o resumo disse que estagnou.
- Causa simplificada: o custo de cuidados infantis foi apresentado como causa única, quando o texto fala em "alguns dos motivos".
- ODS 5 e 8 atribuídos a um texto que cita apenas a Agenda 2030 de forma geral.

## 9. Riscos e mitigação

| Risco | Como se manifestou | Mitigação |
|---|---|---|
| Alucinação ou interpretação errada | 4 de 13 resumos parciais | Prompt restritivo, temperatura baixa, revisão humana e resultados tratados como sugestões |
| Falha na coleta | Em uma notícia (UFOP), o texto coletado era o menu do site e o campo `base_resumo` indicou "texto completo" | **Mitigado:** `texto_valido()` reprova esse tipo de texto e o resumo passa a ser "apenas manchete", com aviso |
| Texto raspado com blocos extras | "Leia mais" misturado ao texto de algumas fontes (UFPR e Abramed) | Registrar a limitação; no futuro, limpar blocos por fonte |
| Truncamento de texto | Cada notícia é enviada ao LLM com no máximo 4.000 caracteres, e há textos de até cerca de 15 mil | Documentar a limitação; no futuro, resumir em partes |
| Sentimento mede o tom, não o impacto | Manchete com avanço para a equidade classificada como negativa, e o inverso | Mostrar a confiança e tratar como indicador auxiliar |
| Dependência de API externa (Groq) | Troca de provedor e de modelo durante o desenvolvimento, e limites do plano gratuito | Resumos salvos em CSV, para o painel funcionar sem nova chamada |
| API do Banco Mundial fora do ar | Chamadas podem falhar | Plano B com a amostra local inteira (sem misturar fontes), aviso na tela e cache |
| Privacidade e direitos autorais | Textos de notícias públicas são enviados a uma API externa | Uso acadêmico, apenas conteúdo jornalístico público, sem dados pessoais |
| Segurança da chave de API | Chave guardada no arquivo `.env` | `.env` fora do repositório (`.gitignore`), `.env.example` sem a chave e verificação de que nunca foi commitada |

## 10. Ciclo de Ciência de Dados

O projeto cobre o ciclo completo:
1. **Coleta:** RSS, Selenium e API do Banco Mundial.
2. **Preparação:** corpus de notícias e indicadores em frases, com validação do texto raspado.
3. **Modelagem com IA:** sentimento local e sumarização com LLM.
4. **Avaliação:** conferência manual dos resumos contra os textos originais.
5. **Comunicação:** dashboard Streamlit com dados, gráficos e interação com o modelo.

## 11. Cronograma

| Etapa | Foco | Status |
|---|---|---|
| TP1 | Definição do problema, ESG/ODS e primeiro dashboard | Concluída |
| TP2 | Coleta por RSS e Beautiful Soup, API do Banco Mundial e primeiro uso de LLM | Concluída |
| TP3 | Selenium, corpus para LLM, API FastAPI e páginas do Streamlit | Concluída |
| TP4 | Sentimento com modelo local integrado à API; Response Models e erros HTTP | Concluída |
| TP5 | Sumarização com LLM, avaliação dos resumos e página "Resumos IA" | Concluída |
| Final | Consolidação: indicadores por API, painel integrado, validação, cache, documentação e entrega | Concluída em 06/12/2026 |

## 12. Leitura cruzada TDSP e CRISP-DM

| Estágio do TDSP | Fase do CRISP-DM | Neste projeto |
|---|---|---|
| Business Understanding | Entendimento do negócio | Seções 1 a 4 e 7 deste Charter |
| Data Acquisition and Understanding | Entendimento e preparação dos dados | `Data_Summary_Report.md`, `coletor_noticias.py`, `scraping_selenium.py`, `worldbank_api.py`, `preparar_corpus.py` |
| Modeling | Modelagem | `llm.py` (sentimento local) e `resumidor.py` (resumos) |
| Modeling (avaliação) | Avaliação | `avaliacao_resumos.csv` e seção 8 |
| Deployment | Implantação | Seção 13 e `README.md` |
| Customer Acceptance | (fecha o ciclo com o cliente) | Seção 13 |

O detalhe das seis fases do CRISP-DM está em `CRISP-DM.md`.

## 13. Deploy e aceite do cliente

**Deploy.**
- Execução local documentada no `README.md`: API com `uvicorn api:app` e dashboard com `streamlit run app.py`.
- Recursos para rodar localmente: `requirements.txt`, `.env.example`, dados de amostra em `Sample Data/` e dados já processados em `Data/`.
- Aplicação online: não implantada. O modelo local de cerca de 541 MB e a API FastAPI podem não rodar em hospedagem gratuita; as páginas que dependem da API mostram uma mensagem explicando como ligá-la.

**Aceite do cliente (Customer Acceptance).**
- O "cliente" é o professor, que avalia pela rubrica do Projeto de Bloco.
- Os feedbacks dos TP1 a TP5 foram incorporados e estão na tabela "Melhorias a partir do feedback" do `README.md`.
- Observações finais: aguardando a avaliação do professor.

## 14. Entregáveis

- Código: `app.py`, `api.py`, `dados.py`, `dados_st.py`, `llm.py`, `resumidor.py`, `pages/` e os demais arquivos do projeto.
- Dados: `Data/LLM/corpus_llm.csv` e `Data/LLM/resumos_llm.csv`.
- Avaliação: `avaliacao_resumos.csv`.
- Documentação: este Project Charter, o `Data_Summary_Report.md`, o `CRISP-DM.md`, o `Justificativa_Modelos.md`, o `Apresentacao_Solucao_Final.md` (com os prints do dashboard em `Docs/img/`) e o `README.md`.

## 15. Uso de IA

- **Em tempo de execução:** modelo local de sentimento (HuggingFace) e modelo `openai/gpt-oss-20b` via API do Groq, para resumo, tema, ODS, relevância e briefing.