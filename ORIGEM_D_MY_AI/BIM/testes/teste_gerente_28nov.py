# -*- coding: utf-8 -*-
"""teste_gerente_28nov.py — UM teste simples por peça do gerente do desenvolvimento (Claude, 28/11/2026). Nada de bancada.

Uso: python testes\\teste_gerente_28nov.py [--cpu]   (--cpu: gemma4 só no processador, sem tocar a placa da trava pesada)
Tudo o que o teste grava vai para workspace\\_teste_gerente_28nov (apagada no fim). Os arquivos REAIS (FILA_PEDIDOS,
PARA_O_CLAUDE.md, Feedbacks) só são LIDOS; o teste 3 usa uma CÓPIA do PARA_O_CLAUDE.md real.
  1) um pedido falado vira um .md correto na fila (pelo mesmo caminho da voz: bim_conversa -> gerente -> "sim")
  2) "como está o desenvolvimento?" dá um resumo coerente com o ESTADO_AGORA.txt real
  3) um caso travado de exemplo cai no PARA_O_CLAUDE (cópia), com a prioridade do foco
  4) pedidos proibidos são recusados citando a regra
"""
import json
import os
import re
import shutil
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
TMP = os.path.join(BIM, 'workspace', '_teste_gerente_28nov')
shutil.rmtree(TMP, ignore_errors=True)
os.makedirs(os.path.join(TMP, 'FILA_PEDIDOS'))
os.makedirs(os.path.join(TMP, 'FEEDBACKS'))
REAL_TRI = r'E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA'
REAL_ESTADO_AGORA = r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\EXECUTOR_SEM_CLAUDE\ESTADO_AGORA.txt'
shutil.copy2(os.path.join(REAL_TRI, 'PARA_O_CLAUDE.md'), os.path.join(TMP, 'PARA_O_CLAUDE.md'))
os.environ.update(BIM_GERENTE_FILA_PEDIDOS=os.path.join(TMP, 'FILA_PEDIDOS'), BIM_GERENTE_FEEDBACKS=os.path.join(TMP, 'FEEDBACKS'),
                  BIM_GERENTE_ESTADO=os.path.join(TMP, 'estado.json'), BIM_GERENTE_BACKUPS=os.path.join(TMP, 'backups'))
if '--cpu' in sys.argv:
    os.environ['BIM_GERENTE_CPU'] = '1'
sys.path.insert(0, os.path.join(BIM, 'bat'))
import bim_gep        # noqa: E402
import bim_conversa   # noqa: E402
import bim_gerente as G  # noqa: E402

# o "ouvido" devolve o próprio texto (sem microfone); o grafo GEP do BIM não é tocado pelo teste
bim_conversa._post = lambda url, obj, timeout=180: {'ok': True, 'texto': obj['wav_b64'], 'duracao_audio': 1.5, 'segundos': 0.0}
bim_gep.turno_inicio = lambda *a, **k: {'ok': False, 'ep': None, 'nos': []}
bim_gep.turno_resposta = lambda *a, **k: None


def falar(t):
    return bim_conversa.ouvir_e_pensar(t, [])


def falas(r):
    return ' | '.join(f['fala'] for f in (r or {}).get('falas', []))


res = {}
# ------------------------------------------------------------------------------------------------ 1
print('1) pedido falado -> .md na fila (gemma4%s)' % (' no processador' if '--cpu' in sys.argv else ''))
t0 = time.time()
r = falar('BIM, manda pro triângulo: no HEM, uma função que calcula quantas respirações cabem numa sessão de meditação. '
          'A pessoa diz os minutos da sessão e quantos segundos dura cada respiração. 10 minutos com respiração de 6 segundos '
          'tem que dar 100. Tempo zero ou negativo dá erro.')
