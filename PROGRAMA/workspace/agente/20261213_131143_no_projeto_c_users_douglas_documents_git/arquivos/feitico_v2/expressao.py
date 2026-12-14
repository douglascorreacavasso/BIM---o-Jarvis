# -*- coding: utf-8 -*-
"""Marcações de fala do Feitiço Guiado: o que o doug escreve no texto para dizer COMO o trecho deve ser falado.
Escrito pelo Claude em 06/12/2026 (pedido do doug), com as ferramentas de voz do ORFEU como base (pausas por reticências/barras, ambiências
Rádio, Podcast, Cinemático, Sussurro/íntimo, Telefone e Estádio; tom, velocidade, corpo, presença, brilho, eco, coro, reverb, delay, flanger, compressor).

SINTAXE (tudo aceita letras maiúsculas, minúsculas e acentos):
  ...                    pausa SEM falar (1,2 s; mais pontinhos, mais pausa). O som de fundo continua.
  |   ou   [2s]          pausa curta de 0,6 s por barra, ou o tempo exato.   [pausa 5] também.
  (efeito: texto)        o texto é falado com o efeito:   (mais alto: Eu estou aqui.)
  (texto)[efeito]        mesmo efeito, escrito do lado:    (Eu estou aqui.)[mais alto]
  {efeito: texto...}     BLOCO grande (pode ter vários parágrafos) e pode ter outros blocos DENTRO:
                         {sussurrando: Respire fundo. (mais alto: Agora!) E solte.}
  efeito1 + efeito2      vários efeitos juntos:   {sussurrando + devagar: ...}
  [sino] [respiro] ...   sons sem voz (veja a lista).
  {palavra}              (sem dois-pontos) é o comando embutido de sempre: mais lento e grave.
Nada disto muda um texto que não usa as marcações: roteiros antigos continuam iguais."""
from __future__ import annotations
import difflib
import re
import unicodedata

PROFUNDIDADE_MAX = 6
PONTOS_S = 1.2           # "..." = 1,2 s; cada ponto a mais soma 0,6 s
BARRA_S = 0.6


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9+%.,\- ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------------------------- tabela de efeitos
# chave canônica -> (grupo, aliases, descrição curta, atributos)
_E = []


def _e(nome, grupo, aliases, desc, attrs, exemplo=None):
    _E.append((nome, grupo, aliases, desc, attrs, exemplo or f"({nome}: Fique aqui.)"))


_e("mais alto", "Volume", ["alto", "forte", "mais forte", "aumentar volume"], "fala 6 dB mais alta", {"db": 6})
_e("muito alto", "Volume", ["altissimo", "bem alto"], "fala 10 dB mais alta", {"db": 10})
_e("gritando", "Volume", ["grito"], "bem alto, um pouco mais rápido e mais agudo", {"db": 10, "vel": 1.1, "tom": 1.0, "comp": 40})
_e("mais baixo", "Volume", ["baixo", "baixinho", "mais fraco"], "fala 6 dB mais baixa", {"db": -6})
_e("muito baixo", "Volume", ["baixissimo", "bem baixo"], "fala 12 dB mais baixa", {"db": -12})

_e("mais entonacao", "Entonação", ["entonacao", "entonado", "expressivo", "com entonacao", "com emocao", "emocionado", "mais expressivo"],
   "mais ênfase e melodia: um pouco mais devagar, mais agudo e com ondulação suave do tom", {"vel": 0.95, "tom": 0.8, "db": 1.5, "contorno": 0.6})
_e("muita entonacao", "Entonação", ["dramatico", "teatral", "bem expressivo"], "entonação exagerada, quase teatral", {"vel": 0.9, "tom": 1.5, "db": 3, "contorno": 1.0})
_e("sem entonacao", "Entonação", ["monotono", "plano", "linear"], "voz plana, sem variação de volume", {"plano": 1, "comp": 70})

