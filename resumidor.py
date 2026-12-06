"""TP5 - Sumarização automática de notícias com LLM (Groq, modelo openai/gpt-oss-20b).

Uso (gera/atualiza Data/LLM/resumos_llm.csv):
    python resumidor.py                  # resume todas as notícias do corpus
    python resumidor.py --so-invalidos   # refaz só os resumos cujo texto raspado não passa na validação

Requer GROQ_API_KEY (console.groq.com) no arquivo .env (veja .env.example).
Sem chave, o painel continua mostrando os resumos já gerados (CSV).
"""
import argparse
import json
import os
import re
import time

import pandas as pd
import requests
from dotenv import load_dotenv

from dados import ROOT

load_dotenv()

MODELO_LLM = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
URL_GROQ = "https://api.groq.com/openai/v1/chat/completions"
ARQ_CORPUS_LLM = ROOT / "Data" / "LLM" / "corpus_llm.csv"
ARQ_RESUMOS = ROOT / "Data" / "LLM" / "resumos_llm.csv"
MAX_CHARS = 4000        # limite de texto enviado por notícia
PAUSA_SEGUNDOS = 6      # evita estourar o limite por minuto do plano gratuito
PAUSA_RETRY = 20        # espera antes de tentar de novo (limite de uso / erro temporário)

# ---------------------- VALIDAÇÃO DO TEXTO RASPADO ----------------------
# Evita resumir lixo de página (lista de destaques, menu) como se fosse a notícia.
# Os sinais vêm de casos reais do corpus: o texto da UFOP era uma lista de chamadas
# de outras matérias ("destaque_2.jpg", 4 reticências em 875 caracteres), enquanto o da
# CNN era uma notícia completa e os da UFPR/Abramed são matérias longas com poucos "[…]"
# de blocos "leia mais" (rodapé ou "[…]" isolado não invalida).
MIN_CHARS = 400
MIN_FRASES = 3          # frases completas (6+ palavras, terminadas em . ! ou ?)
MAX_RETICENCIAS_POR_MIL = 2   # mais que isso (por 1.000 caracteres) = lista de chamadas
RE_IMAGEM = re.compile(r"\S+\.(?:jpe?g|png|gif|webp|svg)\b", re.IGNORECASE)
RE_RETICENCIAS = re.compile(r"\.{3}|…")


def texto_valido(titulo: str, conteudo: str) -> tuple[bool, str]:
    """Diz se o texto raspado parece uma notícia de verdade. Devolve (válido, motivo)."""
    texto = (conteudo or "").strip()
    if len(texto) < max(MIN_CHARS, len(titulo) + 300):
        return False, "texto curto"
    if RE_IMAGEM.search(texto):
        return False, "traz nomes de imagem (parece lista de destaques do site)"
    if len(RE_RETICENCIAS.findall(texto)) / (len(texto) / 1000) > MAX_RETICENCIAS_POR_MIL:
        return False, "muitos trechos cortados (...) para o tamanho do texto (parece lista de chamadas)"
    corpo = texto[len(titulo):] if texto.startswith(titulo) else texto
    frases = [s for s in re.split(r"(?<=[.!?])\s+", corpo)
              if len(s.split()) >= 6 and not s.rstrip().endswith(("...", "…"))]
    if len(frases) < MIN_FRASES:
        return False, "poucas frases completas (parece menu ou lista)"
    return True, ""


def preparar_texto(titulo: str, conteudo: str) -> tuple[str, str, str]:
    """Devolve (texto para o LLM, base_resumo, motivo). Se inválido, resume só pela manchete."""
    valido, motivo = texto_valido(titulo, conteudo)
    if valido:
        return conteudo, "texto completo", ""
    return "", "apenas manchete", motivo


# ---------------------- ENGENHARIA DE PROMPT ----------------------
# Técnicas: papel (system prompt), regras anti-alucinação, saída estruturada
# em JSON, few-shot (1 exemplo) e temperatura baixa.
SYSTEM = (
    "Você é um analista de políticas públicas e ESG, especialista em equidade "
    "de gênero no mercado de trabalho brasileiro. Resuma textos de forma "
    "objetiva, em português, usando SOMENTE informações presentes no texto. "
    "Se uma informação não estiver no texto, escreva 'não informado'. "
    "Nunca invente números, nomes ou datas."
)

EXEMPLO = {
    "resumo": "Empresas brasileiras ampliam a presença de mulheres em cargos de "
              "liderança, mas a diferença salarial segue relevante.",
    "tema": "liderança feminina",
    "ods": [5, 8],
    "relevancia": "alta",
}


