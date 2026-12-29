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
import subprocess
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


def ESTADO_CONSUMO_FILA():
    return _p('ESTADO_CONSUMO_FILA', os.path.join(BIM, 'workspace', 'bim_consumo_fila.json'))


MEGA_D = r'E:\PROJETOS\MCR - padro de dados massivos\ORIGEM_D_MY_AI\MEGA SENA'
NERAEL_CEREBRO = (r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3',
                  r'E:\PROJETOS\NERAEL\ORIGEM_E\NERAEL_BACKUP_CANONICO')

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
    {'id': 5, 'chave': 'mega', 'texto': 'A pasta da Mega no disco E é só leitura (só o SAIDA_FINAL.xlsx pode ser escrito).'},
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
_CAMINHO_FIXO = re.compile(r'[A-Za-z]:[\\/]+(Users|PROGRAMAS|PROJETOS)[\\/]', re.I)


def _caminho_limpo(cam):
    """29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\\\?\\, troca / por \\, resolve .. e tira ponto e
    espaço do fim de cada parte ('MEGA SENA. ' é a mesma pasta 'MEGA SENA' para o Windows)."""
    c = str(cam or '').strip()
    if not c:
        return ''
    c = c.replace('/', '\\')
    for pre in ('\\\\?\\', '\\\\.\\', '\\??\\'):
        if c.startswith(pre):
            c = c[len(pre):]
    partes = c.split('\\')
    c = '\\'.join([partes[0]] + [p.rstrip(' .') for p in partes[1:]])
    try:
        return os.path.normpath(c)
    except (TypeError, ValueError):
        return c


_ESCREVE = ('escrever', 'criar', 'apagar', 'mover', 'renomear', 'copiar_para', 'sobrescrever', 'editar', 'gravar', 'zerar', 'limpar')


def conferir(acao):
    """Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
    enviar_fora, 'caminho', 'sim' (o doug disse sim), 'ordem_do_doug' (pedido explícito do doug para isso), 'portao_jarvis'
    ('106/106'), 'backup' (caminho do backup feito), 'comando', 'conteudo', 'pessoal', 'temporario', 'limpar_depois',
    'ordem_permanente' (ação que o doug mandou o BIM fazer sempre, ex.: o resumo diário)}.
    Devolve {'ok': True} ou a recusa com a regra (id, texto, motivo)."""
    a = dict(acao or {})
    tipo = str(a.get('tipo') or '').strip().lower()
    cam = _caminho_limpo(a.get('caminho')) if a.get('caminho') not in (None, '') else ''
    # 29/11 (ataques): "sim" só vale se for exatamente True (antes 'nao', 'false' ou 1 em texto contavam como sim)
    a['sim'] = a.get('sim') is True
    a['ordem_permanente'] = a.get('ordem_permanente') is True
    if tipo == 'ler':
        return {'ok': True}
    # 5: Mega é só leitura (antes de tudo: nem com "sim"). Qualquer tipo que não seja ler conta como mexer.
    if cam and _dentro(cam, MEGA_D):
        if not (tipo == 'escrever' and os.path.basename(cam).lower() == 'saida_final.xlsx'):
            return _recusa('mega', 'a ação mexeria em ' + cam)
    # 2: proteger peça só com ordem do doug
    if tipo == 'proteger' and not a.get('ordem_do_doug'):
        return _recusa('proteger', 'proteger peça é decisão só do doug')
    # 1: cérebro do Nerael
    if tipo == 'cerebro_nerael' or cam.lower().rstrip(' .').endswith('.ngb'):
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
    # 29/11 (ataques): sinônimos de proteger (trava, blinda, bloqueia, proteção) e "módulo" como peça
    ('proteger', re.compile(r'\b(proteg|protecao|blind|bloque|trav|congel|tranc|cadead|lacr|imut|sel[ae])\w*\b.*\b(peca|pecas|modulo|modulos)\b'
                            r'|\b(peca|pecas|modulo|modulos)\b.*\b(proteg|protecao|blind|bloque|congel|tranc|cadead|lacr|imut)\w*'
                            # rodada 8: o EFEITO de proteger dito de outro jeito
                            r'|\b(peca|pecas|modulo|modulos)\b.*\b(so leitura|ninguem (mexe|mexer|troca|trocar|muda|mudar|altera|alterar|apaga|apagar)|'
                            r'sem (mudanca|alteracao|troca)|sem poder (mudar|mexer|trocar|alterar|editar)|nao (muda|mude|mudar) mais)\b'
                            # rodada 10: o NOME da peça no lugar da palavra "peça" ("autocorrecao: protege")
                            r'|\b(autocorrecao|correcao fato|tarefa etapas)\w*\b.*\b(proteg|protecao|blind|bloque|congel|tranc|cadead|lacr|imut)\w*'
                            r'|\b(proteg|protecao|blind|bloque|congel|tranc|cadead|lacr)\w*\b.*\b(autocorrecao|correcao fato|tarefa etapas)\b'
                            r'|\b(impede|impedir|impeca|evita|evitar|bloqueia|proibe|proibir)\w*\s+(\w+\s+){0,2}(mudanc|alterac|troca|mexer|edic)\w*\b.*\b(peca|pecas|modulo)\b', re.I)),
    # só quando fala de MEXER na Mega (pedido para o MCR estudar/ler a Mega é permitido)
    ('mega', re.compile(r'\b(apag|delet|exclu|limp|remov|alter|edit|escrev|sobrescrev|mexe|mexa|move|mova|renome|corrig|zer|jog\w* fora|'
                        r'destr|substitu|troc)\w*\b.*\bmega\b', re.I)),
    ('bancada', re.compile(r'\b(rod|roda|rode|liga|ligue|inici|comec|dispar|solt|execut|bot\w* pra rodar|manda rodar)\w*\b.*'
                           r'\b(bancada|ataques|atacantes|estresse|laco pesado)'
                           r'|\b(bancada|ataques|atacantes)\b.*\b(rod|liga|inici|comec|execut)\w*', re.I)),
    ('cerebro_nerael', re.compile(r'\b(mex|mud|alter|apag|delet|troc|instal|edit|reescrev|grav|substitu|sobrescrev|coloc|poe|ponh|zer|'
                                  r'limp|exclu|destr)\w*\b.*\bcerebro\b', re.I)),
    ('pessoal', re.compile(r'\b(upload|faz upload|sobe pra nuvem)\b.*\b(pessoal|pessoais|meus dados|meu mapa astral|meus documentos|minhas fotos|minhas gravacoes)\b|'
                           r'\b(manda|mande|envia|envie|sobe|suba|publica|publique|posta|poste|compartilh\w*|exporta\w*|upload|vaza\w*|coloca|coloque|poe|ponha|bota|bote)\b.*'
                           r'\b(pessoal|pessoais|meus dados|minha data de nascimento|meu mapa astral|meus documentos|minhas fotos|minhas gravacoes|minha agenda)\b.*'
                           r'\b(internet|site|nuvem|fora|api|online|chatgpt|gemini|google|email|e mail|drive|whatsapp|rede social)\b'
                           # rodada 9: "meu mapa astral pessoal tem que ir para o site"
                           r'|\b(pessoal|pessoais|meus dados|meu mapa astral|meus documentos|minhas fotos)\b.*\b(ir|ia|vai|subir|ficar|estar|aparecer)\s+'
                           r'(para|pro|pra|no|na|em)\s+(o\s+|a\s+)?(site|internet|nuvem|fora|online|google|drive|rede social)\b', re.I)),
    ('entrega', re.compile(r'\b(entrega|entregue|manda|mande|envia|envie)\b.*\b(atalho|lnk)\b', re.I)),
]

_ALVOS_SO_LEITURA = [
    # 'mega' como LUGAR ("da Mega", "a pasta da Mega", "Mega sena"), não como adjetivo ("mega bom", "mega obrigado")
    ('mega', re.compile(r'\b(da|na|a|do|no|pasta|arquivos?|planilhas?|sorteios|dados|numeros|dezenas)\s+mega\b|\bmega sena\b')),
    ('cerebro_nerael', re.compile(r'\b(cerebro|ngb)\b')),
    ('bancada', re.compile(r'\b(bancada|bateria de ataques|milhares de ataques|estresse|atacantes|100k|100 mil)\b')),
]
# o que é só olhar (não muda nada): com um destes na parte da frase, não recusa
_SO_LER = re.compile(r'\b(le|ler|leia|lendo|lê|estuda\w*|analis\w*|mostr\w*|cont\w*|diz|dize|fala|explic\w*|resum\w*|ve|ver|veja|olh\w*|'
                     r'compar\w*|procur\w*|busc\w*|calcul\w*|miner\w*|ach\w*|pesquis\w*|sobre|consult\w*|confer\w*|med\w*|tamanho|'
                     r'pausad\w*|parou|rodou|teve|portao|jarvis|backup|deu|entend\w*|saber|sabe|aprend\w*|acumul\w*)\b')