_e("mais devagar", "Velocidade", ["devagar", "lento", "mais lento", "pausadamente lento"], "20% mais lento", {"vel": 0.8})
_e("muito devagar", "Velocidade", ["bem devagar", "lentissimo"], "35% mais lento", {"vel": 0.65})
_e("mais rapido", "Velocidade", ["rapido", "mais ligeiro"], "20% mais rápido", {"vel": 1.2})
_e("muito rapido", "Velocidade", ["bem rapido", "rapidissimo"], "40% mais rápido", {"vel": 1.4})
_e("pausado", "Velocidade", ["com pausas", "frase a frase"], "devagar, com uma pausa depois de cada frase", {"vel": 0.88, "frases_pausadas": 0.6})

_e("mais grave", "Tom", ["grave", "voz grave"], "voz mais grave (−2,5 semitons) e com mais corpo", {"tom": -2.5, "corpo": 3})
_e("muito grave", "Tom", ["bem grave", "gravissimo"], "voz bem grave (−5 semitons)", {"tom": -5, "corpo": 5})
_e("mais agudo", "Tom", ["agudo", "voz aguda"], "voz mais aguda (+2,5 semitons)", {"tom": 2.5, "brilho": 2})
_e("muito agudo", "Tom", ["bem agudo", "agudissimo"], "voz bem aguda (+5 semitons)", {"tom": 5, "brilho": 3})

_e("sussurrando", "Timbre", ["sussurro", "sussurrado", "sussurrar", "cochichando", "cochicho", "cochichado", "em sussurro"],
   "SUSSURRO: a voz perde o tom e vira sopro (simulado: o programa troca a fase da fala por ruído)", {"sussurro": 1})
_e("intimo", "Timbre", ["perto", "ao pe do ouvido", "de pertinho", "intima", "sussurro intimo"], "voz bem perto do ouvido, quente e baixa (ORFEU: Sussurro / íntimo)",
   {"lp": 6500, "corpo": 2, "db": -2, "eco": 6})
_e("radio", "Timbre", ["locutor", "propaganda", "radio propaganda"], "voz de locutor de rádio (ORFEU: Propaganda / Rádio)", {"radio": 1})
_e("podcast", "Timbre", ["limpo", "podcast limpo"], "voz limpa e encorpada de podcast (ORFEU)", {"podcast": 1})
_e("cinematico", "Timbre", ["cinematografico", "trailer", "cinema"], "grave com eco grande, de trailer (ORFEU: Cinemático)", {"cinema": 1})
_e("telefone", "Timbre", ["retro", "telefone velho", "radio velho"], "voz de telefone, só médios (ORFEU: Telefone / retrô)", {"telefone": 1})
_e("estadio", "Timbre", ["estadio grande", "eco de estadio"], "eco grande de estádio (ORFEU)", {"estadio": 1})
_e("eco", "Ambiente", ["ecoando", "com eco"], "eco curto", {"eco": 40})
_e("eco longo", "Ambiente", ["ecoando longe", "eco grande"], "eco longo, repetindo ao longe", {"eco": 75})
_e("reverb", "Ambiente", ["reverberando", "com reverb", "com ambiente"], "reverberação de sala", {"reverb": 40})
_e("caverna", "Ambiente", ["templo", "catedral", "salao grande"], "reverberação grande, como numa caverna ou templo", {"reverb": 90, "db": -1})
_e("distante", "Ambiente", ["longe", "ao longe", "de longe"], "voz ao longe: abafada, com reverb e mais baixa", {"lp": 4500, "reverb": 45, "db": -5})
_e("abafado", "Timbre", ["abafada", "atras da parede"], "voz abafada, sem agudos", {"lp": 2200})
_e("brilhante", "Timbre", ["claro", "clara"], "mais agudos, voz clara", {"brilho": 4})
_e("quente", "Timbre", ["calor", "aveludado"], "mais graves e menos agudos, voz quente", {"corpo": 3, "lp": 9000})
_e("metalico", "Timbre", ["robotico", "robo"], "voz metálica (flanger e coro, ORFEU)", {"flanger": 1, "coro": 40})

