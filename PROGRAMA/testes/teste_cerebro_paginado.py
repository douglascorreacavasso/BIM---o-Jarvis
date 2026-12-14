# -*- coding: utf-8 -*-
"""Medição do cérebro antigo do BIM com a leitura com paginação (Claude, 16/11/2026, pedido do doug).

É PESADO: roda pelo executor sem Claude, com a trava FORJA\\TRAVA_PROCESSO_PESADO.json (ficha FILA\\bim_v31_cerebro_paginado.json).
Usa uma CÓPIA temporária do cérebro em E:\\BIM_TESTE_PAGINADO_TEMP (o cerebro_v12.json do BIM não é tocado) e apaga a cópia no fim.

Mede:
A) com teto de RAM (paginacao.limitar, a mesma regra da ponte do BIM): tempo para carregar, RAM residente e privada,
   tempo de 3 mensagens e RAM depois de 30 s de pulso autônomo;
B) sem teto (o jeito antigo, até 8 GB), só se houver 12 GB livres; senão anota que não mediu.
Saída: C:\\Users\\Douglas\\Downloads\\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\\15NOV_bim\\TESTE_CEREBRO_PAGINADO.md
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

import psutil

BIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMP = r'E:\BIM_TESTE_PAGINADO_TEMP'
SAIDA = r'C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\15NOV_bim\TESTE_CEREBRO_PAGINADO.md'
URL = 'http://127.0.0.1:8479'
sys.path.insert(0, r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\FABRICA_REGRAS_V1\DESTILACAO_PAGINADA_V1')
import paginacao  # noqa: E402  (a leitura com paginação do projeto)

GB = 2 ** 30


def no_ar():
    try:
        urllib.request.urlopen(URL + '/status', timeout=6)
        return True
    except Exception:
        return False


def enviar(texto):
    q = urllib.request.Request(URL + '/enviar', json.dumps({'texto': texto}).encode(), {'Content-Type': 'application/json'})
    t0 = time.time()
    urllib.request.urlopen(q, timeout=600).read()
    return time.time() - t0


def memoria(p):
    try:
        m = p.memory_full_info()
        return p.memory_info().rss / GB, getattr(m, 'private', getattr(m, 'uss', 0)) / GB
    except Exception:
        return 0.0, 0.0


def rodada(com_teto):
    r = {'com_teto': com_teto}
    proc = subprocess.Popen(['node', '--max-old-space-size=8192', os.path.join(TEMP, 'motor_v12.js')], cwd=TEMP,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    p = psutil.Process(proc.pid)
    if com_teto:
        livre = psutil.virtual_memory().available / GB
        r['teto_gb'] = round(max(1.0, min(2.0, livre - 3.0)), 2)
        r['teto_aplicado'] = paginacao.limitar(proc.pid, r['teto_gb'])
    t0, pico_rss, pico_priv = time.time(), 0.0, 0.0
    try:
        while time.time() - t0 < 900:
            rss, priv = memoria(p)
            pico_rss, pico_priv = max(pico_rss, rss), max(pico_priv, priv)
            if proc.poll() is not None:
                r['erro'] = 'o motor fechou sozinho (código %s)' % proc.returncode
                return r
            if no_ar():
                break
            time.sleep(0.5)
        else:
            r['erro'] = 'não carregou em 15 min'
            return r
        r['carregar_s'] = round(time.time() - t0, 1)
        r['mensagens_s'] = [round(enviar(t), 1) for t in ('oi', 'o que é um cachorro', 'na verdade cachorro é um animal')]
        time.sleep(30)
        rss, priv = memoria(p)
        r.update({'pico_residente_gb': round(max(pico_rss, rss), 2), 'pico_privada_gb': round(max(pico_priv, priv), 2),
                  'residente_depois_gb': round(rss, 2), 'privada_depois_gb': round(priv, 2)})
        return r
    finally:
        proc.kill()      # mata só o motor que este teste abriu (cópia temporária; nada é salvo no BIM)
        proc.wait(30)


def main():
    linhas = ['# Cérebro antigo do BIM com leitura com paginação', '', 'Medido em ' + time.strftime('%d/%m/%Y %H:%M') +
              ' pelo executor sem Claude, numa cópia temporária (o cérebro do BIM não foi tocado).', '']
    if no_ar():
        linhas.append('Não medi: a porta 8479 já está em uso (o BIM está aberto). Rodo de novo depois.')
    else:
        os.makedirs(TEMP, exist_ok=True)
        try:
            for nome in ('motor_v12.js', 'cerebro_v12.json'):
                shutil.copy2(os.path.join(BIM, 'cerebro', nome), os.path.join(TEMP, nome))
            res = [rodada(True)]
            livre = psutil.virtual_memory().available / GB
            if livre >= 12:
                res.append(rodada(False))
            else:
                linhas.append(f'- Sem teto: não medi, só {livre:.1f} GB livres (precisa de 12 GB para não apertar o PC).')
            for r in res:
                nome = 'Com teto de %s GB (aplicado: %s)' % (r.get('teto_gb'), r.get('teto_aplicado')) if r['com_teto'] else 'Sem teto (jeito antigo)'
                if r.get('erro'):
                    linhas.append(f'- {nome}: {r["erro"]}')
                else:
                    linhas.append(f'- {nome}: carregou em {r["carregar_s"]} s; pico de RAM residente {r["pico_residente_gb"]} GB '
                                  f'(privada {r["pico_privada_gb"]} GB); depois de 30 s de pulso, residente {r["residente_depois_gb"]} GB; '
                                  f'3 mensagens em {r["mensagens_s"]} s.')
        finally:
            shutil.rmtree(TEMP, ignore_errors=True)   # apaga só a cópia temporária deste teste
            linhas.append('- Cópia temporária apagada: ' + ('sim' if not os.path.exists(TEMP) else 'NÃO, apagar ' + TEMP))
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, 'w', encoding='utf-8') as f:
        f.write('\n'.join(linhas) + '\n')
    print('\n'.join(linhas))
    print('FIM')


if __name__ == '__main__':
    main()
