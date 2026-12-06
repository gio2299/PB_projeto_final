import io
import pandas as pd
import plotly.express as px
import streamlit as st

import dados
import dados_st

st.title("📁 Upload e Download de Arquivos")

TAMANHO_MAX_MB = 5
EXEMPLO_CSV = ("ano,indicador,valor\n"
               "2020,Meu indicador (%),50.1\n"
               "2021,Meu indicador (%),51.4\n"
               "2022,Meu indicador (%),52.0\n")

# Estado de sessão: o arquivo enviado e seu nome sobrevivem aos reruns do Streamlit
st.session_state.setdefault("dados_usuario", None)
st.session_state.setdefault("nome_arquivo_usuario", None)


def ler_csv(arquivo) -> pd.DataFrame:
    """Lê o CSV enviado, validando tamanho, codificação e conteúdo."""
    if arquivo.size > TAMANHO_MAX_MB * 1024 * 1024:
        raise ValueError(f"Arquivo grande demais (máximo {TAMANHO_MAX_MB} MB).")
    bruto = arquivo.getvalue()
    if not bruto.strip():
        raise ValueError("O arquivo está vazio.")
    for codificacao in ("utf-8-sig", "latin-1"):
        try:
            df = pd.read_csv(io.BytesIO(bruto), sep=None, engine="python",
                             encoding=codificacao)
            break
        except UnicodeDecodeError:
            continue
        except (pd.errors.ParserError, pd.errors.EmptyDataError) as e:
            raise ValueError(f"Não foi possível ler o CSV: {e}") from e
    else:
        raise ValueError("Codificação não reconhecida. Salve o CSV como UTF-8.")
    return dados.normalizar_indicadores(df)  # valida colunas e converte para ano/valor/indicador


col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Upload de CSV")
    st.caption("Formato: colunas `ano`, `indicador` e `valor` (ou `ano` + uma coluna por indicador).")
    st.download_button("📄 Baixar modelo de CSV", EXEMPLO_CSV.encode("utf-8"),
                       "modelo_indicadores.csv", "text/csv")
    arq = st.file_uploader("Envie um CSV com indicadores complementares", type=["csv"])
    if arq is not None and arq.name != st.session_state["nome_arquivo_usuario"]:
        try:
            st.session_state["dados_usuario"] = ler_csv(arq)
            st.session_state["nome_arquivo_usuario"] = arq.name
            st.success(f"'{arq.name}' carregado e guardado no Session State.")
        except ValueError as erro:
            st.error(f"Arquivo recusado: {erro}")
    if st.session_state["dados_usuario"] is not None:
        st.caption(f"Arquivo em uso: **{st.session_state['nome_arquivo_usuario']}**")
        st.write("Pré-visualização (5 primeiras linhas):")
        st.dataframe(st.session_state["dados_usuario"].head())
        if st.button("Remover arquivo enviado"):
            st.session_state["dados_usuario"] = None
            st.session_state["nome_arquivo_usuario"] = None
            st.rerun()

with col2:
    st.subheader("2. Download dos Dados")
    st.download_button("📥 Baixar notícias (CSV)",
                       dados_st.noticias().to_csv(index=False).encode("utf-8"),
                       "noticias_equidade.csv", "text/csv")
    ind, origem = dados_st.indicadores_com_origem()
    st.download_button("📥 Baixar indicadores (CSV)",
                       ind.to_csv(index=False).encode("utf-8"),
                       "indicadores.csv", "text/csv")
    st.caption(f"Indicadores: {origem}")

# Os dados enviados entram no gráfico
usuario = st.session_state["dados_usuario"]
if usuario is not None:
    st.subheader("3. Gráfico com os seus dados")
    comparar = st.checkbox("Comparar com os indicadores oficiais", value=False)
    base = usuario.assign(origem="Seu arquivo")
    if comparar:
        base = pd.concat([base, ind.assign(origem="Oficial")], ignore_index=True)
    fig = px.line(base, x="ano", y="valor", color="indicador", line_dash="origem", markers=True,
                  labels={"ano": "Ano", "valor": "Valor", "indicador": "Indicador"})
    st.plotly_chart(fig)
    st.download_button("📥 Baixar seus dados normalizados (CSV)",
                       usuario.to_csv(index=False).encode("utf-8"),
                       "seus_dados_normalizados.csv", "text/csv")
