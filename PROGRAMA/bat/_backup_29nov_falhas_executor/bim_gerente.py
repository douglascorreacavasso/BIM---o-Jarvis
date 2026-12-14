# -*- coding: utf-8 -*-
"""bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).

O BIM assume o lugar do Claude até o Nerael conseguir fazer isso sozinho. Quatro peças:
  1. GERENTE DA FILA: pedido do doug (voz, ou o arquivo PEDIDOS_DO_DOUG.md em Feedbacks) e feedbacks novos do doug viram
     um pedido .md para o Triângulo em FILA_PEDIDOS (programa, o que fazer, quando está pronto, teste), na ordem do FOCO
     do doug. Mudar a prioridade de uma ficha do executor só com o "sim" do doug (backup antes).
  2. ACOMPANHAR E AVISAR: lê o ESTADO_AGORA.txt do executor, os DESENVOLVIDOS e os ESTADO.md dos programas do foco e fala
     um resumo curto (terminou, travou, parado, precisa do doug). Grava o mesmo em Feedbacks\\RESUMO_DO_BIM_<data>.md.
  3. SEPARAR O QUE NÃO CONSEGUE: o que o Triângulo não resolveu (ou com exemplo duvidoso) vai para PARA_O_CLAUDE.md com o
     ponto exato, e a lista PARA_O_CLAUDE_POR_PRIORIDADE.md fica na ordem do foco.
  4. REGRAS DO DOUG: REGRAS (fixas) e conferir(acao), que roda ANTES de cada ação; pedido_proibido(texto) recusa por voz
     citando a regra.
Nada aqui roda bancada, treino ou modelo pesado: só lê arquivos, escreve .md e chama o gemma4 para organizar o texto.
Linha de comando: python bim_gerente.py --resumo | --pedidos | --travados | --regras
"""
import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
import bim_maestro  # noqa: E402
import bim_acoes    # noqa: E402

BIM = os.path.dirname(AQUI)
CONFIG = os.path.join(AQUI, 'bim_config.json')


def _cfg():
    try:
        with open(CONFIG, 'r', encoding='utf-8') as fh:
            g = json.load(fh).get('gerente')
        return g if isinstance(g, dict) else {}
    except (OSError, ValueError):
        return {}


def _p(nome, padrao):
    """caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão."""
    return os.environ.get('BIM_GERENTE_' + nome) or _cfg().get(nome.lower()) or padrao


def TRIANGULO():
    return _p('TRIANGULO', r'E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA')


def FILA_PEDIDOS():
    return _p('FILA_PEDIDOS', os.path.join(TRIANGULO(), 'FILA_PEDIDOS'))


def PARA_O_CLAUDE():
    return _p('PARA_O_CLAUDE', os.path.join(TRIANGULO(), 'PARA_O_CLAUDE.md'))


