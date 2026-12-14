"""
debate_js.py — pipeline de debate especializado do agente JS / TS Builder.

Extensão do esboço da seção 7.1 do guia JARVIS Local v2, mas com:
  - JS/TS Builder (qwen2.5-coder:32b) como CONSTRUTOR (ecossistema JS/TS
    completo: React, Next.js, Node/Express/Fastify, Playwright).
  - um segundo modelo como CRÍTICO focado nos 5 pontos do system_prompt.md
    (ferramenta certa, sem over-engineering? TypeScript estrito respeitado?
    falta teste? risco de segurança? package.json/lockfile coerente?).
  - usado só quando vale o custo de tempo: Next.js vs React+Vite puro pra
    projeto novo, Express vs Fastify pra API que vai crescer, ou pedido
    explícito do usuário ("debater"/"qual a melhor abordagem"). Pra dúvida
    do dia a dia, chame só `construir()` e pule o debate.

Rodar como Function/Pipeline no Open WebUI, ou direto via CLI/teste.
"""

import requests

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"

MODELO_CONSTRUTOR = "qwen2.5-coder:32b"   # JS/TS Builder
MODELO_CRITICO = "llama3.1:70b"           # Orion, ou troque por mistral local

with open("system_prompt.md", encoding="utf-8") as f:
    SYSTEM_PROMPT_JS_BUILDER = f.read()

CRITERIOS_CRITICA = """Avalie a resposta de código JS/TS abaixo nestes 5
pontos, de forma curta e objetiva (não reescreva a resposta inteira):
1. A ferramenta escolhida é mesmo a mais simples que atende o pedido (sem
   empurrar Next.js pra componente isolado, ou Fastify pra API trivial)?
2. TypeScript estrito está sendo respeitado (tipos explícitos na fronteira
   de função/componente, sem `any` escondido)?
3. Falta teste pra lógica não-trivial (Vitest) ou fluxo crítico de usuário
   (Playwright)?
4. Tem risco de segurança (XSS via dangerouslySetInnerHTML sem sanitizar,
   secret exposto no client, validação de entrada ausente no backend)?
5. O próximo passo e o comando de "como rodar/testar agora" estão claros?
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
    """Resposta direta do JS/TS Builder, sem debate — usar no dia a dia."""
    return chamar(MODELO_CONSTRUTOR, SYSTEM_PROMPT_JS_BUILDER, pergunta)


def debater(pergunta: str) -> str:
    """Construtor -> Crítico -> Construtor corrige -> resposta final.

    Use só para decisões importantes (Next.js vs React+Vite, Express vs
    Fastify, arquitetura de projeto novo). Cada rodada de debate dobra/
    triplica o tempo de resposta — mesmo aviso da seção 7.1 do guia JARVIS.
    """
    resposta_a = construir(pergunta)

    critica = chamar(
        MODELO_CRITICO,
        CRITERIOS_CRITICA,
        f"Pergunta original do usuário:\n{pergunta}\n\n"
        f"Resposta do JS/TS Builder:\n{resposta_a}",
    )

    if "sem correções" in critica.lower():
        return resposta_a

    final = chamar(
        MODELO_CONSTRUTOR,
        SYSTEM_PROMPT_JS_BUILDER,
        f"Pergunta original:\n{pergunta}\n\n"
        f"Sua resposta anterior:\n{resposta_a}\n\n"
        f"Crítica recebida:\n{critica}\n\n"
        "Incorpore só as correções que realmente mudam a resposta e devolva "
        "a versão final, mantendo o formato padrão do modo correspondente "
        "(produtividade: plano -> estrutura -> código -> como rodar -> "
        "próximo passo; ensino: explicação -> passos -> código -> teste "
        "agora -> próximo passo).",
    )
    return final


if __name__ == "__main__":
    pergunta = (
        "Vou começar um projeto novo de e-commerce que precisa de SEO bom. "
        "Uso Next.js ou React com Vite mesmo?"
    )
    print(debater(pergunta))
