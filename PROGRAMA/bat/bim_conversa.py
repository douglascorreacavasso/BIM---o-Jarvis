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
import bim_saber       # noqa: E402  (07/12: a própria tela, capacidades, contas e pesquisas)
import bim_memoria     # noqa: E402
import bim_acoes       # noqa: E402
import bim_tour        # noqa: E402   01/12: comandos de voz do tour guiado (padrão de todos os programas)
import bim_gerente     # noqa: E402   28/11: o BIM como gerente do desenvolvimento (fila do Triângulo, resumo, PARA_O_CLAUDE, regras)

# 18/11: a memória entre dias só liga no programa de verdade (app\bim_programa.py põe BIM_MEMORIA_LIGADA=1);
# os testes nunca escrevem na memória real do doug.
def _memoria_ligada():
    return os.environ.get('BIM_MEMORIA_LIGADA') == '1'

VOZ = 'http://127.0.0.1:%s' % os.environ.get('BIM_VOZ_PORTA', '8472')
IMAGEM = 'http://127.0.0.1:%s' % os.environ.get('BIM_IMAGEM_PORTA', '8473')
VOZ_PADRAO = os.environ.get('BIM_VOZ_NOME', 'orfeu:jarvis_488')   # 02/12: voz clonada pelo Orfeu do vídeo 488 (nenhuma pronta aprovada)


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


def ouvir_e_pensar(wav_b64, historico=None, projeto='', tour_ativo=False, texto_direto=None):
    """02/12 (validação do BIM): a resposta sai como antes e, por cima, cada fala ganha os TERMOS que ela liga no grafo
    e as MÍDIAS do banco (bim_midias) puxadas por esses termos; cada mídia puxada realimenta o grafo (palavra→mídia).
    texto_direto: o mesmo caminho do áudio, mas com o texto já escrito (teste e caixa de teste da tela de validação)."""
    r = _ouvir_e_pensar(wav_b64, historico, projeto, tour_ativo, texto_direto)
    try:
        if r.get('falas'):
            _multimodal(r)
    except Exception as e:                 # o banco de mídias nunca derruba a conversa
        r['midias_erro'] = str(e)[:160]
    return r


def _multimodal(r):
    import bim_midias
    usadas, todas = [], []
    fala_user = r.get('texto_interno') or ''
    for f in r['falas']:
        termos = bim_midias.termos_de(f.get('fala', '') + ' ' + (f.get('palavra') or ''), 10)
        f['termos'] = termos
        ms = bim_midias.buscar(termos + bim_midias.termos_de(fala_user, 4), k=4, evitar=usadas)
        f['midias'] = ms
        usadas += [m['id'] for m in ms]
        todas += ms
    reg = bim_midias.registrar(todas, r.get('ep'))
    r['ligacoes_midia'] = reg.get('ligacoes', []) if isinstance(reg, dict) else []
    r['termos_usuario'] = bim_midias.termos_de(fala_user, 10)
    r['grafo_turno'] = bim_midias.vizinhos([t for f in r['falas'] for t in f['termos']] + r['termos_usuario'])


