"""BIM lê as conversas do doug com o Claude (desta e das outras contas) e CONTINUA o desenvolvimento (Claude, 02/12/2026).

Pedido do doug (02/12 03:56): "eu vou conversar diretamente com ele, ele vai abrir as conversas que eu tenho aqui com você e das
outras contas e vai dar continuidade de desenvolvimento de todo o resto".

De onde lê (só leitura, nada é mudado):
  1. RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\\CONVERSAS_DO_CLAUDE: índice + um .md por conversa, refeitos sozinhos de 30 em 30
     min pelo executor a partir de TODOS os registros do Claude Code neste PC (C:\\Users\\Douglas\\.claude\\projects), de qualquer conta.
  2. E:\\PROJETOS\\<programa>\\ESTADO.md: o estado e o que falta de cada programa (o que cada conversa deixou escrito).
  3. C:\\Users\\Douglas\\.claude-server-commander\\tool-history.jsonl: o que a conta do claude.ai (Desktop Commander) mexeu por último.

O que faz:
  estado_do_programa(texto)  -> conversas do programa, a última atividade, o que falta (frases copiadas, com a fonte) e o que
                                precisa do doug (aval/decisão: isso o BIM NÃO faz sozinho).
  continuar(texto)           -> até 3 itens do "falta" viram pedidos para o Triângulo (o gerente monta e põe na fila com a ordem
                                do doug: o "sim" falado, ou a linha "- continuar: <programa>" escrita em PEDIDOS_DO_DOUG.md).
"""
import hashlib
import codecs
import json
import os
import re
import sys
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bim_gerente as G  # noqa: E402


def PASTA_CONVERSAS():
    return G._p('CONVERSAS', r'C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\CONVERSAS_DO_CLAUDE')


def HIST_OUTRA_CONTA():
    return G._p('HIST_OUTRA_CONTA', r'C:\Users\Douglas\.claude-server-commander\tool-history.jsonl')


_LINHA_IDX = re.compile(r'^\|\s*([\d/]+)\s*\|\s*([\d/: ]+)\s*\|\s*(\w+)\s*\|\s*([^|]*)\|\s*\[([^\]]+)\]\(([^)]+)\)\s*\|\s*([^|]*)\|')


def indice():
    """INDICE_CONVERSAS.md -> [{comecou, ultima, situacao, nerael, titulo, arquivo, relatorio}] (mais recente primeiro)."""
    out = []
    for l in G._ler(os.path.join(PASTA_CONVERSAS(), 'INDICE_CONVERSAS.md')).splitlines():
        # 02/12: a linha é lida pelas pontas (o título pode ter '|' ou ']' e quebrava a leitura: só 19 de 155 entravam)
        if not re.match(r'^\|\s*\d\d/\d\d/\d{4}', l):
            continue
        m = re.search(r'\]\((conversas/[^)]+\.md)\)', l)
        if not m:
            continue
        cab = [c.strip() for c in l[:l.find('[')].strip().strip('|').split('|')]
        cauda = l[m.end():].strip().strip('|').strip()
        tit = l[l.find('[') + 1:m.start()]
        if len(cab) < 3:
            continue
        out.append({'comecou': cab[0], 'ultima': cab[1], 'situacao': cab[2], 'nerael': 'Nerael' in ' '.join(cab[3:]),
                    'titulo': tit.strip(), 'arquivo': os.path.join(PASTA_CONVERSAS(), m.group(1).replace('/', os.sep)),
                    'relatorio': cauda.split('|')[0].strip()})
    return out


def _chaves(f):
    return [f['pasta'].lower()] + list(f['chaves'])


_SINONIMOS = {'neurobica': ['neurobica', 'neuronation'], 'tarot': ['taro', 'tarot'], 'hem': ['autohipnose', 'hipno lab'],
              'bim': ['bim', 'jarvis do doug'], 'xodo': ['xodo', 'bichinho'], 'origami': ['origami', 'tsuru']}

