# -*- coding: utf-8 -*-
"""bim_midias.py — o BANCO DE MÍDIAS do BIM, com tags, ligado ao grafo (Claude, 02/12/2026).

Pedido do doug (02/12, validação do BIM): "as imagens são relacionadas ao que ele vai falando, que tem no banco de
imagens dele e vinculadas a isso: o banco conecta a imagem a tais palavras, termos, tags; conforme vai falando, isso vai
sendo puxado, realimentando o grafo multimodal". Antes de hoje o BIM NÃO tinha banco: ele só CRIAVA imagens (SD-Turbo).

De onde vêm as mídias (só leitura, nada é copiado):
- o acervo dos vídeos do Facebook que o doug baixou (VIDEOS_FACEBOOK_CSS): para cada vídeo analisado há
  VÍDEO (mp4), ÁUDIO (a trilha do mesmo mp4), IMAGEM (print do quadro) e TEXTO (transcrição + texto lido na tela + descrição).
  As TAGS saem desses textos (palavras com peso pela frequência, sem palavras vazias).
O índice fica em workspace\\midias_bim.sqlite (refeito com `python bim_midias.py --indexar`).

buscar(termos) -> mídias cujas tags batem com os termos que o BIM está falando (palavra inteira vale mais; raiz de 5
letras vale menos: "verdade"/"verdadeiro").
registrar(termos, midias, ep) -> grava no grafo do BIM (bim_gep, E:\\NERAEL_GEP\\bim.gep.sqlite ou BIM_GEP nos testes):
nó da mídia (camada 'midias') + aresta palavra→mídia ('exemplo_de') com usos+1 a cada vez que a mídia foi puxada.
"""
import glob
import json
import math
import os
import re
import sqlite3
import sys
import threading
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
ACERVO = os.environ.get('BIM_ACERVO', r'C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\VIDEOS_FACEBOOK_CSS')
BANCO = os.environ.get('BIM_MIDIAS', os.path.join(RAIZ, 'workspace', 'midias_bim.sqlite'))
_TRAVA = threading.RLock()

STOP = set('''a o e é de da do das dos em no na nos nas um uma uns umas que se por para pra pro com sem ao aos à às
como mais mas ou eu tu ele ela nós eles elas me te lhe isso isto aquilo esse essa este esta aquele aquela meu minha
teu tua seu sua seus suas já não nao sim tá ta ai aí lá cá ser ter vai vou foi faz fazer quero pode então entao tipo
coisa bem muito pouco também tambem só so ainda agora aqui ali onde quando qual quem porque você voce vocês voces
sobre está estão estou era são sao tem têm nesse nessa neste nesta desse dessa deste desta pelo pela num numa até
depois antes fbreels reels reelsvideo reelsfb reelsviral viral views reactions shares video vídeo the and you that
this with for your are was have not but all can just like get they what out from his her him its our will one
senhor gente cara vamos vai então assim aqui dele dela deles isso essa esse muito todo toda todos todas mesmo cada
outro outra outros outras sempre nunca tudo nada algo alguém ninguém vez vezes dia hoje ontem amanhã'''.split())


def _sem_acento(s):
    return unicodedata.normalize('NFKD', str(s or '')).encode('ascii', 'ignore').decode().lower()


def termos_de(texto, maximo=40):
    """Palavras do texto, sem acento, sem palavras vazias, >= 3 letras, na ordem e sem repetir."""
    out, vistos = [], set()
    for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", str(texto or '')):
        n = _sem_acento(w)
        if n in _stop_n() or n in vistos:
            continue
        vistos.add(n)
        out.append(n)
        if len(out) >= maximo:
            break
    return out


_STOP_N = None


def _stop_n():
    global _STOP_N
    if _STOP_N is None:
        _STOP_N = {_sem_acento(s) for s in STOP}
    return _STOP_N


def _contar(texto):
    c = {}
    for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", str(texto or '')):
        n = _sem_acento(w)
        if n in _stop_n():
            continue
        c[n] = c.get(n, 0) + 1
    return c


def _ler(p):
    for enc in ('utf-8', 'cp1252'):
        try:
            with open(p, encoding=enc) as f:
                return json.load(f)
        except (UnicodeDecodeError, ValueError):
            continue
    return None


def _abrir():
    os.makedirs(os.path.dirname(BANCO), exist_ok=True)
    c = sqlite3.connect(BANCO, check_same_thread=False, timeout=10)
    c.executescript('''CREATE TABLE IF NOT EXISTS midias(id TEXT PRIMARY KEY, titulo TEXT, autor TEXT, texto TEXT,
                         imagem TEXT, video TEXT, duracao REAL, tags TEXT, origem TEXT);
                       CREATE TABLE IF NOT EXISTS tags(tag TEXT, raiz TEXT, midia TEXT, peso REAL);
                       CREATE INDEX IF NOT EXISTS i_tag ON tags(tag);
                       CREATE INDEX IF NOT EXISTS i_raiz ON tags(raiz);''')
    return c


