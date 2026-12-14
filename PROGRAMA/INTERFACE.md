# Contrato da interface

A interface oficial é `conversa_orbital/index.html`, aberta por `app/bim_programa.py`. As telas históricas não fazem parte do programa atual.

`Usuário → Conversa Orbital → ponte local → maestro/executor → modelo → ferramentas controladas → resposta`

## Provedores

- `GET /api/provedores`: estado sem expor chaves;
- `POST /api/provedores/configurar`: grava modelo, provedor ativo e chave protegida;
- `POST /api/provedores/testar`: valida a configuração;
- `POST /api/equipe/planejar`: consulta os papéis técnicos da equipe.

A interface nunca recebe uma chave já armazenada. A troca de provedor vale para as próximas conversas e tarefas.

## Acessibilidade

Botões possuem rótulos, a conversa usa região viva, o texto pode ser ampliado e o layout se adapta a telas estreitas. `Enter` envia; `Shift+Enter` cria nova linha.