_e("firme", "Emoção", ["decidido", "seguro", "segura"], "firme: mais alto, um pouco mais devagar e mais grave", {"db": 3, "vel": 0.92, "tom": -0.5})
_e("suave", "Emoção", ["delicado", "gentil", "macio"], "suave: mais baixo, devagar e levemente mais grave", {"db": -3, "vel": 0.92, "tom": -0.5})
_e("calmo", "Emoção", ["tranquilo", "sereno", "calma"], "calmo: devagar, baixo e grave", {"vel": 0.88, "db": -2, "tom": -1})
_e("urgente", "Emoção", ["apressado", "com pressa"], "urgente: rápido, alto e mais agudo", {"vel": 1.2, "db": 3, "tom": 1})
_e("alegre", "Emoção", ["sorrindo", "feliz", "animado"], "alegre: mais agudo, um pouco mais rápido e brilhante", {"tom": 1.5, "vel": 1.05, "brilho": 2})
_e("triste", "Emoção", ["choroso", "melancolico", "tristonho"], "triste: grave, lento e baixo", {"tom": -1.5, "vel": 0.88, "db": -2, "lp": 7500})
_e("misterioso", "Emoção", ["enigmatico", "sombrio"], "misterioso: grave, baixo e com eco leve", {"tom": -2, "db": -3, "vel": 0.9, "eco": 20, "reverb": 25})
_e("solene", "Emoção", ["majestoso", "ritual"], "solene: lento, grave e com reverb", {"vel": 0.85, "tom": -1.5, "reverb": 35, "db": 1})
_e("carinhoso", "Emoção", ["amoroso", "terno", "afetuoso"], "carinhoso: baixo, perto e quente", {"db": -3, "vel": 0.9, "lp": 7000, "corpo": 2})
_e("autoritario", "Emoção", ["imponente", "comandando", "de comando"], "autoridade: grave, alto e compacto", {"tom": -2, "db": 4, "vel": 0.9, "comp": 40})
_e("hipnotico", "Emoção", ["hipnotizante", "de transe", "transe"], "hipnótico: bem lento, grave e com leve pulsação do volume", {"vel": 0.78, "tom": -1, "db": -2, "tremolo": 0.25})
_e("sonolento", "Emoção", ["com sono", "dormindo", "sonolenta"], "sonolento: bem lento, baixo e abafado", {"vel": 0.75, "db": -5, "tom": -1.5, "lp": 6000})
_e("suspirando", "Emoção", ["suspirado", "com suspiro", "soprado"], "suspirado: lento, baixo e com sopro de respiração", {"vel": 0.8, "db": -4, "respiro": 1, "lp": 7000})
_e("tremulo", "Emoção", ["tremendo", "com medo", "trêmulo"], "trêmulo: a voz treme", {"tremolo": 0.55, "vibrato": 0.6})
_e("cantando", "Emoção", ["cantado", "cantarolando"], "cantado: ondulação do tom", {"vibrato": 1.0, "tom": 1.0})
_e("enfatizar", "Ênfase", ["destacar", "enfase", "com enfase"], "destaca: mais alto, mais devagar e com uma pausa antes e depois", {"db": 3, "vel": 0.9, "pausa_antes": 0.25, "pausa_depois": 0.25})

_e("crescendo", "Dinâmica", ["aumentando", "crescente"], "começa baixo e vai ficando mais alto (+12 dB ao longo do trecho)", {"rampa": "cresc"})
_e("diminuindo", "Dinâmica", ["decrescendo", "decrescente"], "começa alto e vai ficando mais baixo (−12 dB ao longo do trecho)", {"rampa": "decresc"})
_e("sumindo", "Dinâmica", ["desvanecendo", "apagando"], "a voz some até o silêncio no fim do trecho", {"rampa": "sumindo"})
_e("surgindo", "Dinâmica", ["aparecendo", "emergindo"], "a voz surge do silêncio no começo do trecho", {"rampa": "surgindo"})

