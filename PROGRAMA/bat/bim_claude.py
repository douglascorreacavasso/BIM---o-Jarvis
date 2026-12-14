# -*- coding: utf-8 -*-
r"""bim_claude.py — A CAIXA DO CLAUDE: o doug "fala com o Claude" pelo BIM (Claude, 06/12/2026).

O BIM não consegue empurrar uma mensagem para dentro de uma conversa do Claude. O que ele faz (de verdade) é uma CAIXA DE CORREIO em disco:
  - "avisa o Claude que ...", "pergunta pro Claude ...", "manda pro Claude: ..." -> o BIM diz o que vai guardar, pergunta "posso?"; com o sim,
    grava a mensagem em  <workspace>\claude_caixa\  (caixa.jsonl + MENSAGENS_PARA_O_CLAUDE.md, legível por gente).
  - Toda conversa do Claude que trabalha neste projeto lê essa caixa quando acorda (bim_claude.py --listar) e responde com
    bim_claude.py --responder ID "texto". A resposta fica na caixa.
  - "o que o Claude respondeu?" / "tem resposta do Claude?" -> o BIM fala as respostas novas (e a tela avisa sozinha, sem você perguntar).
Nada sai do computador. O tempo de resposta é o de uma conversa do Claude acordar: pode levar de minutos a horas. O BIM diz isso, não finge que é na hora.
Ordem do doug (06/12): "deixar o BIM funcional para eu falar com você por ele"."""
import argparse
import json
import os
import re
import sys
import threading
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
_TRAVA = threading.Lock()


def PASTA():
    base = os.environ.get('BIM_CLAUDE_CAIXA') or os.path.join(os.environ.get('BIM_ACOES_ESCRITA') or os.path.join(BIM, 'workspace'), 'claude_caixa')
    return os.path.abspath(base)


def _jsonl():
    return os.path.join(PASTA(), 'caixa.jsonl')


def _md():
    return os.path.join(PASTA(), 'MENSAGENS_PARA_O_CLAUDE.md')


def _ler():
    """eventos da caixa, em ordem. Linha ilegível é ignorada (nunca derruba o BIM)."""
    ev = []
    try:
        with open(_jsonl(), 'r', encoding='utf-8') as fh:
            for ln in fh:
                try:
                    o = json.loads(ln)
                    if isinstance(o, dict):
                        ev.append(o)
                except ValueError:
                    pass
    except OSError:
        pass
    return ev


def _acrescentar(o):
    os.makedirs(PASTA(), exist_ok=True)
    with open(_jsonl(), 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(o, ensure_ascii=False) + '\n')


def estado():
    """{'mensagens': {id: msg}, 'respostas': {id: [resp...]}} reconstruído dos eventos."""
    msgs, resps, lidas = {}, {}, set()
    for e in _ler():
        t = e.get('t')
        if t == 'msg' and e.get('id'):
            msgs[e['id']] = e
        elif t == 'resp' and e.get('id'):
            resps.setdefault(e['id'], []).append(e)
        elif t == 'lida' and e.get('id'):
            lidas.add((e['id'], e.get('n')))
    return msgs, resps, lidas


def _limpar(txt, maximo=2000):
    txt = re.sub(r'\s+', ' ', str(txt or '')).strip()
    return txt[:maximo]


def enviar(texto, tipo='aviso', origem='voz'):
    """guarda uma mensagem do doug para o Claude. tipo: aviso | pergunta | pedido. -> {'ok', 'id'}"""
    texto = _limpar(texto)
    if len(texto) < 4:
        return {'ok': False, 'erro': 'mensagem curta demais'}
    tipo = tipo if tipo in ('aviso', 'pergunta', 'pedido') else 'aviso'
    with _TRAVA:
        msgs, _, _ = estado()
        n = 1 + sum(1 for m in msgs.values() if str(m.get('id', '')).startswith(time.strftime('%Y%m%d')))
        mid = '%s_%03d' % (time.strftime('%Y%m%d'), n)
        while mid in msgs:
            n += 1
            mid = '%s_%03d' % (time.strftime('%Y%m%d'), n)
        _acrescentar({'t': 'msg', 'id': mid, 'tipo': tipo, 'texto': texto, 'origem': str(origem)[:40], 'quando': time.strftime('%Y-%m-%d %H:%M:%S')})
    _escrever_md()
    return {'ok': True, 'id': mid, 'pasta': PASTA()}


