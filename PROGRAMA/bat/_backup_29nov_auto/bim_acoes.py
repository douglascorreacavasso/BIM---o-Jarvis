# -*- coding: utf-8 -*-
r"""bim_acoes.py — o BIM AGE no computador a partir da voz (Claude, 22/11/2026 e 25/11/2026).

Revisão de arquitetura (22/11): os sistemas dos vídeos 326/314 fazem tarefas; o BIM já tinha as peças na ponte
(listar pasta, ler texto/PDF/Word/Excel) mas a conversa por voz não chamava nenhuma.
Padrão do vídeo 441: o modelo só ESCOLHE entre decisões definidas; o código confere e executa.

1ª leva (22/11): ações que só LEEM (nenhuma muda nada no computador):
  hora_e_data            diz a hora e o dia (sem modelo)
  listar_pasta           diz o que há numa das pastas conhecidas
  ler_arquivo            acha o arquivo pelo nome falado, lê (texto, PDF, Word, Excel) e entrega o conteúdo ao maestro
Pastas conhecidas (o doug fala o nome; o código nunca aceita caminho vindo do modelo): Downloads, Documentos,
Área de Trabalho, a pasta de relatórios e o workspace do BIM.

2ª leva (25/11): ações que ESCREVEM ou RODAM algo, SEMPRE com "sim" falado antes:
  criar_arquivo          cria um arquivo NOVO de texto/código no workspace do BIM (nunca sobrescreve, nunca fora do workspace)
  anotar                 acrescenta uma anotação (com data) em workspace\notas_e_lembretes.md
  rodar_script           roda um .py do workspace (30 s no máximo; recusa os que apagam, usam rede ou chamam o sistema;
                         a revisão é por palavras e NÃO é garantia: o BIM avisa isso na pergunta)
O pedido vira um PLANO guardado na memória do programa (2 minutos). O BIM descreve o plano em voz alta e pergunta;
só o "sim" falado (conferido por CÓDIGO, nunca pelo modelo) executa exatamente o plano guardado. "Não", silêncio
ou outro assunto cancelam. O modelo só ESCOLHE a ação e redige o texto; o caminho e a execução são decididos pelo código.

Correções da 1ª leva achadas no teste de 22/11 (5 de 9): "abre a lista de compras" não era reconhecido (faltava uma palavra
de "coisa"); "que dia vence?" respondia a hora; o casamento de nome usava palavras como "de" e abria o arquivo errado em
vez de dizer "não achei"; o modelo trocava os números do arquivo ao falar.
"""
import datetime
import json
import os
import re
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.request

import bim_maestro

_CASA = os.path.expanduser('~')
_WORKSPACE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'workspace')
PASTAS = {      # como o doug chama -> caminho de verdade (BIM_ACOES_PASTAS = JSON para os testes)
    'downloads': os.path.join(_CASA, 'Downloads'),
    'documentos': os.path.join(_CASA, 'Documents'),
    'area_de_trabalho': os.path.join(_CASA, 'Desktop'),
    'relatorios': os.path.join(_CASA, 'Downloads', 'RELATORIOS_SAIDA_CLAUDE_douglas.cavasso'),
    'workspace': _WORKSPACE,
}
if os.environ.get('BIM_ACOES_PASTAS'):
    try:
        PASTAS = {str(k): str(v) for k, v in json.loads(os.environ['BIM_ACOES_PASTAS']).items()}
    except ValueError:
        pass
# 2ª leva: o ÚNICO lugar onde o BIM escreve ou roda algo. Nos testes: BIM_ACOES_ESCRITA aponta para uma pasta temporária.
ESCRITA = os.path.abspath(os.environ.get('BIM_ACOES_ESCRITA') or _WORKSPACE)
NOTAS = 'notas_e_lembretes.md'
_EXT_CRIAR = ('.txt', '.md', '.csv', '.json', '.py', '.html', '.js')
_MAX_CRIAR = 20000          # caracteres de um arquivo criado
_MAX_NOTA = 600
_TTL = float(os.environ.get('BIM_ACOES_TTL') or 120)      # segundos que o BIM espera o "sim"
_TEMPO_SCRIPT = float(os.environ.get('BIM_ACOES_TEMPO_SCRIPT') or 30)
_LEGIVEIS = ('.txt', '.md', '.pdf', '.docx', '.xlsx', '.xlsm', '.csv', '.json', '.py', '.js', '.html', '.log', '.rtf')
_MAX_ITENS = 20000        # leitura paginada: para de varrer a pasta aqui
_MAX_TEXTO = 3000         # o que do arquivo entra no contexto do modelo

# palavras (sem acento) que marcam o pedido. LEITURA: verbo + "coisa", ou verbo forte sozinho (o modelo decide se é ação).
_VERBOS = ('le', 'leia', 'ler', 'abre', 'abra', 'abrir', 'lista', 'liste', 'listar', 'mostra', 'mostre', 'resume', 'resuma',
           'resumir', 'procura', 'procure', 'acha', 'ache')
