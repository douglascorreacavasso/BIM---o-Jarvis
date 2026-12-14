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
# 30/11: ver a TELA durante a conversa (item "ver a tela ou a câmera" da seção 40). A câmera NÃO é usada: precisa da autorização do doug.
_VER_TELA = re.compile(r'\b(?:(?:olha|olhe|veja|v[eê]|mostra|analisa|analise|descreve|descreva|l[eê])\b.{0,40}\b(?:minha tela|a tela|meu monitor|o monitor|meus monitores)|'
                       r'o que (?:(?:est[aá]|tem|h[aá]|aparece|voc[eê] v[eê]|eu estou vendo|eu t[ôo]) )?(?:aberto )?(?:na|em) (?:minha |a )?tela|'
                       r'o que eu estou fazendo|o que est[aá] (?:acontecendo )?na minha tela)\b', re.I)
_VER_CAMERA = re.compile(r'\b(?:olha|olhe|veja|v[eê]|me v[eê]|mostra)\b.{0,30}\b(?:c[aâ]mera|webcam)\b|\bpela (?:c[aâ]mera|webcam)\b', re.I)
# 06/12: o AGENTE do BIM (bim_agente.py) faz uma tarefa até o fim sozinho com o modelo local. "faz a tarefa: ..." entra na FILA (com o sim) e o executor roda quando a placa está livre.
_TAREFA_AGENTE = re.compile(r'^\W*(?:bim[,\s]+)?(?:faz|fa[çc]a|executa|execute|toca|resolve|resolva|desenvolve|desenvolva)\s+(?:essa |esta |a |uma |aquela )?(?:tarefa|miss[ãa]o)'
                            r'(?:\s+sozinho)?(?:\s+para mim)?\s*[:,\-]?\s*(?P<obj>.+)$', re.I | re.S)
# 08/12 (falhas do teste ANTES de 07/12): "cria um programa que..." só falava; "edita o programa de SQL" criava um arquivo lixo
# "programa de SQL.py". Agora: criar do zero = tarefa do agente; editar/melhorar/continuar um programa da lista = tarefa do agente
# trabalhando numa CÓPIA do programa real (base), que só vira proposta (aplicar com o sim).
_PROGRAMAR_ZERO = re.compile(r'^\W*(?:bim[,\s]+)?(?:cria|crie|criar|faz|fa[çc]a|fazer|monta|monte|desenvolve|desenvolva|programa|programe|escreve|escreva|constr[oó]i|construa)\s+'
                             r'(?:pra mim |para mim )?(?:um|uma|o|a)\s+(?:novo |nova |pequeno |pequena )?'
                             r'(?:programa|programinha|script|site|p[aá]gina|jogo|joguinho|ferramenta|app|aplicativo|calculadora|fun[çc][aã]o|tela|sistema)\b(?P<obj>.*)$', re.I | re.S)
_EDITAR_PROG = re.compile(r'^\W*(?:bim[,\s]+)?(?P<verbo>edita|edite|editar|ajusta|ajuste|melhora|melhore|arruma|arrume|corrige|corrija|conserta|conserte|muda|mude|'
                          r'acrescenta|acrescente|adiciona|adicione|coloca|coloque|p[oõ]e|ponha|continua|continue|termina|termine)\s+'
                          r'(?:no |na |o |a |os |as )?(?:programa |tela |site |jogo |app )?(?:d[oa]s? |de )?(?P<resto>.+)$', re.I | re.S)


def _programa_da_frase(texto):
    """'edita o programa de SQL: ...' -> (pasta do código do programa, nome) usando a mesma busca do gerente (qualquer pasta de E:\\PROJETOS)."""
    try:
        import bim_conversas
        import bim_agente
        import bim_gerente
        f = bim_conversas.programa_qualquer(texto)
        if not f:
            return None, None
        p = bim_gerente.pasta_do_programa(f)
        if not p:
            return None, None
        return bim_agente.pasta_de_codigo(p), f['nome']
    except Exception:
        return None, None


def _pasta_explicita(texto):
    """Aceita um caminho absoluto citado pelo Douglas e o transforma em base do agente.

    Antes, "no projeto C:\\..." era ignorado e a tarefa virava um projeto solto no
    workspace. Só são aceitas as duas raízes de projetos conhecidas.
    """
    m = re.search(r'\b(?:projeto|programa|pasta)\s+([A-Za-z]:\\[^\n,;]+)', str(texto or ''), re.I)
    if not m:
        return None, None
    caminho = os.path.abspath(m.group(1).strip().rstrip('. '))
    permitidas = (os.path.abspath(r'C:\Users\Douglas\Documents\GitHub'), os.path.abspath(r'E:\PROJETOS'))
    def dentro(alvo, raiz):
        try:
            return os.path.commonpath((os.path.normcase(alvo), os.path.normcase(raiz))) == os.path.normcase(raiz)
        except (ValueError, OSError):
            return False
    if not os.path.isdir(caminho) or not any(dentro(caminho, raiz) for raiz in permitidas):
        return None, None
    try:
        import bim_agente
        return bim_agente.pasta_de_codigo(caminho), os.path.basename(caminho)
    except Exception:
        return caminho, os.path.basename(caminho)


