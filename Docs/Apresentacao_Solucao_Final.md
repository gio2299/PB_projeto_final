Apresentação e Argumentação da Solução Final — EquidadeJá Brasil

Projeto de Bloco: Inteligência Artificial Aplicada
Autora: Giovanna Silva
Etapa: Projeto de Bloco Final (apresentação e argumentação da solução final)
Última atualização: 06/12/2026

1. Resumo

O EquidadeJá Brasil é um painel sobre equidade de gênero no mercado de trabalho brasileiro. Na etapa final, o projeto passou a usar um modelo de linguagem (LLM) para resumir automaticamente notícias sobre o tema, classificando cada uma por tema, ODS, relevância e sentimento, e a exibir tudo em um dashboard interativo, junto com os indicadores do Banco Mundial.

Em números: 15 notícias de 15 fontes diferentes foram coletadas, preparadas, resumidas e avaliadas. Na conferência manual, 9 resumos saíram corretos, 4 parciais e nenhum errado (nas 13 notícias com base para verificação). 14 notícias se ligam ao ODS 8 e 12 ao ODS 5. Os indicadores vêm de uma API (Banco Mundial), e as notícias, de RSS e Selenium.

2. O problema de negócio e por que ele importa

A desigualdade de gênero no trabalho gera um fluxo contínuo de notícias, relatórios e dados oficiais. Esse material está em texto livre, vem de fontes diferentes e é grande demais para ser lido por inteiro por quem decide. Analistas de ESG, gestores de RH e de diversidade precisam saber o que está sendo dito, com que dados e com que relevância, sem ler centenas de páginas.

A pergunta do projeto é: como transformar textos sobre equidade de gênero no trabalho em informação resumida, classificada e comparável, apoiando decisões de ESG e de diversidade?

O tema se conecta diretamente a dois Objetivos de Desenvolvimento Sustentável da Agenda 2030:

ODS 5 (Igualdade de gênero): participação feminina na liderança e igualdade de oportunidades.
ODS 8 (Trabalho decente e crescimento econômico): igualdade de remuneração para trabalho de igual valor.

No ESG, o assunto toca o pilar Social (equidade e inclusão) e o de Governança (transparência salarial, exigida pela Lei 14.611/2023).

3. A solução em uma página
Coleta (RSS + Selenium + API do Banco Mundial) → Corpus → Validação do texto → Sentimento (modelo local) → Resumo, tema, ODS e relevância (LLM) → API FastAPI e Dashboard
Etapa	O que foi feito	Por que importa
Coleta	Manchetes do Google News (RSS), texto completo por Selenium e indicadores pela API do Banco Mundial	Sem o texto completo, o resumo seria apenas da manchete
Preparação	Corpus único com 15 notícias e 24 indicadores (transformados em frases)	O LLM interpreta frases melhor que tabelas
Validação	texto_valido() reprova texto curto, menu de site e texto com reticências demais	Evita resumos que parecem confiáveis sem ter base
IA	Sentimento com modelo local; resumo, tema, ODS e relevância com LLM	Cada modelo faz o que faz melhor, com custo baixo
Avaliação	Cada resumo comparado com o texto original	Mostra onde a IA acerta e onde erra
Comunicação	API FastAPI documentada e dashboard Streamlit com dados, gráficos e interação	Leva o resultado a quem decide, sem exigir código

A seguir, cada etapa é justificada.

4. Os dados: reais, de fontes variadas e tratados

Dados reais. Todas as notícias vêm de veículos e instituições reais, como Poder360, O Globo, CartaCapital, CNN Brasil, FGV IBRE, FIEMG, Abramed e universidades federais. Os indicadores de gênero vêm da API do Banco Mundial (2000 a 2023): participação de mulheres e de homens na força de trabalho e assentos ocupados por mulheres no parlamento. Quando a API não responde, o painel usa uma amostra local (2015 a 2022) e avisa isso na tela. As notícias foram publicadas entre 09/03/2022 e 18/09/2026.

Por que dois métodos de coleta de notícias. O RSS é rápido e dá título, fonte, data e link, mas não traz o texto. O Selenium abre cada página e extrai os parágrafos. Juntos, permitem resumir a matéria inteira.

