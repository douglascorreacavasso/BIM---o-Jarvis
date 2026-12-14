"""Teste leve do 2º componente (02/12/2026, Claude): o BIM liga no programa a proposta pronta do Triângulo. Sem modelo, sem placa.
Tudo em pasta de teste (programas e entregas de mentira). python testes\\teste_integrar_02dez.py"""
import json
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
TMP = os.path.join(BIM, 'workspace', '_teste_integrar_02dez')
shutil.rmtree(TMP, ignore_errors=True)
TRI = os.path.join(TMP, 'TRIANGULO')
DES = os.path.join(TRI, 'DESENVOLVIDOS')
PROJ = os.path.join(TMP, 'PROJETOS')
FEED = os.path.join(TMP, 'FEEDBACKS')
for d in (DES, PROJ, FEED, os.path.join(TRI, 'FILA_PEDIDOS')):
    os.makedirs(d)
os.environ.update(BIM_GERENTE_TRIANGULO=TRI, BIM_GERENTE_FILA_PEDIDOS=os.path.join(TRI, 'FILA_PEDIDOS'), BIM_GERENTE_FEEDBACKS=FEED,
                  BIM_GERENTE_ESTADO=os.path.join(TMP, 'estado.json'), BIM_GERENTE_BACKUPS=os.path.join(TMP, 'backups'),
                  BIM_GERENTE_PARA_O_CLAUDE=os.path.join(TRI, 'PARA_O_CLAUDE.md'), BIM_GERENTE_PROJETOS=PROJ,
                  BIM_GERENTE_EXECUTOR=os.path.join(TMP, 'EXE'), BIM_ACOES_PASTAS=TMP)
sys.path.insert(0, os.path.join(BIM, 'bat'))
import bim_gerente as G  # noqa: E402
import bim_integrar as I  # noqa: E402
G.bim_maestro.modelo_disponivel = lambda *a, **k: None

HEM = os.path.join(PROJ, 'HEM - HIPNOSE E MEDITACAO')
ORF = os.path.join(PROJ, 'ORFEU')
os.makedirs(HEM)
os.makedirs(ORF)
with open(os.path.join(ORF, 'tocador.py'), 'w', encoding='utf-8') as fh:
    fh.write('def tocar():\n    return 1\n')
with open(os.path.join(TRI, 'PARA_O_CLAUDE.md'), 'w', encoding='utf-8') as fh:
    fh.write('# PARA O CLAUDE\n\n## hem_respiracoes_02dez_1 integrar no programa real\n- **Pedido:** x\n- **Situação:** aberto\n')


def entrega(nome, programa, novos=None, alvo=None, script=None):
    p = os.path.join(DES, '20261202_%s' % nome)
    os.makedirs(os.path.join(p, 'novo'))
    for n, t in (novos or {}).items():
        with open(os.path.join(p, 'novo', n), 'w', encoding='utf-8') as fh:
            fh.write(t)
    with open(os.path.join(p, 'RESULTADO.json'), 'w', encoding='utf-8') as fh:
        json.dump({'nome': nome, 'pedido': nome, 'situacao': 'proposta_pronta', 'programa_real': programa}, fh)
    with open(os.path.join(p, 'PONTO_DE_LIGACAO.md'), 'w', encoding='utf-8') as fh:
        fh.write('# Ponto\n' + ('- Arquivo do programa: `%s`\n' % alvo if alvo else ''))
    if script:
        with open(os.path.join(p, 'aplicar_ligacao.py'), 'w', encoding='utf-8') as fh:
            fh.write(script)


entrega('hem_respiracoes', HEM, {'respiracoes.py': 'def respiracoes(minutos, segundos):\n    return 0 if minutos <= 0 or segundos <= 0 else int(minutos * 60 // segundos)\n'})
LIGA_OK = ("import sys\nALVO = sys.argv[1]\nMARCA = '# LIGADO_ORFEU_BPM'\nt = open(ALVO, encoding='utf-8').read()\n"
           "if MARCA in t:\n    print('já ligado'); sys.exit(0)\nopen(ALVO, 'a', encoding='utf-8').write('\\n' + MARCA + '\\ndef bpm(x):\\n    return 60000 / x\\n')\nprint('ligado')\n")
