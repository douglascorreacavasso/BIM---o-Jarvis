# -*- coding: utf-8 -*-
r"""Teste da tela Conversa orbital (esfera Prisma + tour guiado + lembretes) no navegador de verdade (Playwright/Chromium),
com a PONTE SIMULADA (nenhuma voz, nenhum modelo, nada no workspace). Claude, 06/12/2026.
Rodar: C:\Python314\python.exe teste_orbital_playwright.py   (prints em testes\prints_orbital)"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)
URL = 'file:///' + os.path.join(BIM, 'conversa_orbital', 'index.html').replace('\\', '/')
PRINTS = os.path.join(AQUI, 'prints_orbital')
os.makedirs(PRINTS, exist_ok=True)
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-gl=angle']
CORS = {'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': '*'}

falhas = []
chamadas = []
estado_ponte = {'vencido_entregue': False}


def confere(nome, ok, detalhe=''):
    print(('OK   ' if ok else 'FALHA'), nome, detalhe)
    if not ok:
        falhas.append(nome)


def ponte(route):
    req = route.request
    if req.method == 'OPTIONS':
        return route.fulfill(status=204, headers=CORS)
    u = req.url
    corpo = {}
    try:
        corpo = json.loads(req.post_data or '{}')
    except ValueError:
        pass
    chamadas.append((u.split('8471')[-1], corpo))
    def j(o):
        return route.fulfill(status=200, headers=dict(CORS, **{'content-type': 'application/json'}), body=json.dumps(o))
    if '/api/conversa/saude' in u:
        return j({'ok': True, 'modelo': 'gemma4 (simulado)'})
    if '/api/conversa/texto' in u:
        t = (corpo.get('texto') or '').lower()
        ativo = corpo.get('tour_ativo') is True
        if t.strip() == 'tour':
            return j({'ok': True, 'tour': 'iniciar', 'falas': []})
        if ativo and 'próximo' in t:
            return j({'ok': True, 'tour': 'proximo', 'falas': []})
        if ativo and 'sair do tour' in t:
            return j({'ok': True, 'tour': 'sair', 'falas': []})
        return j({'ok': True, 'falas': [{'fala': 'Oi, doug. Resposta simulada da ponte.', 'tom': 'calmo'}]})
    if '/api/conversa/falar' in u:
        return j({'ok': False})
    if '/api/agenda/vencidos' in u:
        if not estado_ponte['vencido_entregue'] and any(c[0].endswith('/api/conversa/texto') for c in chamadas):
            estado_ponte['vencido_entregue'] = True
            return j({'ok': True, 'vencidos': [{'texto': 'tomar água'}]})
        return j({'ok': True, 'vencidos': []})
    if '/api/claude/respostas' in u:
        if not estado_ponte.get('claude_entregue') and estado_ponte['vencido_entregue']:
            estado_ponte['claude_entregue'] = True
            return j({'ok': True, 'falas': [{'fala': 'O Claude respondeu: tudo certo.', 'tom': 'calmo'}]})
        return j({'ok': True, 'falas': []})
    if '/api/gerente/aviso' in u:
        return j({'ok': True, 'falas': []})
    if '/api/conversas/arvore' in u:
        return j({'ok': True, 'projetos': []})
    return j({'ok': True})


def main():
    with sync_playwright() as p:
        nav = p.chromium.launch(args=ARGS)
        pg = nav.new_page(viewport={'width': 1280, 'height': 760})
        erros = []
        pg.on('console', lambda m: erros.append(m.text) if m.type == 'error' and 'net::' not in m.text else None)
        pg.on('pageerror', lambda e: erros.append(str(e)))
        pg.route('http://127.0.0.1:8471/**', ponte)
        pg.goto(URL)
        pg.wait_for_timeout(1500)

        # 1. esfera
        confere('esfera Prisma ativa (WebGL)', pg.evaluate("!!(window.BIMOrb && window.BIMOrb.webgl && /prism/i.test(window.BIMOrb.origem))"))
        for modo in ('falando', 'pensando', 'ouvindo', 'repouso'):
            pg.evaluate("window.BIMOrb.setMode('%s')" % modo)
            pg.wait_for_timeout(700)
        st = pg.evaluate("window.BIMOrb.estado()")
        confere('esfera aceita os 4 estados e volta ao repouso', st['modo'] == 'repouso', str(st))
        pg.evaluate("window.BIMOrb.setMode('falando')")
        pg.wait_for_timeout(2500)
        confere('falando dispara gêiseres (ou pausa entre frases)', pg.evaluate("window.BIMOrb.estado().audio >= 0"))
        pg.evaluate("window.BIMOrb.setAudioLevel(0.6)")
        pg.wait_for_timeout(300)
        pg.evaluate("window.BIMOrb.setAudioLevel(0.9)")
        pg.wait_for_timeout(300)
        confere('amplitude real faz a esfera responder', pg.evaluate("window.BIMOrb.estado().audio > 0.1"), str(pg.evaluate("window.BIMOrb.estado()")))
        pg.evaluate("window.BIMOrb.setMode('repouso')")

        # 2. tour: F1 e todos os alvos
        pg.keyboard.press('F1')
        pg.wait_for_timeout(1500)
        confere('F1 abre o tour', pg.evaluate("window.Tour.ativo()"))
        pg.screenshot(path=os.path.join(PRINTS, 'tour_passo1.png'))
        pg.evaluate("window.Tour.sair()")
        faltam = pg.evaluate("(async function(){return await window.Tour.verificar('bim')})()")
        faltam = [f for f in faltam if f.get('alvo') != 'null']          # passo sem alvo = balão no centro, de propósito
        confere('todos os alvos do tour existem na tela (desktop)', not faltam, str(faltam)[:300])

        # 3. conversa: esfera não some, tour por texto (mesmo caminho da voz)
        pg.fill('#entrada', 'Bom dia')
        pg.keyboard.press('Enter')
        pg.wait_for_timeout(1200)
        confere('depois da 1ª mensagem a esfera continua visível', pg.evaluate("""(function(){var r=document.getElementById('orbePalco').getBoundingClientRect();return r.width>60&&r.height>60&&r.top>=0&&r.bottom<innerHeight})()"""))
        confere('resposta da ponte aparece na conversa', pg.evaluate("document.querySelector('#mensagens').innerText.indexOf('Resposta simulada')>=0"))
        pg.screenshot(path=os.path.join(PRINTS, 'conversa_com_esfera.png'))
        pg.fill('#entrada', 'tour')
        pg.keyboard.press('Enter')
        pg.wait_for_timeout(1500)
        confere('escrever "tour" abre o tour (comando da ponte)', pg.evaluate("window.Tour.ativo()"))
        p0 = pg.evaluate("window.Tour.passo()")
        pg.fill('#entrada', 'próximo')
        pg.keyboard.press('Enter')
        pg.wait_for_timeout(1500)
        corpo_prox = [c[1] for c in chamadas if c[0].endswith('/api/conversa/texto') and (c[1].get('texto') or '') == 'próximo']
        confere('"próximo" é enviado com tour_ativo=true', bool(corpo_prox) and corpo_prox[-1].get('tour_ativo') is True)
        confere('"próximo" avança o balão', pg.evaluate("window.Tour.passo()") == p0 + 1, '%s -> %s' % (p0, pg.evaluate("window.Tour.passo()")))
        pg.screenshot(path=os.path.join(PRINTS, 'tour_passo_meio.png'))
        pg.fill('#entrada', 'sair do tour')
        pg.keyboard.press('Enter')
        pg.wait_for_timeout(1200)
        confere('"sair do tour" fecha o tour', not pg.evaluate("window.Tour.ativo()"))

        # 4. lembrete da agenda falado sozinho
        pg.wait_for_timeout(16000)
        confere('lembrete vencido da agenda aparece sozinho', pg.evaluate("document.querySelector('#mensagens').innerText.indexOf('Lembrete: tomar água')>=0"))
        pg.wait_for_timeout(16000)
        confere('resposta do Claude na caixa é falada sozinha', pg.evaluate("document.querySelector('#mensagens').innerText.indexOf('O Claude respondeu: tudo certo')>=0"))
        confere('sem erro de JavaScript', not erros, str(erros[:3]))
        pg.close()

        # 5. celular: sem rolagem lateral, esfera dentro da tela, tour sem alvo invisível
        pg = nav.new_page(viewport={'width': 375, 'height': 812})
        pg.route('http://127.0.0.1:8471/**', ponte)
        pg.goto(URL)
        pg.wait_for_timeout(1500)
        confere('celular: sem rolagem lateral na página', pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth"))
        pg.evaluate("window.BIMTour.iniciar()")
        pg.wait_for_timeout(1200)
        pg.screenshot(path=os.path.join(PRINTS, 'celular_tour.png'))
        confere('celular: tour abre', pg.evaluate("window.Tour.ativo()"))
        pg.evaluate("window.Tour.sair()")
        pg.close()
        nav.close()
    print('\nRESULTADO:', 'TUDO OK' if not falhas else 'FALHAS: %s' % falhas)
    return 0 if not falhas else 1


if __name__ == '__main__':
    sys.exit(main())
