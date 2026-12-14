# -*- coding: utf-8 -*-
"""
motor.py — ESPELHO EXECUTÁVEL do cérebro (port fiel de motor_logico.js)

O cérebro (cerebro_lab.json) é lógica de programação em forma de grafo. Aqui essa
lógica vira Python que RODA: mesmas funções, mesmos nomes, MESMA ORDEM do motor JS.
Um executor — Cerebro.turno(texto) — roda tudo: entra -> processa -> responde.

Fidelidade: portado linha a linha do motor_logico.js. Float é IEEE-754 nos dois
(JS e Python), então a matemática bate. Validado comparando a fala Python x JS.

Uso:
    from motor import Cerebro
    c = Cerebro("../cerebro_lab.json")
    print(c.turno("o que o cachorro e o gato tem em comum"))
ou:  python motor.py "tudo bem ?"
"""

import json
import math
import re
import time
import unicodedata

# ===================== CONSTANTES (iguais ao JS) =====================
TAXA_HEBB = 0.05
TAXA_DECAY = 0.01
CICLOS_PROPAGACAO = 6
ENERGIA_INICIAL = 100
PESO_REFERENCIA = 200
PESO_MINIMO = 1
EMPURRAO_CAMADA_VENCEDORA = 8
MAX_ARESTAS_NOVAS_POR_TURNO = 40
PESO_INICIAL_ARESTA_NOVA = 20
FATOR_SATURACAO = 30
PESO_MAX = 5000


# ---- helpers p/ replicar `??` (nullish) e `||` (falsy) do JS ----
def nn(v, d):   # nullish: só None/ausente cai no default (0 permanece 0)
    return d if v is None else v


def orr(v, d):  # OR do JS: qualquer falsy (0, '', None) cai no default
    return v if v else d


# Math.min/max do JS PROPAGAM NaN (Math.min(a,NaN)===NaN). O min/max do Python
# não — então replico p/ fidelidade bit a bit no setor_executivo.
def _jsmin(a, b):
    return float("nan") if (a != a or b != b) else min(a, b)


def _jsmax(a, b):
    return float("nan") if (a != a or b != b) else max(a, b)


def _norm(s):
    s = "" if s is None else str(s)
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.lower().strip()


normalizar_para_busca = _norm

_RELOK = {"e_um", "tem", "faz", "leva_a", "abstrai", "definido_por",
          "conhecido_como", "possui", "instancia_de", "similar_a"}
_STOP = set(_norm(w) for w in (
    "o a os as um uma de da do das dos e em no na nos nas que qual quais quem onde "
    "quando como porque por para com sem sobre entre tem é sao ser esta estao me te "
    "se meu minha seu sua eu voce ele ela nos isso isto ja nao sim mais menos muito "
    "pouco tambem explica relacao ligacao significa pode coisa entao aqui sera comum "
    "mesmo cada todo planeta a").split())

_CAMADAS_PROCESSO = {"planejamento", "curiosidade", "inferencia", "exec", "digestao",
                     "auto_teste", "criacao", "contrapeso", "dialogo_interno",
                     "abstracao", "tec_padrao", "meta", "simulacao", "fluxo"}


