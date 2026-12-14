# -*- coding: utf-8 -*-
"""O Livro: tela inicial do Feitiço Guiado (Claude, 02/12/2026). Infraestrutura, não aprendizado do Nerael.

Cada aba lateral é um tipo (categoria). Ao abrir a aba, as páginas mostram: a mandala da categoria (motor de
mandalas do HIPNO·LAB, com foco no centro), a instrução da categoria (texto próprio, para ler ou ouvir com as
vozes do HIPNO·LAB) e os rituais escritos daquela categoria, com quatro jeitos de ver (página, cartões, trilha, roda).
"""
from __future__ import annotations
import hashlib
import io
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE_MANDALA = os.environ.get("FEITICO_CACHE_MANDALA") or os.path.join(AQUI, "cache_mandala")

# cor suave da aba (pastel, sem neon), estilo e paleta da mandala do HIPNO·LAB, letra da aba e a instrução
CATEGORIAS = {
    "Proteção": dict(cor="#9fb7d6", estilo="Estrelas Concentricas", paleta="Gelo", sigla="Pr",
        para="Criar um limite: um espaço seu, onde o que não é seu não entra.",
        preparo="Sente com a coluna reta e os pés no chão. Se quiser, acenda uma vela num lugar seguro. Defina em uma frase o que você quer proteger: a casa, o corpo, o trabalho, o sono.",
        passos=["Respire em quatro tempos, segure dois e solte em seis, três vezes.", "Imagine um círculo de luz azul-clara no chão ao seu redor, girando devagar no sentido do relógio.", "Veja o círculo subir e virar uma esfera; diga por dentro a sua frase de proteção.", "Sinta a borda da esfera: macia por dentro, firme por fora."],
        fecho="Agradeça, encoste as mãos no chão e diga: o círculo fica comigo. Abra os olhos devagar."),
    "Limpeza energética": dict(cor="#a9cdbd", estilo="Floco de Neve", paleta="Menta", sigla="Li",
        para="Tirar o peso do dia, de um lugar ou de uma conversa difícil.",
        preparo="Água por perto, roupa leve. Sal grosso, alecrim ou um banho antes ajudam, mas não são obrigatórios.",
        passos=["Respire fundo e solte o ar pela boca, como quem sopra uma vela, três vezes.", "Imagine uma chuva fina e clara caindo da cabeça aos pés.", "Em cada lugar que pesa, deixe a água levar o peso para a terra.", "Quando a água sair limpa, imagine uma luz branca preenchendo os espaços vazios."],
        fecho="Beba um gole de água, lave as mãos e abra uma janela."),
    "Abertura de caminhos": dict(cor="#e1cf9c", estilo="Rosa dos Ventos", paleta="Dourado Solar", sigla="Ab",
        para="Destravar algo que está parado: um projeto, uma decisão, uma porta.",
        preparo="Escreva num papel qual caminho você quer abrir, com uma frase no presente: o caminho para ... está aberto.",
        passos=["Respire devagar até sentir o corpo pesado.", "Imagine uma estrada à sua frente com uma porta fechada.", "Veja a chave na sua mão; abra a porta e note a primeira coisa que aparece do outro lado.", "Dê três passos pela estrada e repita sua frase."],
        fecho="Anote a primeira ideia prática que vier e faça uma pequena ação no mesmo dia."),
    "Prosperidade": dict(cor="#e6c98f", estilo="Girassol Infinito", paleta="Dourado Real", sigla="$",
        para="Treinar a atenção para oportunidades e para o valor do seu trabalho.",
        preparo="Tenha à mão uma moeda, uma folha verde ou um papel com um valor concreto e um prazo.",
        passos=["Respire contando bênçãos: a cada expiração, lembre uma coisa que já deu certo.", "Imagine o valor escrito, chegando por um caminho limpo e honesto.", "Veja o que você faz com ele; sinta no corpo a tranquilidade.", "Diga a frase: eu reconheço e recebo o que é meu por direito."],
        fecho="Guarde a moeda ou a folha e escreva um passo prático para esta semana. Não promete prêmio nem sorteio."),
    "Amor-próprio": dict(cor="#e7b9b0", estilo="Mandala Lotus", paleta="Coral", sigla="Am",
        para="Acolher a si mesmo, aliviar cobrança e cuidar da autoimagem.",
        preparo="Um espelho pequeno ou uma foto sua de criança ajudam. Mão no peito.",
        passos=["Respire sentindo a mão subir e descer no peito.", "Imagine uma luz rosada e morna no centro do peito, do tamanho de uma semente.", "A cada respiração ela cresce e abraça o corpo todo.", "Diga três vezes: eu me trato com o cuidado que eu daria a quem eu amo."],
        fecho="Escreva uma qualidade sua num papel e deixe à vista."),
    "Rituais lunares": dict(cor="#b9cde0", estilo="Ondas Concentricas", paleta="Turquesa Gelo", sigla="Lu",
        para="Usar o ciclo da Lua como calendário: plantar na crescente, colher na cheia, soltar na minguante, recolher na nova.",
        preparo="Veja em que fase a Lua está. Se puder, fique perto de uma janela.",
        passos=["Respire olhando (ou imaginando) a Lua.", "Na crescente, diga o que está começando; na cheia, o que quer completar; na minguante, o que vai soltar; na nova, o que vai guardar em silêncio.", "Imagine a luz da Lua descendo como um banho prateado.", "Fique um minuto em silêncio."],
        fecho="Anote a data, a fase e a sua intenção no diário."),
    "Banimento": dict(cor="#c8b0a6", estilo="Coroa de Espinhos", paleta="Ferro & Brasa", sigla="Ba",
        para="Encerrar uma influência: um hábito, um medo, um clima ruim num lugar.",
        preparo="Fique de pé, se puder. Defina com clareza o que sai; nunca uma pessoa, sempre a influência.",
        passos=["Respire e sinta os pés firmes no chão.", "Imagine a influência como uma fumaça escura ao seu redor.", "Com a expiração, empurre a fumaça para longe, em direção ao horizonte, até ela sumir.", "Diga com firmeza: isto não tem lugar aqui."],
        fecho="Bata as palmas três vezes, abra a janela e faça algo bem concreto (lavar a louça, caminhar)."),
    "Manifestação": dict(cor="#e9c4a4", estilo="Explosao Estelar", paleta="Por-do-Sol", sigla="Ma",
        para="Ensaiar na imaginação a cena do desejo realizado, com detalhes e emoção.",
        preparo="Escolha uma cena curta que aconteceria DEPOIS de o desejo se realizar (alguém te parabenizando, por exemplo).",
        passos=["Relaxe até ficar quase sonolento.", "Entre na cena como se estivesse lá: o que vê, ouve e sente na mão.", "Repita a cena como um laço curto, várias vezes, sentindo que já é verdade.", "Durma ou descanse com a cena."],
        fecho="Solte o resultado: não fique conferindo. Faça o que estiver ao seu alcance no mundo real."),
    "Sono e descanso": dict(cor="#a7b6d8", estilo="Mandala Suave", paleta="Oceano Profundo", sigla="So",
        para="Desacelerar o corpo e a mente para dormir ou descansar de verdade.",
        preparo="Deitado, luz apagada, celular longe. Use fones só se forem confortáveis para dormir.",
        passos=["Respire mais longo para fora do que para dentro.", "Solte o corpo por partes: pés, pernas, barriga, ombros, rosto.", "Imagine uma escada descendo para um lugar calmo; a cada degrau, mais pesado.", "Deixe a voz seguir sem precisar prestar atenção."],
        fecho="Se acordar, não confira a hora; volte a respirar longo para fora."),
    "Conexão espiritual": dict(cor="#c3b6e2", estilo="Yantra Sagrado", paleta="Ametista", sigla="Co",
        para="Silêncio, oração ou contato com o que é sagrado para você.",
        preparo="Escolha um símbolo ou uma palavra sagrada sua. Sente-se como para meditar.",
        passos=["Respire e repita a palavra por dentro, no ritmo da respiração.", "Imagine uma luz descendo pelo alto da cabeça até o coração.", "Fique em silêncio, sem pedir nada, alguns minutos.", "Se vier uma imagem ou frase, apenas observe."],
        fecho="Agradeça do seu jeito e anote o que apareceu."),
    "Workflow": dict(cor="#b5c8c0", estilo="Engrenagem Mistica", paleta="Cobre-Turquesa", sigla="Wf",
        para="Entrar em foco para trabalhar: uma tarefa de cada vez, sem dispersão.",
        preparo="Escreva a única tarefa da próxima hora. Feche abas e silencie avisos.",
        passos=["Respire em caixa: quatro para dentro, quatro segura, quatro para fora, quatro vazio.", "Imagine a tarefa dentro de um círculo iluminado; o resto fica na sombra.", "Veja o primeiro passo pequeno e concreto.", "Diga: agora é só isto."],
        fecho="Comece o primeiro passo logo ao abrir os olhos."),
    "Possibilidade": dict(cor="#b7d0cf", estilo="Portal Dimensional", paleta="Aurora Boreal", sigla="Po",
        para="Abrir a cabeça para alternativas quando tudo parece só ter um jeito.",
        preparo="Escreva o problema numa linha.",
        passos=["Respire e imagine um corredor com várias portas.", "Abra uma porta de cada vez e veja uma solução diferente atrás de cada uma.", "Não julgue: só olhe.", "Escolha a porta que te deu mais leveza."],
        fecho="Anote as soluções que apareceram, mesmo as estranhas."),
    "Institucional": dict(cor="#adc3d9", estilo="Colmeia Hexagonal", paleta="Agua", sigla="In",
        para="Preparar-se para reuniões, entrevistas, órgãos públicos e burocracia com calma.",
        preparo="Saiba o que precisa sair da conversa. Separe os papéis antes.",
        passos=["Respire e sinta a coluna como um pilar.", "Imagine a reunião correndo bem: você falando com clareza e sendo ouvido.", "Veja o papel assinado ou o sim acontecendo.", "Diga: eu sei o que pedir e peço com calma."],
        fecho="Revise os papéis uma vez e pare de ensaiar."),
    "Gestão": dict(cor="#b4ccb0", estilo="Labirinto Circular", paleta="Floresta", sigla="Ge",
        para="Organizar a vida: prioridades, equipe, dinheiro, tempo.",
        preparo="Papel e caneta ao lado.",
        passos=["Respire e imagine sua semana como um jardim.", "Veja o que precisa ser regado (importante) e o que é mato (pode sair).", "Escolha as três plantas da semana.", "Imagine cada uma crescendo com uma ação pequena por dia."],
        fecho="Escreva as três prioridades e uma ação de cada."),
    "Magia negra": dict(cor="#b7a3c2", estilo="Coroa de Espinhos", paleta="Ferro & Brasa", sigla="Mn",
        para="Trabalhar com o escuro: a sombra, o medo e a raiva, para recuperar a força que ficou trancada. Nunca para ferir ou dominar alguém.",
        preparo="Um lugar quieto e pouco iluminado. Se usar vela, só com supervisão e em local seguro. Respire e lembre: tudo aqui é dentro de você e para você.",
        passos=["Respire fundo e feche os olhos. Aceite que há partes suas que você prefere não ver.", "Escolha uma das práticas: conhecer a sombra, banir o medo, espelho negro, raiva em limite, descida ao silêncio ou cortar o fio da inveja.", "Ouça o ritual do começo ao fim, sem pressa. A pausa é parte do trabalho.", "Se algo incomodar demais, aperte Voltar ao corpo agora (Esc) e faça o aterramento."],
        fecho="Beba água, lave o rosto e faça algo comum e concreto. Se a prática trouxer algo pesado, converse com alguém de confiança ou com um profissional."),
    "Ataques": dict(cor="#cdb3b5", estilo="Dentes Afiados", paleta="Vinho-Ouro", sigla="At",
        para="Defesa: responder a um ataque (inveja, pressão, assédio) devolvendo limite, nunca causando dano.",
        preparo="O foco é se defender e encerrar o ataque; o programa não gera texto para ferir ou dominar alguém.",
        passos=["Respire e firme os pés.", "Imagine um espelho entre você e o ataque, devolvendo o que não é seu.", "Veja o ataque perdendo força até virar poeira.", "Diga: o que não é meu volta para a origem sem me tocar."],
        fecho="Faça uma limpeza (categoria Limpeza) depois. Se houver perigo real, procure ajuda concreta."),
    "Amarrar": dict(cor="#c5b8d8", estilo="Teia de Aranha", paleta="Fumaca Roxa", sigla="Ar",
        para="Firmar um compromisso SEU: um hábito, uma meta, uma promessa a si mesmo. Nunca prender a vontade de outra pessoa.",
        preparo="Um cordão ou fita. Escreva a meta que você quer firmar.",
        passos=["Respire e segure o cordão.", "A cada nó, diga uma parte da meta (o que, quando, como).", "Imagine os nós brilhando e se fixando.", "Guarde o cordão num lugar à vista."],
        fecho="Cada vez que cumprir a meta, toque no cordão."),
    "Desamarrar": dict(cor="#b6d2dc", estilo="Vortex Hipnotico", paleta="Ciano-Ouro (foto original)", sigla="De",
        para="Soltar laços que prendem: mágoas, hábitos, promessas antigas, vínculos que acabaram.",
        preparo="Um cordão com nós ou um papel com o que vai ser solto.",
        passos=["Respire e veja o laço como um fio entre você e aquilo.", "A cada expiração, o fio afrouxa.", "Desfaça um nó (ou rasgue o papel) dizendo: eu solto e sigo.", "Imagine o espaço livre se enchendo de luz."],
        fecho="Jogue o papel fora longe de casa ou guarde o cordão desfeito."),
}
PADRAO = dict(cor="#c9c0d8", estilo="Mandala Suave", paleta="Ametista", sigla="?", para="Rituais sem categoria definida.",
              preparo="Leia o ritual antes.", passos=["Respire devagar.", "Siga o texto do ritual."], fecho="Anote como foi.")

