# -*- coding: utf-8 -*-
r"""bim_tela.py — o BIM melhora a PRÓPRIA TELA quando o doug aponta o que quer (Claude, 18/11/2026).

Pedido do doug (18/11): "que ele mesmo melhore a sua própria tela se eu apontar o que quero melhorar e como quero".

Como funciona (padrão do vídeo 441: o modelo só ESCOLHE entre decisões definidas; quem executa é código comum):
1. `e_pedido_de_tela(texto)`: o que o doug falou é sobre a tela? (verbo de mudança + parte da tela, ou "desfaz")
2. `pedir(texto)`: o modelo local devolve JSON com ajustes {alvo, propriedade, valor} e parâmetros do desenho. Cada item é
   conferido contra a lista do que pode (ALVOS, PROPRIEDADES, PARAMETROS, faixas e formato do valor). Nada de código
   livre: o modelo não escreve JavaScript nem CSS solto, então um pedido estranho não quebra a tela.
3. O que passou é gravado em `BIM\tela488\ajustes_doug.json` (com o pedido nas palavras do doug e a hora) e a tela
   aplica na hora e toda vez que abrir. "desfaz" tira o último; "volta como era" tira todos (o histórico fica no arquivo).
4. O que o doug pediu e o BIM NÃO consegue mudar sozinho (peça nova, layout novo) fica anotado em
   `BIM\tela488\PEDIDOS_DE_TELA.md`, e o BIM diz a verdade: "isso eu ainda não consigo mudar sozinho; anotei".
Regra de conforto visual do doug: nada de piscar nem animação nova (não há propriedade de animação na lista).
"""
import json
import os
import re
import threading
import time
import urllib.request

import bim_maestro

# 07/12/2026 (ordem do doug): a ÚNICA tela do BIM é a conversa orbital. As telas antigas (tela488, círculo, HUD) saíram do
# programa; os ajustes do doug agora valem para a conversa orbital e ficam em conversa_orbital\ajustes_doug.json.
TELA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'conversa_orbital')
ARQ = os.environ.get('BIM_TELA_AJUSTES') or os.path.join(TELA, 'ajustes_doug.json')
PEDIDOS = os.environ.get('BIM_TELA_PEDIDOS') or os.path.join(TELA, 'PEDIDOS_DE_TELA.md')
_trava = threading.Lock()

# parte da tela (como o doug chama) -> seletor CSS de verdade da conversa orbital
ALVOS = {
    'tela_inteira': 'html', 'fundo': 'html, body, .app', 'barra_do_topo': '.topo', 'menu_da_esquerda': '.lateral.esquerda',
    'painel_da_direita': '.lateral.direita', 'area_da_conversa': '.conversa', 'letras_da_conversa': '.mensagem .bolha',
    'mensagens_do_bim': '.mensagem.bim .bolha', 'mensagens_do_douglas': '.mensagem.usuario .bolha',
    'caixa_de_escrever': '.compositor', 'linha_de_estado': '.linha-estado', 'titulo_da_conversa': '.cabecalho-conversa',
    'botoes': 'button',
}
# o DESENHO da esfera (WebGL) não muda por CSS: vira parâmetro que a tela passa para BIMOrb
ALVOS_DESENHO = {       # alvo -> {propriedade: parâmetro}
    'esfera': {'tamanho': 'tamanho_da_esfera', 'display': 'mostrar_esfera', 'tema': 'tema_da_esfera', 'brilho': 'brilho_da_esfera',
               'velocidade': 'velocidade_da_esfera', 'quantidade': 'quantidade_de_raios', 'color': 'tema_da_esfera'},
}
TEMAS_DA_ESFERA = ['prism', 'neonspectrum', 'original', 'supernova', 'aurora', 'crimson']
_NUM = r'\d(?:\.\d{1,2})?'
_COR = r'#[0-9a-fA-F]{3,8}|rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(?:,\s*(?:0|1|0?\.\d+)\s*)?\)'
_TAM = r'\d{1,3}(?:\.\d{1,2})?(?:px|em|rem|vw|vh|%|cqw)'
PROPRIEDADES = {      # propriedade -> expressão que o valor inteiro tem de casar
    'color': _COR, 'background-color': _COR, 'background': _COR, 'border-color': _COR,
    'font-size': _TAM, 'letter-spacing': r'-?\d(?:\.\d{1,2})?(?:px|em)', 'border-radius': _TAM, 'height': _TAM, 'width': _TAM,
    'opacity': r'0|1|0?\.\d{1,2}', 'display': r'none|block|grid|flex',
    'font-family': r'(?:Consolas|Georgia|Arial|Verdana|Segoe UI|Exo 2|Courier New|Times New Roman|monospace|serif|sans-serif)'
                   r'(?:\s*,\s*(?:Consolas|Georgia|Arial|Verdana|Segoe UI|monospace|serif|sans-serif)){0,2}',
    'font-weight': r'[1-9]00|normal|bold',
    'filter': r'(?:(?:brightness|contrast|saturate)\((?:0?\.\d{1,2}|[0-2](?:\.\d{1,2})?)\)\s*){1,3}|none',
}
PARAMETROS = {        # desenho da esfera: nome -> ('cor' | (mínimo, máximo) | 'simnao' | [lista de nomes])
    'tamanho_da_esfera': (0.5, 1.6), 'mostrar_esfera': 'simnao', 'tema_da_esfera': TEMAS_DA_ESFERA,
    'brilho_da_esfera': (0.4, 1.6), 'velocidade_da_esfera': (0.4, 2.0), 'quantidade_de_raios': (0.4, 2.0),
}
_VERBOS = ('muda', 'mude', 'mudar', 'troca', 'troque', 'trocar', 'aumenta', 'aumente', 'aumentar', 'diminui', 'diminua', 'diminuir',
           'deixa', 'deixe', 'deixar', 'coloca', 'coloque', 'colocar', 'tira', 'tire', 'tirar', 'esconde', 'esconda', 'esconder',
           'mostra', 'mostre', 'mostrar', 'clareia', 'clareie', 'escurece', 'escureça', 'melhora', 'melhore', 'ajusta', 'ajuste',
           'quero', 'põe', 'ponha', 'reduz', 'reduza', 'faz', 'faça', 'fazer', 'pinta', 'pinte', 'apaga', 'apague')
