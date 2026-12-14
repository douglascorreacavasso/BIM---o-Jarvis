# -*- coding: utf-8 -*-
"""bim_conversa.py — liga a tela do BIM ao motor multimodal (Claude, 16/11/2026).

A tela manda o ÁUDIO do doug (microfone aberto, sem botão); aqui ele é ouvido (bim_voz_worker), pensado
(bim_maestro + Ollama), registrado no grafo (bim_gep) e devolvido como falas com palavra-chave, tom, imagens e cartão.
A tela pede a voz de cada fala (falar) e as imagens (imagem) enquanto a anterior toca.
Nada de texto do doug aparece na tela: o texto é só o caminho interno entre o ouvido e o modelo.
"""
import json
import os
import sys
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)
import bim_gep        # noqa: E402
import bim_maestro    # noqa: E402
import bim_habilidades  # noqa: E402
import bim_tela        # noqa: E402
import bim_memoria     # noqa: E402
import bim_acoes       # noqa: E402

# 18/11: a memória entre dias só liga no programa de verdade (app\bim_programa.py põe BIM_MEMORIA_LIGADA=1);
# os testes nunca escrevem na memória real do doug.
def _memoria_ligada():
    return os.environ.get('BIM_MEMORIA_LIGADA') == '1'

VOZ = 'http://127.0.0.1:%s' % os.environ.get('BIM_VOZ_PORTA', '8472')
IMAGEM = 'http://127.0.0.1:%s' % os.environ.get('BIM_IMAGEM_PORTA', '8473')
VOZ_PADRAO = os.environ.get('BIM_VOZ_NOME', 'Damien Black')