_FORTES_LEITURA = ('le', 'leia', 'abre', 'abra', 'resume', 'resuma')
_COISAS = ('arquivo', 'arquivos', 'pasta', 'documento', 'documentos', 'planilha', 'pdf', 'relatorio', 'relatorios',
           'downloads', 'workspace', 'lista', 'texto', 'nota', 'notas')
_VERBOS_ESCRITA = ('cria', 'crie', 'criar', 'escreve', 'escreva', 'escrever', 'salva', 'salve', 'salvar', 'anota', 'anote', 'anotar',
                   'roda', 'rode', 'rodar', 'executa', 'execute', 'executar')
_COISAS_ESCRITA = ('arquivo', 'arquivos', 'texto', 'nota', 'notas', 'lista', 'script', 'programa', 'planilha', 'documento',
                   'lembrete', 'rascunho', 'markdown', 'csv', 'py', 'codigo')
_SOZINHOS_ESCRITA = ('anota', 'anote', 'anotar')           # "anota que amanhã..." não precisa de "coisa"
_HORA = re.compile(r'\bque (horas?)\b|\bhoras? s[ãa]o\b|\bque dia (é|e) hoje\b|\bdia (é|e) hoje\b|\bdata de hoje\b'
                   r'|\bque dia da semana\b|\bem que dia (estamos|a gente est[aá])\b', re.I)
_LEMBRAR = re.compile(r'\bme (lembra|lembre)\b', re.I)
_AGENDA_VER = re.compile(r'\b(minha agenda|meus lembretes|meus compromissos|o que (eu )?tenho (hoje|amanh[ãa]|na agenda|marcado|agendado)|'
                         r'tenho (algum|algo|compromisso|lembrete)|quais (s[ãa]o )?(os )?(meus )?(lembretes|compromissos)|'
                         r'o que (est[áa] )?(na )?agenda)\b', re.I)
_VERBOS_AGENDAR = ('agenda', 'agende', 'agendar', 'marca', 'marque', 'marcar')
try:                       # 26/11: agenda e lembretes falados (bim_agenda.py); sem ela o resto das ações continua igual
    import bim_agenda
except Exception:          # pragma: no cover
    bim_agenda = None


def _quando(t):
    try:
        return bim_agenda.interpretar_quando(t) if bim_agenda else None
    except Exception:
        return None
_DIAS = ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo']
_MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
_PARADAS = set('de da do das dos a o as os e em no na nos nas um uma uns umas para pra por com sem que se meu minha meus minhas '
               'seu sua ao aos aquele aquela este esta esse essa arquivo arquivos documento pasta planilha texto pdf'.split())

_PENDENTE = None            # plano que espera o "sim" falado (um só: o BIM tem um doug)
_TRAVA = threading.Lock()


def _norm(t):
    t = unicodedata.normalize('NFD', str(t or '').lower())
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()


def e_pedido_de_acao(texto):
    t = str(texto or '').lower()
    if not t.strip() or len(t) > 400:
        return False
    if _HORA.search(t) or _LEMBRAR.search(t) or _AGENDA_VER.search(t):
        return True
    pal = set(_norm(t).split())
    if pal & set(_VERBOS_AGENDAR) and _quando(t) is not None:       # "marca amanhã às 9 reunião", "agenda dia 10 às 14h dentista"
        return True
    if pal & set(_VERBOS_ESCRITA):
        return bool(pal & set(_COISAS_ESCRITA)) or bool(pal & set(_SOZINHOS_ESCRITA))
    if pal & set(_FORTES_LEITURA):
        return True
    return bool(pal & set(_VERBOS)) and bool(pal & set(_COISAS))


def _fala(texto, palavra, tom='calmo'):
    vel, temp = bim_maestro.TONS[tom]
    return {'fala': bim_maestro._limpar_fala(texto), 'palavra': palavra, 'tom': tom, 'velocidade': vel, 'temperatura': temp,
            'imagens': [], 'cartao': {'titulo': '', 'texto': ''}}


def _varrer(raiz, fundo=3):
    """Arquivos legíveis da pasta, até `fundo` níveis, parando em _MAX_ITENS (os.scandir: não carrega a lista inteira)."""
    vistos, pilha = 0, [(raiz, 0)]
    while pilha:
        pasta, nivel = pilha.pop()
        try:
            with os.scandir(pasta) as it:
                for e in it:
                    vistos += 1
                    if vistos > _MAX_ITENS:
                        return
                    try:
                        if e.is_dir(follow_symlinks=False):
                            if nivel < fundo and not e.name.startswith(('.', '$')) and e.name not in ('node_modules', '__pycache__', 'venv', '.venv'):
                                pilha.append((e.path, nivel + 1))
                        elif e.name.lower().endswith(_LEGIVEIS):
                            yield e.path, e.stat().st_mtime
                    except OSError:
                        continue
        except OSError:
            continue


def _palavras_do_nome(t):
    return [p for p in _norm(t).split() if p not in _PARADAS and len(p) > 1]


