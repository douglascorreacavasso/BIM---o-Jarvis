"""Teste leve (02/12/2026, Claude): o BIM abre as conversas reais do doug com o Claude (só leitura) e continua o desenvolvimento.
As conversas e os ESTADO.md são os REAIS (só lidos); a fila, o arquivo de pedidos e o estado do BIM são de teste. Sem modelo.
python testes\\teste_conversas_02dez.py"""
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
TMP = os.path.join(BIM, 'workspace', '_teste_conversas_02dez')
shutil.rmtree(TMP, ignore_errors=True)
FILA = os.path.join(TMP, 'FILA_PEDIDOS')
FEED = os.path.join(TMP, 'FEEDBACKS')
os.makedirs(FILA)
os.makedirs(FEED)
os.environ.update(BIM_GERENTE_FILA_PEDIDOS=FILA, BIM_GERENTE_FEEDBACKS=FEED, BIM_GERENTE_ESTADO=os.path.join(TMP, 'estado.json'),
                  BIM_GERENTE_BACKUPS=os.path.join(TMP, 'backups'), BIM_ACOES_PASTAS=TMP)
sys.path.insert(0, os.path.join(BIM, 'bat'))
import bim_gerente as G  # noqa: E402
import bim_conversas as C  # noqa: E402
G.bim_maestro.modelo_disponivel = lambda *a, **k: None

pts, tot = 0, 0


def ok(c, nome):
    global pts, tot
    tot += 1
    pts += bool(c)
    print(('  OK    ' if c else '  FALHA ') + nome)


ok(len(C.indice()) >= 100, 'leu o índice das conversas reais: %d conversas' % len(C.indice()))
for nome, esperado in (('orfeu', 'Orfeu'), ('o neurobica', 'NEUROBICA'), ('o origami', 'Origami'), ('o tarô', 'TAROT'), ('o xodó', 'XODO')):
    f = C.programa_qualquer(nome)
    ok(f and f['nome'].startswith(esperado), 'achou o programa "%s" -> %s' % (nome, f and f['nome']))
f, cs = C.conversas_do_programa('orfeu')
ok(cs and 'orfeu' in G._norm(cs[0]['titulo']), 'a conversa do Orfeu vem antes da do BIM (que só cita o Orfeu): %s' % (cs[0]['titulo'][:50] if cs else None))

r = G.tratar('o que falta no Origami?')
fala = ' | '.join(x['fala'] for x in (r or {}).get('falas', []))
print('   BIM:', fala[:300])
ok('Origami' in fala and 'conversa' in fala, 'pela voz: conta as conversas e o que falta do Origami')
st = C.estado_do_programa('tarô')
ok(st and all('doug' not in x['frase'].lower() for x in st['falta']) and st['precisa_do_doug'],
   'o que precisa do doug fica separado (%d) e não vira pedido' % len((st or {}).get('precisa_do_doug', [])))

r = G.tratar('continua o tarô')
fala = ' | '.join(x['fala'] for x in (r or {}).get('falas', []))
print('   BIM:', fala[:300])
ok('Posso' in fala and not [n for n in os.listdir(FILA) if n.endswith('.md')], 'continuar pela voz: pergunta antes e não grava nada')
G.tratar('sim')
mds = [n for n in os.listdir(FILA) if n.endswith('.md')]
ok(1 <= len(mds) <= 3, 'com o "sim": %d pedido(s) na fila: %s' % (len(mds), mds))
txt = open(os.path.join(FILA, mds[0]), encoding='utf-8').read() if mds else ''
ok('pasta_alvo:' in txt and 'TAROT' in txt.upper() and 'continuação' in txt, 'o pedido aponta a pasta do Tarô e diz de onde veio')

for n in mds:
    os.remove(os.path.join(FILA, n))
with open(os.path.join(FEED, 'PEDIDOS_DO_DOUG.md'), 'w', encoding='utf-8') as fh:
    fh.write('# P\n<!-- PEDIDOS -->\n- continuar: origami\n')
c = G.ciclo_automatico()
ok(c.get('continuados') and c['na_fila'] and not c['erros'], 'pelo arquivo ("- continuar: origami"): %d pedido(s) na fila, sem erro' % len(c['na_fila']))
ok(not G.ler_pedidos_do_doug(), 'a linha "continuar:" não virou pedido solto')
c2 = G.ciclo_automatico()
ok(not c2.get('continuados'), 'segunda volta não repete')
print('RESULTADO: %d de %d' % (pts, tot))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if pts == tot else 1)
