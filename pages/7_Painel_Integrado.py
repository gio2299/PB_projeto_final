import plotly.express as px
import streamlit as st

import dados
import dados_st

st.title("🔗 Painel integrado: indicadores + notícias")
st.caption("Cruza os números oficiais (Banco Mundial) com o que a imprensa publica sobre "
           "equidade de gênero no trabalho (ODS 5 e ODS 8).")

# --------------------------- indicadores ---------------------------
ind, origem = dados_st.indicadores_com_origem()
if origem == dados.ORIGEM_AMOSTRA:
    st.warning("Sem acesso à API do Banco Mundial agora: mostrando a amostra local.")
else:
    st.success(f"Indicadores: {origem}")

gap = dados.calcular_gap(ind)
if gap.empty:
    st.info("Não foi possível calcular o gap de participação com esses indicadores.")
else:
    ano_ini, ano_fim = st.slider("Período", int(gap["ano"].min()), int(gap["ano"].max()),
                                 (int(gap["ano"].min()), int(gap["ano"].max())))
    g = gap[(gap["ano"] >= ano_ini) & (gap["ano"] <= ano_fim)]
    ultimo = g.iloc[-1]
    m1, m2, m3 = st.columns(3)
    m1.metric(f"Mulheres ({int(ultimo.ano)})", f"{ultimo.mulheres:.1f}%")
    m2.metric(f"Homens ({int(ultimo.ano)})", f"{ultimo.homens:.1f}%")
    m3.metric("Gap (p.p.)", f"{ultimo.gap_pontos_percentuais:.1f}")
    fig = px.line(g.melt(id_vars="ano", value_vars=["mulheres", "homens"],
                         var_name="grupo", value_name="participação (%)"),
                  x="ano", y="participação (%)", color="grupo", markers=True,
                  title="Participação na força de trabalho: mulheres x homens")
    st.plotly_chart(fig)

# ----------------------------- notícias ----------------------------
st.subheader("O que as notícias dizem")
res = dados_st.resumos()
if res.empty:
    st.info("Ainda não há resumos gerados. Rode `python resumidor.py` (requer GROQ_API_KEY).")
    st.stop()
res = res[(res["erro"] == "") & (res["resumo"] != "")]

c1, c2 = st.columns(2)
c1.plotly_chart(px.bar(res["tema"].value_counts().head(8).rename_axis("tema").reset_index(name="notícias"),
                       x="notícias", y="tema", orientation="h", title="Temas mais frequentes"))
c2.plotly_chart(px.pie(res, names="sentimento", title="Sentimento das manchetes"))
ods5 = res["ods"].str.contains("5").sum()
alta = (res["relevancia"] == "alta").sum()
st.write(f"**{len(res)}** notícias resumidas · **{ods5}** ligadas ao ODS 5 · "
         f"**{alta}** de relevância alta.")

# ------------------- briefing que cruza as duas fontes -------------------
st.subheader("Briefing executivo (notícias + indicadores)")
try:
    from resumidor import ErroLLM, gerar_briefing, tem_chave
except Exception as erro:  # a página não deve quebrar por causa do módulo de LLM
    st.warning(f"Módulo de LLM indisponível: {erro}")
    st.stop()

texto_ind = dados.resumo_indicadores_texto(ind, origem)
with st.expander("Números oficiais enviados ao modelo"):
    st.text(texto_ind or "(sem indicadores)")
if not tem_chave():
    st.info("Defina GROQ_API_KEY no .env para gerar o briefing. O restante da página funciona sem chave.")
st.session_state.setdefault("briefing_integrado", None)
if st.button("Gerar briefing integrado", disabled=not tem_chave()):
    try:
        with st.spinner("Gerando briefing..."):
            st.session_state["briefing_integrado"] = gerar_briefing(res["resumo"].tolist(), texto_ind)
    except ErroLLM as erro:
        st.error(f"Não foi possível gerar o briefing: {erro}")
if st.session_state["briefing_integrado"]:
    st.write(st.session_state["briefing_integrado"])
    st.download_button("📥 Baixar briefing (TXT)", st.session_state["briefing_integrado"].encode("utf-8"),
                       "briefing_integrado.txt", "text/plain")
