# -*- coding: utf-8 -*-
"""bim_gep.py — o grafo de aprendizado do BIM (contrato GEP V1).

Escrito por Claude (15/11/2026; V3.2 em 16/11/2026 com as correções da bancada de atacantes), a pedido do Douglas
(G18 e G24 da lista dos vídeos): o BIM tem por baixo um grafo no formato do cérebro do Nerael, gravado em
E:\\NERAEL_GEP\\bim.gep.sqlite, para depois encaixar no cérebro como uma peça, já com a experiência.

O que entra no grafo (e de onde vem):
- cada pedido do doug vira um EPISÓDIO, criado no INÍCIO do pedido (turno_inicio): palavras do pedido, intenção,
  ferramentas, especialista e modelo; os nós usados juntos ganham coativação (frequência de uso). origem = uso_programa.
- a resposta do modelo de linguagem NÃO vira conhecimento: vai para um ARQUIVO-ALVO (turno_resposta) em
  E:\\NERAEL_GEP\\bim_respostas\\, com nó tipo 'arquivo' e origem 'modelo_externo_alvo' (regra absoluta do Douglas).
- avaliação SEMPRE de um episódio dito pelo cliente (nunca "o último do servidor"): "tá errado", "não era isso", 👎
  -> nota baixa; "perfeito", "isso mesmo", 👍 -> nota alta. Nota 0,5 não faz nada. Avaliar de novo o mesmo episódio
  só troca a nota (se mudar de lado, desfaz o efeito anterior). Nada é apagado.
- a semente (ferramentas e estrutura) é claude_infraestrutura; os pedidos do doug são douglas_feedback.

Uso pela ponte (BIM_bridge.py): turno_inicio(), turno_resposta(), turno() (os dois juntos), feedback(),
feedback_por_texto(), classificar(), sugerir(), grafo(), stats().
Só usa a biblioteca padrão + o gep.py da Forja (biblioteca única).
"""
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import threading
import time
import unicodedata
import uuid

CONTRATO_DIR = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\CONTRATO_GRAFO_PROGRAMAS'
if CONTRATO_DIR not in sys.path:
    sys.path.insert(0, CONTRATO_DIR)
from gep import GEP  # noqa: E402  (biblioteca única do contrato; nunca formato próprio)

CAMINHO_PADRAO = os.environ.get('BIM_GEP', r'E:\NERAEL_GEP\bim.gep.sqlite')
PASTA_RESPOSTAS = os.environ.get('BIM_GEP_RESPOSTAS', r'E:\NERAEL_GEP\bim_respostas')
VERSAO_BIM = 'BIM V3.2 (16/11/2026)'
ROTULO_MAX = 120

_TRAVA = threading.RLock()          # a ponte é multi-thread; o grafo grava um de cada vez
_gep = None
_caminho_aberto = None

STOP = set('''a o e é de da do das dos em no na nos nas um uma uns umas que se por para pra pro com sem ao aos à às
como mais mas ou eu tu ele ela nós vós eles elas me te lhe isso isto aquilo esse essa este esta aquele aquela
meu minha teu tua seu sua já não nao sim tá ta ai aí lá cá ser ter vai vou foi faz fazer quero queria pode poder
então entao tipo coisa coisas bem muito pouco também tambem só so ainda agora aqui ali onde quando qual quais quem
porque você voce vocês voces sobre está esta estão estao estou era são sao tem têm nesse nessa neste nesta desse
dessa deste desta pelo pela pelos pelas num numa até ate depois antes the and of to in is it you'''.split())

