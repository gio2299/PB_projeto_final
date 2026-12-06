import os

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API_URL = os.getenv("API_URL", "http://localhost:8000").rstrip("/")

st.title("🔌 Dados via API (FastAPI)")
st.caption(f"Esta página consome a API em {API_URL}. Para rodar localmente: "
           "`uvicorn api:app --port 8000` (outro terminal). Documentação: "
           f"{API_URL}/docs")

MENSAGENS = {
    400: "Texto inválido: ele não pode conter só espaços.",
    404: "Nada encontrado para esse pedido.",
    409: "Esse item já está cadastrado.",
    422: "Dados inválidos: o texto precisa ter de 3 a 5000 caracteres.",
    500: "Erro interno ao processar o texto.",
    503: "O modelo de linguagem local não está disponível na API.",
    504: "O processamento demorou demais e foi interrompido (tempo limite).",
}


def chamar(metodo: str, caminho: str, **kwargs):
    """Chama a API e devolve (resposta, erro_amigavel)."""
    try:
        return requests.request(metodo, f"{API_URL}{caminho}", timeout=30, **kwargs), None
    except requests.exceptions.ConnectionError:
        return None, f"Não foi possível conectar à API em {API_URL}. Ela está rodando?"
    except requests.exceptions.Timeout:
        return None, "A API demorou demais para responder."


def detalhe(resp) -> str:
    try:
        return str(resp.json().get("detail", ""))
    except ValueError:
        return resp.text[:200]


resp, erro = chamar("GET", "/")
if erro:
    st.error(erro + " Inicie o servidor FastAPI em outro terminal e recarregue a página.")
    st.stop()
st.success(f"API online: {resp.json()}")

# ------------------------------ GET /noticias ------------------------------
st.subheader("GET /noticias")
fonte = st.text_input("Filtrar por fonte (opcional)")
limite = st.slider("Limite", 1, 50, 10)
resp, erro = chamar("GET", "/noticias", params={"fonte": fonte or None, "limite": limite})
if erro:
    st.error(erro)
elif resp.status_code == 200:
    st.dataframe(pd.DataFrame(resp.json()))
elif resp.status_code == 404:
    st.info("Nenhuma notícia encontrada para esse filtro.")
else:
    st.error(f"Erro {resp.status_code}: {detalhe(resp)}")

# ---------------------------- GET /estatisticas ----------------------------
st.subheader("GET /estatisticas")
resp, erro = chamar("GET", "/estatisticas")
if erro:
    st.error(erro)
elif resp.status_code == 200:
    st.json(resp.json())
else:
    st.warning(f"{MENSAGENS.get(resp.status_code, 'Erro')} ({resp.status_code})")

# ----------------------------- POST /noticias ------------------------------
st.subheader("POST /noticias: adicionar notícia")
with st.form("nova_noticia"):
    titulo = st.text_input("Título")
    fonte_n = st.text_input("Fonte")
    data = st.text_input("Data")
    link = st.text_input("Link")
    if st.form_submit_button("Enviar"):
        if not (titulo.strip() and fonte_n.strip() and link.strip()):
            st.warning("Preencha título, fonte e link.")
        else:
            r, erro = chamar("POST", "/noticias", json={
                "titulo": titulo, "fonte": fonte_n, "data": data, "link": link})
            if erro:
                st.error(erro)
            elif r.status_code == 201:
                st.success(r.json())
            else:
                st.error(f"{MENSAGENS.get(r.status_code, 'Erro')} ({r.status_code}): {detalhe(r)}")

# ------------------------- POST /processar_texto ---------------------------
st.subheader("POST /processar_texto: sentimento com o modelo local")
st.caption("Usa o modelo multilíngue da HuggingFace que roda na própria API, sem chave.")
st.session_state.setdefault("ultimo_sentimento", None)
texto = st.text_area("Texto para análise de sentimento", key="texto_sentimento",
                     placeholder="Ex.: Brasil avança pouco na igualdade salarial entre mulheres e homens")
if st.button("Analisar sentimento"):
    r, erro = chamar("POST", "/processar_texto", json={"texto": texto})
    if erro:
        st.session_state["ultimo_sentimento"] = {"erro": erro}
    elif r.status_code == 200:
        st.session_state["ultimo_sentimento"] = {"dados": r.json()}
    else:
        st.session_state["ultimo_sentimento"] = {
            "erro": f"{MENSAGENS.get(r.status_code, 'Erro inesperado')} ({r.status_code}). "
                    f"Detalhe: {detalhe(r)}"}

ultimo = st.session_state["ultimo_sentimento"]
if ultimo:
    if "erro" in ultimo:
        st.error(ultimo["erro"])
    else:
        res = ultimo["dados"]["resultado"]
        c1, c2, c3 = st.columns(3)
        c1.metric("Sentimento", res["rotulo_pt"])
        c2.metric("Confiança", f"{res['confianca']:.0%}")
        c3.metric("Tempo", f"{ultimo['dados']['tempo_processamento_ms']:.0f} ms")
        st.caption(f"Modelo: {ultimo['dados']['modelo']}")