def responder(mid, texto, quem='Claude'):
    """usado pelas conversas do Claude: grava a resposta a uma mensagem. Aceita o id exato ou 'ultima'."""
    texto = _limpar(texto, 4000)
    msgs, resps, _ = estado()
    if mid == 'ultima':
        abertas = [i for i in msgs if i not in resps]
        mid = abertas[-1] if abertas else (list(msgs)[-1] if msgs else '')
    if mid not in msgs:
        return {'ok': False, 'erro': 'mensagem não existe: %s' % mid}
    if len(texto) < 2:
        return {'ok': False, 'erro': 'resposta vazia'}
    with _TRAVA:
        n = len(resps.get(mid, [])) + 1
        _acrescentar({'t': 'resp', 'id': mid, 'n': n, 'quem': str(quem)[:40], 'texto': texto, 'quando': time.strftime('%Y-%m-%d %H:%M:%S')})
    _escrever_md()
    return {'ok': True, 'id': mid, 'n': n}


def pendentes():
    """mensagens do doug ainda sem resposta -> [msg]"""
    msgs, resps, _ = estado()
    return [m for i, m in msgs.items() if i not in resps]


def respostas_novas(marcar=True, limite=None):
    """respostas que o doug ainda não ouviu -> [{'id','n','texto','pergunta','quem'}]; com marcar=True, cada uma sai uma vez só."""
    with _TRAVA:
        msgs, resps, lidas = estado()
        novas = []
        for mid, lst in resps.items():
            for r in lst:
                if (mid, r.get('n')) not in lidas:
                    novas.append({'id': mid, 'n': r.get('n'), 'texto': r.get('texto', ''), 'quem': r.get('quem', 'Claude'),
                                  'pergunta': (msgs.get(mid) or {}).get('texto', '')})
        if limite is not None:
            novas = novas[:max(0, int(limite))]
        if marcar:
            for r in novas:
                _acrescentar({'t': 'lida', 'id': r['id'], 'n': r['n'], 'quando': time.strftime('%Y-%m-%d %H:%M:%S')})
    if novas and marcar:
        _escrever_md()
    return novas


def resumo_falado():
    p = pendentes()
    msgs, resps, _ = estado()
    partes = []
    if p:
        partes.append('%d mensagem%s sua%s para o Claude ainda sem resposta' % (len(p), '' if len(p) == 1 else 's', '' if len(p) == 1 else 's'))
    if not msgs:
        return 'Você ainda não mandou nenhuma mensagem para o Claude por aqui.'
    if not p:
        partes.append('todas as suas mensagens para o Claude já foram respondidas')
    return '; '.join(partes) + '.'


def frase_da_resposta(r):
    perg = r.get('pergunta') or ''
    ini = 'O Claude respondeu' + (' sobre "%s"' % perg[:70] if perg else '') + ': '
    return ini + str(r.get('texto', ''))[:600]


# ---------------------------------------------------------------------------------------------------------------------------
# RESPOSTA IMEDIATA (06/12, OK do doug: "pode chamar o Claude ou o GPT ... e também o geminho do Google"):
# depois que a mensagem é guardada, uma thread tenta responder na hora por um PROVEDOR, em ordem. Só CONVERSA (sem ferramentas,
# sem arquivos). A resposta é gravada com o nome de quem respondeu ("Claude (automático)"): nunca finge ser a conversa do Claude.
# Falhou (login vencido, sem chave, sem internet, limite)? A mensagem continua SEM RESPOSTA na caixa para uma conversa ler depois.
# Config: <caixa>\provedores.json  {"auto": true, "ordem": ["claude", "gemini", "openai"], "max_por_hora": 12, "pausa_falha_min": 15}
# Ligado só se esse arquivo existir com auto=true (os testes não gastam cota). Chaves: SÓ variáveis de ambiente que o doug mesmo define
# (GEMINI_API_KEY, OPENAI_API_KEY); o BIM nunca pede nem grava chave. "claude" usa o `claude` do PC com o login do próprio doug.
# ---------------------------------------------------------------------------------------------------------------------------
_PROMPT_SISTEMA = ('Você é o Claude respondendo pelo BIM, o assistente de voz local do doug. Responda em português do Brasil, '
                   'em no máximo 3 frases curtas, faladas (sem markdown, sem listas). Você só conversa: não tem acesso a arquivos '
                   'nem ao computador dele agora. Se for um pedido que precisa de ação no PC, diga que a mensagem ficou guardada '
                   'na caixa para uma conversa do Claude com acesso executar.')
_FALHAS = {}   # provedor -> instante da última falha (evita martelar um login vencido)
_AUTO_HORAS = []  # instantes das últimas respostas automáticas (limite por hora)


