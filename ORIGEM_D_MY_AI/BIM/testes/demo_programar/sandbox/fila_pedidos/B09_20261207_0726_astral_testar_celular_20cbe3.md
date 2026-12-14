# Teste de Usabilidade em Dispositivo Móvel
nome: astral_testar_celular_20cbe3
linguagem: python
arquivo: astral_testar_celular_20cbe3.py
pasta_alvo: E:\PROJETOS\ASTRAL
programa: ASTRAL
prioridade_foco: 9 (ordem do foco do doug de 28/11)
origem: continuação: conversa "Esse aqui é um dos exemplos de tela e formação de " (07/12/2026)
criado_por: BIM, gerente do desenvolvimento, 07/12/2026 07:26

Pedido do doug (palavras dele): "No ASTRAL, continuar o desenvolvimento: Falta você testar no celular de verdade. (fonte: conversa "Esse aqui é um dos exemplos de tela e formação de " (07/12/2026))"

Não é um programa de lógica, mas sim um checklist de testes de usabilidade. Deve simular a execução de testes em um dispositivo móvel real. Os casos de teste devem cobrir a navegação e a visualização de dados em telas pequenas. Deve reportar se a experiência foi fluida ou se houve problemas de layout.

## Pronto quando
- Checklist de testes de usabilidade implementado.
- Simulação de diferentes tamanhos de tela (breakpoints) incluída.
- Relatório de usabilidade gerado.

## Teste
- testar_celular('tela_login', 'sucesso') == 'OK: Navegação fluida na tela de login.'
- testar_celular('tela_dados', 'erro_layout') == 'ERRO: Conteúdo cortado na tela de dados.'
- testar_celular('tela_menu', 'sucesso') == 'OK: Menu acessível em todos os tamanhos.'

## Interface
- testar_celular(tela: str, resultado: str) -> str
