# -*- coding: utf-8 -*-
r"""bim_memoria.py — o BIM lembra das conversas de um dia para o outro (Claude, 18/11/2026).

Revisão de arquitetura pedida pelo doug (18/11): os sistemas dos vídeos 326 (OpenClaw) e 467 (segundo cérebro) lembram da
pessoa; a conversa por voz do BIM só guardava as últimas 12 falas na página e esquecia tudo ao fechar.
- `guardar(doug, falas_do_bim)`: uma linha por turno em E:\NERAEL_GEP\bim_memoria\conversa_AAAAMM.jsonl.
  É arquivo, não grafo: a fala do BIM é saída de modelo (regra absoluta do doug); o que o doug disse já vai para o grafo
  pelo bim_gep como sempre.
- `retomar(n)`: os últimos turnos, para o BIM continuar de onde parou quando o programa abre.
- `lembrar(texto, k)`: até k turnos antigos que têm a ver com o que o doug acabou de dizer (palavras em comum).
Leitura paginada: só o fim do arquivo do mês (até 2 MB) entra na RAM.
"""
import json
import os
import re
import threading
import time
import hashlib

PASTA = os.environ.get('BIM_MEMORIA') or r'E:\NERAEL_GEP\bim_memoria'
PAGINAS = os.path.join(PASTA, 'paginas_contexto')
ESTADO_CONTEXTO = os.path.join(PASTA, 'estado_contexto.json')
_trava = threading.Lock()
_FIM = 2 * 1024 * 1024
_VAZIAS = set('que para com uma como mais isso esse essa você voce não nao sim por dos das mas ele ela tem foi ser está esta '
              'muito quando sobre então entao aqui agora também tambem quero pode fazer'.split())


def _arq(quando=None):
    return os.path.join(PASTA, 'conversa_' + time.strftime('%Y%m', quando or time.localtime()) + '.jsonl')


def _tok(t):
    return set(w for w in re.findall(r'[a-zà-ÿ0-9]{4,}', str(t or '').lower()) if w not in _VAZIAS)


def _slug(texto):
    s = re.sub(r'[^a-z0-9]+', '-', str(texto or 'geral').lower()).strip('-')
    return (s[:60] or 'geral')


def _ler_json(caminho, padrao):
    try:
        with open(caminho, 'r', encoding='utf-8') as fh:
            dado = json.load(fh)
        return dado if isinstance(dado, type(padrao)) else padrao
    except (OSError, ValueError):
        return padrao