class ErroLLM(RuntimeError):
    """Erro ao consultar o LLM (chave ausente ou inválida, limite de uso, resposta inválida...)."""


def tem_chave() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def montar_prompt(titulo: str, texto: str) -> str:
    corpo = (texto[:MAX_CHARS] if texto.strip()
             else "(texto indisponível: resuma apenas o que o título permite afirmar, "
                  "sem acrescentar fatos)")
    return f"""Resuma a notícia abaixo e responda APENAS com um JSON válido, com as chaves:
- "resumo": no máximo 3 frases;
- "tema": 2 a 4 palavras (ex.: "igualdade salarial", "liderança feminina");
- "ods": lista de números de ODS relacionados (use 5 e 8 quando fizer sentido; outros só se claramente citados);
- "relevancia": "alta", "média" ou "baixa" para a pauta de equidade de gênero no trabalho.

Exemplo de saída:
{json.dumps(EXEMPLO, ensure_ascii=False)}

Título: {titulo}
Texto: {corpo}"""


def _gerar(prompt: str, temperatura: float, json_mode: bool, tentativas: int = 3) -> str:
    """Chama o LLM no Groq (API compatível com a da OpenAI).

    Tenta de novo só em erros temporários (429, 5xx, rede). Erros de chave ou de
    modelo (400, 401, 403, 404) falham na hora, sem deixar o usuário esperando."""
    chave = os.getenv("GROQ_API_KEY")
    if not chave:
        raise ErroLLM("Defina GROQ_API_KEY no arquivo .env para usar o resumo por LLM.")
    corpo = {
        "model": MODELO_LLM,
        "temperature": temperatura,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": prompt}],
    }
    if json_mode:
        corpo["response_format"] = {"type": "json_object"}

    for t in range(1, tentativas + 1):
        try:
            resp = requests.post(URL_GROQ, headers={"Authorization": f"Bearer {chave}"},
                                 json=corpo, timeout=60)
        except requests.RequestException as e:
            if t == tentativas:
                raise ErroLLM(f"Falha de conexão com o Groq: {e}") from e
            time.sleep(PAUSA_RETRY)
            continue
        if resp.status_code == 200:
            try:
                conteudo = resp.json()["choices"][0]["message"]["content"]
            except (KeyError, IndexError, ValueError) as e:
                raise ErroLLM("Resposta inesperada do Groq.") from e
            if not conteudo:
                raise ErroLLM("O modelo devolveu uma resposta vazia.")
            return conteudo
        if resp.status_code in (429, 500, 502, 503, 504) and t < tentativas:
            time.sleep(PAUSA_RETRY)
            continue
        raise ErroLLM(f"Groq {resp.status_code}: {resp.text[:300]}")
    raise ErroLLM("Não foi possível obter resposta do Groq.")


def resumir_noticia(titulo: str, texto: str = "") -> dict:
    """Resume uma notícia e devolve dict com resumo, tema, ods, relevancia."""
    bruto = _gerar(montar_prompt(titulo, texto), temperatura=0.2, json_mode=True)
    try:
        dados = json.loads(bruto)
    except json.JSONDecodeError as e:
        raise ErroLLM("O modelo não devolveu um JSON válido.") from e
    ods = dados.get("ods", [])
    if not isinstance(ods, list):
        ods = [ods]
    dados["ods"] = [int(x) for x in ods if str(x).isdigit()]
    rel = str(dados.get("relevancia", "")).strip().lower()
    dados["relevancia"] = "média" if rel == "media" else rel
    return dados


def gerar_briefing(resumos: list[str], indicadores: str = "") -> str:
    """Sumariza todos os resumos em um briefing executivo único.

    `indicadores` (opcional): texto com os números oficiais (ex.: gap de participação),
    para o briefing cruzar notícias e indicadores sem inventar valores."""
    lista = "\n".join(f"- {r}" for r in resumos)
    bloco = (f"\n\nIndicadores oficiais (use estes números, sem inventar outros):\n{indicadores}"
             if indicadores.strip() else "")
    prompt = ("Com base APENAS nos resumos abaixo" + (" e nos indicadores oficiais" if bloco else "")
              + ", escreva um briefing executivo (máx. 6 linhas) com: principais tendências, "
              "riscos e 2 recomendações práticas para empresas, ligando ao ODS 5 e ao ODS 8.\n\n"
              + lista + bloco)
    return _gerar(prompt, temperatura=0.3, json_mode=False).strip()


