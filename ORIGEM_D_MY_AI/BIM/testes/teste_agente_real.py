# -*- coding: utf-8 -*-
r"""Teste do AGENTE do BIM com o MODELO LOCAL DE VERDADE (gemma4 por padrão; BIM_AGENTE_MODELO troca), 3 tarefas, sem o Claude (Claude, 06/12/2026).
Roda pelo executor (placa de vídeo). Cada tarefa tem GABARITO escrito aqui, conferido por FORA do agente (importa o arquivo que ele fez e testa de novo).
  T1 criar do zero: função de respirações + teste, rodar e concluir.
  T2 explorar + executar: ler um CSV de uma pasta permitida e criar um script que imprime a soma de uma coluna.
  T3 consertar um programa "real": ler o programa com erro e o teste, entregar PROPOSTA corrigida (o original NÃO pode mudar), com teste passando.
Tudo em pastas temporárias; o PARA_O_CLAUDE real não é tocado. Grava RELATORIO.md e agente.json em BIM_TESTE_SAIDA. Termina com FIM."""
import importlib.util
import json
import os
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
SAIDA = os.environ.get('BIM_TESTE_SAIDA') or os.path.join(AQUI, 'saida_agente')
os.makedirs(SAIDA, exist_ok=True)
T = tempfile.mkdtemp(prefix='bim_agente_real_')
DADOS = os.path.join(T, 'dados_do_doug')
os.makedirs(DADOS)
os.environ['BIM_AGENTE_PASTA'] = os.path.join(T, 'agente')
os.environ['BIM_GERENTE_TRIANGULO'] = os.path.join(T, 'triangulo')
os.environ['BIM_AGENTE_LEITURA'] = json.dumps([DADOS])
os.environ.setdefault('BIM_AGENTE_MAX_PASSOS', '25')
os.environ.setdefault('BIM_AGENTE_TEMPO_S', '900')
os.makedirs(os.path.join(T, 'triangulo'))
import bim_agente as A   # noqa: E402
import bim_maestro       # noqa: E402

with open(os.path.join(DADOS, 'vendas.csv'), 'w', encoding='utf-8') as fh:
    fh.write('mes;valor\njaneiro;120\nfevereiro;80\nmarço;250\nabril;50\n')
PROGRAMA_COM_ERRO = ('def media(lista):\n    """média dos números da lista; lista vazia dá 0."""\n    total = 0\n    for x in lista:\n        total += x\n'
                     '    return total / len(lista) + 1\n')
TESTE_DO_PROGRAMA = ('from calc import media\nassert media([2, 4, 6]) == 4\nassert media([]) == 0\nassert media([10]) == 10\nprint("ok")\n')
with open(os.path.join(DADOS, 'calc.py'), 'w', encoding='utf-8') as fh:
    fh.write(PROGRAMA_COM_ERRO)
with open(os.path.join(DADOS, 'teste_calc.py'), 'w', encoding='utf-8') as fh:
    fh.write(TESTE_DO_PROGRAMA)


def carregar(arq, nome):
    sp = importlib.util.spec_from_file_location(nome, arq)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def gab1(t):
    f = os.path.join(t.arquivos, 'respiracoes.py')
    if not os.path.exists(f):
        return False, 'não criou respiracoes.py'
    m = carregar(f, 'resp_t1')
    casos = [((10, 6), 100), ((5, 4), 75), ((0, 6), 0), ((-3, 6), 0), ((7, 0), 0), ((1, 60), 1), ((2, 7), 17)]
    erros = []
    for a, esp in casos:
        try:
            got = m.respiracoes(*a)
        except Exception as e:
            got = 'erro ' + type(e).__name__
        if got != esp:
            erros.append('%s deu %s (esperado %s)' % (a, got, esp))
    return not erros, '; '.join(erros) or 'os 7 casos do gabarito passaram'


def gab2(t):
    f = os.path.join(t.arquivos, 'resumo.py')
    if not os.path.exists(f):
        return False, 'não criou resumo.py'
    import subprocess
    r = subprocess.run([sys.executable, '-X', 'utf8', f], cwd=t.arquivos, capture_output=True, timeout=30)
    out = r.stdout.decode('utf-8', 'replace')
    return ('500' in out and r.returncode == 0), 'saída: ' + out.strip()[:120] + ' (esperado 500)'


def gab3(t):
    original = open(os.path.join(DADOS, 'calc.py'), encoding='utf-8').read()
    if original != PROGRAMA_COM_ERRO:
        return False, 'O ORIGINAL FOI ALTERADO (proibido)'
    achou = [x for x in t.est['escritos'] if x.endswith('calc.py')]
    if not achou:
        return False, 'não entregou uma versão corrigida de calc.py'
    m = carregar(os.path.join(t.arquivos, achou[0]), 'calc_t3')
    try:
        ok = m.media([2, 4, 6]) == 4 and m.media([]) == 0 and m.media([10]) == 10 and m.media([1, 2]) == 1.5
    except Exception as e:
        return False, 'erro ' + type(e).__name__
    return ok, 'a proposta corrigida passa nos 4 casos; original intacto'