_e("esquerda", "Espaço", ["lado esquerdo", "pela esquerda"], "a voz sai só pelo ouvido esquerdo (fones)", {"pan": -1.0})
_e("direita", "Espaço", ["lado direito", "pela direita"], "a voz sai só pelo ouvido direito (fones)", {"pan": 1.0})
_e("centro", "Espaço", ["no centro"], "a voz no meio", {"pan": 0.0})
_e("girando", "Espaço", ["rodando", "circulando"], "a voz passeia da esquerda para a direita e volta (fones)", {"pan": "gira"})

EFEITOS = {n: dict(grupo=g, aliases=a, desc=d, attrs=at, exemplo=ex) for n, g, a, d, at, ex in _E}
_ALIAS = {}
for _n, _d in EFEITOS.items():
    _ALIAS[norm(_n)] = _n
    for _a in _d["aliases"]:
        _ALIAS[norm(_a)] = _n

# sons sem voz: nome canônico -> (aliases, descrição, duração padrão em s)
SONS = {
    "sino": (["sino tibetano", "tigela"], "sino tibetano (tigela) com cauda longa", 6.0),
    "respiro": (["inspire", "inspiracao", "respirar"], "som de respiração entrando", 2.5),
    "suspiro": (["solte", "expire", "expiracao"], "som de suspiro soltando o ar", 2.5),
    "batida": (["coracao", "batimento"], "batida de coração (4 batidas)", 4.0),
    "gota": (["pingo"], "uma gota d'água com eco", 2.5),
    "ondas": (["mar"], "ondas do mar chegando e indo", 8.0),
    "vento": (["ventania", "brisa"], "vento suave", 6.0),
    "chuva": (["chuvisco"], "chuva fina", 8.0),
    "om": (["zumbido", "mantra"], "zumbido grave de 136,1 Hz (om)", 6.0),
    "bruma": (["silencio com ar", "ar"], "ruído rosa muito baixo, como o ar de um quarto", 6.0),
}
_SOM_ALIAS = {}
for _n, (_a, _d, _s) in SONS.items():
    _SOM_ALIAS[norm(_n)] = _n
    for _x in _a:
        _SOM_ALIAS[norm(_x)] = _n

_NUM = [
    (re.compile(r"^volume\s*([+-]?\d+(?:[.,]\d+)?)\s*(?:db)?$"), "db", lambda m: float(m.group(1).replace(",", ".")), (-30, 20)),
    (re.compile(r"^velocidade\s*(\d{2,3})\s*%?$"), "vel", lambda m: int(m.group(1)) / 100.0, (0.5, 1.8)),
    (re.compile(r"^tom\s*([+-]?\d+(?:[.,]\d+)?)$"), "tom", lambda m: float(m.group(1).replace(",", ".")), (-12, 12)),
    (re.compile(r"^repetir\s*(\d)\s*x?$"), "repetir", lambda m: int(m.group(1)), (2, 5)),
    (re.compile(r"^eco\s*(\d{1,3})$"), "eco", lambda m: float(m.group(1)), (0, 100)),
    (re.compile(r"^reverb\s*(\d{1,3})$"), "reverb", lambda m: float(m.group(1)), (0, 100)),
    (re.compile(r"^pausa antes\s*(\d+(?:[.,]\d+)?)\s*s?$"), "pausa_antes", lambda m: float(m.group(1).replace(",", ".")), (0, 20)),
    (re.compile(r"^pausa depois\s*(\d+(?:[.,]\d+)?)\s*s?$"), "pausa_depois", lambda m: float(m.group(1).replace(",", ".")), (0, 20)),
]

_SOMA = {"db", "tom", "corpo", "presenca", "brilho"}
_MULT = {"vel", "repetir"}
_MAXIMO = {"eco", "reverb", "coro", "tremolo", "vibrato", "contorno", "comp", "frases_pausadas", "pausa_antes", "pausa_depois", "respiro", "flanger"}
_MINIMO = {"lp"}


