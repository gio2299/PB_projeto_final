from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------------------- TP4: análise de sentimento (LLM local) ----------------------

class TextoEntrada(BaseModel):
    texto: str = Field(..., min_length=3, max_length=5000,
                       examples=["Brasil avança pouco na igualdade salarial entre mulheres e homens"])

class ResultadoSentimento(BaseModel):
    rotulo: Literal["positive", "neutral", "negative"]
    rotulo_pt: str
    confianca: float = Field(..., ge=0, le=1)

class RespostaProcessamento(BaseModel):
    texto_original: str
    tipo_analise: Literal["analise_de_sentimento"]
    modelo: str
    resultado: ResultadoSentimento
    tempo_processamento_ms: float

class ErroResposta(BaseModel):
    detail: str

class StatusModelo(BaseModel):
    api: str
    modelo: str
    modelo_carregado: bool


# ---------------------- Rotas de dados (Response Models) ----------------------

class StatusGeral(BaseModel):
    status: str
    projeto: str

class IndicadorItem(BaseModel):
    ano: int
    valor: Optional[float] = None
    indicador: str

class NoticiaItem(BaseModel):
    titulo: Optional[str] = None
    fonte: Optional[str] = None
    data: Optional[str] = None
    link: Optional[str] = None

class MensagemNoticia(BaseModel):
    mensagem: str
    total: int

class Estatisticas(BaseModel):
    total_noticias: int
    media_por_indicador: dict[str, float]
    origem_indicadores: str