def achar(pasta, nome, k=3, so_ext=None):
    """Os k arquivos da pasta conhecida cujo nome mais bate com o que o doug falou (palavras do nome; desempate: mais novo).
    Palavras como "de", "do", "arquivo" não contam. Só devolve quem bate com pelo menos metade das palavras que ele falou."""
    raiz = PASTAS.get(pasta)
    alvo = set(_palavras_do_nome(nome))
    if not raiz or not os.path.isdir(raiz) or not alvo:
        return []
    minimo = max(1.0, len(alvo) / 2.0)
    pont = []
    for caminho, quando in _varrer(raiz):
        if so_ext and not caminho.lower().endswith(so_ext):
            continue
        base = set(_palavras_do_nome(os.path.splitext(os.path.basename(caminho))[0]))
        p = len(alvo & base) + 0.5 * sum(1 for a in alvo for b in base if a != b and len(a) >= 4 and len(b) >= 4 and (a in b or b in a))
        if p >= minimo:
            pont.append((p, quando, caminho))
    pont.sort(reverse=True)
    return [c for _, _, c in pont[:k]]


_ESQUEMA = {'type': 'object', 'properties': {
    'acao': {'type': 'string', 'enum': ['listar_pasta', 'ler_arquivo', 'criar_arquivo', 'anotar', 'rodar_script', 'nenhuma']},
    'pasta': {'type': 'string', 'enum': list(PASTAS) + ['']}, 'nome': {'type': 'string'}, 'conteudo': {'type': 'string'}},
    'required': ['acao', 'pasta', 'nome']}


