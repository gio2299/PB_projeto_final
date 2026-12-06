"""Funções de dados com cache do Streamlit (st.cache_data), usadas pelas páginas do app."""
import pandas as pd
import streamlit as st

import dados


@st.cache_data(ttl=3600, show_spinner="Carregando indicadores...")
def indicadores_com_origem() -> tuple[pd.DataFrame, str]:
    """Indicadores (API do Banco Mundial ou amostra local) e a origem deles."""
    return dados.carregar_indicadores_com_origem()


@st.cache_data(ttl=600)
def noticias() -> pd.DataFrame:
    return dados.carregar_noticias()


@st.cache_data
def _resumos(mtime: float) -> pd.DataFrame:
    return dados.carregar_resumos()


def resumos() -> pd.DataFrame:
    """Resumos do CSV; o cache renova sozinho quando o arquivo muda."""
    mtime = dados.ARQ_RESUMOS.stat().st_mtime if dados.ARQ_RESUMOS.exists() else 0.0
    return _resumos(mtime)
