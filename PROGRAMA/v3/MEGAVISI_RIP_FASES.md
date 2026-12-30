# MegaVisi — atividade gerenciada pelo BIM
**Ordem:** BIM encaminha Fase 1 ao RIP, recebe versão funcional independente + evidência e valida; somente depois envia Fase 2 de memória (lotes, RAM, checkpoints, índices e paginação). Nada de concluir por triagem.
## Referência e licença
VisiPics é apresentado como freeware no [projeto SourceForge](https://sourceforge.net/projects/visipics/files/), com instalador disponibilizado. Não foi localizada autorização verificável de redistribuir código ou binário. MegaVisi será implementação independente: preservar o original, não copiar código ou executáveis, sem leitura de imagens pessoais na fase de estudo.
## Ponte limitada
A instalação Alpha10 do RIP dispõe de módulo cloner.report(filesRaw), mesmo módulo que o cloner-ipc usa. O host BIM envia pedido tipado e inventário de nomes/tamanhos, recebe relatório nativo. Isso é recebimento de pré-triagem, não entrega de software. O canal IPC existente é restrito ao renderer próprio do RIP; não foi identificado contrato de desenvolvimento autônomo externo. Não usar shell arbitrário, contornar guardas de renderer nem criar um falso recibo de entrega. O próximo passo é buscar/definir uma capacidade de desenvolvimento autorizada pela integração New API/XA e registrar o aceite com entrega verificável.
## Fase 1
Selecionar/Excluir pastas; igualdade SHA separada da similaridade visual; filtros; revisão de grupos; keeper sem exclusão automática; teste em fixture independente; versão funcional executável e evidência.
## Fase 2
Somente iniciar após entrega da Fase 1 validada. Medir pico RAM, tempo, tamanho de índice, limites; lotes, checkpoint SQLite persistente, busca indexada, páginas por chave, retomada/reabertura sem recálculo. Comparar contra baseline da Fase 1. Testes negativos e sem perda de arquivos.
## Estado
Recibo V real no BIM, com fase de espera explícita e nenhum percentual inventado. Agenda reapura o estado com guardas e evita repetir pré-triagem inalterada. Não publicar dados locais, inventários ou caminhos.