# Nomes falados/escritos pelo doug que não são iguais ao nome físico da pasta.
# O valor é só um prefixo para localizar a pasta real; não cria um contrato ou API nova.
_ALIASES_PASTA = {
    'criar chat': 'CRIA CHAT BOOT ESPECIALIADO',
    'cria chat': 'CRIA CHAT BOOT ESPECIALIADO',
    'artesao': 'Artezao',
    'artezao': 'Artezao',
    'vendedor assistente': 'VA -  Vendedor Assistente',
    'assistente vendedor': 'VA -  Vendedor Assistente',
}


def programa_qualquer(texto):
    """02/12: os 10 do foco primeiro; senão QUALQUER pasta de E:\\PROJETOS cujo nome aparece no texto (Neuróbica, Origami, Tarô,
    XODÓ, Ocrota, BIM...). Devolve o mesmo formato do FOCO (n = 99 fora do foco)."""
    t = ' %s ' % G._norm(texto)
    f = G.programa_do_texto(t)
    if f:
        f = dict(f)
        f['chaves'] = list(f['chaves']) + _SINONIMOS.get(G._norm(f['pasta']).split()[0], [])
        return f
    try:
        nomes = sorted(os.listdir(G.PROJETOS()), key=len, reverse=True)
    except OSError:
        return None
    for alias, prefixo in _ALIASES_PASTA.items():
        if ' %s ' % alias in t:
            n = next((x for x in nomes if G._norm(x).startswith(G._norm(prefixo))), None)
            if n and os.path.isdir(os.path.join(G.PROJETOS(), n)):
                return {'n': G.FORA_DO_FOCO, 'nome': n, 'pasta': n, 'chaves': [alias, G._norm(n)]}
    for n in nomes:
        if not os.path.isdir(os.path.join(G.PROJETOS(), n)) or n.startswith('_'):
            continue
        base = G._norm(re.split(r'\s+[-–]\s+', n)[0])            # "XODO", "VID&A – criar vídeos" -> "vid a"
        chaves = [base] + _SINONIMOS.get(base.split()[0] if base else '', [])
        if base and len(base) >= 3 and any(' %s ' % c in t for c in chaves):
            return {'n': G.FORA_DO_FOCO, 'nome': n, 'pasta': n, 'chaves': chaves}
    for base, sin in _SINONIMOS.items():                         # sinônimo sem pasta com o mesmo nome (ex.: "tarô" -> TAROT)
        if any(' %s ' % s in t for s in sin):
            for n in nomes:
                if G._norm(n).startswith(base):
                    return {'n': G.FORA_DO_FOCO, 'nome': n, 'pasta': n, 'chaves': [base] + sin}
    return None


def conversas_do_programa(texto):
    """as conversas que falam do programa (título, pasta de relatório ou o começo do arquivo), mais recente primeiro."""
    f = programa_qualquer(texto)
    if not f:
        return None, []
    ch = [G._norm(c) for c in _chaves(f)]
    pelo_titulo, pelo_texto = [], []
    for c in indice():
        alvo = G._norm(c['titulo'] + ' ' + c['relatorio'])
        if any(' %s ' % k in ' %s ' % alvo for k in ch):
            pelo_titulo.append(c)                # a conversa É deste programa (título ou pasta de relatório)
            continue
        cab = G._norm(G._ler(c['arquivo'], 3000))
        if sum(cab.count(' %s ' % k) for k in ch) >= 3:
            pelo_texto.append(c)                 # só fala dele (ex.: a conversa do BIM cita o Orfeu): vem depois
    return f, pelo_titulo + pelo_texto


LIMITE_PREVIA = 64 * 1024


def _arquivo_indexado(arquivo):
    """Só documentos Markdown dentro da pasta de conversas, inclusive após resolver links."""
    try:
        raiz = (Path(PASTA_CONVERSAS()) / 'conversas').resolve()
        caminho = Path(arquivo).resolve()
        relativo = caminho.relative_to(raiz)
        if caminho.suffix.lower() != '.md' or not relativo.parts:
            return None
        return caminho, hashlib.sha256(relativo.as_posix().encode('utf-8')).hexdigest()
    except (OSError, RuntimeError, ValueError, TypeError):
        return None