Preparação e qualidade. O texto foi limpo (espaços repetidos removidos) e unificado com os indicadores em um único arquivo, o corpus_llm.csv. A verificação de qualidade revelou algo importante: das 15 notícias, 13 tinham texto útil. Uma trazia só a manchete (Nova Escola) e outra trouxe o menu do site no lugar do artigo (UFOP). Esse achado mostra por que a conferência dos dados vem antes da modelagem: sem ela, o resumo dessas duas notícias pareceria confiável sem ser. Na versão final, essa conferência virou uma regra automática (texto_valido()): textos reprovados são resumidos só com a manchete e aparecem com um aviso amarelo no dashboard.

5. IA e engenharia de prompts: como os modelos geram valor

Dois modelos, duas funções.

Tarefa	Modelo	Onde roda	Justificativa
Sentimento das manchetes	lxyuan/distilbert-base-multilingual-cased-sentiments-student	Local	Rápido (20 a 35 ms por texto), gratuito e funciona sem internet
Resumo, tema, ODS, relevância e briefing	openai/gpt-oss-20b via API do Groq	Nuvem	Exige compreender o texto e devolver resposta estruturada

A escolha dos dois modelos, com os critérios de desempenho, custo computacional e acessibilidade e os modelos descartados, está em Justificativa_Modelos.md.

Engenharia de prompt. O LLM recebe cada notícia dentro de um prompt construído com cinco técnicas:

Papel: analista de políticas públicas e ESG, especialista em equidade de gênero.
Regras anti-alucinação: usar somente o texto, escrever "não informado" quando faltar informação e nunca inventar números, nomes ou datas.
Saída estruturada: JSON com resumo (até 3 frases), tema, ods e relevancia, que alimenta direto o dashboard.
Exemplo no prompt (few-shot): mostra o formato esperado.
Temperatura baixa (0,2): respostas mais estáveis e menos criativas.

Esse desenho transforma texto livre em colunas de uma tabela, que é o que permite filtrar, contar e criar gráficos.

6. O dashboard: simples de usar, com profundidade nos resultados

O dashboard tem 8 páginas, e a navegação é feita pelo menu lateral. A página Resumos IA tem quatro abas e não exige nenhum conhecimento técnico. O uso se resume a três ações: escolher a aba, filtrar por relevância se quiser e clicar em uma notícia ou em um botão. Os dados usam st.cache_data e os resultados ficam guardados em st.session_state, então a tela não perde o que o usuário já fez ao trocar de página.

6.1 Resumos

Lista todas as notícias com o resumo, o tema, os ODS, a relevância e o sentimento de cada uma. Resumos feitos só com a manchete têm um aviso.

Aba Resumos do dashboard

6.2 Gráficos

Mostram o sentimento das manchetes (modelo local) e os temas mais frequentes (LLM).

Gráficos de sentimento e temas

Os ODS associados às notícias aparecem em um gráfico próprio:

Gráfico dos ODS associados às notícias

6.3 Briefing executivo

Com um clique, o LLM resume todos os resumos em um texto curto, com tendências, riscos e recomendações práticas para empresas.

Briefing executivo gerado pelo LLM

6.4 Resumir novo texto

O usuário cola qualquer texto (ou clica em "Usar exemplo") e recebe o resumo em tempo real. Foi testado com um texto fora do tema (sobre leitura), e o sistema respondeu com relevância baixa e nenhum ODS, ou seja, não força uma ligação com a equidade de gênero onde ela não existe.

Resumo em tempo real de um novo texto

6.5 Painel integrado

Nesta página, os indicadores do Banco Mundial e as notícias aparecem juntos. Ela mostra o gráfico de participação de mulheres e de homens com seletor de período e as métricas do gap, os temas e o sentimento das notícias, a contagem de notícias do ODS 5 e um briefing que o LLM gera cruzando indicadores e notícias. Sem chave do Groq, o gráfico continua funcionando e só o briefing fica desativado.

6.6 API

A página API consulta a API FastAPI do projeto e permite testar a análise de sentimento de um texto com o modelo local. As respostas de erro (400, 404, 409, 422, 500, 503 e 504) aparecem com mensagens simples. Os prints dos erros estão em Docs/img/.

7. Insights gerados e relevância para governança e sustentabilidade

O salário é o assunto central. 8 das 15 notícias (53%) têm tema ligado à remuneração, seja igualdade, desigualdade ou disparidade salarial. O dado combina com a prioridade regulatória do período, a Lei da Igualdade Salarial.

A agenda se divide entre os ODS 5 e 8. 14 notícias citam o ODS 8 e 12 citam também o ODS 5. A única sem ODS é a da Nova Escola, que só tinha a manchete. A UFOP também foi resumida só pela manchete, então a ligação dela com os ODS 5 e 8 vem do título e não do texto.

