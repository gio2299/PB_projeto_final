import asyncio
import os
import time
from contextlib import asynccontextmanager
from typing import Optional

import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

import llm
from dados import (ARQ_NOTICIAS, carregar_indicadores, carregar_indicadores_com_origem,
                   carregar_noticias)
from schemas import (
    ErroResposta,
    Estatisticas,
    IndicadorItem,
    MensagemNoticia,
    NoticiaItem,
    RespostaProcessamento,
    ResultadoSentimento,
    StatusGeral,
    StatusModelo,
    TextoEntrada,
)

load_dotenv()

# Configuráveis por variável de ambiente (úteis para demonstrar os erros 504 e 500
# sem alterar o código; veja o README):
#   TIMEOUT_SEGUNDOS=0.001  -> força o erro 504
#   FORCAR_ERRO_500=1       -> força o erro 500
TIMEOUT_SEGUNDOS = float(os.getenv("TIMEOUT_SEGUNDOS", "15"))
FORCAR_ERRO_500 = os.getenv("FORCAR_ERRO_500", "") == "1"
ROTULOS_PT = {"positive": "positivo", "neutral": "neutro", "negative": "negativo"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Carrega o modelo local uma única vez, ao iniciar a API
    llm.carregar_modelo()
    yield


app = FastAPI(
    title="EquidadeJá Brasil API",
    description="Consulta e envio de dados sobre equidade de gênero no trabalho.",
    version="3.0.0",
    lifespan=lifespan,
)


class Noticia(BaseModel):
    titulo: str = Field(..., min_length=1)
    fonte: str = Field(..., min_length=1)
    data: str
    link: str = Field(..., min_length=1)


def para_json(df: pd.DataFrame):
    """Troca valores vazios (NaN) por None, senão o JSON quebra."""
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


@app.get("/", response_model=StatusGeral, tags=["Geral"])
def status():
    """Verifica se a API está no ar."""
    return StatusGeral(status="ok", projeto="EquidadeJá Brasil")


@app.get(
    "/indicadores",
    response_model=list[IndicadorItem],
    tags=["Indicadores"],
    responses={404: {"model": ErroResposta, "description": "Nenhum indicador no período"}},
)
def listar_indicadores(
    ano_inicio: Optional[int] = Query(None, description="Filtra a partir deste ano"),
    ano_fim: Optional[int] = Query(None, description="Filtra até este ano"),
):
    """Retorna os indicadores de gênero (API do Banco Mundial, com amostra local de
    reserva), com filtro opcional por período."""
    df = carregar_indicadores()
    if ano_inicio is not None:
        df = df[df["ano"] >= ano_inicio]
    if ano_fim is not None:
        df = df[df["ano"] <= ano_fim]
    if df.empty:
        raise HTTPException(status_code=404, detail="Nenhum indicador encontrado para o período.")
    return para_json(df)


@app.get(
    "/noticias",
    response_model=list[NoticiaItem],
    tags=["Notícias"],
    responses={404: {"model": ErroResposta, "description": "Nenhuma notícia encontrada"}},
)
def listar_noticias(
    fonte: Optional[str] = Query(None, description="Filtra por fonte (busca parcial)"),
    limite: int = Query(20, ge=1, le=100, description="Máximo de resultados"),
):
    """Retorna as notícias coletadas, com filtro opcional por fonte."""
    df = carregar_noticias()
    if fonte:
        df = df[df["fonte"].str.contains(fonte, case=False, na=False)]
    if df.empty:
        raise HTTPException(status_code=404, detail="Nenhuma notícia encontrada.")
    return para_json(df.head(limite))


@app.post(
    "/noticias",
    status_code=201,
    response_model=MensagemNoticia,
    tags=["Notícias"],
    responses={409: {"model": ErroResposta, "description": "Notícia já cadastrada"}},
)
def adicionar_noticia(noticia: Noticia):
    """Adiciona uma nova notícia ao arquivo de dados."""
    df = carregar_noticias()
    if noticia.link in df["link"].values:
        raise HTTPException(status_code=409, detail="Notícia já cadastrada.")
    novo = pd.DataFrame([noticia.model_dump()])
    pd.concat([df, novo], ignore_index=True).to_csv(ARQ_NOTICIAS, index=False)
    return MensagemNoticia(mensagem="Notícia adicionada com sucesso", total=len(df) + 1)


@app.get(
    "/estatisticas",
    response_model=Estatisticas,
    tags=["Geral"],
    responses={404: {"model": ErroResposta, "description": "Sem indicadores disponíveis"}},
)
def estatisticas():
    """Resumo: total de notícias, média de cada indicador e a origem dos indicadores."""
    ind, origem = carregar_indicadores_com_origem()
    if ind.empty:
        raise HTTPException(status_code=404, detail="Nenhum indicador disponível.")
    return Estatisticas(
        total_noticias=len(carregar_noticias()),
        media_por_indicador=ind.groupby("indicador")["valor"].mean().round(2).to_dict(),
        origem_indicadores=origem,
    )


# ---------------------- ROTAS DO TP4 (LLM local) ----------------------

@app.get("/status_modelo", response_model=StatusModelo, tags=["LLM"])
def status_modelo():
    """Informa se o modelo de linguagem local foi carregado."""
    return StatusModelo(
        api="ok",
        modelo=llm.MODELO,
        modelo_carregado=llm.modelo_carregado(),
    )


@app.post(
    "/processar_texto",
    response_model=RespostaProcessamento,
    tags=["LLM"],
    responses={
        400: {"model": ErroResposta, "description": "Texto inválido (só espaços)"},
        500: {"model": ErroResposta, "description": "Erro interno ao processar"},
        503: {"model": ErroResposta, "description": "Modelo LLM indisponível"},
        504: {"model": ErroResposta, "description": "Tempo limite excedido"},
    },
)
async def processar_texto(entrada: TextoEntrada):
    """Analisa o sentimento de um texto usando o modelo local da HuggingFace."""
    if not llm.modelo_carregado():
        raise HTTPException(
            status_code=503,
            detail=f"Modelo LLM indisponível: {llm.erro_carga()}",
        )

    texto = entrada.texto.strip()
    if not texto:
        raise HTTPException(
            status_code=400,
            detail="O texto não pode conter apenas espaços.",
        )

    inicio = time.perf_counter()
    try:
        if FORCAR_ERRO_500:
            raise RuntimeError("erro simulado (FORCAR_ERRO_500=1)")
        saida = await asyncio.wait_for(
            asyncio.to_thread(llm.classificar, texto),
            timeout=TIMEOUT_SEGUNDOS,
        )
    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=504,
            detail=f"O processamento excedeu {TIMEOUT_SEGUNDOS:g} segundos.",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao processar o texto: {e}",
        )

    rotulo = saida["label"].lower()
    return RespostaProcessamento(
        texto_original=texto,
        tipo_analise="analise_de_sentimento",
        modelo=llm.MODELO,
        resultado=ResultadoSentimento(
            rotulo=rotulo,
            rotulo_pt=ROTULOS_PT.get(rotulo, rotulo),
            confianca=round(saida["score"], 4),
        ),
        tempo_processamento_ms=round((time.perf_counter() - inicio) * 1000, 2),
    )
