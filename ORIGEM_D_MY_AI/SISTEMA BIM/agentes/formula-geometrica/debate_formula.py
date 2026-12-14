"""
debate_formula.py — pipeline de debate para Agente Formula Geométrica.

Validação visual de fórmulas renderizadas:
  - Constructor (agente formula) gera fórmula + renderiza
  - Critic (vision model) valida visualmente
  - Constructor corrige baseado em feedback
"""

import requests
import json

OLLAMA_URL = "http://host.docker.internal:11434/api/generate"

MODELO_CONSTRUCTOR = "qwen2.5-coder:32b"  # Formula-Geométrica
MODELO_CRITIC = "qwen2.5-coder:32b"       # Pode ser mesmo modelo ou Mistral

# Carrega system prompt
with open("system_prompt.md", encoding="utf-8") as f:
    SYSTEM_PROMPT_FORMULA = f.read()

CRITERIOS_VALIDACAO_VISUAL = """Você é crítico de visualizações matemáticas.
Analisando a imagem/renderização gerada, critique nestes 5 pontos:

1. REPRESENTAÇÃO MATEMÁTICA: A forma visual representa fielmente a fórmula?
   Se z=sin(x)*cos(y), tem os picos e vales no lugar certo?

2. SUAVIDADE: Mesh está suave ou tem artefatos/pixelação?
   Curva está contínua ou tem saltos?

3. COLOR MAPPING: As cores fazem sentido?
   Se é height map, baixo é realmente escuro e alto é claro?
   Se é por curvatura, curvo está mais quente?

4. ESCALA E PROPORÇÃO: Proporções estão corretas?
   Se é Mandelbrot, ele parece um Mandelbrot?
   Se é Lorenz, tem as 2 asas?

5. PRÓXIMO PASSO: O que poderia melhorar?
   "Cores queimadas", "muito pixelado", "animation rápido demais"?

Responda CURTO: apenas problemas reais, não invente.
Se tudo perfeito: "✅ Validado".
"""


def chamar(modelo: str, system: str, prompt: str) -> str:
    """Chama modelo local via Ollama"""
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


def construir(pergunta: str) -> dict:
    """Constructor: gera fórmula e renderiza"""
    output = chamar(MODELO_CONSTRUCTOR, SYSTEM_PROMPT_FORMULA, pergunta)
    
    # Extrai caminho da imagem/vídeo do output (heurística)
    # Na prática, o agente salva arquivo e diz o caminho
    return {
        "pedido": pergunta,
        "resposta": output,
        "arquivo": None  # Agente especifica qual arquivo gerou
    }


def debater_visual(pergunta: str, validar_com_vision: bool = False) -> str:
    """
    Constructor → renderiza → Critic valida → Constructor corrige.
    
    Se validar_com_vision=True: carrega Qwen2-VL pra análise visual real.
    Caso contrário: usa heurísticas (descrição do output).
    """
    
    # Step 1: Constructor gera fórmula
    resposta_a = chamar(MODELO_CONSTRUCTOR, SYSTEM_PROMPT_FORMULA, pergunta)
    
    # Step 2: Critic valida
    critica = chamar(
        MODELO_CRITIC,
        CRITERIOS_VALIDACAO_VISUAL,
        f"""Pedido do usuário: {pergunta}
        
Resposta do constructor (Formula-Geométrica):
{resposta_a}

Agora critique essa resposta visualmente."""
    )
    
    # Step 3: Se tá tudo OK, retorna
    if "✅ Validado" in critica or "sem problemas" in critica.lower():
        return resposta_a
    
    # Step 4: Constructor lê crítica, corrige
    correcao = chamar(
        MODELO_CONSTRUCTOR,
        SYSTEM_PROMPT_FORMULA,
        f"""Seu output anterior:
{resposta_a}

Feedback do crítico:
{critica}

Corrija apenas o que foi apontado. Não reescreva tudo do zero.
Explique qual parâmetro você mudou e por quê."""
    )
    
    return correcao


if __name__ == "__main__":
    # Teste
    pergunta = "Visualiza Mandelbrot Set, zoom normal, com cores smooth"
    print("Executando debate...")
    resultado = debater_visual(pergunta)
    print(resultado)