def juntar(a: dict, b: dict) -> dict:
    """Acumula atributos: soma dB/semitons, multiplica velocidade, pega o maior eco/reverb etc., o último vence em pan e rampa."""
    r = dict(a)
    for k, v in b.items():
        if k in _SOMA:
            r[k] = r.get(k, 0.0) + v
        elif k in _MULT:
            r[k] = r.get(k, 1.0) * v
        elif k in _MAXIMO:
            r[k] = max(r.get(k, 0.0), v)
        elif k in _MINIMO:
            r[k] = min(r.get(k, 99999), v)
        else:
            r[k] = v
    if "vel" in r:
        r["vel"] = max(0.5, min(1.8, r["vel"]))
    if "tom" in r:
        r["tom"] = max(-12.0, min(12.0, r["tom"]))
    if "db" in r:
        r["db"] = max(-30.0, min(20.0, r["db"]))
    return r


def _um(parte: str):
    """Um efeito (nome, alias ou numérico) -> (attrs, rótulo canônico) ou None."""
    p = norm(parte)
    if p in _ALIAS:
        n = _ALIAS[p]
        return dict(EFEITOS[n]["attrs"]), n
    for rx, chave, f, (lo, hi) in _NUM:
        m = rx.match(p)
        if m:
            v = max(lo, min(hi, f(m)))
            return {chave: v}, p
    return None


def _partes(prefixo: str):
    p = norm(prefixo)
    brutas = [x.strip() for x in re.split(r"\s*[+;]\s*|\s*,\s*|\s+e\s+", p) if x.strip()]
    return brutas


def validar_prefixo(prefixo: str):
    """Devolve ('ok', attrs, nomes) | ('quase', None, sugestoes) | ('nao', None, None)."""
    partes = _partes(prefixo)
    if not partes or len(prefixo) > 90:
        return "nao", None, None
    attrs, nomes, ruins = {}, [], []
    for x in partes:
        r = _um(x)
        if r:
            attrs = juntar(attrs, r[0]); nomes.append(r[1])
        else:
            ruins.append(x)
    if not ruins:
        return "ok", attrs, nomes
    if nomes:                                   # parte boa + parte desconhecida: provável erro de digitação
        sug = [difflib.get_close_matches(x, list(_ALIAS), 1, 0.6) for x in ruins]
        return "quase", None, [(x, (s[0] if s else None)) for x, s in zip(ruins, sug)]
    sug = [difflib.get_close_matches(x, list(_ALIAS), 1, 0.78) for x in ruins]
    if any(sug):
        return "quase", None, [(x, (s[0] if s else None)) for x, s in zip(ruins, sug)]
    return "nao", None, None


def _linha(s, pos):
    return s.count("\n", 0, pos) + 1


_RE_PAUSA = re.compile(r"\[\s*pausa\s+([0-9]+(?:[.,][0-9]+)?)\s*s?\s*\]", re.I)
_RE_SEG = re.compile(r"\[\s*([0-9]+(?:[.,][0-9]+)?)\s*s\s*\]", re.I)
_RE_COLCH = re.compile(r"\[([^\[\]\n]{1,60})\]")


def usa(texto: str) -> bool:
    """True se o texto tem alguma marcação nova (efeito, som, barra, [2s]). Texto antigo (só {palavra}, [pausa N], ...) devolve False."""
    return bool(analisar(texto)["usa"])