def _sentimento_local(titulo: str) -> tuple[str, float]:
    """Reaproveita o modelo local do TP4 (HuggingFace)."""
    try:
        import llm
        if not llm.modelo_carregado():
            llm.carregar_modelo()
        s = llm.classificar(titulo)
        return s["label"].lower(), round(float(s["score"]), 4)
    except Exception:
        return "indisponível", 0.0


def _noticias_do_corpus() -> pd.DataFrame:
    corpus = pd.read_csv(ARQ_CORPUS_LLM)
    return corpus[corpus["tipo"] == "noticia"].reset_index(drop=True)


def _conteudo(row) -> str:
    return "" if pd.isna(row["conteudo"]) else str(row["conteudo"])


def main():
    if not tem_chave():
        raise SystemExit("Nenhuma chave encontrada. Coloque GROQ_API_KEY no arquivo .env.")
    print(f"Provedor: Groq | Modelo: {MODELO_LLM}")
    noticias = _noticias_do_corpus()
    linhas = []
    for i, row in noticias.iterrows():
        titulo = str(row["titulo"])
        texto, base, motivo = preparar_texto(titulo, _conteudo(row))
        print(f"[{i + 1}/{len(noticias)}] ({base}) {titulo[:70]}...")
        rotulo, conf = _sentimento_local(titulo)
        try:
            res = resumir_noticia(titulo, texto)
            erro = ""
        except Exception as e:
            res = {"resumo": "", "tema": "", "ods": [], "relevancia": ""}
            erro = str(e)[:200]
            print("  erro:", erro)
        linhas.append({
            "titulo": titulo, "fonte": row["fonte"], "data": row["data"],
            "base_resumo": base, "motivo_base": motivo,
            "resumo": res.get("resumo", ""), "tema": res.get("tema", ""),
            "ods": ",".join(str(x) for x in res.get("ods", [])),
            "relevancia": res.get("relevancia", ""),
            "sentimento": rotulo, "confianca_sentimento": conf, "erro": erro,
        })
        time.sleep(PAUSA_SEGUNDOS)
    df = pd.DataFrame(linhas)
    ARQ_RESUMOS.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(ARQ_RESUMOS, index=False)
    print(f"Salvo em {ARQ_RESUMOS} ({(df['erro'] == '').sum()}/{len(df)} sem erro)")


def reprocessar_invalidos():
    """Aplica a validação ao CSV já existente e refaz só os resumos que estavam marcados
    como 'texto completo' mas não passam na validação (ex.: menu do site raspado).
    Os demais resumos (e a avaliação manual deles) ficam intactos."""
    if not tem_chave():
        raise SystemExit("Nenhuma chave encontrada. Coloque GROQ_API_KEY no arquivo .env.")
    df = pd.read_csv(ARQ_RESUMOS, dtype=str, keep_default_na=False)
    if "motivo_base" not in df.columns:
        df["motivo_base"] = ""
    refeitos = 0
    for _, row in _noticias_do_corpus().iterrows():
        titulo = str(row["titulo"])
        idx = df.index[df["titulo"] == titulo]
        if len(idx) == 0:
            continue
        i = idx[0]
        texto, base, motivo = preparar_texto(titulo, _conteudo(row))
        df.at[i, "motivo_base"] = motivo
        if base == "apenas manchete" and df.at[i, "base_resumo"] == "texto completo":
            print(f"Refazendo (só manchete: {motivo}): {titulo[:70]}...")
            try:
                res = resumir_noticia(titulo, texto)
                df.at[i, "resumo"] = res.get("resumo", "")
                df.at[i, "tema"] = res.get("tema", "")
                df.at[i, "ods"] = ",".join(str(x) for x in res.get("ods", []))
                df.at[i, "relevancia"] = res.get("relevancia", "")
                df.at[i, "erro"] = ""
            except Exception as e:
                df.at[i, "erro"] = str(e)[:200]
                print("  erro:", df.at[i, "erro"])
            df.at[i, "base_resumo"] = base
            refeitos += 1
            time.sleep(PAUSA_SEGUNDOS)
    df.to_csv(ARQ_RESUMOS, index=False)
    print(f"Concluído: {refeitos} resumo(s) refeito(s). Salvo em {ARQ_RESUMOS}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Resumos de notícias com LLM (Groq).")
    parser.add_argument("--so-invalidos", action="store_true",
                        help="refaz apenas os resumos cujo texto raspado não passa na validação")
    args = parser.parse_args()
    reprocessar_invalidos() if args.so_invalidos else main()