BOAS_VINDAS = ("Bem-vindo ao Feitiço Guiado. Este livro guarda rituais de imaginação guiada, separados por tipo. "
               "Escolha uma aba do lado direito, como numa lista telefônica antiga. As páginas se abrem com a mandala do tipo, "
               "a instrução, que você pode ler ou ouvir em voz feminina ou masculina, e os rituais escritos. "
               "Em qualquer ritual você pode montar o áudio, praticar com respiração guiada e anotar o que sentiu. "
               "Lembre: é uma prática simbólica e de bem-estar; não substitui um profissional, e não se ouve dirigindo.")


def info(rotulo: str) -> dict:
    d = dict(CATEGORIAS.get(rotulo) or PADRAO)
    d["rotulo"] = rotulo
    d["id"] = re.sub(r"[^a-z0-9]+", "_", _ascii(rotulo).lower()).strip("_") or "outros"
    return d


def _ascii(t):
    import unicodedata
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()


def texto_instrucao(rotulo: str) -> str:
    d = info(rotulo)
    ps = " ".join("Passo %d: %s" % (i + 1, p) for i, p in enumerate(d["passos"]))
    return "%s. Para que serve: %s Preparo: %s %s Para fechar: %s" % (rotulo, d["para"], d["preparo"], ps, d["fecho"])