def analisar(texto: str) -> dict:
    """{usa, nos, erros, avisos}.  nos: lista de dicts
       {'t':'fala','texto','attrs','linha'} | {'t':'pausa','s'} | {'t':'som','nome','s','attrs'} | {'t':'quebra'} (linha em branco)."""
    t = (texto or "").replace("\r", "")
    nos, erros, avisos = [], [], []
    estado = {"usa": False, "buf": [], "attrs_buf": None}

    def _flush(attrs, pos):
        txt = "".join(estado["buf"])
        estado["buf"] = []
        if txt.strip():
            nos.append({"t": "fala", "texto": txt, "attrs": dict(attrs), "linha": _linha(t, max(0, pos - 1))})
        elif txt:
            nos.append({"t": "espaco"})

    def corpo(i, fim, attrs, prof, abre_pos):
        """Lê a partir de i até o fecho `fim` ('}' ou ')' ou None). Devolve (indice depois do fecho, achou_fecho)."""
        n = len(t)
        while i < n:
            ch = t[i]
            if fim and ch == fim:
                _flush(attrs, i)
                return i + 1, True
            if ch == "\n":
                m = re.match(r"\n[ \t]*\n(?:[ \t]*\n)*", t[i:])
                if m:
                    _flush(attrs, i)
                    nos.append({"t": "quebra"})
                    i += len(m.group(0))
                    continue
                estado["buf"].append(" ")
                i += 1
                continue
            if ch in "{(":
                fech = "}" if ch == "{" else ")"
                k = t.find(":", i + 1, min(n, i + 1 + 90))
                tem_prefixo = k != -1 and not re.search(r"[{}()\[\]\n]", t[i + 1:k])
                if tem_prefixo:
                    estado_p, at, info = validar_prefixo(t[i + 1:k])
                    if estado_p == "ok":
                        if prof + 1 > PROFUNDIDADE_MAX:
                            erros.append({"codigo": "PROFUNDIDADE", "mensagem": f"Blocos de efeito aninhados demais (máximo {PROFUNDIDADE_MAX}).", "linha": _linha(t, i), "trecho": t[i:i + 40]})
                        estado["usa"] = True
                        _flush(attrs, i)
                        j = k + 1
                        if j < n and t[j] == " ":
                            j += 1
                        ini = len(nos)
                        novo = juntar(attrs, at)
                        j, achou = corpo(j, fech, novo, prof + 1, i)
                        if not achou:
                            erros.append({"codigo": "BLOCO_ABERTO", "mensagem": f"O bloco de efeito '{t[i + 1:k].strip()}' abriu com '{ch}' e nunca fechou com '{fech}'.", "linha": _linha(t, i), "trecho": t[i:i + 50]})
                        elif not any(x["t"] in ("fala", "som", "pausa") for x in nos[ini:]):
                            erros.append({"codigo": "BLOCO_VAZIO", "mensagem": "O bloco de efeito está vazio: não há texto dentro.", "linha": _linha(t, i), "trecho": t[i:j][:50]})
                        i = j
                        continue
                    if estado_p == "quase":
                        sug = "; ".join(f"'{a}'" + (f" (quis dizer '{b}'?)" if b else " (não existe)") for a, b in info)
                        erros.append({"codigo": "EFEITO_DESCONHECIDO", "mensagem": "Efeito não reconhecido: " + sug + ". Veja a lista em Marcações.", "linha": _linha(t, i), "trecho": t[i:k + 1][:60]})
                        # segue tratando o conteúdo como texto comum para não perder o resto da análise
                if ch == "{":
                    j = _achar_par(t, i, "{", "}")
                    if j != -1:                                   # comando embutido de sempre: {palavra} fica como texto, com as chaves
                        estado["buf"].append(t[i:j + 1])
                        i = j + 1
                        continue
                if ch == "(":
                    # parênteses comuns: (texto)[efeito] e (texto)(efeito) dão o efeito "do lado"; senão o texto vai como está
                    j = _achar_par(t, i, "(", ")")
                    if j != -1:
                        interno = t[i + 1:j]
                        resto = t[j + 1:]
                        m = re.match(r"\s?\[([^\[\]\n]{1,60})\]", resto) or re.match(r"\s?\(([^()\n]{1,60})\)", resto)
                        if m:
                            ep, at, info = validar_prefixo(m.group(1))
                            if ep == "ok":
                                estado["usa"] = True
                                _flush(attrs, i)
                                nos.extend(analisar_interno(interno, juntar(attrs, at), prof + 1, _linha(t, i)))
                                i = j + 1 + len(m.group(0))
                                continue
                            if ep == "quase" and m.group(0).lstrip().startswith("["):
                                sug = "; ".join(f"'{a}'" + (f" (quis dizer '{b}'?)" if b else " (não existe)") for a, b in info)
                                erros.append({"codigo": "EFEITO_DESCONHECIDO", "mensagem": "Efeito não reconhecido: " + sug, "linha": _linha(t, i), "trecho": t[i:j + 1 + len(m.group(0))][:60]})
                        estado["buf"].append("(")                 # parênteses comuns: lê o miolo (pode ter blocos) e devolve o ')'
                        i, _ = corpo(i + 1, ")", attrs, prof, i)
                        estado["buf"].append(")")
                        continue
                estado["buf"].append(ch)
                i += 1
                continue
            if ch == "[":
                m = _RE_COLCH.match(t, i)
                if m:
                    cont = m.group(1)
                    if _RE_PAUSA.fullmatch(m.group(0)):
                        mm = _RE_PAUSA.fullmatch(m.group(0))
                        _flush(attrs, i)
                        nos.append({"t": "pausa", "s": float(mm.group(1).replace(",", "."))})
                        i = m.end()
                        continue
                    if _RE_SEG.fullmatch(m.group(0)):
                        estado["usa"] = True
                        _flush(attrs, i)
                        nos.append({"t": "pausa", "s": float(_RE_SEG.fullmatch(m.group(0)).group(1).replace(",", "."))})
                        i = m.end()
                        continue
                    pn = norm(cont)
                    mp = re.match(r"^([a-z ]+?)(?:\s+(\d+(?:[.,]\d+)?)\s*s?)?$", pn)
                    if mp and mp.group(1).strip() in _SOM_ALIAS:
                        estado["usa"] = True
                        _flush(attrs, i)
                        nome = _SOM_ALIAS[mp.group(1).strip()]
                        dur = float(mp.group(2).replace(",", ".")) if mp.group(2) else SONS[nome][2]
                        nos.append({"t": "som", "nome": nome, "s": max(0.3, min(60.0, dur)), "attrs": dict(attrs), "linha": _linha(t, i)})
                        i = m.end()
                        continue
                    # colchete que não é nada conhecido: fica como texto (a conferência antiga já avisa)
                estado["buf"].append(ch)
                i += 1
                continue
            if ch == "|":
                estado["usa"] = True
                j = i
                while j < n and t[j] == "|":
                    j += 1
                _flush(attrs, i)
                nos.append({"t": "pausa", "s": BARRA_S * (j - i)})
                i = j
                continue
            if ch == "." or ch == "…":
                m = re.match(r"(?:\.{3,}|…+)", t[i:])
                if m:
                    pts = len(m.group(0)) if m.group(0)[0] == "." else 3
                    _flush(attrs, i)
                    nos.append({"t": "pausa", "s": PONTOS_S + 0.6 * max(0, pts - 3), "pontos": True})
                    i += len(m.group(0))
                    continue
            if ch in "})" and fim is None:
                if ch == "}":
                    erros.append({"codigo": "BLOCO_FECHADO_SOBRANDO", "mensagem": "Tem um '}' sem abertura.", "linha": _linha(t, i), "trecho": t[max(0, i - 20):i + 20].replace("\n", " ")})
                estado["buf"].append(ch)
                i += 1
                continue
            estado["buf"].append(ch)
            i += 1
        _flush(attrs, i)
        return i, False if fim else True

    corpo(0, None, {}, 0, 0)
    # junta falas vizinhas com os mesmos atributos (sem quebra no meio)
    return {"usa": estado["usa"], "nos": _limpar(nos), "erros": erros, "avisos": avisos}


