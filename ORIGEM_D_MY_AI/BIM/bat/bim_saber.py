# -*- coding: utf-8 -*-
r"""bim_saber.py — o que o BIM SABE de si e o que ele PROCURA (Claude, 07/12/2026).

Teste do doug (07/12, mensagem): "ele não consegue saber sobre a própria tela dele, nem sobre editar a própria tela dele, nem
pesquisar esses dados ... e ele erra nas respostas". Teste real com o gemma4 no mesmo dia confirmou: "o que tem na sua tela?" virou
"interface puramente textual"; "pesquisa na internet" virou "não tenho acesso"; "quanto é 17 vezes 23?" ficou sem o número;
"o que você sabe fazer?" ficou vago. Este módulo responde essas coisas por CÓDIGO (sem inventar):
  1. minha tela      -> descrição real da conversa orbital (as mesmas partes do passo a passo) + os ajustes que o doug pediu;
  2. capacidades     -> a lista do que o BIM faz de verdade hoje;
  3. contas          -> conta exata (sem modelo): "quanto é 17 vezes 23", "15% de 300", "raiz de 144";
  4. pesquisa na internet -> Wikipédia (API pública, português e depois inglês) + resposta instantânea do DuckDuckGo; só leitura;
  5. pesquisa nos dados   -> memória do BIM, caderno de notas, caixa do Claude, conversas do Claude e as memórias do projeto.
As pesquisas devolvem um CONTEXTO com as fontes; quem fala é o modelo, com a ordem de usar só o que foi achado.
`contexto_fixo()` vai em toda conversa: o modelo sabe que tela tem e o que sabe fazer (não inventa "sou só texto")."""
import ast
import glob
import json
import math
import operator
import os
import re
import time
import urllib.parse
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
BIM = os.path.dirname(AQUI)

# ------------------------------------------------------------------ 1. a própria tela
PARTES_DA_TELA = [   # (palavras que o doug usa, o que é) — mesma ordem e texto do passo a passo (conversa_orbital/orbital_tour.js)
    (('esfera', 'bolinha', 'bola', 'orbe', 'círculo', 'circulo', 'luz'),
     'A esfera no meio mostra o que eu estou fazendo. Parada, eu espero. Quando escuto, o núcleo acende de leve. Quando penso, quatro '
     'véus de luz dançam. Quando falo, raios saem do centro a cada sílaba. Depois da primeira mensagem ela fica menor, no topo da conversa. '
     'É a esfera prisma da Gemini, a versão final que você escolheu.'),
    (('estado', 'ponto verde', 'ligando', 'repouso'),
     'No canto de cima, à direita, eu digo em palavras o que estou fazendo: ouvindo, pensando, falando ou em repouso.'),
    (('caixa', 'escrever', 'digitar', 'entrada', 'enviar', 'seta'),
     'Embaixo fica a caixa de escrever. Você escreve e aperta Enter ou a seta; Shift mais Enter pula de linha. O texto passa pelo mesmo caminho da voz.'),
    (('microfone', 'falar', 'voz', 'nota musical'),
     'O botão do microfone, ao lado da caixa de escrever: você toca, fala uma frase e o texto entra sozinho.'),
    (('nova conversa', 'mais', 'novo'),
     'No menu da esquerda, Nova conversa começa uma conversa em branco; a anterior fica guardada.'),
    (('árvore', 'arvore', 'projetos', 'menu', 'esquerda', 'lateral'),
     'O menu da esquerda tem Nova conversa, a pesquisa dentro da conversa e a árvore real dos projetos e das conversas.'),
    (('pesquisar nesta', 'lupa', 'buscar'),
     'A caixa Pesquisar nesta conversa, no menu da esquerda, procura palavras na conversa que está na tela.'),
    (('threads', 'direita', 'painel', 'atividades', 'fila'),
     'O painel da direita mostra as atividades de verdade do meu gerente e do executor: em andamento, aguardando uma decisão sua e concluídas.'),
    (('contexto', 'memória da conversa', 'tokens', 'modelo'),
     'Na aba Contexto, no painel da direita, você vê quanto da memória desta conversa está em uso e qual modelo eu estou usando.'),
    (('a+', 'letra maior', 'texto maior', 'letra'),
     'O botão A mais, no canto de cima, aumenta a letra. Você também pode me pedir: aumenta as letras da conversa.'),
]
_SOBRE_TELA = re.compile(r'\b(sua|tua|essa|esta|nesta|nessa|desta|dessa)\s+tela\b|\btela\s+(do|dele|sua)\s*(bim)?\b|'
                         r'\bna\s+tela\b.{0,40}\?|\bo que (é|e|significa)\b.{0,40}\b(esfera|bolinha|bola|orbe|painel|threads|microfone)\b|'
                         r'\bpara que serve\b.{0,50}\b(esfera|bolinha|bola|orbe|botão|botao|painel|menu|aba|microfone|caixa|threads|contexto)\b', re.I)