def _chat(modelo, sistema, usuario, formato=None, num_predict=80, num_ctx=1024, timeout=180):
    corpo = {'model': modelo, 'stream': False, 'keep_alive': '30m', **bim_maestro.sem_pensar(modelo),
             'options': {'num_ctx': num_ctx, 'temperature': 0.0 if formato else 0.3, 'num_predict': num_predict},
             'messages': [{'role': 'system', 'content': sistema}, {'role': 'user', 'content': str(usuario)[:800]}]}
    if formato:
        corpo['format'] = formato
    q = urllib.request.Request(bim_maestro.OLLAMA + '/api/chat', data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(q, timeout=timeout) as r:
        return (json.loads(r.read().decode('utf-8')).get('message') or {}).get('content') or ''


def _decidir(texto, modelo):
    sistema = ('O Douglas pediu por voz algo sobre os arquivos dele. Responda SÓ com JSON {"acao", "pasta", "nome", "conteudo"}. '
               'acao: listar_pasta (dizer o que há numa pasta), ler_arquivo (ler ou resumir um arquivo que já existe), '
               'criar_arquivo (criar um arquivo novo, texto ou código), anotar (guardar uma anotação ou lembrete curto), '
               'rodar_script (rodar um script .py do workspace) ou nenhuma (não é nada disso). '
               'pasta: uma de %s (se ele não disse a pasta, use downloads; criar_arquivo, anotar e rodar_script usam sempre workspace). '
               'nome: as palavras do nome do arquivo ou script que ele falou, sem a palavra "arquivo" nem a extensão; vazio se for listar ou anotar. '
               'conteudo: para anotar, o texto da anotação em até 25 palavras; para "me lembra...", só O QUE lembrar (sem o dia nem a hora); vazio nos outros. '
               'Exemplos: "Abre a lista de compras do robô. Quantos servos eu preciso?" -> {"acao":"ler_arquivo","pasta":"downloads","nome":"lista de compras do robô","conteudo":""}; '
               '"Lê o relatório de vendas e diz o total" -> {"acao":"ler_arquivo","pasta":"downloads","nome":"relatório de vendas","conteudo":""}; '
               '"Anota que falta bateria" -> {"acao":"anotar","pasta":"workspace","nome":"","conteudo":"falta bateria"}; '
               '"Me lembra amanhã às 9 de comprar bateria" -> {"acao":"nenhuma","pasta":"workspace","nome":"","conteudo":"comprar bateria"}.' % ', '.join(PASTAS))
    d = json.loads(_chat(modelo, sistema, texto, formato=_ESQUEMA, num_predict=160, num_ctx=2048, timeout=240) or '{}')
    return d if isinstance(d, dict) else {}


# ----------------------------------------------------------------------------------------------------- 2ª leva: plano + "sim"
_SIM = {'sim', 'pode', 'claro', 'isso', 'confirmo', 'confirmado', 'positivo', 'vai', 'manda', 'faz', 'faca', 'ok', 'okay', 'beleza',
        'certo', 'autorizo', 'perfeito', 'exato', 'combinado', 'fechado'}
_NAO = {'nao', 'nunca', 'cancela', 'cancelar', 'cancele', 'para', 'pare', 'deixa', 'esquece', 'esqueca', 'negativo', 'desiste',
        'desista', 'jamais', 'nem', 'melhor', 'espera', 'espere', 'calma', 'volta'}
_ENFEITE = {'o', 'a', 'senhor', 'por', 'favor', 'mesmo', 'agora', 'bim', 'jarvis', 'obrigado', 'pode', 'fazer', 'criar', 'rodar', 'anotar',
            'isso', 'ai', 'la', 'pra', 'tudo', 'bem', 'esse', 'este', 'douglas', 'doug', 'com', 'certeza', 'sim',
            'ver', 'bala', 'em', 'frente', 'que', 'e',   # + "claro que sim", "é claro"
            'ta', 'bom', 'prosseguir', 'prossegue', 'pode', 'seguir',   # "tá bom pode", "pode prosseguir"
            'mandar'}                                                  # "pode mandar"   # 29/11 (ataques ao gerente): "manda ver", "vai em frente", "manda bala"


def classificar_resposta(texto):
    """'sim' | 'nao' | 'outra' — por CÓDIGO. Dúvida = 'outra' (nunca executa por dúvida). Qualquer palavra de recusa vence o sim."""
    # 29/11 (ataques, rodada 9): "sim?" é dúvida; "simmm"/"nãão" (letra esticada da voz) = "sim"/"não"
    if '?' in str(texto or '') and not (set(_norm(texto).split()) & _NAO):
        return 'outra'
    pal = [re.sub(r'(.)\1+', r'\1', p) if p not in _SIM and p not in _NAO and p not in _ENFEITE else p for p in _norm(texto).split()]
    if not pal or len(pal) > 7:
        return 'outra'
    if set(pal) & _NAO:
        return 'nao'
    if set(pal) & _SIM and all(p in _SIM or p in _ENFEITE for p in pal):
        return 'sim'
    return 'outra'


def aguardando(agora=None):
    """O que o BIM está esperando o doug confirmar (dict curto) ou None. Plano velho (passou _TTL) é descartado."""
    global _PENDENTE
    with _TRAVA:
        if _PENDENTE and (agora if agora is not None else time.time()) - _PENDENTE['em'] > _TTL:
            _PENDENTE = None
        return None if not _PENDENTE else {'acao': _PENDENTE['acao'], 'resumo': _PENDENTE['resumo'], 'tentativas': _PENDENTE['tentativas']}


def cancelar():
    global _PENDENTE
    with _TRAVA:
        _PENDENTE = None


def _guardar(acao, resumo, dados, pergunta, palavra):
    global _PENDENTE
    with _TRAVA:
        _PENDENTE = {'acao': acao, 'resumo': resumo, 'dados': dados, 'em': time.time(), 'tentativas': 0}
    return {'ok': True, 'feito': {'acao': acao, 'aguardando_sim': True, 'resumo': resumo}, 'falas': [_fala(pergunta, palavra, 'curioso')]}


def _nome_seguro(nome, padrao_ext='.txt'):
    """Nome de arquivo vindo do modelo -> só letras/números/espaço/_/-, sem pasta, extensão da lista, máx. 60 caracteres."""
    base = os.path.basename(str(nome or '').replace('\\', '/'))
    raiz, ext = os.path.splitext(base)
    ext = ext.lower() if ext.lower() in _EXT_CRIAR else padrao_ext
    raiz = re.sub(r'[^0-9A-Za-zÀ-ÿ _-]+', '', raiz).strip(' .-_')[:60] or 'arquivo do BIM'
    return raiz + ext


def _ext_padrao(texto):
    """Extensão quando o modelo não deu uma: pelo que o doug pediu (script/programa -> .py; planilha/csv -> .csv; senão .txt)."""
    pal = set(_norm(texto).split())
    if pal & {'script', 'python', 'py', 'programa', 'codigo'}:
        return '.py'
    if pal & {'planilha', 'csv', 'tabela'}:
        return '.csv'
    if pal & {'markdown', 'md'}:
        return '.md'
    return '.txt'


def _caminho_livre(nome):
    """Caminho novo dentro de ESCRITA que não existe ainda ('nome (2).txt' se já existe). None se sair da pasta."""
    os.makedirs(ESCRITA, exist_ok=True)
    raiz, ext = os.path.splitext(nome)
    for i in range(1, 100):
        c = os.path.abspath(os.path.join(ESCRITA, nome if i == 1 else '%s (%d)%s' % (raiz, i, ext)))
        if os.path.dirname(c) != ESCRITA:
            return None
        if not os.path.exists(c):
            return c
    return None


def _limpar_conteudo(txt):
    txt = str(txt or '').replace('\r\n', '\n').strip()
    m = re.match(r'^```[\w+-]*\n(.*?)\n?```\s*$', txt, re.S)        # o modelo gosta de cercar o código
    if m:
        txt = m.group(1)
    return txt.strip('\n')[:_MAX_CRIAR]


def _redigir(pedido, nome, modelo):
    sistema = ('Você escreve o CONTEÚDO de um arquivo novo chamado "%s", a pedido do Douglas. Responda SÓ com o conteúdo do arquivo, '
               'sem explicação, sem título extra e sem cercas de código. Português do Brasil. Curto e direto.' % nome)
    return _limpar_conteudo(_chat(modelo, sistema, pedido, num_predict=700, num_ctx=2048, timeout=300))


_PERIGOSO_NOMES = re.compile(r'\b(shutil|subprocess|socket|urllib|requests|httpx|aiohttp|ftplib|smtplib|telnetlib|paramiko|ctypes|winreg|msvcrt|'
                             r'importlib|pickle|marshal|webbrowser|pyautogui|keyboard|pynput|http\.client|multiprocessing)\b', re.I)
_PERIGOSO_CHAMADAS = re.compile(r'(\bos\s*\.\s*(remove|unlink|rmdir|removedirs|system|popen|rename|replace|startfile|kill|chmod|chown|spawn\w*|exec\w*)\b'
                                r'|\.\s*(unlink|rmdir|rmtree|removedirs|startfile|popen|terminate)\s*\('
                                r'|\b(eval|exec|compile|__import__|getattr|setattr|globals|breakpoint)\s*\('
                                r'|\bfrom\s+os\s+import\b|\bimport\s+os\s+as\b|\b__builtins__\b)', re.I)


def revisar_script(caminho):
    """(ok, motivo). Revisão por palavras: recusa o que apaga, usa rede, chama o sistema ou lê o teclado. NÃO é garantia."""
    try:
        if os.path.getsize(caminho) > 60000:
            return False, 'o script é grande demais para eu conferir'
        with open(caminho, 'r', encoding='utf-8', errors='replace') as fh:
            src = fh.read()
    except OSError:
        return False, 'não consegui ler o script'
    achou = sorted({re.sub(r'\s+', '', m.group(1)).rstrip('(') for m in list(_PERIGOSO_NOMES.finditer(src)) + list(_PERIGOSO_CHAMADAS.finditer(src))})
    if achou:
        return False, 'ele usa %s' % ', '.join(achou[:4])
    return True, ''


def _texto_do_lembrete(texto, conteudo):
    """O que lembrar: o que o modelo achou; se veio vazio, a frase do doug sem "me lembra de"."""
    c = re.sub(r'\s+', ' ', str(conteudo or '')).strip(' .')
    if c:
        return c[:_MAX_NOTA]
    c = re.sub(r'^.*?\b(?:me lembra|me lembre|agenda|agende|marca|marque)\b\s*(?:de|que|para|pra)?\s*', '', str(texto or ''), flags=re.I)
    for padrao in (r'\b(?:daqui|em|dentro) (?:a |de )?(?:meia hora|\w+ (?:minutos?|horas?|dias?))\b',
                   r'\bdepois de amanh[ãa]\b', r'\bamanh[ãa]\b', r'\bhoje\b', r'\b(?:na|no|para a|para o)? ?(?:segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)(?:-feira)?\b',
                   r'\b[àa]s? \d{1,2}(?:\s*(?:h|:)\s*\d{0,2}|\s*horas?)?(?: da (?:manh[ãa]|tarde|noite|madrugada))?\b', r'\bao? meio[- ]dia\b', r'\b[àa] meia[- ]noite\b',
                   r'\bdia \d{1,2}(?: de [a-zç]+)?\b', r'\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b', r'\b(?:de|da|à|a) (?:manh[ãa]|tarde|noite)\b'):
        c = re.sub(padrao, ' ', c, flags=re.I)
    c = re.sub(r'^\s*(?:de|que|para|pra)\s+', '', re.sub(r'\s+', ' ', c).strip(' .,'), flags=re.I)
    return c.strip(' .,')[:_MAX_NOTA]


def _planejar_agenda(texto, conteudo, quando):
    """Plano de um lembrete com data e hora (o CÓDIGO entendeu o `quando`; o modelo só deu o texto). Nada é gravado aqui."""
    lembrete = _texto_do_lembrete(texto, conteudo)
    if not lembrete:
        return {'ok': True, 'feito': {'acao': 'agendar'}, 'falas': [_fala('Não entendi do que lembrar. Diga de novo.', 'LEMBRAR', 'curioso')]}
    falado = bim_agenda.falar_quando(quando)
    return _guardar('agendar', '%s: %s' % (falado, lembrete), {'texto': lembrete, 'quando': quando.strftime('%Y-%m-%dT%H:%M')},
                    'Vou te lembrar %s: %s. Posso? Diga sim ou não.' % (falado, lembrete[:140]), 'AGENDAR')


def _planejar(acao, texto, pasta, nome, conteudo, modelo, extrair):
    """Monta o PLANO de uma ação que escreve/roda e devolve a pergunta falada. Nada é gravado aqui."""
    if acao == 'anotar':
        nota = re.sub(r'\s+', ' ', str(conteudo or '').strip())[:_MAX_NOTA].rstrip(' .')
        if not nota:
            return {'ok': True, 'feito': {'acao': acao}, 'falas': [_fala('Não entendi o que anotar. Diga de novo, começando com anota.', 'ANOTAR')]}
        return _guardar('anotar', nota, {'nota': nota},
                        'Vou anotar no meu caderno: %s. Posso? Diga sim ou não.' % nota[:160], 'ANOTAR')
    if acao == 'criar_arquivo':
        nome_ar = _nome_seguro(nome, _ext_padrao(texto))
        destino = _caminho_livre(nome_ar)
        if not destino:
            return {'ok': True, 'feito': {'acao': acao}, 'falas': [_fala('Não consegui um nome livre para esse arquivo. Escolha outro nome.', 'NOME')]}
        corpo = _redigir(texto, os.path.basename(destino), modelo)
        if not corpo.strip():
            return {'ok': True, 'feito': {'acao': acao}, 'falas': [_fala('Não consegui escrever o conteúdo agora. Peça de novo daqui a pouco.', 'VAZIO')]}
        linhas = len([l for l in corpo.split('\n') if l.strip()])
        return _guardar('criar_arquivo', '%s (%d linhas)' % (os.path.basename(destino), linhas), {'destino': destino, 'conteudo': corpo},
                        'Vou criar o arquivo %s no workspace do BIM, com %d linhas. Posso? Diga sim ou não.' % (os.path.basename(destino), linhas), 'CRIAR')
    # rodar_script
    achados = achar('workspace', nome, k=3, so_ext='.py') if 'workspace' in PASTAS else []
    achados = [c for c in achados if os.path.dirname(os.path.abspath(c)).startswith(ESCRITA)]
    if not achados:
        return {'ok': True, 'feito': {'acao': acao, 'nome': nome}, 'falas': [_fala('Não achei esse script no workspace do BIM. Diga o nome dele de outro jeito.', 'SCRIPT')]}
    caminho = os.path.abspath(achados[0])
    ok, motivo = revisar_script(caminho)
    base = os.path.basename(caminho)
    if not ok:
        return {'ok': True, 'feito': {'acao': acao, 'arquivo': caminho, 'recusado': motivo},
                'falas': [_fala('Não vou rodar %s por voz: %s. Rode você mesmo, se confia nele.' % (base, motivo), 'RECUSEI', 'grave')]}
    return _guardar('rodar_script', base, {'caminho': caminho},
                    'Vou rodar o script %s do workspace, por no máximo %d segundos. Conferi por palavras que ele não apaga nem usa a rede, '
                    'mas isso não é garantia. Posso? Diga sim ou não.' % (base, int(_TEMPO_SCRIPT)), 'RODAR')


def _executar(p):
    a, d = p['acao'], p['dados']
    if a == 'anotar':
        os.makedirs(ESCRITA, exist_ok=True)
        c = os.path.join(ESCRITA, NOTAS)
        novo = not os.path.exists(c)
        with open(c, 'a', encoding='utf-8') as fh:
            if novo:
                fh.write('# Notas e lembretes do BIM\n\n')
            fh.write('- %s: %s\n' % (time.strftime('%d/%m/%Y %H:%M'), d['nota']))
        return {'ok': True, 'feito': {'acao': a, 'arquivo': c}, 'falas': [_fala('Anotei no meu caderno de notas e lembretes.', 'ANOTEI')]}
    if a == 'agendar':
        quando = datetime.datetime.strptime(d['quando'], '%Y-%m-%dT%H:%M')
        if quando <= datetime.datetime.now():
            return {'ok': True, 'feito': {'acao': a}, 'falas': [_fala('Essa hora já passou enquanto eu esperava o sim. Peça de novo.', 'PASSOU', 'grave')]}
        item = bim_agenda.adicionar(d['texto'], quando)
        return {'ok': True, 'feito': {'acao': a, 'id': item['id'], 'quando': item['quando']},
                'falas': [_fala('Combinado. Eu aviso %s.' % bim_agenda.falar_quando(quando), 'AGENDEI')]}
    if a == 'criar_arquivo':
        destino = d['destino']
        if os.path.dirname(os.path.abspath(destino)) != ESCRITA or os.path.exists(destino):
            return {'ok': True, 'feito': {'acao': a}, 'falas': [_fala('Esse arquivo já existe agora, então não criei nada. Peça de novo.', 'EXISTE')]}
        os.makedirs(ESCRITA, exist_ok=True)
        with open(destino, 'x', encoding='utf-8', newline='\n') as fh:
            fh.write(d['conteudo'] + '\n')
        return {'ok': True, 'feito': {'acao': a, 'arquivo': destino, 'caracteres': len(d['conteudo'])},
                'falas': [_fala('Criei o arquivo %s no workspace do BIM.' % os.path.basename(destino), 'CRIEI')]}
    if a == 'rodar_script':
        caminho = d['caminho']
        ok, motivo = revisar_script(caminho)                     # confere de novo: o arquivo pode ter mudado entre a pergunta e o sim
        if not ok or os.path.dirname(os.path.abspath(caminho)) != ESCRITA:
            return {'ok': True, 'feito': {'acao': a, 'recusado': motivo or 'fora do workspace'},
                    'falas': [_fala('Mudou algo no script depois que perguntei, então não rodei. %s.' % (motivo or ''), 'RECUSEI', 'grave')]}
        env = {k: v for k, v in os.environ.items() if k.upper() in ('PATH', 'SYSTEMROOT', 'TEMP', 'TMP', 'COMSPEC', 'PATHEXT', 'WINDIR')}
        env['PYTHONIOENCODING'] = 'utf-8'
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, '-I', '-X', 'utf8', caminho], cwd=ESCRITA, env=env, capture_output=True,
                               timeout=_TEMPO_SCRIPT, stdin=subprocess.DEVNULL)
            saida = r.stdout.decode('utf-8', 'replace').strip()
            erro = r.stderr.decode('utf-8', 'replace').strip()
            cod = r.returncode
        except subprocess.TimeoutExpired:
            return {'ok': True, 'feito': {'acao': a, 'arquivo': caminho, 'estourou': True},
                    'falas': [_fala('O script passou de %d segundos e eu parei ele.' % int(_TEMPO_SCRIPT), 'PAREI', 'grave')]}
        seg = round(time.time() - t0, 1)
        base = os.path.basename(caminho)
        if cod != 0:
            ult = (erro.splitlines() or ['sem mensagem'])[-1][:200]
            return {'ok': True, 'feito': {'acao': a, 'arquivo': caminho, 'codigo': cod, 'segundos': seg},
                    'falas': [_fala('O script %s deu erro. A última linha diz: %s.' % (base, ult), 'ERRO', 'grave')]}
        resumo = re.sub(r'\s+', ' ', saida)[:300] or 'sem nada para mostrar'
        return {'ok': True, 'feito': {'acao': a, 'arquivo': caminho, 'codigo': 0, 'segundos': seg},
                'falas': [_fala('O script %s terminou em %s segundos. Saída: %s' % (base, seg, resumo), 'RODEI')]}
    return {'ok': False, 'erro': 'ação guardada desconhecida'}