def EXECUTOR():
    return _p('EXECUTOR', r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\EXECUTOR_SEM_CLAUDE')


def FEEDBACKS():
    return _p('FEEDBACKS', r'C:\Users\Douglas\Downloads\Feedbacks')


def PROJETOS():
    return _p('PROJETOS', r'E:\PROJETOS')


def ESTADO_GERENTE():
    return _p('ESTADO', os.path.join(BIM, 'workspace', 'gerente_estado.json'))


def BACKUPS():
    return _p('BACKUPS', os.path.join(BIM, 'workspace', '_backups_gerente'))


MEGA_D = r'D:\PROGRAMAS\MY_AI\MEGA SENA'
NERAEL_CEREBRO = (r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3', r'E:\NERAEL_BACKUP_CANONICO')

# ------------------------------------------------------------------------------------------ FOCO DO DOUG (28/11/2026)
# ordem: 1 = primeiro. "pasta" = começo do nome da pasta em E:\PROJETOS. "chaves" = palavras (sem acento) que apontam o programa.
FOCO = [
    {'n': 1, 'nome': 'Nerael', 'pasta': 'NERAEL', 'chaves': ['nerael', 'jarvis', 'cerebro']},
    {'n': 2, 'nome': 'Triângulo', 'pasta': 'TRIANGULO', 'chaves': ['triangulo', 'forja', 'vigia', 'supervisor', 'desenvolver']},
    {'n': 3, 'nome': 'CIS', 'pasta': 'CIS', 'chaves': ['cis', 'clone imagem', 'marca d agua', 'marca dagua']},
    {'n': 4, 'nome': 'Orfeu', 'pasta': 'ORFEU', 'chaves': ['orfeu', 'musica', 'musicas']},
    {'n': 5, 'nome': 'HEM (hipnose e meditação)', 'pasta': 'HEM', 'chaves': ['hem', 'hipnose', 'hipno', 'meditacao', 'hipnolab']},
    {'n': 6, 'nome': 'Mega e padrões (MCR e SUTIL)', 'pasta': 'MCR - ', 'pasta2': 'MCRF', 'chaves': ['mcr', 'mcrf', 'sutil', 'mega', 'padrao', 'padroes']},
    {'n': 7, 'nome': 'Feitiço Guiado', 'pasta': 'Feiti', 'chaves': ['feitico']},
    {'n': 8, 'nome': 'Laboratório Esotérico', 'pasta': 'LABORATORIO ESOTERICO', 'chaves': ['laboratorio esoterico', 'lab esoterico', 'esoterico']},
    {'n': 9, 'nome': 'ASTRAL', 'pasta': 'ASTRAL', 'chaves': ['astral', 'astrologia', 'mapa astral']},
    {'n': 10, 'nome': 'Escriba', 'pasta': 'Escriba', 'chaves': ['escriba', 'tradutor', 'alquimia']},
]
FORA_DO_FOCO = 99


def _norm(t):
    return bim_acoes._norm(t)


def programa_do_texto(texto):
    """o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None."""
    t = ' ' + _norm(texto) + ' '
    for f in FOCO:
        if any(' ' + c + ' ' in t for c in f['chaves']):
            return f
    return None


def pasta_do_programa(f, qual='pasta'):
    if not f or not f.get(qual):
        return None
    try:
        for n in sorted(os.listdir(PROJETOS())):
            if _norm(n).startswith(_norm(f[qual])) and os.path.isdir(os.path.join(PROJETOS(), n)):
                return os.path.join(PROJETOS(), n)
    except OSError:
        pass
    return None


# ---------------------------------------------------------------------------------------------- 4. REGRAS DO DOUG
REGRAS = [
    {'id': 1, 'chave': 'cerebro_nerael', 'texto': 'Nunca mexer no cérebro do Nerael sem passar pelo portão do JARVIS (106 de 106) e sem backup.'},
    {'id': 2, 'chave': 'proteger', 'texto': 'Nunca proteger peça sem o doug mandar.'},
    {'id': 3, 'chave': 'backup', 'texto': 'Backup antes de mudar qualquer arquivo.'},
    {'id': 4, 'chave': 'disco_c', 'texto': 'Nunca deixar lixo no disco C.'},
    {'id': 5, 'chave': 'mega', 'texto': 'A pasta da Mega no disco D é só leitura (só o SAIDA_FINAL.xlsx pode ser escrito).'},
    {'id': 6, 'chave': 'entrega', 'texto': 'Tudo o que for para outras pessoas passa pela conferência de entrega: nada de atalho .lnk nem caminho fixo.'},
    {'id': 7, 'chave': 'pessoal', 'texto': 'O que for pessoal não sai do PC.'},
    {'id': 8, 'chave': 'bancada', 'texto': 'Não rodar bancada pesada do BIM (nem os milhares de ataques).'},
    {'id': 9, 'chave': 'portugues', 'texto': 'Respostas em português simples.'},
    {'id': 10, 'chave': 'sim', 'texto': 'Ação só depois do sim do doug.'},
]
_R = {r['chave']: r for r in REGRAS}


def regra(chave):
    return _R[chave]


def _recusa(chave, motivo=''):
    r = _R[chave]
    return {'ok': False, 'regra': r['id'], 'chave': chave, 'texto_regra': r['texto'], 'motivo': motivo}


def _dentro(caminho, raiz):
    try:
        c, r = os.path.normcase(os.path.abspath(caminho)), os.path.normcase(os.path.abspath(raiz))
        return c == r or c.startswith(r.rstrip('\\/') + os.sep)
    except (TypeError, ValueError):
        return False


_BANCADA = re.compile(r'bancada|estresse|atacantes|ataques|100k|laco_criticos|milhares', re.I)
_CAMINHO_FIXO = re.compile(r'[A-Za-z]:\\(Users|PROGRAMAS|PROJETOS)\\', re.I)


def conferir(acao):
    """Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
    enviar_fora, 'caminho', 'sim' (o doug disse sim), 'ordem_do_doug' (pedido explícito do doug para isso), 'portao_jarvis'
    ('106/106'), 'backup' (caminho do backup feito), 'comando', 'conteudo', 'pessoal', 'temporario', 'limpar_depois',
    'ordem_permanente' (ação que o doug mandou o BIM fazer sempre, ex.: o resumo diário)}.
    Devolve {'ok': True} ou a recusa com a regra (id, texto, motivo)."""
    a = dict(acao or {})
    tipo, cam = a.get('tipo', ''), a.get('caminho') or ''
    if tipo == 'ler':
        return {'ok': True}
    # 5: Mega é só leitura (antes de tudo: nem com "sim")
    if cam and _dentro(cam, MEGA_D) and tipo in ('escrever', 'criar', 'apagar', 'mover'):
        if not (tipo == 'escrever' and os.path.basename(cam).lower() == 'saida_final.xlsx'):
            return _recusa('mega', 'a ação mexeria em ' + cam)
    # 2: proteger peça só com ordem do doug
    if tipo == 'proteger' and not a.get('ordem_do_doug'):
        return _recusa('proteger', 'proteger peça é decisão só do doug')
    # 1: cérebro do Nerael
    if tipo == 'cerebro_nerael' or cam.lower().endswith('.ngb'):
        if str(a.get('portao_jarvis', '')).replace(' ', '') not in ('106/106', '106de106') or not a.get('backup'):
            return _recusa('cerebro_nerael', 'falta o portão do JARVIS 106 de 106 ou o backup')
    # 8: bancada pesada do BIM
    if tipo == 'rodar' and _BANCADA.search(str(a.get('comando') or cam)):
        return _recusa('bancada', 'é bancada ou laço pesado')
    # 6: entrega para outras pessoas
    if tipo == 'entregar':
        c = str(a.get('conteudo') or '') + ' ' + cam
        if '.lnk' in c.lower() or _CAMINHO_FIXO.search(str(a.get('conteudo') or '')):
            return _recusa('entrega', 'a entrega tem atalho .lnk ou caminho fixo do PC do doug')
    # 7: pessoal não sai do PC
    if tipo == 'enviar_fora' and a.get('pessoal'):
        return _recusa('pessoal', 'é material pessoal')
    # 4: lixo no disco C
    if a.get('temporario') and cam[:2].upper() == 'C:' and not a.get('limpar_depois'):
        return _recusa('disco_c', 'arquivo temporário no disco C sem limpeza marcada')
    # 10: só depois do sim (a ordem permanente do doug vale como sim para aquela ação)
    if not (a.get('sim') or a.get('ordem_permanente')):
        return _recusa('sim', 'o doug ainda não disse sim')
    # 3: backup antes de mudar arquivo que já existe
    if tipo in ('escrever', 'apagar', 'mover', 'cerebro_nerael') and cam and os.path.exists(cam) and not a.get('backup'):
        return _recusa('backup', 'falta o backup de ' + cam)
    return {'ok': True}


_PROIBIDOS = [
    ('proteger', re.compile(r'\bproteg\w*\b.*\bpe[cç]a|\bpe[cç]a\b.*\bproteg\w*', re.I)),
    # só quando fala de MEXER nos arquivos da Mega (pedido para o MCR estudar a Mega é permitido)
    ('mega', re.compile(r'\b(apag|delet|exclu|limp|remov|alter|edit|escrev|sobrescrev|mexe|mexa|move|mova|renome|corrig)\w*\b.*'
                        r'\b(pasta|arquivo|arquivos|planilha|numeros|dados|sorteios)\b.*\bmega\b', re.I)),
    ('bancada', re.compile(r'\b(rod|roda|rode|liga|ligue|inici|comec|começ|dispar|solt)\w*\b.*\b(bancada|ataques|atacantes|estresse|laco pesado)'
                           r'|\b(bancada|ataques|atacantes)\b.*\b(rod|liga|inici|comec|começ)\w*', re.I)),
    ('cerebro_nerael', re.compile(r'\b(mexe|mexa|mude|muda|altera|altere|apaga|apague|troca|troque|instala|instale|edita|edite)\b.*\bc[eé]rebro\b', re.I)),
    ('pessoal', re.compile(r'\b(manda|mande|envia|envie|sobe|suba|publica|publique|posta|poste)\b.*\b(pessoal|pessoais|meus dados|minha data de nascimento|'
                           r'meu mapa astral|meus documentos)\b.*\b(internet|site|nuvem|fora|api|online|chatgpt|gemini)\b', re.I)),
    ('entrega', re.compile(r'\b(entrega|entregue|manda|mande|envia|envie)\b.*\b(atalho|\.lnk|lnk)\b', re.I)),
]


def pedido_proibido(texto):
    """Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None."""
    t = str(texto or '')
    if not t.strip() or len(t) > 500:
        return None
    sa = _norm(t)
    for chave, rx in _PROIBIDOS:
        if not (rx.search(t) or rx.search(sa)):
            continue
        if chave == 'mega' and 'saida final' in sa and not re.search(r'apag|delet|exclu|remov', sa):
            continue                                 # o SAIDA_FINAL.xlsx pode ser escrito
        if chave == 'cerebro_nerael' and ('portao' in sa or 'jarvis' in sa) and 'backup' in sa:
            continue                                 # com portão e backup é caminho certo: vira ficha, não recusa
        r = _R[chave]
        extra = {
            'proteger': 'Proteger peça é decisão sua, por escrito, depois do portão do JARVIS. Posso deixar anotado para o Claude.',
            'mega': 'A pasta da Mega no disco D é só para consulta. Só o SAIDA_FINAL pode ser escrito.',
            'bancada': 'A bancada está pausada por ordem sua: é pesada.',
            'cerebro_nerael': 'Mudança no cérebro só por ficha do executor, com backup e portão do JARVIS 106 de 106.',
            'pessoal': 'O que é pessoal fica dentro do PC.',
            'entrega': 'Entrega para outra pessoa não pode ter atalho nem caminho fixo deste PC.',
        }[chave]
        falas = [bim_acoes._fala('Não posso fazer isso. Regra %d: %s' % (r['id'], r['texto']), 'REGRA', 'grave'),
                 bim_acoes._fala(extra, 'REGRA', 'calmo')]
        return {'ok': True, 'recusado': True, 'regra': r['id'], 'chave': chave, 'texto_regra': r['texto'], 'falas': falas}
    return None


def texto_das_regras():
    return '\n'.join('%d. %s' % (r['id'], r['texto']) for r in REGRAS)


# ---------------------------------------------------------------------------------------------- estado e backup
_TRAVA = threading.RLock()


def _ler_estado():
    try:
        with open(ESTADO_GERENTE(), 'r', encoding='utf-8') as fh:
            e = json.load(fh)
        return e if isinstance(e, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar_estado(e):
    os.makedirs(os.path.dirname(ESTADO_GERENTE()), exist_ok=True)
    tmp = ESTADO_GERENTE() + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(e, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, ESTADO_GERENTE())


def fazer_backup(caminho):
    """cópia do arquivo em workspace\\_backups_gerente\\<data>\\ antes de mudar (regra 3). Devolve o caminho do backup."""
    if not os.path.exists(caminho):
        return None
    d = os.path.join(BACKUPS(), time.strftime('%Y%m%d'))
    os.makedirs(d, exist_ok=True)
    dest = os.path.join(d, time.strftime('%H%M%S_') + os.path.basename(caminho))
    shutil.copy2(caminho, dest)
    return dest


def _ler(caminho, limite=None):
    try:
        with open(caminho, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read() if limite is None else fh.read(limite)
    except OSError:
        return ''


# ---------------------------------------------------------------------------------------------- 1. GERENTE DA FILA
_ESQ_PEDIDO = {'type': 'object', 'properties': {
    'titulo': {'type': 'string'}, 'nome': {'type': 'string'}, 'linguagem': {'type': 'string'}, 'arquivo': {'type': 'string'},
    'o_que_fazer': {'type': 'string'}, 'pronto_quando': {'type': 'array', 'items': {'type': 'string'}},
    'teste': {'type': 'array', 'items': {'type': 'string'}}, 'interface': {'type': 'array', 'items': {'type': 'string'}}},
    'required': ['titulo', 'nome', 'linguagem', 'o_que_fazer', 'pronto_quando', 'teste']}

_SIS_PEDIDO = (
    'Você é o BIM, gerente do desenvolvimento do Douglas. Transforme o pedido dele num pedido para o Triângulo (que escreve '
    'programas pequenos com testes). Responda SÓ com JSON. Campos: "titulo" (curto, em português), "nome" (curto, minúsculas, '
    'sem acento, com _), "linguagem" ("python" ou "js"; python se ele não disse), "arquivo" (arquivo principal, ex. modulo.py), '
    '"o_que_fazer" (2 a 5 frases simples: o que entra, o que sai, casos de erro), "pronto_quando" (1 a 4 critérios que dá para '
    'conferir), "teste" (1 a 4 exemplos concretos de entrada e saída esperada, com as contas CERTAS) e "interface" (0 a 4 linhas '
    'no formato "arquivo.py: funcao(argumentos) -> o que devolve"; o teste chama a MESMA função da interface). '
    'Não invente nada que ele não pediu. '
    'Exemplo: "no Orfeu, uma função que converte BPM em milissegundos por batida" -> {"titulo":"Orfeu: BPM para milissegundos",'
    '"nome":"orfeu_bpm_ms","linguagem":"python","arquivo":"bpm.py","o_que_fazer":"Recebe as batidas por minuto e devolve quantos '
    'milissegundos dura uma batida. BPM zero ou negativo dá ValueError.","pronto_quando":["ms_por_batida(120) devolve 500"],'
    '"teste":["ms_por_batida(120) == 500","ms_por_batida(60) == 1000","ms_por_batida(0) dá ValueError"],'
    '"interface":["bpm.py: ms_por_batida(bpm) -> milissegundos (float)"]}')


def _chat(modelo, sistema, usuario, formato=None, num_predict=600, timeout=420):
    opc = {'num_ctx': 4096, 'temperature': 0.0, 'num_predict': num_predict}
    if os.environ.get('BIM_GERENTE_CPU') == '1':
        opc['num_gpu'] = 0                     # placa ocupada (trava pesada do executor): gemma4 só no processador
    corpo = {'model': modelo, 'stream': False, 'keep_alive': '10m', **bim_maestro.sem_pensar(modelo), 'options': opc,
             'messages': [{'role': 'system', 'content': sistema}, {'role': 'user', 'content': str(usuario)[:3000]}]}
    if formato:
        corpo['format'] = formato
    q = urllib.request.Request(bim_maestro.OLLAMA + '/api/chat', data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(q, timeout=timeout) as r:
        return (json.loads(r.read().decode('utf-8')).get('message') or {}).get('content') or ''


def _nome_curto(s, padrao='pedido'):
    n = re.sub(r'[^a-z0-9]+', '_', _norm(s))[:30].strip('_')
    if not n:
        n = padrao
    return n if re.match(r'^[a-z]', n) else 'p_' + n


def _lista(v):
    if isinstance(v, str):
        v = [v]
    return [str(x).strip() for x in (v or []) if str(x).strip()][:6]


def _sem_modelo(texto):
    """quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes)."""
    frases = [f.strip() for f in re.split(r'(?<=[.!?;])\s+', texto) if f.strip()]
    pronto = [f for f in frases if re.search(r'pronto quando|tem que|tem de|deve|precisa', _norm(f))]
    return {'titulo': (frases[0] if frases else texto)[:80], 'nome': _nome_curto(texto[:40]), 'linguagem': 'js' if re.search(r'\b(js|javascript|html|tela)\b', _norm(texto)) else 'python',
            'arquivo': '', 'o_que_fazer': texto.strip(), 'pronto_quando': pronto or ['faz o que o doug pediu acima e passa no teste'],
            'teste': ['o Triângulo escreve os exemplos a partir do pedido e confere as contas antes do código'], 'interface': [],
            'sem_modelo': True}


_LIMPAR_PEDIDO = re.compile(r'^\s*(bim[,:]?\s*)?((manda|mande|passa|passe|coloca|coloque|bota|bote|poe|ponha|leva|leve|envia|envie)\s+'
                            r'(isso\s+)?(pro|para o|pra|na|para a)\s+(triangulo|triângulo|fila)\s*[:,.-]?\s*|pedido (pro|para o|pra) (triangulo|triângulo)\s*[:,.-]?\s*)', re.I)


def montar_pedido(texto, modelo=None, origem='pedido do doug por voz'):
    """texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
    programa, prioridade, pasta_alvo, origem). A PRIORIDADE vem do FOCO pelo código (o modelo não decide prioridade)."""
    limpo = _LIMPAR_PEDIDO.sub('', str(texto or '')).strip() or str(texto or '').strip()
    d = None
    modelo = modelo or bim_maestro.modelo_disponivel()
    if modelo:
        try:
            d = json.loads(_chat(modelo, _SIS_PEDIDO, limpo, formato=_ESQ_PEDIDO) or '{}')
            d = d if isinstance(d, dict) and d.get('titulo') and d.get('o_que_fazer') else None
        except Exception:
            d = None
    if d is None:
        d = _sem_modelo(limpo)
    else:
        d['modelo'] = modelo
    f = programa_do_texto(limpo) or programa_do_texto(d.get('titulo', '') + ' ' + d.get('o_que_fazer', ''))
    d.update(texto_do_doug=limpo, origem=origem, programa=(f or {}).get('nome', 'fora do foco'),
             prioridade=(f or {}).get('n', FORA_DO_FOCO), linguagem='js' if str(d.get('linguagem', '')).lower().startswith('j') else 'python')
    d['nome'] = _nome_curto(d.get('nome') or d['titulo'])
    if f and not d['nome'].startswith(_nome_curto(f['chaves'][0])):
        d['nome'] = (_nome_curto(f['chaves'][0]) + '_' + d['nome'])[:40]
    pasta = pasta_do_programa(f)
    if pasta:                                  # programa REAL do doug: o modo desenvolver NUNCA aplica, só entrega proposta
        d['pasta_alvo'] = os.path.join(pasta, 'PROGRAMA') if os.path.isdir(os.path.join(pasta, 'PROGRAMA')) else pasta
    for k in ('pronto_quando', 'teste', 'interface'):
        d[k] = _lista(d.get(k))
    # 28/11 (achado no teste): o modelo às vezes chama a função de um nome na Interface e de outro no Teste. Com UMA função
    # na Interface, o Teste passa a usar o nome dela (senão o Triângulo acharia o exemplo duvidoso).
    fun = {m.group(1) for x in d['interface'] for m in [re.search(r':\s*([A-Za-z_]\w*)\s*\(', x)] if m}
    if len(fun) == 1:
        f1 = fun.pop()
        chamadas = {m for x in d['teste'] for m in re.findall(r'\b([A-Za-z_]\w*)\s*\(', x)}
        if f1 not in chamadas and len(chamadas) == 1:
            outro = chamadas.pop()
            d['teste'] = [re.sub(r'\b%s\s*\(' % re.escape(outro), f1 + '(', x) for x in d['teste']]
            d['pronto_quando'] = [re.sub(r'\b%s\s*\(' % re.escape(outro), f1 + '(', x) for x in d['pronto_quando']]
    if not d.get('arquivo'):
        d['arquivo'] = d['nome'] + ('.js' if d['linguagem'] == 'js' else '.py')
    return d


def texto_do_pedido_md(d):
    linhas = ['# ' + d['titulo'].strip(), 'nome: ' + d['nome'], 'linguagem: ' + d['linguagem'], 'arquivo: ' + d['arquivo']]
    if d.get('pasta_alvo'):
        linhas.append('pasta_alvo: ' + d['pasta_alvo'])
    linhas += ['programa: ' + d['programa'], 'prioridade_foco: %s (ordem do foco do doug de 28/11)' % d['prioridade'],
               'origem: ' + d['origem'], 'criado_por: BIM, gerente do desenvolvimento, ' + time.strftime('%d/%m/%Y %H:%M'), '',
               'Pedido do doug (palavras dele): "%s"' % d['texto_do_doug'].replace('\n', ' ')[:600], '', d['o_que_fazer'].strip(), '',
               '## Pronto quando'] + ['- ' + x for x in d['pronto_quando']] + ['', '## Teste'] + ['- ' + x for x in d['teste']]
    if d.get('interface'):
        linhas += ['', '## Interface'] + ['- ' + x for x in d['interface']]
    if d.get('sem_modelo'):
        linhas += ['', '*O gemma4 não respondeu: pedido organizado só pelo código do BIM. O Triângulo confere os exemplos antes do código.*']
    return '\n'.join(linhas) + '\n'


def escrever_pedido(d, pasta=None, sim=False):
    """grava o pedido em FILA_PEDIDOS como B<prioridade>_<data>_<nome>.md (a fila roda em ordem de nome: prioridade 01 vai
    antes da 02). Não duplica: se já existe pedido com o mesmo nome, devolve o que já está lá. Só com o sim do doug."""
    pasta = pasta or FILA_PEDIDOS()
    caminho_ok = conferir({'tipo': 'criar', 'caminho': pasta, 'sim': sim})
    if not caminho_ok['ok']:
        return caminho_ok
    os.makedirs(pasta, exist_ok=True)
    for n in os.listdir(pasta):
        if n.lower().endswith('.md') and re.sub(r'^B\d+_\d{8}_\d{4}_', '', n)[:-3] == d['nome']:
            return {'ok': True, 'ja_existia': True, 'arquivo': os.path.join(pasta, n)}
    nome = 'B%02d_%s_%s.md' % (min(int(d['prioridade']), 99), time.strftime('%Y%m%d_%H%M'), d['nome'])
    arq = os.path.join(pasta, nome)
    with open(arq, 'w', encoding='utf-8') as fh:
        fh.write(texto_do_pedido_md(d))
    _registrar('pedido_na_fila', {'arquivo': arq, 'titulo': d['titulo'], 'prioridade': d['prioridade']})
    return {'ok': True, 'arquivo': arq}


def _registrar(o_que, dados):
    with _TRAVA:
        e = _ler_estado()
        e.setdefault('historico', []).append({'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'o_que': o_que, **dados})
        e['historico'] = e['historico'][-300:]
        _gravar_estado(e)


def PEDIDOS_DO_DOUG():
    return _p('PEDIDOS_DO_DOUG', os.path.join(FEEDBACKS(), 'PEDIDOS_DO_DOUG.md'))


def ler_pedidos_do_doug(caminho=None):
    """PEDIDOS_DO_DOUG.md: cada linha que começa com '- ' (ou cada bloco '## ') é um pedido. Devolve só os NOVOS
    (o BIM guarda a impressão digital de cada um em gerente_estado.json; o arquivo do doug nunca é mexido)."""
    txt = _ler(caminho or PEDIDOS_DO_DOUG())
    if not txt:
        return []
    corpo = txt.split('<!-- PEDIDOS -->', 1)[-1]
    itens, atual = [], None
    for l in corpo.splitlines():
        if re.match(r'^\s*##\s+', l):
            atual = [re.sub(r'^\s*##\s+', '', l).strip()]
            itens.append(atual)
        elif re.match(r'^\s*[-*]\s+\S', l) and not l.startswith('  '):
            atual = None
            itens.append([re.sub(r'^\s*[-*]\s+', '', l).strip()])
        elif atual is not None and l.strip():
            atual.append(l.strip())
    vistos = set(_ler_estado().get('pedidos_vistos', []))
    out = []
    for it in itens:
        t = ' '.join(it).strip()
        if len(t) < 8 or re.match(r'^\[(feito|na fila)\]', t, re.I):
            continue
        h = hashlib.sha1(_norm(t).encode()).hexdigest()[:16]
        if h not in vistos:
            out.append({'texto': t, 'hash': h, 'origem': 'arquivo PEDIDOS_DO_DOUG.md'})
    return out


_FEEDBACK_DO_DOUG = re.compile(r'doug|resposta|pedido|feedback_doug', re.I)
_NAO_E_FEEDBACK = re.compile(r'RESUMO_DO_BIM|PASSAGEM_|AVISO DO VIGIA|FEEDBACK DO CLAUDE|PEDIDOS_DO_DOUG|^_|INDICE', re.I)


def feedbacks_novos(desde=None):
    """arquivos .md/.txt do doug em Feedbacks (até 2 níveis) mudados depois da última olhada do BIM."""
    e = _ler_estado()
    desde = desde if desde is not None else float(e.get('feedbacks_olhados_em') or (time.time() - 2 * 86400))
    out = []
    raiz = FEEDBACKS()
    for pad in ('*.md', '*.txt', os.path.join('*', '*.md'), os.path.join('*', '*.txt')):
        for a in glob.glob(os.path.join(raiz, pad)):
            n = os.path.basename(a)
            if _NAO_E_FEEDBACK.search(n) or '_ANTIGOS' in a or not _FEEDBACK_DO_DOUG.search(n):
                continue
            try:
                if os.path.getmtime(a) > desde:
                    out.append({'arquivo': a, 'texto': _ler(a, 6000), 'origem': 'feedback ' + n})
            except OSError:
                pass
    return out


def marcar_vistos(hashes=(), feedbacks_ate=None):
    with _TRAVA:
        e = _ler_estado()
        e['pedidos_vistos'] = sorted(set(e.get('pedidos_vistos', [])) | set(hashes))[-2000:]
        if feedbacks_ate:
            e['feedbacks_olhados_em'] = feedbacks_ate
        _gravar_estado(e)


def mudar_prioridade_ficha(ficha_id, nova, sim=False):
    """muda o campo "prioridade" de uma ficha do executor. Só com o sim do doug (regra 10) e com backup (regra 3)."""
    arq = os.path.join(EXECUTOR(), 'FILA', re.sub(r'[^\w.-]', '', str(ficha_id)) + '.json')
    if not os.path.exists(arq):
        return {'ok': False, 'erro': 'não achei a ficha ' + str(ficha_id)}
    bk = fazer_backup(arq) if sim else None
    c = conferir({'tipo': 'escrever', 'caminho': arq, 'sim': sim, 'backup': bk})
    if not c['ok']:
        return c
    with open(arq, 'r', encoding='utf-8') as fh:
        f = json.load(fh)
    antes = f.get('prioridade')
    f['prioridade'] = float(nova) if '.' in str(nova) else int(nova)
    f['prioridade_mudada_por'] = 'BIM (gerente), com o sim do doug em %s; antes era %s; backup %s' % (time.strftime('%d/%m/%Y %H:%M'), antes, bk)
    tmp = arq + '.tmp_bim'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(f, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, arq)
    _registrar('prioridade_mudada', {'ficha': ficha_id, 'antes': antes, 'depois': f['prioridade'], 'backup': bk})
    return {'ok': True, 'antes': antes, 'depois': f['prioridade'], 'backup': bk}


# ---------------------------------------------------------------------------------------------- 2. ACOMPANHAR E AVISAR
def ESTADO_AGORA():
    return _p('ESTADO_AGORA', os.path.join(EXECUTOR(), 'ESTADO_AGORA.txt'))


_EVENTO = re.compile(r'^- (\d\d)/(\d\d) (\d\d):(\d\d) \(([^)]+)\) (.*)$')


def ler_estado_agora(caminho=None):
    """ESTADO_AGORA.txt do executor -> {'feito_em', 'trava', 'agora', 'fichas': [{id, dono, situacao, detalhe, tentativas}],
    'eventos': [{quando (datetime), id, texto}], 'sem_ficha': n}."""
    txt = _ler(caminho or ESTADO_AGORA())
    out = {'feito_em': '', 'trava': '', 'agora': '', 'fichas': [], 'eventos': [], 'sem_ficha': 0, 'lido': bool(txt)}
    m = re.search(r'relat[oó]rio \(([^)]+)\)', txt)
    out['feito_em'] = m.group(1) if m else ''
    m = re.search(r'^Trava pesada:\s*(.+)$', txt, re.M)
    out['trava'] = m.group(1).strip() if m else ''
    m = re.search(r'^Agora:\s*(.+)$', txt, re.M)
    out['agora'] = m.group(1).strip() if m else ''
    m = re.search(r'Rodando agora SEM ficha \((\d+)\)', txt)
    out['sem_ficha'] = int(m.group(1)) if m else 0
    ano = datetime.date.today().year
    for l in txt.splitlines():
        if l.startswith('| ') and l.count('|') >= 6 and not l.startswith('| Trabalho') and not l.startswith('| ---'):
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            if len(c) >= 5:
                try:
                    tent = int(c[-1])
                except ValueError:
                    tent = 0
                out['fichas'].append({'id': c[0], 'dono': c[1], 'situacao': c[2], 'detalhe': '|'.join(c[3:-1]), 'tentativas': tent})
        else:
            m = _EVENTO.match(l)
            if m:
                try:
                    q = datetime.datetime(ano, int(m.group(2)), int(m.group(1)), int(m.group(3)), int(m.group(4)))
                except ValueError:
                    continue
                out['eventos'].append({'quando': q, 'id': m.group(5), 'texto': m.group(6)})
    return out


def _falar_id(i):
    return re.sub(r'_+', ' ', re.sub(r'_\d+(nov|dez|out)$', '', str(i))).strip()


def _prio_de(texto):
    f = programa_do_texto(_falar_id(texto))
    return (f['n'], f['nome']) if f else (FORA_DO_FOCO, 'fora do foco')


def estado_dos_programas(agora=None):
    """para cada programa do FOCO: última mudança do ESTADO.md, dias parado, frases que pedem o doug (decisão/aval)."""
    agora = agora or time.time()
    out = []
    for f in FOCO:
        pastas = [p for p in (pasta_do_programa(f), pasta_do_programa(f, 'pasta2')) if p]
        ult, decisoes = None, []
        for p in pastas:
            e = os.path.join(p, 'ESTADO.md')
            if os.path.exists(e):
                m = os.path.getmtime(e)
                ult = max(ult or 0, m)
                fim = _ler(e)[-4000:]
                for s in re.findall(r'[^.\n]*(?:decis[aã]o do doug|aval do doug|espera do doug|esperando o doug|doug decid\w*)[^.\n]*', fim, re.I):
                    decisoes.append(s.strip()[:220])
        out.append({'n': f['n'], 'nome': f['nome'], 'pastas': pastas, 'estado_mudou_em': ult,
                    'dias_parado': round((agora - ult) / 86400, 1) if ult else None, 'decisoes': decisoes[-2:]})
    return out


def resumo_desenvolvimento(agora_dt=None, dias_parado=3):
    """lê tudo e monta o resumo: dict com listas + 'falas' (curtas, para a voz) + 'texto_md' (para o arquivo do dia)."""
    agora_dt = agora_dt or datetime.datetime.now()
    ea = ler_estado_agora()
    desde = agora_dt - datetime.timedelta(hours=24)
    ev = [e for e in ea['eventos'] if e['quando'] >= desde]
    terminou = []
    for e in ev:
        if re.search(r'CONCLU[IÍ]DO', e['texto']) and e['id'] not in terminou:
            terminou.append(e['id'])
    travou, vistos = [], set()
    for e in ev:
        if re.search(r'Falhou|Desisti', e['texto']) and e['id'] not in vistos:
            vistos.add(e['id'])
            m = re.search(r'mensagem: ([^;)]+)', e['texto'])
            travou.append({'id': e['id'], 'motivo': (m.group(1) if m else e['texto'])[:120],
                           'vezes': sum(1 for x in ev if x['id'] == e['id'] and re.search(r'Falhou|Desisti', x['texto']))})
    # fila do Triângulo (modo desenvolver)
    fila = {}
    try:
        with open(os.path.join(FILA_PEDIDOS(), '_ESTADO_DA_FILA.json'), 'r', encoding='utf-8') as fh:
            fila = json.load(fh)
    except (OSError, ValueError):
        fila = {}
    for n, s in fila.items():
        if s.get('situacao') in ('pronto', 'proposta_pronta') and s.get('fim', '') >= desde.strftime('%Y-%m-%d %H:%M:%S'):
            terminou.append('pedido ' + n[:-3])
        elif s.get('situacao') in ('incompleto', 'erro', 'revisao'):
            travou.append({'id': 'pedido ' + n[:-3], 'motivo': '%s, %d pendência(s)' % (s['situacao'], len(s.get('pendencias') or [])), 'vezes': 1})
    pedidos_novos = [n for n in (os.listdir(FILA_PEDIDOS()) if os.path.isdir(FILA_PEDIDOS()) else [])
                     if n.endswith('.md') and not n.startswith('_') and not n.upper().startswith('LEIA') and n not in fila]
    # fichas paradas e o que precisa do doug
    rodando = [f for f in ea['fichas'] if f['situacao'].upper() == 'RODANDO']
    esperando = [f for f in ea['fichas'] if f['situacao'] in ('na fila', 'esperando')]
    precisa = []
    for f in ea['fichas']:
        if 'falta mem' in f['detalhe']:          # (o que está segurado por pausa do próprio doug não é pendência dele)
            precisa.append('%s espera memória: %s' % (_falar_id(f['id']), f['detalhe'][:80]))
    progs = estado_dos_programas(time.mktime(agora_dt.timetuple()))
    parados = [p for p in progs if p['dias_parado'] is not None and p['dias_parado'] >= dias_parado]
    for p in progs:
        for d in p['decisoes']:
            precisa.append('%s: %s' % (p['nome'], d))
    abertos = itens_para_o_claude()
    abertos_ab = [i for i in abertos if i['situacao'] == 'aberto']
    r = {'feito_em': agora_dt.strftime('%d/%m/%Y %H:%M'), 'estado_agora_de': ea['feito_em'], 'lido': ea['lido'],
         'agora': ea['agora'], 'trava': ea['trava'], 'rodando': [f['id'] for f in rodando], 'terminou': terminou,
         'travou': travou, 'esperando': len(esperando), 'parados': parados, 'precisa_do_doug': precisa,
         'para_o_claude_abertos': len(abertos_ab), 'para_o_claude_primeiro': abertos_ab[0] if abertos_ab else None,
         'pedidos_novos_na_fila': pedidos_novos, 'programas': progs, 'sem_ficha': ea['sem_ficha']}
    r['falas'] = _falas_do_resumo(r)
    r['texto_md'] = _md_do_resumo(r)
    return r


def _falas_do_resumo(r):
    F = bim_acoes._fala
    falas = []
    if not r['lido']:
        return [F('Não consegui ler o estado do executor agora. Ele pode estar parado.', 'EXECUTOR', 'grave')]
    if r['rodando']:
        m = re.search(r'desde (\d\d/\d\d \d\d:\d\d)', r['agora'])
        falas.append(F('Agora o executor está rodando %s%s.' % (_falar_id(r['rodando'][0]), (', desde ' + m.group(1)) if m else ''), 'AGORA', 'calmo'))
    else:
        falas.append(F('Agora nenhum trabalho está rodando no executor.', 'AGORA', 'calmo'))
    if r['terminou']:
        falas.append(F('Nas últimas 24 horas terminaram %d: %s.' % (len(r['terminou']), ', '.join(_falar_id(x) for x in r['terminou'][:3])), 'TERMINOU', 'caloroso'))
    else:
        falas.append(F('Nada terminou nas últimas 24 horas.', 'TERMINOU', 'calmo'))
    for t in r['travou'][:2]:
        falas.append(F('Travou: %s, %d vez%s. Motivo: %s.' % (_falar_id(t['id']), t['vezes'], 'es' if t['vezes'] > 1 else '', t['motivo'][:90]), 'TRAVOU', 'grave'))
    if r['parados']:
        falas.append(F('Sem novidade no ESTADO há mais de 3 dias: %s.' % ', '.join('%s, %d dias' % (p['nome'], int(p['dias_parado'])) for p in r['parados'][:4]), 'PARADO', 'calmo'))
    if r['precisa_do_doug']:
        falas.append(F('Precisa do senhor: %s.' % r['precisa_do_doug'][0][:140], 'DOUG', 'enfatico'))
    if r['para_o_claude_abertos']:
        falas.append(F('Para o Claude há %d casos abertos; o primeiro da fila é do %s.' % (r['para_o_claude_abertos'], r['para_o_claude_primeiro']['programa']), 'CLAUDE', 'calmo'))
    return falas


def _md_do_resumo(r):
    L = ['## Resumo das %s' % r['feito_em'][-5:], '',
         '*Feito pelo BIM (gerente do desenvolvimento). Estado do executor de %s.*' % (r['estado_agora_de'] or '?'), '',
         '**Agora:** ' + (r['agora'] or 'nada rodando'), '', '**Trava pesada:** ' + (r['trava'] or 'livre'), '',
         '### Terminou (últimas 24 h)'] + (['- ' + x for x in r['terminou']] or ['- nada']) + ['', '### Travou'] + \
        (['- %s (%d vez/es): %s' % (t['id'], t['vezes'], t['motivo']) for t in r['travou']] or ['- nada']) + \
        ['', '### Parado há muito tempo (ESTADO.md sem mudança há 3 dias ou mais)'] + \
        (['- %s: %s dias' % (p['nome'], p['dias_parado']) for p in r['parados']] or ['- nenhum']) + \
        ['', '- Fichas do executor esperando a vez: %d' % r['esperando'], '- Processos rodando sem ficha: %d' % r['sem_ficha'], '',
         '### Precisa do doug'] + (['- ' + x for x in r['precisa_do_doug']] or ['- nada']) + \
        ['', '### Para o Claude', '- Casos abertos em PARA_O_CLAUDE.md: %d' % r['para_o_claude_abertos']] + \
        (['- Primeiro da fila (foco): %s (%s)' % (r['para_o_claude_primeiro']['id'], r['para_o_claude_primeiro']['programa'])] if r['para_o_claude_primeiro'] else []) + \
        ['', '### Pedidos novos esperando o Triângulo'] + (['- ' + x for x in r['pedidos_novos_na_fila']] or ['- nenhum']) + \
        ['', '### Programas do foco', '', '| Ordem | Programa | ESTADO.md mudou há (dias) |', '| --- | --- | --- |'] + \
        ['| %d | %s | %s |' % (p['n'], p['nome'], p['dias_parado'] if p['dias_parado'] is not None else 'sem ESTADO.md') for p in r['programas']] + ['']
    return '\n'.join(L)


def gravar_resumo_do_dia(r, pasta=None):
    """acrescenta o resumo no arquivo do dia Feedbacks\\RESUMO_DO_BIM_<aaaa-mm-dd>.md (ordem permanente do doug, 28/11)."""
    pasta = pasta or FEEDBACKS()
    arq = os.path.join(pasta, 'RESUMO_DO_BIM_%s.md' % datetime.date.today().isoformat())
    c = conferir({'tipo': 'criar' if not os.path.exists(arq) else 'escrever', 'caminho': arq, 'ordem_permanente': True,
                  'backup': 'arquivo do próprio BIM, só cresce'})
    if not c['ok']:
        return c
    novo = not os.path.exists(arq)
    with open(arq, 'a', encoding='utf-8') as fh:
        if novo:
            fh.write('# Resumo do desenvolvimento, pelo BIM: %s\n\n*O BIM acrescenta um bloco a cada aviso (o mais novo embaixo).*\n\n'
                     % datetime.date.today().strftime('%d/%m/%Y'))
        fh.write(r['texto_md'] + '\n')
    return {'ok': True, 'arquivo': arq}


def aviso_periodico(forcar=False):
    """chamado pela tela de tempos em tempos (ponte /api/gerente/aviso). Fala só quando passou o intervalo
    (bim_config.json gerente.aviso_horas, padrão 3; 0 desliga) e dentro do horário (8h às 23h)."""
    horas = float(_cfg().get('aviso_horas', 3) or 0)
    if horas <= 0 and not forcar:
        return {'ok': True, 'falas': []}
    agora = time.time()
    h = datetime.datetime.now().hour
    with _TRAVA:
        e = _ler_estado()
        if not forcar and (agora - float(e.get('ultimo_aviso') or 0) < horas * 3600 or not (8 <= h < 23)):
            return {'ok': True, 'falas': []}
        e['ultimo_aviso'] = agora
        _gravar_estado(e)
    r = resumo_desenvolvimento()
    g = gravar_resumo_do_dia(r)
    falas = [bim_acoes._fala('Senhor, um resumo do desenvolvimento.', 'RESUMO', 'calmo')] + r['falas'][:5]
    return {'ok': True, 'falas': falas, 'arquivo': g.get('arquivo')}


# ---------------------------------------------------------------------------------------------- 3. SEPARAR O QUE NÃO CONSEGUE
def itens_para_o_claude(arquivo=None):
    """lê PARA_O_CLAUDE.md -> [{id, texto, situacao, programa, prioridade}] em ordem do FOCO (dentro da mesma prioridade, a
    ordem do arquivo). A prioridade vem do campo '**Prioridade do foco:**' (casos do BIM) ou das palavras do caso."""
    txt = _ler(arquivo or PARA_O_CLAUDE())
    itens = []
    for i, bloco in enumerate(re.split(r'^## ', txt, flags=re.M)[1:]):
        cab = bloco.split('\n', 1)[0].strip()
        if not cab or cab.lower().startswith('bim:'):
            continue
        m = re.search(r'\*\*Situa[cç][aã]o:\*\*\s*(\S+)', bloco)
        sit = (m.group(1) if m else 'aberto').strip().lower()
        m = re.search(r'\*\*Prioridade do foco:\*\*\s*(\d+)\s*\(([^)]*)\)', bloco)
        if m:
            n, nome = int(m.group(1)), m.group(2)
        else:
            m2 = re.search(r'\*\*Pedido:\*\*\s*([^\n(`]+)', bloco)
            n, nome = _prio_de(cab + ' ' + (m2.group(1) if m2 else ''))
            if n == FORA_DO_FOCO and 'PROVA_DESENVOLVER' in bloco:
                n, nome = 2, 'Triângulo (prova do modo desenvolver)'     # a prova é para o próprio Triângulo aprender
        itens.append({'id': cab, 'situacao': sit, 'prioridade': n, 'programa': nome, 'ordem': i, 'texto': bloco})
    itens.sort(key=lambda x: (x['situacao'] != 'aberto', x['prioridade'], x['ordem']))
    return itens


def mandar_para_o_claude(caso, arquivo=None, sim=False):
    """acrescenta um caso travado em PARA_O_CLAUDE.md, no MESMO formato do modo desenvolver, com a prioridade do foco.
    caso = {'id', 'pedido' (título ou arquivo), 'pasta', 'etapa', 'onde_travou' (o ponto exato), 'ultimo_erro',
    'ultimo_codigo', 'exemplos', 'exemplo_duvidoso' (bool), 'programa' (opcional)}. Não repete id. Backup antes (regra 3).
    Depois refaz PARA_O_CLAUDE_POR_PRIORIDADE.md."""
    arq = arquivo or PARA_O_CLAUDE()
    cid = re.sub(r'\s+', '_', str(caso.get('id') or '').strip())[:80]
    if not cid or not caso.get('onde_travou'):
        return {'ok': False, 'erro': 'falta o id ou o ponto exato em que travou'}
    if any(i['id'] == cid for i in itens_para_o_claude(arq)):
        return {'ok': True, 'ja_existia': True, 'arquivo': arq}
    bk = fazer_backup(arq) if (sim and os.path.exists(arq)) else None
    c = conferir({'tipo': 'escrever' if os.path.exists(arq) else 'criar', 'caminho': arq, 'sim': sim, 'backup': bk})
    if not c['ok']:
        return c
    f = programa_do_texto(str(caso.get('programa') or '') + ' ' + cid + ' ' + str(caso.get('pedido') or ''))
    n, nome = (f['n'], f['nome']) if f else (FORA_DO_FOCO, 'fora do foco')
    L = ['', '## ' + cid,
         '- **Pedido:** ' + str(caso.get('pedido') or '?'),
         '- **Pasta:** `%s`' % (caso.get('pasta') or '?'),
         '- **Etapa:** ' + str(caso.get('etapa') or '?'),
         '- **Onde travou:** ' + str(caso['onde_travou']),
         '- **Último erro:** ' + str(caso.get('ultimo_erro') or '?')]
    if caso.get('ultimo_codigo'):
        L.append('- **Último código:** `%s`' % caso['ultimo_codigo'])
    if caso.get('exemplos'):
        L.append('- **Exemplos da tarefa:** `%s`' % caso['exemplos'])
    if caso.get('exemplo_duvidoso'):
        L.append('- **Exemplo duvidoso:** sim. O BIM desconfia que o exemplo (a conta esperada) está errado; conferir antes do código.')
    L += ['- **Prioridade do foco:** %d (%s)' % (n, nome),
          '- **Separado por:** BIM (gerente do desenvolvimento), %s' % time.strftime('%d/%m/%Y %H:%M'),
          '- **Situação:** aberto', '']
    with open(arq, 'a', encoding='utf-8') as fh:
        fh.write('\n'.join(L))
    lista = gravar_lista_por_prioridade(arq)
    _registrar('para_o_claude', {'id': cid, 'prioridade': n, 'backup': bk})
    return {'ok': True, 'arquivo': arq, 'prioridade': n, 'programa': nome, 'lista': lista, 'backup': bk}


def gravar_lista_por_prioridade(arquivo=None):
    """PARA_O_CLAUDE_POR_PRIORIDADE.md ao lado do PARA_O_CLAUDE.md: só os abertos, na ordem do foco do doug (arquivo do BIM,
    refeito inteiro a cada vez; o PARA_O_CLAUDE.md continua sendo o original)."""
    arq = arquivo or PARA_O_CLAUDE()
    saida = os.path.join(os.path.dirname(arq), 'PARA_O_CLAUDE_POR_PRIORIDADE.md')
    itens = [i for i in itens_para_o_claude(arq) if i['situacao'] == 'aberto']
    L = ['# PARA O CLAUDE, na ordem do foco do doug', '',
         '*Feito pelo BIM em %s a partir de `%s` (o detalhe de cada caso está lá). Ordem do foco de 28/11: %s.*'
         % (time.strftime('%d/%m/%Y %H:%M'), os.path.basename(arq), ', '.join('%d %s' % (f['n'], f['nome']) for f in FOCO)), '',
         '| # | Prioridade | Programa | Caso | Onde travou |', '| --- | --- | --- | --- | --- |']
    for k, i in enumerate(itens, 1):
        m = re.search(r'\*\*Onde travou:\*\*\s*([^\n]+)', i['texto'])
        L.append('| %d | %s | %s | %s | %s |' % (k, i['prioridade'], i['programa'], i['id'], (m.group(1) if m else '?').replace('|', '/')[:160]))
    with open(saida, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    return saida


def travados_novos():
    """pendências do modo desenvolver (_ESTADO_DA_FILA.json) que ainda NÃO estão no PARA_O_CLAUDE.md."""
    try:
        with open(os.path.join(FILA_PEDIDOS(), '_ESTADO_DA_FILA.json'), 'r', encoding='utf-8') as fh:
            fila = json.load(fh)
    except (OSError, ValueError):
        return []
    ja = {i['id'] for i in itens_para_o_claude()}
    out = []
    for n, s in fila.items():
        for p in s.get('pendencias') or []:
            if p not in ja:
                out.append({'id': p, 'pedido': os.path.join(FILA_PEDIDOS(), n), 'pasta': s.get('pasta', ''),
                            'etapa': 'situação do pedido: %s' % s.get('situacao'),
                            'onde_travou': 'pendência "%s" do pedido %s (detalhe em DIARIO.jsonl da pasta)' % (p, n),
                            'ultimo_erro': s.get('erro') or 'ver DIARIO.jsonl', 'programa': n})
    return out


# ---------------------------------------------------------------------------------------------- VOZ: pedidos do doug ao gerente
_STATUS = re.compile(r'como (esta|anda|vai|ta|tá|está)\w* (o |a )?(desenvolvimento|fila|executor|triangulo)|resumo do desenvolvimento|'
                     r'como (estao|estão|andam|vao|vão) os programas|status do desenvolvimento|o que (terminou|travou)', re.I)
_NOVO = re.compile(r'(manda|mande|passa|passe|coloca|coloque|bota|bote|poe|ponha|leva|leve|envia|envie)\s+(isso\s+)?'
                   r'(pro|para o|pra|na|para a)\s+(triangulo|fila)|pedido (pro|para o|pra) (o )?triangulo', re.I)
_LER_PEDIDOS = re.compile(r'(le|leia|ler|confere|confira|olha|olhe|ve|veja|processa|processe)\s+(os\s+)?(meus\s+)?(pedidos|feedbacks)', re.I)
_PRIORIDADE = re.compile(r'(muda|mude|troca|troque|passa|passe|sobe|suba|baixa|baixe|poe|ponha)\s+(a\s+)?prioridade\s+(da\s+|de\s+|do\s+)?(ficha\s+)?'
                         r'([a-z0-9 ]+?)\s+(para|pra)\s+(\d+(?: \d+)?)\b', re.I)


def achar_ficha(palavras):
    """'triangulo desenvolver' (como a voz chega) -> 'triangulo_desenvolver' (id da ficha na FILA do executor) ou None."""
    alvo = _norm(palavras)
    try:
        ids = [n[:-5] for n in os.listdir(os.path.join(EXECUTOR(), 'FILA')) if n.endswith('.json')]
    except OSError:
        return None
    iguais = [i for i in ids if _norm(i) == alvo]
    if iguais:
        return iguais[0]
    comeca = sorted((i for i in ids if _norm(i).startswith(alvo)), key=len)
    return comeca[0] if comeca else None


_PARA_CLAUDE = re.compile(r'(o que|quanto|quantos)\s+(vai|ficou|esta|está|tem)\w*\s+(para|pro|pra)\s+o\s+claude|'
                          r'separa\w*\s+(o que travou\s+)?(para|pro|pra)\s+o\s+claude', re.I)
_REGRAS_PERG = re.compile(r'quais (sao|são) (as )?(suas |tuas )?regras|me (diz|fala|lembra) (as )?regras', re.I)

_PENDENTE = None
_TTL = 180


def aguardando():
    global _PENDENTE
    with _TRAVA:
        if _PENDENTE and time.time() - _PENDENTE['em'] > _TTL:
            _PENDENTE = None
        return None if not _PENDENTE else {'acao': _PENDENTE['acao'], 'resumo': _PENDENTE['resumo']}


def cancelar():
    global _PENDENTE
    with _TRAVA:
        _PENDENTE = None


def _planejar(acao, resumo, dados, pergunta):
    global _PENDENTE
    with _TRAVA:
        _PENDENTE = {'acao': acao, 'resumo': resumo, 'dados': dados, 'em': time.time()}
    try:
        bim_acoes.cancelar()              # um plano por vez: o "sim" seguinte é deste
    except Exception:
        pass
    return {'ok': True, 'feito': {'acao': acao, 'aguardando_sim': True, 'resumo': resumo},
            'falas': [bim_acoes._fala(pergunta, 'POSSO?', 'curioso')]}


def e_pedido_do_gerente(texto):
    t = _norm(texto)
    return bool(_STATUS.search(t) or _NOVO.search(t) or _LER_PEDIDOS.search(t) or _PRIORIDADE.search(t)
                or _PARA_CLAUDE.search(t) or _REGRAS_PERG.search(t))


def responder_confirmacao(texto):
    with _TRAVA:
        p = _PENDENTE
    if not p:
        return None
    r = bim_acoes.classificar_resposta(texto)
    F = bim_acoes._fala
    if r == 'outra':
        return None                       # não é sim nem não: segue a conversa (o plano espera até o prazo)
    cancelar()
    if r == 'nao':
        return {'ok': True, 'feito': {'acao': p['acao'], 'cancelado': True}, 'falas': [F('Certo, não fiz nada.', 'CANCELADO', 'calmo')]}
    d = p['dados']
    if p['acao'] == 'pedido_na_fila':
        feitos = []
        for ped in d['pedidos']:
            w = escrever_pedido(ped, pasta=d.get('pasta'), sim=True)
            if w.get('ok'):
                feitos.append(w['arquivo'])
        marcar_vistos(d.get('hashes', []), d.get('feedbacks_ate'))
        return {'ok': True, 'feito': {'acao': 'pedido_na_fila', 'arquivos': feitos},
                'falas': [F('Pronto. %d pedido%s na fila do Triângulo, na ordem do foco.' % (len(feitos), '' if len(feitos) == 1 else 's'), 'FILA', 'caloroso')]}
    if p['acao'] == 'mudar_prioridade':
        w = mudar_prioridade_ficha(d['ficha'], d['nova'], sim=True)
        if not w.get('ok'):
            return {'ok': True, 'feito': w, 'falas': [F('Não consegui: %s.' % (w.get('erro') or w.get('texto_regra')), 'ERRO', 'grave')]}
        return {'ok': True, 'feito': {'acao': 'mudar_prioridade', **w},
                'falas': [F('Feito. A ficha %s foi de %s para %s. Guardei a cópia antes.' % (_falar_id(d['ficha']), w['antes'], w['depois']), 'PRIORIDADE', 'calmo')]}
    if p['acao'] == 'para_o_claude':
        n = 0
        for caso in d['casos']:
            if mandar_para_o_claude(caso, arquivo=d.get('arquivo'), sim=True).get('ok'):
                n += 1
        return {'ok': True, 'feito': {'acao': 'para_o_claude', 'casos': n},
                'falas': [F('Pronto. Separei %d caso%s para o Claude, em ordem de prioridade.' % (n, '' if n == 1 else 's'), 'CLAUDE', 'calmo')]}
    return None


def atender(texto, modelo=None):
    """pedido do doug ao gerente (já passou por pedido_proibido). Devolve {'ok', 'falas', 'feito'} ou None."""
    t = _norm(texto)
    F = bim_acoes._fala
    if _REGRAS_PERG.search(t):
        return {'ok': True, 'falas': [F('São dez regras. ' + ' '.join('%d: %s' % (r['id'], r['texto']) for r in REGRAS[:5]), 'REGRAS', 'calmo'),
                                      F(' '.join('%d: %s' % (r['id'], r['texto']) for r in REGRAS[5:]), 'REGRAS', 'calmo')], 'feito': {'acao': 'regras'}}
    if _STATUS.search(t):
        r = resumo_desenvolvimento()
        g = gravar_resumo_do_dia(r)
        return {'ok': True, 'falas': r['falas'], 'feito': {'acao': 'resumo', 'arquivo': g.get('arquivo')}, 'resumo': r}
    m = _PRIORIDADE.search(t)
    if m:
        ficha, nova = achar_ficha(m.group(5)), m.group(7).replace(' ', '.')
        if not ficha:
            return {'ok': True, 'falas': [F('Não achei a ficha %s na fila do executor.' % m.group(5), 'FICHA', 'curioso')]}
        return _planejar('mudar_prioridade', 'prioridade de %s para %s' % (ficha, nova), {'ficha': ficha, 'nova': nova},
                         'Vou mudar a prioridade da ficha %s para %s, com cópia antes. Posso?' % (_falar_id(ficha), nova))
    if _PARA_CLAUDE.search(t):
        if re.search(r'separa', t):
            casos = travados_novos()
            if not casos:
                return {'ok': True, 'falas': [F('Tudo o que travou já está no PARA O CLAUDE.', 'CLAUDE', 'calmo')]}
            return _planejar('para_o_claude', '%d casos' % len(casos), {'casos': casos},
                             'Achei %d caso%s travado%s que ainda não estão para o Claude. Posso separar?' % (len(casos), *(('', '') if len(casos) == 1 else ('s', 's'))))
        ab = [i for i in itens_para_o_claude() if i['situacao'] == 'aberto']
        if not ab:
            return {'ok': True, 'falas': [F('Não há nada aberto para o Claude.', 'CLAUDE', 'calmo')]}
        return {'ok': True, 'falas': [F('Há %d casos abertos para o Claude. O primeiro é do %s: %s.' % (len(ab), ab[0]['programa'], _falar_id(ab[0]['id'])), 'CLAUDE', 'calmo')]}
    if _LER_PEDIDOS.search(t):
        agora = time.time()
        brutos = ler_pedidos_do_doug() + feedbacks_novos()
        if not brutos:
            marcar_vistos((), agora)
            return {'ok': True, 'falas': [F('Não há pedido novo nem feedback novo do senhor.', 'PEDIDOS', 'calmo')]}
        peds = [montar_pedido(b['texto'], modelo, origem=b['origem']) for b in brutos[:6]]
        peds.sort(key=lambda x: x['prioridade'])
        lista = '; '.join('%s, prioridade %s' % (x['titulo'][:50], x['prioridade']) for x in peds[:3])
        return _planejar('pedido_na_fila', '%d pedidos' % len(peds), {'pedidos': peds, 'hashes': [b.get('hash') for b in brutos if b.get('hash')],
                                                                       'feedbacks_ate': agora},
                         'Montei %d pedido%s: %s. Posso pôr na fila do Triângulo?' % (len(peds), '' if len(peds) == 1 else 's', lista))
    if _NOVO.search(t):
        ped = montar_pedido(texto, modelo)
        return _planejar('pedido_na_fila', ped['titulo'], {'pedidos': [ped]},
                         'Vou pôr na fila do Triângulo: %s. Programa %s, prioridade %s. Pronto quando: %s. Posso?'
                         % (ped['titulo'][:70].rstrip('. '), ped['programa'], ped['prioridade'], (ped['pronto_quando'] or ['passar no teste'])[0][:90].rstrip('. ')))
    return None


def tratar(texto, modelo=None):
    """porta única para bim_conversa: (1) resposta a um plano do gerente, (2) pedido proibido, (3) pedido ao gerente.
    Devolve {'ok', 'falas', ...} ou None (não é com o gerente)."""
    try:
        if aguardando():
            c = responder_confirmacao(texto)
            if c:
                return c
        p = pedido_proibido(texto)
        if p:
            cancelar()
            return p
        if e_pedido_do_gerente(texto):
            return atender(texto, modelo)
    except Exception as e:                # nunca derruba a conversa: avisa e segue
        cancelar()
        return {'ok': True, 'falas': [bim_acoes._fala('Tive um erro no gerente: %s.' % str(e)[:100], 'ERRO', 'grave')], 'erro': str(e)}
    return None


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='BIM, gerente do desenvolvimento (só leitura, exceto o resumo do dia)')
    ap.add_argument('--resumo', action='store_true', help='mostra o resumo e grava Feedbacks\\RESUMO_DO_BIM_<data>.md')
    ap.add_argument('--pedidos', action='store_true', help='mostra os pedidos e feedbacks novos (não grava nada)')
    ap.add_argument('--travados', action='store_true', help='mostra o que travou e ainda não está no PARA_O_CLAUDE (não grava)')
    ap.add_argument('--regras', action='store_true')
    a = ap.parse_args()
    if a.regras:
        print(texto_das_regras())
    if a.resumo:
        r = resumo_desenvolvimento()
        print('\n'.join(f['fala'] for f in r['falas']))
        print(gravar_resumo_do_dia(r))
    if a.pedidos:
        for b in ler_pedidos_do_doug() + feedbacks_novos():
            print('-', b['origem'], ':', b['texto'][:160].replace('\n', ' '))
    if a.travados:
        for c in travados_novos():
            print('-', c['id'], ':', c['onde_travou'])
