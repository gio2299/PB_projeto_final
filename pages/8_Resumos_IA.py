import pandas as pd
import plotly.express as px
import streamlit as st

import resumidor

st.set_page_config(page_title="Resumos com IA", page_icon="🤖", layout="wide")
st.title("🤖 Resumos com IA")
st.caption("Coleta (RSS + Selenium) → corpus → validação do texto → sentimento (modelo local) → resumo (LLM) → insights")

EXEMPLO_TITULO = "Relatório de transparência salarial mostra diferença entre mulheres e homens"
EXEMPLO_TEXTO = (
    "A Lei de Igualdade Salarial (Lei 14.611/2023) obriga empresas com 100 ou mais empregados "
    "a publicar relatórios de transparência salarial a cada seis meses. O 3º relatório apontou "
    "que as mulheres recebem, em média, 20,9% menos que os homens. Especialistas destacam que "
    "a divulgação dos dados ajuda as empresas a identificar desigualdades e a definir metas de "
    "equidade. (Texto de exemplo, para testar a ferramenta.)"
)


@st.cache_data(show_spinner=False)
def carregar_resumos(caminho: str, versao: float) -> pd.DataFrame:
    """Lê o CSV de resumos. `versao` (data de modificação do arquivo) renova o cache quando o CSV muda."""
    return pd.read_csv(caminho, dtype=str, keep_default_na=False)


def usar_exemplo():
    st.session_state["novo_titulo"] = EXEMPLO_TITULO
    st.session_state["novo_texto"] = EXEMPLO_TEXTO


if not resumidor.ARQ_RESUMOS.exists():
    st.warning("Ainda não há resumos. Rode `python resumidor.py` no terminal e recarregue a página.")
    st.stop()

df = carregar_resumos(str(resumidor.ARQ_RESUMOS), resumidor.ARQ_RESUMOS.stat().st_mtime)
ok = df[df["erro"] == ""]
tem_chave = resumidor.tem_chave()
if not tem_chave:
    st.info("Sem `GROQ_API_KEY` no `.env`: os resumos já gerados aparecem normalmente; "
            "o briefing e o resumo de texto novo ficam desativados.")

c1, c2, c3, c4 = st.columns(4)
c1.metric("Notícias resumidas", len(ok))
c2.metric("Texto completo (validado)", int((ok["base_resumo"] == "texto completo").sum()))
c3.metric("Apenas manchete", int((ok["base_resumo"] == "apenas manchete").sum()))
c4.metric("Relevância alta", int((ok["relevancia"] == "alta").sum()))

tab1, tab2, tab3, tab4 = st.tabs(["Resumos", "Gráficos", "Briefing executivo", "Resumir novo texto"])

with tab1:
    filtro = st.multiselect("Relevância", ["alta", "média", "baixa"])
    d = ok[ok["relevancia"].isin(filtro)] if filtro else ok
    st.download_button("⬇️ Baixar resumos (CSV)", d.to_csv(index=False).encode("utf-8-sig"),
                       file_name="resumos_equidadeja.csv", mime="text/csv")
    for _, r in d.iterrows():
        titulo_curto = r["titulo"].removesuffix(f" - {r['fonte']}")
        with st.expander(f"{titulo_curto}  ·  {r['fonte']}"):
            if r["base_resumo"] == "apenas manchete":
                st.warning("Resumo feito só com a manchete: o texto da página não pôde ser usado.")
            st.write(r["resumo"])
            base = r["base_resumo"]
            if base == "apenas manchete" and r.get("motivo_base", ""):
                base += f" ({r['motivo_base']})"
            st.caption(f"Tema: {r['tema']} | ODS: {r['ods'] or '-'} | Relevância: {r['relevancia']} | "
                       f"Sentimento (modelo local): {r['sentimento']} ({r['confianca_sentimento']}) | "
                       f"Base: {base}")

with tab2:
    g1, g2 = st.columns(2)
    sent = ok["sentimento"].value_counts().reset_index()
    sent.columns = ["sentimento", "quantidade"]
    g1.plotly_chart(px.bar(sent, x="sentimento", y="quantidade", title="Sentimento das manchetes (modelo local)"))
    temas = ok[ok["tema"] != ""]["tema"].str.lower().value_counts().head(10).reset_index()
    temas.columns = ["tema", "quantidade"]
    g2.plotly_chart(px.bar(temas, x="quantidade", y="tema", orientation="h", title="Temas mais frequentes (LLM)"))
    ods = ok["ods"].astype(str).str.split(",").explode().str.strip()
    ods = ods[ods.str.isdigit()].value_counts().reset_index()
    ods.columns = ["ODS", "quantidade"]
    if not ods.empty:
        ods = ods.sort_values("ODS", key=lambda c: c.astype(int))
        ods["ODS"] = "ODS " + ods["ODS"].astype(str)
        fig_ods = px.bar(ods, x="ODS", y="quantidade", title="ODS associados às notícias")
        fig_ods.update_xaxes(type="category")  # evita o eixo numérico (4, 5, 6...)
        st.plotly_chart(fig_ods)

with tab3:
    st.write("Gera um resumo único a partir de todos os resumos individuais.")
    if st.button("Gerar briefing", disabled=not tem_chave):
        with st.spinner("Consultando o LLM..."):
            try:
                st.session_state["briefing"] = resumidor.gerar_briefing(ok["resumo"].tolist())
            except resumidor.ErroLLM as e:
                st.error(f"Não foi possível gerar o briefing: {e}")
            except Exception as e:
                st.error(f"Erro inesperado: {e}")
    if "briefing" in st.session_state:
        st.info(st.session_state["briefing"])

with tab4:
    st.write("Cole uma notícia ou relatório. Se o texto parecer incompleto (menu, rodapé), "
             "o resumo usa só o título.")
    st.button("Usar exemplo", on_click=usar_exemplo)
    titulo = st.text_input("Título", key="novo_titulo",
                           placeholder="Ex.: " + EXEMPLO_TITULO)
    texto = st.text_area("Texto da notícia/relatório", key="novo_texto", height=200,
                         placeholder="Cole aqui o texto completo da notícia ou relatório.")
    if st.button("Resumir", disabled=not tem_chave) and (titulo or texto):
        titulo_final = titulo or texto[:80]
        texto_final, base, motivo = resumidor.preparar_texto(titulo_final, texto)
        with st.spinner("Consultando o LLM..."):
            try:
                st.session_state["ultimo_resumo"] = {
                    **resumidor.resumir_noticia(titulo_final, texto_final),
                    "base": base + (f" ({motivo})" if motivo else "")}
            except resumidor.ErroLLM as e:
                st.session_state.pop("ultimo_resumo", None)
                st.error(f"Não foi possível resumir: {e}")
            except Exception as e:
                st.session_state.pop("ultimo_resumo", None)
                st.error(f"Erro inesperado: {e}")
    res = st.session_state.get("ultimo_resumo")
    if res:
        st.write(res["resumo"])
        st.caption(f"Tema: {res['tema']} | ODS: {', '.join(map(str, res['ods'])) or '-'} | "
                   f"Relevância: {res['relevancia']} | Base: {res['base']}")