def _achar_par(t, i, a, b):
    d = 0
    for j in range(i, len(t)):
        if t[j] == a:
            d += 1
        elif t[j] == b:
            d -= 1
            if d == 0:
                return j
        elif t[j] == "\n" and re.match(r"\n[ \t]*\n", t[j:]):
            return -1
    return -1


def analisar_interno(txt, attrs, prof, linha):
    r = analisar(txt)
    for n in r["nos"]:
        if n["t"] == "fala":
            n["attrs"] = juntar(attrs, n["attrs"])
            n["linha"] = linha
        elif n["t"] == "som":
            n["attrs"] = juntar(attrs, n.get("attrs", {}))
    return r["nos"]


def _limpar(nos):
    out = []
    for n in nos:
        if n["t"] == "espaco":
            if out and out[-1]["t"] == "fala":
                out[-1]["texto"] += " "
            continue
        if n["t"] == "fala" and out and out[-1]["t"] == "fala" and out[-1]["attrs"] == n["attrs"]:
            out[-1]["texto"] = out[-1]["texto"] + n["texto"]
            continue
        out.append(n)
    for n in out:
        if n["t"] == "fala":
            n["texto"] = re.sub(r"[ \t]+", " ", n["texto"]).strip()
    return [n for n in out if not (n["t"] == "fala" and not n["texto"])]