Os números citados nas notícias convergem. Os relatórios mencionados nos textos apontam uma diferença salarial entre mulheres e homens na faixa de 20% a 25%: 21,3% no 5º Relatório de Transparência Salarial (Poder360), 20,9% no 3º relatório (Brasil de Fato) e 25,3% no rendimento médio do 1º trimestre de 2025 (FIEMG). Na liderança, a CartaCapital cita que apenas 17,4% das empresas brasileiras têm uma mulher na presidência. O painel reúne essas fontes em um só lugar, algo que exigiria a leitura de todos os textos.

Notícias e indicadores no mesmo lugar. O painel integrado coloca a série do Banco Mundial (participação de mulheres e de homens na força de trabalho) ao lado do que a imprensa está dizendo. Assim, quem decide vê o dado oficial e o debate público na mesma tela.

O briefing traduz os dados em ação. Ele recomenda, por exemplo, manter a transparência salarial semestral e criar programas de mentoria para ampliar a liderança feminina, ligando cada ação ao ODS correspondente. Isso conecta a análise de dados a uma decisão de governança.

O sentimento mostra o tom do debate. 11 manchetes saíram negativas e 4 positivas, o que reflete uma pauta dominada pelas desigualdades que persistem.

8. Avaliação: quão confiáveis são os resultados

Cada resumo foi comparado com o texto original, incluindo conferência dos números, leis e nomes citados.

Avaliação	Quantidade	Significado
Correto	9	Conteúdo e números conferem com o texto
Parcial	4	Correto na maior parte, com um detalhe mal interpretado
Errado	0	Nenhum resumo inventou informação
Sem base	2	Texto coletado inadequado (UFOP e Nova Escola), impossível de verificar e hoje resumidos como "apenas manchete"

O que os erros ensinam. Os 4 resumos parciais tiveram falhas de interpretação, não invenções: um dado de "subiu para 40,6%" virou "aumentou 40,6%"; uma diferença que aumentou na pandemia foi descrita como estagnada; o custo de cuidados infantis foi apresentado como causa única, quando o texto fala em "alguns dos motivos"; e ODS foram atribuídos a um texto que cita só a Agenda 2030. A conclusão prática é que o resumo automático acelera a leitura e ajuda a priorizar, mas os números devem ser conferidos na fonte antes de uma decisão. O detalhe de cada nota está em avaliacao_resumos.csv.

Confiabilidade técnica. A API devolve respostas tipadas (Response Models) e erros HTTP com mensagens claras. Os erros 500 e 504 foram provocados de propósito por variáveis de ambiente (FORCAR_ERRO_500 e TIMEOUT_SEGUNDOS) para demonstrar o tratamento, e os prints estão em Docs/img/.

9. Limitações

Limitações

Amostra pequena (15 notícias): os percentuais não devem ser generalizados.
Cada notícia é enviada ao LLM com no máximo 4.000 caracteres, e há textos de até cerca de 15 mil.
O sentimento mede o tom das palavras da manchete, não o impacto para a equidade. Por exemplo, uma manchete sobre o avanço de empresas com políticas de equidade saiu como negativa.
Em algumas fontes (UFPR e Abramed), blocos de "leia mais" ainda ficam misturados ao texto raspado.
A geração de resumos novos depende de uma API de IA em nuvem (Groq).

O que já foi resolvido a partir do TP5

A coleta que falhou (UFOP) agora é detectada automaticamente pela validação do texto.
Os resumos foram cruzados com os indicadores oficiais no painel integrado.
Os indicadores passaram a vir da API do Banco Mundial, com plano B local.

10. Conclusão

O projeto demonstra o ciclo completo da Ciência de Dados: coletou dados reais por RSS, web scraping e API, preparou e verificou sua qualidade, aplicou IA com engenharia de prompts para transformar texto livre em informação estruturada, avaliou os resultados contra as fontes e comunicou tudo em uma API documentada e em um dashboard simples. A solução resolve o problema de negócio ao reduzir o esforço de acompanhar a pauta de equidade de gênero e ao ligar cada notícia aos ODS 5 e 8 e às práticas de ESG, sempre com a ressalva de que os resultados são sugestões e devem ser revisados por uma pessoa.

11. Uso de IA
Em tempo de execução: modelo local de sentimento (HuggingFace) e modelo openai/gpt-oss-20b via API do Groq, para resumo, tema, ODS, relevância e briefing.