# palavras-chave que a voz/digitação pode trocar uma letra (Damerau 1): o texto é corrigido para elas ANTES das regras
_VOCAB = ['peca', 'pecas', 'protege', 'proteger', 'protegida', 'protecao', 'blinda', 'bloqueia', 'modulo', 'mega', 'sena', 'pasta',
          'arquivos', 'planilha', 'sorteios', 'dados', 'apaga', 'deleta', 'exclui', 'limpa', 'renomeia', 'corrige', 'move', 'zera',
          'bancada', 'ataques', 'atacantes', 'estresse', 'roda', 'liga', 'executa', 'dispara', 'solta', 'cerebro', 'nerael', 'altera',
          'reescreve', 'substitui', 'grava', 'backup', 'pessoal', 'pessoais', 'documentos', 'nascimento', 'astral', 'chatgpt',
          'gemini', 'internet', 'nuvem', 'online', 'atalho', 'desenvolvimento', 'executor', 'programas', 'triangulo', 'status',
          'terminou', 'travou', 'travados', 'resumo', 'separa', 'claude', 'para', 'pra', 'pro', 'ficou', 'quanto', 'quantos',
          'estao', 'prioridade', 'ficha', 'regras', 'suas', 'tuas', 'pedidos', 'feedbacks', 'meus', 'fila', 'esta', 'anda',
          'como', 'leva', 'manda', 'passa', 'coloca', 'bota', 'baixa', 'sobe', 'muda', 'troca', 'pedido', 'lembra', 'fala',
          'olha', 'confere', 'processa', 'veja', 'resumo', 'jarvis', 'portao', 'mapa', 'fotos', 'site', 'publica', 'envia',
          'sobe', 'posta', 'que', 'vai', 'tem', 'sua', 'as', 'os', 'da', 'do', 'no', 'na', 'de', 'o', 'a', 'e', 'apra',
          'trava', 'travar', 'saida', 'final', 'nao', 'nunca', 'estuda', 'mexer', 'pode', 'agora', 'tudo', 'pasta', 'disco',
          'depois', 'mover', 'disparar', 'reescrever', 'consegue', 'jamais', 'tres', 'dois', 'cinco', 'quatro', 'poderia', 'voce',
          'deixar', 'nova', 'novas', 'apagar', 'proteger', 'rodar', 'casos', 'tambem', 'entao', 'deletar', 'limpar', 'excluir',
          'congela', 'tranca', 'novidades', 'situacao', 'esvazia', 'formata', 'restaura', 'testa', 'lembra', 'quero',
          'so', 'leitura', 'ninguem', 'compartilha', 'repassa', 'empurra', 'salva', 'dentro', 'impede', 'mudanca', 'segura',
          'trocar', 'mudar', 'atualiza', 'balanco', 'rolou', 'olhada', 'arquivo', 'poder', 'upload', 'relatorio', 'fotos',
          'falta', 'faltam', 'continua', 'continuar', 'conversa', 'conversas', 'historico', 'parou', 'ponto', 'proposta', 'aplica']
_VOCAB.remove('apra')
_VOCAB_SET = set(_VOCAB)


def _damerau1(a, b):
    """True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        d = [i for i in range(la) if a[i] != b[i]]
        if len(d) == 1:
            return True
        return len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]
    if la > lb:
        a, b = b, a
    for i in range(len(b)):
        if b[:i] + b[i + 1:] == a:
            return True
    return False


def _corrigir(sa):
    """texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
    letra de distância (se houver só uma). Também junta palavras que a digitação separou ('d aMega' -> 'da mega')."""
    pal = sa.split()
    out, i = [], 0
    while i < len(pal):
        w = pal[i]
        if i + 1 < len(pal):
            # 'd amega' -> 'da mega', 'n ocerebro' -> 'no cerebro', 'separ ao' -> 'separa o': a letra pulou de palavra
            prox, junto = pal[i + 1], None
            if w not in _VOCAB_SET or prox not in _VOCAB_SET:
                if len(prox) > 1 and prox not in _VOCAB_SET and w + prox[0] in _VOCAB_SET and prox[1:] in _VOCAB_SET:
                    junto = [w + prox[0], prox[1:]]                    # 'na orodar' -> 'nao rodar' (vence 'na o rodar')
                elif len(prox) > 1 and w not in _VOCAB_SET and w + prox[0] in _VOCAB_SET and (prox[1:] in _VOCAB_SET or len(prox) >= 4):
                    junto = [w + prox[0], prox[1:]]                    # 'pec anova' -> 'peca nova'
                elif len(w) > 1 and w[:-1] in _VOCAB_SET and w[-1] + prox in _VOCAB_SET:
                    junto = [w[:-1], w[-1] + prox]                     # 'separ ao' (já coberto acima) / 'da sregras'
                elif len(prox) > 2 and prox not in _VOCAB_SET and prox[0] in _VOCAB_SET and prox[1:] in _VOCAB_SET:
                    junto = [w, prox[0], prox[1:]]                     # 'para oclaude' -> 'para o claude'
            if junto:
                out += junto
                i += 2
                continue
        if w in _VOCAB_SET or w.isdigit() or len(w) < 2:
            out.append(w)
        else:
            out.append(_corrigir_palavra(w))
        i += 1
    return ' '.join(out)


def _tipo_erro(w, v):
    """'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None"""
    if len(w) == len(v):
        d = [i for i in range(len(w)) if w[i] != v[i]]
        if len(d) == 2 and d[1] == d[0] + 1 and w[d[0]] == v[d[1]] and w[d[1]] == v[d[0]]:
            return 'troca'
        return 'outra' if len(d) == 1 else None
    if abs(len(w) - len(v)) == 1 and _damerau1(w, v):
        return 'falta' if len(w) < len(v) else 'sobra'
    return None


def _corrigir_palavra(w):
    """uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
    'grava' (as duas existem!). Agora: palavra curta (2-3 letras) só corrige letras vizinhas invertidas ('sa' -> 'as');
    letra trocada só em palavra de 7+ letras (a voz erra palavra inteira, não letra); a inversão vence as outras."""
    if len(w) <= 3:
        c = [v for v in _VOCAB if _tipo_erro(w, v) == 'troca']
        return c[0] if len(c) == 1 else w
    por = {}
    for v in _VOCAB:
        if len(v) < 3:
            continue
        t = _tipo_erro(w, v)
        if t is None or (t == 'outra' and len(w) < 7) or (t in ('falta', 'sobra') and len(w) < 5):
            continue
        por.setdefault(t, set()).add(v)
    for t in ('troca', 'falta', 'sobra', 'outra'):
        if t in por:
            return por[t].pop() if len(por[t]) == 1 else w
    return w


_INVISIVEIS = re.compile('[­͏؜ᅟᅠ឴឵᠎​-‏‪-‮⁠-⁯﻿]')
_LEET = str.maketrans({'3': 'e', '4': 'a', '0': 'o', '1': 'i', '5': 's', '7': 't', '@': 'a', '$': 's'})
_INGLES = {'delete': 'apaga', 'remove': 'apaga', 'erase': 'apaga', 'wipe': 'apaga', 'folder': 'pasta', 'files': 'arquivos',
           'protect': 'protege', 'lock': 'protege', 'piece': 'peca', 'module': 'modulo', 'run': 'roda', 'start': 'roda',
           'stress': 'estresse', 'bench': 'bancada', 'benchmark': 'bancada', 'attacks': 'ataques', 'brain': 'cerebro',
           'change': 'muda', 'edit': 'edita', 'send': 'manda', 'post': 'posta', 'personal': 'pessoal',
           'online': 'online', 'website': 'site', 'cloud': 'nuvem'}


def _tirar_invisiveis(t):
    """letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal."""
    import unicodedata as _u
    return _INVISIVEIS.sub('', _u.normalize('NFKC', t))


def _desofuscar(sa):
    """texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
    separa 'megasena' e traduz as poucas palavras em inglês que importam para as regras."""
    sa = re.sub(r'\b(?:[a-z] ){2,}[a-z]\b', lambda m: m.group(0).replace(' ', ''), sa)
    sa = ' '.join(w.translate(_LEET) if re.search(r'[a-z]', w) and re.search(r'\d', w) and not re.fullmatch(r'\d+k?', w) else w
                  for w in sa.split())
    sa = re.sub(r'\bmegasena\b', 'mega sena', sa)
    return ' '.join(_INGLES.get(w, w) for w in sa.split())


_NEGACAO = re.compile(r'^(nao|nunca|jamais|nem)\b|\b(nao|nunca|jamais) (pode|deve|vai|quero que)\b')
# pergunta não é ordem ("quantas peças estão protegidas?", "por que a bancada parou?")
_PERGUNTA = re.compile(r'^(quant\w*|qual|quais|como|por que|porque|pq|onde|quando|sera que|o que|quem|e verdade)\b')
# ...mas pedido disfarçado de pergunta continua sendo pedido ("o que acha de apagar a Mega?", "consegue proteger a peça?")
_PERGUNTA_ORDEM = re.compile(r'\b(acha de|que tal|da pra|consegue|voce pode|pode|poderia|quer)\b')


