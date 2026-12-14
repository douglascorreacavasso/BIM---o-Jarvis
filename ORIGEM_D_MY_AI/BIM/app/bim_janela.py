# -*- coding: utf-8 -*-
"""bim_janela.py — a JANELA do programa BIM (Claude, 16/11/2026; doug: "tem que ser um programa do Windows, não um site").

Janela nativa do Windows (pywebview + WebView2), em TELA CHEIA, com título e identidade próprios na barra de tarefas,
sem barra de endereço e sem abas — o mesmo jeito que o HIPNO·LAB já usa (e cuja venv tem o pywebview).
O bim_programa.py abre esta janela com o Python da venv do HIPNO·LAB e espera ela fechar para desligar tudo.
Microfone: a janela libera o microfone para a página sozinha (sem perguntar a cada vez).
Uso: pythonw.exe bim_janela.py <url>
"""
import os
import sys
import threading

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8470/conversa_orbital/index.html'
DADOS = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'BIM', 'janela_20261213')


class ControlesJanela:
    """Controles nativos usados pelos três botões visíveis da tela do BIM."""
    def __init__(self):
        self.janela = None
        self.maximizada = True

    def _depois(self, metodo):
        # A chamada chega pelo fio JavaScript do WebView2. Operar a janela nesse
        # mesmo fio pode bloquear o WebView; agenda a operação nativa e retorna já.
        threading.Timer(0.08, metodo).start()

    def minimizar(self):
        if self.janela:
            self._depois(self.janela.minimize)
        return {'ok': True}

    def maximizar(self):
        if not self.janela:
            return {'ok': False}
        if self.maximizada:
            self._depois(self.janela.restore)
        else:
            self._depois(self.janela.maximize)
        self.maximizada = not self.maximizada
        return {'ok': True, 'maximizada': self.maximizada}

    def fechar(self):
        if self.janela:
            self._depois(self.janela.destroy)
        return {'ok': True}


def main():
    import webview
    os.makedirs(DADOS, exist_ok=True)
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Douglas.BIM')
    except Exception:
        pass
    # microfone e câmera liberados para a página do BIM (WebView2 pergunta por padrão)
    os.environ.setdefault('WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS', '--use-fake-ui-for-media-stream --autoplay-policy=no-user-gesture-required')
    controles = ControlesJanela()
    controles.janela = webview.create_window(
        'BIM', URL, maximized=True, background_color='#04061a', text_select=False,
        js_api=controles
    )
    icone = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'bim.ico')
    try:
        webview.start(private_mode=False, storage_path=DADOS, icon=icone if os.path.exists(icone) else None)
    except TypeError:
        webview.start(private_mode=False, storage_path=DADOS)


if __name__ == '__main__':
    main()
    os._exit(0)