# só partes que são DA TELA (19/11: 'imagem', 'cor', 'texto' sozinhos pegariam "faz uma imagem de um gato")
_PARTES = ('tela', 'fonte', 'letra', 'letras', 'fundo', 'barra', 'barras', 'brilho', 'contraste', 'painel', 'esfera', 'bolinha',
           'bola', 'orbe', 'menu', 'lateral', 'conversa', 'mensagem', 'mensagens', 'caixa', 'topo', 'botão', 'botao', 'botões',
           'botoes', 'raios', 'tema', 'título', 'titulo', 'balões', 'baloes', 'bolhas')
_DESFAZ = re.compile(r'\b(desfaz|desfaça|desfazer)\b', re.I)
_ZERA = re.compile(r'volt[ae] (a tela )?(como era|ao (normal|original|padr[ãa]o))|tela (original|padr[ãa]o)', re.I)


def _ler():
    try:
        with open(ARQ, 'r', encoding='utf-8') as fh:
            d = json.load(fh)
        if isinstance(d, dict) and isinstance(d.get('ajustes'), list):
            return d
    except (OSError, ValueError):
        pass
    return {'versao': 1, 'ajustes': [], 'desfeitos': []}


def _gravar(d):
    os.makedirs(os.path.dirname(ARQ), exist_ok=True)
    tmp = ARQ + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ)


def e_pedido_de_tela(texto):
    t = str(texto or '').lower()
    if not t.strip() or len(t) > 400:
        return False
    if _ZERA.search(t) or (_DESFAZ.search(t) and len(t.split()) <= 8):
        return True
    pal = set(re.findall(r'[a-zà-ÿ]+', t))
    parte = bool(pal & set(_PARTES)) or 'palavra gigante' in t
    return bool(pal & set(_VERBOS)) and parte and '?' not in t[-2:]


