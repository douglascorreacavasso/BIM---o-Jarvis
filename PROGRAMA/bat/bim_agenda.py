# -*- coding: utf-8 -*-
r"""bim_agenda.py — agenda e lembretes falados do BIM (Claude, 26/11/2026).

Item "Agenda com data e hora" da seção 40 – BIM do documento de domingo. O doug fala "me lembra amanhã às 9 de comprar bateria";
o CÓDIGO entende a data e a hora (nunca o modelo: o modelo erra data), o BIM pergunta "Posso?" (bim_acoes.py) e grava aqui.
Quando chega a hora, a tela pergunta `vencidos()` e o BIM fala o lembrete sozinho (uma vez só).

Arquivo: workspace\agenda_do_bim.json (BIM_AGENDA nos testes). Escrita atômica; teto de 500 itens (os feitos mais velhos saem primeiro).
Interpreta: hoje, amanhã, depois de amanhã, dia da semana, "dia 10", "10/12", "daqui a 2 horas / 30 minutos / meia hora",
"às 9", "às 14h30", "às 9:15", "9 da noite", "meio-dia", "meia-noite", "de manhã / à tarde / à noite".
Sem hora: com dia = 9h; "de manhã" 9h, "à tarde" 15h, "à noite" 20h. Sem dia e hora já passada = amanhã. Data no passado = não aceita.
"""
import datetime as dt
import json
import os
import re
import threading
import unicodedata

ARQ = os.environ.get('BIM_AGENDA') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'workspace', 'agenda_do_bim.json')
_TRAVA = threading.RLock()
_MAX = 500
_SEMANA = ['segunda', 'terca', 'quarta', 'quinta', 'sexta', 'sabado', 'domingo']
_NOMES_DIA = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
_NUM = {'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'tres': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7, 'oito': 8, 'nove': 9,
        'dez': 10, 'onze': 11, 'doze': 12, 'quinze': 15, 'vinte': 20, 'trinta': 30, 'quarenta': 40, 'cinquenta': 50}
_MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']


