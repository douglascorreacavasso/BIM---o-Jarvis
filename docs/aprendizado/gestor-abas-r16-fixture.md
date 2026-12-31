# Gestor de abas — aprendizado de fixture R16

Candidato local sintético isolado, não instalado nem integrado. 27 testes de núcleo e 3 telas nativas verificaram limites, escopo, consentimento, geração, hash e CAS de revisão. Uma aba removida invalida o plano; não agir quando faltarem dados. Memória compartilhada por processo e custo incremental por aba são distintos. Cenário fictício 2570→1530 MiB, meta 1200 não atendida: preservar itens protegidos. Não são medidas reais.

Fila discreta: pico 2 workers, 4 tarefas em 6 ticks, ciclo identificado sem execução externa. Nenhum acesso a navegador, perfil, cookies, credenciais, histórico, extensões instaladas ou processos reais.

Referências primárias: https://playwright.dev/python/docs/browser-contexts ; https://developer.chrome.com/docs/extensions/reference/api/tabs ; https://docs.python.org/3.12/library/concurrent.futures.html . Sem código de terceiros incorporado nesta nota.

BIM: quando orçamento não couber nas proteções, registrar bloqueio; fila deve identificar ciclo e cancelar dependências pendentes em vez de repetir plano. Validar recibos e revisão antes de promover.