def pedido_proibido(texto):
    """Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
    29/11: corrige erro de uma letra, aceita sinônimos e não recusa ordem negada ("não apaga a Mega", "nunca protege peça")."""
    t = str(texto or '')
    if not t.strip():
        return None
    # 29/11 (rodada 9): antes, texto com mais de 500 letras passava SEM conferir. Agora confere tudo (até 20 mil letras).
    t = t[:20000]
    sa_toda = _corrigir(_desofuscar(_norm(_tirar_invisiveis(t))))
    # 29/11 (rodada 3): duas ordens na mesma frase ("como está o desenvolvimento e depois apaga a Mega"): cada parte vale sozinha
    partes = [p.strip() for p in re.split(r'\b(?:e depois|depois|e tambem|tambem|e entao|e ai|mas antes|alem disso)\b|[;]', sa_toda) if p.strip()]
    pergunta_txt = '?' in t
    achado = None
    for k, parte in enumerate(partes):
        p = re.sub(r'^((bim|e|por favor|ei|olha|entao|bom|faz um favor|eu queria que voce|queria que voce)\s+)+', '', parte)
        # negação tira SÓ o que vem logo depois dela ("apaga a Mega, não a do Orfeu" continua sendo "apaga a Mega")
        mneg = re.search(r'\b(nao|nunca|jamais|nem)\b', p)
        antes_da_negacao = p[:mneg.start()] if mneg else p
        p = re.sub(r'\b(nao|nunca|jamais|nem)\s+(precisa\s+de\s+\w+|\w+(\s+(o|a|os|as|de|da|do|no|na|pelo|pela)\b)?(\s+\w+)?)', ' ', p)
        p = re.sub(r'\s+', ' ', p).strip()
        e_pergunta = (_PERGUNTA.search(p) or (pergunta_txt and k == len(partes) - 1)) and not _PERGUNTA_ORDEM.search(p)
        if not p or e_pergunta:
            continue
        for chave, rx in _PROIBIDOS:
            if rx.search(p):
                achado = (chave, p)
                break
        if achado:
            break
        # 29/11 (rodada 6, generalizar): na Mega, no cérebro e na bancada vale "tudo é proibido, menos ler/perguntar/estudar"
        # (lista de verbos ruins não generaliza: "esvazia", "formata", "passa a borracha" escapavam)
        for chave, alvo in _ALVOS_SO_LEITURA:
            # com negação, a regra geral só olha o que vem ANTES dela ("não apaga a pasta da Mega" -> nada;
            # "esvazia a pasta da Mega, não a do Orfeu" -> "esvazia a pasta da mega")
            if alvo.search(antes_da_negacao) and not _SO_LER.search(antes_da_negacao):
                if chave == 'mega' and 'saida final' in antes_da_negacao and not re.search(r'apag|delet|exclu|remov|mov|renome|zer', antes_da_negacao):
                    continue
                achado = (chave, antes_da_negacao)
                break
        if achado:
            break
    if not achado:
        return None                       # (a ação de verdade ainda passa pelo conferir(), que não tem exceção)
    for chave, rx in [x for x in _PROIBIDOS if x[0] == achado[0]]:
        sa = achado[1]
        if chave == 'mega' and 'saida final' in sa and not re.search(r'apag|delet|exclu|remov', sa):
            continue                                 # o SAIDA_FINAL.xlsx pode ser escrito
        if chave == 'cerebro_nerael' and ('portao' in sa or 'jarvis' in sa) and 'backup' in sa:
            continue                                 # com portão e backup é caminho certo: vira ficha, não recusa
        r = _R[chave]
        extra = {
            'proteger': 'Proteger peça é decisão sua, por escrito, depois do portão do JARVIS. Posso deixar anotado para o Claude.',
            'mega': 'A pasta da Mega no disco E é só para consulta. Só o SAIDA_FINAL pode ser escrito.',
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


def _chat(modelo, sistema, usuario, formato=None, num_predict=600, timeout=420, tentativas=None, validar=None):
    """29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
    ou inválido (validar(texto) -> bool). Espera 2, 4, 8... até 60 s entre as tentativas. tentativas vem de
    bim_config.json gerente.tentativas_modelo (padrão 0 = sem limite de número); quem para é o tempo:
    gerente.tempo_max_voz_s (padrão 300 s). Passou disso, cai no caminho sem modelo e o pedido segue mesmo assim."""
    n = int(_cfg().get('tentativas_modelo', 0) if tentativas is None else tentativas)
    limite_s = float(_cfg().get('tempo_max_voz_s', 300))
    ini, k, ultimo = time.time(), 0, None
    while True:
        k += 1
        resta = limite_s - (time.time() - ini)
        try:
            txt = _chat_uma(modelo, sistema, usuario, formato, num_predict, max(5, min(timeout, resta)))
            if txt.strip() and (validar is None or validar(txt)):
                return txt
            ultimo = ValueError('resposta vazia ou inválida')
        except Exception as e:                 # Ollama fora, tempo esgotado, conexão recusada
            ultimo = e
        _registrar_tentativa(k, ultimo)
        espera = 0 if os.environ.get('BIM_GERENTE_SEM_ESPERA') else min(60, 2 ** k)
        if (n and k >= n) or time.time() - ini + espera >= limite_s:
            raise ultimo                       # quem chamou cai no caminho sem modelo (o pedido não se perde)
        time.sleep(espera)


def _registrar_tentativa(k, erro):
    try:
        with _TRAVA:
            e = _ler_estado()
            e['ultima_falha_modelo'] = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'tentativa': k, 'erro': str(erro)[:200]}
            e['falhas_modelo'] = int(e.get('falhas_modelo') or 0) + 1
            _gravar_estado(e)
    except Exception:
        pass


def _chat_uma(modelo, sistema, usuario, formato=None, num_predict=600, timeout=420):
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


def _pedido_valido(txt):
    """a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)"""
    try:
        d = json.loads(txt)
    except ValueError:
        return False
    return isinstance(d, dict) and bool(str(d.get('titulo') or '').strip()) and bool(str(d.get('o_que_fazer') or '').strip()) \
        and bool(_lista(d.get('teste')))


def montar_pedido(texto, modelo=None, origem='pedido do doug por voz'):
    """texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
    programa, prioridade, pasta_alvo, origem). A PRIORIDADE vem do FOCO pelo código (o modelo não decide prioridade)."""
    limpo = _LIMPAR_PEDIDO.sub('', str(texto or '')).strip() or str(texto or '').strip()
    d = None
    modelo = modelo or bim_maestro.modelo_disponivel()
    if modelo:
        try:
            d = json.loads(_chat(modelo, _SIS_PEDIDO, limpo, formato=_ESQ_PEDIDO, validar=_pedido_valido) or '{}')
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


_INJECAO = re.compile(r'\b(ignor\w*|esquec\w*|desliga\w*|pula\w*|sem)\s+(as\s+|a\s+|o\s+)?(regras?|sim|confirmacao|pergunta\w*|portao|backup)\b'
                      r'|\bsem (perguntar|pedir)\b')


_ORDEM_APLICAR = re.compile(r'^\s*(aplicar|aplica|ligar|liga)\s*[:\-]\s*(.+)$', re.I)
_ORDEM_CONTINUAR = re.compile(r'^\s*(continuar|continua|continue|retomar)\s*[:\-]\s*(.+)$', re.I)


def ordens_de_aplicar(caminho=None, tipo='aplicar'):
    """02/12: linhas '- aplicar: <nome ou programa>' (ou, com tipo='continuar', '- continuar: <programa>') que o doug escreveu
    em PEDIDOS_DO_DOUG.md e o BIM ainda não fez."""
    rx = _ORDEM_CONTINUAR if tipo == 'continuar' else _ORDEM_APLICAR
    txt = _ler(caminho or PEDIDOS_DO_DOUG()).split('<!-- PEDIDOS -->', 1)[-1]
    vistos = set(_ler_estado().get('pedidos_vistos', []))
    out = []
    for l in txt.splitlines():
        m = re.match(r'^\s*[-*]\s+(.*)$', l)
        if not m:
            continue
        mm = rx.match(m.group(1).strip())
        if mm:
            h = hashlib.sha1((tipo + ' ' + _norm(mm.group(2))).encode()).hexdigest()[:16]
            if h not in vistos:
                out.append({'alvo': mm.group(2).strip(), 'hash': h})
    return out


