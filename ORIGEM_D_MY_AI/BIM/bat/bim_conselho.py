# -*- coding: utf-8 -*-
r"""bim_conselho.py — o CONSELHO DE AGENTES do BIM (Claude, 17/11/2026, pedido do doug: "multi agentes igual o outro
vídeo, vários agentes se argumentando, se corrigindo, se estimulando, em sequência de auto-estímulo, num circuito
circular infinito"; referências: vídeos 480 (vários agentes ligados a um núcleo) e 483 (equipe de agentes com um cético)).

Como funciona:
- 6 agentes em CÍRCULO, todos rodando no mesmo modelo local (um de cada vez: cabe na placa de vídeo):
  Socrático (conduz), Cético (procura a falha), Pesquisador (o que já sabemos / o que falta saber), Criativo (ideia
  nova e imagem), Executor (o que dá para fazer agora) e Juiz (corrige, resume e decide se vale falar com o doug).
- Cada agente lê o tema e as últimas falas do círculo e responde ao ANTERIOR (concorda, corrige ou contesta) em
  1 ou 2 frases. Depois do Juiz o círculo recomeça com o resumo dele: é o circuito de auto-estímulo, sem fim enquanto
  o BIM estiver aberto.
- Ritmo controlado (hardware): um passo a cada BIM_CONSELHO_PASSO_S segundos (padrão 6); pausa sozinho enquanto o doug
  está falando com o BIM (a conversa tem prioridade) e desacelera para 1 passo por minuto depois de 10 min sem conversa.
- Quando o Juiz decide que descobriram algo útil, vira um AVISO para o BIM falar por conta própria (proatividade).
- O que os agentes dizem é saída do modelo de linguagem: NÃO entra no grafo GEP (regra absoluta do doug: modelo externo
  só como arquivo-alvo). Fica gravado à parte, um arquivo por dia em E:\NERAEL_GEP\bim_conselho\AAAAMMDD.jsonl.
Rotas (pela ponte): GET /api/conselho/estado ; POST /api/conselho/ligar {ligado} ; POST /api/conselho/tema {tema}
"""
import json
import os
import re
import threading
import time
import urllib.request

import bim_maestro

PASSO_S = float(os.environ.get('BIM_CONSELHO_PASSO_S', '6'))
AGENTES = [
    {'id': 'socratico', 'nome': 'Socrático', 'cor': '#9fd8ea',
     'papel': 'Você conduz o raciocínio: faça a pergunta que leva a ideia um passo adiante.'},
    {'id': 'cetico', 'nome': 'Cético', 'cor': '#eaa3b4',
     'papel': 'Você procura a falha: aponte o erro, a suposição sem prova ou o risco na fala anterior.'},
    {'id': 'pesquisador', 'nome': 'Pesquisador', 'cor': '#ecd59a',
     'papel': 'Você separa o que já se sabe do que falta saber, com um fato concreto ou um dado que precisaria ser medido.'},
    {'id': 'criativo', 'nome': 'Criativo', 'cor': '#c7b0e8',
     'papel': 'Você propõe uma ideia nova ou uma comparação inesperada que ajude a enxergar o tema.'},
    {'id': 'executor', 'nome': 'Executor', 'cor': '#9fe0c2',
     'papel': 'Você transforma a discussão num próximo passo prático que o Douglas ou o BIM poderiam fazer agora.'},
    {'id': 'juiz', 'nome': 'Juiz', 'cor': '#e8e8f0',
     'papel': 'Você corrige o que estiver errado, resume em uma frase o que o círculo descobriu e decide se vale avisar o Douglas.'},
]

_trava = threading.Lock()
_estado = {'ligado': True, 'tema': 'como o BIM pode ajudar o Douglas hoje', 'eventos': [], 'passo': 0, 'avisos': [],
           'ultima_conversa': time.time(), 'conversando': False, 'erro': None, 'volta': 0, 'plano': [],
           'raiz': 'como o BIM pode ajudar o Douglas hoje'}