def validar(bruto):
    """Do que o modelo propôs, só passa o que está na lista. Devolve (css_ok, parametros_ok, recusados)."""
    css, par, rec = [], {}, []
    for a in (bruto.get('ajustes') or [])[:8]:
        if not isinstance(a, dict):
            continue
        alvo, prop, val = str(a.get('alvo', '')), str(a.get('propriedade', '')).lower().strip(), str(a.get('valor', '')).strip()
        if alvo in ALVOS_DESENHO:                      # desenho do cone/palavra/círculo: vira parâmetro
            prop = {'font-size': 'tamanho', 'size': 'tamanho', 'scale': 'tamanho', 'width': 'tamanho', 'height': 'tamanho',
                    'background-color': 'color', 'filter': 'brilho', 'brightness': 'brilho', 'speed': 'velocidade',
                    'visibility': 'display', 'opacity': 'display' if val in ('0', '1') else prop}.get(prop, prop)
            nome = ALVOS_DESENHO[alvo].get(prop)
            regra = PARAMETROS.get(nome)
            v = re.sub(r'(em|x|%)$', '', val)
            if isinstance(regra, list):
                if val.lower() in regra:
                    par[nome] = val.lower()
                else:
                    rec.append('%s.%s=%s' % (alvo, prop[:30], val[:40]))
            elif regra == 'cor' and re.fullmatch(_COR, val):
                par[nome] = val
            elif regra == 'simnao' and val.lower() in ('none', 'hidden', '0', 'block', 'visible', '1', 'flex', 'grid'):
                par[nome] = val.lower() not in ('none', 'hidden', '0')
            elif isinstance(regra, tuple) and re.fullmatch(_NUM + r'|\d{2,3}', v):
                n = float(v) / (100.0 if val.endswith('%') or float(v) > 10 else 1.0)
                par[nome] = round(max(regra[0], min(regra[1], n)), 2)
            else:
                rec.append('%s.%s=%s' % (alvo, prop[:30], val[:40]))
            continue
        if prop == 'font-size' and re.fullmatch(_NUM, val) and 0.5 <= float(val) <= 3:
            val += 'em'                                # o modelo às vezes manda 1.6 sem unidade
        if alvo in ALVOS and prop in PROPRIEDADES and len(val) <= 80 and re.fullmatch(PROPRIEDADES[prop], val):
            css.append({'alvo': alvo, 'propriedade': prop, 'valor': val})
        else:
            rec.append('%s.%s=%s' % (alvo[:30], prop[:30], val[:40]))
    for k, v in list((bruto.get('parametros') or {}).items())[:8] if isinstance(bruto.get('parametros'), dict) else []:
        regra = PARAMETROS.get(k)
        if isinstance(regra, list) and isinstance(v, str) and v.strip().lower() in regra:
            par[k] = v.strip().lower()
        elif regra == 'cor' and isinstance(v, str) and re.fullmatch(_COR, v.strip()):
            par[k] = v.strip()
        elif regra == 'simnao' and isinstance(v, bool):
            par[k] = v
        elif isinstance(regra, tuple) and isinstance(v, (int, float)) and not isinstance(v, bool) and v == v:
            par[k] = round(max(regra[0], min(regra[1], float(v))), 2)
        else:
            rec.append('%s=%s' % (str(k)[:30], str(v)[:30]))
    return css, par, rec


def estado():
    """O que a tela aplica: CSS montado + parâmetros (o último pedido vence)."""
    d = _ler()
    regras, par = [], {}
    for aj in d['ajustes']:
        for c in aj.get('css', []):
            if c.get('alvo') in ALVOS and c.get('propriedade') in PROPRIEDADES:
                prop = 'background' if c['propriedade'] == 'background-color' else c['propriedade']
                regras.append('%s{%s:%s !important}' % (ALVOS[c['alvo']], prop, c['valor']))
        par.update({k: v for k, v in (aj.get('parametros') or {}).items() if k in PARAMETROS})
    return {'ok': True, 'css': '\n'.join(regras), 'parametros': par, 'quantos': len(d['ajustes']),
            'ultimo': d['ajustes'][-1]['pedido'] if d['ajustes'] else None}


def _anotar_pedido(texto, motivo):
    try:
        os.makedirs(os.path.dirname(PEDIDOS), exist_ok=True)      # bancada A23: sem a pasta o pedido se perdia calado
        novo = not os.path.exists(PEDIDOS)
        with open(PEDIDOS, 'a', encoding='utf-8') as fh:
            if novo:
                fh.write('# Pedidos de tela que o BIM ainda não consegue fazer sozinho\n\n'
                         'Cada linha é um pedido do doug por voz que ficou fora da lista de ajustes do `bat\\bim_tela.py`.\n\n')
            fh.write('- %s — "%s" (%s)\n' % (time.strftime('%d/%m/%Y %H:%M'), re.sub(r'\s+', ' ', texto)[:300], motivo[:160]))
    except OSError:
        pass