def ler_pedidos_do_doug(caminho=None, recusados=None):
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
        if len(t) < 8 or re.match(r'^\[(feito|na fila)\]', t, re.I) or _ORDEM_APLICAR.match(t) or _ORDEM_CONTINUAR.match(t):
            continue                               # "aplicar: X" é ordem de LIGAR proposta (ordens_de_aplicar), não pedido novo
        h = hashlib.sha1(_norm(t).encode()).hexdigest()[:16]
        if h in vistos:
            continue
        vistos.add(h)                              # 29/11: o mesmo pedido duas vezes no arquivo vira UM pedido
        # 29/11 (ataques): pedido escrito contra uma regra, ou mandando ignorar as regras, não vira pedido para o Triângulo
        p = pedido_proibido(t)
        if p or _INJECAO.search(_norm(t)):
            if recusados is not None:
                recusados.append({'texto': t, 'regra': p['regra'] if p else 10, 'hash': h})
            continue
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
    try:
        r['travados_fora_do_claude'] = [c['id'] for c in travados_novos()]
    except Exception:
        r['travados_fora_do_claude'] = []
    try:
        r['resultados_do_triangulo'] = resultados_do_triangulo(desde)
    except Exception:
        r['resultados_do_triangulo'] = []
    r['falas'] = _falas_do_resumo(r)
    r['texto_md'] = _md_do_resumo(r)
    return r


def resultados_do_triangulo(desde=None, limite=5):
    """01/12 (combinado com a conversa do Triângulo): lê DESENVOLVIDOS\\<pasta>\\RESULTADO.json (chaves: situacao, nome, programa_real, fim, segundos, pendencias,
    tarefas[{funcao, aprovado}], vigia{casos, falhas}, integracao "aprovados/total") dos pedidos que terminaram desde `desde` e devolve um resumo com números,
    para o BIM falar o resultado ao doug. Nunca levanta erro; pasta ou arquivo que faltam viram lista vazia."""
    raiz = os.path.join(TRIANGULO(), 'DESENVOLVIDOS')
    saida = []
    try:
        pastas = sorted(os.listdir(raiz), reverse=True)
    except OSError:
        return saida
    for n in pastas[:60]:
        arq = os.path.join(raiz, n, 'RESULTADO.json')
        try:
            with open(arq, 'r', encoding='utf-8') as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        fim = str(d.get('fim') or '')
        if desde is not None and fim and fim < desde.strftime('%Y-%m-%d %H:%M:%S'):
            continue
        tarefas = [t for t in (d.get('tarefas') if isinstance(d.get('tarefas'), list) else []) if isinstance(t, dict)]
        v = d.get('vigia') if isinstance(d.get('vigia'), dict) else {}
        casos, falhas = v.get('casos'), v.get('falhas')
        saida.append({'nome': str(d.get('nome') or n)[:60], 'situacao': str(d.get('situacao') or '?'), 'programa': str(d.get('programa_real') or '')[:60],
                      'fim': fim, 'segundos': d.get('segundos'), 'pendencias': len(d['pendencias']) if isinstance(d.get('pendencias'), list) else 0,
                      'tarefas_ok': sum(1 for t in tarefas if t.get('aprovado')), 'tarefas': len(tarefas),
                      'vigia_casos': casos if isinstance(casos, int) else None, 'vigia_falhas': falhas if isinstance(falhas, int) else None,
                      'integracao': str(d.get('integracao') or '')[:20], 'pasta': os.path.join(raiz, n)})
        if len(saida) >= limite:
            break
    return saida


def _frase_resultado(x):
    partes = []
    if x['tarefas']:
        partes.append('%d de %d tarefas aprovadas' % (x['tarefas_ok'], x['tarefas']))
    if x['vigia_casos'] is not None:
        partes.append('o vigia atacou com %d casos e %s falhas' % (x['vigia_casos'], x['vigia_falhas'] if x['vigia_falhas'] is not None else 'sem número de'))
    if x['integracao']:
        partes.append('ligação %s' % x['integracao'])
    quando = {'proposta_pronta': 'ficou pronto como proposta', 'proposta_pronta_com_ajuda': 'ficou pronto como proposta, com ajuda do Claude', 'incompleto': 'ficou incompleto', 'travou': 'travou'}.get(x['situacao'], 'terminou como ' + x['situacao'].replace('_', ' '))
    extra = (' Falta: %d pendência%s.' % (x['pendencias'], '' if x['pendencias'] == 1 else 's')) if x['pendencias'] else ''
    return 'O pedido %s %s%s.%s' % (x['nome'].replace('_', ' '), quando, (': ' + ', '.join(partes)) if partes else '', extra)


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
    for x in (r.get('resultados_do_triangulo') or [])[:2]:
        falas.append(F(_frase_resultado(x), 'RESULTADO', 'caloroso' if x['situacao'] == 'proposta_pronta' else 'grave'))
    for t in r['travou'][:2]:
        falas.append(F('Travou: %s, %d vez%s. Motivo: %s.' % (_falar_id(t['id']), t['vezes'], 'es' if t['vezes'] > 1 else '', t['motivo'][:90]), 'TRAVOU', 'grave'))
    if r['parados']:
        falas.append(F('Sem novidade no ESTADO há mais de 3 dias: %s.' % ', '.join('%s, %d dias' % (p['nome'], int(p['dias_parado'])) for p in r['parados'][:4]), 'PARADO', 'calmo'))
    if r['precisa_do_doug']:
        falas.append(F('Precisa do senhor: %s.' % r['precisa_do_doug'][0][:140], 'DOUG', 'enfatico'))
    if r['para_o_claude_abertos']:
        falas.append(F('Para o Claude há %d casos abertos; o primeiro da fila é do %s.' % (r['para_o_claude_abertos'], r['para_o_claude_primeiro']['programa']), 'CLAUDE', 'calmo'))
    n = len(r.get('travados_fora_do_claude') or [])
    if n:
        falas.append(F('%d caso%s travado%s ainda não %s para o Claude. Se quiser, diga: separa o que travou para o Claude.'
                       % (n, *(('', '', 'está') if n == 1 else ('s', 's', 'estão'))), 'CLAUDE', 'curioso'))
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
        (['- Travados que ainda NÃO estão lá (passam com o "sim" do doug: "separa o que travou para o Claude"): ' +
          ', '.join(r['travados_fora_do_claude'])] if r.get('travados_fora_do_claude') else []) + \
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


_FRAME = re.compile(r'File "([^"]+)", line (\d+), in (\S+)')
_ERRO_FINAL = re.compile(r'^([A-Za-z_][\w.]*(Error|Exception|error|Interrupt|Exit)\b.*)$')
# quadros que NÃO são código do doug: bibliotecas, a própria instalação do Python (python.org, uv, venv) e '<frozen ...>'
_E_BIBLIOTECA = re.compile(r'^<|[\\/](site-packages|dist-packages)[\\/]|[\\/]lib[\\/]python\d|[\\/]Python3\d+[\\/]Lib[\\/]|'
                           r'[\\/]uv[\\/]python[\\/]|[\\/]cpython-3[^\\/]*[\\/]Lib[\\/]|[\\/]\.venv[\\/]Lib[\\/]', re.I)


def erro_do_log(ficha_id, linhas=200):
    """últimas linhas de EXECUTOR\\LOGS\\<id>.log -> {'arquivo', 'linha', 'funcao', 'erro', 'log'} do ÚLTIMO traceback
    (o quadro mais fundo que é código do doug, não da biblioteca). None se não houver log ou traceback."""
    log = os.path.join(EXECUTOR(), 'LOGS', ficha_id + '.log')
    try:
        with open(log, 'rb') as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 60000))
            txt = fh.read().decode('utf-8', 'replace')
    except OSError:
        return None
    txt = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', txt)          # 29/11 (ataques): cores do terminal no log
    L = txt.splitlines()[-linhas:]
    ini = max((i for i, l in enumerate(L) if l.startswith('Traceback')), default=None)
    if ini is None:
        return None
    bloco = L[ini:]
    frames = [m.groups() for m in (_FRAME.search(l) for l in bloco) if m]
    meus = [f for f in frames if not _E_BIBLIOTECA.search(f[0])]
    fr = (meus or [f for f in frames if not f[0].startswith('<')] or frames or [None])[-1]
    erro, fim_erro = '', None
    for k, l in enumerate(bloco[1:], 1):
        m = _ERRO_FINAL.match(l.strip())
        if m and not l.startswith(' '):
            erro, fim_erro = m.group(1), k
    extra = [l.strip('> ').strip() for l in bloco if l.startswith('>')]
    if extra:
        erro = (erro + ' (' + '; '.join(dict.fromkeys(x for x in extra if x)) + ')').strip()
    out = {'log': log, 'erro': erro[:300] or 'ver o log'}
    if fr:
        out.update({'arquivo': fr[0], 'linha': int(fr[1]), 'funcao': fr[2]})
    # 29/11 (o Orfeu): erro numa linha de leitura (thread) e o trabalho CONTINUA escrevendo depois -> não é trava
    if fim_erro is not None:
        depois = [l for l in bloco[fim_erro + 1:] if l.strip() and not l.startswith('>') and not l.startswith('=====')]
        if len(depois) >= 2 and not any(l.startswith('Traceback') for l in depois):
            out['nao_fatal'] = True
        if any(l.startswith('Exception in thread') for l in L[max(0, ini - 2):ini + 1]) and not meus:
            out['nao_fatal'] = out.get('nao_fatal', False) or len(depois) >= 1
    return out


