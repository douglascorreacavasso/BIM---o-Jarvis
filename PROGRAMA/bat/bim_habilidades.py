# -*- coding: utf-8 -*-
r"""bim_habilidades.py — HABILIDADES do BIM por voz (Claude, 18/11/2026).

Pedido do doug: tudo o que veio dos vídeos do Facebook sobre agentes, habilidades e skills tem de estar no BIM.
Não é coisa nova: o BIM já tinha 12 agentes especialistas em `BIM\agentes\<id>\` (system prompt + documentos/ para
consulta), só que a conversa por voz (bim_maestro) não usava nenhum. Este módulo LIGA esses agentes na conversa,
no jeito das skills dos vídeos:
- vídeos 1 e 5 (SKILL.md da Anthropic/OpenAI/Google; skills mais instaladas): cada habilidade tem um nome e uma frase
  de "quando usar"; só a habilidade escolhida carrega as instruções completas (economiza contexto, cabe na placa).
- vídeo 441 (padrão simples de agente): decisões possíveis definidas (a lista abaixo) e o código executa.
- vídeo 326 (OpenClaw / ClawHub) e 467 (segundo cérebro): a escolha aprende com o uso — o grafo GEP sugere o especialista
  que já deu certo para aquelas palavras (bim_gep.sugerir, saldo >= 2 de notas do doug) e vence a escolha por palavras.
- conselho de agentes (vídeos 480/483) fica em bim_conselho.py.
As instruções vêm dos arquivos dos agentes (autoria: pacote do BIM V2), lidos em pedaços de até 64 KB (leitura paginada).
"""
import os
import re

import bim_gep

AGENTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'agentes')
# id da pasta -> (nome falado, quando usar, palavras que chamam)
CATALOGO = {
    'python': ('Python', 'escrever, corrigir ou explicar código Python, scripts e automações',
               'python script código programa função erro bug automatizar automação pip venv'),
    'js': ('JavaScript', 'sites, páginas, JavaScript, TypeScript, HTML e CSS',
           'javascript typescript site página html css react node navegador botão tela'),
    'excel': ('Excel', 'planilhas, fórmulas do Excel, tabelas, gráficos e análise de dados',
              'excel planilha fórmula tabela coluna célula gráfico procv soma dados'),
    'word': ('Word', 'documentos do Word, relatórios, cartas e textos formatados',
             'word documento relatório carta texto formatar docx contrato currículo'),
    'games': ('Jogos', 'criar ou melhorar jogos: mecânica, fase, personagem, física de jogo',
              'jogo game fase personagem nível pontuação inimigo phaser unity'),
    'animacao-blender': ('Blender', 'animação, câmera, física e render no Blender',
                         'blender animação animar 3d render câmera keyframe modelo cena'),
    'formula-geometrica': ('Fórmulas visuais', 'transformar fórmulas matemáticas em imagens e animações',
                           'fórmula equação matemática geometria curva gráfico função fractal espiral'),
    'video': ('Vídeo', 'editar, cortar, juntar ou gerar vídeos',
              'vídeo video editar cortar juntar legenda ffmpeg clipe filmar'),
    'validador-visual': ('Olho crítico', 'avaliar se uma imagem, tela ou design ficou bom',
                         'imagem foto design visual avaliar ficou bonito feio cor layout'),
    'revisor-qualidade': ('Revisor', 'revisar um trabalho procurando falhas antes de entregar',
                          'revisar revisão conferir falha erro qualidade testar teste'),
    'orquestrador-geral': ('Orquestrador', 'dividir um pedido grande em partes e decidir quem faz cada uma',
                           'projeto plano planejar organizar dividir etapas tarefa grande'),
    'self-trainer': ('Treinador', 'treinar e melhorar o próprio BIM com os acertos e erros',
                     'treinar treino aprender melhorar evoluir'),
}
_LIMITE_INSTR = 1600


