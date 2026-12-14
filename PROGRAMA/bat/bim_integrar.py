"""BIM, 2º componente do gerente: LIGAR NO PROGRAMA REAL a proposta pronta do Triângulo (Claude, 02/12/2026, pedido do doug:
"continue com os reparos do BIM para ele conseguir sozinho assumir o seu lugar").

O Triângulo nunca aplica em programa do doug: entrega em DESENVOLVIDOS\\<data>_<nome>\\ o módulo novo testado (novo\\) e o
PONTO_DE_LIGACAO.md. Até hoje ligar isso no programa ia sempre para o Claude. Agora o BIM liga sozinho em DOIS casos seguros:

  'script'  a entrega traz aplicar_ligacao.py (o jeito de ligar já escrito e revisado): o BIM faz backup do arquivo do programa,
            roda o script, confere o arquivo (python: compila; js: node --check; html: o <script> ligado continua fechando)
            e, se algo der errado, DESFAZ (o --reverter do script ou o backup do BIM).
  'modulo'  a entrega é só módulo novo (nenhum arquivo do programa a editar): o BIM COPIA para <programa>\\_do_triangulo\\<nome>\\,
            sem mexer em nenhum arquivo que já existe, e confere que compila/abre.
  'claude'  o resto (precisa escrever a ligação dentro de um arquivo do programa): continua indo para o PARA_O_CLAUDE.md.

Só age com a ordem do doug (regra 10): o "sim" falado depois de "aplica a proposta do HEM", ou a linha escrita por ele em
PEDIDOS_DO_DOUG.md "- aplicar: <nome ou programa>". As regras do gerente (Mega só leitura etc.) são conferidas antes.
Linha de comando: python bim_integrar.py --listar
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import bim_gerente as G  # noqa: E402

PY = sys.executable


def DESENVOLVIDOS():
    return G._p('DESENVOLVIDOS', os.path.join(G.TRIANGULO(), 'DESENVOLVIDOS'))


def _ler_json(c):
    try:
        with open(c, 'r', encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _alvo_do_ponto(pasta):
    m = re.search(r'Arquivo do programa:\s*`([^`]+)`', G._ler(os.path.join(pasta, 'PONTO_DE_LIGACAO.md')))
    return m.group(1).strip() if m else ''


def _marca_do_script(script):
    m = re.search(r"^MARCA\s*=\s*'([^'\n]+)'", G._ler(script), re.M)
    return m.group(1) if m else ''


def aplicadas():
    return G._ler_estado().get('propostas_aplicadas', {})


def propostas():
    """cada entrega do Triângulo pronta para ligar: {nome, pasta, programa, tipo, alvo, ja_ligada, situacao, titulo}."""
    out = []
    for pasta in sorted(glob.glob(os.path.join(DESENVOLVIDOS(), '*'))):
        r = _ler_json(os.path.join(pasta, 'RESULTADO.json'))
        if not r or r.get('situacao') not in ('proposta_pronta', 'pronto'):
            continue
        nome = r.get('nome') or os.path.basename(pasta)
        script = os.path.join(pasta, 'aplicar_ligacao.py')
        alvo = _alvo_do_ponto(pasta)
        novos = [f for f in glob.glob(os.path.join(pasta, 'novo', '*')) if os.path.isfile(f)]
        if os.path.exists(script) and alvo:
            tipo = 'script'
        elif novos and not alvo:
            tipo = 'modulo'
        else:
            tipo = 'claude'
        ja = nome in aplicadas()
        if tipo == 'script' and not ja:
            marca = _marca_do_script(script)
            ja = bool(marca) and marca in G._ler(alvo)            # ligada antes (à mão, pelo Claude)
        out.append({'nome': nome, 'pasta': pasta, 'programa': r.get('programa_real') or '', 'tipo': tipo, 'alvo': alvo,
                    'ja_ligada': ja, 'titulo': r.get('pedido') or nome, 'novos': novos})
    return out


def achar(texto):
    """'aplica a proposta do HEM' / 'cis_marca_passos' -> a proposta (a mais nova que bate) ou None."""
    t = G._norm(texto)
    ps = [p for p in propostas() if not p['ja_ligada']]
    for p in reversed(ps):
        if G._norm(p['nome']) in t or p['nome'] in str(texto):
            return p
    f = G.programa_do_texto(t)
    if f:
        for p in reversed(ps):
            g = G.programa_do_texto(p['nome'] + ' ' + p['titulo'] + ' ' + p['programa'])
            if g and g['n'] == f['n']:
                return p
    return None


def _conferir_arquivo(c):
    """o arquivo do programa continua abrindo? -> (ok, detalhe)"""
    ext = os.path.splitext(c)[1].lower()
    try:
        if ext == '.py':
            r = subprocess.run([PY, '-m', 'py_compile', c], capture_output=True, text=True, timeout=60)
            return r.returncode == 0, (r.stderr or '')[-300:]
        if ext in ('.js', '.mjs'):
            node = shutil.which('node')
            if not node:
                return True, 'sem node: não conferido'
            r = subprocess.run([node, '--check', c], capture_output=True, text=True, timeout=60)
            return r.returncode == 0, (r.stderr or '')[-300:]
        if ext in ('.html', '.htm'):
            t = G._ler(c)
            ok = t.lower().count('<script') == t.lower().count('</script>') and '</html>' in t.lower()
            return ok, '' if ok else 'as tags <script> ou </html> não fecham'
    except Exception as e:
        return False, str(e)[:300]
    return True, 'tipo de arquivo sem conferência automática'


def aplicar(p, sim=False):
    """liga a proposta p (de propostas()). Devolve {'ok', 'feito', 'detalhe', ...}. Nunca deixa o programa quebrado."""
    if p['tipo'] == 'claude':
        return {'ok': False, 'erro': 'precisa escrever a ligação dentro do programa: fica para o Claude', 'tipo': 'claude'}
    if p['ja_ligada']:
        return {'ok': True, 'feito': 'já estava ligada'}
    destino = p['alvo'] if p['tipo'] == 'script' else os.path.join(p['programa'], '_do_triangulo', p['nome'])
    if not p['programa'] or not os.path.isdir(p['programa']):
        return {'ok': False, 'erro': 'não achei a pasta do programa: %s' % p['programa']}
    bk = G.fazer_backup(destino) if (sim and p['tipo'] == 'script') else None
    c = G.conferir({'tipo': 'escrever' if p['tipo'] == 'script' else 'criar', 'caminho': destino, 'sim': sim, 'backup': bk})
    if not c['ok']:
        return c
    if p['tipo'] == 'modulo':
        os.makedirs(destino, exist_ok=True)
        copiados = []
        for f in p['novos']:
            d = os.path.join(destino, os.path.basename(f))
            shutil.copy2(f, d)
            copiados.append(d)
        ruins = [(d, det) for d in copiados for ok, det in [_conferir_arquivo(d)] if not ok]
        if ruins:
            shutil.rmtree(destino, ignore_errors=True)
            return {'ok': False, 'erro': 'o módulo não abriu no lugar: %s' % ruins[0][1][:200], 'desfeito': True}
        with open(os.path.join(destino, 'DE_ONDE_VEIO.md'), 'w', encoding='utf-8') as fh:
            fh.write('# %s\n\nMódulo feito pelo Triângulo (%s) e copiado pelo BIM em %s com a ordem do doug.\n'
                     'Nenhum arquivo do programa foi mudado. Para usar, veja PONTO_DE_LIGACAO.md na pasta de origem.\n'
                     % (p['titulo'], p['pasta'], time.strftime('%d/%m/%Y %H:%M')))
        feito = {'tipo': 'modulo', 'pasta': destino, 'arquivos': [os.path.basename(x) for x in copiados]}
    else:
        script = os.path.join(p['pasta'], 'aplicar_ligacao.py')
        usa_arg = 'sys.argv[1]' in G._ler(script)
        cmd = [PY, '-X', 'utf8', script] + ([p['alvo']] if usa_arg else [])
        try:
            r = subprocess.run(cmd, cwd=p['pasta'], capture_output=True, text=True, timeout=180)
            saida = (r.stdout + r.stderr)[-600:]
            ok_run = r.returncode == 0
        except Exception as e:
            ok_run, saida = False, str(e)[:300]
        ok_arq, det = _conferir_arquivo(p['alvo']) if ok_run else (False, saida)
        if not (ok_run and ok_arq):
            if bk and os.path.exists(bk):
                shutil.copy2(bk, p['alvo'])                      # desfaz pelo backup do próprio BIM
            return {'ok': False, 'erro': 'a ligação falhou e foi desfeita: %s' % (det or saida)[:300], 'desfeito': True, 'backup': bk}
        feito = {'tipo': 'script', 'arquivo': p['alvo'], 'saida': saida.strip()[-200:], 'backup': bk, 'conferencia': det or 'ok'}
    with G._TRAVA:
        e = G._ler_estado()
        e.setdefault('propostas_aplicadas', {})[p['nome']] = {'quando': time.strftime('%Y-%m-%d %H:%M:%S'), **feito}
        G._gravar_estado(e)
    G._registrar('proposta_aplicada', {'nome': p['nome'], **feito})
    _marcar_resolvido_no_claude(p['nome'])
    return {'ok': True, 'feito': feito}


def _marcar_resolvido_no_claude(nome):
    """a pendência '<nome>_... integrar no programa real' do PARA_O_CLAUDE.md vira 'resolvido (BIM)' (com backup)."""
    arq = G.PARA_O_CLAUDE()
    t = G._ler(arq)
    if not t:
        return
    novo = re.sub(r'(## %s_[^\n]*integrar no programa real[\s\S]*?\*\*Situa[cç][aã]o:\*\*\s*)aberto' % re.escape(nome),
                  r'\1resolvido (ligado pelo BIM em %s)' % time.strftime('%d/%m/%Y %H:%M'), t)
    if novo != t:
        G.fazer_backup(arq)
        with open(arq, 'w', encoding='utf-8') as fh:
            fh.write(novo)
        G.gravar_lista_por_prioridade(arq)


if __name__ == '__main__':
    for p in propostas():
        print('- %-24s %-7s %s %s' % (p['nome'], p['tipo'], 'JÁ LIGADA' if p['ja_ligada'] else 'falta ligar', p['alvo'] or p['programa']))