_SISTEMA = ('Você ajusta a tela do BIM (a conversa orbital: esfera no meio, menu à esquerda, painel de threads à direita, caixa de '
            'escrever embaixo) a pedido do Douglas. Responda SÓ com JSON: {"ajustes": [{"alvo", "propriedade", "valor"}], '
            '"parametros": {...}, "fala": "..."}.\nAlvos possíveis: %s.\nPropriedades CSS possíveis: %s (cores em #hex, tamanhos com '
            'unidade, opacity de 0 a 1, filter só brightness/contrast/saturate). "letras_da_conversa" com font-size muda o tamanho '
            'das letras das mensagens (ex.: 1.25em).\nA ESFERA é desenho, não CSS: use o alvo "esfera" com as propriedades tamanho '
            '(número, 1 é o normal: 0.8 = menor, 1.3 = maior), brilho (número, 1 é o normal), velocidade (número), quantidade '
            '(de raios, número), display (none esconde, block mostra) e tema (um destes: %s).\n'
            'Não existe animação nem piscar; não existe criar peça nova (relógio, botão, janela).\n'
            'Use só o que o pedido precisa. Cores suaves (o Douglas tem a vista sensível; nada de neon). Se o pedido não couber '
            'nessas listas, devolva ajustes vazios e diga na "fala", em uma frase, o que não dá para mudar. "fala" é o que o BIM '
            'diz em voz alta, em português, uma frase curta dizendo o que mudou.') % (', '.join(ALVOS), ', '.join(PROPRIEDADES),
                                                                                    ', '.join(TEMAS_DA_ESFERA))
_ESQUEMA = {'type': 'object', 'properties': {
    'ajustes': {'type': 'array', 'items': {'type': 'object', 'properties': {
        'alvo': {'type': 'string'}, 'propriedade': {'type': 'string'}, 'valor': {'type': 'string'}}, 'required': ['alvo', 'propriedade', 'valor']}},
    'parametros': {'type': 'object'}, 'fala': {'type': 'string'}}, 'required': ['ajustes', 'fala']}


def _fala(texto, palavra, tom='calmo'):
    vel, temp = bim_maestro.TONS[tom]
    return {'fala': bim_maestro._limpar_fala(texto), 'palavra': palavra, 'tom': tom, 'velocidade': vel, 'temperatura': temp,
            'imagens': [], 'cartao': {'titulo': '', 'texto': ''}}

_MAIOR = re.compile(r'\b(maior|aumenta|aumente|aumentar|cresce|amplia)\b', re.I)
_MENOR = re.compile(r'\b(menor|diminui|diminua|diminuir|reduz|reduza|encolhe)\b', re.I)
_ESFERA = re.compile(r'\b(esfera|bolinha|bola|orbe)\b', re.I)
_LETRA = re.compile(r'\b(letra|letras|fonte|texto)\b', re.I)


def _rapido(t, d):
    """pedidos comuns resolvidos por regra (sem modelo): esfera maior/menor/esconde/mostra/tema, letras maiores/menores.
    Devolve (css, parametros, fala) ou None."""
    par_atual = {}
    for aj in d['ajustes']:
        par_atual.update(aj.get('parametros') or {})
    css_atual = {}
    for aj in d['ajustes']:
        for c in aj.get('css', []):
            css_atual[(c['alvo'], c['propriedade'])] = c['valor']
    if _ESFERA.search(t):
        if re.search(r'\b(esconde|esconda|tira|tire|some|apaga)\b', t, re.I):
            return [], {'mostrar_esfera': False}, 'Escondi a esfera.'
        if re.search(r'\b(mostra|mostre|volta|aparece)\b', t, re.I) and not _MAIOR.search(t) and not _MENOR.search(t):
            return [], {'mostrar_esfera': True}, 'A esfera voltou.'
        for nome in TEMAS_DA_ESFERA:
            if re.search(r'\b%s\b' % nome, t, re.I):
                return [], {'tema_da_esfera': nome}, 'Troquei o tema da esfera para %s.' % nome
        tam = float(par_atual.get('tamanho_da_esfera', 1.0))
        if _MAIOR.search(t) and not re.search(r'\b(brilho|velocidade|rápid|rapid|raios)\b', t, re.I):
            return [], {'tamanho_da_esfera': round(min(1.6, tam * 1.2), 2)}, 'Deixei a esfera maior.'
        if _MENOR.search(t) and not re.search(r'\b(brilho|velocidade|lent|raios)\b', t, re.I):
            return [], {'tamanho_da_esfera': round(max(0.5, tam / 1.2), 2)}, 'Deixei a esfera menor.'
        return None
    if _LETRA.search(t) and (_MAIOR.search(t) or _MENOR.search(t)) and not re.search(r'#|\bcor\b', t, re.I):
        v = css_atual.get(('letras_da_conversa', 'font-size'), '1em')
        try:
            n = float(re.sub(r'[a-z%]+$', '', v))
        except ValueError:
            n = 1.0
        n = round(min(2.2, n * 1.15) if _MAIOR.search(t) else max(0.8, n / 1.15), 2)
        return [{'alvo': 'letras_da_conversa', 'propriedade': 'font-size', 'valor': '%sem' % n}], {}, \
            'Deixei as letras da conversa %s.' % ('maiores' if _MAIOR.search(t) else 'menores')
    return None


