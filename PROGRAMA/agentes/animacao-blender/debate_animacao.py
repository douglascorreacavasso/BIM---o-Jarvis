"""
debate_animacao.py — pipeline de debate especializado do Agente-Animação-Blender.

Extensão do esboço da seção 7.1 do guia JARVIS Local v2, mas com:
  - Agente-Animação-Blender (mistral:7b) como CONSTRUTOR (keyframe,
    movimento de câmera, física, lighting cinemático, render de vídeo).
  - Crítico de TEXTO (avalia o script antes de renderizar) separado do
    Validador-Visual (avalia o resultado renderizado de verdade, frame a
    frame) — mesma distinção já estabelecida no debate_produto.py.
  - usado pra decisões importantes (escolha de timing/curva pra efeito
    emocional específico) ou pedido explícito do usuário. Pra giro 360°
    simples do dia a dia, chame só `construir()`.

Rodar como Function/Pipeline no Open WebUI, ou direto via CLI/teste.
"""

import requests

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"

MODELO_CONSTRUTOR = "mistral:7b"       # Agente-Animação-Blender
MODELO_CRITICO_TEXTO = "llama3.1:70b"  # Orion, crítico de script antes de renderizar

with open("system_prompt.md", encoding="utf-8") as f:
    SYSTEM_PROMPT_ANIMACAO_BLENDER = f.read()

CRITERIOS_CRITICA_TEXTO = """Avalie o script bpy de animação abaixo nestes
5 pontos, de forma curta e objetiva (não reescreva a resposta inteira):
1. A curva de easing escolhida é coerente com o efeito pedido (não linear
   robótico quando pediram "natural", não Bezier/AUTO num loop contínuo)?
2. O tempo de render de VÍDEO foi informado antes do script (multiplicado
   pelo total de frames, não copiado de estimativa de imagem estática)?
3. Falta delegar pro Agente-Diretor (pacing emocional) ou pro
   Agente-Editor-Vídeo (corte/finalização) quando deveria?
4. Os parâmetros estão nomeados/comentados, sem número mágico solto?
5. A duração/fps foi confirmada com o usuário quando o pedido não
   especificou claramente?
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
    """Resposta direta do Agente-Animação-Blender, sem debate — usar no dia a dia."""
    return chamar(MODELO_CONSTRUTOR, SYSTEM_PROMPT_ANIMACAO_BLENDER, pergunta)


def debater_script(pergunta: str) -> str:
    """Construtor -> Crítico de texto (avalia o SCRIPT, antes de renderizar)
    -> Construtor corrige -> resposta final.

    Use pra decisão de arquitetura do script (ex. qual curva/timing é mais
    robusto pro efeito pedido) — não substitui avaliação visual real, que
    só o Validador-Visual faz depois de renderizar e amostrar frames.
    """
    resposta_a = construir(pergunta)

    critica = chamar(
        MODELO_CRITICO_TEXTO,
        CRITERIOS_CRITICA_TEXTO,
        f"Pergunta original do usuário:\n{pergunta}\n\n"
        f"Resposta do Agente-Animação-Blender:\n{resposta_a}",
    )

    if "sem correções" in critica.lower():
        return resposta_a

    final = chamar(
        MODELO_CONSTRUTOR,
        SYSTEM_PROMPT_ANIMACAO_BLENDER,
        f"Pergunta original:\n{pergunta}\n\n"
        f"Sua resposta anterior:\n{resposta_a}\n\n"
        f"Crítica recebida:\n{critica}\n\n"
        "Incorpore só as correções que realmente mudam a resposta e devolva "
        "a versão final, mantendo o formato padrão do modo correspondente.",
    )
    return final


if __name__ == "__main__":
    pergunta = (
        "Giro 360° contemplativo na garrafa de vidro que o "
        "Agente-Produto-Blender já preparou, 12 segundos de duração"
    )
    print(debater_script(pergunta))
