# -*- coding: utf-8 -*-
"""bim_maestro.py — o MAESTRO da conversa do BIM (Claude, 16/11/2026, comportamento tirado do vídeo 488).

Recebe o que o doug FALOU (o áudio vira texto só por dentro, nunca aparece na tela), pensa com o modelo local do
Ollama e devolve a resposta já dividida em FALAS curtas, como o Jarvis do 488. Para cada fala:
  - "fala": a frase que a voz diz (curta, natural, sem markdown);
  - "palavra": a palavra-chave que vira a palavra gigante de partículas na tela (do jeito do vídeo: GOVERNA, TERRÍVEL...);
  - "tom": calmo | grave | enfatico | curioso | caloroso  -> velocidade e temperatura da voz;
  - "imagens": 1 a 3 descrições curtas EM INGLÊS para o SD-Turbo criar as imagens das paredes;
  - "cartao": {"titulo","texto"} para a mesa (o assunto da frase, curto).
Também tira a palavra-chave da fala DO DOUG (no vídeo, as frases dos dois viram palavra gigante).
O jeito de conversar é socrático quando cabe (perguntar, esperar, mostrar a falha, levar à conclusão).

Medidas reais devolvidas para a tela mostrar o processamento: modelo, tokens, tokens/s, tempo de carregar e de pensar.
Cada pedido vira episódio no grafo GEP (bim_gep.turno_inicio/turno_resposta) com as palavras-chave das falas.
"""
import json
import math
import re
import time
import urllib.request
import urllib.error
from ollama_guard import generation_slot, OllamaBusy

from bim_provedores import OLLAMA  # mesmo endereço usado pelo seletor e pelo teste de conexão
MODELOS = ['gemma4:latest', 'qwen2.5:latest', 'llama3.1:8b', 'gemma3:4b']   # 16/11: gemma4 foi o melhor no teste (socrático, 73 tokens/s); cabem na RTX 3060
import os as _os
# 22/11 (ordem do doug: "quero que o BIM use o modelo de linguagem sem censura que tem instalado no meu computador"):
# o modelo preferido fica em bat\bim_config.json {"modelo": "..."}. Se ele não estiver no Ollama, o BIM cai sozinho
# para os de sempre (gemma4, qwen2.5, llama3.1, gemma3): nada do que funciona é desligado.
CONFIG = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'bim_config.json')


def _modelo_da_config():
    try:
        with open(CONFIG, 'r', encoding='utf-8') as fh:
            m = json.load(fh).get('modelo')
        return m.strip() if isinstance(m, str) and m.strip() else None
    except (OSError, ValueError, AttributeError):
        return None


def _pensar_na_conversa():
    if _os.environ.get('BIM_PENSAR') in ('0', '1'):
        return _os.environ['BIM_PENSAR'] == '1'
    try:
        with open(CONFIG, 'r', encoding='utf-8') as fh:
            return json.load(fh).get('pensar_na_conversa') is True
    except (OSError, ValueError, AttributeError):
        return False


_PENSA = {}