def indexar():
    """Lê o acervo (só leitura) e refaz o índice de mídias e tags."""
    with _TRAVA:
        c = _abrir()
        c.execute('DELETE FROM midias')
        c.execute('DELETE FROM tags')
        n = 0
        for arq in sorted(glob.glob(os.path.join(ACERVO, 'analise', '*.json'))):
            d = _ler(arq)
            if not isinstance(d, dict) or not d.get('id'):
                continue
            mid = str(d['id'])
            img = os.path.join(ACERVO, 'prints', mid + '.jpg')
            if not os.path.exists(img):
                cand = glob.glob(os.path.join(ACERVO, 'prints', mid + '_*.jpg'))
                img = cand[0] if cand else ''
            video = d.get('arquivo') or ''
            if video and not os.path.exists(video):
                cand = glob.glob(os.path.join(ACERVO, 'videos', mid + '_*.mp4'))
                video = cand[0] if cand else ''
            ocr = d.get('ocr') or ''
            if isinstance(ocr, str):
                ocr = ' '.join(re.findall(r"'txt': '([^']*)'", ocr)) or ocr
            elif isinstance(ocr, list):
                ocr = ' '.join(str(x.get('txt', '')) for x in ocr if isinstance(x, dict))
            transc = str(d.get('transcricao') or '')
            titulo = re.sub(r'^.*?\|\s*', '', str(d.get('titulo') or '')).strip() or str(d.get('autor') or '')
            texto = (transc + ' ' + ocr + ' ' + str(d.get('descricao') or '')).strip()
            cont = _contar(texto + ' ' + titulo)
            if not cont or not (img or video):
                continue
            tot = sum(cont.values())
            # peso: frequência relativa com teto (uma palavra repetida 40 vezes não esmaga as outras)
            top = sorted(cont.items(), key=lambda kv: -kv[1])[:60]
            for t, k in top:
                c.execute('INSERT INTO tags VALUES(?,?,?,?)', (t, t[:5], mid, round(min(1.0, 0.25 + math.log1p(k) / math.log1p(max(4, tot / 20))), 3)))
            try:
                dur = float(d.get('duracao') or 0)
            except ValueError:
                dur = 0.0
            c.execute('INSERT OR REPLACE INTO midias VALUES(?,?,?,?,?,?,?,?,?)',
                      (mid, titulo[:120], str(d.get('autor') or '')[:80], texto[:1500], img, video, dur,
                       ' '.join(t for t, _ in top[:12]), 'videos_facebook'))
            n += 1
        c.commit()
        r = {'ok': True, 'midias': n, 'tags': c.execute('SELECT COUNT(*) FROM tags').fetchone()[0], 'banco': BANCO}
        c.close()
        return r


def _con():
    if not os.path.exists(BANCO):
        indexar()
    return _abrir()


def buscar(termos, k=8, evitar=()):
    """Mídias do banco que batem com os termos (lista de palavras ou texto). Devolve [{id, titulo, imagem, video,
    texto, tags, bateu, nota}] com as tags que bateram (é isso que a tela mostra e o grafo grava)."""
    if isinstance(termos, str):
        termos = termos_de(termos)
    termos = [t for t in (_sem_acento(x) for x in termos or []) if len(t) >= 3 and t not in _stop_n()][:24]
    if not termos:
        return []
    with _TRAVA:
        c = _con()
        pont, bateu = {}, {}
        for i, t in enumerate(termos):
            fator = 1.0 / (1 + i * 0.08)                    # o termo dito primeiro pesa um pouco mais
            for mid, peso in c.execute('SELECT midia, peso FROM tags WHERE tag=?', (t,)):
                pont[mid] = pont.get(mid, 0) + peso * fator
                bateu.setdefault(mid, []).append(t)
            if len(t) >= 6:
                for mid, peso, tag in c.execute('SELECT midia, peso, tag FROM tags WHERE raiz=? AND tag!=?', (t[:5], t)):
                    pont[mid] = pont.get(mid, 0) + 0.45 * peso * fator
                    if t not in bateu.setdefault(mid, []):
                        bateu[mid].append(t)
        for mid in evitar or ():
            pont.pop(mid, None)
        melhores = sorted(pont.items(), key=lambda kv: -kv[1])[:k]
        out = []
        for mid, nota in melhores:
            r = c.execute('SELECT id, titulo, autor, texto, imagem, video, duracao, tags FROM midias WHERE id=?', (mid,)).fetchone()
            if not r:
                continue
            out.append({'id': r[0], 'titulo': r[1], 'autor': r[2], 'texto': (r[3] or '')[:220], 'tem_imagem': bool(r[4]),
                        'tem_video': bool(r[5]), 'duracao': r[6], 'tags': (r[7] or '').split(), 'bateu': bateu.get(mid, []),
                        'nota': round(nota, 3)})
        c.close()
        return out


def arquivo(mid, tipo):
    """Caminho do arquivo da mídia (imagem ou video) — só do banco, nunca um caminho vindo de fora."""
    with _TRAVA:
        c = _con()
        r = c.execute('SELECT imagem, video FROM midias WHERE id=?', (str(mid),)).fetchone()
        c.close()
    if not r:
        return None
    p = r[0] if tipo == 'imagem' else r[1]
    return p if p and os.path.isfile(p) else None


