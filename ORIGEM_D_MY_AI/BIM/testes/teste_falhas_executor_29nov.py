"""Teste de 29/11/2026 (Claude): o gerente do BIM passa a enxergar as FALHAS DO EXECUTOR (antes só via o Triângulo).

Parte A, executor de mentira (pasta do teste): 4 fichas
  - desistiu (traceback com quadro de biblioteca por último)  -> entra, ponto exato = código do doug, não a biblioteca
  - falhou 2 vezes                                           -> entra
  - falhou 1 vez                                             -> NÃO entra (controle)
  - concluída (com falhas antigas)                           -> NÃO entra (controle)
Parte B, o caminho da voz com o executor REAL só lido e uma CÓPIA do PARA_O_CLAUDE.md:
  "separa o que travou para o Claude" -> pergunta "Posso?" e não grava nada; "não" -> nada; de novo + "sim" -> grava
  na cópia, sem duplicar na segunda vez. O PARA_O_CLAUDE.md real fica intocado (conferido pelo tamanho e data).
Não chama modelo nenhum, não roda bancada. Tudo o que grava fica em BIM\\workspace\\_teste_falhas_29nov (apagado no fim).
"""
import json
import os
import shutil
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
TMP = os.path.join(BIM, 'workspace', '_teste_falhas_29nov')
shutil.rmtree(TMP, ignore_errors=True)
EXE = os.path.join(TMP, 'EXECUTOR')
os.makedirs(os.path.join(EXE, 'LOGS'))
os.makedirs(os.path.join(TMP, 'FILA_PEDIDOS'))
os.makedirs(os.path.join(TMP, 'FEEDBACKS'))
REAL_TRI = r'E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA'
REAL_PC = os.path.join(REAL_TRI, 'PARA_O_CLAUDE.md')
antes_real = (os.path.getsize(REAL_PC), os.path.getmtime(REAL_PC))
os.environ.update(BIM_GERENTE_FILA_PEDIDOS=os.path.join(TMP, 'FILA_PEDIDOS'), BIM_GERENTE_FEEDBACKS=os.path.join(TMP, 'FEEDBACKS'),
                  BIM_GERENTE_ESTADO=os.path.join(TMP, 'estado.json'), BIM_GERENTE_BACKUPS=os.path.join(TMP, 'backups'),
                  BIM_ACOES_PASTAS=TMP)
sys.path.insert(0, os.path.join(BIM, 'bat'))
import bim_gerente as G  # noqa: E402

pontos, total = 0, 0


def ok(cond, nome):
    global pontos, total
    total += 1
    pontos += bool(cond)
    print(('  OK   ' if cond else '  FALHA') + ' ' + nome)


# ------------------------------------------------------------------ parte A
print('A) executor de mentira')
estado = """# Executor sem Claude: relatório (29/11 01:43)

Trava pesada: livre
Agora: nada

| Trabalho | Dono | Situação | Detalhe | Tentativas |
| --- | --- | --- | --- | --- |
| cis_teste_desistiu | conversa CIS (Claude) | desistiu por enquanto | erro sem tipo conhecido (código de saída 1; mensagem: Traceback (most recent call last):; MESMO erro da tentativa anterior); 4 tentativas | 4 |
| orfeu_teste_duas | conversa Orfeu (Claude) | esperando a próxima rodada | volta às 29/11 03:28 | 2 |
| hem_teste_uma | conversa HEM (Claude) | esperando a próxima rodada | volta logo | 1 |
| astral_teste_feito | conversa ASTRAL (Claude) | concluído | condição de concluído já cumprida | 3 |

- 28/11 22:33 (cis_teste_desistiu) Desisti por enquanto de "CIS teste": erro sem tipo conhecido.
- 28/11 20:33 (cis_teste_desistiu) Falhou: erro sem tipo conhecido (mensagem: Traceback). Tentativa 3 de 4.
- 28/11 20:00 (orfeu_teste_duas) Falhou: UnicodeDecodeError (mensagem: 'utf-8' codec can't decode). Tentativa 1 de 4.
- 28/11 21:00 (orfeu_teste_duas) Falhou: UnicodeDecodeError (mensagem: 'utf-8' codec can't decode). Tentativa 2 de 4.
- 28/11 21:30 (hem_teste_uma) Falhou: passou do tempo máximo. Tentativa 1 de 4.
- 27/11 10:00 (astral_teste_feito) Falhou: x. Tentativa 1 de 4.
- 27/11 11:00 (astral_teste_feito) Falhou: x. Tentativa 2 de 4.
"""
with open(os.path.join(EXE, 'ESTADO_AGORA.txt'), 'w', encoding='utf-8') as fh:
    fh.write(estado)
with open(os.path.join(EXE, 'LOGS', 'cis_teste_desistiu.log'), 'w', encoding='utf-8') as fh:
    fh.write('rodada antiga\nTraceback (most recent call last):\n  File "C:\\velho.py", line 1, in velho\nKeyError: 1\n'
             'nova rodada\nTraceback (most recent call last):\n'
             '  File "C:\\Users\\Douglas\\Downloads\\CIS - Clone Imagem Site\\analisador.py", line 534, in esferas_brancas\n'
             '    cv2.circle(mk, (x, y), r, 1, -1)\n'
             '  File "C:\\Python314\\Lib\\site-packages\\cv2\\x.py", line 9, in circle\n'
             'cv2.error: OpenCV(5.0.0) :-1: error: (-5:Bad argument) in function \'circle\'\n'
             '> Overload resolution failed:\n>  - int too big to convert\n')