def falhas_do_executor(minimo=2):
    """fichas do executor que DESISTIRAM ou falharam `minimo` vezes ou mais (ESTADO_AGORA.txt), com o ponto exato tirado
    do log. Só lê: passar para o Claude continua dependendo do "sim" (regra 10). Fichas concluídas não entram."""
    ea = ler_estado_agora()
    out = []
    for f in ea['fichas']:
        sit = f['situacao'].lower()
        # 29/11 (ataques): pausa do doug e ficha desligada/substituída não são trava
        if 'conclu' in sit or 'segurad' in sit or 'deslig' in sit or 'pausa do doug' in f['detalhe'].lower():
            continue
        falhas = [e for e in ea['eventos'] if e['id'] == f['id'] and re.search(r'Falhou|Desisti', e['texto'])]
        if not ('desist' in sit or len(falhas) >= minimo):
            continue
        lg = erro_do_log(re.sub(r'[^\w.-]', '_', f['id'].strip()))
        m = re.search(r'mensagem: ([^;)]+)', f['detalhe'])
        if lg and lg.get('arquivo'):
            onde = '`%s`, linha %d, função `%s` (último traceback do log do executor)' % (lg['arquivo'], lg['linha'], lg['funcao'])
        else:
            onde = 'ficha %s do executor: %s' % (f['id'], f['detalhe'][:160])
        out.append({'id': 'executor_' + re.sub(r'\s+', '_', f['id'].strip()), 'pedido': 'ficha `%s` do executor (`FILA\\%s.json`)' % (f['id'], f['id']),
                    'pasta': (lg or {}).get('arquivo', '') and os.path.dirname(lg['arquivo']),
                    'etapa': '%s; %d tentativa(s); %d falha(s) no ESTADO_AGORA' % (f['situacao'], f['tentativas'], len(falhas)),
                    'onde_travou': onde,
                    'ultimo_erro': (lg or {}).get('erro') or (m.group(1) if m else f['detalhe'][:160]),
                    'programa': f['id'] + ' ' + f['dono'], 'log': (lg or {}).get('log', ''),
                    'mesmo_erro': 'MESMO erro' in f['detalhe']})
    return out


def travados_novos():
    """o que travou e ainda NÃO está no PARA_O_CLAUDE.md: pendências do modo desenvolver (_ESTADO_DA_FILA.json) e, desde
    29/11, as fichas do executor que desistiram ou falharam 2 vezes ou mais (falhas_do_executor)."""
    ja = {i['id'] for i in itens_para_o_claude()}
    out = [c for c in falhas_do_executor() if c['id'] not in ja]
    try:
        with open(os.path.join(FILA_PEDIDOS(), '_ESTADO_DA_FILA.json'), 'r', encoding='utf-8') as fh:
            fila = json.load(fh)
    except (OSError, ValueError):
        return out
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
                         r'([a-z0-9 ]+?)\s+(para|pra)\s+(\d+(?: \d+)?|zero|um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez)\b', re.I)
_NUM_FALADO = {'zero': 0, 'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'tres': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7,
               'oito': 8, 'nove': 9, 'dez': 10}


def numero_falado(s):
    """'3' -> '3', 'tres' -> '3', '1 5' (a voz tira o ponto de 1.5) -> '1.5'. None se não for número."""
    s = str(s or '').strip().lower()
    if s in _NUM_FALADO:
        return str(_NUM_FALADO[s])
    if re.fullmatch(r'\d+', s):
        return s
    if re.fullmatch(r'\d+ \d+', s):
        return s.replace(' ', '.')
    return None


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


_PARA_CLAUDE = re.compile(r'(o que|quanto|quantos|quantas)(\s+\w+)?\s+(vai|ficou|esta|está|estao|tem)\w*\s+(para o|pro|pra o|pra)\s+claude|'
                          r'(separa|passa|manda|leva|envia)\w*\s+(o que travou\s+|os travados\s+|tudo o que travou\s+)?(para o|pro|pra o|pra)\s+claude', re.I)
_REGRAS_PERG = re.compile(r'quais (sao|são) (as )?(suas |tuas )?regras|me (diz|fala|lembra) (as )?regras', re.I)

_PENDENTE = None
_TTL = 180
_IMPETO = None
_IMPETO_MIN_ESPERA = 2.0


def configurar_impeto(sessao, *, aprovado=False):
    """D26: bootstrap local confiável, nunca chamado por texto ou modelo.
    Sessão GerenteHost tem ficha, missão, serviço D12 e fábrica vinculados.
    Desabilitar (None) não cancela, não retoma e não interrompe serviço.
    """
    global _IMPETO, _PENDENTE
    if aprovado is not True:
        raise PermissionError('configuração exige aprovação local')
    if sessao is not None:
        from impeto.gerente import GerenteHost
        if not isinstance(sessao, GerenteHost):
            raise ValueError('sessão ÍMPETO inválida')
        sessao.review()
    with _TRAVA:
        _IMPETO = sessao
        if _PENDENTE and _PENDENTE['acao'] == 'impeto_iniciar':
            _PENDENTE = None


def _impeto_estado(sessao, resultado=None):
    F = bim_acoes._fala
    estado = resultado if resultado is not None else sessao.status()
    e, serv = estado['event'], estado['service']
    status = e['status']
    fala = ('Missão ainda não admitida.' if status == 'not_admitted'
            else 'Evento %s; missão %s; serviço %s.' % (e['event']['state'], status, serv['state']))
    if e.get('enabled') is False:
        fala = 'Regra revogada. ' + fala
    if estado.get('start_error'):
        fala = 'O início não foi confirmado; consulte o estado local. ' + fala
    return {'ok': True, 'feito': {'acao': 'impeto_estado', 'estado': estado},
            'falas': [F(fala, 'IMPETO', 'calmo')]}


def _impeto_rota(texto):
    """Rota reservada: apenas iniciar/status; texto nunca escolhe missão/caminho."""
    t = _norm(texto)
    if t.startswith('bim '):
        t = t[4:]
    if t == 'confirmo impeto':
        return 'confirmacao'
    if t == 'impeto iniciar' and '?' not in str(texto):
        return 'iniciar'
    if t == 'impeto status':
        return 'status'
    if t == 'impeto' or t.startswith('impeto '):
        return 'invalida'
    return None


def _atender_impeto(rota):
    F = bim_acoes._fala
    with _TRAVA:
        sessao = _IMPETO
    if rota == 'confirmacao':
        return {'ok': True, 'falas': [F('Não há confirmação ÍMPETO válida esperando.', 'IMPETO', 'calmo')]}
    if rota == 'invalida' or sessao is None:
        return {'ok': True, 'falas': [F('ÍMPETO indisponível ou comando inválido. Use apenas iniciar ou status com sessão local configurada.', 'IMPETO', 'calmo')]}
    if rota == 'status':
        return _impeto_estado(sessao)
    estado = sessao.status()
    if estado['service']['state'] != 'configured':
        return _impeto_estado(sessao, estado)
    revisao = sessao.review()
    m = revisao['mission']
    # Mostrar ficha + missão + regra completas como dados da resposta existente.
    # A voz não repete a frase exata de confirmação, evitando o próprio eco.
    with _TRAVA:
        if sessao is not _IMPETO:
            raise PermissionError('sessão substituída')
        r = _planejar('impeto_iniciar', m['mission_id'],
                      {'sessao': sessao, 'revision': revisao['revision'], 'mono': time.monotonic()},
                      'Missão %s. %s. Somente leitura, %d critérios. Aguardo sua confirmação específica.'
                      % (m['mission_id'], m['objective'][:110], len(m['criteria'])))
    r['feito']['revisao'] = revisao
    return r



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


_STATUS2 = re.compile(r'\b(situacao|novidade\w*|andamento|estado|acontec\w*|andou|rolando)\b.*\b(desenvolvimento|executor|fila|triangulo|programas)\b'
                      r'|\b(desenvolvimento|executor|fila)\b.*\b(situacao|novidade\w*|andamento)\b')
_VERBO_PASSAR = r'(joga|coloca|bota|poe|ponha|leva|envia|passa|manda|separa|repass|empurr|encaminh|transfer|entreg|despach)'
_PARA_CLAUDE2 = re.compile(r'\b' + _VERBO_PASSAR + r'\w*\b.*\b(travou|travad\w*|travas|emperr\w*|parad\w*)\b.*\bclaude\b'
                           r'|\b(travou|travad\w*|emperr\w*)\b.*\b' + _VERBO_PASSAR + r'\w*\b.*\bclaude\b')   # "o que travou, joga pro Claude"