def _ouvir_e_pensar(wav_b64, historico=None, projeto='', tour_ativo=False, texto_direto=None):
    if texto_direto:
        o = {'ok': True, 'texto': str(texto_direto)[:2000], 'duracao_audio': 0, 'segundos': 0}
    elif not wav_b64:
        return {'ok': False, 'erro': 'sem áudio'}
    else:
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
            lembranca = bim_memoria.para_o_sistema(texto, projeto)
        except Exception:
            lembranca = ''
    modelo = bim_maestro.modelo_disponivel()     # 26/11: o da FALA (gemma4): ações, tela e confirmações usam sempre este
    falas_modo = []
    try:                                   # 26/11 (decisão do doug): "modo profundo" / "sair do modo profundo" / "em que modo você está?"
        cmd, pedido_associado = bim_maestro.interpretar_modo(texto)
        if cmd:
            if bim_acoes.aguardando():
                bim_acoes.cancelar()       # trocar de modo nunca vale como "sim" de uma ação pendente
            falas_modo = bim_maestro.trocar_modo(cmd)
            # Um pedido associado explícito não pode sumir por ser curto.
            estado_modo = bim_maestro.descricao_modo()
            if cmd != 'entrar' or not pedido_associado or not estado_modo.get('profundo_ativo'):
                avisos_modo = []
                try:
                    ep = bim_gep.turno_inicio(texto, rota='troca_de_modo', modelo=estado_modo.get('modelo') or '', projeto=projeto,
                                              ferramentas=['voz_entrada', 'voz_saida'])
                    if not isinstance(ep, dict) or not ep.get('ok'):
                        ep = {}
                        avisos_modo.append('O grafo não confirmou o registro da troca de modo.')
                except Exception:
                    ep = {}
                    avisos_modo.append('O grafo não pôde registrar a troca de modo.')
                return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': falas_modo,
                        'habilidade': {'id': 'modo', 'nome': 'Troca de modo', 'por': cmd},
                        'palavra_do_usuario': 'PROFUNDO' if bim_maestro.modo() == 'profundo' else 'NORMAL',
                        'modo': estado_modo, 'avisos_registro': avisos_modo,
                        'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}, 'texto_interno': texto}
    except Exception:
        falas_modo = []                    # qualquer falha: segue como conversa comum
    try:                                   # 01/12 (padrão do doug para todos os programas): TOUR GUIADO de balões; "tour", "como eu uso o BIM?", F1; navega
        tr = bim_tour.interpretar(texto, bool(tour_ativo))      # falando "próximo/voltar/repete/espera/sair do tour" (só com o tour aberto)
        if tr:
            if tr['tour'] == 'iniciar' and bim_acoes.aguardando():
                bim_acoes.cancelar()       # abrir o tour nunca vale como "sim" de uma ação pendente
            return {'ok': True, 'tour': tr['tour'], 'falas': tr.get('falas', []), 'nos': [], 'palavra_do_usuario': '', 'modo': bim_maestro.descricao_modo(),
                    'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}, 'texto_interno': ''}
    except Exception:
        pass                               # qualquer falha: segue como conversa comum
    try:                                   # 28/11 (pedido do doug 13:52): GERENTE DO DESENVOLVIMENTO. Ordem: resposta a um plano do
        g = bim_gerente.tratar(texto, modelo)   # gerente ("sim"/"não"), pedido PROIBIDO pelas regras (recusa citando a regra),
        if g and g.get('falas'):                # pedido ao gerente (resumo, fila do Triângulo, prioridade, PARA_O_CLAUDE)
            ep = bim_gep.turno_inicio(texto, rota='gerente_desenvolvimento', modelo=modelo or '', projeto=projeto,
                                      ferramentas=['voz_entrada', 'arquivo_local', 'voz_saida'])
            return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': falas_modo + g['falas'], 'acao': g.get('feito'),
                    'habilidade': {'id': 'gerente', 'nome': 'Gerente do desenvolvimento',
                                   'por': 'regra %s' % g['regra'] if g.get('recusado') else str((g.get('feito') or {}).get('acao'))},
                    'palavra_do_usuario': 'REGRA' if g.get('recusado') else '', 'modo': bim_maestro.descricao_modo(),
                    'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}, 'texto_interno': texto}
    except Exception:
        bim_gerente.cancelar()             # qualquer falha: esquece o plano do gerente e segue como conversa comum
    try:                                   # 25/11: o BIM perguntou "posso?" (criar/anotar/rodar): a resposta do doug vem ANTES de tudo
        if bim_acoes.aguardando():
            c = bim_acoes.responder_confirmacao(texto)
            if c and c.get('eco'):         # 01/12: o BIM ouviu a própria pergunta (ou um "sim" cedo demais): ignora, o plano continua esperando
                return {'ok': True, 'vazio': True, 'eco': True, 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}}
            if c and c.get('falas'):
                ep = bim_gep.turno_inicio(texto, rota='acao_por_voz_confirmacao', modelo=modelo or '', projeto=projeto,
                                          ferramentas=['voz_entrada', 'arquivo_local', 'voz_saida'])
                return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': c['falas'], 'acao': c.get('feito'),
                        'habilidade': {'id': 'acao', 'nome': 'Ação no computador', 'por': str((c.get('feito') or {}).get('acao'))},
                        'palavra_do_usuario': '', 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')},
                        'texto_interno': texto}
    except Exception:
        bim_acoes.cancelar()               # qualquer falha: esquece o plano (nunca executa por engano) e segue como conversa comum
    pesquisa_ctx, pesquisa_hab = '', None
    try:                                   # 07/12 (teste do doug): perguntas que têm resposta CERTA saem por código (bim_saber.py)
        def _resp(frases, hid, nome, palavra, rota):
            ep = bim_gep.turno_inicio(texto, rota=rota, modelo=modelo or '', projeto=projeto, ferramentas=['voz_entrada', 'voz_saida'])
            return {'ok': True, 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': falas_modo + [bim_tela._fala(f, palavra) for f in frases],
                    'habilidade': {'id': hid, 'nome': nome, 'por': 'bim_saber'}, 'palavra_do_usuario': palavra,
                    'modo': bim_maestro.descricao_modo(), 'ouvido': {k: o.get(k) for k in ('duracao_audio', 'segundos')}, 'texto_interno': texto}
        if bim_saber.e_pergunta_sobre_tela(texto):
            return _resp(bim_saber.descrever_tela(texto), 'minha_tela', 'Minha tela', 'TELA', 'pergunta_sobre_a_tela')
        if bim_saber.e_pergunta_de_capacidades(texto):
            return _resp(bim_saber.CAPACIDADES, 'capacidades', 'O que eu sei fazer', 'CAPACIDADES', 'capacidades')
        c = bim_saber.conta(texto)
        if c:
            return _resp([c], 'conta', 'Conta exata', 'CONTA', 'conta_exata')
        if bim_saber.e_pesquisa_dados(texto):
            r = bim_saber.pesquisar_dados(texto)
            pesquisa_ctx = bim_saber.contexto_de(r['achados'], 'nos dados do Douglas: memória do BIM, caderno, caixa do Claude, conversas e memórias dos projetos')
            pesquisa_hab = {'id': 'pesquisa_dados', 'nome': 'Pesquisa nos seus dados', 'por': ', '.join(a['fonte'] for a in r['achados'][:3])}
        elif bim_saber.e_pesquisa_web(texto):
            r = bim_saber.pesquisar_web(texto)     # a fala sai do texto achado, por código (o modelo dizia 'farei a pesquisa')
            return _resp(bim_saber.falas_da_pesquisa_web(r), 'pesquisa_web', 'Pesquisa na internet', 'PESQUISA', 'pesquisa_internet')
    except Exception:
        pesquisa_ctx, pesquisa_hab = '', None   # qualquer falha: segue como conversa comum
    try:                                   # 18/11: o doug apontou algo da TELA -> o BIM ajusta a própria tela (bim_tela.py)
        # Uma tarefa de desenvolvimento pode mencionar "tela", "título" ou
        # "arquivo" sem ser pedido para mudar a interface do próprio BIM.
        if not pesquisa_ctx and not bim_acoes.e_pedido_de_acao(texto) and bim_tela.e_pedido_de_tela(texto):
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
        if not pesquisa_ctx and bim_acoes.e_pedido_de_acao(texto):
            ponte = sys.modules.get('BIM_bridge')
            bim_gerente.cancelar()         # 28/11: um plano por vez (o "sim" seguinte é desta ação)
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
    import bim_fluxo
    rota_modelo = bim_maestro.selecionar_rota_modelo()
    provedor_conv, modelo_conv = rota_modelo
    rotulo_modelo = (provedor_conv + ' · ' + modelo_conv) if modelo_conv else ''
    profundo = bim_maestro.modo() == 'profundo'
    if acao_ctx:                           # leu um arquivo: a resposta sai do conteúdo lido, não do especialista
        hab, extra, lembranca = {'id': 'acao', 'nome': 'Ação no computador', 'por': 'ler_arquivo'}, acao_ctx, ''
    if pesquisa_ctx:                       # 07/12: pesquisou (internet ou dados): a resposta sai SÓ dos trechos achados
        hab, extra, lembranca = pesquisa_hab, pesquisa_ctx, ''
    try:
        extra = bim_saber.contexto_fixo() + (extra or '')   # 07/12: o modelo sabe que tela tem e o que sabe fazer
    except Exception:
        pass
    avisos_registro = []
    try:
        ep = bim_gep.turno_inicio(texto, rota='conversa_voz_profunda' if profundo else 'conversa_voz',
                                  modelo=rotulo_modelo, especialista=(hab or {}).get('id', ''),
                                  ferramentas=['voz_entrada', 'conversa', 'voz_saida', 'imagens_tema'] + (['especialista'] if hab else []) + (['arquivo_local'] if acao_ctx else []),
                                  projeto=projeto)
        if not isinstance(ep, dict) or not ep.get('ok'):
            ep = {}
            avisos_registro.append('O grafo não confirmou o início do pedido.')
    except Exception:
        ep = {}
        avisos_registro.append('O grafo não pôde registrar o início do pedido.')
    bim_fluxo.emitir("plano", "Rota de conversa definida; contexto e recursos preparados.")
    bim_fluxo.emitir("execucao", "Maestro chamado: " + (rotulo_modelo or "modelo indisponível"))
    p = bim_maestro.pensar(texto, hist, timeout=480 if profundo else 240,
                           extra_sistema=(lembranca + extra)[:7200], rota_modelo=rota_modelo)
    if _memoria_ligada() and p.get('falas'):
        try:
            bim_memoria.guardar(texto, p['falas'], projeto or 'geral')
        except Exception:
            avisos_registro.append('A resposta foi gerada, mas a memória não pôde registrá-la.')
    if ep.get('ok') and p.get('falas'):
        try:
            registro = bim_gep.turno_resposta(ep['ep'], '\n'.join(f['fala'] for f in p['falas']), (p.get('medidas') or {}).get('modelo') or rotulo_modelo)
            if not isinstance(registro, dict) or not registro.get('ok'):
                avisos_registro.append('O grafo não confirmou o registro da resposta.')
        except Exception:
            avisos_registro.append('A resposta foi gerada, mas o grafo não pôde registrá-la.')
    return {'ok': p.get('ok', False), 'ep': ep.get('ep'), 'nos': ep.get('nos', []), 'falas': falas_modo + p.get('falas', []),
            'modo': bim_maestro.descricao_modo(),
            'habilidade': hab, 'lembrou': bool(lembranca), 'acao': acao_feita,
            'palavra_do_usuario': p.get('palavra_do_usuario'), 'medidas': p.get('medidas'), 'placa': p.get('placa'),
            'avisos_registro': avisos_registro, 'tentativas_modelo': p.get('tentativas_modelo'), 'modelos_tentados': p.get('modelos_tentados',[]), 'tempo_maestro_s': p.get('tempo_maestro_s'),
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