with open(os.path.join(EXE, 'LOGS', 'orfeu_teste_duas.log'), 'w', encoding='utf-8') as fh:
    fh.write('Traceback (most recent call last):\n  File "D:\\ORFEU\\exercicios.py", line 77, in ler_letra\n'
             '    t = open(p).read()\nUnicodeDecodeError: \'utf-8\' codec can\'t decode byte 0xe7 in position 12\n')
os.environ['BIM_GERENTE_EXECUTOR'] = EXE
fs = {c['id']: c for c in G.falhas_do_executor()}
print('   achou:', sorted(fs))
ok('executor_cis_teste_desistiu' in fs, 'ficha que desistiu entra')
ok('executor_orfeu_teste_duas' in fs, 'ficha com 2 falhas entra')
ok('executor_hem_teste_uma' not in fs, 'ficha com 1 falha NÃO entra (controle)')
ok('executor_astral_teste_feito' not in fs, 'ficha concluída NÃO entra (controle)')
c = fs.get('executor_cis_teste_desistiu', {})
ok('analisador.py' in c.get('onde_travou', '') and 'linha 534' in c.get('onde_travou', ''), 'ponto exato = analisador.py linha 534 (código do doug, não a biblioteca)')
ok('int too big' in c.get('ultimo_erro', '') and 'cv2.error' in c.get('ultimo_erro', ''), 'último erro com a explicação do OpenCV')
ok('velho.py' not in c.get('onde_travou', ''), 'usa o ÚLTIMO traceback do log, não um antigo')
o = fs.get('executor_orfeu_teste_duas', {})
ok('exercicios.py' in o.get('onde_travou', '') and 'UnicodeDecodeError' in o.get('ultimo_erro', ''), 'Orfeu: arquivo e erro certos')
pr = G.programa_do_texto(o.get('programa', ''))
ok(pr and pr['n'] == 4, 'Orfeu cai na prioridade 4 do foco')

# ------------------------------------------------------------------ parte B
print('\nB) caminho da voz, executor REAL só lido, cópia do PARA_O_CLAUDE')
del os.environ['BIM_GERENTE_EXECUTOR']
copia = os.path.join(TMP, 'PARA_O_CLAUDE.md')
shutil.copy2(REAL_PC, copia)
os.environ['BIM_GERENTE_PARA_O_CLAUDE'] = copia
reais = G.falhas_do_executor()
print('   falhas reais do executor agora:', [x['id'] for x in reais])
tam0 = os.path.getsize(copia)
r1 = G.tratar('separa o que travou para o Claude')
fala1 = ' '.join(f['fala'] for f in (r1 or {}).get('falas', []))
print('   BIM:', fala1)
novos = G.travados_novos()
if novos:
    ok('Posso' in fala1 and G.aguardando(), 'pergunta "Posso?" antes de gravar')
    ok(os.path.getsize(copia) == tam0, 'nada gravado antes do "sim"')
    r2 = G.tratar('não')
    ok(os.path.getsize(copia) == tam0 and not G.aguardando(), '"não" cancela sem gravar')
    G.tratar('separa o que travou para o Claude')
    r3 = G.tratar('sim')
    print('   BIM:', ' '.join(f['fala'] for f in (r3 or {}).get('falas', [])))
    txt = open(copia, encoding='utf-8').read()
    ok(all(('## ' + x['id']) in txt for x in novos), 'com o "sim", os %d casos entraram na cópia' % len(novos))
    ok('**Prioridade do foco:**' in txt.split('## ' + novos[0]['id'], 1)[1][:2500], 'caso com prioridade do foco')
    ok(os.path.isdir(os.path.join(TMP, 'backups')) and os.listdir(os.path.join(TMP, 'backups')), 'backup feito antes (regra 3)')
    tam1 = os.path.getsize(copia)
    G.tratar('separa o que travou para o Claude')
    r4 = G.tratar('sim')
    ok(os.path.getsize(copia) == tam1, 'segunda vez não duplica')
    lista = open(os.path.join(TMP, 'PARA_O_CLAUDE_POR_PRIORIDADE.md'), encoding='utf-8').read()
    ok(all(x['id'] in lista for x in novos), 'lista por prioridade refeita com os casos')
else:
    ok('Tudo o que travou' in fala1, 'sem falhas reais: diz que já está tudo lá')
r5 = G.resumo_desenvolvimento()
ok('travados_fora_do_claude' in r5, 'resumo traz a contagem de travados fora do PARA_O_CLAUDE')
ok((os.path.getsize(REAL_PC), os.path.getmtime(REAL_PC)) == antes_real, 'PARA_O_CLAUDE.md REAL intocado')

print('\nRESULTADO: %d de %d' % (pontos, total))
with open(os.path.join(BIM, 'workspace', 'resultado_teste_falhas_29nov.json'), 'w', encoding='utf-8') as fh:
    json.dump({'pontos': pontos, 'total': total, 'falhas_reais': [x['id'] for x in reais]}, fh, ensure_ascii=False, indent=1)
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if pontos == total else 1)
