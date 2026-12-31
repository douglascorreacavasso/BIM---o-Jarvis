# BIM R3 candidato — recuperação do feed de atividade nativo

Base exata: PR15, e7be397fb30eacdb8d532dfefba72700699ad921. A intervenção é isolada, não cumulativa com branches independentes de supervisor, duplicatas ou MegaVisi.

## Resultado

O mesmo conjunto de 15 casos de teste foi reproduzido contra o código anterior: 6 aprovados, 6 falhas e 3 erros. Após correção: 15/15 aprovados no Python 3.12 Linux. Cinco regressões R2 preservadas. Testes de fixture adicionais cobrem recibo com timestamp futuro, timestamp igual ao último cursor, JSONL incompleto, campos malformados, zero booleano inválido, estado de contagem contraditório, recibo de horário inválido, cursor corrompido, migração de checkpoint R2 e callback real `Window.feed_tick` sem interface gráfica (root simulado).

O feed rejeita recibos que não comprovam escopo consultivo; fecha os registros apenas por newline; mantém uma projeção tipada e limitada; preserva o cursor em replay de timestamps iguais; filtra contagens incoerentes e não anuncia conclusão geral. Os pins do launcher foram reconciliados com o SHA-256 exato do feed.

## Homologação restante

A nova CI deve reproduzir os fixtures em Linux e Windows. O app nativo com CCS instalado, sessão Windows, modelo carregado, processos, mineração E, bandeja e integração com outras branches não está disponível no ambiente de nuvem. Os 9 testes de host que exigem o CCS local pinado abstiveram-se por ausência da instalação, não foram aprovados. O callback acima foi testado sem Tk visível, não equivale a homologação de interface. Nenhum arquivo, fila ou configuração de produção foi alterado.

Não acionar o supervisor, não promover automaticamente nem substituir o pacote local; a entrega quantitativa é restrita ao feed candidato.