FERRAMENTAS = {
    'conversa': 'conversar (modelo local pelo Ollama)',
    'arquivo_local': 'ler arquivo ou pasta do PC pela ponte',
    'memoria': 'memória viva (busca do que já aprendeu)',
    'visao': 'ver imagem ou tela (modelo de visão local)',
    'agente_exec': 'modo agente: escrever, rodar, corrigir e testar no workspace',
    'especialista': 'especialista do orquestrador (Python, JS, Excel, Word, Blender...)',
    'raciocinio': 'raciocínio prévio passo a passo (tarefa difícil)',
    'voz_saida': 'falar a resposta em voz alta',
    'voz_entrada': 'ouvir pelo microfone',
    'imagens_tema': 'escolher imagens do assunto para a tela',
}
PEDIDOS_DOUG = {   # palavras do doug (lista dos vídeos, G18, 15/11 e 16/11) — origem douglas_feedback
    'fala_comigo': 'BIM fala comigo por voz, como o Jarvis dos vídeos',
    'faz_atividades': 'BIM faz as atividades (mexe no computador, fotos, vídeos)',
    'se_corrige': 'BIM se corrige e aprende com o uso e com as correções',
    'multimodal': 'cruza áudio, vídeo, imagem e texto ao mesmo tempo (vídeo 488)',
    'mexer_no_nerael': 'doug usa o BIM para mexer no próprio Nerael, dependendo menos do Claude',
    'maior_contexto': 'usar o maior contexto disponível e melhorá-lo',
}
REFERENCIAS = {'video_488': 'vídeo 488: Jarvis multimodal com mesa projetada e cone de grafos (foco principal)',
               'video_335': 'vídeo 335: HUD do J.A.R.V.I.S (primeira ideia do BIM; dados de baixo eram falsos)',
               'video_326': 'vídeo 326: OpenClaw, agentes pessoais proativos',
               'video_467': 'vídeo 467: segundos cérebros (memória pessoal)',
               'video_468': 'vídeo 468: painel HUD com grafo animado de skills'}


def _limpo(s, n=None):
    """Texto seguro: NFC, sem surrogates soltos, cortado."""
    s = unicodedata.normalize('NFC', str(s if s is not None else ''))
    s = s.encode('utf-8', 'replace').decode('utf-8')
    return s[:n] if n else s