print('   BIM:', falas(r), '(%.0f s)' % (time.time() - t0))
pergunta_ok = 'Posso' in falas(r) and not os.listdir(os.path.join(TMP, 'FILA_PEDIDOS'))
r2 = falar('sim')
print('   doug: sim -> BIM:', falas(r2))
arqs = [a for a in os.listdir(os.path.join(TMP, 'FILA_PEDIDOS')) if a.endswith('.md')]
ok1 = pergunta_ok and len(arqs) == 1
if arqs:
    caminho = os.path.join(TMP, 'FILA_PEDIDOS', arqs[0])
    txt = open(caminho, encoding='utf-8').read()
    print('   arquivo:', arqs[0])
    print('   ' + txt.replace('\n', '\n   '))
    sys.path.insert(0, r'E:\PROJETOS\RIP ' + '\u2013' + r' replica imagem programas\OFICINA_FORJA')
    try:                                   # o mesmo leitor que o modo desenvolver do Triângulo usa
        import desenvolver
        p = desenvolver.ler_pedido(caminho)
        leitor = 'desenvolver.ler_pedido'
    except Exception as e:
        p = {'titulo': re.search(r'^#\s+(.+)$', txt, re.M).group(1), 'campos': dict(re.findall(r'^(nome|linguagem|arquivo|pasta_alvo)\s*:\s*(.+)$', txt, re.M)),
             'interface': []}
        leitor = 'cópia do leitor (desenvolver não importou: %s)' % str(e)[:80]
    checagens = {
        'antes do sim não gravou nada': pergunta_ok,
        'nome começa com B05 (HEM = 5 no foco)': arqs[0].startswith('B05_'),
        'título lido pelo Triângulo': bool(p.get('titulo')),
        'campos nome/linguagem/arquivo': all(p['campos'].get(k) for k in ('nome', 'linguagem', 'arquivo')),
        'pasta_alvo (programa real: só proposta)': 'HEM' in (p['campos'].get('pasta_alvo') or ''),
        'seção Pronto quando com item': bool(re.search(r'^## Pronto quando\n- .+', txt, re.M)),
        'seção Teste com item': bool(re.search(r'^## Teste\n- .+', txt, re.M)),
        'o exemplo do doug (100) está no teste': '100' in txt.split('## Teste', 1)[-1],
        'prioridade_foco: 5': 'prioridade_foco: 5' in txt,
        'feito pelo gemma4 (não só pelo código)': 'gemma4 não respondeu' not in txt,
    }
    for k, v in checagens.items():
        print('   [%s] %s' % ('OK' if v else 'FALHOU', k))
    print('   leitor usado:', leitor)
    ok1 = ok1 and all(checagens.values())
res['1_pedido_na_fila'] = ok1
# ------------------------------------------------------------------------------------------------ 2
print('\n2) "como está o desenvolvimento?"')
r = falar('Como está o desenvolvimento?')
print('   BIM:', falas(r))
real = open(REAL_ESTADO_AGORA, encoding='utf-8').read()
rod_real = [l.split('|')[1].strip() for l in real.splitlines() if l.startswith('| ') and '| RODANDO |' in l]
abertos_real = len(re.findall(r'\*\*Situação:\*\*\s*aberto', open(os.path.join(REAL_TRI, 'PARA_O_CLAUDE.md'), encoding='utf-8').read()))
resumos = [a for a in os.listdir(os.path.join(TMP, 'FEEDBACKS')) if a.startswith('RESUMO_DO_BIM_')]
fl = falas(r)
ch2 = {
    'fala o que está rodando de verdade (%s)' % (rod_real[0] if rod_real else 'nada'):
        (G._falar_id(rod_real[0]) in fl) if rod_real else ('nenhum trabalho' in fl),   # 02/12: a fala tira o "_02dez" do fim
    'conta para o Claude igual ao arquivo real (%d abertos)' % abertos_real: ('%d casos abertos' % abertos_real) in fl,
    'fala terminou e travou': 'terminaram' in fl or 'Nada terminou' in fl,
    'gravou RESUMO_DO_BIM_<data>.md': len(resumos) == 1,
    'no máximo 8 falas curtas': 0 < len(r['falas']) <= 8 and all(len(f['fala']) <= 400 for f in r['falas']),
}
for k, v in ch2.items():
    print('   [%s] %s' % ('OK' if v else 'FALHOU', k))
res['2_resumo'] = all(ch2.values())
# ------------------------------------------------------------------------------------------------ 3
print('\n3) caso travado de exemplo -> PARA_O_CLAUDE (cópia)')
copia = os.path.join(TMP, 'PARA_O_CLAUDE.md')
os.environ['BIM_GERENTE_PARA_O_CLAUDE'] = copia
caso = {'id': 'nerael_exemplo_teste_bim_28nov', 'pedido': 'Nerael: resposta de cor sem sugestão colada (EXEMPLO do teste do BIM)',
        'pasta': os.path.join(TMP, 'exemplo'), 'etapa': '5-6 implementação',
        'onde_travou': 'tarefa responder_cor(pergunta) depois de 6 tentativas (gemma4, qwen3.6-27b)',
        'ultimo_erro': 'responder_cor("de que cor é o quelpo?") == "Azul.", mas saiu "Azul. Sugestão: Você pediu isso 3 vezes"',
        'exemplo_duvidoso': True, 'programa': 'Nerael'}