def responder_confirmacao(texto, agora=None):
    """Chamada ANTES de tudo quando `aguardando()` não é None. Devolve o resultado como `fazer` (falas) ou None quando o doug
    mudou de assunto (o plano é descartado e a conversa segue normal)."""
    global _PENDENTE
    if not aguardando(agora):
        return None
    c = classificar_resposta(texto)
    with _TRAVA:
        p = _PENDENTE
        if p is None:
            return None
        if c == 'sim':
            _PENDENTE = None
        elif c == 'nao':
            _PENDENTE = None
        elif len(_norm(texto).split()) > 7 or e_pedido_de_acao(texto) or p['tentativas'] >= 1:   # outro assunto/novo pedido, ou 2ª resposta sem sim nem não: descarta
            _PENDENTE = None
            if len(_norm(texto).split()) > 7 or e_pedido_de_acao(texto):
                return None
            return {'ok': True, 'feito': {'acao': p['acao'], 'cancelado': True}, 'falas': [_fala('Sem um sim claro eu não faço. Cancelei.', 'CANCELEI')]}
        else:
            p['tentativas'] += 1
            return {'ok': True, 'feito': {'acao': p['acao'], 'aguardando_sim': True},
                    'falas': [_fala('Não entendi. Diga só sim para eu fazer, ou não para cancelar.', 'SIM OU NÃO', 'curioso')]}
    if c == 'nao':
        return {'ok': True, 'feito': {'acao': p['acao'], 'cancelado': True}, 'falas': [_fala('Tudo bem, não fiz nada.', 'CANCELEI')]}
    try:
        r = _executar(p)
    except Exception as e:
        return {'ok': True, 'feito': {'acao': p['acao'], 'erro': str(e)[:120]}, 'falas': [_fala('Não consegui fazer. O erro foi: %s.' % str(e)[:120], 'ERRO', 'grave')]}
    r.setdefault('feito', {})['confirmado_por_voz'] = True
    return r


