# BIM → RIP: supervisão R10 por prova externa

Módulo de observação aditivo e independente. Recebe exclusivamente o snapshot de um provedor nativo revisado, não texto do modelo nem comando arbitrário. Reavalia cinco frentes e bloqueios por evidência/revisão; usa um ledger isolado de checkpoints e journal encadeado. Uma capacidade externa (USB independente) pode ser reconhecida por recibo com escopo e hashes comprovados, sem repetir a operação. O resultado nunca equivale à conclusão global de OctoPrint ou qualidade física.

O supervisor existente não é substituído. Adapte seu ponto de entrada para chamar tick com status fresco, recursos suficientes, um diretório dedicado e callback de observação do RIP. O módulo não inicia serviço, não altera mineração/MOTRIZ, não amplia autoridade, não executa projetos e não instala tarefas agendadas. Para reparos reais, é necessário um provedor nativo autorizado e grant atual por projeto/revisão/capacidade, claims duráveis e recibos reconciliados; não reutilizar grants de fixture antigos. Não afirmar autonomia de execução com este candidato.

A árvore padrão é anterior às rotinas específicas instaladas no computador. O módulo está em PROGRAMA/motor como ponto de integração, sem sobrescrever o gerenciador ou seu instalador. Testes sintetizam todos os estados, evidência positiva e negativa; não leem perfil, caminhos privados ou dispositivos.

Teste: python -B -m unittest discover -s PROGRAMA/testes -p test_bim_rip_supervisor_r10.py
