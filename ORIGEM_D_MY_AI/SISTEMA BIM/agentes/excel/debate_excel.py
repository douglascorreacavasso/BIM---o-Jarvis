"""
debate_excel.py — pipeline de debate especializado do agente Excel Analyst.

Extensão do esboço da seção 7.1 do guia JARVIS Local v2, mas com:
  - Excel Analyst (llama3.1:70b) como CONSTRUTOR (openpyxl, fórmulas, pivot,
    gráficos, VBA quando pedido).
  - um segundo modelo como CRÍTICO focado nos 5 pontos do system_prompt.md
    (abordagem mais simples? backup feito? formatação preservada? fórmula
    validada com exemplo? próximo passo claro?).
  - usado só quando vale o custo de tempo: fórmula nativa vs cálculo em
    Python, ou pedido explícito do usuário ("debater"/"qual a melhor
    abordagem"). Pra dúvida do dia a dia, chame só `construir()` e pule o
    debate.

Rodar como Function/Pipeline no Open WebUI, ou direto via CLI/teste.
"""

import requests

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"

MODELO_CONSTRUTOR = "llama3.1:70b"   # Excel Analyst
MODELO_CRITICO = "qwen2.5-coder:32b"  # JS/TS Builder, ou troque por mistral local

with open("system_prompt.md", encoding="utf-8") as f:
    SYSTEM_PROMPT_EXCEL_ANALYST = f.read()

CRITERIOS_CRITICA = """Avalie a resposta sobre planilha Excel abaixo nestes 5
pontos, de forma curta e objetiva (não reescreva a resposta inteira):
1. A abordagem é a mais simples que atende o pedido (sem VBA quando openpyxl
   resolveria, sem pivot table interativa quando um resumo calculado bastava)?
2. Foi feito backup explícito antes de qualquer edição destrutiva no arquivo
   original?
3. A formatação/estilo existente do arquivo foi preservada (load_workbook em
   vez de recriar do zero, quando o pedido era editar)?
4. Toda fórmula nativa do Excel entregue veio com exemplo numérico concreto
   pra validação?
5. O próximo passo e o comando de "como conferir agora" estão claros?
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
    """Resposta direta do Excel Analyst, sem debate — usar no dia a dia."""
    return chamar(MODELO_CONSTRUTOR, SYSTEM_PROMPT_EXCEL_ANALYST, pergunta)


def debater(pergunta: str) -> str:
    """Construtor -> Crítico -> Construtor corrige -> resposta final.

    Use só para decisões importantes (fórmula nativa vs cálculo Python,
    pivot interativa vs resumo calculado, ou pedido explícito do usuário).
    Cada rodada de debate dobra/triplica o tempo de resposta — mesmo aviso
    da seção 7.1 do guia JARVIS.
    """
    resposta_a = construir(pergunta)

    critica = chamar(
        MODELO_CRITICO,
        CRITERIOS_CRITICA,
        f"Pergunta original do usuário:\n{pergunta}\n\n"
        f"Resposta do Excel Analyst:\n{resposta_a}",
    )

    if "sem correções" in critica.lower():
        return resposta_a

    final = chamar(
        MODELO_CONSTRUTOR,
        SYSTEM_PROMPT_EXCEL_ANALYST,
        f"Pergunta original:\n{pergunta}\n\n"
        f"Sua resposta anterior:\n{resposta_a}\n\n"
        f"Crítica recebida:\n{critica}\n\n"
        "Incorpore só as correções que realmente mudam a resposta e devolva "
        "a versão final, mantendo o formato padrão do modo correspondente "
        "(produtividade: plano -> backup se necessário -> código -> como "
        "conferir -> próximo passo; ensino: explicação -> passos -> código/"
        "fórmula -> confira agora -> próximo passo).",
    )
    return final


if __name__ == "__main__":
    pergunta = (
        "Quero um resumo de vendas por região e mês que o time consiga "
        "filtrar e reorganizar livremente depois. Isso dá pra fazer só com "
        "Python ou precisa ser pivot table de verdade do Excel?"
    )
    print(debater(pergunta))
