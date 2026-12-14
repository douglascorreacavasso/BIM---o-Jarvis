# -*- coding: utf-8 -*-
r"""Teste da TELA ÚNICA do BIM (conversa orbital) com a ponte e o modelo DE VERDADE (Claude, 07/12/2026).

Pedido do doug (07/12): manter o design da conversa orbital, com todas as funções nela, e o BIM saber da própria tela, editar a
própria tela, pesquisar e não errar. Este teste abre a página num navegador (Chromium), escreve como o doug escreveria e confere
o que aparece na tela e o que muda de fato (CSS e esfera).

Uso: 1) ponte de teste:  set BIM_PORTA_SITE=8480 & python bat\BIM_bridge.py --port 8481   (com BIM_TELA_AJUSTES numa pasta de teste)
     2) página:          python -m http.server 8480 --bind 127.0.0.1   (na pasta do BIM)
     3) python testes\teste_tela_unica_real.py  -> prints em testes\prints_tela_unica\ e RESULTADO.json"""
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
PRINTS = os.path.join(AQUI, 'prints_tela_unica')
os.makedirs(PRINTS, exist_ok=True)
URL = os.environ.get('BIM_URL_TESTE', 'http://127.0.0.1:8480/conversa_orbital/index.html')
res, ok = [], [0, 0]


def t(nome, cond, extra=''):
    ok[0 if cond else 1] += 1
    res.append({'teste': nome, 'ok': bool(cond), 'extra': str(extra)[:300]})
    print(('OK   ' if cond else 'FALHA'), nome, str(extra)[:160], flush=True)


def parado(pg, espera=240):
    """espera o BIM terminar (sem pensar nem falar) e o número de mensagens ficar parado por 1,5 s"""
    fim, ult, desde = time.time() + espera, -1, time.time()
    while time.time() < fim:
        n = pg.locator('.mensagem').count()
        if n != ult or pg.evaluate('window.BIMVivo.ocupado()'):
            ult, desde = n, time.time()
        elif time.time() - desde > 1.5:
            return
        pg.wait_for_timeout(250)


def escrever(pg, texto, espera=240):
    parado(pg, espera)
    pg.fill('#entrada', texto)
    pg.press('#entrada', 'Enter')
    pg.wait_for_function('t => [...document.querySelectorAll(".mensagem.usuario .bolha")].some(b => b.textContent === t)', arg=texto, timeout=90000)
    n = pg.evaluate('t => { const ms=[...document.querySelectorAll(".mensagem")]; let i=ms.length-1; while(i>=0 && !(ms[i].classList.contains("usuario") && ms[i].textContent===t)) i--; return i; }', texto)
    pg.wait_for_timeout(400)
    parado(pg, espera)
    return ' | '.join(pg.evaluate('n => [...document.querySelectorAll(".mensagem")].slice(n+1).filter(m=>m.classList.contains("bim")).map(m=>m.textContent)', n))