def _n(t):
    t = unicodedata.normalize('NFD', str(t or '').lower())
    t = ''.join(c for c in t if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', t.replace('-', ' ')).strip()


def _num(s):
    s = s.strip()
    return int(s) if s.isdigit() else _NUM.get(s)


_NUMPAL = '|'.join(sorted(_NUM, key=len, reverse=True))
_REL = re.compile(r'\b(?:daqui a|daqui|em|dentro de)\s+(meia hora|(\d{1,3}|%s)\s*(minutos?|min|horas?|h|dias?))\b' % _NUMPAL)


def interpretar_quando(texto, agora=None):
    """-> datetime (sem fuso, hora local) ou None quando não há data/hora clara OU quando já passou."""
    agora = (agora or dt.datetime.now()).replace(second=0, microsecond=0)
    t = ' ' + _n(texto) + ' '
    if re.search(r'\b(?:ontem|anteontem|semana passada|mes passado)\b', t):
        return None
    m = _REL.search(t)
    if m:
        if m.group(1) == 'meia hora':
            return agora + dt.timedelta(minutes=30)
        n = _num(m.group(2))
        un = m.group(3)
        if n is None or n <= 0 or n > 999:
            return None
        if un.startswith('min'):
            return agora + dt.timedelta(minutes=n)
        if un.startswith('h'):
            return agora + dt.timedelta(hours=n)
        return agora + dt.timedelta(days=n)
    dia = None
    if ' depois de amanha ' in t:
        dia = agora.date() + dt.timedelta(days=2)
    elif ' amanha ' in t:
        dia = agora.date() + dt.timedelta(days=1)
    elif re.search(r'\bhoje\b', t):
        dia = agora.date()
    if dia is None:
        for i, nome in enumerate(_SEMANA):
            if re.search(r'\b%s(?: feira)?\b' % nome, t) and not re.search(r'\bsegunda (?:vez|opcao)\b', t):
                dia = agora.date() + dt.timedelta(days=((i - agora.weekday()) % 7) or 7)     # mesmo dia da semana de hoje = daqui a 7 dias
                break
    if dia is None:
        m = re.search(r'\b(\d{1,2})\s*/\s*(\d{1,2})(?:\s*/\s*(\d{2,4}))?\b', t)
        if m:
            d, mes = int(m.group(1)), int(m.group(2))
            ano = int(m.group(3)) if m.group(3) else agora.year
            ano = ano + 2000 if ano < 100 else ano
            try:
                dia = dt.date(ano, mes, d)
                if not m.group(3) and dia < agora.date():
                    dia = dt.date(ano + 1, mes, d)
            except ValueError:
                return None
    if dia is None:
        m = re.search(r'\bdia (\d{1,2})\b(?: de (%s))?' % '|'.join(_n(x) for x in _MESES), t)
        if m:
            d = int(m.group(1))
            mes = [_n(x) for x in _MESES].index(m.group(2)) + 1 if m.group(2) else agora.month
            try:
                dia = dt.date(agora.year, mes, d)
                if dia < agora.date():
                    if m.group(2):                       # "dia 5 de março" já passou este ano: ano que vem
                        dia = dt.date(agora.year + 1, mes, d)
                    else:                                # "dia 5" já passou neste mês: mês que vem
                        dia = dt.date(agora.year + (mes == 12), 1 if mes == 12 else mes + 1, d)
            except ValueError:
                return None
    hora = None
    if re.search(r'\bmeio dia\b', t):
        hora = (12, 0)
    elif re.search(r'\bmeia noite\b', t):
        hora = (0, 0)
    else:
        m = (re.search(r'\bas (\d{1,2})(?:\s*(?:h|:|horas?)(?:\s*(\d{2}))?)?\b', t) or re.search(r'\b(\d{1,2})\s*(?:h|:)\s*(\d{2})\b', t)
             or re.search(r'\b(\d{1,2}) (?:horas?|h)?\s*(?:da|de) (manha|tarde|noite|madrugada)\b', t))
        if m:
            h = int(m.group(1))
            mi = int(m.group(2)) if m.lastindex and m.lastindex >= 2 and (m.group(2) or '').isdigit() else 0
            if 0 <= h <= 23 and 0 <= mi <= 59:
                hora = (h, mi)
        if hora is None:
            m = re.search(r'\bas (%s) (?:horas?)?\b' % _NUMPAL, t)
            if m and _num(m.group(1)) and 0 < _num(m.group(1)) <= 12:
                hora = (_num(m.group(1)), 0)
    periodo = re.search(r'\b(?:da|de|a|na|no) (manha|tarde|noite|madrugada)\b', t) or re.search(r'\b(manha|tarde|noite)\b', t)
    per = periodo.group(1) if periodo else None
    if hora is not None and per and not re.search(r'\bmeio dia\b|\bmeia noite\b', t):
        h, mi = hora
        if per in ('tarde', 'noite') and h < 12:
            h += 12
        if per == 'madrugada' and h == 12:
            h = 0
        hora = (h, mi)
    if hora is None and per:
        hora = {'manha': (9, 0), 'tarde': (15, 0), 'noite': (20, 0), 'madrugada': (5, 0)}[per]
    if dia is None and hora is None:
        return None
    if hora is None:
        hora = (9, 0)
    if dia is None:
        dia = agora.date()
        quando = dt.datetime.combine(dia, dt.time(*hora))
        if quando <= agora:
            quando += dt.timedelta(days=1)
        return quando
    quando = dt.datetime.combine(dia, dt.time(*hora))
    return quando if quando > agora else None


def falar_quando(q, agora=None):
    agora = (agora or dt.datetime.now())
    hora = '%d hora%s' % (q.hour, '' if q.hour == 1 else 's') if q.minute == 0 else '%d e %02d' % (q.hour, q.minute)
    d = (q.date() - agora.date()).days
    if d == 0:
        dia = 'hoje'
    elif d == 1:
        dia = 'amanhã'
    elif d == 2:
        dia = 'depois de amanhã'
    elif 2 < d < 7:
        dia = _NOMES_DIA[q.weekday()]
    else:
        dia = 'dia %d de %s' % (q.day, _MESES[q.month - 1])
    return '%s, às %s' % (dia, hora)


def _ler():
    try:
        with open(ARQ, 'r', encoding='utf-8') as fh:
            d = json.load(fh)
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _gravar(itens):
    os.makedirs(os.path.dirname(os.path.abspath(ARQ)), exist_ok=True)
    tmp = ARQ + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(itens, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, ARQ)


# 01/12: lembretes que se repetem ("toda segunda às 8", "todo dia às 7", "nos dias úteis às 9"), soneca ("adia meia hora") e cancelar.
_REPETE_SEMANAL = re.compile(r'(?:toda|todas as|a cada)s? (segunda|terca|quarta|quinta|sexta|sabado|domingo)')
_REPETE_DIARIO = re.compile(r'(?:todo dia|todos os dias|diariamente|cada dia)(?! util)')
_REPETE_UTEIS = re.compile(r'(?:todo dia util|todos os dias uteis|dias uteis|de segunda a sexta)')


def interpretar_repeticao(texto):
    """-> None | {'tipo': 'diario'|'uteis'|'semanal', 'dia': 0..6 (só no semanal)}. Só reconhece o que está falado; senão None (lembrete único)."""
    t = ' ' + _n(texto) + ' '
    if _REPETE_UTEIS.search(t):
        return {'tipo': 'uteis'}
    m = _REPETE_SEMANAL.search(t)
    if m:
        return {'tipo': 'semanal', 'dia': _SEMANA.index(m.group(1))}
    if _REPETE_DIARIO.search(t):
        return {'tipo': 'diario'}
    return None


def falar_repeticao(r):
    if not r:
        return ''
    if r['tipo'] == 'diario':
        return 'todo dia'
    if r['tipo'] == 'uteis':
        return 'nos dias úteis'
    return 'toda ' + _NOMES_DIA[r['dia']].replace('-feira', '')


def proxima_ocorrencia(quando, repete, depois_de):
    """Primeira ocorrência de uma repetição depois de `depois_de` (a partir de `quando`). Pula as que passaram (PC desligado)."""
    q = quando
    for _ in range(800):
        if q > depois_de:
            return q
        if repete['tipo'] == 'semanal':
            q += dt.timedelta(days=7)
        else:
            q += dt.timedelta(days=1)
            while repete['tipo'] == 'uteis' and q.weekday() >= 5:
                q += dt.timedelta(days=1)
    return q


def adicionar(texto, quando, agora=None, repete=None):
    """Grava um lembrete. `quando` = datetime. `repete` = interpretar_repeticao(...) ou None. Devolve o item. Texto limpo, até 300 caracteres."""
    texto = re.sub(r'\s+', ' ', str(texto or '')).strip()[:300]
    if not texto:
        raise ValueError('lembrete sem texto')
    with _TRAVA:
        itens = _ler()
        novo = {'id': (max([i.get('id', 0) for i in itens if isinstance(i, dict)] or [0]) + 1), 'texto': texto,
                'quando': quando.strftime('%Y-%m-%dT%H:%M'), 'avisado': False, 'criado': (agora or dt.datetime.now()).strftime('%Y-%m-%dT%H:%M')}
        if isinstance(repete, dict) and repete.get('tipo') in ('diario', 'uteis', 'semanal'):
            novo['repete'] = repete
        itens.append(novo)
        if len(itens) > _MAX:
            feitos = [i for i in itens if i.get('avisado')]
            for f in feitos[:len(itens) - _MAX]:
                itens.remove(f)
            itens = itens[-_MAX:]
        _gravar(itens)
        return novo


def pendentes(limite=5, agora=None):
    """Próximos lembretes ainda não avisados, do mais cedo para o mais tarde."""
    with _TRAVA:
        p = [i for i in _ler() if isinstance(i, dict) and not i.get('avisado') and i.get('quando')]
    p.sort(key=lambda i: i['quando'])
    return p[:max(1, int(limite))]


def vencidos(agora=None, marcar=True, limite=None):
    """Lembretes cuja hora chegou e ainda não foram falados. Com marcar=True o lembrete único vira "avisado" (fala uma vez só) e o que se repete
    é empurrado para a próxima ocorrência (falha uma vez e pula as que passaram com o PC desligado). Guarda `avisado_em` para a soneca."""
    agora_dt = (agora or dt.datetime.now())
    agora_s = agora_dt.strftime('%Y-%m-%dT%H:%M')
    with _TRAVA:
        itens = _ler()
        selecionados = sorted((i for i in itens if isinstance(i, dict) and not i.get('avisado') and str(i.get('quando', '9')) <= agora_s), key=lambda i: i['quando'])
        if limite is not None:
            selecionados = selecionados[:max(0, int(limite))]
        saiu = [dict(i) for i in selecionados]
        if saiu and marcar:
            for i in selecionados:
                i['avisado_em'] = agora_s
                r = i.get('repete')
                if isinstance(r, dict) and r.get('tipo') in ('diario', 'uteis', 'semanal'):
                    try:
                        i['quando'] = proxima_ocorrencia(dt.datetime.strptime(i['quando'], '%Y-%m-%dT%H:%M'), r, agora_dt).strftime('%Y-%m-%dT%H:%M')
                    except (ValueError, KeyError):
                        i['avisado'] = True
                else:
                    i['avisado'] = True
            _gravar(itens)
    saiu.sort(key=lambda i: i['quando'])
    return saiu


def adiar_ultimo(minutos, agora=None):
    """Soneca: recria como lembrete ÚNICO, daqui a `minutos`, o último lembrete que foi falado (o mais recente em `avisado_em`). None se não houver."""
    minutos = max(1, min(int(minutos), 60 * 24 * 14))
    agora = (agora or dt.datetime.now()).replace(second=0, microsecond=0)
    with _TRAVA:
        falados = [i for i in _ler() if isinstance(i, dict) and i.get('avisado_em')]
    if not falados:
        return None
    ultimo = max(falados, key=lambda i: (i['avisado_em'], i.get('id', 0)))
    return adicionar(ultimo['texto'], agora + dt.timedelta(minutes=minutos), agora)


def cancelar_lembretes(palavras):
    """Apaga os lembretes ainda pendentes cujo texto tem TODAS as `palavras` (lista de palavras de 3+ letras, sem acento). Devolve quantos."""
    alvo = [w for w in (palavras or []) if len(w) >= 3]
    if not alvo:
        return 0
    with _TRAVA:
        itens = _ler()
        ficam, saem = [], 0
        for i in itens:
            if isinstance(i, dict) and not i.get('avisado') and all(w in _n(i.get('texto', '')) for w in alvo):
                saem += 1
            else:
                ficam.append(i)
        if saem:
            _gravar(ficam)
    return saem