_ESFERA_AGORA = re.compile(r'\b(sua|tua|a)\s+(esfera|bolinha|orbe)\b|\b(cor|tema|tamanho)\s+(d[aeo]\s+)?(sua\s+)?(esfera|bolinha|orbe)\b', re.I)
_NOMES_TEMA = {'prism': 'prisma, com várias cores', 'neonspectrum': 'espectro neon', 'original': 'original, azul', 'supernova': 'supernova, quente',
               'aurora': 'aurora, verde e azul', 'crimson': 'carmim, vermelho escuro'}


def estado_da_esfera():
    try:
        import bim_tela
        p = bim_tela.estado().get('parametros') or {}
    except Exception:
        p = {}
    if p.get('mostrar_esfera') is False:
        return 'Agora a minha esfera está escondida. Diga mostra a esfera para ela voltar.'
    tam = float(p.get('tamanho_da_esfera', 1))
    tt = 'no tamanho normal' if abs(tam - 1) < .05 else ('%d%% %s que o normal' % (round(abs(tam - 1) * 100), 'maior' if tam > 1 else 'menor'))
    return 'Agora a minha esfera está no tema %s, %s.' % (_NOMES_TEMA.get(p.get('tema_da_esfera') or 'prism', p.get('tema_da_esfera')), tt)


_PERGUNTA = re.compile(r'\?\s*$|^\s*(o que|que|como|qual|quais|para que|pra que|onde|me (explica|descreve|fala))\b', re.I)
_MINHA_TELA = re.compile(r'\b(minha|meu)\s+(tela|monitor|computador|pc)\b', re.I)


def e_pergunta_sobre_tela(texto):
    t = str(texto or '').strip()
    return bool(t) and len(t) < 300 and not _MINHA_TELA.search(t) and bool(_SOBRE_TELA.search(t) or _ESFERA_AGORA.search(t)) \
        and bool(_PERGUNTA.search(t))


def descrever_tela(texto=''):
    """-> lista de frases (cada uma vira uma fala). Uma parte citada: fala só dela. Senão: a tela inteira em 4 frases."""
    t = str(texto or '').lower()
    if _ESFERA_AGORA.search(t) and re.search(r'\b(cor|tema|tamanho|agora|atual|como est)', t):
        return [estado_da_esfera()]
    achadas = [d for pals, d in PARTES_DA_TELA if any(re.search(r'\b%s\b' % re.escape(p), t) for p in pals)]
    if achadas and not re.search(r'\b(tudo|inteira|toda)\b', t):
        frases = achadas[:2]
    else:
        frases = ['Minha tela é a conversa orbital: a esfera de luz no meio, o menu de projetos e conversas à esquerda, '
                  'o painel de atividades à direita e a caixa de escrever com o microfone embaixo.',
                  PARTES_DA_TELA[0][1].split('. ')[0] + '.',
                  'Você pode me pedir para mudar a tela: deixar a esfera maior ou menor, trocar o tema da esfera, mudar a cor do fundo ou aumentar as letras. Se não gostar, diga desfaz.',
                  'Para ver cada parte com balões, diga tour.']
    try:
        import bim_tela
        st = bim_tela.estado()
        if st.get('quantos'):
            frases.append('Hoje a tela tem %d ajuste%s seu%s; o último foi: %s.' % (st['quantos'], '' if st['quantos'] == 1 else 's',
                                                                                  '' if st['quantos'] == 1 else 's', st.get('ultimo') or ''))
    except Exception:
        pass
    return frases


