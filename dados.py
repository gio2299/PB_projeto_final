"""Carregamento de dados do projeto (sem dependência do Streamlit: usado pela API e pelo app).

Indicadores: tenta a API do Banco Mundial (2000-2023, via worldbank_api.py) e, se não
houver internet ou a API falhar, usa a amostra local em Sample Data/ (fallback).
Defina INDICADORES_FONTE=amostra no .env para forçar a amostra local.
"""
import os
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
ARQ_NOTICIAS = ROOT / "Data" / "Processed" / "noticias_equidade.csv"
ARQ_CORPUS = ROOT / "Data" / "Processed" / "corpus_noticias.txt"
ARQ_COMPLETAS = ROOT / "Data" / "Processed" / "noticias_completas.csv"
ARQ_RESUMOS = ROOT / "Data" / "LLM" / "resumos_llm.csv"
ARQ_INDICADORES = ROOT / "Sample Data" / "amostra_indicadores_genero.csv"

ANO_INICIO, ANO_FIM = 2000, 2023
ORIGEM_API = f"API do Banco Mundial ({ANO_INICIO}-{ANO_FIM})"
ORIGEM_AMOSTRA = "Amostra local (Sample Data)"
COLUNAS_INDICADORES = ["ano", "valor", "indicador"]

# cache simples em memória (a API FastAPI não usa Streamlit): guarda o resultado por um tempo
_cache = {"t": 0.0, "ttl": 0, "res": None}


def carregar_noticias() -> pd.DataFrame:
    if ARQ_NOTICIAS.exists():
        return pd.read_csv(ARQ_NOTICIAS)
    return pd.DataFrame(columns=["titulo", "fonte", "data", "link"])


def carregar_corpus() -> str:
    if ARQ_CORPUS.exists():
        return ARQ_CORPUS.read_text(encoding="utf-8")
    return ""


def carregar_resumos() -> pd.DataFrame:
    """Resumos já gerados pelo LLM (CSV). Vazio se o arquivo não existir."""
    if ARQ_RESUMOS.exists():
        return pd.read_csv(ARQ_RESUMOS, dtype=str, keep_default_na=False)
    return pd.DataFrame()


# ---------------------------- INDICADORES ----------------------------

def normalizar_indicadores(df: pd.DataFrame) -> pd.DataFrame:
    """Converte um CSV de indicadores para o formato longo: ano, valor, indicador.

    Aceita o formato longo (colunas ano/valor/indicador) ou o largo (coluna 'ano' e uma
    coluna numérica por indicador). Levanta ValueError com mensagem clara se não der."""
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    df.columns = [c.lower() if c.lower() in COLUNAS_INDICADORES else c for c in df.columns]
    if "ano" not in df.columns:
        raise ValueError("O arquivo precisa ter uma coluna 'ano'.")
    if {"valor", "indicador"}.issubset(df.columns):
        longo = df[COLUNAS_INDICADORES].copy()
    else:
        outras = [c for c in df.columns if c != "ano"]
        if not outras:
            raise ValueError("Além de 'ano', envie colunas com os valores dos indicadores "
                             "(ou as colunas 'indicador' e 'valor').")
        longo = df.melt(id_vars="ano", value_vars=outras, var_name="indicador", value_name="valor")
    longo["ano"] = pd.to_numeric(longo["ano"], errors="coerce")
    longo["valor"] = pd.to_numeric(longo["valor"], errors="coerce")
    longo = longo.dropna(subset=["ano", "valor"])
    if longo.empty:
        raise ValueError("Nenhuma linha com 'ano' e 'valor' numéricos foi encontrada.")
    longo["ano"] = longo["ano"].astype(int)
    longo["indicador"] = longo["indicador"].astype(str)
    return longo.sort_values(["indicador", "ano"]).reset_index(drop=True)


def _amostra_local() -> pd.DataFrame:
    if ARQ_INDICADORES.exists():
        df = pd.read_csv(ARQ_INDICADORES)
    else:
        df = pd.DataFrame({
            "Ano": [2018, 2019, 2020, 2021, 2022],
            "Taxa de Participação Feminina (%)": [53.2, 54.1, 51.5, 52.8, 53.9],
            "Taxa de Participação Masculina (%)": [73.5, 73.8, 71.2, 72.0, 72.8],
        })
    return normalizar_indicadores(df)