def _versao_relatorio(st):
    return '%x-%x-%x' % (st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def previa(conversa_id, inicio=0, versao=''):
    """Leitura limitada por identificador do índice; não aceita caminhos do cliente."""
    if not isinstance(conversa_id, str) or not re.fullmatch(r'[0-9a-f]{64}', conversa_id):
        return {'ok': False, 'erro': 'Identificador inválido.'}
    if type(inicio) is not int or inicio < 0 or inicio > 2 ** 53 - 1 or (inicio and not versao):
        return {'ok': False, 'erro': 'Posição inválida; reabra o relatório.'}
    for c in indice():
        item = _arquivo_indexado(c.get('arquivo'))
        if not item or item[1] != conversa_id:
            continue
        try:
            with item[0].open('rb') as f:
                st = os.fstat(f.fileno())
                atual = _versao_relatorio(st)
                if versao and versao != atual:
                    return {'ok': False, 'erro': 'Relatório atualizado. Reabra desde o início.'}
                if inicio > st.st_size:
                    return {'ok': False, 'erro': 'Posição fora do relatório.'}
                f.seek(inicio)
                dados = f.read(LIMITE_PREVIA + 1)
                if _versao_relatorio(os.fstat(f.fileno())) != atual:
                    return {'ok': False, 'erro': 'Relatório mudou durante a leitura. Reabra desde o início.'}
        except OSError:
            return {'ok': False, 'erro': 'Relatório indisponível.'}
        parcial = len(dados) > LIMITE_PREVIA
        dec = codecs.getincrementaldecoder('utf-8')(errors='replace')
        texto = dec.decode(dados[:LIMITE_PREVIA], final=not parcial)
        pendente = len(dec.getstate()[0])
        fim = inicio + min(len(dados), LIMITE_PREVIA) - pendente
        return {'ok': True, 'titulo': c.get('titulo', ''), 'texto': texto,
                'parcial': parcial, 'limite_bytes': LIMITE_PREVIA, 'inicio': inicio,
                'fim': fim, 'total_bytes': st.st_size, 'versao': atual,
                'proximo': fim if parcial else None}
    return {'ok': False, 'erro': 'Conversa não encontrada no índice atual.'}


def arvore():
    """Árvore da interface: cada projeto contém suas conversas; o restante fica em 'Sem projeto'.

    Não altera nem move conversas. A classificação usa somente título e pasta de relatório do índice,
    para uma conversa que apenas cita outro programa não ser colocada na árvore errada.
    """
    projetos = {}
    sem_projeto = []
    for c in indice():
        publico = {k: c.get(k) for k in ('comecou', 'ultima', 'situacao', 'nerael', 'titulo')}
        item = _arquivo_indexado(c.get('arquivo'))
        publico['id'] = item[1] if item else None
        f = programa_qualquer('%s %s' % (c.get('titulo', ''), c.get('relatorio', '')))
        if not f:
            sem_projeto.append(publico)
            continue
        nome = f['nome']
        projetos.setdefault(nome, {'nome': nome, 'prioridade': f.get('n', G.FORA_DO_FOCO), 'conversas': []})['conversas'].append(publico)
    ordenados = sorted(projetos.values(), key=lambda p: (p['prioridade'], p['nome'].lower()))
    return {'ok': True, 'projetos': ordenados, 'sem_projeto': sem_projeto,
            'quantidade_projetos': len(ordenados), 'quantidade_conversas': sum(len(p['conversas']) for p in ordenados) + len(sem_projeto)}


_FALTA = re.compile(r'\b(falta|faltam|pr[oó]ximo|pr[oó]ximos passos|pendente|pendentes|n[aã]o (foi )?(feito|testado|ligado)|ainda n[aã]o|'
                    r'a fazer|fica para|precisa (de|ser)|travou|travado|quebrou|quebra|consertar|corrigir)\b', re.I)
# o que menciona o doug como quem faz (conferir, decidir, aval, mandar ao tester...) é dele: o BIM não faz sozinho
_DO_DOUG = re.compile(r'\b(aval|decis[aã]o|decide|escolha|s[oó] com (o )?(ok|sim)|beta tester|doug|douglas|senhor)\b', re.I)


def _frases_de_falta(texto, fonte, limite=12):
    out = []
    for bruto in re.split(r'(?<=[.;!?])\s+|\n', texto):
        s = bruto.strip(' -*>|`')
        if 15 <= len(s) <= 400 and _FALTA.search(s):
            out.append({'frase': s, 'fonte': fonte, 'do_doug': bool(_DO_DOUG.search(s))})
    return out[-limite:]


def _ultimo_dia(arquivo):
    """o bloco '### <dia mais recente>' do .md da conversa."""
    t = G._ler(arquivo)
    m = re.search(r'^### (\d\d/\d\d/\d{4})\s*\n([\s\S]*?)(?=^### |^## |\Z)', t, re.M)
    return (m.group(1), m.group(2)) if m else ('', '')


def mexidos_outra_conta(f, n=8):
    """últimos arquivos do programa que a conta do claude.ai (Desktop Commander) escreveu/editou."""
    pastas = [p for p in (G.pasta_do_programa(f), G.pasta_do_programa(f, 'pasta2')) if p]
    pastas_n = [os.path.normcase(os.path.realpath(p)) for p in pastas] + [os.path.normcase(p) for p in pastas]
    out = []
    try:
        with open(HIST_OUTRA_CONTA(), 'rb') as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - 3000000))
            linhas = fh.read().decode('utf-8', 'replace').splitlines()[1:]
    except OSError:
        return []
    for l in reversed(linhas):
        try:
            o = json.loads(l)
        except ValueError:
            continue
        if o.get('toolName') not in ('write_file', 'edit_block'):
            continue
        c = str((o.get('arguments') or {}).get('file_path') or (o.get('arguments') or {}).get('path') or '')
        if c and any(os.path.normcase(c).startswith(p) for p in pastas_n) and c not in [x['arquivo'] for x in out]:
            out.append({'quando': str(o.get('timestamp', ''))[:16].replace('T', ' '), 'arquivo': c})
            if len(out) >= n:
                break
    return out


