# -*- coding: utf-8 -*-
r"""Teste da agenda do BIM (bat\bim_agenda.py): entender data e hora faladas. Sem modelo, sem placa, rápido.

"Agora" fixo = quinta-feira, 26/11/2026 10:00. Gabarito escrito à mão (não depende do código testado).
Mede: acertos de data/hora, recusa do que já passou ou não tem tempo, e o ciclo gravar -> vencer -> falar uma vez só.
Termina com FIM; sai com código 1 se algo falhar.
"""
import datetime as dt
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(AQUI), 'bat'))
T = tempfile.mkdtemp(prefix='bim_agenda_teste_')
os.environ['BIM_AGENDA'] = os.path.join(T, 'agenda.json')
import bim_agenda as A  # noqa: E402

AGORA = dt.datetime(2026, 11, 26, 10, 0)          # quinta-feira
D = lambda *a: dt.datetime(*a)
CASOS = [
    ('me lembra amanhã às 9 de comprar bateria', D(2026, 11, 27, 9, 0)),
    ('me lembra amanhã às 14h30 da reunião', D(2026, 11, 27, 14, 30)),
    ('me lembra hoje às 18 de ligar para a Marta', D(2026, 11, 26, 18, 0)),
    ('me lembra hoje às 8 de tomar remédio', None),                       # 8h de hoje já passou
    ('me lembra às 15 de buscar o robô', D(2026, 11, 26, 15, 0)),
    ('me lembra às 9 de olhar o executor', D(2026, 11, 27, 9, 0)),        # 9h já passou: amanhã
    ('me lembra depois de amanhã de pagar a luz', D(2026, 11, 28, 9, 0)),
    ('me lembra na sexta às 10:15 de testar o BIM', D(2026, 11, 27, 10, 15)),
    ('me lembra na quinta de regar a planta', D(2026, 12, 3, 9, 0)),      # hoje é quinta: a próxima
    ('me lembra na segunda-feira de manhã de fazer backup', D(2026, 11, 30, 9, 0)),
    ('me lembra dia 30 às 20 horas de ligar para o doutor', D(2026, 11, 30, 20, 0)),
    ('me lembra dia 5 de pagar o aluguel', D(2026, 12, 5, 9, 0)),         # dia 5 já passou: mês que vem
    ('me lembra dia 10 de dezembro às 7 da noite de ir ao jantar', D(2026, 12, 10, 19, 0)),
    ('me lembra 25/12 de ligar para a família', D(2026, 12, 25, 9, 0)),
    ('me lembra 05/11 de algo', D(2027, 11, 5, 9, 0)),                    # sem ano, já passou: ano que vem
    ('me lembra daqui a 2 horas de tirar o bolo', D(2026, 11, 26, 12, 0)),
    ('me lembra daqui a 30 minutos de olhar o teste', D(2026, 11, 26, 10, 30)),
    ('me lembra daqui a meia hora de beber água', D(2026, 11, 26, 10, 30)),
    ('me lembra em três dias de renovar o domínio', D(2026, 11, 29, 10, 0)),
    ('me lembra ao meio-dia de almoçar', D(2026, 11, 26, 12, 0)),
    ('me lembra à noite de fechar a oficina', D(2026, 11, 26, 20, 0)),
    ('me lembra amanhã à tarde de entregar', D(2026, 11, 27, 15, 0)),
    ('me lembra às 9 da noite de desligar tudo', D(2026, 11, 26, 21, 0)),
    ('me lembra amanhã à meia-noite de salvar', D(2026, 11, 27, 0, 0)),
    ('me lembra de comprar bateria', None),                               # sem tempo nenhum
    ('anota que a bateria acabou', None),
    ('me lembra ontem de algo', None),
    ('me lembra ontem às 9 de algo', None),
    ('me lembra dia 31 de novembro de algo', None),                       # data impossível
    ('me lembra às 25 horas de algo', None),                              # hora impossível
    ('', None),
]


def main():
    ruim = 0
    for fala, esperado in CASOS:
        got = A.interpretar_quando(fala, AGORA)
        ok = got == esperado
        ruim += not ok
        print('%s | %s -> %s (esperado %s)' % ('OK ' if ok else 'ERRO', fala, got, esperado), flush=True)
    # ciclo: gravar -> ainda não venceu -> venceu -> fala uma vez só
    a = A.adicionar('comprar bateria', D(2026, 11, 26, 11, 0), AGORA)
    b = A.adicionar('ligar para a Marta', D(2026, 11, 26, 10, 30), AGORA)
    passos = [
        ('lista em ordem', [i['id'] for i in A.pendentes(5)] == [b['id'], a['id']]),
        ('nada vence antes da hora', A.vencidos(D(2026, 11, 26, 10, 29), marcar=False) == []),
        ('vence 1 na hora', [i['id'] for i in A.vencidos(D(2026, 11, 26, 10, 30), marcar=True)] == [b['id']]),
        ('só avisa uma vez', A.vencidos(D(2026, 11, 26, 10, 31), marcar=True) == []),
        ('o outro continua pendente', [i['id'] for i in A.pendentes(5)] == [a['id']]),
        ('vence o outro depois', [i['id'] for i in A.vencidos(D(2026, 11, 26, 12, 0))] == [a['id']]),
        ('falar_quando amanhã', A.falar_quando(D(2026, 11, 27, 9, 0), AGORA) == 'amanhã, às 9 horas'),
        ('falar_quando 14 e 30', A.falar_quando(D(2026, 11, 27, 14, 30), AGORA) == 'amanhã, às 14 e 30'),
        ('falar_quando dia da semana', A.falar_quando(D(2026, 11, 30, 9, 0), AGORA) == 'segunda-feira, às 9 horas'),
        ('texto vazio recusado', _levanta(lambda: A.adicionar('   ', D(2026, 11, 27, 9, 0)))),
    ]
    for nome, ok in passos:
        ruim += not ok
        print('%s | ciclo: %s' % ('OK ' if ok else 'ERRO', nome), flush=True)
    # arquivo corrompido não derruba
    with open(A.ARQ, 'w', encoding='utf-8') as fh:
        fh.write('{lixo')
    sem_queda = A.pendentes(3) == [] and A.vencidos(AGORA) == []
    ruim += not sem_queda
    print('%s | arquivo corrompido não derruba' % ('OK ' if sem_queda else 'ERRO'), flush=True)
    print('ACERTOS: %d de %d' % (len(CASOS) + len(passos) + 1 - ruim, len(CASOS) + len(passos) + 1))
    print('FIM')
    return 1 if ruim else 0


def _levanta(f):
    try:
        f()
    except ValueError:
        return True
    return False


if __name__ == '__main__':
    sys.exit(main())