# ------------------------------------------------------------------ 2. capacidades
_CAPACIDADES = re.compile(r'\bo que (voc[eê]|tu)\s+(sabe|consegue|pode|faz)\b|\b(quais|que) (s[aã]o )?(as )?suas (fun[cç][oõ]es|capacidades|habilidades)\b|'
                          r'\bo que d[aá] (pra|para) (fazer|pedir)\b|\bcomo (voc[eê] )?(pode|consegue) me ajudar\b', re.I)
CAPACIDADES = [
    'Eu converso com você por voz ou texto e faço perguntas para ajudar a pensar.',
    'Na minha tela: explico cada parte e mudo o que você pedir, como o tamanho e o tema da esfera, a cor do fundo e o tamanho das letras.',
    'No computador, sempre perguntando posso antes: anoto no caderno, crio arquivo, leio arquivo, listo pasta, rodo script seguro, olho a sua tela e ponho tarefa grande na fila do agente.',
    'Agenda: me lembra amanhã às 9, o que eu tenho na agenda, adia meia hora.',
    'Pesquiso na internet, pela Wikipédia e pelo DuckDuckGo, e procuro nos seus dados: memória do BIM, caderno, caixa do Claude, conversas do Claude e as memórias dos projetos.',
    'Faço contas exatas, digo a hora e a data, mando mensagem para o Claude pela caixa e trago a resposta.',
]


def e_pergunta_de_capacidades(texto):
    t = str(texto or '')
    return len(t) < 200 and bool(_CAPACIDADES.search(t))


# ------------------------------------------------------------------ 3. contas exatas
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow,
        ast.Mod: operator.mod, ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos}
_PALAVRAS_OP = [(r'\bdividido (por|pelo|pela)\b', '/'), (r'\bvezes\b|\bmultiplicado (por|pelo)\b|(?<=\d)\s*[x×]\s*(?=\d)', '*'),
                (r'\bmais\b', '+'), (r'\bmenos\b', '-'), (r'\belevado (a|ao)\b|\bna pot[eê]ncia\b', '**'), (r'÷', '/')]
_NUMEROS = {'zero': 0, 'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'três': 3, 'tres': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7,
            'oito': 8, 'nove': 9, 'dez': 10, 'onze': 11, 'doze': 12, 'treze': 13, 'quatorze': 14, 'catorze': 14, 'quinze': 15,
            'dezesseis': 16, 'dezessete': 17, 'dezoito': 18, 'dezenove': 19, 'vinte': 20, 'trinta': 30, 'quarenta': 40, 'cinquenta': 50,
            'sessenta': 60, 'setenta': 70, 'oitenta': 80, 'noventa': 90, 'cem': 100, 'mil': 1000}
_CONTA = re.compile(r'\b(quanto (é|e|da|dá|fica)|calcula|calcule|qual (é|e) o resultado|resultado de|conta|raiz (quadrada )?de)\b|^\s*[\d(][\d\s.,()+\-*/x×÷^%]+[\d)]\s*\??\s*$', re.I)


def _avaliar(no):
    if isinstance(no, ast.Expression):
        return _avaliar(no.body)
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)) and not isinstance(no.value, bool):
        return no.value
    if isinstance(no, ast.BinOp) and type(no.op) in _OPS:
        a, b = _avaliar(no.left), _avaliar(no.right)
        if isinstance(no.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6):
            raise ValueError('potência grande demais')
        return _OPS[type(no.op)](a, b)
    if isinstance(no, ast.UnaryOp) and type(no.op) in _OPS:
        return _OPS[type(no.op)](_avaliar(no.operand))
    raise ValueError('conta não suportada')