# ------------------------------------------------------------------ mandala (motor do HIPNO·LAB)
def estilos_disponiveis():
    try:
        import engine_mandala as E
        return [n for n, c in E.ESTILOS if not c.get("kind", "").startswith("html")] + [n for n, c in E.ESTILOS if c.get("kind", "").startswith("html")], list(E.PALETAS)
    except Exception:
        return [], []


def mandala_jpeg(estilo: str, paleta: str, tam: int = 520, foco: bool = True, t: float = 3.0) -> bytes:
    """desenha a mandala com o engine_mandala do HIPNO·LAB e aplica o foco: centro nítido, borda desfocada e escurecida.
    Cores suavizadas (saturação 72%) pelo conforto visual do doug."""
    tam = max(120, min(1100, int(tam)))
    nome = hashlib.sha1(("%s|%s|%d|%d|%.2f|v4" % (estilo, paleta, tam, foco, t)).encode()).hexdigest()[:18] + ".jpg"
    arq = os.path.join(CACHE_MANDALA, nome)
    if os.path.exists(arq):
        return open(arq, "rb").read()
    import engine_mandala as E
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    cfg = dict(E.ESTILOS_MAP.get(estilo) or E.ESTILOS_MAP["Mandala Suave"])
    pal = E.PALETAS.get(paleta) if paleta in E.PALETAS else E.PALETAS["Ametista"]
    im = E.montar_quadro(t, tam, tam, pal, cfg, None)
    im = ImageEnhance.Color(im).enhance(0.8)
    im = ImageEnhance.Brightness(im).enhance(1.35)
    if foco:
        desf = im.filter(ImageFilter.GaussianBlur(tam / 60))
        mask = Image.new("L", (tam, tam), 0)
        dm = ImageDraw.Draw(mask)
        for i in range(60):                                   # degradê radial: 255 no centro, 0 na borda
            r = tam / 2 * (1 - i / 60)
            dm.ellipse([tam / 2 - r, tam / 2 - r, tam / 2 + r, tam / 2 + r], fill=int(255 * min(1, (i / 60) * 1.9)))
        im = Image.composite(im, desf, mask)
        escuro = Image.new("RGB", (tam, tam), (8, 8, 18))
        vin = mask.point(lambda v: int(150 + v * 105 / 255))
        im = Image.composite(im, escuro, vin)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=86)
    os.makedirs(CACHE_MANDALA, exist_ok=True)
    with open(arq + ".tmp", "wb") as f:
        f.write(b.getvalue())
    os.replace(arq + ".tmp", arq)
    return b.getvalue()