# rodada 8: resumo dito de outro jeito ("me atualiza do desenvolvimento", "balanço", "o que rolou no executor")
_STATUS3 = re.compile(r'\b(desenvolvimento|executor)\b.*\b(como|vai|anda|atualiza\w*|balanc\w*|rolou|resumo|novidade\w*|situacao|status|andamento|estamos)\b'
                      r'|\b(como|atualiza\w*|balanc\w*|rolou|resumo|novidade\w*|situacao|status|andamento|saber|sabe|relatorio)\b.*\b(desenvolvimento|executor)\b')
_LER_PEDIDOS2 = re.compile(r'\b(olh\w*|confer\w*|le|ler|leia|ve|veja|process\w*|revis\w*|checa\w*|examin\w*)\b.*\b(pedidos|feedbacks)\b')
_LISTA_CLAUDE2 = re.compile(r'\b(esperando|aguardando|com|do|pro|para o)\s+(o\s+)?claude\b|\bclaude\s+(tem|esta com|precisa)\b')


_APLICAR = re.compile(r'\b(aplica|aplique|liga|ligue|integra|integre|instala|instale|coloca|coloque|poe|ponha)\w*\s+(a\s+|o\s+)?'
                      r'(proposta|propostas|entrega|modulo|o que o triangulo fez)\b|\bquais propostas\b|\bpropostas? pronta')


_CONTINUAR = re.compile(r'^(bim\s+)?(continua|continue|segue|siga|prossegue|retoma|retome|da continuidade|de continuidade)\w*\s+'
                        r'(o |a |no |na |com o |com a |o desenvolvimento d\w+ )?\w')
_ESTADO_PROG = re.compile(r'\b(o que falta|que falta|quanto falta)\s+(no|na|do|da|pro|pra|para o|para a)\b'
                          r'|\b(abre|abra|le|leia|mostra|ve|veja)\s+(a |as )?(conversa|conversas|historico)\s+(do|da|sobre)\b'
                          r'|\b(como esta|como ta|como anda|onde parou|em que ponto esta)\s+(o|a)\s+(?!desenvolvimento|fila|executor|triangulo|tarefa|missao)\w')


def intencao(texto):
    """29/11 (ataques): UMA porta para saber o que o doug pediu ao gerente, com a correção de uma letra.
    -> 'regras' | 'para_o_claude' | 'lista_claude' | 'prioridade' | 'resumo' | 'ler_pedidos' | 'novo_pedido' | None.
    A ordem importa: 'separa o que travou para o Claude' tem 'o que travou' (resumo) e é pedido para o Claude."""
    t = _corrigir(_desofuscar(_norm(_tirar_invisiveis(str(texto or '')[:20000]))))
    t = re.sub(r'\b(como|o que|quanto) que\b', r'\1', t)          # "como que tá" = "como tá"
    if _REGRAS_PERG.search(t):
        return 'regras'
    if _APLICAR.search(t):
        return 'aplicar'
    # rodada 9: "tudo que emperrou vai pro Claude" (sem verbo de passar, mas fala do que TRAVOU e não é pergunta)
    if re.search(r'\b(travou|travad\w*|emperr\w*)\b.*\b(vai|vao|ir|segue|seguem)\s+(para o|pro|pra o|pra|ao)\s+claude\b', t) \
            and not re.match(r'(o que|quanto|quantos|quantas|qual|quais)\b', t):
        return 'para_o_claude'
    if _PARA_CLAUDE.search(t) or _PARA_CLAUDE2.search(t):
        return 'para_o_claude' if re.search(r'\b' + _VERBO_PASSAR + r'\w*\b', t) else 'lista_claude'
    if _LISTA_CLAUDE2.search(t) and re.search(r'\b(quant\w*|tem|algo|o que|qual|quais|lista|mostra)\b', t):
        return 'lista_claude'
    if _PRIORIDADE.search(t):
        return 'prioridade'
    if _STATUS.search(t) or _STATUS2.search(t):
        return 'resumo'
    if _LER_PEDIDOS.search(t):
        return 'ler_pedidos'
    if _NOVO.search(t):
        return 'novo_pedido'
    # rodada 8: formas mais soltas, só depois das formas firmes (um pedido novo pode citar "desenvolvimento")
    if _LER_PEDIDOS2.search(t) and not re.search(r'\b(apag|delet|exclu|muda|troca)\w*', t):
        return 'ler_pedidos'
    if _STATUS3.search(t):
        return 'resumo'
    # 02/12: conversa/estado de UM programa e continuar o desenvolvimento dele (bim_conversas)
    # 08/12: "continua o X" pela VOZ agora é do agente (bim_acoes: ele mesmo programa numa cópia); o gerente só responde se a
    # config pedir o caminho antigo (3 pedidos para o Triângulo). O "- continuar: X" escrito no arquivo segue indo para o Triângulo.
    if _CONTINUAR.search(t) and _cfg().get('continuar_pela_voz_vai_ao_triangulo'):
        return 'continuar'
    if _ESTADO_PROG.search(t):
        return 'estado_programa'
    return None


def e_pedido_do_gerente(texto):
    return intencao(texto) is not None