def _num_br(x):
    if isinstance(x, float) and x.is_integer():
        x = int(x)
    if isinstance(x, int):
        return '{:,}'.format(x).replace(',', '.')
    s = ('%.6f' % x).rstrip('0').rstrip('.')
    ip, _, dp = s.partition('.')
    return '{:,}'.format(int(ip)).replace(',', '.') + (',' + dp if dp else '') if ip.lstrip('-').isdigit() else s


def conta(texto):
    """-> frase com o resultado, ou None se não for uma conta que dá para fazer com certeza."""
    t = str(texto or '').lower().strip()
    if not _CONTA.search(t) or len(t) > 160:
        return None
    m = re.search(r'(\d+(?:[.,]\d+)?)\s*(%|por cento)\s*de\s*(\d+(?:[.,]\d+)?)', t)
    if m:
        a, b = float(m.group(1).replace(',', '.')), float(m.group(3).replace(',', '.'))
        return '%s%% de %s é %s.' % (_num_br(a), _num_br(b), _num_br(round(a * b / 100, 6)))
    m = re.search(r'raiz (quadrada )?de\s*(\d+(?:[.,]\d+)?)', t)
    if m:
        v = float(m.group(2).replace(',', '.'))
        return 'A raiz quadrada de %s é %s.' % (_num_br(v), _num_br(round(math.sqrt(v), 6)))
    e = re.sub(r'^.*?\b(quanto (é|e|da|dá|fica)|calcula|calcule|qual (é|e) o resultado de|resultado de|conta)\b', '', t)
    for p, n in _NUMEROS.items():
        e = re.sub(r'\b%s\b' % p, str(n), e)
    e = re.sub(r'(\d)\.(\d{3})\b', r'\1\2', e)        # 1.000 -> 1000
    e = e.replace(',', '.')
    for rx, op in _PALAVRAS_OP:
        e = re.sub(rx, ' %s ' % op, e)
    e = e.replace('^', '**').strip(' ?.!')
    if not re.fullmatch(r'[\d\s.+\-*/()%]+', e) or not re.search(r'\d\s*[-+*/%]', e):
        return None
    try:
        v = _avaliar(ast.parse(e, mode='eval'))
    except (ValueError, SyntaxError, ZeroDivisionError, TypeError, OverflowError):
        return None
    leg = re.sub(r'\s+', ' ', e).replace('**', ' elevado a ').replace('*', ' vezes ').replace('/', ' dividido por ').replace('+', ' mais ').replace(' - ', ' menos ')
    return '%s dá %s.' % (re.sub(r'\s+', ' ', leg).strip().capitalize(), _num_br(round(v, 6) if isinstance(v, float) else v))


# ------------------------------------------------------------------ 4. pesquisa na internet (só leitura, APIs públicas)
_WEB = re.compile(r'\b(pesquis\w*|procur\w*|busc\w*|ach\w*|ve[jr]a?)\b.{0,25}\b(na |pela )?(internet|web|google|online|wikip[eé]dia|rede)\b|'
                  r'\b(o que|que) (a )?(internet|wikip[eé]dia) (diz|fala)\b|\bpesquisa (sobre|o que [eé]|quem [eé])\b', re.I)
_AGENTE = 'BIM-assistente-local/1.0 (uso pessoal)'


def e_pesquisa_web(texto):
    t = str(texto or '')
    return len(t) < 300 and bool(_WEB.search(t))


