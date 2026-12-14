"""
debate_word.py — pipeline de debate especializado do agente Word Writer.

Extensão do esboço da seção 7.1 do guia JARVIS Local v2, mas com:
  - Word Writer (llama3.1:70b) como CONSTRUTOR (conhece os 6 formatos de
    documento).
  - um segundo modelo como CRÍTICO focado nos 5 pontos do system_prompt.md
    (formato certo? estrutura completa? estilos semânticos? dado sensível
    alterado sem confirmação? próximo passo claro?).
  - usado só quando vale o custo de tempo: estrutura de documento longo/formal
    novo (TCC, contrato, proposta comercial), ou quando o usuário pedir
    "debater"/"qual a melhor forma de organizar isso". Pra edição do dia a
    dia, chame só `construir()` e pule o debate.

Rodar como Function/Pipeline no Open WebUI, ou direto via CLI/teste.
"""

import requests

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"

MODELO_CONSTRUTOR = "llama3.1:70b"        # Word Writer
MODELO_CRITICO = "qwen2.5-coder:32b"      # ou troque por mistral local

with open("system_prompt.md", encoding="utf-8") as f:
    SYSTEM_PROMPT_WORD_WRITER = f.read()

CRITERIOS_CRITICA = """Avalie a resposta sobre documento Word abaixo nestes 5
pontos, de forma curta e objetiva (não reescreva a resposta inteira):
1. O formato escolhido é mesmo o adequado pro pedido (acadêmico vs escolar vs
   relatório vs contrato vs carta/ofício vs template)?
2. A estrutura de seções está completa pro tipo de documento (ex. TCC sem
   referências, contrato sem cláusula de rescisão, ofício sem vocativo)?
3. Os estilos do Word usados são semânticos e consistentes (Heading 1/2/3,
   não negrito manual fingindo título)?
4. Algum dado em tabela ou campo sensível (valor, CPF, data) foi alterado ou
   inventado sem confirmação explícita?
5. O próximo passo (revisão, geração do sumário, exportar PDF) está claro?
Se algum ponto falhar, diga exatamente o que corrigir. Se estiver tudo bem,
diga "sem correções" e não invente problema.
"""


def chamar(modelo: str, system: str, prompt: str) -> str:
    r = requests.post(
        OLLAMA_URL,
        json={
            "model": modelo,
            "system": system,
            "prompt": prompt,
            "stream": False,
        },
        timeout=300,
    )
    r.raise_for_status()
    return r.json()["response"]


def construir(pergunta: str) -> str:
    """Resposta direta do Word Writer, sem debate — usar no dia a dia."""
    return chamar(MODELO_CONSTRUTOR, SYSTEM_PROMPT_WORD_WRITER, pergunta)


def debater(pergunta: str) -> str:
    """Construtor -> Crítico -> Construtor corrige -> resposta final.

    Use só para decisões importantes (estrutura de documento longo/formal
    novo, ou pedido explícito do usuário). Cada rodada de debate dobra/
    triplica o tempo de resposta — mesmo aviso da seção 7.1 do guia JARVIS.
    """
    resposta_a = construir(pergunta)

    critica = chamar(
        MODELO_CRITICO,
        CRITERIOS_CRITICA,
        f"Pedido original do usuário:\n{pergunta}\n\n"
        f"Resposta do Word Writer:\n{resposta_a}",
    )

    if "sem correções" in critica.lower():
        return resposta_a

    final = chamar(
        MODELO_CONSTRUTOR,
        SYSTEM_PROMPT_WORD_WRITER,
        f"Pedido original:\n{pergunta}\n\n"
        f"Sua resposta anterior:\n{resposta_a}\n\n"
        f"Crítica recebida:\n{critica}\n\n"
        "Incorpore só as correções que realmente mudam o documento e devolva "
        "a versão final, mantendo o formato padrão (esboço -> geração do "
        "arquivo -> confira -> próximo passo).",
    )
    return final


if __name__ == "__main__":
    pergunta = (
        "Preciso estruturar meu TCC sobre redes neurais Hebbianas, "
        "já formatado em ABNT, com sumário automático."
    )
    print(debater(pergunta))
