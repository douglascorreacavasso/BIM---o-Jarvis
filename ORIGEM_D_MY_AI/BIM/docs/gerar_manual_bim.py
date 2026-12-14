# -*- coding: utf-8 -*-
r"""Gera o MANUAL_DO_BIM.docx (manual curto em documento; padrão do doug de 01/12/2026: cada programa tem tour de balões + um manualzinho).
Rodar com o Python do projeto: ...\.venv\Scripts\python.exe -X utf8 gerar_manual_bim.py
Grava em BIM\docs\MANUAL_DO_BIM.docx e copia para E:\PROJETOS\BIM - o Jarvis\MANUAL_DO_BIM.docx. Só o que existe de verdade; "ainda não" diz o que falta."""
import os
import shutil

import docx
from docx.shared import Pt, Inches

AQUI = os.path.dirname(os.path.abspath(__file__))
DESTINOS = [os.path.join(AQUI, 'MANUAL_DO_BIM.docx'), r'E:\PROJETOS\BIM - o Jarvis\MANUAL_DO_BIM.docx']


def main():
    d = docx.Document()
    st = d.styles['Normal']
    st.font.name = 'Calibri'
    st.font.size = Pt(11.5)
    d.add_heading('Manual do BIM (o seu Jarvis)', 0)
    d.add_paragraph('Manual curto, em português simples. Atualizado em 06/12/2026. O mesmo conteúdo aparece, passo a passo, no TOUR da própria tela: escreva ou diga "tour", ou aperte F1.')

    d.add_heading('1. O que é', 1)
    d.add_paragraph('O BIM é o seu assistente por voz. Roda só no seu computador, com os seus modelos (nada vai para a internet). Ele conversa, faz perguntas para ajudar você a pensar, '
                    'cria imagens para ilustrar, anota, agenda lembretes, lê arquivos, olha a sua tela quando você pede e acompanha o desenvolvimento dos programas. '
                    'Não tem botões: você fala e ele escuta o tempo todo.')

    d.add_heading('2. Como abrir', 1)
    for t in ('Abra o programa do BIM (atalho BIM em E:\\PROJETOS\\BIM - o Jarvis\\PROGRAMA, ou o arquivo BIM_abrir.bat dentro da pasta bat do BIM).',
              'Espere a faixa de cima dizer "ouvindo…" (o ouvido e a voz levam um pouco para ligar).',
              'Fale normalmente. Para parar a fala dele, fale por cima ou aperte Esc.'):
        d.add_paragraph(t, style='List Number')

    d.add_heading('2b. A tela da conversa (Conversa orbital) e a esfera', 1)
    for x in ('A tela principal é a Conversa orbital: no meio a esfera e a conversa; à esquerda o menu, a pesquisa e a árvore de projetos e conversas; à direita as abas THREADS (o que o gerente e o executor estão fazendo) e CONTEXTO (memória em uso e modelo).',
              'Você escreve na caixa de baixo (Enter envia, Shift+Enter pula linha) ou toca no microfone e fala uma frase. Tudo passa pelo mesmo caminho: o que vale para a voz vale para o texto.',
              'A esfera é a esfera Prisma que você escolheu (arquivo esfera-ia-prism.html). Parada: o BIM espera, núcleo recolhido. Escuta: núcleo acende de leve. Pensando: quatro véus de luz dançam. Falando: raios saem do centro a cada sílaba, com a amplitude real da voz. Depois da primeira mensagem ela fica menor, no topo da conversa, e continua reagindo.',
              'O BIM fala sozinho (sem você pedir) em dois casos: lembrete da agenda quando a hora chega, e o resumo do desenvolvimento a cada poucas horas (bim_config.json, gerente.aviso_horas). Nunca interrompe uma conversa.'):
        d.add_paragraph(x, style='List Bullet')

    d.add_heading('3. Tour guiado (balões que apontam cada parte da tela)', 1)
    d.add_paragraph('Diga "tour", "como eu uso o BIM?" ou "me ensina a usar", ou aperte F1. Aparecem 14 balões, um por parte da tela (esfera, estado, caixa de texto, microfone, nova conversa, árvore, pesquisa, threads, contexto...), com uma seta que aponta para ela. O BIM lê cada balão com a voz dele '
                    'e avança sozinho depois de alguns segundos. Durante o tour fale ou escreva: "próximo", "voltar", "repete", "espera" (para o avanço automático), "continua" ou "sair do tour". '
                    'Com o teclado (fora da caixa de texto): seta direita, seta esquerda, R para repetir; Esc sai em qualquer lugar.')

    d.add_heading('4. O que você pode pedir', 1)
    t = d.add_table(rows=1, cols=2)
    t.style = 'Light Grid Accent 1'
    t.rows[0].cells[0].text = 'Você fala'
    t.rows[0].cells[1].text = 'O que acontece'
    linhas = [
        ('Bom dia / qualquer assunto', 'Ele conversa e faz perguntas. A palavra mais importante da fala se forma no cone; as imagens aparecem nas laterais.'),
        ('modo profundo  /  sair do modo profundo', 'Troca para um modelo maior e mais lento (pensa mais fundo) e volta ao rápido. Ele sempre abre no modo normal.'),
        ('que horas são?', 'Diz a hora e o dia.'),
        ('anota que falta bateria', 'Guarda a anotação no caderno do BIM (notas_e_lembretes.md). Pergunta "posso?" antes.'),
        ('me lembra amanhã às 9 de comprar bateria', 'Agenda um lembrete. Entende hoje, amanhã, dia da semana, "dia 10", "daqui a 2 horas", "meio-dia", "à noite". Pergunta "posso?" antes.'),
        ('me lembra toda segunda às 8 de fazer backup', 'Lembrete que se repete: todo dia, dias úteis ou toda <dia da semana>.'),
        ('o que eu tenho na agenda?', 'Diz os próximos lembretes.'),
        ('adia meia hora', 'Soneca do último lembrete que ele falou (15 minutos, 2 horas...).'),
        ('cancela o lembrete da bateria', 'Apaga o lembrete (pergunta "posso?" antes).'),
        ('lê o arquivo relatório de vendas', 'Lê texto, PDF, Word ou Excel nas pastas Downloads, Documentos, Área de Trabalho, Relatórios ou workspace, e responde com o que está no arquivo.'),
        ('lista os arquivos da pasta downloads', 'Diz os mais recentes.'),
        ('cria um arquivo chamado lista de tarefas', 'Cria um arquivo NOVO na pasta workspace do BIM (nunca sobrescreve). Pergunta "posso?" antes.'),
        ('roda o script soma', 'Roda um .py da pasta workspace por no máximo 30 segundos. Recusa script que apaga, usa rede ou chama o sistema. Pergunta "posso?" antes.'),
        ('olha a minha tela', 'Tira uma foto da tela, descreve com o modelo de visão local e não guarda a foto. Pergunta "posso?" antes.'),
        ('muda a cor do fundo para azul escuro  /  desfaz', 'O BIM ajusta a própria tela (letras, cores, esconder ou mostrar partes). "volta a tela como era" desfaz tudo.'),
        ('faz a tarefa: organiza a pasta de relatórios', 'Põe uma tarefa maior na fila do AGENTE do BIM (pergunta "posso?"). Ele faz sozinho, com o modelo local, quando a placa está livre: explora, escreve na pasta da tarefa, roda e testa. Programa seu só recebe PROPOSTA, nunca é alterado. O que travar vai para o PARA_O_CLAUDE.'),
        ('como está a tarefa?', 'Diz quantas tarefas estão na fila, o que terminou e o que travou.'),
        ('tour', 'Abre o tour guiado.'),
    ]
    for a, b in linhas:
        c = t.add_row().cells
        c[0].text, c[1].text = a, b
    for row in t.rows:
        row.cells[0].width = Inches(2.4)
        row.cells[1].width = Inches(4.1)

    d.add_heading('5. Segurança: ele sempre pergunta', 1)
    for x in ('Antes de criar arquivo, anotar, apagar lembrete, agendar, rodar script ou olhar a tela, o BIM diz o que vai fazer e pergunta "posso?". Só o seu "sim" falado executa.',
              '"Não", outro assunto ou 2 minutos de silêncio cancelam. "Sim, mas..." não vale como sim.',
              'Um "sim" dito cedo demais (menos de 2 segundos depois da pergunta) ou a própria pergunta do BIM ouvida de volta pelo microfone são ignorados.',
              'Cada plano, resposta e execução fica registrado em E:\\NERAEL_GEP\\bim_auditoria\\acoes_AAAAMM.jsonl.',
              'A revisão do script é por palavras e NÃO é garantia: se não confia no script, rode você mesmo.'):
        d.add_paragraph(x, style='List Bullet')

    d.add_heading('6. O que o BIM ainda não faz', 1)
    for x in ('Câmera e microfone além da conversa: ele recusa, porque você não autorizou.',
              'Avisar lembrete com o programa fechado: o aviso só toca com o BIM aberto (precisa do seu aval para criar uma tarefa agendada no Windows).',
              'Ler a tela pela árvore de acessibilidade (texto exato dos controles): precisa do seu aval para instalar a biblioteca.',
              'A tela ainda não está 100% igual à do vídeo 488 (espera o feedback do tester).',
              'Ele não faz parte do cérebro do Nerael: o BIM é um sistema à parte, com modelos locais.'):
        d.add_paragraph(x, style='List Bullet')

    d.add_heading('7. Onde ficam as coisas', 1)
    for x in ('Programa: D:\\PROGRAMAS\\MY_AI\\07_APLICATIVOS_PROTOTIPOS_E_TESTES\\BIM (atalho em E:\\PROJETOS\\BIM - o Jarvis\\PROGRAMA).',
              'Anotações e lembretes: workspace\\notas_e_lembretes.md e workspace\\agenda_do_bim.json.',
              'Configuração dos modelos: bat\\bim_config.json (fala = gemma4; modo profundo = 27B sem censura).',
              'Estado e histórico: E:\\PROJETOS\\BIM - o Jarvis\\ESTADO.md e ...\\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\\15NOV_bim\\CONTINUIDADE_BIM.md.'):
        d.add_paragraph(x, style='List Bullet')

    d.add_heading('8. Se algo der errado', 1)
    for x in ('A faixa de cima diz "ligando…" por muito tempo: o Ollama, o ouvido ou a voz não subiram. Feche e abra o BIM de novo.',
              'Ele não entende uma frase: fale devagar e curto, uma coisa por vez.',
              'Uma ação não foi feita: diga o pedido de novo e responda "sim" depois da pergunta.',
              'Quer rever como usar: diga "tour".'):
        d.add_paragraph(x, style='List Bullet')
    for dest in DESTINOS:
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            d.save(dest)
            print('salvo', dest)
        except OSError as e:
            print('não salvei', dest, e)


if __name__ == '__main__':
    main()