def registrar(midias, ep=None, caminho=None):
    """Realimenta o grafo: cada mídia puxada vira nó (camada 'midias') e cada termo que a puxou ganha a aresta
    palavra→mídia ('exemplo_de'), com usos+1 por vez. Devolve as ligações gravadas (a tela desenha essas)."""
    if AQUI not in sys.path:
        sys.path.insert(0, AQUI)
    import bim_gep
    ligs = []

    def fazer():
        with bim_gep._TRAVA:
            g = bim_gep.abrir(caminho)
            with g.lote():
                for m in midias or []:
                    rot = ('mídia: ' + (m.get('titulo') or m['id']))[:120]
                    nid = g.no('midia_' + re.sub(r'[^a-z0-9_]', '', str(m['id']).lower())[:100], rot, tipo='arquivo', camada='midias',
                               fatos={'banco': 'midias_bim', 'id': m['id'], 'tags': m.get('tags', [])[:12]})
                    for t in (m.get('bateu') or [])[:6]:
                        pid = g.no('p_' + bim_gep._norm(t)[:118], t, tipo='palavra', camada='termos_midia')
                        a = g.aresta(pid, nid, 'exemplo_de', 0.3)
                        g.con.execute("UPDATE gep_arestas SET usos=usos+1, ultimo_uso=datetime('now') WHERE id=?", (a,))
                        ligs.append({'de': pid, 'para': nid, 'termo': t, 'midia': m['id']})
                if ep:
                    try:
                        r = g.con.execute('SELECT nos FROM gep_episodios WHERE id=?', (ep,)).fetchone()
                        if r:
                            nos = json.loads(r[0])
                            novos = [x['para'] for x in ligs if x['para'] not in nos]
                            if novos:
                                g.con.execute('UPDATE gep_episodios SET nos=? WHERE id=?', (json.dumps(nos + list(dict.fromkeys(novos))), ep))
                    except Exception:
                        pass
            return {'ok': True, 'ligacoes': ligs}
    return bim_gep._com_retentativa(fazer)


def vizinhos(termos, por_termo=8, caminho=None):
    """Só leitura do grafo do BIM: os nós das palavras ditas e os vizinhos REAIS de cada uma (arestas mais usadas).
    É isto que a tela do círculo desenha durante a fala (nada de linha inventada)."""
    if AQUI not in sys.path:
        sys.path.insert(0, AQUI)
    import bim_gep
    ids = list(dict.fromkeys('bim:p_' + bim_gep._norm(t)[:118] for t in termos or [] if t))[:40]

    def fazer():
        with bim_gep._TRAVA:
            c = bim_gep.abrir(caminho).con
            nos, ares = {}, []
            for i in ids:
                r = c.execute('SELECT id, texto, tipo, camada FROM gep_nos WHERE id=?', (i,)).fetchone()
                if not r:
                    continue
                nos[r[0]] = {'id': r[0], 'texto': r[1], 'tipo': r[2], 'camada': r[3], 'dito': True}
                for de, para, tipo, usos, peso in c.execute(
                        'SELECT de, para, tipo, usos, peso FROM gep_arestas WHERE de=? OR para=? ORDER BY usos DESC, peso DESC LIMIT ?',
                        (i, i, por_termo)):
                    ares.append({'de': de, 'para': para, 'tipo': tipo, 'usos': usos, 'peso': round(peso, 3)})
            falta = {x for a in ares for x in (a['de'], a['para'])} - set(nos)
            if falta:
                q = ','.join('?' * len(falta))
                for r in c.execute(f'SELECT id, texto, tipo, camada FROM gep_nos WHERE id IN ({q})', tuple(falta)):
                    nos[r[0]] = {'id': r[0], 'texto': r[1], 'tipo': r[2], 'camada': r[3], 'dito': False}
            return {'ok': True, 'nos': list(nos.values()), 'arestas': ares}
    return bim_gep._com_retentativa(fazer)


def stats():
    with _TRAVA:
        c = _con()
        r = {'midias': c.execute('SELECT COUNT(*) FROM midias').fetchone()[0],
             'tags': c.execute('SELECT COUNT(DISTINCT tag) FROM tags').fetchone()[0],
             'com_video': c.execute("SELECT COUNT(*) FROM midias WHERE video!=''").fetchone()[0],
             'com_imagem': c.execute("SELECT COUNT(*) FROM midias WHERE imagem!=''").fetchone()[0]}
        c.close()
    r['ok'] = True
    return r


if __name__ == '__main__':
    if '--indexar' in sys.argv:
        print(json.dumps(indexar(), ensure_ascii=False))
    print(json.dumps(stats(), ensure_ascii=False))
    if len(sys.argv) > 1 and not sys.argv[-1].startswith('--'):
        for m in buscar(sys.argv[-1], 5):
            print(m['nota'], m['bateu'], m['titulo'][:60])