def _assunto(texto):
    t = str(texto)
    if re.search(r'\b(internet|web|google|online|wikip[eé]dia)\b', t, re.I):
        t = re.sub(r'^.*?\b(internet|web|google|online|wikip[eé]dia)\b', '', t, count=1, flags=re.I)
    t = re.sub(r'\b(pesquis\w*|procur\w*|busc\w*)\b', ' ', t, flags=re.I)
    lixo = re.compile(r'^\s*(,|:|-|sobre|o que (é|e|são|sao)|quem (é|e|foi)|a respeito de|pra mim|para mim|na|no|pela|pelo|'
                      r'de|da|do|a|o|as|os|um|uma)\b\s*', re.I)
    for _ in range(6):
        t2 = lixo.sub('', t.strip())
        if t2 == t.strip():
            break
        t = t2
    return re.sub(r'\s+', ' ', t).strip(' ?.!,:;') or str(texto)


def _get_json(url, tempo=12):
    rq = urllib.request.Request(url, headers={'User-Agent': _AGENTE, 'Accept': 'application/json'})
    with urllib.request.urlopen(rq, timeout=tempo) as r:
        return json.loads(r.read().decode('utf-8', 'replace'))


def _extratos(base, lingua, titulos):
    k = _get_json(base + urllib.parse.urlencode({'action': 'query', 'prop': 'extracts', 'exintro': 1, 'explaintext': 1, 'exchars': 900,
                                                 'titles': '|'.join(titulos), 'format': 'json', 'utf8': 1, 'redirects': 1}))
    out = []
    for pg in ((k.get('query') or {}).get('pages') or {}).values():
        tx = re.sub(r'\s+', ' ', pg.get('extract') or '').strip()
        if tx and not re.search(r'pode referir-se a|may refer to', tx[:200], re.I):
            out.append({'fonte': 'Wikipédia (%s): %s' % (lingua, pg.get('title')),
                        'url': 'https://%s.wikipedia.org/wiki/%s' % (lingua, urllib.parse.quote(pg.get('title', '').replace(' ', '_'))),
                        'titulo': pg.get('title', ''), 'texto': tx[:900]})
    return out


