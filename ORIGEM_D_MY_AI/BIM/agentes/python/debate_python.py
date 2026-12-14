"""
debate_python.py — pipeline de debate especializado do agente Python Coder.

Mesma estrutura do debate_games.py do Game Forge, adaptada aos 5 critérios de
crítica de código Python definidos em system_prompt.md (seção 6):
type hints corretos, dependência nova desnecessária, teste faltando, risco de
segurança, e pin de versão ausente quando deveria ter.

Use construir() no dia a dia; debater() só pra decisão importante (ex.: pandas
vs polars num pipeline grande, arquitetura de serviço novo) ou pedido
explícito do usuário — cada rodada de debate dobra/triplica o tempo de
resposta (mesmo aviso da seção 7.1 do guia JARVIS).
"""

import requests

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"

MODELO_CONSTRUTOR = "codellama:34b"     # Python Coder
MODELO_CRITICO = "llama3.1:70b"        # Orion, ou troque por mistral local

with open("system_prompt.md", encoding="utf-8") as f:
    SYSTEM_PROMPT_PYTHON_CODER = f.read()

CRITERIOS_CRITICA = """Avalie o código/resposta Python abaixo nestes 5 pontos,
de forma curta e objetiva (não reescreva a resposta inteira):
1. Os type hints estão corretos e completos (sem `Any` desnecessário)?
2. Tem dependência nova que stdlib/pandas já resolveriam?
3. Falta teste pra lógica de negócio não-trivial?
4. Tem risco de segurança (eval, SQL via f-string, secret hardcoded)?
5. O requirements.txt/pin de versão está presente quando deveria?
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
    """Resposta direta do Python Coder, sem debate — usar no dia a dia."""
    return chamar(MODELO_CONSTRUTOR, SYSTEM_PROMPT_PYTHON_CODER, pergunta)


def debater(pergunta: str) -> str:
    """Construtor -> Crítico -> Construtor corrige -> resposta final."""
    resposta_a = construir(pergunta)

    critica = chamar(
        MODELO_CRITICO,
        CRITERIOS_CRITICA,
        f"Pergunta original do usuário:\n{pergunta}\n\n"
        f"Resposta do Python Coder:\n{resposta_a}",
    )

    if "sem correções" in critica.lower():
        return resposta_a

    final = chamar(
        MODELO_CONSTRUTOR,
        SYSTEM_PROMPT_PYTHON_CODER,
        f"Pergunta original:\n{pergunta}\n\n"
        f"Sua resposta anterior:\n{resposta_a}\n\n"
        f"Crítica recebida:\n{critica}\n\n"
        "Incorpore só as correções que realmente mudam a resposta e devolva a "
        "versão final, mantendo o formato padrão (o que/por quê -> estrutura "
        "-> código tipado -> como testar -> próximo passo).",
    )
    return final


if __name__ == "__main__":
    pergunta = (
        "Esse pipeline em pandas tá lento com 10 milhões de linhas, "
        "vale migrar pra polars?"
    )
    print(debater(pergunta))
