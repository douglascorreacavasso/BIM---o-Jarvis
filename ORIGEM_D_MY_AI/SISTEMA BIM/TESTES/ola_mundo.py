import sys
import time
from tkinter import *

# Criar uma janela de Tkinter
janela = Tk()
janela.title("Ola Mundo!")
janela.geometry("400x300")

# Criar um label com o texto "Ola mundo!"
label = Label(janela, text="Ola mundo!", font=("Arial", 20), fg="red")
label.pack()

# Criar um botão para fechar a janela
def sair():
    janela.destroy()

button = Button(janela, text="Fechar", command=sair)
button.pack()

# Exibir a janela
janela.mainloop()