def _norm(s):
    s = unicodedata.normalize('NFKD', _limpo(s)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')


# ------------------------------------------------------------------ avaliação pela conversa
NEG = {'nao', 'nem', 'num', 'nunca', 'nada', 'jamais'}
ENCHE = {'olha', 'hmm', 'hum', 'cara', 'doug', 'bim', 'ai', 'ah', 'eh', 'ta', 'esta', 'ficou', 'isso', 'nossa', 'putz', 'pô',
         'po', 'mano', 'ei', 'oi', 'entao', 'muito', 'bem', 'tudo', 'ja', 'agora', 'mas', 'e'}
ERRADO_PISTAS = [('errado',), ('errada',), ('errou',), ('horrivel',), ('pessimo',), ('pessima',), ('ruim',),
                 ('nada', 'a', 'ver'), ('nao', 'funcionou'), ('num', 'funcionou'), ('nao', 'era', 'isso'), ('nao', 'e', 'isso'),
                 ('nao', 'e', 'bem', 'isso'), ('nao', 'era', 'o', 'que'), ('nao', 'e', 'o', 'que'), ('so', 'que', 'nao'),
                 ('isso', 'ai', 'nao')]
CERTO_PISTAS = [('perfeito',), ('perfeita',), ('certo',), ('certinho',), ('isso', 'mesmo'), ('exatamente',),
                ('acertou',), ('otimo',), ('otima',), ('excelente',), ('funcionou',), ('show',), ('isso', 'ai'),
                ('muito', 'bom'), ('ficou', 'bom'), ('era', 'isso'), ('valeu',), ('mandou', 'bem'), ('top',), ('deu', 'certo')]
INVERTE_SEM_NEG = {('nao', 'funcionou'), ('num', 'funcionou'), ('nao', 'era', 'isso'), ('nao', 'e', 'isso'),
                   ('nao', 'e', 'bem', 'isso'), ('nao', 'era', 'o', 'que'), ('nao', 'e', 'o', 'que'), ('so', 'que', 'nao'),
                   ('isso', 'ai', 'nao'), ('nada', 'a', 'ver')}


def _tokens(texto):
    t = unicodedata.normalize('NFKD', _limpo(texto)).encode('ascii', 'ignore').decode().lower()
    return re.findall(r"[a-z0-9]+|[?,.;!]", t)


def _acha(tok, pista):
    n = len(pista)
    return [i for i in range(len(tok) - n + 1) if tuple(tok[i:i + n]) == pista]


def _negado(tok, i):
    """Negação até 3 palavras antes, sem pontuação no meio ("não, tá errado" não é negação: é interjeição)."""
    for k in range(i - 1, max(-1, i - 4), -1):
        if tok[k] in ',.;!?':
            return False
        if tok[k] in NEG:
            return True
    return False


def classificar(texto):
    """'errado', 'certo' ou 'nenhum'.
    - correção vale em mensagem de até 10 palavras (em qualquer lugar dela);
    - elogio só vale no começo da mensagem (depois de palavras de enchimento) ou em mensagem de até 3 palavras;
    - negação logo antes inverte o elogio ("não ficou bom" = errado) e anula a correção ("não está errado" = nada);
    - pergunta ("tá certo?", "perfeito?", "acertou?!") não é elogio; "só que não" e "? não" no fim = errado;
    - "quem errou fui eu" não é correção."""
    bruto = _limpo(texto).strip()
    tok = _tokens(bruto)
    palavras = [x for x in tok if x not in ',.;!?']
    if not palavras:
        return 'nenhum'
    if palavras == ['nao']:
        return 'errado'
    if _acha(palavras, ('so', 'que', 'nao')):
        return 'errado'
    if '?' in tok:
        resto = [x for x in tok[tok.index('?') + 1:] if x not in ',.;!?']
        if resto[:1] == ['nao']:
            return 'errado'
    pergunta = '?' in tok                           # elogio com pergunta ("perfeito?", "acertou?!") não reforça nada
    erro = elogio = False
    if len(palavras) <= 10:
        for p in ERRADO_PISTAS:
            for i in _acha(tok, p):
                if p == ('errou',) and i > 0 and tok[i - 1] in ('quem', 'eu'):
                    continue
                if p not in INVERTE_SEM_NEG and _negado(tok, i):
                    continue                              # "não está errado": não é correção
                erro = True
    inicio = 0
    while inicio < len(tok) and (tok[inicio] in ENCHE or tok[inicio] in ',.;!'):
        inicio += 1
    for p in CERTO_PISTAS:
        for i in _acha(tok, p):
            if p[-1] == 'bom' and i + len(p) < len(tok) and tok[i + len(p)] in ('dia', 'tarde', 'noite'):
                continue                                  # "muito bom dia" é cumprimento
            no_comeco = i <= inicio or len(palavras) <= 3
            if _negado(tok, i):
                if len(palavras) <= 10:
                    erro = True                           # "não ficou bom", "nada perfeito"
                continue
            if no_comeco:
                elogio = True
    if erro:
        return 'errado'
    if elogio and not pergunta:
        return 'certo'
    return 'nenhum'


# ------------------------------------------------------------------ palavras do pedido
def palavras(texto, maximo=10):
    """Palavras-chave do pedido (sem acento, sem palavras vazias), na ordem em que aparecem, sem repetir id."""
    vistos, out = set(), []
    for w in re.findall(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9\-\.]{2,}", _limpo(texto)):
        wl = w.lower().strip('.-')[:60]
        n = _norm(wl)[:118]
        if not n or len(n) < 3 or n.isdigit() or wl in STOP or n in STOP:
            continue
        if n not in vistos:
            vistos.add(n)
            out.append((n, wl))
        if len(out) >= maximo:
            break
    return out


# ------------------------------------------------------------------ abrir
def abrir(caminho=None):
    """Abre (uma vez) o grafo do BIM e semeia a estrutura base se ainda não existe."""
    global _gep, _caminho_aberto
    cam = caminho or CAMINHO_PADRAO
    if _gep is not None and _caminho_aberto != cam:
        fechar()
    if _gep is None:
        g = GEP('bim', cam, versao_programa=VERSAO_BIM, autor='bim')
        # a ponte atende cada pedido num fio diferente: reabre a conexão permitindo outros fios (todo acesso passa
        # pela _TRAVA) e com espera de até 10 s se outro programa estiver gravando. O gep.py (biblioteca única) não muda.
        g.con.close()
        g.con = sqlite3.connect(cam, check_same_thread=False, timeout=10)
        g.con.execute('PRAGMA journal_mode=WAL')
        _semear(g)
        _gep, _caminho_aberto = g, cam
    return _gep


def _semear(g):
    if g.con.execute("SELECT 1 FROM gep_nos WHERE id='bim:sistema_bim'").fetchone():
        return
    autor = g.autor
    g.autor = 'claude'
    try:
        with g.lote():
            bim = g.no('sistema_bim', 'BIM: o Jarvis do Douglas, sistema multimodal local', tipo='entidade', camada='sistema',
                       origem='claude_infraestrutura')
            for k, t in FERRAMENTAS.items():
                f = g.no('ferramenta_' + k, t, tipo='acao', camada='ferramentas', origem='claude_infraestrutura')
                g.aresta(f, bim, 'parte_de', 1.0, origem='claude_infraestrutura')
            for k, t in PEDIDOS_DOUG.items():
                p = g.no('pedido_' + k, t, tipo='regra', camada='pedidos_doug', origem='douglas_feedback')
                g.aresta(p, bim, 'parte_de', 1.0, origem='douglas_feedback')
            for k, t in REFERENCIAS.items():
                r = g.no(k, t, tipo='entidade', camada='referencias', origem='claude_infraestrutura')
                g.aresta(r, bim, 'exemplo_de', 1.0, origem='claude_infraestrutura')
    finally:
        g.autor = autor


def _com_retentativa(fn):
    """Grafo travado por outro programa ou disco que sumiu: tenta de novo 3 vezes e, se não der, devolve erro."""
    global _gep
    ultimo = None
    for espera in (0.2, 0.5, 1.0, None):
        try:
            return fn()
        except sqlite3.OperationalError as e:
            ultimo = e
            if 'locked' not in str(e).lower() or espera is None:
                break
            time.sleep(espera)
        except sqlite3.DatabaseError as e:
            ultimo = e
            break
        except OSError as e:
            ultimo = e
            break
    try:
        if _gep is not None:
            _gep.con.rollback()
    except Exception:
        pass
    if isinstance(ultimo, sqlite3.DatabaseError) and 'locked' not in str(ultimo).lower():
        try:
            _gep.con.close()
        except Exception:
            pass
        _gep = None            # na próxima vez reabre (ex.: o E: voltou)
    return {'ok': False, 'erro': 'grafo indisponível: ' + str(ultimo)[:200]}


# ------------------------------------------------------------------ episódios
def _ferramentas_ok(ferramentas):
    if not isinstance(ferramentas, (list, tuple)):
        return []
    out = []
    for f in ferramentas:
        k = _norm(f)
        if k in FERRAMENTAS and k not in out:
            out.append(k)
    return out[:12]


def turno_inicio(texto, rota='conversa', modelo='', especialista='', ferramentas=(), projeto='', caminho=None):
    """Cria o episódio NO INÍCIO do pedido. Devolve {'ok', 'ep', 'nos'}. A resposta entra depois (turno_resposta)."""
    texto = _limpo(texto).strip()
    if not texto:
        return {'ok': False, 'erro': 'texto vazio'}
    rota = _norm(rota)[:40] or 'conversa'

    def fazer():
        with _TRAVA:
            g = abrir(caminho)
            with g.lote():
                nos = []
                avaliacao = classificar(texto) != 'nenhum' and len(texto.split()) <= 8
                if not avaliacao:                      # "tá errado"/"perfeito" não viram palavras do assunto
                    for n, w in palavras(texto):
                        nid = g.no('p_' + n, w, tipo='palavra', camada='pedidos')
                        if nid not in nos:
                            nos.append(nid)
                intn = g.no('intencao_' + (rota if not avaliacao else 'avaliacao'),
                            'intenção: ' + (rota if not avaliacao else 'avaliação do doug'), tipo='conceito', camada='intencoes')
                nos.append(intn)
                for f in _ferramentas_ok(ferramentas):
                    fid = g.no('ferramenta_' + f, FERRAMENTAS[f], tipo='acao', camada='ferramentas')
                    if fid not in nos:
                        nos.append(fid)
                    g.aresta(intn, fid, 'usa', 0.5)
                for chave, valor, camada, rot in (('especialista_', especialista, 'especialistas', 'especialista: '),
                                                  ('modelo_', modelo, 'modelos', 'modelo: '),
                                                  ('projeto_', projeto, 'projetos', 'projeto: ')):
                    v = _limpo(valor, ROTULO_MAX).strip()
                    if v and _norm(v):
                        nid = g.no(chave + _norm(v)[:100], rot + v, tipo='entidade', camada=camada)
                        if nid not in nos:
                            nos.append(nid)
                ep = g.episodio(entrada=texto, saida_arquivo=None, nos=nos)
            return {'ok': True, 'ep': ep, 'nos': nos}
    return _com_retentativa(fazer)


def _salvar_resposta(resposta, modelo=''):
    """Resposta do modelo = arquivo-alvo (nunca conhecimento). Nome único; nunca sobrescreve. Devolve o caminho ou None."""
    resposta = _limpo(resposta)
    if not resposta.strip():
        return None
    caminho = None
    criado = False
    try:
        pasta = os.path.join(PASTA_RESPOSTAS, time.strftime('%Y%m%d'))
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, time.strftime('%H%M%S_') + uuid.uuid4().hex[:12] + '.txt')
        with open(caminho, 'x', encoding='utf-8') as f:
            criado = True
            f.write(resposta)
        return caminho
    except OSError:
        if criado:
            try:
                os.unlink(caminho)
            except OSError:
                pass
        return None


