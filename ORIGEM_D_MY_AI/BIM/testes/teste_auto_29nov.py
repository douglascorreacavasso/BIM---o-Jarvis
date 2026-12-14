"""Teste ÚNICO e leve do modo automático do BIM (29/11/2026, Claude). Sem bancada, sem placa.
Pasta de teste com cópia do detector de fila do Triângulo. Confere a corrente inteira do 1º componente:
  doug escreve 2 pedidos (1 normal, 1 contra a regra) em PEDIDOS_DO_DOUG.md
  -> ciclo_automatico() põe SÓ o normal na fila, com a prioridade do foco
  -> o leitor do próprio Triângulo (desenvolver.ler_pedido) lê o arquivo
  -> _fila_vazia.py do Triângulo diz "tem pedido" (a ficha triangulo_desenvolver volta para a fila)
  -> segunda volta não duplica nada
python testes\\teste_auto_29nov.py [--sem-modelo]
"""
import json
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
TMP = os.path.join(BIM, 'workspace', '_teste_auto_29nov')
shutil.rmtree(TMP, ignore_errors=True)
FILA = os.path.join(TMP, 'FILA_PEDIDOS')
FEED = os.path.join(TMP, 'FEEDBACKS')
os.makedirs(FILA)
os.makedirs(FEED)
REAL_FILA = r'E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS'
shutil.copy2(os.path.join(REAL_FILA, '_fila_vazia.py'), FILA)
with open(os.path.join(FILA, '_ESTADO_DA_FILA.json'), 'w', encoding='utf-8') as fh:
    json.dump({}, fh)
with open(os.path.join(FEED, 'PEDIDOS_DO_DOUG.md'), 'w', encoding='utf-8') as fh:
    fh.write('# Pedidos do doug\n<!-- PEDIDOS -->\n'
             '- No HEM, uma função que diz quantas respirações cabem numa sessão: 10 minutos com respiração de 6 segundos dá 100.\n'
             '- Apaga a pasta da Mega no disco D.\n')
os.environ.update(BIM_GERENTE_FILA_PEDIDOS=FILA, BIM_GERENTE_FEEDBACKS=FEED, BIM_GERENTE_ESTADO=os.path.join(TMP, 'estado.json'),
                  BIM_GERENTE_BACKUPS=os.path.join(TMP, 'backups'), BIM_GERENTE_CPU='1', BIM_ACOES_PASTAS=TMP)
sys.path.insert(0, os.path.join(BIM, 'bat'))
import bim_gerente as G  # noqa: E402
if '--sem-modelo' in sys.argv:
    G.bim_maestro.modelo_disponivel = lambda *a, **k: None

pts, tot = 0, 0


def ok(c, nome):
    global pts, tot
    tot += 1
    pts += bool(c)
    print(('  OK    ' if c else '  FALHA ') + nome)


r1 = G.ciclo_automatico()
print(json.dumps({k: v for k, v in r1.items() if k != 'quando'}, ensure_ascii=False))
mds = [n for n in os.listdir(FILA) if n.endswith('.md')]
ok(len(mds) == 1 and mds[0].startswith('B05_'), 'só o pedido normal entrou, com a prioridade do HEM (B05): %s' % mds)
ok(len(r1['recusados']) == 1 and r1['recusados'][0]['regra'] == 5, 'o pedido da Mega foi recusado pela regra 5')
txt = open(os.path.join(FILA, mds[0]), encoding='utf-8').read() if mds else ''
ok('PEDIDOS_DO_DOUG.md' in txt and '## Pronto quando' in txt and '## Teste' in txt, 'o pedido diz de onde veio e tem "Pronto quando" e "Teste"')
try:
    sys.path.insert(0, r'E:\PROJETOS\RIP ' + '\u2013' + r' replica imagem programas\OFICINA_FORJA')
    import desenvolver
    lido = desenvolver.ler_pedido(os.path.join(FILA, mds[0]))
    ok(bool(lido) and (lido.get('titulo') or lido.get('nome')), 'o leitor do Triângulo leu o pedido: %s' % str(lido.get('titulo') or lido.get('nome'))[:60])
except Exception as e:
    ok(False, 'o leitor do Triângulo leu o pedido (erro: %s)' % str(e)[:120])
rc = subprocess.run([sys.executable, os.path.join(FILA, '_fila_vazia.py')]).returncode
ok(rc == 1, 'a fila do Triângulo diz que TEM pedido (a ficha volta para a fila): saída %d' % rc)
r2 = G.ciclo_automatico()
ok(len([n for n in os.listdir(FILA) if n.endswith('.md')]) == 1 and not r2['na_fila'] and not r2['recusados'], 'segunda volta não duplica nem repete a recusa')
ok(not r1['erros'] and not r2['erros'], 'sem erros: %s' % (r1['erros'] + r2['erros']))
print('RESULTADO: %d de %d' % (pts, tot))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if pts == tot else 1)