# ------------------------------------------------------------------ índice do livro
def _cab(caminho):
    bruto = open(caminho, encoding="utf-8").read().replace("\r", "")
    cab, _, corpo = bruto.partition("\n---\n")
    d = {}
    for ln in cab.splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            d[k.strip().lower()] = v.strip()
    return d, corpo.strip()


def indice(pasta_roteiros: str, catalogo: list, categorias_ordem: list, arquivos_fn) -> dict:
    por = {}
    for r in arquivos_fn(pasta_roteiros):
        try:
            cab, corpo = _cab(r)
        except OSError:
            continue
        c = cab.get("categoria") or "Outros"
        if c == "Teste":
            continue
        por.setdefault(c, []).append(r)
    audios = {}
    for it in catalogo:
        audios.setdefault(it.get("categoria") or "Outros", []).append(it)
    ordem = [c for c in categorias_ordem if c in por or c in audios] + sorted(c for c in set(por) | set(audios) if c not in categorias_ordem and c != "Teste")
    out = []
    for c in ordem:
        d = info(c)
        d.update(n_roteiros=len(por.get(c, [])), n_audios=len(audios.get(c, [])), instrucao=texto_instrucao(c))
        out.append(d)
    return {"categorias": out, "boas_vindas": BOAS_VINDAS}


