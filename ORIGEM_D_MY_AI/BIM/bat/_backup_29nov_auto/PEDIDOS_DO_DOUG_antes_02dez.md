# Pedidos do doug para o BIM

Escreva aqui o que quer que seja desenvolvido. Um pedido por linha, começando com "- " (ou um bloco com "## " no começo).
Diga o programa, o que fazer e, se puder, um exemplo de como fica pronto.

**Desde 29/11 é automático:** de 30 em 30 minutos o BIM lê este arquivo sozinho e põe cada pedido novo na fila do Triângulo,
na ordem do foco. O que você escreve aqui vale como a sua ordem (não precisa falar "sim"). Pedido contra uma regra (apagar a Mega,
proteger peça, mexer no cérebro sem o portão, rodar a bancada, mandar coisa pessoal para fora) não entra: fica anotado no histórico do BIM (workspace\gerente_estado.json).
Também dá para falar com o BIM aberto: **"lê os meus pedidos"** (aí ele pergunta antes). O BIM não mexe neste arquivo: ele guarda o que já leu.
Para o BIM pular um pedido, comece a linha com [feito] ou [na fila].

Exemplo (o BIM ignora esta linha porque começa com [feito]):
- [feito] No HEM, uma função que diz quantas respirações cabem numa sessão: 10 minutos com respiração de 6 segundos dá 100.

<!-- PEDIDOS -->


- (Teste do BIM, 02/12/2026, com o Claude fora do circuito.) No HEM, uma função que diz quantas respirações cabem numa sessão: com 10 minutos de sessão e respiração de 6 segundos dá 100; com 5 minutos e 4 segundos dá 75; duração zero ou negativa dá 0.