class Cerebro:
    # ===================== 1. CARGA DO GRAFO =====================
    def __init__(self, caminho):
        print(f"Lendo {caminho} ...")
        with open(caminho, "r", encoding="utf-8") as f:
            self.dados = json.load(f)
        self.nodes = self.dados["nodes"]
        self.edges = self.dados["edges"]
        self.mapaNodes = {}
        self.saidasPorNo = {}
        self.turno_n = 0
        self._bonusTipoCache = None
        self._entradaRecente = set()
        self._seedsTurno = []
        self._ultimoInput = ""
        self._ultimosDisparados = None
        self._seqSim = 0
        self._seqExt = 0

        for n in self.nodes:
            self.mapaNodes[n["id"]] = n
        # higiene de nós
        for n in self.nodes:
            a = n.get("acumulador")
            if not isinstance(a, (int, float)) or not math.isfinite(a):
                n["acumulador"] = 0
            t = n.get("threshold")
            if not isinstance(t, (int, float)) or not math.isfinite(t) or t <= 0:
                n["threshold"] = 5
        # higiene de arestas + índice de saídas
        _arestas_ruins = 0
        _limpas = []
        for e in self.edges:
            if not isinstance(e, dict) or not e.get("from") or not e.get("to"):
                _arestas_ruins += 1
                continue
            p = e.get("peso")
            if not isinstance(p, (int, float)) or not math.isfinite(p):
                e["peso"] = PESO_INICIAL_ARESTA_NOVA
            elif p > PESO_MAX:
                e["peso"] = PESO_MAX
            elif p < 0:
                e["peso"] = PESO_MINIMO
            self.saidasPorNo.setdefault(e["from"], []).append(e)
            _limpas.append(e)
        if _arestas_ruins:
            # remove de vez as arestas inválidas (v12 pode ter arestas especiais) — evita KeyError depois
            self.edges = _limpas
            self.dados["edges"] = _limpas
            print(f"  (removidas {_arestas_ruins} arestas sem from/to)")
        print(f"Grafo carregado: {len(self.nodes)} nós, {len(self.edges)} arestas.\n")
        try:
            self.quarentena_interna()
        except Exception:
            pass

    def ler_bonus_tipo(self):
        if self._bonusTipoCache is not None:
            return self._bonusTipoCache
        cfg = self.mapaNodes.get("[CONFIG_PROPAGACAO]")
        tab = cfg["_bonus_tipo"] if (cfg and cfg.get("_bonus_tipo")) else {"normal": 1.0}
        self._bonusTipoCache = tab
        return tab

    # ===================== AUXILIARES DE TEXTO =====================
    @staticmethod
    def tokenizar(texto):
        return [t.strip() for t in re.split(r"\s+", texto) if t.strip()]

    def localizar_nos_por_texto(self, tokens):
        encontrados = {}  # ordered-set (preserva ordem dos nós, igual [...Set] do JS)
        tokNorm = [t for t in (_norm(x) for x in tokens) if len(t) >= 2]
        for n in self.nodes:
            idNorm = _norm(n["id"])
            for tok in tokNorm:
                if idNorm == tok:
                    encontrados[n["id"]] = None; break
            for tok in tokNorm:
                if tok.startswith("camada:") and n.get("camada") and \
                        _norm(orr(n.get("camada"),"")) == tok.split(":")[1]:
                    encontrados[n["id"]] = None
            if not n.get("text"):
                continue
            textoNo = _norm(n["text"])
            for tok in tokNorm:
                rgx = r"\b" + re.escape(tok) + r"\b"
                if textoNo == tok or re.search(rgx, textoNo):
                    encontrados[n["id"]] = None; break
        return list(encontrados)

    def criar_nos_por_necessidade(self, tokens):
        criados = []
        proxId = self.dados.get("_next_node_id") or (len(self.nodes) + 7000000)
        existentesNorm = set()
        for n in self.nodes:
            if n.get("text"):
                existentesNorm.add(_norm(n["text"]))
            existentesNorm.add(_norm(n["id"]))
        for tok in tokens:
            tn = _norm(tok)
            if len(tn) < 2 or tn in existentesNorm:
                continue
            ehVisual = tok.startswith("visual_rgb_") or tok == "dado_visual"
            novoId = f"n_{proxId}"; proxId += 1
            novo = {
                "id": novoId, "text": tok,
                "camada": "percepcao_visual" if ehVisual else "aprendido",
                "acumulador": 0, "threshold": 5, "mass": 5, "_disparos": 0,
                "_valencia_pos": 0, "_valencia_neg": 0, "_homeostase": 0.05,
                "_grau_entrada": 1, "_contraste": 2, "_texto_base": _norm(tok),
                "_saturacao": 150, "_profundidade": "superficial",
                "_criado_turno": self.turno_n, "_criado_por": "necessidade",
                "_regime": "leve", "_freq_banda": 3.0, "_plasticidade": 0.35,
                "_decay_regime": 0.92,
            }
            self.nodes.append(novo)
            self.mapaNodes[novoId] = novo
            self.saidasPorNo.setdefault(novoId, [])
            existentesNorm.add(tn)
            criados.append(novoId)
        self.dados["_next_node_id"] = proxId
        return criados

    # ===================== 2. PROPAGAÇÃO =====================
    def v112_rotear(self, entradaTexto):
        mapaNodes, saidasPorNo, nodes = self.mapaNodes, self.saidasPorNo, self.nodes
        tokens = self.tokenizar(entradaTexto)
        self._entradaRecente = set(str(t).lower() for t in tokens)
        idsIniciais = self.localizar_nos_por_texto(tokens)
        for _id in self.criar_nos_por_necessidade(tokens):
            if _id not in idsIniciais:
                idsIniciais.append(_id)
        self._seedsTurno = list(idsIniciais)
        # [FIX FALA] religa a entrada ao órgão de montar frase (era lido e nunca setado)
        self._ultimoInput = entradaTexto
        _bonusTab = self.ler_bonus_tipo()

        # injeta pulso inicial
        for _id in idsIniciais:
            no = mapaNodes.get(_id)
            pre = no["acumulador"]
            no["acumulador"] = min(pre + ENERGIA_INICIAL, no["threshold"] * FATOR_SATURACAO)

        # dicts como ordered-set: em JS Set preserva ordem de inserção e a ORDEM
        # de disparo importa (energia entregue a um destino mais adiante no mesmo
        # ciclo pode fazê-lo cruzar o threshold). set() do Python é desordenado.
        disparadosNoTurno = {}
        ativos = dict.fromkeys(idsIniciais)

        for ciclo in range(CICLOS_PROPAGACAO):
            if not ativos:
                break
            proximosAtivos = {}
            for _id in ativos:
                no = mapaNodes.get(_id)
                if not no or no.get("_dormindo"):
                    continue
                if no["acumulador"] < no["threshold"]:
                    continue
                disparadosNoTurno[_id] = None
                no["_disparos"] = orr(no.get("_disparos"), 0) + 1

                saidas = saidasPorNo.get(_id, [])
                somaEfetiva = 0.0
                efetivos = []
                for aresta in saidas:
                    if aresta.get("_dormindo"):
                        efetivos.append(0); continue
                    dst = mapaNodes.get(aresta["to"])
                    if not dst:
                        efetivos.append(0); continue
                    contraste = orr(dst.get("_contraste"), 2)
                    grauEnt = orr(dst.get("_grau_entrada"), 1)
                    bonus = _bonusTab[aresta["tipo"]] if _bonusTab.get(aresta["tipo"]) is not None else 1.0
                    valorInfo = dst["_valor_info"] if dst.get("_valor_info") is not None else 1.0
                    pe = (math.pow(orr(aresta.get("peso"), 1), contraste) / grauEnt) * bonus * valorInfo
                    efetivos.append(pe)
                    somaEfetiva += pe
                if somaEfetiva <= 0:
                    somaEfetiva = 1

                for si, aresta in enumerate(saidas):
                    if aresta.get("_dormindo"):
                        continue
                    destino = mapaNodes.get(aresta["to"])
                    if not destino:
                        continue
                    fracao = efetivos[si] / somaEfetiva
                    energiaBruta = no["acumulador"] * fracao
                    homeostase = nn(destino.get("_homeostase"), 0)
                    energiaHomeo = energiaBruta * (1 - homeostase)
                    valenciaPos = orr(destino.get("_valencia_pos"), 0)
                    valenciaNeg = orr(destino.get("_valencia_neg"), 0)
                    deltaValencia = valenciaPos - valenciaNeg
                    energiaFinal = energiaHomeo + deltaValencia
                    if ciclo >= 1:
                        aresta["_co_disparo"] = orr(aresta.get("_co_disparo"), 0) + energiaFinal
                    if energiaFinal <= 0:
                        continue
                    acc = destino.get("acumulador")
                    if not isinstance(acc, (int, float)) or not math.isfinite(acc):
                        destino["acumulador"] = 0
                    th = destino.get("threshold")
                    if not isinstance(th, (int, float)) or not math.isfinite(th) or th <= 0:
                        destino["threshold"] = 5
                    acumAntes = destino["acumulador"]
                    destino["acumulador"] = min(acumAntes + energiaFinal,
                                                destino["threshold"] * FATOR_SATURACAO)
                    proximosAtivos[destino["id"]] = None

                no["acumulador"] -= no["threshold"]
                if no["acumulador"] > 0:
                    proximosAtivos[_id] = None
            ativos = proximosAtivos

        # tally por camada + empurrão
        LIMIAR_TALLY = 0.5
        porCamada = {}
        for n in nodes:
            if orr(n.get("acumulador"), 0) > LIMIAR_TALLY:
                cam = n.get("camada")
                porCamada[cam] = porCamada.get(cam, 0) + n["acumulador"]
        camadaVencedora, energiaMax = None, 0
        for c, v in porCamada.items():
            if v > energiaMax:
                energiaMax, camadaVencedora = v, c
        if camadaVencedora:
            for n in nodes:
                if n.get("camada") == camadaVencedora and orr(n.get("acumulador"), 0) > LIMIAR_TALLY:
                    n["acumulador"] += EMPURRAO_CAMADA_VENCEDORA
        self.camadaVencedora = camadaVencedora
        return list(disparadosNoTurno)

    # ===================== SUB-ETAPAS DO ASSENTAMENTO =====================
    def _cfgM(self, chave, default):
        cfgM = self.mapaNodes.get("[CONFIG_MANUTENCAO]")
        v = cfgM.get(chave) if cfgM else None
        return v if v is not None else default

    def convergencia_hierarquica(self, disparados):
        if not disparados or len(disparados) < 2:
            return
        forcaConv = self._cfgM("_forca_convergencia", 0.4)
        convergencia = {}
        for _id in disparados:
            noFonte = self.mapaNodes.get(_id)
            if not noFonte:
                continue
            for e in self.saidasPorNo.get(_id, []):
                if e.get("_dormindo"):
                    continue
                conv = convergencia.setdefault(e["to"], {"fontes": 0, "energia": 0})
                conv["fontes"] += 1
                conv["energia"] += orr(noFonte.get("acumulador"), 0) * orr(e.get("peso"), 1)
        for alvoId, conv in convergencia.items():
            if conv["fontes"] < 2:
                continue
            alvo = self.mapaNodes.get(alvoId)
            if not alvo:
                continue
            bonus = conv["energia"] * forcaConv * math.log2(conv["fontes"])
            alvo["acumulador"] = orr(alvo.get("acumulador"), 0) + bonus / 100

    def setor_executivo(self, disparados):
        if not disparados:
            return
        idxMax = 1
        for _id in disparados:
            n = self.mapaNodes.get(_id)
            if n and orr(n.get("_indice_parasita"), 0) > idxMax:
                idxMax = n["_indice_parasita"]
        for _id in disparados:
            n = self.mapaNodes.get(_id)
            if not n:
                continue
            txt = str(orr(n.get("text"), ""))
            palavras = len(txt.split()) if txt.strip() else 0
            amortecimento = 0
            if n.get("_eh_parasita"):
                # espelha JS: _indice_parasita ausente -> NaN -> envenena amortecimento
                ip = n.get("_indice_parasita")
                val = float("nan") if ip is None else (ip / idxMax) * 0.92 + 0.4
                amortecimento = _jsmax(amortecimento, _jsmin(0.92, val))
            if palavras >= 4:
                amortecimento = _jsmax(amortecimento, min(0.9, (palavras - 3) * 0.18))
            if amortecimento > 0:  # NaN>0 é False (igual JS)
                n["acumulador"] = orr(n.get("acumulador"), 0) * (1 - amortecimento)

    def modular_processo(self, disparados):
        amort = self._cfgM("_amortece_processo", 0.3)
        for _id in disparados:
            n = self.mapaNodes.get(_id)
            if not n:
                continue
            if n.get("camada") in _CAMADAS_PROCESSO:
                n["acumulador"] = orr(n.get("acumulador"), 0) * amort

    def arena_competicao(self, disparados):
        if not disparados or len(disparados) < 2:
            return
        forcaArena = self._cfgM("_forca_arena", 0.5)
        porAlvo = {}
        ativosSet = set(disparados)
        for _id in disparados:
            for e in self.saidasPorNo.get(_id, []):
                if e.get("_dormindo"):
                    continue
                if e["to"] not in ativosSet:
                    continue
                noFonte = self.mapaNodes.get(_id)
                porAlvo.setdefault(e["to"], []).append(
                    {"noId": _id, "energia": orr(noFonte.get("acumulador"), 0) if noFonte else 0})
        for competidores in porAlvo.values():
            if len(competidores) < 2:
                continue
            competidores.sort(key=lambda x: x["energia"], reverse=True)
            noVenc = self.mapaNodes.get(competidores[0]["noId"])
            if not noVenc:
                continue
            for i in range(1, len(competidores)):
                perdedor = self.mapaNodes.get(competidores[i]["noId"])
                if not perdedor:
                    continue
                transferencia = orr(perdedor.get("acumulador"), 0) * forcaArena
                perdedor["acumulador"] = orr(perdedor.get("acumulador"), 0) - transferencia
                noVenc["acumulador"] = orr(noVenc.get("acumulador"), 0) + transferencia * 0.5

    def manutencao_saturacao(self, disparados):
        limiarSat = self._cfgM("_limiar_saturacao_saida", 10000)
        for _id in disparados:
            saidas = self.saidasPorNo.get(_id, [])
            if len(saidas) < 2:
                continue
            soma = sum(orr(e.get("peso"), 0) for e in saidas if not e.get("_dormindo"))
            if soma > limiarSat:
                for e in saidas:
                    if e.get("_dormindo") or e.get("_consolidada"):
                        continue
                    if e.get("_peso_pre_rescale") is None:
                        e["_peso_pre_rescale"] = e["peso"]
                    e["peso"] = 1 + math.log10(1 + orr(e.get("peso"), 0))

    def respiracao_homeostatica(self, disparados):
        disparadosSet = set(disparados)
        drenagemBase = self._cfgM("_taxa_drenagem_base", 0.05)
        for n in self.nodes:
            if n["id"] in disparadosSet:
                continue
            if orr(n.get("acumulador"), 0) > 0:
                decReg = n.get("_decay_regime")
                homeostase = nn(n.get("_homeostase"), drenagemBase)
                if decReg is not None:
                    homeostase = 1 - decReg
                n["acumulador"] *= (1 - homeostase)
                if n["acumulador"] < 0.01:
                    n["acumulador"] = 0

    # ===================== 3. HEBBIANO + DECAY =====================
    def reforcar_e_decair(self, disparadosNoTurno):
        disparados = set(disparadosNoTurno)
        arestasQueTrabalharam = set()
        for aresta in self.edges:
            origemAtiva = aresta["from"] in disparados
            destinoAtivo = aresta["to"] in disparados
            if origemAtiva and destinoAtivo:
                nodeDst = self.mapaNodes.get(aresta["to"])
                nodeOrg = self.mapaNodes.get(aresta["from"])
                plastDst = nodeDst["_plasticidade"] if (nodeDst and nodeDst.get("_plasticidade") is not None) else TAXA_HEBB
                plastOrg = nodeOrg["_plasticidade"] if (nodeOrg and nodeOrg.get("_plasticidade") is not None) else TAXA_HEBB
                plast = max(plastDst, plastOrg)
                aresta["peso"] += plast * aresta["peso"]
                if aresta["peso"] > PESO_MAX:
                    aresta["peso"] = PESO_MAX
                aresta["hebb_count"] = orr(aresta.get("hebb_count"), 0) + 1
                arestasQueTrabalharam.add(aresta.get("id"))
            elif origemAtiva:
                arestasQueTrabalharam.add(aresta.get("id"))
        # decay
        for aresta in self.edges:
            if aresta.get("id") not in arestasQueTrabalharam:
                novoPeso = aresta["peso"] * (1 - TAXA_DECAY)
                aresta["peso"] = max(PESO_MINIMO, novoPeso)
        # plasticidade estrutural
        # JS: [...new Set(disparadosNoTurno)] -> dedupe PRESERVANDO a ordem. set()
        # do Python é desordenado e criaria pares diferentes; dict.fromkeys mantém a ordem.
        disparadosArr = [x for x in dict.fromkeys(disparadosNoTurno) if x]   # tolera nós None (formato v12)
        existentes = set(a["from"] + "|" + a["to"] for a in self.edges if a.get("from") and a.get("to"))
        criadas = 0
        for i in range(len(disparadosArr)):
            if criadas >= MAX_ARESTAS_NOVAS_POR_TURNO:
                break
            for j in range(i + 1, len(disparadosArr)):
                if criadas >= MAX_ARESTAS_NOVAS_POR_TURNO:
                    break
                a, b = disparadosArr[i], disparadosArr[j]
                chave = a + "|" + b
                if chave in existentes:
                    continue
                nova = {"id": "hebb_" + str(int(time.time() * 1000)) + "_" + str(criadas),
                        "from": a, "to": b, "peso": PESO_INICIAL_ARESTA_NOVA,
                        "hebb_count": 1, "tipo": "hebbiano_emergente", "_dormindo": False}
                self.edges.append(nova)
                self.saidasPorNo.setdefault(a, []).append(nova)
                existentes.add(chave)
                criadas += 1

    # ===================== APRENDIZADO POR ERRO (regra GENÉRICA de cálculo) =====================
    # O motor SÓ calcula: aqui ele pune o caminho errado e reforça o certo. O APRENDIZADO
    # em si é a mudança que fica nos NÓS e ARESTAS (valência, peso, sinapse nova) — no cérebro.
    def aprender_por_erro(self, disparadosErro, disparadosCorrecao):
        nmap = self.mapaNodes
        relatorio = {"puniu": [], "reforcou": [], "criou": []}
        setCorrecao = set(disparadosCorrecao)

        # 1. PUNIÇÃO: nós do caminho errado que NÃO estão na correção
        for _id in disparadosErro:
            if _id in setCorrecao:
                continue
            no = nmap.get(_id)
            if not no:
                continue
            no["_valencia_neg"] = orr(no.get("_valencia_neg"), 0) + 5
            for e in self.saidasPorNo.get(_id, []):
                if e["tipo"] in ("anatomica", "porta_de_entrada"):
                    continue
                pesoAntes = e["peso"]
                e["peso"] = max(1, e["peso"] * 0.7)
                if pesoAntes != e["peso"]:
                    relatorio["puniu"].append({"no": _id, "aresta": e.get("id")})

        # 2. REFORÇO: nós da correção ganham valência positiva
        for _id in disparadosCorrecao:
            no = nmap.get(_id)
            if not no:
                continue
            no["_valencia_pos"] = orr(no.get("_valencia_pos"), 0) + 5

        # 3. SINAPTOGÊNESE: liga nós da correção que co-ativaram (o caminho certo nascendo)
        correcaoLista = []
        for _id in disparadosCorrecao:
            n = nmap.get(_id)
            if n and n.get("text") and str(n["text"]).strip() and not str(n["text"]).startswith("["):
                correcaoLista.append(n)
            if len(correcaoLista) >= 10:
                break
        proxId = self.dados.get("_next_edge_id") or (len(self.edges) + 5000000)
        for i in range(len(correcaoLista) - 1):
            a, b = correcaoLista[i]["id"], correcaoLista[i + 1]["id"]
            existe = next((e for e in self.saidasPorNo.get(a, []) if e["to"] == b), None)
            if existe:
                existe["peso"] += 15
                existe["hebb_count"] = orr(existe.get("hebb_count"), 0) + 1
                relatorio["reforcou"].append({"de": a, "para": b})
            else:
                nova = {"id": f"e_{proxId}", "from": a, "to": b, "peso": 35, "hebb_count": 1,
                        "tipo": "hebbiano_emergente", "ordem": None, "_valencia": "calma", "_dormindo": False}
                proxId += 1
                self.edges.append(nova)
                self.saidasPorNo.setdefault(a, []).append(nova)
                relatorio["criou"].append({"de": a, "para": b})
        self.dados["_next_edge_id"] = proxId
        return relatorio

    # ===================== ETAPA 3: FALA =====================
    def quarentena_interna(self):
        q = 0
        for n in self.nodes:
            t = str(orr(n.get("text"), ""))
            if (t.startswith("padrao:") or t.startswith("[M_") or t.startswith("visual_rgb")
                    or t == "dado_visual" or n.get("_tipo_cognitivo") == "interno") and not n.get("_dormindo"):
                n["_dormindo"] = True; q += 1
        return q

    def _conceitos(self, inp):
        ni = re.sub(r"[?.,!]", "", _norm(inp))
        ws = ni.split()
        out, vis = [], set()
        for n in self.nodes:
            if n.get("_dormindo") or not n.get("text"):
                continue
            t = _norm(n["text"])
            if len(t) < 3 or t in vis or t in _STOP:
                continue
            casa = (t in ni) if " " in t else (t in ws)
            if casa:
                out.append(n); vis.add(t)
        return out

    def _viz(self, _id):
        return [e for e in self.saidasPorNo.get(_id, [])
                if not e.get("_dormindo") and e["tipo"] in _RELOK
                and not orr(self.mapaNodes.get(e["to"], {}).get("_dormindo"), False)]

    def _equivale(self, idA, idB):
        _SIM = {"similar_a", "sinonimo_de", "equivalente_de", "coativa_com"}
        if idA == idB:
            return True
        if any(e["tipo"] in _SIM and e["to"] == idB and not e.get("_dormindo")
               for e in self.saidasPorNo.get(idA, [])):
            return True
        if any(e["tipo"] in _SIM and e["to"] == idA and not e.get("_dormindo")
               for e in self.saidasPorNo.get(idB, [])):
            return True
        va = set(e["to"] for e in self._viz(idA))
        return any(e["tipo"] in _RELOK and not e.get("_dormindo") and e["to"] in va
                   for e in self.saidasPorNo.get(idB, []))

    # ===================== MOTOR DE TEMPLATES (genérico; a FRASE é DADO no cérebro) =====================
    # O motor NÃO sabe frase nenhuma. Ele só lê nós-template do cérebro:
    #   _template_gatilho : padrão de entrada com {slots}   ex: "o que {a} e {b} tem em comum"
    #   _template_saida   : frase de saída com {slots}      ex: "... é que os dois são {rel:a,b}"
    #   _template_saida_vazio (opcional): frase quando um slot computado não resolve
    # Slots:
    #   {a}      -> o CONCEITO (nó) que casou naquela posição; imprime o text do nó
    #   {rel:a,b}-> vizinho comum de a e b no grafo (cálculo genérico de convergência)
    # Assim, adicionar/editar frases = mexer em DADOS (nós), nunca no motor.
    def _indice_templates(self):
        # cache invalidado se o nº de nós mudar (sinaptogênese cria nós)
        if getattr(self, "_tmpl_cache", None) is not None and self._tmpl_cache_n == len(self.nodes):
            return self._tmpl_cache
        tmpls = [n for n in self.nodes if n.get("_template_gatilho") and not n.get("_dormindo")]
        self._tmpl_cache = tmpls
        self._tmpl_cache_n = len(self.nodes)
        return tmpls

    @staticmethod
    def _compilar_gatilho(gatilho):
        toks = _norm(gatilho).split()
        partes = []
        for t in toks:
            m = re.fullmatch(r"\{(\w+)\}", t)
            if m:
                # tolera artigo antes do slot; captura 1 palavra
                partes.append(r"(?:o|a|os|as|um|uma)?\s*(?P<%s>[^\s]+)" % m.group(1))
            else:
                partes.append(re.escape(t))
        return re.compile(r"^\s*" + r"\s+".join(partes))

    def _buscar_conceito(self, palavra):
        pn = _norm(palavra)
        for n in self.nodes:
            if n.get("_dormindo") or not n.get("text"):
                continue
            if _norm(n["text"]) == pn:
                return n
        return None

    def _vizinho_comum(self, A, B):
        if not A or not B:
            return None
        vb = set(e["to"] for e in self._viz(B["id"]))
        for e in self._viz(A["id"]):
            if e["to"] in vb or any(self._equivale(e["to"], u) for u in vb):
                return self.mapaNodes.get(e["to"])
        return None

    def aplicar_templates_do_cerebro(self, inp):
        if not inp:
            return None
        ni = _norm(inp)
        for tmpl in self._indice_templates():
            try:
                rgx = self._compilar_gatilho(tmpl["_template_gatilho"])
            except re.error:
                continue
            m = rgx.match(ni)
            if not m:
                continue
            # cada slot capturado vira o CONCEITO (nó) correspondente
            binds_txt, binds_no = {}, {}
            for nome, palavra in m.groupdict().items():
                no = self._buscar_conceito(palavra)
                binds_no[nome] = no
                binds_txt[nome] = no["text"] if no else palavra
            faltou = [False]

            def resolver(match):
                chave = match.group(1)
                if chave.startswith("rel:") or chave.startswith("rel_plural:"):
                    plural = chave.startswith("rel_plural:")
                    corpo = chave.split(":", 1)[1]
                    args = [a.strip() for a in corpo.split(",")]
                    if len(args) == 2:
                        viz = self._vizinho_comum(binds_no.get(args[0]), binds_no.get(args[1]))
                        if viz and viz.get("text"):
                            t = str(viz["text"])
                            return self._pluralizar(_norm(t)) if plural else t
                    faltou[0] = True
                    return ""
                if chave.startswith("viz1:"):
                    no = binds_no.get(chave.split(":", 1)[1])
                    if no:
                        viz = sorted(self._viz(no["id"]), key=lambda e: e["peso"], reverse=True)
                        if viz:
                            alvo = self.mapaNodes.get(viz[0]["to"])
                            if alvo and alvo.get("text"):
                                return str(alvo["text"])
                    faltou[0] = True
                    return ""
                return binds_txt.get(chave, match.group(0))

            saida = re.sub(r"\{([^}]+)\}", resolver, tmpl["_template_saida"])
            if faltou[0]:
                vazio = tmpl.get("_template_saida_vazio")
                if vazio:
                    faltou[0] = False
                    saida = re.sub(r"\{([^}]+)\}",
                                   lambda mm: binds_txt.get(mm.group(1), mm.group(0)), vazio)
                else:
                    continue  # esse template não resolve; tenta o próximo
            return saida.strip()
        return None

    def responder_por_convergencia(self, inp):
        if not inp or len(_norm(inp)) < 2:
            return None
        cs = [c for c in self._conceitos(inp) if not c.get("_intent_quant")]
        if len(cs) < 2:
            if len(cs) == 1:
                viz = sorted(self._viz(cs[0]["id"]), key=lambda e: e["peso"], reverse=True)
                if viz:
                    return cs[0]["text"] + " → " + self.mapaNodes[viz[0]["to"]]["text"]
            return None
        vizs = [[e["to"] for e in self._viz(c["id"])] for c in cs]
        comuns = []
        for t in vizs[0]:
            if all(k == 0 or any(self._equivale(t, u) for u in vizs[k]) for k in range(len(cs))):
                comuns.append(t)
        if comuns:
            txt = self.mapaNodes[comuns[0]]["text"]
            ehSub = not re.search(r"(ar|er|ir)$", _norm(txt).split()[-1])
            lig = ("os " + ("três" if len(cs) == 3 else str(len(cs)))) if len(cs) > 2 else "os dois"
            return ("o que " + " e ".join(c["text"] for c in cs) + " têm em comum é que "
                    + lig + " " + ("são " + txt if ehSub else txt))
        return ("o que " + " e ".join(c["text"] for c in cs)
                + " têm em comum? na verdade não há nada em comum claro entre eles")

    def operar_quantitativo(self, inp):
        if not inp:
            return None
        cs = self._conceitos(inp)
        intent = next((c for c in cs if c.get("_intent_quant")), None)
        if not intent:
            return None
        op = intent["_intent_quant"]; campo = intent.get("_campo_quant"); uni = orr(intent.get("_unidade"), "")
        ents = [c for c in cs if c is not intent and c.get(campo) is not None]
        if op == "diferenca":
            if len(ents) < 2:
                return None
            v = abs(ents[0][campo] - ents[1][campo])
            return f"a distância entre {ents[0]['text']} e {ents[1]['text']} é {round(v, 2)} {uni}"
        if op == "soma":
            if len(ents) < 2:
                return None
            v = ents[0][campo] + ents[1][campo]
            return f"a soma de {ents[0]['text']} e {ents[1]['text']} é {round(v, 2)} {uni}"
        if op in ("proximo", "distante"):
            if len(ents) < 1:
                return None
            ref = ents[0]
            cand = [n for n in self.nodes if not n.get("_dormindo") and n.get(campo) is not None and n is not ref]
            best = None
            for c in cand:
                d = abs(c[campo] - ref[campo])
                if best is None or (d < best[1] if op == "proximo" else d > best[1]):
                    best = (c, d)
            if best:
                rot = "mais próximo" if op == "proximo" else "mais distante"
                return f"o {rot} de {ref['text']} é {best[0]['text']} (a {round(best[1], 2)} {uni})"
        return None

    def mais_parecido_com(self, inp):
        if not re.search(r"parecid|semelhan|similar|combina", _norm(inp)):
            return None
        cs = self._conceitos(inp)
        tipoNode, candidatos = None, []
        for c in cs:
            filhos = [self.mapaNodes.get(e["from"]) for e in self.edges
                      if e["to"] == c["id"] and e["tipo"] == "e_um" and not e.get("_dormindo")]
            filhos = [f for f in filhos if f]
            if len(filhos) >= 2:
                tipoNode, candidatos = c, filhos; break
        X, maxA = None, 0
        for c in cs:
            if c is tipoNode:
                continue
            na = len(self._viz(c["id"]))
            if na > maxA:
                maxA, X = na, c
        if not X:
            return None
        if not candidatos:
            candidatos = [nn2 for nn2 in self.nodes
                          if not nn2.get("_dormindo") and nn2 is not X and len(self._viz(nn2["id"])) >= 2][:300]
        attrsX = [e["to"] for e in self._viz(X["id"])]
        best = None
        for cand in candidatos:
            if cand is X:
                continue
            attrsC = [e["to"] for e in self._viz(cand["id"])]
            score = sum(1 for a in attrsX if any(self._equivale(a, b) for b in attrsC))
            if best is None or score > best[1]:
                best = (cand, score)
        return (X["text"] + " é mais parecido com " + best[0]["text"]) if (best and best[1] > 0) else None

    def similaridade_semantica(self, disparados):
        # chamado com IDs (strings) igual ao JS -> no-op fiel (sem vizinhança util)
        return 0

    # --- MORFOLOGIA como DADO no cérebro (nó [CONFIG_MORFOLOGIA]) ---
    # As regras de plural/conjugação NÃO moram mais no motor. Ele lê do cérebro:
    #   _plural_excecoes / _plural_regras   (lista [padrao, substituicao] em ordem)
    #   _conj3pl_excecoes / _conj3pl_regras
    # Sem esse nó, o motor NÃO inventa morfologia (devolve a palavra como veio).
    def _regras_morfologia(self):
        if getattr(self, "_morf_cache", "_x") != "_x":
            return self._morf_cache
        cfg = self.mapaNodes.get("[CONFIG_MORFOLOGIA]")
        self._morf_cache = cfg
        return cfg

    def _aplicar_regras(self, palavra, excecoes, regras):
        if palavra in (excecoes or {}):
            return excecoes[palavra]
        for par in (regras or []):
            pat, repl = par[0], par[1]
            if re.search(pat, palavra):
                return re.sub(pat, repl, palavra)
        return palavra

    def _pluralizar(self, w):
        cfg = self._regras_morfologia()
        if not cfg:
            return w  # sem regras no cérebro -> motor não inventa
        return self._aplicar_regras(w, cfg.get("_plural_excecoes"), cfg.get("_plural_regras"))

    def _conjugar3pl(self, v):
        cfg = self._regras_morfologia()
        if not cfg:
            return v
        return self._aplicar_regras(v, cfg.get("_conj3pl_excecoes"), cfg.get("_conj3pl_regras"))

    def montar_resposta_gramatical(self, disparados):
        inp = orr(self._ultimoInput, "")
        # \p{L} -> letras unicode via [^\W\d_]
        re_pat = re.compile(
            r"o que (?:o |a |os |as )?([^\W\d_]+) e (?:o |a |os |as )?([^\W\d_]+) t[êe]m em comum",
            re.IGNORECASE | re.UNICODE)
        ms = list(re_pat.finditer(inp))
        if not ms:
            return None
        idx = {}
        for n in self.nodes:
            if n.get("text"):
                t = _norm(n["text"])
                if t not in idx:
                    idx[t] = n

        def artigo(n):
            return "a " if (n and n.get("_genero") == "F") else "o "

        RELOK2 = {"e_um", "faz", "leva_a", "abstrai", "definido_por", "e", "ensina", "relacao", "tem"}

        def conv(a, b):
            if not a or not b:
                return None
            bOK = {}
            for e in self.saidasPorNo.get(b["id"], []):
                if e.get("_dormindo") or e["tipo"] not in RELOK2:
                    continue
                bOK[e["to"]] = bOK.get(e["to"], 0) + orr(e.get("peso"), 0)
            best, bs = None, -1
            for e in self.saidasPorNo.get(a["id"], []):
                if e.get("_dormindo") or e["tipo"] not in RELOK2 or e["to"] == "SELF_CORE":
                    continue
                if e["to"] in bOK:
                    nnode = self.mapaNodes.get(e["to"])
                    if not nnode:
                        continue
                    sc = orr(nnode.get("acumulador"), 0) + orr(e.get("peso"), 0) + bOK[e["to"]]
                    if sc > bs:
                        bs, best = sc, nnode
            return best

        def rotulo(i):
            if len(ms) == 1:
                return ""
            if i == len(ms) - 1:
                return "por fim"
            return ["em primeiro lugar", "em segundo lugar", "em terceiro lugar"][i] if i < 3 else "além disso"

        partes = []
        for i, m in enumerate(ms):
            A = idx.get(_norm(m.group(1)))
            B = idx.get(_norm(m.group(2)))
            aA, aB = artigo(A), artigo(B)
            meio = conv(A, B)
            if not meio:
                nucleo = (f"o que {aA}{m.group(1)} e {aB}{m.group(2)} têm em comum? "
                          f"na verdade não há nada em comum entre os dois")
            else:
                txt = _norm(meio["text"])
                pos = orr(meio.get("_pos"), ("acao" if re.search(r"(ar|er|ir)$", txt) else "subst"))
                pred = ("são " + self._pluralizar(txt)) if pos == "subst" else self._conjugar3pl(txt)
                nucleo = f"o que {aA}{m.group(1)} e {aB}{m.group(2)} têm em comum é que os dois {pred}"
            r = rotulo(i)
            frase = (r + ", " + nucleo) if r else nucleo
            partes.append(frase[0].upper() + frase[1:] if frase else frase)
        return ". ".join(partes) + "."

    def refletir_causal(self):
        seeds = self._seedsTurno or []
        gin = {}
        for e in self.edges:
            gin[e["to"]] = gin.get(e["to"], 0) + 1
        causal = {}
        for s in seeds:
            n = self.mapaNodes.get(s)
            causal[s] = max(20, orr(n.get("acumulador"), 0) if n else 100)
        frente = dict(causal)
        for _hop in range(2):
            prox = {}
            for _id, en in frente.items():
                for e in self.saidasPorNo.get(_id, []):
                    if e.get("_dormindo"):
                        continue
                    ganho = (en * (e["peso"] / 200)) / math.sqrt(1 + gin.get(e["to"], 0))
                    if ganho > 0.5:
                        prox[e["to"]] = prox.get(e["to"], 0) + ganho
            for _id, en in prox.items():
                causal[_id] = causal.get(_id, 0) + en
            frente = prox
        return causal

    _CAMADAS_MUDAS = {"planejamento", "curiosidade", "inferencia", "midia", "exec",
                      "nucleos_acao", "subrede", "subrede_sat", "tec_padrao", "amigdala",
                      "hipocampo", "talamo", "gaba", "config", "operacao_logica", "controle",
                      "meta", "debug", "motora", "percepcao_movimento", "estrategia",
                      "nucleo_logico", "sensor", "motor", "controlador"}

    def ler_fala_da_boca(self, disparados):
        hubs = self.dados.get("_area_fala_hubs")
        if not hubs:
            return None
        emissor = self.mapaNodes.get(hubs["emissor"])
        if not emissor:
            return None
        setDisparados = set(disparados)
        bocaAtiva = (hubs["emissor"] in setDisparados or
                     orr(emissor.get("acumulador"), 0) >= orr(emissor.get("threshold"), 1))
        try:
            self.similaridade_semantica(disparados)
        except Exception:
            pass
        respGram = None
        try:
            respGram = (self.aplicar_templates_do_cerebro(self._ultimoInput)  # DADO no cérebro (prioridade)
                        or self.operar_quantitativo(self._ultimoInput)
                        or self.mais_parecido_com(self._ultimoInput)
                        or self.responder_por_convergencia(self._ultimoInput)  # herdado (hardcoded) — dívida
                        or self.montar_resposta_gramatical(disparados))         # herdado (hardcoded) — dívida
        except Exception:
            try:
                respGram = self.montar_resposta_gramatical(disparados)
            except Exception:
                respGram = None
        if respGram:
            return {"bocaAtiva": bocaAtiva, "energiaEmissor": round(orr(emissor.get("acumulador"), 0), 2),
                    "conceitosAtivos": [], "fala": respGram, "viaEsteira": True}

        def ehInterno(n):
            if n.get("_tipo_cognitivo"):
                return n["_tipo_cognitivo"] != "resposta"
            if n.get("camada") in self._CAMADAS_MUDAS:
                return True
            return len(str(n["text"]).split()) > 3

        entradaRecente = self._entradaRecente or set()
        candidatos = []
        for _id in disparados:
            n = self.mapaNodes.get(_id)
            if (n and n.get("text") and str(n["text"]).strip() and not str(n["text"]).startswith("[")
                    and n.get("camada") not in ("amigdala", "hipocampo", "config", "operacao_logica")
                    and not ehInterno(n)
                    and str(n["text"]).lower() not in entradaRecente):
                candidatos.append(n)

        _causal = None
        try:
            _causal = self.refletir_causal()
        except Exception:
            _causal = None
        temCausal = _causal and any(orr(_causal.get(n["id"]), 0) > 2 for n in candidatos)
        if temCausal:
            candidatos.sort(key=lambda n: (orr(_causal.get(n["id"]), 0), orr(n.get("acumulador"), 0)), reverse=True)
        else:
            candidatos.sort(key=lambda n: orr(n.get("acumulador"), 0), reverse=True)

        conceitosAtivos = [re.sub(r"^padrao:\s*", "", str(n["text"])).strip() for n in candidatos[:4]]
        fala = " ".join(conceitosAtivos) if conceitosAtivos else ""
        return {"bocaAtiva": bocaAtiva, "energiaEmissor": round(orr(emissor.get("acumulador"), 0), 2),
                "conceitosAtivos": conceitosAtivos,
                "fala": fala or "(sem palavras suficientes ainda - preciso aprender mais)"}

    # ===================== EXECUTOR: um turno inteiro =====================
    _RE_CORRECAO = re.compile(r"\b(errado|nao e assim|corrige|corrija|na verdade|deveria|esta errado|ajust)\b",
                              re.IGNORECASE)

    def turno(self, texto, retornar_aprendizado=False):
        """Roda o turno completo na MESMA ordem do /enviar do motor JS. Devolve a fala.

        Se o texto for uma CORREÇÃO (ex.: 'não, na verdade é...'), o cérebro aprende:
        pune o caminho do turno anterior e reforça o atual — tudo em nós/arestas.
        """
        self.turno_n += 1
        ehCorrecao = bool(self._RE_CORRECAO.search(texto))
        disparados = self.v112_rotear(texto)
        if disparados:
            self.reforcar_e_decair(disparados)
        self.convergencia_hierarquica(disparados)
        self.setor_executivo(disparados)
        self.modular_processo(disparados)
        self.arena_competicao(disparados)
        self.respiracao_homeostatica(disparados)
        self.manutencao_saturacao(disparados)
        rel_erro = None
        if ehCorrecao and self._ultimosDisparados:
            rel_erro = self.aprender_por_erro(self._ultimosDisparados, disparados)
        self._ultimosDisparados = disparados
        fala = self.ler_fala_da_boca(disparados)
        resp = fala["fala"] if fala else None
        if retornar_aprendizado:
            return {"fala": resp, "aprendeu": rel_erro}
        return resp

    def salvar(self, caminho, indentado=False):
        """Grava o cérebro (com o que aprendeu: valências, pesos, sinapses novas) em JSON.
        O aprendizado vive nos nós/arestas, então salvar o grafo persiste o aprendizado."""
        with open(caminho, "w", encoding="utf-8") as f:
            if indentado:
                json.dump(self.dados, f, ensure_ascii=False, indent=1)
            else:
                json.dump(self.dados, f, ensure_ascii=False, separators=(",", ":"))
        return caminho


if __name__ == "__main__":
    import sys
    txt = sys.argv[1] if len(sys.argv) > 1 else "tudo bem ?"
    caminho = sys.argv[2] if len(sys.argv) > 2 else "../cerebro_lab.json"
    c = Cerebro(caminho)
    print("🗣️ ", repr(c.turno(txt)))