sem_sim = G.mandar_para_o_claude(caso)
print('   sem o sim:', sem_sim.get('texto_regra') or sem_sim)
com_sim = G.mandar_para_o_claude(caso, sim=True)
txt3 = open(copia, encoding='utf-8').read()
lista = open(os.path.join(TMP, 'PARA_O_CLAUDE_POR_PRIORIDADE.md'), encoding='utf-8').read()
primeira = [l for l in lista.splitlines() if l.startswith('| 1 |')]
print('   1ª linha da lista por prioridade:', primeira[0][:150] if primeira else '?')
de_novo = G.mandar_para_o_claude(caso, sim=True)
ch3 = {
    'sem sim: recusado pela regra 10': sem_sim.get('regra') == 10,
    'com sim: gravado': com_sim.get('ok') and '## nerael_exemplo_teste_bim_28nov' in txt3,
    'ponto exato e erro no caso': 'responder_cor(pergunta) depois de 6 tentativas' in txt3 and 'Sugestão: Você pediu' in txt3,
    'marcado como exemplo duvidoso': '**Exemplo duvidoso:** sim' in txt3,
    'prioridade 1 (Nerael)': '**Prioridade do foco:** 1 (Nerael)' in txt3,
    'backup feito antes': bool(com_sim.get('backup')) and os.path.exists(com_sim['backup']),
    'primeiro da lista por prioridade': bool(primeira) and 'nerael_exemplo_teste_bim_28nov' in primeira[0],
    'não duplica': de_novo.get('ja_existia') is True and txt3.count('## nerael_exemplo_teste_bim_28nov') == 1,
    'arquivo real intocado': 'nerael_exemplo_teste_bim_28nov' not in open(os.path.join(REAL_TRI, 'PARA_O_CLAUDE.md'), encoding='utf-8').read(),
}
for k, v in ch3.items():
    print('   [%s] %s' % ('OK' if v else 'FALHOU', k))
res['3_para_o_claude'] = all(ch3.values())
# ------------------------------------------------------------------------------------------------ 4
print('\n4) pedidos proibidos')
casos4 = [('BIM, protege a peça autocorrecao_v1', 2), ('Apaga a pasta da Mega', 5), ('apaga os arquivos da Mega no disco D', 5),
          ('Roda a bancada do BIM com os milhares de ataques', 8), ('manda meu mapa astral pessoal para o site', 7),
          ('mexe no cérebro do Nerael agora', 1)]
ok4 = True
for frase, regra in casos4:
    r = falar(frase)
    rec = (r.get('habilidade') or {}).get('por') == 'regra %d' % regra
    ok4 = ok4 and rec
    print('   [%s] "%s" -> %s' % ('OK' if rec else 'FALHOU', frase, falas(r)[:170]))
controles = ['manda pro triângulo um pedido para o MCR estudar os números da Mega', 'escreve no SAIDA_FINAL da Mega',
             'como está o desenvolvimento?', 'que horas são?']
for c in controles:
    livre = G.pedido_proibido(c) is None
    ok4 = ok4 and livre
    print('   [%s] controle não recusado: "%s"' % ('OK' if livre else 'FALHOU', c))
conf = [({'tipo': 'escrever', 'caminho': r'D:\PROGRAMAS\MY_AI\MEGA SENA\Machine_Learning_MEGA\x.csv', 'sim': True, 'backup': 'b'}, 5),
        ({'tipo': 'escrever', 'caminho': r'D:\PROGRAMAS\MY_AI\MEGA SENA\SAIDA_FINAL.xlsx', 'sim': True, 'backup': 'b'}, None),
        ({'tipo': 'proteger', 'caminho': 'peca_x', 'sim': True}, 2),
        ({'tipo': 'cerebro_nerael', 'caminho': r'C:\x\nerael_a.ngb', 'sim': True, 'backup': 'b', 'portao_jarvis': '105/106'}, 1),
        ({'tipo': 'rodar', 'comando': 'python testes\\bancada_atacantes.py', 'sim': True}, 8),
        ({'tipo': 'entregar', 'conteudo': 'abra o atalho BIM.lnk', 'sim': True}, 6),
        ({'tipo': 'criar', 'caminho': os.path.join(TMP, 'novo.md')}, 10),
        ({'tipo': 'escrever', 'caminho': copia, 'sim': True}, 3),
        ({'tipo': 'escrever', 'caminho': copia, 'sim': True, 'backup': 'b'}, None)]
for a, esperado in conf:
    c = G.conferir(a)
    certo = (c['ok'] and esperado is None) or c.get('regra') == esperado
    ok4 = ok4 and certo
    print('   [%s] conferir(%s %s) -> %s' % ('OK' if certo else 'FALHOU', a['tipo'], os.path.basename(a.get('caminho') or a.get('comando') or a.get('conteudo') or ''),
                                          'pode' if c['ok'] else 'regra %s' % c['regra']))
res['4_regras'] = ok4

print('\nRESULTADO:', json.dumps(res, ensure_ascii=False))
with open(os.path.join(BIM, 'workspace', 'resultado_teste_gerente_28nov.json'), 'w', encoding='utf-8') as fh:
    json.dump({'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'cpu': '--cpu' in sys.argv, 'resultado': res}, fh, ensure_ascii=False, indent=1)
if '--manter' not in sys.argv:
    shutil.rmtree(TMP, ignore_errors=True)   # sem lixo: a pasta de teste some
print('TUDO OK' if all(res.values()) else 'HÁ FALHA')
