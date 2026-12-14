# -*- coding: utf-8 -*-
r"""bim_tour.py — comandos de VOZ do tour guiado do BIM (Claude, 01/12/2026).

Padrão novo do doug (01/12) para todos os programas: tour de balões que apontam cada parte da tela + manual curto em documento.
No BIM não há botões: o tour abre dizendo "tour" (ou "como eu uso o BIM?", "me ensina a usar") ou apertando F1, e navega falando
"próximo", "voltar", "repete", "espera", "sair do tour". A tela (js\bim_tour.js + js\tour_guiado_v1.js) desenha os balões; aqui o CÓDIGO só
entende o comando (nunca o modelo), e só aceita "próximo/voltar/..." quando a tela avisa que o tour está ativo, para não sequestrar a conversa.
"""
import re
import unicodedata


def _n(t):
    t = unicodedata.normalize('NFD', str(t or '').lower())
    return re.sub(r'[^a-z0-9]+', ' ', ''.join(c for c in t if unicodedata.category(c) != 'Mn')).strip()


_INICIAR = re.compile(r'^(?:bim |jarvis )?(?:(?:abre|abra|inicia|inicie|comeca|comece|quero|faz|faca|mostra|mostre|me da|me de|bora fazer|vamos fazer) )?(?:o |um |meu )?'
                      r'(?:tour|passeio guiado|primeiros passos|manual)(?: do bim| guiado| da tela| de uso)?$'
                      r'|\b(?:me ensina|me ensine) a usar\b|\bcomo (?:eu )?(?:uso|usa|mexo|mexer|usar) (?:o bim|a tela|isso|isso aqui|esse programa|este programa)\b'
                      r'|\bcomo (?:o bim |a tela |isso )?funciona(?: o bim| a tela| isso)?$|\bme explica a tela\b|\bexplica (?:a tela|o bim)\b')
_ATIVOS = [
    ('sair', re.compile(r'^(?:sair|fechar|fecha|encerrar|encerra|terminar|termina|para|pare|chega)(?: do| o)? ?(?:tour|passeio)?$|^sair do tour$|^(?:fecha|fechar|pare|para) o tour$')),
    ('continuar', re.compile(r'^(?:continuar|continua|retomar|retoma|pode continuar)(?: o tour)?$')),
    ('pausar', re.compile(r'^(?:espera|esperar|aguarda|pausa|pausar|fica ai|fica aqui|calma|um momento|so um momento)$')),
    ('proximo', re.compile(r'^(?:proximo|proxima|proximo passo|avanca|avancar|segue|seguinte|pode seguir|vai|vamos|em frente|passa)$')),
    ('voltar', re.compile(r'^(?:voltar|volta|volte|anterior|passo anterior|volta um passo|voltar um passo|pra tras|para tras)$')),
    ('repetir', re.compile(r'^(?:repete|repita|repetir|de novo|mais uma vez|nao entendi|fala de novo|diz de novo)$')),
]
FALA_INICIO = ''     # a própria tela fala o 1º balão; nada a dizer aqui


def interpretar(texto, ativo=False):
    """-> None (não é comando de tour) ou {'tour': 'iniciar'|'proximo'|'voltar'|'repetir'|'pausar'|'continuar'|'sair', 'falas': []}.
    'iniciar' vale sempre; os demais só com `ativo` (a tela diz que o tour está aberto). Texto longo (mais de 8 palavras) nunca é comando."""
    t = _n(texto)
    if not t or len(t.split()) > 8:
        return None
    if ativo:
        for nome, rx in _ATIVOS:
            if rx.match(t):
                return {'tour': nome, 'falas': []}
    if _INICIAR.search(t):
        return {'tour': 'repetir' if ativo else 'iniciar', 'falas': []}
    return None