# ----------------------------------------------------------------------------------------------------- fazer (decide e atende)
def fazer(texto, modelo=None, extrair=None):
    """Atende um pedido de ação. Devolve um destes:
       {'ok': True, 'falas': [...]}                      -> o BIM já tem o que dizer (hora, lista, não achei, pergunta do "sim")
       {'ok': True, 'contexto': str, 'feito': {...}}     -> conteúdo lido: o maestro responde ao doug com ele
       {'ok': False, 'erro': ...}                        -> segue como conversa comum
    `extrair` = função da ponte (BIM_bridge.extrair) que lê texto/PDF/Word/Excel; sem ela só lê texto simples.
    Ações que escrevem ou rodam só montam o PLANO aqui e perguntam; quem executa é `responder_confirmacao`."""
    t = str(texto or '')
    if _HORA.search(t):
        a = time.localtime()
        return {'ok': True, 'feito': {'acao': 'hora_e_data'},
                'falas': [_fala('São %d horas e %d minutos de %s, %d de %s.' % (a.tm_hour, a.tm_min, _DIAS[a.tm_wday], a.tm_mday, _MESES[a.tm_mon - 1]),
                                'AGORA')]}
    if bim_agenda and _AGENDA_VER.search(t):                    # "o que tenho na agenda?": só lê, sem modelo
        p = bim_agenda.pendentes(5)
        if not p:
            return {'ok': True, 'feito': {'acao': 'ver_agenda', 'quantos': 0}, 'falas': [_fala('Sua agenda está vazia. Não há lembretes pendentes.', 'VAZIA')]}
        agora = datetime.datetime.now()
        itens = '; '.join('%s: %s' % (bim_agenda.falar_quando(datetime.datetime.strptime(i['quando'], '%Y-%m-%dT%H:%M'), agora), i['texto'][:80]) for i in p[:4])
        return {'ok': True, 'feito': {'acao': 'ver_agenda', 'quantos': len(p)},
                'falas': [_fala('Você tem %d lembrete%s. Os próximos: %s.' % (len(p), '' if len(p) == 1 else 's', itens), 'AGENDA')]}
    quando = _quando(t) if (_LEMBRAR.search(t) or any(p in _VERBOS_AGENDAR for p in _norm(t).split())) else None
    if bim_agenda and (_LEMBRAR.search(t) or quando is not None) and (quando is not None or _LEMBRAR.search(t)):
        if quando is None:                                      # "me lembra de X" sem dia nem hora (ou hora que já passou)
            return {'ok': True, 'feito': {'acao': 'agendar', 'sem_quando': True},
                    'falas': [_fala('Não entendi quando. Diga o dia e a hora, por exemplo: me lembra amanhã às 9 de comprar bateria. Se a hora já passou, escolha outra.', 'QUANDO', 'curioso')]}
    modelo = modelo or bim_maestro.modelo_disponivel()
    if not modelo:
        return {'ok': False, 'erro': 'nenhum modelo local disponível no Ollama'}
    if quando is not None:
        try:
            d = _decidir(t, modelo)
        except Exception:
            d = {}
        return _planejar_agenda(t, str(d.get('conteudo') or ''), quando)
    try:
        d = _decidir(t, modelo)
    except Exception as e:
        return {'ok': False, 'erro': 'o modelo não respondeu ao pedido de ação: ' + str(e)[:150]}
    acao, pasta, nome = d.get('acao'), d.get('pasta') or 'downloads', str(d.get('nome') or '')[:120]
    if acao in ('criar_arquivo', 'anotar', 'rodar_script'):
        try:
            return _planejar(acao, t, pasta, nome, str(d.get('conteudo') or ''), modelo, extrair)
        except Exception as e:
            return {'ok': False, 'erro': 'não consegui montar o plano: ' + str(e)[:150]}
    if acao not in ('listar_pasta', 'ler_arquivo') or pasta not in PASTAS:
        return {'ok': False, 'erro': 'não é uma ação que eu saiba fazer'}
    raiz = PASTAS[pasta]
    rotulo = pasta.replace('_', ' ')
    if not os.path.isdir(raiz):
        return {'ok': True, 'feito': {'acao': acao, 'pasta': pasta}, 'falas': [_fala('Não encontrei a pasta %s neste computador.' % rotulo, 'PASTA')]}
    if acao == 'listar_pasta':
        novos = sorted(_varrer(raiz, fundo=0), key=lambda x: x[1], reverse=True)[:5]
        if not novos:
            return {'ok': True, 'feito': {'acao': acao, 'pasta': pasta}, 'falas': [_fala('Não há arquivos que eu saiba ler na pasta %s.' % rotulo, 'VAZIA')]}
        nomes = ', '.join(os.path.splitext(os.path.basename(c))[0][:50] for c, _ in novos)
        return {'ok': True, 'feito': {'acao': acao, 'pasta': pasta, 'quantos': len(novos)},
                'falas': [_fala('Os mais recentes em %s são: %s.' % (rotulo, nomes), 'RECENTES')]}
    achados = achar(pasta, nome)
    if not achados:
        return {'ok': True, 'feito': {'acao': acao, 'pasta': pasta, 'nome': nome},
                'falas': [_fala('Não achei nenhum arquivo com esse nome em %s. Diga o nome de outro jeito ou a pasta.' % rotulo, 'NOME')]}
    caminho = achados[0]
    try:
        if extrair:
            txt, cortado = extrair(caminho, 200000, False)       # sem OCR aqui (OCR é lento e usa a placa)
        else:
            with open(caminho, 'r', encoding='utf-8', errors='replace') as fh:
                txt, cortado = fh.read(200000), False
    except Exception:
        txt, cortado = None, False
    base = os.path.basename(caminho)
    if not txt or not str(txt).strip():
        return {'ok': True, 'feito': {'acao': acao, 'arquivo': caminho}, 'falas': [_fala('Achei o arquivo %s, mas não consegui ler o conteúdo dele.' % base[:60], 'ARQUIVO')]}
    txt = re.sub(r'[ \t]+', ' ', str(txt)).strip()
    return {'ok': True, 'feito': {'acao': acao, 'arquivo': caminho, 'outros': achados[1:], 'caracteres': len(txt)},
            'contexto': ('\n\nAÇÃO FEITA: você leu o arquivo "%s" da pasta %s a pedido do Douglas. Responda ao que ele pediu usando SÓ o '
                         'conteúdo abaixo; diga o nome do arquivo que leu; se a resposta não estiver nele, diga que não está. '
                         'Repita números, valores e datas EXATAMENTE como estão no arquivo (não arredonde, não troque, não some de cabeça). '
                         'Conteúdo%s:\n%s' % (base[:80], rotulo, ' (só o começo)' if cortado or len(txt) > _MAX_TEXTO else '', txt[:_MAX_TEXTO]))}