entrega('orfeu_bpm', ORF, {'bpm.py': 'def bpm(x):\n    return 60000 / x\n'}, alvo=os.path.join(ORF, 'tocador.py'), script=LIGA_OK)
LIGA_RUIM = ("import sys\nALVO = sys.argv[1]\nMARCA = '# LIGADO_ORFEU_QUEBRA'\nopen(ALVO, 'a', encoding='utf-8').write('\\n' + MARCA + '\\ndef quebrado(:\\n')\nprint('ligado')\n")
entrega('orfeu_quebra', ORF, {'q.py': 'x = 1\n'}, alvo=os.path.join(ORF, 'tocador.py'), script=LIGA_RUIM)
entrega('orfeu_precisa_claude', ORF, {'y.py': 'y = 2\n'}, alvo=os.path.join(ORF, 'tocador.py'))
entrega('mcr_mega', G.MEGA_D, {'m.py': 'm = 1\n'})

pts, tot = 0, 0


def ok(c, nome):
    global pts, tot
    tot += 1
    pts += bool(c)
    print(('  OK    ' if c else '  FALHA ') + nome)


ps = {p['nome']: p for p in I.propostas()}
ok(ps['hem_respiracoes']['tipo'] == 'modulo' and ps['orfeu_bpm']['tipo'] == 'script' and ps['orfeu_precisa_claude']['tipo'] == 'claude',
   'classificou: módulo solto, script de ligação, precisa do Claude')
ok(not I.aplicar(ps['hem_respiracoes'], sim=False)['ok'] and not os.path.exists(os.path.join(HEM, '_do_triangulo')), 'sem o sim: nada feito (regra 10)')

# voz: pergunta, "sim", liga
r = G.tratar('aplica a proposta do HEM')
fala = ' '.join(f['fala'] for f in (r or {}).get('falas', []))
ok('Posso' in fala and 'hem respiracoes' in fala.lower(), 'pela voz: "%s"' % fala[:90])
r = G.tratar('sim')
dest = os.path.join(HEM, '_do_triangulo', 'hem_respiracoes')
ok(os.path.exists(os.path.join(dest, 'respiracoes.py')) and os.path.exists(os.path.join(dest, 'DE_ONDE_VEIO.md')), 'com o "sim": módulo copiado para _do_triangulo')
ok('resolvido' in open(os.path.join(TRI, 'PARA_O_CLAUDE.md'), encoding='utf-8').read(), 'a pendência do PARA_O_CLAUDE virou "resolvido"')

# arquivo do doug: "- aplicar: orfeu_bpm" e "- aplicar: orfeu_quebra"
antes = open(os.path.join(ORF, 'tocador.py'), encoding='utf-8').read()
with open(os.path.join(FEED, 'PEDIDOS_DO_DOUG.md'), 'w', encoding='utf-8') as fh:
    fh.write('# P\n<!-- PEDIDOS -->\n- aplicar: orfeu_bpm\n- aplicar: orfeu_quebra\n- aplicar: orfeu_precisa_claude\n')
c = G.ciclo_automatico()
ap = {x['nome']: x for x in c.get('aplicadas', [])}
toc = open(os.path.join(ORF, 'tocador.py'), encoding='utf-8').read()
ok(ap.get('orfeu_bpm', {}).get('ok') and '# LIGADO_ORFEU_BPM' in toc, 'pelo arquivo: script de ligação rodou e o arquivo do programa compila')
ok(ap.get('orfeu_quebra', {}).get('ok') is False and 'QUEBRA' not in toc, 'script que quebra o arquivo: DESFEITO, programa ficou como estava')
ok(ap.get('orfeu_precisa_claude', {}).get('ok') is False and 'orfeu_precisa_claude_ligar_no_programa' in open(os.path.join(TRI, 'PARA_O_CLAUDE.md'), encoding='utf-8').read(),
   'o que precisa escrever ligação foi para o PARA_O_CLAUDE')
ok(not [p for p in G.ler_pedidos_do_doug()], 'linhas "aplicar:" não viraram pedido novo para o Triângulo')
c2 = G.ciclo_automatico()
ok(not c2.get('aplicadas') and open(os.path.join(ORF, 'tocador.py'), encoding='utf-8').read().count('# LIGADO_ORFEU_BPM') == 1, 'segunda volta não aplica de novo')
w = I.aplicar(ps['mcr_mega'], sim=True)
ok(not w['ok'] and w.get('regra') == 5, 'programa dentro da pasta da Mega: recusado pela regra 5')
print('RESULTADO: %d de %d' % (pts, tot))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if pts == tot else 1)