def _wikipedia(assunto, lingua='pt', n=3):
    base = 'https://%s.wikipedia.org/w/api.php?' % lingua
    out = _extratos(base, lingua, [assunto])                     # o artigo com o nome exato (ex.: "Santos Dumont")
    if out:
        return out[:1]
    j = _get_json(base + urllib.parse.urlencode({'action': 'query', 'list': 'search', 'srsearch': assunto, 'format': 'json', 'utf8': 1, 'srlimit': n}))
    titulos = [x['title'] for x in (j.get('query') or {}).get('search', [])][:n]
    if not titulos:
        return []
    termos = [w for w in re.findall(r'[a-zà-ÿ0-9\-]{3,}', assunto.lower())]
    achados = _extratos(base, lingua, titulos)
    # fica só o que fala do assunto: o título ou o começo do texto tem de ter a maioria das palavras do assunto
    bons = [a for a in achados if termos and sum(1 for t in termos if t in (a['titulo'] + ' ' + a['texto'][:300]).lower()) >= max(1, (len(termos) + 1) // 2)]
    return bons


def _duckduckgo(assunto):
    j = _get_json('https://api.duckduckgo.com/?' + urllib.parse.urlencode({'q': assunto, 'format': 'json', 'no_html': 1, 'skip_disambig': 1}))
    out = []
    if j.get('AbstractText'):
        out.append({'fonte': 'DuckDuckGo: ' + (j.get('AbstractSource') or 'resumo'), 'url': j.get('AbstractURL') or '', 'texto': j['AbstractText'][:900]})
    if j.get('Answer'):
        out.append({'fonte': 'DuckDuckGo: resposta', 'url': '', 'texto': str(j['Answer'])[:400]})
    for r in (j.get('RelatedTopics') or [])[:3]:
        if isinstance(r, dict) and r.get('Text'):
            out.append({'fonte': 'DuckDuckGo: ' + re.split(r'\s[-–]\s|,', r['Text'])[0][:60], 'url': r.get('FirstURL') or '', 'texto': r['Text'][:300]})
    return out


_CACHE = {}


def pesquisar_web(texto):
    """-> {'assunto', 'achados': [{fonte,url,texto}], 'erros': [...]}. Falha de rede nunca derruba a conversa."""
    assunto = _assunto(texto)[:120]
    c = _CACHE.get(assunto.lower())
    if c and time.time() - c[0] < 600 and c[1]['achados']:
        return c[1]
    r = _pesquisar_web(assunto)
    _CACHE[assunto.lower()] = (time.time(), r)
    return r


def _pesquisar_web(assunto):
    achados, erros = [], []
    for nome, f in (('wikipedia_pt', lambda: _wikipedia(assunto, 'pt')), ('duckduckgo', lambda: _duckduckgo(assunto)),
                    ('wikipedia_en', lambda: _wikipedia(assunto, 'en'))):
        if nome == 'wikipedia_en' and len(achados) >= 2:
            break
        try:
            achados += f()
        except Exception as e:  # noqa: BLE001
            erros.append('%s: %s' % (nome, str(e)[:80]))
    return {'assunto': assunto, 'achados': achados[:5], 'erros': erros}


# ------------------------------------------------------------------ 5. pesquisa nos dados do doug (só leitura, local)
_DADOS = re.compile(r'\b(procur\w*|pesquis\w*|busc\w*|ach\w*)\b.{0,30}\b(mem[oó]rias?|dados|anota[cç][oõ]es|notas|caderno|conversas?|hist[oó]rico|arquivos)\b|'
                    r'\bo que (eu )?(te )?(falei|disse|contei|pedi)\b.{0,40}\b(sobre|da|do|de)\b|\bvoc[eê] (lembra|se lembra|sabe) (o que|do que|da|do|de)\b', re.I)
_PARADAS = set('a o as os um uma uns umas de da do das dos em na no nas nos por para pra com sem que e é ou se sobre isso esse essa '
               'eu você voce me te meu minha seu sua procura procure pesquisa pesquise busca busque acha ache nas nos suas seus memória '
               'memórias memoria memorias dados notas caderno conversa conversas histórico arquivos falei disse contei pedi lembra sabe '
               'o que quê qual quando onde como'.split())


def e_pesquisa_dados(texto):
    t = str(texto or '')
    return len(t) < 300 and bool(_DADOS.search(t))


def _termos(texto):
    return [w for w in re.findall(r'[a-zà-ÿ0-9\-]{3,}', str(texto).lower()) if w not in _PARADAS][:8]


def _pontua(txt, termos):
    b = txt.lower()
    return sum(b.count(t) for t in termos) + 3 * sum(1 for t in termos if t in b)


def _trecho(txt, termos, tam=320):
    b = txt.lower()
    pos = min([b.find(t) for t in termos if b.find(t) >= 0] or [0])
    ini = max(0, pos - 80)
    return re.sub(r'\s+', ' ', txt[ini:ini + tam]).strip()


def _fontes_locais():
    """(nome, caminho) de cada lugar onde ficam os dados do doug."""
    esc = os.environ.get('BIM_ACOES_ESCRITA') or os.path.join(BIM, 'workspace')
    yield 'caderno do BIM', os.path.join(esc, 'notas_e_lembretes.md')
    yield 'caixa do Claude', os.path.join(esc, 'claude_caixa', 'MENSAGENS_PARA_O_CLAUDE.md')
    mem = os.environ.get('BIM_MEMORIAS_PROJETO') or r'C:\Users\Douglas\.claude\projects\C--Users-Douglas-Downloads-ARCH-NEURAL-3D-MNLS-v3\memory'
    for f in sorted(glob.glob(os.path.join(mem, '*.md')))[:400]:
        yield 'memória do projeto: ' + os.path.basename(f)[:-3], f
    conv = os.environ.get('BIM_CONVERSAS') or r'C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\CONVERSAS_DO_CLAUDE\conversas'
    for f in sorted(glob.glob(os.path.join(conv, '*.md')), key=lambda x: -os.path.getmtime(x))[:300]:
        yield 'conversa do Claude: ' + os.path.basename(f)[:-3][:60], f


def pesquisar_dados(texto, k=5):
    """-> {'termos', 'achados': [{fonte, texto}]} dos dados locais do doug (nada sai do computador)."""
    termos = _termos(texto)
    if not termos:
        return {'termos': [], 'achados': []}
    cands = []
    for nome, f in _fontes_locais():
        try:
            if os.path.getsize(f) > 3_000_000:
                continue
            with open(f, 'r', encoding='utf-8', errors='replace') as fh:
                txt = fh.read()
        except OSError:
            continue
        p = _pontua(txt[:400000], termos)
        if p >= 3 * min(2, len(termos)):
            cands.append((p, nome, _trecho(txt, termos)))
    try:                                     # turnos antigos da conversa com o BIM (bim_memoria)
        import bim_memoria
        for t in bim_memoria.lembrar(' '.join(termos), k=3, fora_dos_ultimos=0):
            cands.append((50, 'conversa com o BIM em %s' % t.get('quando', ''), ('Você: %s / BIM: %s' % (t.get('doug', ''), t.get('bim', '')))[:320]))
    except Exception:
        pass
    cands.sort(key=lambda x: -x[0])
    return {'termos': termos, 'achados': [{'fonte': n, 'texto': tr} for _, n, tr in cands[:k]]}


def _frases(txt, n=2):
    partes = re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ú0-9])', re.sub(r'\s*\([^)]{0,120}\)', '', txt).strip())
    return ' '.join(partes[:n]).strip()


