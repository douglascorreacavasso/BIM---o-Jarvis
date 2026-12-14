"""
scoring_model.py — integração CLIP + aesthetic predictor pro Validador-Visual.

Gera um score 0-10 comparável entre iterações da MESMA cena, usando a
abordagem padrão de aesthetic scoring: embeddings CLIP + um regressor linear
treinado no dataset AVA (LAION aesthetic predictor). Isso NÃO substitui a
crítica textual do modelo de visão (Qwen2.5-VL/Qwen3-VL) — os dois juntos
formam a avaliação completa: texto explica o "porquê", CLIP dá o número
comparável ao longo do tempo.

Importante (ver seção 7 do system_prompt_vision.md): este score é uma
métrica RELATIVA, útil para comparar a v1, v2, v3 da mesma cena entre si —
não é uma escala absoluta confiável entre cenas completamente diferentes.

Dependências:
    pip install torch torchvision open-clip-torch pillow --break-system-packages

O peso do regressor (sa_0_4_vit_l_14_linear.pth) é baixado automaticamente
na primeira execução, do repositório oficial LAION-AI/aesthetic-predictor.
"""

import os
from pathlib import Path
from urllib.request import urlretrieve

import torch
import torch.nn as nn
from PIL import Image

try:
    import open_clip
except ImportError as exc:
    raise ImportError(
        "Instale as dependências primeiro: "
        "pip install torch torchvision open-clip-torch pillow --break-system-packages"
    ) from exc


CACHE_DIR = Path.home() / ".cache" / "validador_visual"
MODELO_CLIP = "ViT-L-14"
PESOS_CLIP = "openai"


def _carregar_aesthetic_predictor() -> nn.Module:
    """Carrega o regressor linear CLIP+MLP treinado no dataset AVA."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    caminho_peso = CACHE_DIR / "sa_0_4_vit_l_14_linear.pth"

    if not caminho_peso.exists():
        url = (
            "https://github.com/LAION-AI/aesthetic-predictor/blob/main/"
            "sa_0_4_vit_l_14_linear.pth?raw=true"
        )
        urlretrieve(url, caminho_peso)

    modelo = nn.Linear(768, 1)
    estado = torch.load(caminho_peso, map_location="cpu")
    modelo.load_state_dict(estado)
    modelo.eval()
    return modelo


class ScoringVisual:
    """Calcula score estético 0-10 a partir de embeddings CLIP."""

    def __init__(self, dispositivo: str | None = None) -> None:
        self.dispositivo = dispositivo or ("cuda" if torch.cuda.is_available() else "cpu")
        self.modelo_clip, _, self.preprocessamento = open_clip.create_model_and_transforms(
            MODELO_CLIP, pretrained=PESOS_CLIP
        )
        self.modelo_clip = self.modelo_clip.to(self.dispositivo).eval()
        self.aesthetic_predictor = _carregar_aesthetic_predictor().to(self.dispositivo)

    @torch.no_grad()
    def calcular_score(self, caminho_imagem: str) -> dict:
        """Retorna score 0-10 e o valor bruto do predictor (escala original ~0-10 já)."""
        imagem = Image.open(caminho_imagem).convert("RGB")
        tensor = self.preprocessamento(imagem).unsqueeze(0).to(self.dispositivo)

        embedding = self.modelo_clip.encode_image(tensor)
        embedding = embedding / embedding.norm(dim=-1, keepdim=True)  # normalizar, como no treino original

        score_bruto = self.aesthetic_predictor(embedding.float()).item()
        # o predictor original já é calibrado aproximadamente na escala 0-10
        # (dataset AVA usa média de avaliação humana 1-10); aqui só limitamos
        # a faixa pra evitar valor fora do esperado em imagem muito atípica.
        score_normalizado = max(0.0, min(10.0, score_bruto))

        return {
            "score": round(score_normalizado, 2),
            "score_bruto": round(score_bruto, 4),
            "caminho_imagem": caminho_imagem,
        }

    def comparar_iteracoes(self, caminhos_imagens: list[str]) -> list[dict]:
        """Calcula score de uma sequência de iterações (v1, v2, v3...) da mesma
        cena, pra acompanhar evolução ao longo das rodadas de ajuste."""
        resultados = [self.calcular_score(caminho) for caminho in caminhos_imagens]
        for i in range(1, len(resultados)):
            resultados[i]["delta_vs_anterior"] = round(
                resultados[i]["score"] - resultados[i - 1]["score"], 2
            )
        return resultados

    def amostrar_frames_video(self, caminho_video: str, n_frames: int = 5) -> list[str]:
        """Extrai n_frames igualmente espaçados de um vídeo, salva como imagens
        temporárias, e retorna os caminhos — usar antes de avaliar animação
        (ver criterios/video_e_animacao.md, seção "como amostrar frames")."""
        import subprocess
        import tempfile

        pasta_tmp = Path(tempfile.mkdtemp(prefix="validador_visual_frames_"))
        caminhos = []
        for i in range(n_frames):
            posicao_percentual = i / max(n_frames - 1, 1)
            saida = pasta_tmp / f"frame_{i:02d}.png"
            # usa ffmpeg pra pegar o frame numa posição percentual do vídeo;
            # requer ffmpeg instalado no sistema (mesma dependência do
            # Agente-Editor-Vídeo deste conjunto)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-i", caminho_video,
                    "-vf", f"select='eq(n\\,trunc({posicao_percentual}*n_frames))'",
                    "-vframes", "1", str(saida),
                ],
                capture_output=True,
                check=False,
            )
            if saida.exists():
                caminhos.append(str(saida))
        return caminhos


if __name__ == "__main__":
    scorer = ScoringVisual()
    resultado = scorer.calcular_score("/caminho/de/exemplo/render_v1.png")
    print(f"Score: {resultado['score']}/10 (bruto: {resultado['score_bruto']})")