def _buscar_banco_mundial():
    """Devolve o DataFrame da API ou None se algo falhar (sem internet, API fora do ar...)."""
    try:
        from worldbank_api import INDICATORS, fetch_indicator
    except Exception:
        return None
    quadros = []
    for codigo in INDICATORS:
        q = fetch_indicator(indicator=codigo, start_year=ANO_INICIO, end_year=ANO_FIM)
        if q.empty:
            return None  # falhou: usa a amostra inteira, para não misturar fontes
        quadros.append(q)
    return pd.concat(quadros, ignore_index=True)[COLUNAS_INDICADORES]


def carregar_indicadores_com_origem(forcar_amostra: bool = False) -> tuple[pd.DataFrame, str]:
    """Devolve (indicadores no formato ano/valor/indicador, texto dizendo de onde vieram)."""
    if forcar_amostra or os.getenv("INDICADORES_FONTE", "").lower() == "amostra":
        return _amostra_local(), ORIGEM_AMOSTRA
    agora = time.time()
    if _cache["res"] is not None and agora - _cache["t"] < _cache["ttl"]:
        return _cache["res"]
    df = _buscar_banco_mundial()
    if df is not None:
        res, ttl = (df, ORIGEM_API), 3600
    else:
        res, ttl = (_amostra_local(), ORIGEM_AMOSTRA), 300  # tenta a API de novo em 5 min
    _cache.update(t=agora, ttl=ttl, res=res)
    return res


def carregar_indicadores() -> pd.DataFrame:
    """Devolve sempre as colunas: ano, valor, indicador."""
    return carregar_indicadores_com_origem()[0]


def _serie(df: pd.DataFrame, termos_genero: tuple) -> pd.DataFrame:
    for nome in df["indicador"].unique():
        n = nome.lower()
        if "particip" in n and any(t in n for t in termos_genero) and "parlament" not in n:
            return df[df["indicador"] == nome][["ano", "valor"]]
    return pd.DataFrame(columns=["ano", "valor"])


def calcular_gap(df: pd.DataFrame) -> pd.DataFrame:
    """Participação feminina x masculina na força de trabalho e o gap (p.p.), ano a ano.
    Funciona com os nomes de indicador da API e da amostra local."""
    fem = _serie(df, ("mulher", "femin")).rename(columns={"valor": "mulheres"})
    masc = _serie(df, ("homen", "mascul")).rename(columns={"valor": "homens"})
    if fem.empty or masc.empty:
        return pd.DataFrame(columns=["ano", "mulheres", "homens", "gap_pontos_percentuais"])
    g = pd.merge(fem, masc, on="ano", how="inner")
    g["gap_pontos_percentuais"] = g["homens"] - g["mulheres"]
    return g.sort_values("ano").reset_index(drop=True)


def resumo_indicadores_texto(df: pd.DataFrame, origem: str = "") -> str:
    """Texto curto com os números oficiais, para entrar no prompt do briefing
    (o LLM usa só estes números, sem inventar)."""
    g = calcular_gap(df)
    if g.empty:
        return ""
    a, b = g.iloc[0], g.iloc[-1]
    linhas = [
        f"- Participação feminina na força de trabalho: {a.mulheres:.1f}% em {int(a.ano)} "
        f"e {b.mulheres:.1f}% em {int(b.ano)}.",
        f"- Participação masculina: {a.homens:.1f}% em {int(a.ano)} e {b.homens:.1f}% em {int(b.ano)}.",
        f"- Gap (homens - mulheres): {a.gap_pontos_percentuais:.1f} p.p. em {int(a.ano)} "
        f"e {b.gap_pontos_percentuais:.1f} p.p. em {int(b.ano)}.",
    ]
    if origem:
        linhas.append(f"- Fonte dos números: {origem}.")
    return "\n".join(linhas)