def estado_do_programa(texto):
    """tudo o que o BIM precisa para continuar um programa: conversas, ESTADO.md, o que falta, o que precisa do doug."""
    f, convs = conversas_do_programa(texto)
    if not f:
        return None
    pastas = [p for p in (G.pasta_do_programa(f), G.pasta_do_programa(f, 'pasta2')) if p]
    for p in list(pastas):                       # o ESTADO.md fica na pasta do E:; o PROGRAMA é atalho para a pasta real
        prog = os.path.join(p, 'PROGRAMA')
        if os.path.isdir(prog) and os.path.exists(os.path.join(prog, 'ESTADO.md')):
            pastas.append(prog)
    falta = []
    ult = {}
    if convs:                                    # o mais NOVO primeiro: o último dia da conversa, depois o fim do ESTADO.md
        dia, bloco = _ultimo_dia(convs[0]['arquivo'])
        ult = {'titulo': convs[0]['titulo'], 'quando': convs[0]['ultima'], 'situacao': convs[0]['situacao'], 'dia': dia,
               'arquivo': convs[0]['arquivo']}
        falta += list(reversed(_frases_de_falta(bloco, 'conversa "%s" (%s)' % (convs[0]['titulo'][:50], dia))))
    for p in pastas:
        e = os.path.join(p, 'ESTADO.md')
        if os.path.exists(e):
            falta += list(reversed(_frases_de_falta(G._ler(e)[-6000:], 'ESTADO.md de ' + os.path.basename(p))))
    vistos, limpo = set(), []
    for x in falta:
        k = G._norm(x['frase'])[:80]
        if k not in vistos:
            vistos.add(k)
            limpo.append(x)
    return {'programa': f['nome'], 'n': f['n'], 'pastas': pastas, 'conversas': convs[:6], 'ultima_conversa': ult,
            'falta': [x for x in limpo if not x['do_doug']], 'precisa_do_doug': [x for x in limpo if x['do_doug']],
            'outra_conta': mexidos_outra_conta(f)}