def falas_da_pesquisa_web(r):
    """frases ditas pelo BIM a partir do que achou (sem modelo, sem inventar)."""
    a = r.get('achados') or []
    if not a:
        er = ' '.join(r.get('erros') or [])
        motivo = (' A Wikipédia pediu para esperar um pouco antes de novas buscas.' if '429' in er else
                  ' A internet não respondeu.' if len(r.get('erros') or []) >= 2 else '')
        return ['Não achei nada confiável sobre %s na Wikipédia nem no DuckDuckGo.%s Quer que eu procure nos seus dados?' % (r.get('assunto', 'isso'), motivo)]
    f1 = a[0]
    quem = 'Segundo a Wikipédia' if f1['fonte'].startswith('Wikipédia') else 'Segundo o DuckDuckGo'
    out = ['%s: %s' % (quem, _frases(f1['texto'], 2))]
    if len(a) > 1:
        out.append('Achei também: %s.' % '; '.join(x['fonte'].split(': ', 1)[-1] for x in a[1:3]))
    return out


def contexto_de(achados, origem):
    """bloco para o modelo responder SÓ com o que foi achado, citando a fonte."""
    if not achados:
        return ('PESQUISA (%s): nada foi encontrado. Diga isso ao Douglas com honestidade, em uma frase, e sugira outra forma de '
                'perguntar. Não invente.' % origem)
    L = ['PESQUISA (%s). Responda ao Douglas SÓ com base nestes trechos, em até 3 frases faladas, e diga de onde veio '
         '(ex.: "segundo a Wikipédia"). Se os trechos não responderem, diga que não achou. Não invente nada.' % origem]
    for i, a in enumerate(achados, 1):
        L.append('[%d] %s: %s' % (i, a['fonte'], a['texto']))
    return '\n'.join(L)[:6500]


# ------------------------------------------------------------------ contexto fixo de toda conversa
def contexto_fixo():
    return ('SOBRE VOCÊ (verdade, não invente outra): você é o BIM, assistente local do Douglas, com voz e TELA. Sua tela é a '
            'conversa orbital: uma esfera de luz no meio (prisma da Gemini) que reage quando você escuta, pensa e fala; menu de '
            'projetos e conversas à esquerda; painel de atividades (threads) e contexto à direita; caixa de escrever e microfone '
            'embaixo. O Douglas pode pedir para você mudar a tela (esfera, fundo, letras) e você muda. Você pesquisa na internet '
            '(Wikipédia e DuckDuckGo) e nos dados dele quando ele pede. Hoje é %s. Se não souber algo, diga que não sabe.\n'
            % time.strftime('%d/%m/%Y'))