def _config_auto():
    try:
        with open(os.path.join(PASTA(), 'provedores.json'), 'r', encoding='utf-8') as fh:
            c = json.load(fh)
        return c if isinstance(c, dict) and c.get('auto') else None
    except (OSError, ValueError):
        return None


def _prov_claude(pergunta, tempo=90):
    import subprocess
    import shutil
    exe = shutil.which('claude') or shutil.which('claude.cmd')
    if not exe:
        raise RuntimeError('claude não encontrado no PATH')
    neutro = os.path.join(PASTA(), '_cwd_neutro')
    os.makedirs(neutro, exist_ok=True)
    p = subprocess.run([exe, '-p', '--tools', '', '--no-session-persistence', '--output-format', 'text', '--append-system-prompt', _PROMPT_SISTEMA],
                       input=pergunta, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=tempo, cwd=neutro)
    saida = (p.stdout or '').strip()
    if p.returncode != 0 or not saida or re.search(r'Failed to authenticate|API Error|OAuth', saida):
        raise RuntimeError((saida or p.stderr or 'sem saída')[:160])
    return saida, 'Claude (automático)'


def _http_json(url, corpo, cab, tempo=40):
    import urllib.request
    rq = urllib.request.Request(url, data=json.dumps(corpo).encode('utf-8'), headers=dict({'Content-Type': 'application/json'}, **cab))
    with urllib.request.urlopen(rq, timeout=tempo) as r:
        return json.loads(r.read().decode('utf-8'))


def _ARQ_CHAVE_GEMINI():
    """arquivo onde o PRÓPRIO doug cola a chave do Gemini (combinado com ele). O BIM só lê; nunca mostra, copia nem grava a chave."""
    return os.environ.get('BIM_GEMINI_CHAVE_ARQUIVO') or r'E:\NERAEL_GEP\google_ponte\GEMINI_API_KEY.txt'


def _chave_do_arquivo():
    """1ª linha útil do arquivo (aceita 'GEMINI_API_KEY=valor' ou só o valor); ignora vazias e comentários (#)."""
    try:
        with open(_ARQ_CHAVE_GEMINI(), 'r', encoding='utf-8-sig') as fh:
            for ln in fh:
                ln = ln.strip()
                if ln and not ln.startswith('#'):
                    v = ln.split('=', 1)[-1].strip().strip('"').strip("'")
                    return v if re.fullmatch(r'[A-Za-z0-9_\-]{20,}', v) else None
    except OSError:
        pass
    return None


def _prov_gemini(pergunta):
    chave = os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY') or _chave_do_arquivo()
    if not chave:
        raise RuntimeError('sem GEMINI_API_KEY no ambiente nem em %s (o doug cola a chave lá)' % _ARQ_CHAVE_GEMINI())
    modelo = os.environ.get('BIM_GEMINI_MODELO', 'gemini-2.0-flash')
    j = _http_json('https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent' % modelo,
                   {'system_instruction': {'parts': [{'text': _PROMPT_SISTEMA}]}, 'contents': [{'parts': [{'text': pergunta}]}]},
                   {'x-goog-api-key': chave})
    return j['candidates'][0]['content']['parts'][0]['text'].strip(), 'Gemini (automático)'


def _prov_openai(pergunta):
    chave = os.environ.get('OPENAI_API_KEY')
    if not chave:
        raise RuntimeError('sem OPENAI_API_KEY no ambiente (o doug define; a assinatura do ChatGPT não dá chave de API)')
    j = _http_json('https://api.openai.com/v1/chat/completions',
                   {'model': os.environ.get('BIM_OPENAI_MODELO', 'gpt-4o-mini'),
                    'messages': [{'role': 'system', 'content': _PROMPT_SISTEMA}, {'role': 'user', 'content': pergunta}]},
                   {'Authorization': 'Bearer ' + chave})
    return j['choices'][0]['message']['content'].strip(), 'GPT (automático)'


_PROVEDORES = {'claude': _prov_claude, 'gemini': _prov_gemini, 'openai': _prov_openai}


