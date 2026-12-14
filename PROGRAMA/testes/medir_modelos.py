# -*- coding: utf-8 -*-
r"""Mede a velocidade REAL de cada modelo do BIM sozinho na placa (Claude, 25/11/2026).

Motivo: no teste de 22/11 a conversa com o qwen3.6-27b sem censura levou 85 a 150 s por turno (3,7 tokens/s) com a voz e o
criador de imagens carregados junto. Aqui cada modelo roda SOZINHO (os outros são descarregados antes), com o mesmo pedido de
conversa curta, 3 vezes: 1ª (carrega) e 2ª/3ª (já carregado). Mede tokens por segundo, segundos até o 1º token e quanto do
modelo ficou na placa (size_vram / size). Termina cada modelo com keep_alive 0 (libera a placa).
Saída: BIM_TESTE_SAIDA\RELATORIO.md e medidas.json. Termina com FIM.
"""
import json
import os
import time
import urllib.request

OLLAMA = os.environ.get('BIM_OLLAMA', 'http://127.0.0.1:11434')
SAIDA = os.environ.get('BIM_TESTE_SAIDA') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'saida_medicao')
os.makedirs(SAIDA, exist_ok=True)
MODELOS = ['gemma4:latest', 'nidumai/nidum-limitless-gemma-2b:latest', 'mridiot918/qwen3.6-27b-uncensored:latest']
SISTEMA = 'Você é o BIM, assistente por voz do Douglas. Responda em português, em até 3 frases curtas, no estilo socrático.'
PEDIDO = 'Bom dia. Eu queria organizar a oficina de robôs, mas não sei por onde começar.'


def _post(rota, corpo, timeout=900):
    q = urllib.request.Request(OLLAMA + rota, data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(q, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _get(rota):
    with urllib.request.urlopen(OLLAMA + rota, timeout=20) as r:
        return json.loads(r.read().decode('utf-8'))


def descarregar_todos():
    try:
        for m in _get('/api/ps').get('models', []):
            _post('/api/generate', {'model': m['name'], 'keep_alive': 0}, timeout=120)
    except Exception as e:
        print('aviso ao descarregar:', e, flush=True)
    time.sleep(3)


def pensa(modelo):
    try:
        capac = _post('/api/show', {'model': modelo}, 30).get('capabilities') or []
    except Exception:
        capac = []
    return {'think': False} if 'thinking' in capac else {}


def main():
    nomes = [m['name'] for m in _get('/api/tags').get('models', [])]
    res = []
    for modelo in MODELOS:
        if modelo not in nomes:
            print('não instalado:', modelo, flush=True)
            res.append({'modelo': modelo, 'erro': 'não instalado'})
            continue
        descarregar_todos()
        rodadas = []
        extra = pensa(modelo)
        for i in range(3):
            t0 = time.time()
            try:
                d = _post('/api/chat', {'model': modelo, 'stream': False, 'keep_alive': '5m', **extra,
                                        'options': {'num_ctx': 2048, 'temperature': 0.5, 'num_predict': 120},
                                        'messages': [{'role': 'system', 'content': SISTEMA}, {'role': 'user', 'content': PEDIDO}]})
            except Exception as e:
                rodadas.append({'erro': str(e)[:150]})
                break
            seg = time.time() - t0
            n = d.get('eval_count') or 0
            ev = (d.get('eval_duration') or 1) / 1e9
            pe = (d.get('prompt_eval_duration') or 0) / 1e9
            rodadas.append({'segundos_total': round(seg, 1), 'carregar_s': round((d.get('load_duration') or 0) / 1e9, 1), 'tokens': n,
                            'tokens_por_s': round(n / ev, 1) if ev else 0, 'ler_pedido_s': round(pe, 1),
                            'fala': ((d.get('message') or {}).get('content') or '')[:200]})
            print(modelo, rodadas[-1], flush=True)
        na_placa = None
        try:
            for m in _get('/api/ps').get('models', []):
                if m['name'] == modelo and m.get('size'):
                    na_placa = round(100.0 * m.get('size_vram', 0) / m['size'])
        except Exception:
            pass
        res.append({'modelo': modelo, 'rodadas': rodadas, 'percentual_na_placa': na_placa})
    descarregar_todos()
    with open(os.path.join(SAIDA, 'medidas.json'), 'w', encoding='utf-8') as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    L = ['# Velocidade real de cada modelo do BIM, sozinho na placa', '',
         'Gerado por `testes\\medir_modelos.py` em %s. Cada modelo roda sozinho (os outros são descarregados), pedido de conversa curta, até 120 tokens, 3 rodadas.' % time.strftime('%d/%m/%Y %H:%M'), '',
         '| Modelo | % do modelo na placa | 1ª rodada (carrega) s | Tokens/s (2ª) | Segundos para 1 resposta curta (2ª) |', '| --- | --- | --- | --- | --- |']
    for r in res:
        rs = r.get('rodadas') or []
        if not rs or 'erro' in rs[0]:
            L.append('| %s | - | - | - | %s |' % (r['modelo'], (rs[0].get('erro') if rs else r.get('erro'))))
            continue
        seg = rs[1] if len(rs) > 1 and 'erro' not in rs[1] else rs[0]
        L.append('| %s | %s%% | %s | %s | %s |' % (r['modelo'], r.get('percentual_na_placa'), rs[0].get('segundos_total'), seg.get('tokens_por_s'), seg.get('segundos_total')))
    L += ['', 'Leitura: voz natural pede resposta em poucos segundos. Acima de ~15 s por turno a conversa deixa de parecer conversa.']
    with open(os.path.join(SAIDA, 'RELATORIO.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    print('FIM')


if __name__ == '__main__':
    main()