def turno_resposta(ep, resposta, modelo='', caminho=None):
    """Guarda a resposta do modelo como arquivo-alvo e liga ao episódio (caminho + sha256 no episódio)."""
    if not ep:
        return {'ok': False, 'erro': 'falta o episódio'}
    if not _limpo(resposta).strip():
        return {'ok': False, 'erro': 'resposta vazia', 'ep': ep}
    arq = None

    def fazer():
        nonlocal arq
        with _TRAVA:
            g = abrir(caminho)
            if not g.con.execute('SELECT 1 FROM gep_episodios WHERE id=?', (ep,)).fetchone():
                return {'ok': False, 'erro': 'episódio não existe', 'ep': ep}
            # Só grava após confirmar o episódio; uma retentativa do banco reutiliza o mesmo arquivo.
            if arq is None:
                arq = _salvar_resposta(resposta, modelo)
            if not arq:
                return {'ok': False, 'ep': ep, 'erro': 'não foi possível gravar o arquivo de resposta'}
            with open(arq, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            with g.lote():
                g.no_arquivo(arq, _limpo('resposta de ' + (modelo or 'modelo local'), ROTULO_MAX), origem='modelo_externo_alvo')
                atualizados = g.con.execute('UPDATE gep_episodios SET saida_arquivo=?, saida_sha=? WHERE id=?', (arq, sha, ep))
                if atualizados.rowcount != 1:
                    raise sqlite3.DatabaseError('episódio não encontrado durante o registro')
            return {'ok': True, 'ep': ep, 'resposta_arquivo': arq}
    r = _com_retentativa(fazer)
    if not r.get('ok') and arq:
        # Não apagar um arquivo que pode ter sido associado antes de uma falha ambígua.
        # Não divulgar caminho local no erro exibido ao usuário.
        r['arquivo_preservado'] = True
    return r


def turno(texto, rota='conversa', modelo='', especialista='', ferramentas=(), projeto='', resposta='', caminho=None):
    """Os dois de uma vez (compatibilidade e testes)."""
    r = turno_inicio(texto, rota, modelo, especialista, ferramentas, projeto, caminho)
    if r.get('ok') and resposta:
        r2 = turno_resposta(r['ep'], resposta, modelo, caminho)
        r['resposta_arquivo'] = r2.get('resposta_arquivo')
        if not r2.get('ok'):
            r['resposta_registrada'] = False
            r['erro_resposta'] = r2.get('erro', 'registro não confirmado')
        else:
            r['resposta_registrada'] = True
    return r


# ------------------------------------------------------------------ avaliação
def _desfazer(g, nos, delta_ant):
    q = ','.join('?' * len(nos))
    col = 'sucessos' if delta_ant > 0 else 'falhas'
    g.con.execute(f'UPDATE gep_arestas SET {col}=MAX(0,{col}-1), energia=MAX(0,energia-?), peso=MAX(0.0, peso-?) '
                  f'WHERE de IN ({q}) AND para IN ({q})', (abs(delta_ant), delta_ant * 0.2) + tuple(nos) + tuple(nos))


def feedback(ep, nota, texto='', origem='douglas_feedback', caminho=None):
    """Avalia UM episódio dito pelo cliente. Nota de 0 a 1; 0,5 não faz nada; repetir só troca a nota."""
    if not ep:
        return {'ok': False, 'erro': 'falta o episódio'}
    try:
        nota = float(nota)
    except (TypeError, ValueError):
        return {'ok': False, 'erro': 'nota inválida'}
    if not math.isfinite(nota) or not 0.0 <= nota <= 1.0:
        return {'ok': False, 'erro': 'nota fora de 0 a 1'}
    if nota == 0.5:
        return {'ok': False, 'erro': 'nota 0,5 é neutra: nada a aprender'}

    def fazer():
        with _TRAVA:
            g = abrir(caminho)
            r = g.con.execute('SELECT nos, nota FROM gep_episodios WHERE id=?', (ep,)).fetchone()
            if not r:
                return {'ok': False, 'erro': 'episódio não existe: ' + str(ep)[:80]}
            nos, ant = json.loads(r[0]), r[1]
            with g.lote():
                if ant is not None:
                    if (ant > 0.5) == (nota > 0.5):        # mesmo lado: só troca a nota, não conta duas vezes
                        g.con.execute('UPDATE gep_episodios SET nota=?, feedback=? WHERE id=?', (nota, _limpo(texto, 600), ep))
                        return {'ok': True, 'ep': ep, 'nota': nota, 'repetida': True}
                    if nos:
                        _desfazer(g, nos, ant - 0.5)      # mudou de opinião: desfaz o efeito anterior
                g.feedback(ep, nota=nota, texto=_limpo(texto, 600), origem=origem)
            return {'ok': True, 'ep': ep, 'nota': nota}
    return _com_retentativa(fazer)


def feedback_por_texto(texto, ep=None, caminho=None):
    """Se a mensagem nova do doug é uma correção ou um elogio, avalia o episódio que o CLIENTE informou."""
    tipo = classificar(texto)
    if tipo == 'nenhum':
        return {'ok': True, 'tipo': 'nenhum'}
    if not ep:
        return {'ok': False, 'erro': 'sem episódio anterior para avaliar'}
    r = feedback(ep, 0.15 if tipo == 'errado' else 0.9, _limpo(texto, 600), caminho=caminho)
    if r.get('ok'):
        r['tipo'] = tipo
    return r


# ------------------------------------------------------------------ o que já aprendeu
def sugerir(texto, caminho=None):
    """Pelo que já aprendeu: dado o pedido, qual especialista/intenção deu certo com essas palavras.
    Conta por EPISÓDIO avaliado (não por palavra): +1 se nota > 0,5, −1 se < 0,5. Sugere com saldo ≥ 2."""
    ids = {'bim:p_' + n for n, _ in palavras(texto)}
    if not ids:
        return {'ok': True, 'especialista': None, 'intencao': None, 'saldo': 0}

    def fazer():
        with _TRAVA:
            g = abrir(caminho)
            linhas = g.con.execute('SELECT nos, nota FROM gep_episodios WHERE nota IS NOT NULL AND nota != 0.5 '
                                   'ORDER BY rowid DESC LIMIT 5000').fetchall()
        saldo = {'especialista': {}, 'intencao': {}}
        for nos_j, nota in linhas:
            nos = set(json.loads(nos_j))
            if not nos & ids:
                continue
            s = 1 if nota > 0.5 else -1
            for nid in nos:
                for tipo in saldo:
                    pre = 'bim:' + tipo + '_'
                    if nid.startswith(pre):
                        k = nid[len(pre):]
                        saldo[tipo][k] = saldo[tipo].get(k, 0) + s
        res = {'ok': True, 'saldo': 0}
        for tipo, d in saldo.items():
            melhor = max(d.items(), key=lambda kv: kv[1]) if d else (None, 0)
            res[tipo] = melhor[0] if melhor[1] >= 2 and melhor[0] != 'avaliacao' else None
            res['saldo'] = max(res['saldo'], melhor[1])
        return res
    return _com_retentativa(fazer)


def grafo(limite=220, incluir=(), caminho=None):
    """Nós mais fortes (mais usados e aprovados) + os nós pedidos em `incluir` (o pedido atual), para a tela."""
    try:
        limite = max(10, min(int(limite), 500))
    except (TypeError, ValueError):
        limite = 220

    def fazer():
        with _TRAVA:
            g = abrir(caminho)
            c = g.con
            fortes = [r[0] for r in c.execute(
                'SELECT id, SUM(f) s FROM (SELECT de id, usos + sucessos*2 + peso f FROM gep_arestas '
                'UNION ALL SELECT para id, usos + sucessos*2 + peso f FROM gep_arestas) GROUP BY id ORDER BY s DESC LIMIT ?',
                (limite,)).fetchall()]
            extra = [i for i in (incluir or [])[:40] if isinstance(i, str)]
            ids = list(dict.fromkeys(extra + fortes))[:limite + len(extra)]
            q = ','.join('?' * len(ids)) or "''"
            nos = c.execute(f'SELECT id, texto, tipo, camada FROM gep_nos WHERE id IN ({q})', tuple(ids)).fetchall()
            ares = c.execute(f'SELECT de, para, tipo, peso, usos, sucessos, falhas FROM gep_arestas '
                             f'WHERE de IN ({q}) AND para IN ({q}) ORDER BY (usos + sucessos*2 + peso) DESC LIMIT ?',
                             tuple(ids) * 2 + (limite * 3,)).fetchall()
            total = c.execute('SELECT COUNT(*) FROM gep_nos').fetchone()[0]
        return {'ok': True, 'total_nos': total,
                'nos': [{'id': n[0], 'texto': n[1], 'tipo': n[2], 'camada': n[3]} for n in nos],
                'arestas': [{'de': a[0], 'para': a[1], 'tipo': a[2], 'peso': round(a[3], 3), 'usos': a[4],
                             'sucessos': a[5], 'falhas': a[6]} for a in ares]}
    return _com_retentativa(fazer)


def stats(caminho=None):
    def fazer():
        with _TRAVA:
            g = abrir(caminho)
            c = g.con
            r = {k: c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]
                 for k, t in (('nos', 'gep_nos'), ('arestas', 'gep_arestas'), ('episodios', 'gep_episodios'))}
            r['avaliados'] = c.execute('SELECT COUNT(*) FROM gep_episodios WHERE nota IS NOT NULL').fetchone()[0]
            r['errados'] = c.execute('SELECT COUNT(*) FROM gep_episodios WHERE nota < 0.5').fetchone()[0]
        r.update({'ok': True, 'arquivo': _caminho_aberto, 'versao': VERSAO_BIM})
        return r
    return _com_retentativa(fazer)


def fechar():
    global _gep, _caminho_aberto
    with _TRAVA:
        if _gep is not None:
            try:
                _gep.fechar()
            except Exception:
                pass
            _gep, _caminho_aberto = None, None