def falas_do_estado(st):
    F = G.bim_acoes._fala
    if not st:
        return [F('Não sei de que programa o senhor fala. Diga o nome, por exemplo: o que falta no Orfeu?', 'PROGRAMA', 'curioso')]
    u = st['ultima_conversa']
    falas = [F('%s: achei %d conversa%s. A última foi "%s", %s, %s.' % (
        st['programa'], len(st['conversas']), '' if len(st['conversas']) == 1 else 's', (u.get('titulo') or '?')[:60],
        u.get('quando') or '?', u.get('situacao') or '?') if u else '%s: não achei conversa com o Claude sobre ele.' % st['programa'],
        'CONVERSAS', 'calmo')]
    if st['falta']:
        falas.append(F('Falta: ' + ' | '.join(x['frase'][:110] for x in st['falta'][:3]), 'FALTA', 'calmo'))
    else:
        falas.append(F('Não achei nada escrito como faltando.', 'FALTA', 'calmo'))
    if st['precisa_do_doug']:
        falas.append(F('Precisa do senhor: ' + st['precisa_do_doug'][0]['frase'][:140], 'DOUG', 'enfatico'))
    if st['falta']:
        falas.append(F('Se quiser, diga: continua o %s. Eu monto os pedidos para o Triângulo.' % st['programa'].split(' (')[0], 'PROXIMO', 'curioso'))
    return falas


def pedidos_para_continuar(st, maximo=3, modelo=None, pedido_explicito=None):
    """os primeiros itens do 'falta' (sem os que precisam do doug e sem os que vão contra uma regra) -> pedidos montados."""
    peds = []
    # A ordem escrita pelo doug é a fonte principal e entra primeiro. O histórico complementa as vagas restantes.
    if pedido_explicito:
        partes = re.split(r'\s+[—–]\s+', pedido_explicito, maxsplit=1)
        descricao = partes[1].strip() if len(partes) == 2 else ''
        if descricao:
            texto = 'No %s, continuar o desenvolvimento conforme ordem escrita do doug: %s' % (st['programa'], descricao)
            d = G.montar_pedido(texto, modelo, origem='linha "continuar" escrita pelo doug em PEDIDOS_DO_DOUG.md')
            sufixo = hashlib.sha1(G._norm(pedido_explicito).encode()).hexdigest()[:6]
            d['nome'] = (d['nome'][:32].rstrip('_') + '_' + sufixo)
            d['arquivo'] = d['nome'] + ('.js' if d.get('linguagem') == 'js' else '.py')
            if st['pastas']:
                p0 = st['pastas'][0]
                d['pasta_alvo'] = os.path.join(p0, 'PROGRAMA') if os.path.isdir(os.path.join(p0, 'PROGRAMA')) else p0
                d['programa'] = st['programa']
            peds.append(d)
    for x in st['falta']:
        if len(peds) >= maximo:
            break
        if G.pedido_proibido(x['frase']):
            continue
        texto = 'No %s, continuar o desenvolvimento: %s (fonte: %s)' % (st['programa'], x['frase'], x['fonte'])
        d = G.montar_pedido(texto, modelo, origem='continuação: %s' % x['fonte'])
        # nomes únicos: três itens do mesmo programa davam o mesmo nome curto e o 2º e o 3º eram tomados por repetidos
        sufixo = hashlib.sha1(G._norm(x['frase']).encode()).hexdigest()[:6]
        d['nome'] = (d['nome'][:32].rstrip('_') + '_' + sufixo)
        d['arquivo'] = d['nome'] + ('.js' if d.get('linguagem') == 'js' else '.py')
        if not d.get('pasta_alvo') and st['pastas']:           # programa fora do foco: a pasta vem do próprio estado
            p0 = st['pastas'][0]
            d['pasta_alvo'] = os.path.join(p0, 'PROGRAMA') if os.path.isdir(os.path.join(p0, 'PROGRAMA')) else p0
            d['programa'] = st['programa']
        peds.append(d)
    return peds


if __name__ == '__main__':
    st = estado_do_programa(' '.join(sys.argv[1:]) or 'orfeu')
    print(json.dumps(st, ensure_ascii=False, indent=1)[:6000])