def texto_limpo(texto: str) -> str:
    """O texto sem as marcações (para legenda e leitura): só o que é falado, parágrafos separados por linha em branco."""
    r = analisar(texto)
    if not r["usa"]:
        return texto or ""
    partes, par = [], []
    for n in r["nos"]:
        if n["t"] == "fala":
            par.append(n["texto"])
        elif n["t"] == "quebra":
            if par:
                partes.append(" ".join(par)); par = []
    if par:
        partes.append(" ".join(par))
    return "\n\n".join(partes)


def sons_e_efeitos_usados(texto: str):
    r = analisar(texto)
    efeitos, sons = set(), set()
    for n in r["nos"]:
        if n["t"] == "som":
            sons.add(n["nome"])
    return sons


def catalogo():
    """Lista para a tela de tutorial: grupos de efeitos, sons e formas numéricas."""
    grupos = {}
    for n, d in EFEITOS.items():
        grupos.setdefault(d["grupo"], []).append({"nome": n, "aliases": d["aliases"], "desc": d["desc"], "exemplo": d["exemplo"], "attrs": d["attrs"]})
    return {"grupos": grupos, "sons": {n: {"aliases": a, "desc": d, "duracao_s": s} for n, (a, d, s) in SONS.items()},
            "numericos": ["volume +6 dB", "volume -8 dB", "velocidade 80%", "velocidade 120%", "tom +2", "tom -3", "repetir 3x", "eco 50", "reverb 60", "pausa antes 1", "pausa depois 2"],
            "pausas": ["...  (1,2 s)", "..... (2,4 s)", "|  (0,6 s)", "||| (1,8 s)", "[2s]", "[pausa 5]"]}


def estimar_s(texto: str, velocidade=112.0, pausa_entre=3.0):
    """Estimativa de duração (s) levando em conta velocidade dos efeitos, pausas e sons. None se não usa marcação."""
    r = analisar(texto)
    if not r["usa"]:
        return None
    ppm = max(60.0, float(velocidade) * 1.12)
    tot, em_par = 0.0, False
    for n in r["nos"]:
        if n["t"] == "fala":
            pal = len(re.findall(r"\w+", re.sub(r"\[[^\]]*\]", " ", n["texto"])))
            v = n["attrs"].get("vel", 1.0)
            tot += pal / (ppm * v) * 60.0 * n["attrs"].get("repetir", 1) + n["attrs"].get("pausa_antes", 0) + n["attrs"].get("pausa_depois", 0)
            em_par = True
        elif n["t"] == "pausa":
            tot += n["s"]
        elif n["t"] == "som":
            tot += n["s"]
        elif n["t"] == "quebra":
            if em_par:
                tot += float(pausa_entre)
            em_par = False
    if em_par:
        tot += float(pausa_entre)
    return tot + 10.0