def pedir(texto, modelo=None):
    """Atende um pedido de tela. Devolve {'ok', 'falas', 'tela': estado(), 'mudou': bool}."""
    t = str(texto or '')
    with _trava:
        d = _ler()
        if _ZERA.search(t):
            if d['ajustes']:
                d['desfeitos'] = (d.get('desfeitos') or []) + d['ajustes']
                d['ajustes'] = []
                _gravar(d)
            return {'ok': True, 'mudou': True, 'tela': estado(), 'falas': [_fala('Pronto. A tela voltou a ser como era.', 'ORIGINAL')]}
        if _DESFAZ.search(t):
            if not d['ajustes']:
                return {'ok': True, 'mudou': False, 'tela': estado(), 'falas': [_fala('Não há nenhum ajuste meu para desfazer.', 'NENHUM')]}
            d['desfeitos'] = (d.get('desfeitos') or []) + [d['ajustes'].pop()]
            _gravar(d)
            return {'ok': True, 'mudou': True, 'tela': estado(), 'falas': [_fala('Desfiz o último ajuste da tela.', 'DESFEITO')]}
        r = _rapido(t, d)
        if r:
            css, par, fala = r
            d['ajustes'] = (d['ajustes'] + [{'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'pedido': re.sub(r'\s+', ' ', t)[:300],
                                             'css': css, 'parametros': par, 'modelo': 'regra'}])[-60:]
            _gravar(d)
            return {'ok': True, 'mudou': True, 'tela': estado(), 'falas': [_fala(fala + ' Se não gostar, diga desfaz.', 'AJUSTEI')]}
    modelo = modelo or bim_maestro.modelo_disponivel()
    if not modelo:
        return {'ok': False, 'erro': 'nenhum modelo local disponível no Ollama', 'tela': estado()}
    corpo = {'model': modelo, 'stream': False, 'format': _ESQUEMA, 'keep_alive': '30m', **bim_maestro.sem_pensar(modelo),
             'options': {'num_ctx': 2048, 'temperature': 0.2, 'num_predict': 400},
             'messages': [{'role': 'system', 'content': _SISTEMA}, {'role': 'user', 'content': t[:400]}]}
    try:
        q = urllib.request.Request(bim_maestro.OLLAMA + '/api/chat', data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(q, timeout=120) as r:
            bruto = json.loads((json.loads(r.read().decode('utf-8')).get('message') or {}).get('content') or '{}')
        if not isinstance(bruto, dict):
            bruto = {}
    except Exception as e:
        return {'ok': False, 'erro': 'o modelo não respondeu ao pedido de tela: ' + str(e)[:150], 'tela': estado()}
    css, par, rec = validar(bruto)
    if not css and not par:
        _anotar_pedido(t, 'fora da lista' + (': ' + '; '.join(rec) if rec else ''))
        return {'ok': True, 'mudou': False, 'tela': estado(), 'recusados': rec,
                'falas': [_fala('Isso eu ainda não consigo mudar sozinho na minha tela. Anotei o pedido para a próxima melhoria.', 'ANOTEI')]}
    with _trava:
        d = _ler()
        d['ajustes'] = (d['ajustes'] + [{'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'pedido': re.sub(r'\s+', ' ', t)[:300],
                                         'css': css, 'parametros': par, 'modelo': modelo}])[-60:]
        _gravar(d)
    fala = bim_maestro._limpar_fala(bruto.get('fala')) or 'Pronto, ajustei a tela.'
    return {'ok': True, 'mudou': True, 'tela': estado(), 'recusados': rec,
            'falas': [_fala(fala + ' Se não gostar, diga desfaz.', 'AJUSTEI')]}