def _post(url, obj, timeout=180):
    q = urllib.request.Request(url, data=json.dumps(obj).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(q, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _get(url, timeout=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode('utf-8'))
    except Exception as e:
        return {'ok': False, 'erro': str(e)[:120]}


def saude():
    return {'ok': True, 'voz': _get(VOZ + '/saude'), 'imagem': _get(IMAGEM + '/saude'),
            'modelo': bim_maestro.modelo_disponivel(), 'placa': bim_maestro.placa(), 'modo': bim_maestro.descricao_modo()}


def ouvir_e_pensar(wav_b64, historico=None, projeto=''):
    if not wav_b64:
        return {'ok': False, 'erro': 'sem áudio'}
    try:
        o = _post(VOZ + '/ouvir', {'wav_b64': wav_b64}, timeout=120)
    except Exception as e:
        return {'ok': False, 'erro': 'o ouvido do BIM não está ligado: ' + str(e)[:150]}
    texto = (o.get('texto') or '').strip()
    if not o.get('ok') or len(texto) < 2:
        return {'ok': True, 'vazio': True, 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}}
    hist = [h for h in (historico or []) if isinstance(h, dict)]
    lembranca = ''
    if _memoria_ligada():
        try:
            if not hist:
                hist = bim_memoria.retomar(6)          # programa acabou de abrir: continua de onde parou
            lembranca = bim_memoria.para_o_sistema(texto)
        except Exception:
            lembranca = ''
    modelo = bim_maestro.modelo_disponivel()     # 26/11: o da FALA (gemma4): ações, tela e confirmações usam sempre este
    falas_modo = []
    try:                                   # 26/11 (decisão do doug): "modo profundo" / "sair do modo profundo" / "em que modo você está?"
        cmd = bim_maestro.comando_de_modo(texto)
        if cmd:
            if bim_acoes.aguardando():
                bim_acoes.cancelar()       # trocar de modo nunca vale como "sim" de uma ação pendente
            falas_modo = bim_maestro.trocar_modo(cmd)
            # comando curto: responde só a troca. Comando com pergunta junto ("modo profundo: me explica X"): troca e segue pensando.
            if cmd != 'entrar' or len(texto.split()) <= 8 or bim_maestro.modo() != 'profundo':
                ep = bim_gep.turno_inicio(texto, rota='troca_de_modo', modelo=bim_maestro.modelo_da_conversa() or '', projeto=projeto,
                                          ferramentas=['voz_entrada', 'voz_saida'])
                return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': falas_modo,
                        'habilidade': {'id': 'modo', 'nome': 'Troca de modo', 'por': cmd},
                        'palavra_do_usuario': 'PROFUNDO' if bim_maestro.modo() == 'profundo' else 'NORMAL',
                        'modo': bim_maestro.descricao_modo(),
                        'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}, 'texto_interno': texto}
    except Exception:
        falas_modo = []                    # qualquer falha: segue como conversa comum
    try:                                   # 25/11: o BIM perguntou "posso?" (criar/anotar/rodar): a resposta do doug vem ANTES de tudo
        if bim_acoes.aguardando():
            c = bim_acoes.responder_confirmacao(texto)
            if c and c.get('falas'):
                ep = bim_gep.turno_inicio(texto, rota='acao_por_voz_confirmacao', modelo=modelo or '', projeto=projeto,
                                          ferramentas=['voz_entrada', 'arquivo_local', 'voz_saida'])
                return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': c['falas'], 'acao': c.get('feito'),
                        'habilidade': {'id': 'acao', 'nome': 'Ação no computador', 'por': str((c.get('feito') or {}).get('acao'))},
                        'palavra_do_usuario': '', 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')},
                        'texto_interno': texto}
    except Exception:
        bim_acoes.cancelar()               # qualquer falha: esquece o plano (nunca executa por engano) e segue como conversa comum
    try:                                   # 18/11: o doug apontou algo da TELA -> o BIM ajusta a própria tela (bim_tela.py)
        if bim_tela.e_pedido_de_tela(texto):
            t = bim_tela.pedir(texto, modelo)
            if t.get('ok'):
                ep = bim_gep.turno_inicio(texto, rota='ajuste_de_tela', modelo=modelo or '', ferramentas=['voz_entrada', 'voz_saida'],
                                          projeto=projeto)
                return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': t['falas'], 'tela': t['tela'],
                        'tela_mudou': t.get('mudou', False), 'habilidade': {'id': 'tela', 'nome': 'Minha tela', 'por': 'pedido do doug'},
                        'palavra_do_usuario': 'TELA', 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')},
                        'texto_interno': texto}
    except Exception:
        pass                               # qualquer falha aqui: segue como conversa comum
    acao_ctx, acao_feita = '', None
    try:                                   # 22/11: o doug pediu uma AÇÃO (hora, listar pasta, ler arquivo): bim_acoes.py
        if bim_acoes.e_pedido_de_acao(texto):
            ponte = sys.modules.get('BIM_bridge')
            a = bim_acoes.fazer(texto, modelo, extrair=getattr(ponte, 'extrair', None))
            if a.get('ok'):
                acao_feita = a.get('feito')
                if a.get('falas'):
                    ep = bim_gep.turno_inicio(texto, rota='acao_por_voz', modelo=modelo or '', projeto=projeto,
                                              ferramentas=['voz_entrada', 'arquivo_local', 'voz_saida'])
                    return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': a['falas'], 'acao': acao_feita,
                            'habilidade': {'id': 'acao', 'nome': 'Ação no computador', 'por': str((acao_feita or {}).get('acao'))},
                            'palavra_do_usuario': '', 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')},
                            'texto_interno': texto}
                acao_ctx = a.get('contexto') or ''
    except Exception:
        acao_ctx, acao_feita = '', None    # qualquer falha: segue como conversa comum
    try:                                   # 18/11: o especialista do BIM que serve para o pedido (habilidades dos vídeos)
        hab = bim_habilidades.escolher(texto)
        extra = bim_habilidades.instrucoes(hab, texto)
    except Exception:
        hab, extra = None, ''
    # 26/11: a conversa principal usa o modelo do MODO: gemma4 no normal, o 27B no profundo (com mais tempo de espera)
    modelo_conv = bim_maestro.modelo_da_conversa() or modelo
    profundo = bim_maestro.modo() == 'profundo'
    ep = bim_gep.turno_inicio(texto, rota='conversa_voz_profunda' if profundo else 'conversa_voz', modelo=modelo_conv or '', especialista=(hab or {}).get('id', ''),
                              ferramentas=['voz_entrada', 'conversa', 'voz_saida', 'imagens_tema'] + (['especialista'] if hab else []) + (['arquivo_local'] if acao_ctx else []),
                              projeto=projeto)
    if acao_ctx:                           # leu um arquivo: a resposta sai do conteúdo lido, não do especialista
        hab, extra, lembranca = {'id': 'acao', 'nome': 'Ação no computador', 'por': 'ler_arquivo'}, acao_ctx, ''
    p = bim_maestro.pensar(texto, hist, modelo_conv, timeout=480 if profundo else 240, extra_sistema=(lembranca + extra)[:3600])
    if _memoria_ligada() and p.get('falas'):
        bim_memoria.guardar(texto, p['falas'])
    if ep.get('ok') and p.get('falas'):
        bim_gep.turno_resposta(ep['ep'], '\n'.join(f['fala'] for f in p['falas']), modelo_conv or '')
    return {'ok': p.get('ok', False), 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': falas_modo + p.get('falas', []),
            'modo': bim_maestro.descricao_modo(),
            'habilidade': hab, 'lembrou': bool(lembranca), 'acao': acao_feita,
            'palavra_do_usuario': p.get('palavra_do_usuario'), 'medidas': p.get('medidas'), 'placa': p.get('placa'),
            'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}, 'texto_interno': texto, 'erro': p.get('erro')}


def falar(texto, tom='calmo', voz=None):
    vel, temp = bim_maestro.TONS.get(tom, bim_maestro.TONS['calmo'])
    try:
        return _post(VOZ + '/falar', {'texto': str(texto)[:2000], 'voz': voz or VOZ_PADRAO, 'velocidade': vel, 'temperatura': temp})
    except Exception as e:
        return {'ok': False, 'erro': 'a voz do BIM não está ligada: ' + str(e)[:150]}


def imagem(prompt, n=1):
    try:
        n = max(1, min(4, int(n)))
    except (TypeError, ValueError):
        n = 1
    if not str(prompt or "").strip():
        return {"ok": False, "erro": "sem descrição da imagem"}
    try:
        return _post(IMAGEM + '/imagem', {'prompt': str(prompt)[:400], 'n': n}, timeout=120)
    except Exception as e:
        return {'ok': False, 'erro': 'o criador de imagens do BIM não está ligado: ' + str(e)[:150]}