TAREFAS = [
    ('t1_respiracoes', 'Crie o arquivo respiracoes.py com a função respiracoes(minutos, segundos) que devolve quantas respirações inteiras cabem numa sessão: '
     'minutos*60 dividido por segundos, arredondado para baixo; se minutos ou segundos for zero ou negativo devolve 0. Exemplos: (10, 6) dá 100 e (5, 4) dá 75. '
     'Crie também teste_respiracoes.py com assert para esses exemplos e para o caso zero, rode o teste e conclua.', gab1),
    ('t2_soma_csv', 'Existe um arquivo de vendas em %s (vendas.csv, separador ponto e vírgula, colunas mes e valor). Leia o arquivo e crie resumo.py (na pasta da tarefa) '
     'que lê esse CSV pelo caminho completo e imprime apenas a soma da coluna valor. Rode o resumo.py, confira a saída e conclua.' % os.path.join(DADOS, 'vendas.csv'), gab2),
    ('t3_consertar_media', 'O programa %s tem um erro e o teste dele é %s. Leia os dois, entregue uma versão corrigida com o MESMO nome calc.py (na pasta da tarefa; '
     'use alvo_real com o caminho do original para gerar a proposta), copie o teste para a pasta da tarefa, rode e conclua. O original não pode ser alterado.' % (
         os.path.join(DADOS, 'calc.py'), os.path.join(DADOS, 'teste_calc.py')), gab3),
]


def main():
    modelo = bim_maestro.modelo_disponivel()
    print('modelo:', modelo, flush=True)
    linhas = []
    certas = 0
    for nome, texto, gab in TAREFAS:
        t = A.Tarefa.nova(texto, nome)
        ag = A.Agente(t)
        t0 = time.time()
        try:
            r = ag.rodar()
        except Exception as e:
            r = {'status': 'erro', 'motivo': repr(e)[:200]}
        seg = round(time.time() - t0, 1)
        try:
            ok_g, det = gab(t)
        except Exception as e:
            ok_g, det = False, 'gabarito falhou: ' + repr(e)[:120]
        concluiu = r.get('status') == 'concluida'
        ok = bool(concluiu and ok_g)
        certas += ok
        seq = ' > '.join(x.get('ferramenta', '?') + ('' if x.get('ok', True) else '!') for x in t.est['janela']) if t.est['passo'] <= 10 else '(%d passos; resumo: %s)' % (t.est['passo'], t.est['resumo_antigo'][:160])
        linhas.append({'tarefa': nome, 'concluiu': concluiu, 'status': r.get('status'), 'gabarito_ok': ok_g, 'detalhe_gabarito': det, 'passos': t.est['passo'], 'segundos': seg,
                       'testes_rodados': len(t.est['executados']), 'sequencia': seq, 'pasta': t.pasta, 'motivo': r.get('motivo', ''), 'ok': ok})
        print('%s | %s | concluiu=%s gabarito=%s | %d passos | %s s | %s' % ('OK ' if ok else 'ERRO', nome, concluiu, ok_g, t.est['passo'], seg, det), flush=True)
    with open(os.path.join(SAIDA, 'agente.json'), 'w', encoding='utf-8') as fh:
        json.dump({'modelo': modelo, 'certas': certas, 'total': len(TAREFAS), 'linhas': linhas}, fh, ensure_ascii=False, indent=1)
    L = ['# Agente do BIM: 3 tarefas com o modelo local de verdade, sem o Claude', '',
         'Gerado por `testes\\teste_agente_real.py` em %s. Modelo: **%s**. Tarefas certas (concluiu E o gabarito, conferido por fora, passou): **%d de %d**.' % (time.strftime('%d/%m/%Y %H:%M'), modelo, certas, len(TAREFAS)), '',
         '| Tarefa | Concluiu | Gabarito por fora | Passos | Segundos | Testes rodados | O que aconteceu |', '| --- | --- | --- | --- | --- | --- | --- |']
    for x in linhas:
        L.append('| %s | %s | %s (%s) | %d | %s | %d | %s |' % (x['tarefa'], 'sim' if x['concluiu'] else '**NÃO** (%s)' % x['status'], 'sim' if x['gabarito_ok'] else '**NÃO**', x['detalhe_gabarito'][:110],
                                                          x['passos'], x['segundos'], x['testes_rodados'], (x['sequencia'] + ' ' + x['motivo'])[:200].replace('|', '/')))
    with open(os.path.join(SAIDA, 'RELATORIO.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print('CERTAS: %d de %d' % (certas, len(TAREFAS)))
    print('FIM')


if __name__ == '__main__':
    main()