# Modo PLANO (vídeo do Elefante-Peixinho, reel 2258758131571237, 18/11): quando o doug pede uma TAREFA, antes do círculo
# livre o Executor (elefante, vê tudo) escreve o plano; Cético e Pesquisador (peixinhos) revisam vendo SÓ o plano, sem o
# histórico; o Juiz junta e decide se avisa o doug. Nada é executado sem o doug aprovar.
PLANO = ['executor', 'cetico', 'pesquisador', 'juiz']
_POR_ID = {a['id']: a for a in AGENTES}
_fio = None


def _chamar(modelo, sistema, usuario, n=120):
    corpo = {'model': modelo, 'stream': False, 'keep_alive': '30m', **bim_maestro.sem_pensar(modelo),   # gemma4 pensa escondido e gastava os tokens (18/11)
             'options': {'num_ctx': 2048, 'temperature': 0.75, 'num_predict': n + 80},
             'messages': [{'role': 'system', 'content': sistema}, {'role': 'user', 'content': usuario}]}
    q = urllib.request.Request(bim_maestro.OLLAMA + '/api/chat', data=json.dumps(corpo).encode(),
                               headers={'Content-Type': 'application/json'})
    t0 = time.time()
    with urllib.request.urlopen(q, timeout=120) as r:
        d = json.loads(r.read().decode('utf-8'))
    return bim_maestro._limpar_fala((d.get('message') or {}).get('content')), round(time.time() - t0, 2)


def passo():
    """Um agente fala (o próximo do círculo). Devolve o evento ou None."""
    with _trava:
        if not _estado['ligado'] or _estado['conversando']:
            return None
        plano = bool(_estado['plano'])
        ag = _POR_ID[_estado['plano'][0]] if plano else AGENTES[_estado['passo'] % len(AGENTES)]
        tema = _estado['tema']
        raiz = _estado.get('raiz') or tema
        volta = _estado['volta']
        recentes = [e for e in _estado['eventos'] if e.get('volta') == volta][-5:]
        if plano and ag['id'] in ('cetico', 'pesquisador'):      # peixinho: só o plano, sem o histórico
            recentes = [e for e in recentes if e.get('plano_do_executor')][-1:]
    modelo = bim_maestro.modelo_disponivel()
    if not modelo:
        _estado['erro'] = 'nenhum modelo local no Ollama'
        return None
    conversa = '\n'.join('%s: %s' % (e['nome'], e['texto']) for e in recentes) or '(você abre o círculo)'
    sistema = ('Você é o agente %s do conselho interno do BIM, o assistente do Douglas. %s Fale em português, em no '
               'máximo 2 frases curtas, sem markdown, respondendo diretamente à fala anterior (concorde, corrija ou '
               'conteste com um motivo).' % (ag['nome'], ag['papel']))
    if plano and ag['id'] == 'executor':
        sistema = ('Você é o Executor do conselho interno do BIM. O Douglas pediu uma tarefa. Escreva o PLANO em até 4 passos '
                   'curtos e concretos, em português, sem markdown, numa linha só (1. ... 2. ...).')
    elif plano and ag['id'] in ('cetico', 'pesquisador'):
        sistema += (' Você NÃO viu a conversa, só o plano abaixo. Aponte o passo que falta ou o que vai dar errado; '
                    'não repita o plano.')
    if ag['id'] == 'juiz':
        sistema += (' No fim escreva numa linha separada "AVISAR: sim" SÓ se o círculo chegou a um próximo passo concreto, que o '
                    'Douglas ainda não conhece e que ninguém do círculo derrubou; na dúvida escreva "AVISAR: não".')
    usuario = ('Assunto do Douglas (não saia dele): %s\n' % raiz if raiz != tema else '') + 'Tema: %s\nO círculo até agora:\n%s' % (tema, conversa)
    try:
        texto, seg = _chamar(modelo, sistema, usuario, 160 if ag['id'] == 'juiz' else 110)
    except Exception as e:
        _estado['erro'] = 'o modelo não respondeu: ' + str(e)[:150]
        return None
    avisar = bool(re.search(r'AVISAR\s*:\s*sim', texto, re.I))
    texto = re.sub(r'\s*AVISAR\s*:\s*(sim|n[ãa]o)\.?\s*', ' ', texto, flags=re.I).strip()
    if not texto:
        _estado['erro'] = 'o modelo devolveu fala vazia (%s)' % ag['nome']
        return None
    ev = {'plano_do_executor': plano and ag['id'] == 'executor', 'modo': 'plano' if plano else 'circulo',
          'quando': time.strftime('%H:%M:%S'), 'agente': ag['id'], 'nome': ag['nome'], 'cor': ag['cor'], 'texto': texto[:400],
          'responde_a': recentes[-1]['agente'] if recentes else None, 'segundos': seg, 'modelo': modelo, 'volta': volta}
    with _trava:
        _estado['eventos'] = (_estado['eventos'] + [ev])[-60:]
        if plano and _estado['plano'] and _estado['plano'][0] == ag['id']:
            _estado['plano'].pop(0)                       # o plano não mexe na ordem do círculo livre
        elif not plano:
            _estado['passo'] += 1
        _estado['erro'] = None
        if ag['id'] == 'juiz':
            _estado['volta'] += 1
            _estado['tema'] = texto[:300]                  # o resumo do Juiz vira o tema da próxima volta (auto-estímulo)
            if avisar or plano:                           # plano revisado sempre volta ao doug, para ele aprovar
                pre = 'Plano revisado: ' if plano else ''
                _estado['avisos'] = (_estado['avisos'] + [{'quando': ev['quando'], 'texto': (pre + texto)[:300], 'plano': plano}])[-10:]
    _guardar(ev, tema)
    return ev