_TAREFA_STATUS = re.compile(r'\b(?:como est[áa]|como foi|como ficou|status d[ao]s?|o que (?:o bim )?fez (?:na|da|nas|das)|j[áa] terminou)\s+(?:a |as |essa |aquela |aquelas )?(?:tarefa|tarefas|miss[ãa]o)\b', re.I)
_APLICAR_PROPOSTA = re.compile(r'\b(?:aplica|aplique|aplicar|confirma|confirme)\b.{0,50}\b(?:proposta|mudan[çc]as?)\b(?:.{0,50}\b(?:tarefa|agente)\b)?', re.I)
_DESFAZER_PROPOSTA = re.compile(r'\b(?:desfaz|desfa[çc]a|desfazer|reverte|reverta|volta)\b.{0,50}\b(?:proposta|mudan[çc]as?|tarefa)\b', re.I)
# 06/12: A CAIXA DO CLAUDE (bim_claude.py): "avisa o Claude que ...", "pergunta pro Claude ..." guardam a mensagem (com o sim); "o que o Claude respondeu?" fala as respostas novas.
_PARA_CLAUDE = re.compile(r'^\W*(?:bim[,\s]+)?(?P<verbo>avisa|avise|diz|diga|fala|fale|manda|mande|pergunta|pergunte|pede|pe[çc]a|escreve|escreva|deixa recado)\s+(?:isso\s+|uma mensagem\s+|um recado\s+)?(?:(?:para|pra|pro|ao|a)\s+)?(?:o\s+)?claude\s*[:,\-]?\s*(?:que\s+)?(?P<msg>.+)$', re.I | re.S)
_CLAUDE_RESP = re.compile(r'\b(?:o que o claude (?:respondeu|disse|falou)|tem (?:alguma )?resposta do claude|o claude (?:j[áa] )?respondeu|(?:alguma )?resposta do claude)\b', re.I)
_VISAO_MODELOS = ('qwen2.5vl:7b', 'llama3.2-vision:11b', 'minicpm-v:8b', 'llava:7b', 'llava')
_TELA_FAKE = os.environ.get('BIM_ACOES_TELA_FAKE')      # testes: caminho de uma imagem no lugar da tela de verdade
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
    if not t.strip():
        return False
    # Pedidos de desenvolvimento são naturalmente longos. Antes, o teto de 400
    # caracteres desviava exatamente esses pedidos para a conversa comum, que
    # respondia "vou fazer" sem criar tarefa alguma.
    if _TAREFA_AGENTE.match(t) or _TAREFA_STATUS.search(t) or _PROGRAMAR_ZERO.match(t) or _APLICAR_PROPOSTA.search(t) or _DESFAZER_PROPOSTA.search(t):
        return True
    if _EDITAR_PROG.match(t) and _programa_da_frase(t)[0]:
        return True
    if len(t) > 2000:
        return False
    if _HORA.search(t) or _LEMBRAR.search(t) or _AGENDA_VER.search(t) or _VER_TELA.search(t) or _VER_CAMERA.search(t):
        return True
    if _PARA_CLAUDE.match(t) or _CLAUDE_RESP.search(t):
        return True
    pal = set(_norm(t).split())
    if bim_agenda and (_CANCELAR_LEMBRETE.search(t) or (len(t) <= 80 and _ADIAR.search(t))):
        return True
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
_ENFEITE = {'olhar', 'ver', 'o', 'a', 'senhor', 'por', 'favor', 'mesmo', 'agora', 'bim', 'jarvis', 'obrigado', 'pode', 'fazer', 'criar', 'rodar', 'anotar',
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


# 01/12 (pesquisa profunda, lacuna nº 1 do BIM): o BIM fala "Posso? Diga sim ou não" com o microfone aberto; o eco da própria voz, ou um vídeo
# falando "sim", não pode aprovar nada. Duas travas por CÓDIGO e um registro de auditoria de cada plano, resposta e execução.
_MIN_ESPERA_SIM = float(os.environ.get('BIM_ACOES_MIN_ESPERA') or 2.0)       # segundos: um "sim" antes disso é eco/ruído (a pergunta nem terminou)
_ECO = re.compile(r'\bdiga (s[oó] )?sim\b|\bposso\b|\bsim ou n[ãa]o\b|\bvou (criar|anotar|rodar|te lembrar|tirar|olhar)\b|\bn[ãa]o entendi\b', re.I)
AUDITORIA = os.environ.get('BIM_ACOES_AUDITORIA') or r'E:\NERAEL_GEP\bim_auditoria'


def _auditar(evento, **dados):
    """Uma linha por evento em AUDITORIA\\acoes_AAAAMM.jsonl (plano, resposta falada, execução, cancelamento, eco ignorado). Nunca levanta erro."""
    try:
        os.makedirs(AUDITORIA, exist_ok=True)
        linha = {'quando': time.strftime('%Y-%m-%dT%H:%M:%S'), 'evento': evento}
        for k, v in dados.items():
            linha[k] = (str(v)[:300] if not isinstance(v, (int, float, bool, type(None))) else v)
        with open(os.path.join(AUDITORIA, 'acoes_%s.jsonl' % time.strftime('%Y%m')), 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(linha, ensure_ascii=False) + '\n')
    except Exception:
        pass


def _guardar(acao, resumo, dados, pergunta, palavra):
    global _PENDENTE
    with _TRAVA:
        _PENDENTE = {'acao': acao, 'resumo': resumo, 'dados': dados, 'em': time.time(), 'tentativas': 0}
    _auditar('plano', acao=acao, resumo=resumo)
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
    for padrao in (r'\b(?:todos os dias [úu]teis|todo dia [úu]til|nos dias [úu]teis|dias [úu]teis|de segunda a sexta|todos os dias|todo dia|diariamente)\b',
                   r'\btod[oa]s?(?: as)? (?:segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)s?(?:-feira)?\b',
                   r'\b(?:daqui|em|dentro) (?:a |de )?(?:meia hora|\w+ (?:minutos?|horas?|dias?))\b',
                   r'\bdepois de amanh[ãa]\b', r'\bamanh[ãa]\b', r'\bhoje\b', r'\b(?:na|no|para a|para o)? ?(?:segunda|ter[çc]a|quarta|quinta|sexta|s[áa]bado|domingo)(?:-feira)?\b',
                   r'\b[àa]s? \d{1,2}(?:\s*(?:h|:)\s*\d{0,2}|\s*horas?)?(?: da (?:manh[ãa]|tarde|noite|madrugada))?\b', r'\bao? meio[- ]dia\b', r'\b[àa] meia[- ]noite\b',
                   r'\bdia \d{1,2}(?: de [a-zç]+)?\b', r'\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b', r'\b(?:de|da|à|a) (?:manh[ãa]|tarde|noite)\b'):
        c = re.sub(padrao, ' ', c, flags=re.I)
    c = re.sub(r'^\s*(?:de|que|para|pra)\s+', '', re.sub(r'\s+', ' ', c).strip(' .,'), flags=re.I)
    return c.strip(' .,')[:_MAX_NOTA]


def _planejar_agenda(texto, conteudo, quando, repete=None):
    """Plano de um lembrete com data e hora (o CÓDIGO entendeu o `quando`; o modelo só deu o texto). Nada é gravado aqui.
    `repete` = bim_agenda.interpretar_repeticao(...): "toda segunda às 8", "todo dia às 7", "nos dias úteis às 9"."""
    lembrete = _texto_do_lembrete(texto, conteudo)
    if not lembrete:
        return {'ok': True, 'feito': {'acao': 'agendar'}, 'falas': [_fala('Não entendi do que lembrar. Diga de novo.', 'LEMBRAR', 'curioso')]}
    falado = bim_agenda.falar_quando(quando)
    if repete:
        falado = '%s, às %s' % (bim_agenda.falar_repeticao(repete), falado.split(', às ', 1)[-1])
    return _guardar('agendar', '%s: %s' % (falado, lembrete), {'texto': lembrete, 'quando': quando.strftime('%Y-%m-%dT%H:%M'), 'repete': repete},
                    'Vou te lembrar %s: %s. Posso? Diga sim ou não.' % (falado, lembrete[:140]), 'AGENDAR')


_ADIAR = re.compile(r'^\W*(?:(?:bim|jarvis)[,\s]+)?(?:adia|adie|soneca|me avisa de novo|me lembra de novo)\b', re.I)      # só no imperativo, no começo da frase
_CANCELAR_LEMBRETE = re.compile(r'\b(cancela|cancele|apaga|apague|tira|tire|remove|remova|esquece|esque[çc]a)\b.{0,30}\blembretes?\b', re.I)


def _adiar(texto):
    """Soneca do último lembrete falado: "adia meia hora", "adia 15 minutos", "adia 2 horas", "adia pra amanhã". Sem "sim": só mexe na agenda do BIM."""
    quando = bim_agenda.interpretar_quando(re.sub(r'^.*?\b(?:adia|adie|adiar|soneca|me avisa de novo|me lembra de novo)\b\s*(?:por|para|pra|em)?\s*', 'daqui a ', str(texto), flags=re.I)) \
        if re.search(r'\bmeia hora\b|\b(?:\d+|um|uma|dois|duas|tr[eê]s|quatro|cinco|dez|quinze|vinte|trinta) (?:min|hora|dia)', str(texto), re.I) else None
    if quando is None:
        quando = bim_agenda.interpretar_quando(str(texto))
    if quando is None:
        return {'ok': True, 'feito': {'acao': 'adiar', 'sem_quando': True},
                'falas': [_fala('Adiar para quando? Diga, por exemplo: adia meia hora, ou adia 2 horas.', 'ADIAR', 'curioso')]}
    minutos = max(1, int((quando - datetime.datetime.now()).total_seconds() // 60) + 1)
    item = bim_agenda.adiar_ultimo(minutos)
    if not item:
        return {'ok': True, 'feito': {'acao': 'adiar', 'sem_lembrete': True}, 'falas': [_fala('Não tenho nenhum lembrete recente para adiar.', 'ADIAR', 'grave')]}
    _auditar('adiado', texto=item['texto'], para=item['quando'])
    return {'ok': True, 'feito': {'acao': 'adiar', 'id': item['id'], 'quando': item['quando']},
            'falas': [_fala('Combinado. Eu te lembro de novo %s: %s.' % (bim_agenda.falar_quando(datetime.datetime.strptime(item['quando'], '%Y-%m-%dT%H:%M')), item['texto'][:100]), 'ADIEI')]}


def _planejar_cancelar_lembrete(texto):
    pal = [w for w in _norm(re.sub(r'^.*?\blembretes?\b', '', str(texto), flags=re.I)).split() if w not in _PARADAS and len(w) >= 3]
    if not pal:
        return {'ok': True, 'feito': {'acao': 'cancelar_lembrete'}, 'falas': [_fala('Qual lembrete? Diga uma palavra dele, por exemplo: cancela o lembrete da bateria.', 'QUAL', 'curioso')]}
    alvo = [i for i in bim_agenda.pendentes(500) if all(w in bim_agenda._n(i['texto']) for w in pal)]
    if not alvo:
        return {'ok': True, 'feito': {'acao': 'cancelar_lembrete', 'achou': 0}, 'falas': [_fala('Não achei nenhum lembrete pendente com %s.' % ' '.join(pal), 'NÃO ACHEI')]}
    return _guardar('cancelar_lembrete', '%d lembrete(s) com %s' % (len(alvo), ' '.join(pal)), {'palavras': pal, 'quantos': len(alvo)},
                    'Vou apagar %d lembrete%s com %s: %s. Posso? Diga sim ou não.' % (len(alvo), '' if len(alvo) == 1 else 's', ' '.join(pal), alvo[0]['texto'][:100]), 'APAGAR')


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


def _capturar_tela():
    """Foto da tela inteira em JPEG base64, no máximo 1280 px de largura, SÓ na memória (nada vai para o disco). Levanta erro se não der."""
    import base64
    import io
    from PIL import Image
    fake = os.environ.get('BIM_ACOES_TELA_FAKE')
    if fake:
        im = Image.open(fake)
    else:
        from PIL import ImageGrab
        im = ImageGrab.grab(all_screens=False)
    im = im.convert('RGB')
    if im.width > 1280:
        im = im.resize((1280, max(1, int(im.height * 1280 / im.width))))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=82)
    return base64.b64encode(buf.getvalue()).decode('ascii')


def _modelo_visao():
    try:
        with urllib.request.urlopen(bim_maestro.OLLAMA + '/api/tags', timeout=10) as r:
            nomes = [m['name'] for m in json.loads(r.read().decode('utf-8')).get('models', [])]
    except Exception:
        return None
    pref = os.environ.get('BIM_VISAO_MODELO')
    for m in ([pref] if pref else []) + list(_VISAO_MODELOS):
        if m in nomes:
            return m
    return None


def _cortar_frase(s, limite=380):
    s = re.sub(r'[*_#`>\[\]{}|~]', '', str(s or '')).strip()
    s = re.sub(r'\s+', ' ', s)
    if len(s) <= limite:
        return s
    corte = max(s.rfind('. ', 0, limite), s.rfind('! ', 0, limite), s.rfind('? ', 0, limite))
    return s[:corte + 1] if corte > 60 else s[:limite].rstrip() + '...'


def _olhar_a_tela(pergunta):
    """Tira a foto da tela (memória), pede ao modelo de visão local e fala a resposta. Nada é salvo; a imagem só vai para o Ollama local."""
    try:
        b64 = _capturar_tela()
    except Exception as e:
        return {'ok': True, 'feito': {'acao': 'ver_tela', 'erro': 'captura'}, 'falas': [_fala('Não consegui tirar a foto da tela agora. %s' % (
            'O programa precisa estar rodando na sua área de trabalho.' if 'grab' in str(e).lower() or 'display' in str(e).lower() else ''), 'SEM TELA', 'grave')]}
    modelo = _modelo_visao()
    if not modelo:
        return {'ok': True, 'feito': {'acao': 'ver_tela', 'erro': 'sem_modelo_visao'},
                'falas': [_fala('Não tenho um modelo de visão instalado no Ollama para olhar a tela.', 'SEM VISÃO', 'grave')]}
    sistema = ('Você é o BIM, assistente por voz do Douglas. A imagem é a tela do computador dele AGORA. Responda em português, em até 3 frases curtas, '
               'sem markdown. Diga qual programa ou janela parece estar em primeiro plano e sobre o que é. Cite só texto que você consegue LER na imagem; '
               'se não tiver certeza de algo, diga que não tem certeza. Não invente.')
    corpo = {'model': modelo, 'stream': False, 'keep_alive': '30s', 'options': {'num_ctx': 4096, 'temperature': 0.2, 'num_predict': 220},
             'messages': [{'role': 'system', 'content': sistema}, {'role': 'user', 'content': (pergunta or 'O que há na minha tela?')[:300], 'images': [b64]}]}
    try:
        q = urllib.request.Request(bim_maestro.OLLAMA + '/api/chat', data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(q, timeout=240) as r:
            resp = (json.loads(r.read().decode('utf-8')).get('message') or {}).get('content') or ''
    except Exception as e:
        return {'ok': True, 'feito': {'acao': 'ver_tela', 'erro': 'modelo', 'modelo': modelo},
                'falas': [_fala('O modelo de visão não respondeu agora. %s' % str(e)[:60], 'SEM VISÃO', 'grave')]}
    resp = _cortar_frase(resp)
    if not resp:
        return {'ok': True, 'feito': {'acao': 'ver_tela', 'erro': 'vazio', 'modelo': modelo}, 'falas': [_fala('Olhei a tela, mas o modelo não disse nada. Tente de novo.', 'VAZIO', 'grave')]}
    return {'ok': True, 'feito': {'acao': 'ver_tela', 'modelo': modelo}, 'falas': [_fala(resp, 'TELA')]}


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
    if a == 'ver_tela':
        return _olhar_a_tela(d.get('pergunta', ''))
    if a == 'claude_caixa':
        import bim_claude
        r = bim_claude.enviar(d['texto'], d.get('tipo', 'aviso'), origem='voz')
        if not r.get('ok'):
            return {'ok': True, 'feito': {'acao': a, 'erro': r.get('erro')}, 'falas': [_fala('Não consegui guardar: %s.' % r.get('erro', 'erro'), 'CAIXA', 'grave')]}
        auto = False
        try:
            auto = bim_claude.auto_em_segundo_plano(r['id'])
        except Exception:
            auto = False
        fim = ('Já estou tentando uma resposta na hora e aviso quando chegar.' if auto else
               'Quando ele responder eu aviso. Para saber, pergunte "o que o Claude respondeu".')
        return {'ok': True, 'feito': {'acao': a, 'id': r['id'], 'auto': auto},
                'falas': [_fala('Guardei na caixa do Claude, mensagem %s. %s' % (r['id'][-3:].lstrip('0'), fim), 'NA CAIXA')]}
    if a == 'tarefa_agente':
        import bim_agente
        base = None
        if d.get('pasta_base'):                                   # 08/12: tarefa num programa da lista: o agente trabalha numa cópia
            base = bim_agente.escolher_base(d['pasta_base'], d['objetivo'], d.get('programa', ''))
        r = bim_agente.enfileirar(d['objetivo'], origem='voz', base=base)
        if not r.get('ok'):
            return {'ok': True, 'feito': {'acao': a, 'erro': r.get('erro')}, 'falas': [_fala('Não consegui pôr na fila: %s.' % r.get('erro', 'erro'), 'FILA', 'grave')]}
        try:                                                      # 08/12: começa JÁ se a placa estiver livre (antes só esperava o executor)
            ra = bim_agente.rodar_agora() if not os.environ.get('BIM_ACOES_NAO_RODAR') else {'ok': False, 'motivo': 'teste'}
        except Exception as e:
            ra = {'ok': False, 'motivo': str(e)[:80]}
        if ra.get('ok'):
            fim = 'Já comecei. Pergunte "como está a tarefa" quando quiser; eu aviso quando terminar.'
        else:
            fim = 'Ficou na fila: %s. Começo assim que der e aviso quando terminar.' % ra.get('motivo', 'a placa está ocupada')
        identificador = os.path.splitext(os.path.basename(r['arquivo']))[0]
        return {'ok': True, 'feito': {'acao': a, 'arquivo': r['arquivo'], 'id': identificador, 'base': bool(base), 'rodando': bool(ra.get('ok'))},
                'falas': [_fala('Tarefa real %s registrada. %s' % (identificador, fim), 'TAREFA')]}
    if a == 'aplicar_tarefa':
        import bim_agente
        r = bim_agente.aplicar(d['tid'])
        if not r.get('ok'):
            return {'ok': True, 'feito': {'acao': a, 'id': d['tid'], 'erro': r.get('erro')},
                    'falas': [_fala('Não apliquei a proposta: %s.' % r.get('erro', 'erro desconhecido'), 'NÃO APLIQUEI', 'grave')]}
        return {'ok': True, 'feito': {'acao': a, 'id': d['tid'], 'arquivos': len(r.get('arquivos', [])), 'backup': r.get('backup')},
                'falas': [_fala('Apliquei a tarefa %s no programa real: %d arquivos. O backup está em %s.' %
                                 (d['tid'], len(r.get('arquivos', [])), r.get('backup')), 'APLICADO')]}
    if a == 'desfazer_tarefa':
        import bim_agente
        r = bim_agente.desfazer(d['tid'])
        if not r.get('ok'):
            return {'ok': True, 'feito': {'acao': a, 'id': d['tid'], 'erro': r.get('erro')},
                    'falas': [_fala('Não consegui desfazer: %s.' % r.get('erro', 'erro desconhecido'), 'ERRO', 'grave')]}
        return {'ok': True, 'feito': {'acao': a, 'id': d['tid'], 'arquivos': len(r.get('arquivos', []))},
                'falas': [_fala('Desfiz a tarefa %s e restaurei %d arquivos.' % (d['tid'], len(r.get('arquivos', []))), 'DESFEITO')]}
    if a == 'agendar':
        quando = datetime.datetime.strptime(d['quando'], '%Y-%m-%dT%H:%M')
        if quando <= datetime.datetime.now():
            return {'ok': True, 'feito': {'acao': a}, 'falas': [_fala('Essa hora já passou enquanto eu esperava o sim. Peça de novo.', 'PASSOU', 'grave')]}
        repete = d.get('repete') if isinstance(d.get('repete'), dict) else None
        item = bim_agenda.adicionar(d['texto'], quando, repete=repete)
        falado = bim_agenda.falar_quando(quando)
        if repete:
            falado = '%s, às %s' % (bim_agenda.falar_repeticao(repete), falado.split(', às ', 1)[-1])
        return {'ok': True, 'feito': {'acao': a, 'id': item['id'], 'quando': item['quando'], 'repete': bool(repete)},
                'falas': [_fala('Combinado. Eu aviso %s.' % falado, 'AGENDEI')]}
    if a == 'cancelar_lembrete':
        n = bim_agenda.cancelar_lembretes(d.get('palavras') or [])
        return {'ok': True, 'feito': {'acao': a, 'apagados': n},
                'falas': [_fala('Apaguei %d lembrete%s.' % (n, '' if n == 1 else 's') if n else 'Não havia mais nenhum lembrete com essas palavras.', 'APAGUEI')]}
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
        decorrido = (agora if agora is not None else time.time()) - p['em']
        if _ECO.search(str(texto or '')) or (c == 'sim' and decorrido < _MIN_ESPERA_SIM):      # o BIM ouviu a própria pergunta, ou um "sim" cedo demais
            _auditar('eco_ignorado', acao=p['acao'], texto=texto, segundos=round(decorrido, 2))
            return {'ok': True, 'eco': True, 'falas': [], 'feito': {'acao': p['acao'], 'eco_ignorado': True}}
        _auditar('resposta', acao=p['acao'], texto=texto, classe=c, segundos=round(decorrido, 2))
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
        _auditar('cancelado', acao=p['acao'], texto=texto)
        return {'ok': True, 'feito': {'acao': p['acao'], 'cancelado': True}, 'falas': [_fala('Tudo bem, não fiz nada.', 'CANCELEI')]}
    try:
        r = _executar(p)
    except Exception as e:
        return {'ok': True, 'feito': {'acao': p['acao'], 'erro': str(e)[:120]}, 'falas': [_fala('Não consegui fazer. O erro foi: %s.' % str(e)[:120], 'ERRO', 'grave')]}
    r.setdefault('feito', {})['confirmado_por_voz'] = True
    _auditar('executado', acao=p['acao'], resumo=p.get('resumo'), feito={k: v for k, v in r['feito'].items() if k in ('acao', 'arquivo', 'codigo', 'segundos', 'erro', 'recusado', 'modelo')})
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
    if _CLAUDE_RESP.search(t):                                  # "o que o Claude respondeu?": só lê a caixa (sem modelo)
        try:
            import bim_claude
            novas = bim_claude.respostas_novas(marcar=True)
            if novas:
                return {'ok': True, 'feito': {'acao': 'claude_resposta', 'n': len(novas)}, 'falas': [_fala(bim_claude.frase_da_resposta(r), 'CLAUDE') for r in novas[:3]]}
            return {'ok': True, 'feito': {'acao': 'claude_resposta', 'n': 0}, 'falas': [_fala(bim_claude.resumo_falado(), 'CLAUDE')]}
        except Exception as e:
            return {'ok': True, 'feito': {'acao': 'claude_resposta', 'erro': str(e)[:80]}, 'falas': [_fala('Não consegui ler a caixa do Claude agora.', 'CLAUDE', 'grave')]}
    m_claude = _PARA_CLAUDE.match(t)
    if m_claude and len(m_claude.group('msg').strip()) >= 6:      # "avisa o Claude que ...": pede o sim e guarda na caixa
        msg = re.sub(r'\s+', ' ', m_claude.group('msg')).strip()
        v = m_claude.group('verbo').lower()
        tipo = 'pergunta' if v.startswith('pergunt') else 'pedido' if v.startswith(('pede', 'pe')) else 'aviso'
        return _guardar('claude_caixa', msg[:80], {'texto': msg, 'tipo': tipo},
                        'Vou guardar na caixa do Claude: %s. Ele lê quando uma conversa dele acordar, pode levar de minutos a horas, e eu aviso quando responder. Posso? Diga sim ou não.' % msg[:160],
                        'CLAUDE')
    if _TAREFA_STATUS.search(t):                                # "como está a tarefa?": só lê (sem modelo)
        try:
            import bim_agente
            return {'ok': True, 'feito': {'acao': 'tarefa_status'}, 'falas': [_fala(bim_agente.resumo_falado(), 'TAREFAS')]}
        except Exception as e:
            return {'ok': True, 'feito': {'acao': 'tarefa_status', 'erro': str(e)[:80]}, 'falas': [_fala('Não consegui ler as tarefas do agente agora.', 'TAREFAS', 'grave')]}
    if _APLICAR_PROPOSTA.search(t):
        import bim_agente
        tarefa = bim_agente.ultima_com_proposta(aplicada=False)
        if not tarefa:
            return {'ok': True, 'feito': {'acao': 'aplicar_tarefa', 'sem_proposta': True},
                    'falas': [_fala('Não há proposta concluída esperando aplicação.', 'SEM PROPOSTA')]}
        qtd = len(tarefa.est.get('propostas_base') or [])
        return _guardar('aplicar_tarefa', tarefa.est['id'], {'tid': tarefa.est['id']},
                        'A tarefa %s terminou e propõe mudar %d arquivos do programa real. Há backup e opção de desfazer. Posso aplicar? Diga sim ou não.' %
                        (tarefa.est['id'], qtd), 'APLICAR')
    if _DESFAZER_PROPOSTA.search(t):
        import bim_agente
        tarefa = bim_agente.ultima_com_proposta(aplicada=True)
        if not tarefa:
            return {'ok': True, 'feito': {'acao': 'desfazer_tarefa', 'sem_aplicada': True},
                    'falas': [_fala('Não há tarefa aplicada para desfazer.', 'SEM TAREFA')]}
        return _guardar('desfazer_tarefa', tarefa.est['id'], {'tid': tarefa.est['id']},
                        'Vou restaurar pelo backup a tarefa aplicada %s. Posso desfazer? Diga sim ou não.' % tarefa.est['id'], 'DESFAZER')
    m_ed = _EDITAR_PROG.match(t)
    if m_ed and not _TAREFA_AGENTE.match(t):                    # 08/12: mexer num programa DA LISTA = agente na cópia (nunca cria arquivo solto)
        pasta, nome = _programa_da_frase(t)
        if pasta:
            obj = re.sub(r'\s+', ' ', t).strip()
            if re.match(r'(continu|termin)', m_ed.group('verbo'), re.I):      # "continua o ASTRAL": o que falta vem das conversas e do ESTADO.md
                try:
                    import bim_conversas
                    st = bim_conversas.estado_do_programa(t)
                    itens = [x['frase'] for x in (st or {}).get('falta', [])[:3]]
                    if itens:
                        obj += '. O que falta (das conversas e do ESTADO.md): ' + ' | '.join(i[:200] for i in itens)
                    elif (st or {}).get('precisa_do_doug'):
                        return {'ok': True, 'feito': {'acao': 'tarefa_agente', 'so_do_doug': True},
                                'falas': [_fala('No %s o que falta depende do senhor: %s' % (nome, st['precisa_do_doug'][0]['frase'][:160]), 'DOUG', 'enfatico')]}
                except Exception:
                    pass
            try:
                import bim_gerente
                proib = bim_gerente.pedido_proibido(obj)
            except Exception:
                proib = None
            if proib:
                return {'ok': True, 'feito': {'acao': 'tarefa_agente', 'recusado': proib.get('regra')},
                        'falas': [_fala('Não vou fazer: bate de frente com a regra %s. %s' % (proib.get('regra'), proib.get('texto_regra')), 'REGRA', 'grave')]}
            return _guardar('tarefa_agente', obj[:80], {'objetivo': obj, 'pasta_base': pasta, 'programa': nome},
                            'Vou trabalhar numa cópia do %s: %s. Testo sozinho, tento outro jeito se der erro, e no fim te mostro o que mudou para você '
                            'aplicar ou não. O programa real só muda com o seu sim. Posso? Diga sim ou não.' % (nome, obj[:140]), 'TAREFA')
    m_zero = _PROGRAMAR_ZERO.match(t)
    if m_zero and not _TAREFA_AGENTE.match(t) and len(t.strip()) >= 20:   # 08/12: "cria um programa que..." = tarefa do agente, do zero
        obj = re.sub(r'\s+', ' ', t).strip()
        return _guardar('tarefa_agente', obj[:80], {'objetivo': obj},
                        'Vou fazer isso do zero com o meu agente: escrevo, testo, corrijo o que der erro e te aviso quando terminar, com o relatório. '
                        'Posso começar? Diga sim ou não.', 'TAREFA')
    m_tarefa = _TAREFA_AGENTE.match(t)
    if m_tarefa and len(m_tarefa.group('obj').strip()) >= 15:    # "faz a tarefa: ...": pede o sim e põe na fila do agente (o executor roda com o modelo local)
        obj = re.sub(r'\s+', ' ', m_tarefa.group('obj')).strip()
        pasta, nome = _pasta_explicita(obj)
        try:
            import bim_gerente
            proib = bim_gerente.pedido_proibido(obj)
        except Exception:
            proib = None
        if proib:
            return {'ok': True, 'feito': {'acao': 'tarefa_agente', 'recusado': proib.get('regra')},
                    'falas': [_fala('Não vou fazer essa tarefa: bate de frente com a regra %s. %s' % (proib.get('regra'), proib.get('texto_regra')), 'REGRA', 'grave')]}
        return _guardar('tarefa_agente', obj[:80], {'objetivo': obj, 'pasta_base': pasta, 'programa': nome} if pasta else {'objetivo': obj},
                        'Vou pôr essa tarefa na fila do meu agente%s: %s. Ele faz sozinho, com o modelo local, quando a placa estiver livre, e programa real só recebe proposta. Posso? Diga sim ou não.' %
                        ((' sobre uma cópia de ' + nome) if pasta else '', obj[:140]),
                        'TAREFA')
    if _VER_CAMERA.search(t):                                   # câmera: não uso sem autorização do doug (decisão registrada)
        return {'ok': True, 'feito': {'acao': 'ver_camera', 'recusado': 'sem autorização'},
                'falas': [_fala('Ainda não uso a câmera: isso precisa da sua autorização, e você não liberou. A tela eu consigo olhar, se você pedir.', 'CÂMERA', 'grave')]}
    if _VER_TELA.search(t) and not _VER_CAMERA.search(t):       # tela: só depois do "sim" (a tela pode ter coisa privada)
        return _guardar('ver_tela', 'olhar a tela agora', {'pergunta': re.sub(r'\s+', ' ', t).strip()[:200]},
                        'Vou tirar uma foto da sua tela agora e olhar com o modelo de visão. A foto não fica salva. Posso? Diga sim ou não.', 'OLHAR')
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
        itens = '; '.join('%s: %s' % ((('%s, às %s' % (bim_agenda.falar_repeticao(i['repete']), bim_agenda.falar_quando(datetime.datetime.strptime(i['quando'], '%Y-%m-%dT%H:%M'), agora).split(', às ', 1)[-1]))
                                       if isinstance(i.get('repete'), dict) else bim_agenda.falar_quando(datetime.datetime.strptime(i['quando'], '%Y-%m-%dT%H:%M'), agora)), i['texto'][:80]) for i in p[:4])
        return {'ok': True, 'feito': {'acao': 'ver_agenda', 'quantos': len(p)},
                'falas': [_fala('Você tem %d lembrete%s. Os próximos: %s.' % (len(p), '' if len(p) == 1 else 's', itens), 'AGENDA')]}
    if bim_agenda and len(t) <= 160 and _CANCELAR_LEMBRETE.search(t):         # "cancela o lembrete da bateria": pede o sim
        return _planejar_cancelar_lembrete(t)
    if bim_agenda and len(t) <= 80 and _ADIAR.search(t) and not _LEMBRAR.search(t):       # "adia meia hora" (soneca do último lembrete falado)
        return _adiar(t)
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
        return _planejar_agenda(t, str(d.get('conteudo') or ''), quando, bim_agenda.interpretar_repeticao(t) if bim_agenda else None)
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