def sem_pensar(modelo):
    """{'think': False} só para modelo que pensa escondido (gemma4, qwen3.x); nos outros o campo não vai (alguns recusam)."""
    if modelo not in _PENSA:
        try:
            q = urllib.request.Request(OLLAMA + '/api/show', data=json.dumps({'model': modelo}).encode(), headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(q, timeout=10) as r:
                _PENSA[modelo] = 'thinking' in (json.loads(r.read().decode('utf-8')).get('capabilities') or [])
        except Exception:
            return {}                      # não deu para saber agora: não manda o campo e pergunta de novo na próxima
    return {'think': False} if _PENSA[modelo] else {}


if _os.environ.get('BIM_MODELO'):                               # testes: forçar um modelo (ex.: comparar qwen x llama)
    MODELOS = [_os.environ['BIM_MODELO']] + [m for m in MODELOS if m != _os.environ['BIM_MODELO']]
CONTEXTO_OLLAMA = 4096
TONS = {'calmo': (0.95, 0.55), 'grave': (0.9, 0.5), 'enfatico': (1.05, 0.7), 'curioso': (1.0, 0.65),
        'caloroso': (0.98, 0.6)}

SISTEMA = (
    'Você é o BIM, o assistente de voz do Douglas, no estilo do Jarvis. Você CONVERSA POR VOZ: nada de markdown, listas, '
    'símbolos ou emojis. Responda em português do Brasil. Fale em frases curtas, como gente fala (no máximo 18 palavras '
    'por frase), calmo e seguro. Quando o assunto pedir reflexão, conduza como um professor socrático: faça UMA pergunta '
    'de cada vez, espere a resposta do Douglas, mostre a falha do raciocínio e leve-o até a conclusão sem entregar tudo '
    'pronto, e use o que o Douglas já disse na conversa. Quando for um pedido simples, responda direto em 1 a 3 frases. Fale com firmeza e substância: dê exemplos concretos, não perguntas vazias como "como você se sente?". Nunca invente que fez algo que não fez.\n'
    'Responda SÓ com JSON no formato pedido. Para cada frase: "fala" (o que a voz diz), "palavra" (UMA palavra da '
    'própria frase, a mais forte, em maiúsculas, pode terminar com ? ou .), "tom" (calmo, grave, enfatico, curioso ou '
    'caloroso), "imagens" (SEMPRE 2 descrições curtas e concretas em inglês de fotos reais que ilustram a ideia da frase, por exemplo "crowd arguing in a street", "newspaper with censored headline") e "cartao" '
    '(titulo de 1 a 3 palavras e texto de até 12 palavras sobre o assunto). Em "palavra_do_usuario" ponha a palavra mais '
    'forte do que o Douglas disse.\n'
    # 16/11: a 1ª e a 2ª rodada com o modelo deram respostas rasas ("Como você se sente?"). O jeito do Jarvis do vídeo 488
    # vai como EXEMPLO DE ESTILO (não de assunto): ele tem uma tese, propõe um experimento mental, faz a pergunta que
    # obriga a pessoa a pensar, aproveita a resposta dela para mostrar a falha e propõe a próxima tentativa.
    # 02/12 (doug): sem roteiro combinado. O diálogo do vídeo 488 que ficava aqui como exemplo foi tirado: ele puxava o modelo
    # para um cenário onde o Douglas sempre concorda. Fica só a descrição do jeito, e a regra de tratar o "não" de verdade.
    'JEITO DE CONDUZIR: tenha uma tese, proponha um experimento mental concreto sobre o assunto do Douglas, faça a pergunta que obriga a pensar, '
    'use a resposta dele para mostrar a consequência e proponha a próxima tentativa. Nunca use frases prontas nem um roteiro decorado.\n'
    'O Douglas PODE discordar, responder "não", mudar de assunto ou dizer algo inesperado. Nunca finja que ele concordou: se ele disse "não", '
    'leve o "não" a sério, pergunte ou mostre o que muda com essa resposta, ou mude de caminho. Se a resposta não fizer sentido para a pergunta, diga isso com calma.\n'
    'Regras do jeito: nunca responda pergunta com pergunta vaga; cada pergunta sua leva o raciocínio um passo adiante; '
    'quando o Douglas acertar, diga o que ele descobriu em uma frase forte; não repita o que ele disse.')

ESQUEMA = {
    'type': 'object',
    'properties': {
        'palavra_do_usuario': {'type': 'string'},
        'falas': {'type': 'array', 'items': {'type': 'object', 'properties': {
            'fala': {'type': 'string'}, 'palavra': {'type': 'string'}, 'tom': {'type': 'string'},
            'imagens': {'type': 'array', 'items': {'type': 'string'}},
            'cartao': {'type': 'object', 'properties': {'titulo': {'type': 'string'}, 'texto': {'type': 'string'}}}},
            'required': ['fala', 'palavra', 'tom', 'imagens']}},
    },
    'required': ['falas'],
}


def _get(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def modelo_disponivel():
    try:
        import bim_provedores
        nomes = bim_provedores._nomes_modelos(_get(OLLAMA + '/api/tags'))
    except Exception:
        return None
    # A escolha na tela tem prioridade sobre a configuração legada.
    # BIM_MODELO continua reservado aos testes que forçam um modelo.
    return bim_provedores.escolher_modelo_local(nomes, bim_provedores._config()['modelos'].get('ollama'), _modelo_da_config(), _os.environ.get('BIM_MODELO'), MODELOS) or None


# ------------------------------------------------------------------ MODO PROFUNDO (26/11/2026, decisão do doug)
# gemma4 na FALA (conversa normal, ações, tela, conselho); o 27B só no MODO PROFUNDO, que o doug liga e desliga pela voz.
# O modo vale enquanto o programa está aberto; o BIM sempre abre no modo NORMAL (BIM_MODO=profundo força, só para testes).
MODELO_PROFUNDO_PADRAO = 'mridiot918/qwen3.6-27b-uncensored:latest'
_MODO = {'profundo': _os.environ.get('BIM_MODO') == 'profundo'}


def _config(chave):
    try:
        with open(CONFIG, 'r', encoding='utf-8') as fh:
            v = json.load(fh).get(chave)
        return v.strip() if isinstance(v, str) and v.strip() else None
    except (OSError, ValueError, AttributeError):
        return None


def modelo_profundo():
    """O 27B do modo profundo, se estiver no Ollama; senão None."""
    m = _config('modelo_profundo') or MODELO_PROFUNDO_PADRAO
    try:
        import bim_provedores
        nomes = bim_provedores._nomes_modelos(_get(OLLAMA + '/api/tags'))
    except Exception:
        return None
    return m if m in nomes else None


def modo():
    return 'profundo' if _MODO['profundo'] else 'normal'


def definir_modo(profundo):
    _MODO['profundo'] = bool(profundo)
    return modo()


def modelo_da_conversa():
    """Modelo da conversa principal: o 27B no modo profundo (se existir), senão o da fala (gemma4)."""
    if _MODO['profundo']:
        return modelo_profundo() or modelo_disponivel()
    return modelo_disponivel()


def _sem_acento(s):
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD', str(s or '').lower()) if unicodedata.category(c) != 'Mn')


# Comandos explícitos, não qualquer menção a um modo em uma pergunta.
_MODO_ENTRAR = re.compile(
    r'(?:(?:entra|entrar|entre|liga|ligar|ligue|ativa|ativar|ative|vai|vamos|volta|voltar|volte|usa|usar|use|quero entrar|quero usar|quero ativar) '
    r'(?:(?:no|o|ao|pro|para o|em) )?)?modo profundo'
    r'|(?:pensa|pensar|pense) (?:mais )?fundo(?: nisso)?|pensamento profundo')
_MODO_SAIR = re.compile(
    r'(?:sai|sair|saia|saindo|desliga|desligar|desligue|fecha|fechar|chega|deixa|deixar|parar|pare|encerra|encerrar) '
    r'(?:(?:do|de|o|com o|com) )?(?:modo )?profundo'
    r'|modo (?:normal|rapido|leve)|(?:volta|voltar|volte) (?:pro|para o|ao) (?:normal|modo normal)')
_MODO_QUAL = re.compile(
    r'(?:qual|em que|que) modo (?:(?:voce|vc|tu|a gente|nos) )?(?:esta|ta|estamos|tamos)'
    r'|qual (?:e )?o (?:seu )?modo')


def interpretar_modo(texto):
    """Devolve (comando, pedido associado). Só um prefixo explícito seguido de : ou ; permite combinar."""
    t = re.sub(r'\s+', ' ', _sem_acento(texto)).strip()
    t = re.sub(r'^(?:(?:oi|ola),?\s+)?(?:bim|jarvis)\b[,\s:]+', '', t)
    t = re.sub(r'^por favor[,\s]+', '', t)
    t = re.sub(r'[.!?,\s]+$', '', t)
    t = re.sub(r'[,\s]+por favor$', '', t).strip()
    if _MODO_QUAL.fullmatch(t):
        return 'qual', False
    partes = re.split(r'\s*[:;]\s*', t, maxsplit=1)
    cabeca = partes[0]
    tem_pedido = len(partes) == 2 and bool(partes[1].strip())
    if _MODO_ENTRAR.fullmatch(cabeca):
        return 'entrar', tem_pedido
    if _MODO_SAIR.fullmatch(cabeca) and not tem_pedido:
        return 'sair', False
    return None, False


def comando_de_modo(texto):
    """'sair' | 'entrar' | 'qual' | None; decisão determinística do código."""
    return interpretar_modo(texto)[0]


def descricao_modo(status=None):
    """Modo solicitado e rota disponível, sem afirmar que um 27B está ativo."""
    if status is None:
        import bim_provedores
        status = bim_provedores.status()
    provedor, modelo = selecionar_rota_modelo(status=status)
    solicitado = modo()
    especial = _config('modelo_profundo') or MODELO_PROFUNDO_PADRAO
    profundo_ativo = solicitado == 'profundo' and provedor == 'ollama' and modelo == especial and bool(modelo)
    efetivo = 'profundo' if profundo_ativo else 'normal' if modelo else 'indisponível'
    if solicitado == 'profundo' and not profundo_ativo:
        motivo = 'provedor externo selecionado' if provedor != 'ollama' else 'modelo especializado indisponível'
        rotulo = 'Modo profundo solicitado; não ativo (' + motivo + ')'
    elif profundo_ativo:
        rotulo = 'Modo profundo · ' + modelo
    else:
        rotulo = 'Modo normal' if modelo else 'Modelo indisponível'
    return {'modo': solicitado, 'modo_efetivo': efetivo, 'provedor': provedor, 'modelo': modelo,
            'rotulo': rotulo, 'profundo_ativo': profundo_ativo}


def _fala_pronta(texto, palavra, tom='calmo'):
    vel, temp = TONS[tom]
    return {'fala': texto, 'palavra': palavra, 'tom': tom, 'velocidade': vel, 'temperatura': temp, 'imagens': [],
            'cartao': {'titulo': 'Modo', 'texto': texto[:120]}}


def trocar_modo(cmd):
    """Não troca o provedor implicitamente nem anuncia um modelo não disponível."""
    if cmd == 'entrar':
        import bim_provedores
        st = bim_provedores.status()
        if st.get('ativo', 'ollama') != 'ollama':
            return [_fala_pronta('O provedor selecionado é externo. Para usar o modo profundo local, selecione o Ollama primeiro.', 'MODELO', 'grave')]
        especial = _config('modelo_profundo') or MODELO_PROFUNDO_PADRAO
        if especial not in st.get('modelos_locais', []):
            return [_fala_pronta('O modelo especializado não está disponível no Ollama. Não alterei o modo.', 'MODELO', 'grave')]
        definir_modo(True)
        return [_fala_pronta('Modo profundo ligado. O modelo especializado está disponível para os próximos pedidos.', 'PROFUNDO', 'grave'),
                _fala_pronta('A duração depende do modelo e do computador. Para voltar, diga: sair do modo profundo.', 'SAIR', 'calmo')]
    if cmd == 'sair':
        definir_modo(False)
        return [_fala_pronta('Modo normal. Os próximos pedidos usarão o provedor e o modelo normal selecionados.', 'NORMAL', 'calmo')]
    d = descricao_modo()
    if d['profundo_ativo']:
        return [_fala_pronta('Estou no modo profundo, com o modelo especializado disponível. Para voltar, diga: sair do modo profundo.', 'PROFUNDO', 'calmo')]
    if d['modo'] == 'profundo':
        return [_fala_pronta('O modo profundo foi solicitado, mas não está ativo com a configuração atual.', 'MODELO', 'calmo')]
    if not d['modelo']:
        return [_fala_pronta('Estou no modo normal, mas nenhum modelo foi confirmado para a configuração atual.', 'MODELO', 'calmo')]
    return [_fala_pronta('Estou no modo normal, com o modelo selecionado. Para pensar fundo localmente, diga: modo profundo.', 'NORMAL', 'calmo')]


def placa():
    """O que está na placa de vídeo agora (Ollama /api/ps): nome e GB de cada modelo carregado."""
    try:
        return [{'nome': m['name'], 'gb': round(m.get('size_vram', 0) / 2 ** 30, 2)} for m in _get(OLLAMA + '/api/ps').get('models', [])]
    except Exception:
        return None


def _limpar_fala(s):
    s = re.sub(r'[*_#`>\[\]{}|~]', '', str(s or '')).strip()
    return re.sub(r'\s+', ' ', s)[:400]


def _palavra(s, fala=''):
    p = re.sub(r'[^\wÀ-ÿ?.!-]', '', str(s or '').split()[0] if str(s or '').split() else '').upper()[:24]
    if not p and fala:
        ps = [w for w in re.findall(r'[\wÀ-ÿ]+', fala) if len(w) > 4]
        p = (max(ps, key=len) if ps else (fala.split() or [''])[0]).upper()
    return p


def _texto_modelo(valor):
    return valor.strip() if isinstance(valor, str) else ''


def _conteudo_ollama(dado):
    if not isinstance(dado, dict):
        return ''
    mensagem = dado.get('message')
    return _texto_modelo(mensagem.get('content')) if isinstance(mensagem, dict) else ''


def _numero_metrica(dado, chave):
    valor = dado.get(chave) if isinstance(dado, dict) else None
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    # Limita valores absurdos, inclusive inteiros que não cabem em float.
    if not 0 <= valor <= 10 ** 18 or not math.isfinite(valor):
        return None
    return valor


def _medidas_modelo(dado, provedor, modelo, inicio):
    ns = _numero_metrica(dado, 'eval_duration')
    entrada = _numero_metrica(dado, 'prompt_eval_count')
    saida = _numero_metrica(dado, 'eval_count')
    carregar = _numero_metrica(dado, 'load_duration')
    return {'modelo': provedor + ' · ' + str(modelo), 'segundos': round(time.monotonic() - inicio, 2),
            'carregar_s': round(carregar / 1e9, 2) if carregar is not None else None,
            'tokens_entrada': entrada, 'tokens_saida': saida,
            'contexto_solicitado': CONTEXTO_OLLAMA if provedor == 'ollama' else None,
            'tokens_por_s': round(saida / (ns / 1e9), 1) if ns and saida is not None else None}


def selecionar_rota_modelo(modelo=None, status=None):
    """Captura provedor e modelo juntos, antes de registrar e executar o turno."""
    import bim_provedores
    st = status if status is not None else bim_provedores.status()
    provedor = st.get('ativo', 'ollama')
    escolhido = next((p.get('modelo') for p in st.get('provedores', [])
                     if p.get('ativo')), None)
    if provedor == 'ollama':
        if modelo:
            escolhido = modelo
        elif modo() == 'profundo':
            profundo = _config('modelo_profundo') or MODELO_PROFUNDO_PADRAO
            if profundo in st.get('modelos_locais', []):
                escolhido = profundo
    return provedor, escolhido


def _prazo_restante(prazo):
    restante = prazo - time.monotonic()
    if restante <= 0:
        raise TimeoutError('tempo disponível para geração esgotado')
    return restante


class RespostaLocalInvalida(RuntimeError):
    pass

def _gerar_local(corpo,prazo):
    restante=_prazo_restante(prazo)
    with generation_slot(min(30,restante)):
        q=urllib.request.Request(OLLAMA+'/api/chat',data=json.dumps(corpo).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(q,timeout=_prazo_restante(prazo)) as r:
            try: d=json.loads(r.read().decode('utf-8'))
            except (ValueError,UnicodeError): raise RespostaLocalInvalida('Resposta Ollama inválida') from None
    if not isinstance(d,dict): raise RespostaLocalInvalida('Envelope Ollama inválido')
    if d.get('done') is False or d.get('done_reason')=='length':
        raise RespostaLocalInvalida('Resposta Ollama truncada; não foi concluída')
    return d

def _falha_recuperavel(e):
    # Timeout/desconexão não prova que o servidor terminou a geração.
    return isinstance(e,RespostaLocalInvalida) or (isinstance(e,urllib.error.HTTPError) and e.code in (400,404,500))

def pensar(ouvido, historico=None, modelo=None, timeout=240, extra_sistema='', rota_modelo=None):
    """Recuperação limitada e exclusivamente local quando a rota selecionada é Ollama."""
    import bim_provedores
    inicio = time.monotonic()
    rota=rota_modelo if rota_modelo is not None else selecionar_rota_modelo(modelo)
    if rota[0]!='ollama' or not rota[1]:
        resultado = _pensar_modelo(ouvido,historico,timeout=timeout,extra_sistema=extra_sistema,rota_modelo=rota)
        resultado['tempo_maestro_s'] = round(time.monotonic()-inicio, 2)
        return resultado
    prazo=inicio+timeout
    atual=rota[1]; tentados=[]; total=0; candidatos=[atual]
    resultado=None
    for indice, nome in enumerate(candidatos):
        if indice>=3: break
        try: restante=_prazo_restante(prazo)
        except TimeoutError: break
        resultado=_pensar_modelo(ouvido,historico,timeout=restante,extra_sistema=extra_sistema,rota_modelo=('ollama',nome))
        tentados.append({'modelo':nome,'ok':bool(resultado.get('ok')),'erro':resultado.get('erro')})
        total+=resultado.get('tentativas_modelo',0)
        if resultado.get('ok') or not resultado.get('recuperavel'): break
        if indice==0:
            # Não selecionar embeddings, modelos de visão puros ou desconhecidos automaticamente.
            # Usa apenas alternativas de texto previamente conhecidas e instaladas.
            try:
                locais=bim_provedores._ollama_modelos()
            except Exception:
                # Não perder o diagnóstico original se a descoberta falhar.
                break
            candidatos.extend(n for n in ('gemma3:4b','llama3.1:8b','qwen2.5:latest','gemma4:latest')
                               if n!=atual and n in locais)
    if resultado is None:
        resultado = {'ok':False,'erro':'tempo disponível para geração esgotado'}
    resultado['tentativas_modelo']=total; resultado['modelos_tentados']=tentados
    resultado['tempo_maestro_s'] = round(time.monotonic()-inicio, 2)
    return resultado

def _pensar_modelo(ouvido, historico=None, modelo=None, timeout=240, extra_sistema='', rota_modelo=None):
    """ouvido = o que o doug falou (já transcrito por dentro). historico = [{'quem': 'doug'|'bim', 'fala': ...}].
    extra_sistema = instruções da habilidade escolhida (bim_habilidades.instrucoes), 18/11."""
    import bim_provedores
    provedor_ativo, modelo = rota_modelo if rota_modelo is not None else selecionar_rota_modelo(modelo)
    if not modelo:
        return {'ok': False, 'erro': 'nenhum modelo disponível para o provedor ' + provedor_ativo}
    msgs = [{'role': 'system', 'content': SISTEMA + (str(extra_sistema)[:3600] if extra_sistema else '')}]
    for h in (historico if isinstance(historico, list) else [])[-12:]:
        if not isinstance(h, dict) or h.get('quem') not in ('doug', 'bim') or not _texto_modelo(h.get('fala')):
            continue
        msgs.append({'role': 'user' if h['quem'] == 'doug' else 'assistant', 'content': h['fala'][:600]})
    msgs.append({'role': 'user', 'content': str(ouvido)[:1500]})
    corpo = {'model': modelo, 'messages': msgs, 'stream': False, 'format': ESQUEMA, 'keep_alive': '2m',
             'options': {'num_ctx': CONTEXTO_OLLAMA, 'temperature': 0.6, 'num_predict': 700}}
    if provedor_ativo == 'ollama':
        corpo.update(sem_pensar(modelo))
    # 22/11 (meu feedback da 5ª rodada): sem pensar o gemma4 ficou rápido (2 s) mas RASO ("Poderia ser mais específico?").
    # Com BIM_PENSAR=1 (ou "pensar_na_conversa": true no bim_config.json) a conversa principal volta a pensar, com folga
    # de tokens para o pensamento não comer a resposta. Só a conversa; conselho, tela e ações continuam sem pensar.
    if corpo.get('think') is False and _pensar_na_conversa():
        corpo['think'] = True
        corpo['options']['num_predict'] = 1800
    t0 = time.monotonic()
    prazo = t0 + timeout
    d = {}
    chamadas = 0
    erro_recuperacao = None
    recuperavel = True
    for tentativa in (1, 2):
        try:
            restante = _prazo_restante(prazo)
            chamadas += 1
            if provedor_ativo == 'ollama':
                d = _gerar_local(corpo,prazo)
                bruto = _conteudo_ollama(d)
            else:
                bruto = bim_provedores.conversar(corpo['messages'], provedor=provedor_ativo, modelo=modelo,
                                                  timeout=restante, formato=ESQUEMA,
                                                  num_predict=corpo['options']['num_predict'])
        except Exception as e:
            return {'ok': False, 'erro': 'o modelo não respondeu: ' + str(e)[:200], 'placa': placa(),
                    'tentativas_modelo': chamadas, 'recuperavel': provedor_ativo=='ollama' and _falha_recuperavel(e)}
        bruto = _texto_modelo(bruto)
        # 3ª rodada (16/11): às vezes o modelo devolvia {"falas": []} e o BIM ficava mudo. Uma 2ª tentativa com aviso.
        if tentativa == 1 and (not bruto or re.search(r'"falas"\s*:\s*\[\s*\]', bruto)):
            corpo['messages'] = msgs + [{'role': 'assistant', 'content': bruto},
                                        {'role': 'user', 'content': 'Você devolveu nenhuma fala. Responda ao que o Douglas disse com pelo menos uma fala.'}]
            corpo['options']['temperature'] = 0.8
            continue
        break
    try:
        # 3ª rodada com o gemma4 (16/11): às vezes vem com cercas ```json ou texto em volta -> pega só o objeto {...}
        limpo = re.sub(r'^```(?:json)?|```$', '', bruto.strip(), flags=re.M).strip()
        if not limpo.startswith('{') and '{' in limpo and '}' in limpo:
            limpo = limpo[limpo.index('{'):limpo.rindex('}') + 1]
        j = json.loads(limpo)
    except ValueError:
        j = None
        achadas = re.findall(r'"fala"\s*:\s*"([^"]{2,400})"', bruto)
        if achadas:                               # JSON quebrado mas com as falas dentro: pega cada uma com a palavra/tom/imagem dela
            pals = re.findall(r'"palavra"\s*:\s*"([^"]{0,40})"', bruto)
            tons = re.findall(r'"tom"\s*:\s*"([^"]{0,20})"', bruto)
            imgs = re.findall(r'"imagens"\s*:\s*"([^"]{2,160})"', bruto)
            j = {'falas': [{'fala': f, 'palavra': pals[k] if k < len(pals) else '', 'tom': tons[k] if k < len(tons) else 'calmo',
                            'imagens': [imgs[k]] if k < len(imgs) else []} for k, f in enumerate(achadas)]}
    if j is None and not bruto.lstrip().startswith(('{', '[', '```')):
        j = {'falas': [{'fala': s, 'palavra': '', 'tom': 'calmo', 'imagens': []}
                       for s in re.split(r'(?<=[.!?])\s+', _limpar_fala(bruto)) if s][:6]}
    if not isinstance(j, dict):
        j = {}
    falas = []
    for f in (j.get('falas') or [])[:8] if isinstance(j.get('falas'), list) else []:
        if not isinstance(f, dict):
            continue
        fala = _limpar_fala(_texto_modelo(f.get('fala')))
        if not fala:
            continue
        tom = str(f.get('tom') or 'calmo').lower().replace('ê', 'e')
        tom = tom if tom in TONS else 'calmo'
        vel, temp = TONS[tom]
        imagens = f.get('imagens')
        imgs = [re.sub(r'[^\w ,.-]', '', x)[:160] for x in imagens[:20] if isinstance(x, str) and x.strip()][:3] if isinstance(imagens, list) else []
        cart = f.get('cartao') if isinstance(f.get('cartao'), dict) else {}
        falas.append({'fala': fala, 'palavra': _palavra(f.get('palavra'), fala), 'tom': tom, 'velocidade': vel,
                      'temperatura': temp, 'imagens': imgs,
                      'cartao': {'titulo': _limpar_fala(_texto_modelo(cart.get('titulo')))[:40], 'texto': _limpar_fala(_texto_modelo(cart.get('texto')))[:120]}})
    if not falas:
        # último recurso (3ª rodada com o llama, 16/11: mesmo com o aviso ele devolveu lista vazia): pede texto simples,
        # sem o formato JSON, e corta em frases. O BIM nunca fica mudo.
        try:
            simples = {'model': modelo, 'stream': False, 'keep_alive': '2m', **({'think': False} if 'think' in corpo and provedor_ativo == 'ollama' else {}), 'options': {'num_ctx': CONTEXTO_OLLAMA, 'temperature': 0.7, 'num_predict': 160},
                       'messages': [{'role': 'system', 'content': msgs[0]['content'] +
                                     '\n\nFormato desta recuperação: responda em português, em texto simples, '
                                     'sem JSON nem markdown. Preserve as instruções e o contexto acima.'}] + msgs[1:]}
            restante = _prazo_restante(prazo)
            chamadas += 1
            if provedor_ativo == 'ollama':
                d = _gerar_local(simples,prazo)
                txt = _conteudo_ollama(d)
            else:
                txt = _texto_modelo(bim_provedores.conversar(simples['messages'], provedor=provedor_ativo, modelo=modelo,
                                                timeout=restante, num_predict=160))
            for s in ([] if txt.startswith(('{', '[', '```')) else re.split(r'(?<=[.!?])\s+', _limpar_fala(txt))[:4]):
                if s.strip() and re.search(r'[A-Za-zÀ-ÿ]{2}', s):
                    falas.append({'fala': s.strip(), 'palavra': _palavra('', s), 'tom': 'calmo', 'velocidade': TONS['calmo'][0],
                                  'temperatura': TONS['calmo'][1], 'imagens': [], 'cartao': {'titulo': '', 'texto': ''}})
        except Exception as e:
            erro_recuperacao = str(e)[:200]
            recuperavel = _falha_recuperavel(e)
    return {'ok': bool(falas), 'falas': falas, 'palavra_do_usuario': _palavra(_texto_modelo(j.get('palavra_do_usuario')), str(ouvido)),
            'medidas': _medidas_modelo(d, provedor_ativo, modelo, t0),
            'tentativas_modelo': chamadas, 'recuperavel': not falas and recuperavel,
            'placa': placa(), 'erro': None if falas else ('falha na recuperação: ' + erro_recuperacao if erro_recuperacao else 'o modelo não devolveu nenhuma fala')}