PASTA_LOG = os.environ.get('BIM_CONSELHO_PASTA', r'E:\NERAEL_GEP\bim_conselho')


def _guardar(ev, tema):
    """Registro do círculo como ARQUIVO-ALVO (saída de modelo), nunca no grafo."""
    try:
        os.makedirs(PASTA_LOG, exist_ok=True)
        with open(os.path.join(PASTA_LOG, time.strftime('%Y%m%d') + '.jsonl'), 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(dict(ev, tema=tema[:300], origem='modelo_externo_alvo'), ensure_ascii=False) + '\n')
    except OSError:
        pass


def _laco():
    while True:
        ocioso = time.time() - _estado['ultima_conversa']
        espera = PASSO_S if ocioso < 600 else 60           # depois de 10 min sem conversa: 1 passo por minuto
        try:
            passo()
        except Exception as e:
            _estado['erro'] = str(e)[:150]
        time.sleep(espera)


def iniciar():
    global _fio
    if _fio is None or not _fio.is_alive():
        _fio = threading.Thread(target=_laco, daemon=True, name='bim-conselho')
        _fio.start()
    return {'ok': True}


def estado(desde=0):
    with _trava:
        evs = [e for i, e in enumerate(_estado['eventos'])]
        return {'ok': True, 'ligado': _estado['ligado'], 'tema': _estado['tema'], 'volta': _estado['volta'],
                'agentes': [{k: a[k] for k in ('id', 'nome', 'cor')} for a in AGENTES], 'eventos': evs[-30:],
                'avisos': list(_estado['avisos']), 'conversando': _estado['conversando'], 'erro': _estado['erro'],
                'passo_s': PASSO_S}


def ligar(ligado):
    _estado['ligado'] = bool(ligado)
    return {'ok': True, 'ligado': _estado['ligado']}


def tema(t, tarefa=False):
    t = bim_maestro._limpar_fala(t)[:300]
    if t:
        with _trava:
            _estado['tema'] = t
            _estado['raiz'] = t                            # o assunto do doug fica preso até ele mudar
            _estado['volta'] += 1
            _estado['plano'] = list(PLANO) if tarefa else []
    return {'ok': bool(t), 'tema': _estado['tema']}


def conversa_comecou(texto=''):
    """A conversa tem prioridade: o círculo para enquanto o BIM ouve e responde, e depois discute o que o doug disse."""
    _estado['conversando'] = True
    _estado['ultima_conversa'] = time.time()
    if texto:
        tema(texto)


def conversa_terminou():
    _estado['conversando'] = False
    _estado['ultima_conversa'] = time.time()


def pegar_avisos():
    with _trava:
        a, _estado['avisos'] = list(_estado['avisos']), []
    return {'ok': True, 'avisos': a}