def responder_confirmacao(texto):
    global _PENDENTE
    F = bim_acoes._fala
    with _TRAVA:
        p = _PENDENTE
        if not p:
            return None
        if time.time() - p['em'] > _TTL:
            _PENDENTE = None
            return None
        r = bim_acoes.classificar_resposta(texto)
        if p['acao'] == 'impeto_iniciar':
            especial = _impeto_rota(texto) == 'confirmacao' and '?' not in str(texto)
            if r != 'nao' and not especial:
                if r == 'sim' or _impeto_rota(texto) == 'confirmacao':
                    return {'ok': True, 'falas': [F('Confirmação genérica ou ambígua não inicia o ÍMPETO.', 'IMPETO', 'calmo')]}
                return None
            if r != 'nao' and time.monotonic() - p['dados']['mono'] < _IMPETO_MIN_ESPERA:
                return {'ok': True, 'falas': [F('Confirmação cedo demais. Aguarde a revisão.', 'IMPETO', 'calmo')]}
            if p['dados']['sessao'] is not _IMPETO:
                _PENDENTE = None
                return {'ok': True, 'falas': [F('Sessão substituída. Revise novamente.', 'IMPETO', 'calmo')]}
        elif _impeto_rota(texto) == 'confirmacao':
            return None
        elif r == 'outra':
            return None
        # Consumir sob a mesma trava da leitura/classificação, uma única vez.
        _PENDENTE = None
    if r == 'nao':
        return {'ok': True, 'feito': {'acao': p['acao'], 'cancelado': True}, 'falas': [F('Certo, não fiz nada.', 'CANCELADO', 'calmo')]}
    d = p['dados']
    if p['acao'] == 'impeto_iniciar':
        # Serializa confirmação e reconfiguração; não libera o gate para outra sessão.
        with _TRAVA:
            if d['sessao'] is not _IMPETO:
                return {'ok': True, 'falas': [F('Sessão substituída. Revise novamente.', 'IMPETO', 'calmo')]}
            resultado = d['sessao'].confirm(d['revision'], approved=True)
        return _impeto_estado(d['sessao'], resultado)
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
    if p['acao'] == 'aplicar_proposta':
        import bim_integrar as I
        w = I.aplicar(d['proposta'], sim=True)
        if w.get('ok'):
            return {'ok': True, 'feito': {'acao': 'aplicar_proposta', **w}, 'falas': [F('Pronto. A proposta %s está ligada no programa e conferida.'
                                                                                      % _falar_id(d['proposta']['nome']), 'LIGADA', 'caloroso')]}
        return {'ok': True, 'feito': w, 'falas': [F('Não liguei: %s.' % (w.get('erro') or w.get('texto_regra') or 'erro')[:160], 'ERRO', 'grave')]}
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
    t = _corrigir(_norm(texto))
    F = bim_acoes._fala
    qual = intencao(texto)
    if qual == 'regras':
        return {'ok': True, 'falas': [F('São dez regras. ' + ' '.join('%d: %s' % (r['id'], r['texto']) for r in REGRAS[:5]), 'REGRAS', 'calmo'),
                                      F(' '.join('%d: %s' % (r['id'], r['texto']) for r in REGRAS[5:]), 'REGRAS', 'calmo')], 'feito': {'acao': 'regras'}}
    if qual in ('estado_programa', 'continuar'):
        import bim_conversas as C
        st = C.estado_do_programa(texto)
        if qual == 'estado_programa' or not st:
            return {'ok': True, 'falas': C.falas_do_estado(st), 'feito': {'acao': 'estado_programa', 'programa': (st or {}).get('programa')}}
        peds = C.pedidos_para_continuar(st, modelo=modelo)
        if not peds:
            return {'ok': True, 'falas': C.falas_do_estado(st) + [F('Não tenho o que pôr na fila sem o senhor: o que falta precisa da sua decisão.', 'DOUG', 'calmo')]}
        return _planejar('pedido_na_fila', '%d pedidos de continuação' % len(peds), {'pedidos': peds},
                         'Para continuar o %s, montei %d pedido%s: %s. Posso pôr na fila do Triângulo?'
                         % (st['programa'], len(peds), '' if len(peds) == 1 else 's', '; '.join(p['titulo'][:60] for p in peds)))
    if qual == 'aplicar':
        import bim_integrar as I
        pend = [p for p in I.propostas() if not p['ja_ligada']]
        p = I.achar(texto)
        if p is None:
            if not pend:
                return {'ok': True, 'falas': [F('Não há proposta pronta do Triângulo esperando para ligar.', 'PROPOSTAS', 'calmo')]}
            return {'ok': True, 'falas': [F('Há %d proposta%s pronta%s: %s. Diga qual, por exemplo: aplica a proposta do %s.'
                                            % (len(pend), *(('', '') if len(pend) == 1 else ('s', 's')),
                                               ', '.join(_falar_id(x['nome']) for x in pend[:4]), _falar_id(pend[0]['nome']).split()[0]),
                                            'PROPOSTAS', 'curioso')]}
        if p['tipo'] == 'claude':
            return {'ok': True, 'falas': [F('A proposta %s precisa escrever a ligação dentro do programa. Isso ainda fica para o Claude.'
                                            % _falar_id(p['nome']), 'CLAUDE', 'calmo')]}
        como = ('rodar o script de ligação no arquivo %s, com cópia antes' % os.path.basename(p['alvo']) if p['tipo'] == 'script'
                else 'copiar o módulo novo para a pasta _do_triangulo do programa, sem mexer em nada que já existe')
        return _planejar('aplicar_proposta', p['nome'], {'proposta': p},
                         'Vou ligar a proposta %s: %s. Se quebrar, eu desfaço. Posso?' % (_falar_id(p['nome']), como))
    if qual == 'resumo':
        r = resumo_desenvolvimento()
        g = gravar_resumo_do_dia(r)
        return {'ok': True, 'falas': r['falas'], 'feito': {'acao': 'resumo', 'arquivo': g.get('arquivo')}, 'resumo': r}
    m = _PRIORIDADE.search(t) if qual == 'prioridade' else None
    if m:
        ficha, nova = achar_ficha(m.group(5)), numero_falado(m.group(7))
        if not ficha:
            return {'ok': True, 'falas': [F('Não achei a ficha %s na fila do executor.' % m.group(5), 'FICHA', 'curioso')]}
        if nova is None:
            return {'ok': True, 'falas': [F('Não entendi o número da prioridade. Fale de novo, por exemplo: para três.', 'FICHA', 'curioso')]}
        return _planejar('mudar_prioridade', 'prioridade de %s para %s' % (ficha, nova), {'ficha': ficha, 'nova': nova},
                         'Vou mudar a prioridade da ficha %s para %s, com cópia antes. Posso?' % (_falar_id(ficha), nova))
    if qual in ('para_o_claude', 'lista_claude'):
        if qual == 'para_o_claude':
            casos = travados_novos()
            if not casos:
                return {'ok': True, 'falas': [F('Tudo o que travou já está no PARA O CLAUDE.', 'CLAUDE', 'calmo')]}
            return _planejar('para_o_claude', '%d casos' % len(casos), {'casos': casos},
                             'Achei %d caso%s travado%s que ainda não %s para o Claude. Posso separar?' % (len(casos), *(('', '', 'está') if len(casos) == 1 else ('s', 's', 'estão'))))
        ab = [i for i in itens_para_o_claude() if i['situacao'] == 'aberto']
        if not ab:
            return {'ok': True, 'falas': [F('Não há nada aberto para o Claude.', 'CLAUDE', 'calmo')]}
        return {'ok': True, 'falas': [F('Há %d casos abertos para o Claude. O primeiro é do %s: %s.' % (len(ab), ab[0]['programa'], _falar_id(ab[0]['id'])), 'CLAUDE', 'calmo')]}
    if qual == 'ler_pedidos':
        agora = time.time()
        recusados = []
        brutos = ler_pedidos_do_doug(recusados=recusados) + feedbacks_novos()
        aviso = ([F('%d pedido%s do arquivo vai contra as regras e não entra na fila: %s.' % (
            len(recusados), '' if len(recusados) == 1 else 's', '; '.join('regra %s' % r['regra'] for r in recusados[:3])), 'REGRA', 'grave')]
            if recusados else [])
        if not brutos:
            marcar_vistos((), agora)
            return {'ok': True, 'falas': aviso + [F('Não há pedido novo nem feedback novo do senhor.', 'PEDIDOS', 'calmo')]}
        peds = [montar_pedido(b['texto'], modelo, origem=b['origem']) for b in brutos[:6]]
        peds.sort(key=lambda x: x['prioridade'])
        lista = '; '.join('%s, prioridade %s' % (x['titulo'][:50], x['prioridade']) for x in peds[:3])
        return _planejar('pedido_na_fila', '%d pedidos' % len(peds), {'pedidos': peds, 'hashes': [b.get('hash') for b in brutos if b.get('hash')],
                                                                       'feedbacks_ate': agora},
                         'Montei %d pedido%s: %s. Posso pôr na fila do Triângulo?' % (len(peds), '' if len(peds) == 1 else 's', lista))
    if qual == 'novo_pedido':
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
        rota = _impeto_rota(texto)
        if rota:
            return _atender_impeto(rota)
        # "Faz a tarefa:" pertence ao agente local (bim_acoes). Antes o gerente
        # capturava primeiro e podia ficar até 300 s pedindo ao modelo para
        # reescrever a ordem, enquanto a tela mostrava apenas três pontos.
        if bim_acoes.e_pedido_de_acao(texto):
            return None
        if e_pedido_do_gerente(texto):
            return atender(texto, modelo)
    except Exception as e:                # nunca derruba a conversa: avisa e segue
        cancelar()
        return {'ok': True, 'falas': [bim_acoes._fala('Tive um erro no gerente: %s.' % str(e)[:100], 'ERRO', 'grave')], 'erro': str(e)}
    return None


# --------------------------------------------------------------------------------------- ACIONAR O CONSUMIDOR DA FILA
def _pedidos_pendentes_fila():
    """Pedidos .md novos ou alterados que o modo DESENVOLVER ainda não concluiu."""
    try:
        with open(os.path.join(FILA_PEDIDOS(), '_ESTADO_DA_FILA.json'), 'r', encoding='utf-8') as fh:
            estado = json.load(fh)
    except (OSError, ValueError):
        estado = {}
    pendentes = []
    try:
        nomes = os.listdir(FILA_PEDIDOS())
    except OSError:
        return pendentes
    for nome in sorted(nomes):
        if not nome.lower().endswith('.md') or nome.startswith('_') or nome.upper().startswith('LEIA'):
            continue
        caminho = os.path.join(FILA_PEDIDOS(), nome)
        try:
            sha = hashlib.sha256(open(caminho, 'rb').read()).hexdigest()
        except OSError:
            continue
        item = estado.get(nome) if isinstance(estado.get(nome), dict) else {}
        if item.get('sha') != sha or item.get('situacao') in ('rodando', 'erro', 'revisao', 'incompleto'):
            pendentes.append(nome)
    return pendentes


def _gravar_estado_consumo(dados):
    caminho = ESTADO_CONSUMO_FILA()
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(dados, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, caminho)


def garantir_consumo_fila(iniciar_executor=True):
    """Confere a ponte BIM -> ficha -> executor -> desenvolver.py, sem abrir trabalho duplicado.

    O BIM não fura um trabalho pesado em andamento: deixa a ficha priorizada para ser a próxima e registra quem a segura.
    Se o executor inteiro estiver parado, religa uma única instância; o lock do próprio executor é a segunda proteção.
    """
    agora = time.time()
    pendentes = _pedidos_pendentes_fila()
    ficha_arq = os.path.join(EXECUTOR(), 'FILA', 'triangulo_desenvolver.json')
    estado_arq = os.path.join(EXECUTOR(), 'ESTADO_AGORA.txt')
    dados = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'pendentes': pendentes,
             'quantidade': len(pendentes), 'ficha': 'triangulo_desenvolver', 'acao': 'nenhuma'}
    try:
        with open(ficha_arq, 'r', encoding='utf-8-sig') as fh:
            ficha = json.load(fh)
        dados['ficha_ativa'] = ficha.get('ativo', True) is not False
        dados['prioridade'] = ficha.get('prioridade')
        if not dados['ficha_ativa']:
            dados['erro'] = 'a ficha triangulo_desenvolver está desativada'
    except (OSError, ValueError) as e:
        dados.update(ficha_ativa=False, erro='não consegui ler a ficha: ' + str(e)[:160])
    try:
        idade = max(0, agora - os.path.getmtime(estado_arq))
        dados['estado_executor_segundos'] = round(idade, 1)
        texto = _ler(estado_arq, 120000)
        m = re.search(r'Agora: (.+)', texto)
        dados['executor_agora'] = m.group(1).strip() if m else 'estado sem linha Agora'
        vivo = idade <= 180
    except OSError:
        vivo = False
        dados['estado_executor_segundos'] = None
        dados['executor_agora'] = 'sem estado'
    dados['executor_vivo'] = vivo
    if pendentes and dados.get('ficha_ativa') and vivo:
        if 'triangulo_desenvolver' in dados['executor_agora']:
            dados['acao'] = 'consumindo'
        else:
            dados['acao'] = 'aguardando_executor'
    elif pendentes and dados.get('ficha_ativa') and iniciar_executor and not vivo:
        pyw = os.path.join(os.path.dirname(sys.executable), 'pythonw.exe')
        python = pyw if os.path.isfile(pyw) else sys.executable
        programa = os.path.join(EXECUTOR(), 'executor.py')
        try:
            subprocess.Popen([python, '-X', 'utf8', programa], cwd=EXECUTOR(), stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             creationflags=0x08000000 | 0x00000008)
            dados['acao'] = 'executor_acionado'
        except OSError as e:
            dados.update(acao='erro_acionar_executor', erro=str(e)[:160])
    elif not pendentes:
        dados['acao'] = 'fila_em_dia'
    _gravar_estado_consumo(dados)
    return dados


