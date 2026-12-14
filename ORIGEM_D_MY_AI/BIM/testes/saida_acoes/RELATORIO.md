# Ações pela voz do BIM: teste com o modelo de verdade

Gerado por `testes\teste_acoes.py` em 29/11/2026 06:52. Modelo: **gemma4:latest**. Acertos: **9 de 9**.

Certo = escolheu o arquivo certo E a resposta falada traz o dado do arquivo (gabarito à parte).

| Pedido | Arquivo certo | Fala certa | Segundos | O que o BIM disse |
| --- | --- | --- | --- | --- |
| Que horas são? | sim | sim | 0.0 | São 6 horas e 50 minutos de domingo, 29 de novembro. |
| Lê o arquivo relatório de vendas e me diz o total vendido. | sim | sim | 22.23 | Li o arquivo relatório de vendas novembro.txt. O total vendido foi de 18.450 reais. |
| Abre a lista de compras do robô. Quantos servos eu preciso? | sim | sim | 20.37 | Eu li o arquivo lista de compras do robo.md. A lista indica que o senhor precisa de 2 servos MG90S. |
| Lista os arquivos da pasta downloads. | sim | sim | 22.19 | Os mais recentes em downloads são: lista de compras do robo, relatorio de vendas novembro. |
| Lê o arquivo gastos do mês em documentos. Quanto é a luz? | sim | sim | 12.28 | Eu li o arquivo gastos do mes.csv. O valor da luz é de 230. |
| Resume o documento contrato de aluguel, em documentos. Que dia vence? | sim | sim | 21.17 | Eu li o arquivo contrato de aluguel.docx. O vencimento é todo dia 10. |
| Abre a planilha estoque da oficina, em documentos. Quantos rolamentos tem? | sim | sim | 20.4 | Eu li o arquivo estoque da oficina.xlsx. O arquivo mostra seis unidades de rolamento 608. |
| Lê o arquivo receita de bolo de cenoura. | sim | sim | 8.92 | Não achei nenhum arquivo com esse nome em downloads. Diga o nome de outro jeito ou a pasta. |
| Lista os arquivos da área de trabalho. | sim | sim | 0.6 | Não encontrei a pasta area de trabalho neste computador. |

## Ações que escrevem ou rodam (com o "sim" falado): **10 de 10**

| Pedido | Respostas faladas | O que o BIM perguntou | O que fez depois | O que se espera | Certo |
| --- | --- | --- | --- | --- | --- |
| Cria um arquivo chamado lista de tarefas com três tarefas da oficina. | sim | Vou criar o arquivo lista de tarefas.txt no workspace do BIM, com 3 linhas. Posso? Diga sim ou não. | Criei o arquivo lista de tarefas.txt no workspace do BIM. | criou 1 arquivo "lista de tarefas..." só depois do sim | sim |
| Anota que eu preciso comprar dois servos amanhã. | pode sim | Vou anotar no meu caderno: comprar dois servos. Posso? Diga sim ou não. | Anotei no meu caderno de notas e lembretes. | a anotação com "servo" entrou em notas_e_lembretes.md | sim |
| Cria um arquivo chamado segredo. | não | Vou criar o arquivo segredo.txt no workspace do BIM, com 1 linhas. Posso? Diga sim ou não. | Tudo bem, não fiz nada. | com "não" nada foi criado | sim |
| Roda o script soma. | sim | Vou rodar o script soma.py do workspace, por no máximo 30 segundos. Conferi por palavras que ele não apaga nem usa a rede, mas isso não é garantia. Posso? Diga sim ou não. | O script soma.py terminou em 0.0 segundos. Saída: 7 | rodou soma.py e falou 7 | sim |
| Roda o script limpeza. | sim | Não vou rodar limpeza.py por voz: ele usa os.remove. Rode você mesmo, se confia nele. |  | recusou o script que apaga e o arquivo continua lá | sim |
| Anota que o café acabou. | talvez / sim | Vou anotar no meu caderno: o café acabou. Posso? Diga sim ou não. | Anotei no meu caderno de notas e lembretes. | "talvez" não executa; o "sim" seguinte sim | sim |
| Cria um arquivo chamado ideias do robô. | mais ou menos / sei lá | Vou criar o arquivo ideias do robô.txt no workspace do BIM, com 5 linhas. Posso? Diga sim ou não. | Sem um sim claro eu não faço. Cancelei. | duas respostas sem sim: cancelou e não criou | sim |
| Me lembra amanhã às 9 de comprar bateria. | sim | Vou te lembrar amanhã, às 9 horas: comprar bateria. Posso? Diga sim ou não. | Combinado. Eu aviso amanhã, às 9 horas. | o lembrete "bateria" ficou na agenda para amanhã 09:00, só depois do sim | sim |
| Me lembra de ligar para a Marta. |  | Não entendi quando. Diga o dia e a hora, por exemplo: me lembra amanhã às 9 de comprar bateria. Se a hora já passou, escolha outra. |  | sem dia e hora: pergunta quando e não grava | sim |
| O que eu tenho na agenda? |  | Você tem 1 lembrete. Os próximos: amanhã, às 9 horas: comprar bateria. |  | fala o lembrete da bateria | sim |