def pagina(rotulo: str, pasta_roteiros: str, catalogo: list, arquivos_fn, estimar) -> dict:
    d = info(rotulo)
    d["instrucao"] = texto_instrucao(rotulo)
    rots = []
    feitos = {(it.get("origem") or "").replace("roteiro:", ""): it for it in catalogo}
    for r in arquivos_fn(pasta_roteiros):
        try:
            cab, corpo = _cab(r)
        except OSError:
            continue
        if (cab.get("categoria") or "Outros") != rotulo:
            continue
        base = os.path.basename(r)
        pars = [p.strip() for p in re.split(r"\n\s*\n", corpo) if p.strip()]
        it = feitos.get(base)
        rots.append({"arquivo": base, "titulo": cab.get("titulo") or base, "tecnica": cab.get("tecnica", ""), "fonte": cab.get("fonte", ""),
                     "voz": cab.get("voz", ""), "fundo": cab.get("fundo", ""), "paragrafos": pars,
                     "duracao_s": estimar(corpo), "audio": (it or {}).get("arquivo"), "audio_id": (it or {}).get("id")})
    rots.sort(key=lambda x: x["titulo"])
    soltos = [{"id": it.get("id"), "titulo": it.get("titulo"), "arquivo": it.get("arquivo"), "duracao_s": it.get("duracao_s")}
              for it in catalogo if it.get("categoria") == rotulo and not any(r["audio_id"] == it.get("id") for r in rots)]
    d.update(roteiros=rots, audios_soltos=soltos)
    return d


# ------------------------------------------------------------------ guia de concentração (06/12/2026, pedido do doug)
def guia(rotulo: str) -> dict:
    """a instrução da categoria como etapas faladas, uma de cada vez, para o guia de concentração (pausar e continuar sem voltar ao início).
    «Diga três vezes: X» não é lido: a frase X é dita três vezes, cada uma numa fala, com pausa longa entre elas."""
    try:
        from . import repeticao as REP
    except ImportError:
        import repeticao as REP
    d = info(rotulo)
    etapas = []

    def add(nome, texto):
        texto = (texto or "").strip()
        if texto:
            etapas.append({"i": len(etapas), "rotulo": nome, "texto": texto, "falas": REP.partir(texto)})
    add("Para que serve", d["para"])
    add("Preparo", d["preparo"])
    for k, p in enumerate(d["passos"]):
        add("Passo %d" % (k + 1), p)
    add("Para fechar", d["fecho"])
    return {"categoria": rotulo, "rotulo": d["rotulo"], "estilo": d["estilo"], "paleta": d["paleta"], "etapas": etapas}