def auto_responder(mid, forcar_config=None):
    """tenta responder a mensagem `mid` por um provedor. -> {'ok', 'quem'} ou {'ok': False, 'motivo'}. Nunca levanta exceção."""
    try:
        cfg = forcar_config or _config_auto()
        if not cfg:
            return {'ok': False, 'motivo': 'resposta automática desligada'}
        msgs, resps, _ = estado()
        if mid not in msgs or mid in resps:
            return {'ok': False, 'motivo': 'mensagem inexistente ou já respondida'}
        agora = time.time()
        _AUTO_HORAS[:] = [t for t in _AUTO_HORAS if agora - t < 3600]
        if len(_AUTO_HORAS) >= int(cfg.get('max_por_hora', 12)):
            return {'ok': False, 'motivo': 'limite por hora atingido'}
        pausa = 60 * float(cfg.get('pausa_falha_min', 15))
        erros = []
        for nome in cfg.get('ordem') or ['claude']:
            f = _PROVEDORES.get(nome)
            if not f:
                continue
            if agora - _FALHAS.get(nome, 0) < pausa:
                erros.append('%s: em pausa após falha' % nome)
                continue
            try:
                texto, quem = f('[%s do doug] %s' % (msgs[mid].get('tipo', 'aviso'), msgs[mid].get('texto', '')))
                if len(texto) < 2:
                    raise RuntimeError('resposta vazia')
                _AUTO_HORAS.append(time.time())
                r = responder(mid, texto, quem)
                return dict(r, quem=quem)
            except Exception as e:  # noqa: BLE001 — qualquer falha só vira "tentar o próximo"
                _FALHAS[nome] = time.time()
                erros.append('%s: %s' % (nome, str(e)[:120]))
        with _TRAVA:
            _acrescentar({'t': 'auto_falha', 'id': mid, 'erros': erros, 'quando': time.strftime('%Y-%m-%d %H:%M:%S')})
        return {'ok': False, 'motivo': '; '.join(erros) or 'nenhum provedor configurado'}
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'motivo': 'erro interno: %s' % str(e)[:120]}


def auto_em_segundo_plano(mid):
    """dispara auto_responder numa thread (a voz do BIM não espera). Sem config ligada, não faz nada."""
    if not _config_auto():
        return False
    threading.Thread(target=auto_responder, args=(mid,), daemon=True, name='bim-claude-auto').start()
    return True


def _escrever_md():
    """MENSAGENS_PARA_O_CLAUDE.md: a caixa em texto legível (refeita inteira; o caixa.jsonl é o original)."""
    try:
        msgs, resps, lidas = estado()
        L = ['# Caixa do Claude (BIM)', '',
             '*Mensagens que o doug mandou pelo BIM (voz ou texto). Toda conversa do Claude lê isto ao acordar: `bim_claude.py --listar`; '
             'responde com `bim_claude.py --responder ID "texto"`. Refeito pelo BIM em %s; o original é caixa.jsonl.*' % time.strftime('%d/%m/%Y %H:%M'), '']
        abertas = [m for i, m in msgs.items() if i not in resps]
        L += ['## SEM RESPOSTA (%d)' % len(abertas), '']
        for m in abertas:
            L += ['### %s · %s · %s' % (m['id'], m.get('tipo', 'aviso'), m.get('quando', '')), m.get('texto', ''), '']
        L += ['## RESPONDIDAS', '']
        for i, m in msgs.items():
            if i in resps:
                L += ['### %s · %s · %s' % (i, m.get('tipo', 'aviso'), m.get('quando', '')), '**Doug:** ' + m.get('texto', '')]
                for r in resps[i]:
                    L += ['**%s (%s):** %s' % (r.get('quem', 'Claude'), r.get('quando', ''), r.get('texto', ''))]
                L += ['']
        os.makedirs(PASTA(), exist_ok=True)
        tmp = _md() + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(L))
        os.replace(tmp, _md())
    except OSError:
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(description='Caixa do Claude do BIM')
    ap.add_argument('--listar', action='store_true', help='mensagens do doug ainda sem resposta')
    ap.add_argument('--responder', nargs=2, metavar=('ID', 'TEXTO'), help='responde a uma mensagem (ID ou "ultima")')
    ap.add_argument('--todas', action='store_true')
    ap.add_argument('--auto', metavar='ID', help='tenta responder a mensagem ID pelos provedores configurados (provedores.json)')
    a = ap.parse_args(argv)
    if a.responder:
        r = responder(a.responder[0], a.responder[1])
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r.get('ok') else 1
    if a.auto:
        r = auto_responder(a.auto)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r.get('ok') else 1
    msgs, resps, _ = estado()
    alvo = list(msgs.values()) if a.todas else pendentes()
    if not alvo:
        print('Nenhuma mensagem %s.' % ('na caixa' if a.todas else 'sem resposta'))
        return 0
    for m in alvo:
        print('[%s] %s · %s\n  %s\n' % (m['id'], m.get('tipo'), m.get('quando'), m.get('texto')))
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8') if hasattr(sys.stdout, 'reconfigure') else None
    sys.exit(main())
