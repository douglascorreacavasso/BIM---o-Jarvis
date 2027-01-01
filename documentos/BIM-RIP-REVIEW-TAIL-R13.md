# BIM R13 — leitura limitada da cauda e revisão consultiva

O módulo genérico `PROGRAMA/motor/bim_rip_review_tail_r13.py` corrige uma classe de regressão em que um limite aplicado ao tamanho total de um histórico JSONL impedia recuperar a última observação e reiniciava os contadores. A leitura limita os bytes da cauda (256 KiB), não o tamanho total do histórico. O último registro precisa ser integral, estável, canônico e sem autoridade ou execução.

`plan_review` preserva a projeção nativa de registro somente leitura. Depois de três ciclos de evidência inalterada, gera um aviso consultivo tipado uma vez por identidade/fingerprint/ação. O aviso persiste com o mesmo ID e não reaparece como novo; evidência diferente reinicia somente o contador correspondente. Uma identidade ausente na projeção não gera aviso. Não há criação de grants, execução de tarefas, acesso a hardware, alterações em projetos ou aprendizado neural.

Este candidato público é um utilitário genérico e não inclui o adaptador de instalação, logs, caminhos do host, pinos privados ou recibos reais. O consumidor deve fornecer uma observação verificada e conectar a saída à interface consultiva existente; a função não despacha ações ao gerente. Os testes usam apenas identidades e registros sintéticos. Não há alegação de que este PR instale ou ative o programa.