def _gravar_json(caminho, dado):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(dado, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def guardar(doug, falas, projeto='geral'):
    doug = re.sub(r'\s+', ' ', str(doug or '')).strip()[:600]
    bim = ' '.join(str(f.get('fala', '')) for f in (falas or []) if isinstance(f, dict))[:900]
    if not doug or not bim:
        return False
    try:
        with _trava:
            os.makedirs(PASTA, exist_ok=True)
            with open(_arq(), 'a', encoding='utf-8') as fh:
                registro = {'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'doug': doug, 'bim': bim,
                            'projeto': str(projeto or 'geral')[:120]}
                fh.write(json.dumps(registro, ensure_ascii=False) + '\n')
                estado = _ler_json(ESTADO_CONTEXTO, {})
                estado.update({'ultimo_turno': registro['quando'], 'projeto_ativo': registro['projeto'],
                               'arquivo_integral': os.path.basename(_arq())})
                _gravar_json(ESTADO_CONTEXTO, estado)
        return True
    except OSError:
        return False


def _turnos():
    """Turnos do mês atual e do anterior, do mais antigo para o mais novo (só o fim de cada arquivo)."""
    agora = time.localtime()
    ant = time.localtime(time.mktime((agora.tm_year, agora.tm_mon, 1, 0, 0, 0, 0, 0, -1)) - 86400)
    out = []
    for caminho in (_arq(ant), _arq(agora)):
        try:
            with open(caminho, 'rb') as fh:
                fh.seek(0, 2)
                tam = fh.tell()
                fh.seek(max(0, tam - _FIM))
                bruto = fh.read().decode('utf-8', 'replace')
        except OSError:
            continue
        linhas = bruto.split('\n')
        for l in (linhas[1:] if tam > _FIM else linhas):       # a 1ª linha pode ter vindo cortada
            try:
                j = json.loads(l)
                if isinstance(j, dict) and j.get('doug') and j.get('bim'):
                    out.append(j)
            except ValueError:
                pass
    return out


def retomar(n=6):
    """Histórico no formato do maestro, para quando a tela abre sem histórico."""
    h = []
    n = max(0, min(int(n), 12))
    if n == 0:                       # bancada A25 (22/11): [-0:] devolvia a memória inteira
        return h
    for t in _turnos()[-n:]:
        h += [{'quem': 'doug', 'fala': t['doug']}, {'quem': 'bim', 'fala': t['bim']}]
    return h


def lembrar(texto, k=3, fora_dos_ultimos=6, projeto=''):
    """Turnos antigos parecidos com o assunto de agora (não os mais recentes, que já estão no histórico)."""
    tk = _tok(texto)
    if len(tk) < 2:
        return []
    antigos = _turnos()[:-fora_dos_ultimos] if fora_dos_ultimos else _turnos()
    pont = []
    for t in antigos:
        p = len(tk & _tok(t['doug'])) + (2 if projeto and t.get('projeto') == projeto else 0)
        if p >= 2:
            pont.append((p, t['quando'], t))
    pont.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [t for _, _, t in pont[:max(0, min(int(k), 5))]]


def salvar_pagina(titulo, conteudo, projeto='geral', tipo='contexto'):
    """Página persistente, pequena e auditável. Não substitui o histórico integral."""
    texto = re.sub(r'\s+', ' ', str(conteudo or '')).strip()
    if not texto:
        return None
    os.makedirs(PAGINAS, exist_ok=True)
    chave = hashlib.sha256((str(projeto) + '\0' + str(titulo)).encode('utf-8')).hexdigest()[:10]
    caminho = os.path.join(PAGINAS, '%s_%s.json' % (_slug(projeto), chave))
    pagina = {'titulo': str(titulo)[:160], 'projeto': str(projeto or 'geral')[:120], 'tipo': str(tipo)[:40],
              'atualizado_em': time.strftime('%Y-%m-%dT%H:%M:%S'), 'conteudo': texto[:12000]}
    with _trava:
        _gravar_json(caminho, pagina)
    return caminho


def paginas_relevantes(texto, projeto='', k=3):
    alvo = _tok(texto)
    pont = []
    try:
        nomes = os.listdir(PAGINAS)
    except OSError:
        return []
    for nome in nomes[:2000]:
        if not nome.endswith('.json'):
            continue
        p = _ler_json(os.path.join(PAGINAS, nome), {})
        if not p:
            continue
        escore = len(alvo & _tok(p.get('titulo', '') + ' ' + p.get('conteudo', '')))
        if projeto and p.get('projeto') == projeto:
            escore += 3
        if escore:
            pont.append((escore, p.get('atualizado_em', ''), p))
    pont.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [p for _, _, p in pont[:max(0, min(int(k), 5))]]


def para_o_sistema(texto, projeto=''):
    """Contexto em camadas: histórico integral fica no disco; entram só ativo, relevante e páginas do projeto."""
    ls = lembrar(texto, projeto=projeto)
    pags = paginas_relevantes(texto, projeto)
    blocos = []
    if ls:
        blocos.append('MEMÓRIA RELEVANTE:\n' + '\n'.join(
            '- em %s, Douglas: "%s"; BIM: "%s"' % (t['quando'][:10], t['doug'][:220], t['bim'][:220]) for t in ls))
    if pags:
        blocos.append('PÁGINAS DE CONTEXTO:\n' + '\n'.join(
            '- %s [%s]: %s' % (p['titulo'], p.get('projeto', 'geral'), p['conteudo'][:500]) for p in pags))
    estado = _ler_json(ESTADO_CONTEXTO, {})
    if estado:
        blocos.append('ESTADO DE CONTEXTO: projeto ativo=%s; último turno=%s.' %
                      (estado.get('projeto_ativo', 'geral'), estado.get('ultimo_turno', 'desconhecido')))
    return ('\n\n' + '\n\n'.join(blocos))[:6000] if blocos else ''