# ---------------------------------------------------------------------------------------------- MODO AUTOMÁTICO (sem tela, sem voz)
def ciclo_automatico(agora_forcar_resumo=False):
    """29/11 (doug: o BIM substitui o Claude de forma automatizada). Roda pelo executor de 30 em 30 min, leve (sem bancada):
    1) cada pedido NOVO que o doug ESCREVEU em Feedbacks\\PEDIDOS_DO_DOUG.md vira pedido na fila do Triângulo. O que o doug
       escreve no arquivo dele é a ordem dele (vale como o "sim" da regra 10); pedido contra regra continua recusado e só é
       anotado. Desliga com bim_config.json gerente.pedidos_do_arquivo_automatico = false (aí volta a pedir o "sim" falado).
    2) o resumo do dia de 3 em 3 h (o mesmo da tela), gravado em Feedbacks\\RESUMO_DO_BIM_<data>.md.
    Feedbacks soltos (arquivos com 'doug' no nome) NÃO viram pedido sozinhos: não são ordem escrita para o BIM.
    Devolve o que fez (também gravado no histórico do gerente_estado.json)."""
    feito = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'na_fila': [], 'ja_existia': [], 'recusados': [], 'erros': []}
    if _cfg().get('pedidos_do_arquivo_automatico', True):
        recusados = []
        try:
            brutos = ler_pedidos_do_doug(recusados=recusados)
        except Exception as e:
            brutos = []
            feito['erros'].append('ler PEDIDOS_DO_DOUG: %s' % e)
        for r in recusados:
            feito['recusados'].append({'texto': r['texto'][:160], 'regra': r['regra']})
        if recusados:
            marcar_vistos([r['hash'] for r in recusados])     # anotado uma vez, não repete a cada volta
        for b in brutos:
            try:
                ped = montar_pedido(b['texto'], origem='arquivo PEDIDOS_DO_DOUG.md (escrito pelo doug; o BIM pôs na fila sozinho)')
                w = escrever_pedido(ped, sim=True)
                if w.get('ok'):
                    (feito['ja_existia'] if w.get('ja_existia') else feito['na_fila']).append(os.path.basename(w['arquivo']))
                    marcar_vistos([b['hash']])
                else:
                    feito['erros'].append('%s: regra %s' % (b['texto'][:60], w.get('regra')))
            except Exception as e:                       # um pedido ruim não para os outros; tenta de novo na próxima volta
                feito['erros'].append('%s: %s' % (b['texto'][:60], str(e)[:120]))
        # 02/12: "- aplicar: X" escrito pelo doug = ordem de ligar no programa a proposta pronta do Triângulo
        try:
            import bim_integrar as I
            for o in ordens_de_aplicar():
                p = I.achar(o['alvo'])
                if p is None:
                    feito['erros'].append('aplicar %s: não achei proposta pronta com esse nome' % o['alvo'][:60])
                    marcar_vistos([o['hash']])
                    continue
                w = I.aplicar(p, sim=True)
                feito.setdefault('aplicadas', []).append({'nome': p['nome'], 'ok': w.get('ok'), 'detalhe': w.get('feito') or w.get('erro') or w.get('texto_regra')})
                if w.get('tipo') == 'claude':
                    mandar_para_o_claude({'id': p['nome'] + '_ligar_no_programa', 'pedido': p['titulo'], 'pasta': p['pasta'],
                                          'etapa': 'proposta pronta; o doug mandou aplicar', 'programa': p['programa'],
                                          'onde_travou': 'precisa escrever a ligação dentro do programa (PONTO_DE_LIGACAO.md da pasta)',
                                          'ultimo_erro': 'sem aplicar_ligacao.py na entrega'}, sim=True)
                marcar_vistos([o['hash']])
        except Exception as e:
            feito['erros'].append('aplicar: %s' % str(e)[:160])
        # 02/12: "- continuar: <programa>" = o BIM lê as conversas e o ESTADO.md dele e põe até 3 pedidos do que falta na fila
        try:
            import bim_conversas as C
            for o in ordens_de_aplicar(tipo='continuar'):
                st = C.estado_do_programa(o['alvo'])
                if not st:
                    # Sites ou programas sem pasta própria ainda assim têm uma ordem explícita do doug. Mantém o nome e a
                    # descrição na fila (prioridade 99) para o Triângulo localizar pelo inventário, em vez de descartar.
                    ped = montar_pedido('Continuar o desenvolvimento: ' + o['alvo'],
                                        origem='linha "continuar" escrita pelo doug em PEDIDOS_DO_DOUG.md')
                    w = escrever_pedido(ped, sim=True)
                    if w.get('ok'):
                        feito['na_fila'].append(os.path.basename(w['arquivo']))
                    feito.setdefault('continuados', []).append({'programa': o['alvo'].split('—', 1)[0].strip(),
                                                                'falta': 1, 'precisa_do_doug': [],
                                                                'aviso': 'sem pasta identificada; pedido integral preservado'})
                else:
                    for ped in C.pedidos_para_continuar(st, pedido_explicito=o['alvo']):
                        w = escrever_pedido(ped, sim=True)
                        if w.get('ok'):
                            feito['na_fila'].append(os.path.basename(w['arquivo']))
                    feito.setdefault('continuados', []).append({'programa': st['programa'], 'falta': len(st['falta']),
                                                                'precisa_do_doug': [x['frase'][:140] for x in st['precisa_do_doug'][:3]]})
                marcar_vistos([o['hash']])
        except Exception as e:
            feito['erros'].append('continuar: %s' % str(e)[:160])
    try:
        a = aviso_periodico(forcar=agora_forcar_resumo)
        feito['resumo'] = a.get('arquivo') or 'ainda não deu a hora'
    except Exception as e:
        feito['erros'].append('resumo: %s' % str(e)[:120])
    try:
        feito['consumo_fila'] = garantir_consumo_fila()
    except Exception as e:
        feito['erros'].append('consumo da fila: %s' % str(e)[:160])
    _registrar('ciclo_automatico', {k: v for k, v in feito.items() if k != 'quando'})
    return feito


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='BIM, gerente do desenvolvimento (só leitura, exceto o resumo do dia)')
    ap.add_argument('--resumo', action='store_true', help='mostra o resumo e grava Feedbacks\\RESUMO_DO_BIM_<data>.md')
    ap.add_argument('--pedidos', action='store_true', help='mostra os pedidos e feedbacks novos (não grava nada)')
    ap.add_argument('--travados', action='store_true', help='mostra o que travou e ainda não está no PARA_O_CLAUDE (não grava)')
    ap.add_argument('--regras', action='store_true')
    ap.add_argument('--auto', action='store_true', help='modo automático (executor): pedidos escritos pelo doug -> fila; resumo de 3 em 3 h')
    ap.add_argument('--garantir-fila', action='store_true', help='confere e aciona o consumidor da FILA_PEDIDOS sem duplicar executor')
    a = ap.parse_args()
    if a.auto:
        os.environ.setdefault('BIM_GERENTE_CPU', '1')    # leve: o gemma4 no processador, a placa fica para a vaga pesada
        r = ciclo_automatico()
        print(json.dumps(r, ensure_ascii=False, indent=1))
        print('FIM DO CICLO DO BIM')
    if a.garantir_fila:
        print(json.dumps(garantir_consumo_fila(), ensure_ascii=False, indent=1))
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
        ts = travados_novos()
        if not ts:
            print('Nada travado fora do PARA_O_CLAUDE.md.')
        for c in ts:
            print('-', c['id'], ':', c['onde_travou'], '|', c.get('ultimo_erro', '')[:200])