with sync_playwright() as p:
    nav = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-gl=angle'])
    pg = nav.new_page(viewport={'width': 1500, 'height': 900})
    erros = []
    pg.on('pageerror', lambda e: erros.append(str(e)))
    pg.add_init_script('window.speechSynthesis && (window.speechSynthesis.speak = function(){});')
    PONTE = URL.split('/conversa_orbital')[0].rsplit(':', 1)[0] + ':' + str(int(URL.split('/conversa_orbital')[0].rsplit(':', 1)[1]) + 1)
    pg.request.post(PONTE + '/api/conselho/ligar', data=json.dumps({'ligado': False}), headers={'Content-Type': 'application/json'})  # o conselho fala sozinho: fora do teste de respostas
    pg.goto(URL)
    pg.wait_for_timeout(2500)
    t('página abre sem erro de script', not erros, erros[:2])
    t('esfera WebGL ligada', pg.evaluate('!!(window.BIMOrb && window.BIMOrb.webgl)'))
    t('só existe esta tela (telas antigas fora do programa)', all(
        pg.request.get(URL.replace('conversa_orbital/index.html', x)).status == 404 for x in ('bim_hud.html', 'bim.html', 'welcome.html', 'tela488/index.html', 'tela_circulo/index.html')))
    pg.screenshot(path=os.path.join(PRINTS, '01_tela_inicial.png'))

    r = escrever(pg, 'o que tem na sua tela?')
    t('sabe da própria tela', 'conversa orbital' in r and 'esfera' in r, r)
    r = escrever(pg, 'para que serve a bolinha colorida no meio da tela?')
    t('explica a esfera', 'escuto' in r or 'falo' in r, r)
    base = pg.evaluate('BIMOrb.config().sphereSize')
    r = escrever(pg, 'deixa a esfera menor')
    t('diminui a esfera de verdade', pg.evaluate('BIMOrb.config().sphereSize') < base, '%s -> %s | %s' % (base, pg.evaluate('BIMOrb.config().sphereSize'), r))
    r = escrever(pg, 'muda a esfera para o tema aurora')
    t('troca o tema da esfera', 'aurora' in r, r)
    r = escrever(pg, 'qual é a cor da sua esfera agora?')
    t('sabe o estado da esfera', 'aurora' in r and 'menor' in r, r)
    r = escrever(pg, 'aumenta as letras da conversa')
    fs = pg.evaluate('getComputedStyle(document.querySelector(".mensagem.bim .bolha")).fontSize')
    t('aumenta as letras de verdade', 'maiores' in r and '#bim-ajustes' and pg.evaluate('document.getElementById("bim-ajustes").textContent').find('font-size') >= 0, fs + ' | ' + r)
    r = escrever(pg, 'muda a cor do fundo para um azul bem escuro')
    bg = pg.evaluate('getComputedStyle(document.querySelector(".app")).backgroundImage + " " + getComputedStyle(document.querySelector(".app")).backgroundColor')
    t('muda o fundo de verdade (modelo)', 'radial-gradient' not in bg, bg + ' | ' + r)
    pg.screenshot(path=os.path.join(PRINTS, '02_tela_ajustada_pelo_doug.png'))
    r = escrever(pg, 'volta a tela como era')
    t('volta a tela como era', pg.evaluate('document.getElementById("bim-ajustes").textContent') == '' and abs(pg.evaluate('BIMOrb.config().sphereSize') - base) < 1e-6, r)

    r = escrever(pg, 'quanto é 17 vezes 23?')
    t('conta exata', '391' in r, r)
    r = escrever(pg, 'pesquisa na internet quem foi Santos Dumont')
    t('pesquisa na internet responde com a fonte', 'Wikipédia' in r and ('aeronauta' in r or 'inventor' in r), r)
    r = escrever(pg, 'procura nas suas memórias o que eu falei sobre a impressora')
    t('pesquisa nos dados do doug', len(r) > 20 and 'não tenho acesso' not in r.lower(), r)
    r = escrever(pg, 'o que você sabe fazer?')
    t('diz o que sabe fazer', 'tela' in r and 'Pesquiso' in r, r)
    pg.screenshot(path=os.path.join(PRINTS, '03_conversa_com_respostas.png'))

    pg.click('.nav[data-nav="ferramentas"]')
    pg.wait_for_timeout(500)
    t('menu Ferramentas mostra o que pedir', pg.locator('.dicas-ferramentas button').count() >= 15)
    pg.locator('.dicas-ferramentas button').first.click()
    t('dica preenche a caixa', pg.input_value('#entrada') == 'o que tem na sua tela?')
    pg.fill('#entrada', '')
    pg.screenshot(path=os.path.join(PRINTS, '04_ferramentas.png'))
    pg.request.post(PONTE + '/api/conselho/ligar', data=json.dumps({'ligado': True}), headers={'Content-Type': 'application/json'})
    pg.click('.abas button[data-painel="conselho"]')
    pg.wait_for_timeout(1500)
    t('aba Conselho abre e lê o conselho real', not pg.locator('#painelConselho').is_hidden() and 'Assunto' in pg.inner_text('#conselhoTema'))
    pg.screenshot(path=os.path.join(PRINTS, '05_aba_conselho.png'))
    pg.click('.filtros button[data-filtro="aguardando"]') if not pg.locator('#painelThreads').is_hidden() else None
    pg.click('.abas button[data-painel="threads"]')
    pg.click('.filtros button[data-filtro="aguardando"]')
    vis = pg.evaluate('[...document.querySelectorAll("#painelThreads .grupo")].map(g=>g.style.display!=="none")')
    t('filtro Aguardando mostra só o grupo certo', vis[:2] == [False, True], vis)
    pg.click('.filtros button[data-filtro="todas"]')
    t('nenhum erro de script no fim', not erros, erros[:2])
    nav.close()

json.dump({'quando': time.strftime('%Y-%m-%d %H:%M:%S'), 'ok': ok[0], 'falhas': ok[1], 'testes': res}, open(os.path.join(PRINTS, 'RESULTADO.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('\n%d ok, %d falhas' % tuple(ok))
sys.exit(1 if ok[1] else 0)