def _ler(caminho, maximo=64 * 1024):
    """Leitura paginada: só o primeiro pedaço do arquivo (os prompts têm < 11 KB; nada grande entra na RAM)."""
    try:
        with open(caminho, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read(maximo)
    except OSError:
        return ''


def _prompt(aid):
    d = os.path.join(AGENTES, aid)
    try:
        nomes = sorted(f for f in os.listdir(d) if f.lower().startswith('system_prompt') and f.endswith('.md'))
    except OSError:
        return ''
    t = _ler(os.path.join(d, nomes[0])) if nomes else ''
    return t if t.strip() else _ler(os.path.join(d, 'README.md'))      # games: prompt vazio, usa o README do pacote


def _secoes(texto, quais=('identidade', 'princ', 'regras', 'fluxo', 'como construir')):
    """Pega as seções que dizem QUEM é e COMO trabalha (não as de formato de resposta escrita: aqui a saída é voz)."""
    partes = re.split(r'(?m)^##\s+', texto)
    out = []
    for p in partes[1:]:
        titulo = p.split('\n', 1)[0].lower()
        if any(q in titulo for q in quais):
            corpo = re.sub(r'```.*?```', '', p.split('\n', 1)[1] if '\n' in p else '', flags=re.S)
            out.append(re.sub(r'[ \t]+', ' ', re.sub(r'\n{2,}', '\n', corpo)).strip())
    return '\n'.join(out)[:_LIMITE_INSTR]


def _tokens(t):
    return set(re.findall(r'[a-zà-ÿ0-9]{3,}', str(t or '').lower()))


def lista():
    """Catálogo curto (nome + quando usar) das habilidades que existem de verdade no disco."""
    return [{'id': k, 'nome': v[0], 'quando': v[1]} for k, v in CATALOGO.items() if os.path.isdir(os.path.join(AGENTES, k))]


def escolher(texto):
    """Qual habilidade usar para o que o doug disse. 1º o que o grafo já aprendeu com as notas dele; 2º as palavras.
    Devolve {'id', 'nome', 'por'} ou None (conversa comum, sem especialista)."""
    try:
        s = bim_gep.sugerir(texto)
        esp = (s or {}).get('especialista')
        esp = {bim_gep._norm(k)[:100]: k for k in CATALOGO}.get(esp, esp)   # o grafo guarda o id normalizado
        if esp in CATALOGO:
            return {'id': esp, 'nome': CATALOGO[esp][0], 'por': 'grafo (saldo %s)' % s.get('saldo')}
    except Exception:
        pass
    tk = _tokens(texto)
    melhor, pontos = None, 0
    for k, (nome, quando, chaves) in CATALOGO.items():
        p = len(tk & _tokens(chaves)) * 2 + len(tk & _tokens(nome))
        if p > pontos and os.path.isdir(os.path.join(AGENTES, k)):
            melhor, pontos = k, p
    if melhor and pontos >= 2:
        return {'id': melhor, 'nome': CATALOGO[melhor][0], 'por': 'palavras (%d)' % pontos}
    return None


def _consulta(aid, texto, maximo=700):
    """Do documentos/ do agente, o trecho que mais tem a ver com o pedido (consulta simples por palavras, sem modelo)."""
    d = os.path.join(AGENTES, aid, 'documentos')
    tk = _tokens(texto)
    melhor, pts = '', 0
    try:
        arqs = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(('.md', '.txt'))][:40]
    except OSError:
        return ''
    for a in arqs:
        for bloco in re.split(r'\n\s*\n', _ler(a)):
            p = len(tk & _tokens(bloco))
            if p > pts:
                melhor, pts = bloco.strip(), p
    return melhor[:maximo] if pts >= 2 else ''


def instrucoes(hab, texto=''):
    """Texto que entra no sistema do maestro quando a habilidade é escolhida."""
    if not hab or hab.get('id') not in CATALOGO:
        return ''
    aid = hab['id']
    nucleo = _secoes(_prompt(aid))
    extra = _consulta(aid, texto)
    if not nucleo and not extra:
        return ''
    s = ('\n\nHABILIDADE ATIVA: %s (%s). Use o jeito de trabalhar deste especialista do BIM, mas continue respondendo '
         'por VOZ no formato JSON pedido, em frases curtas; código ou passo a passo longo vira um resumo no cartão e o Douglas pede o detalhe.\n'
         % (CATALOGO[aid][0], CATALOGO[aid][1]))
    if nucleo:
        s += 'Como o especialista trabalha:\n' + nucleo + '\n'
    if extra:
        s += 'Trecho da base do especialista que tem a ver com o pedido:\n' + extra + '\n'
    return s[:2600]          # bancada A22 (18/11): o word passava de 2.600 e o maestro cortava no meio
