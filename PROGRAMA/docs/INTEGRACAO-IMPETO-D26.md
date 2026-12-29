# BIM/Gerente e ÍMPETO — candidato D26

O Gerente mantém a fila do Triângulo. A nova rota local não encaminha pedidos de desenvolvimento a um segundo executor e não cria missão por texto. Um operador deve provisionar uma ficha completa e uma única missão somente leitura já aprovada no ÍMPETO, com proposta diagnosticada/prévia no EXEGESE, carteira, regra de sinal D25, serviço D12 e fábrica local confiável. O código candidato não é instalado nem ativado automaticamente.

## Vincular no processo do BIM

O bootstrap confiável, com os pacotes da tríade disponíveis em caminhos aprovados, constrói a sessão. Os quatro argumentos abaixo são objetos previamente provisionados, não entradas de voz nem caminhos recebidos do modelo.

```python
from impeto.gerente import GerenteHost
import bim_gerente

sessao = GerenteHost(servico_d12, fabrica_local, ficha_gerente, missao_aprovada,
                     approved=True)
bim_gerente.configurar_impeto(sessao, aprovado=True)
```

O serviço D12 e a fábrica devem corresponder aos mesmos journals, regra e carteira; nenhuma permissão se amplia. A configuração padrão é desativada. O retorno de revisão completo passa por `feito.revisao` / `acao.revisao` do Gerente/conversa; a fala resume o ID, objetivo e quantidade de critérios. A interface atual não foi alterada para exibir a revisão completa. Revise os dados por meio do host confiável antes de confirmar.

| Comando exato (texto normalizado) | Comportamento |
|---|---|
| Ímpeto iniciar | Mostra a revisão; não despacha. |
| Confirmo Ímpeto | Após espera mínima de 2 s e antes de 180 s, consome a confirmação daquela sessão e envia um único sinal; inicia somente serviço ainda configurado. |
| Não | Cancela a revisão; nenhuma admissão. |
| Ímpeto status | Lê o estado do evento/serviço, missão e orçamento. |

O sim genérico, dúvida com interrogação, resposta precoce, sessão substituída e revisão expirada não iniciam o serviço. A recusa legada permanece. A frase de confirmação não é repetida pela pergunta; isso não autentica a voz nem prova identidade. Não há autenticação remota, descoberta automática, execução de comando genérico, mudança no instalador, auto-start ou seleção de missão por texto. Reinício do processo requer reprovisionamento local; a regra e o evento ficam nos journals existentes.

Se o sinal foi admitido mas o início falhou, a revisão explícita do mesmo pedido pode tentar iniciar o mesmo evento apenas enquanto enfileirado e serviço configurado. Se pausado/falho/interrompido, use recuperação/retomada D12/D8 autorizada pelo operador, nunca pela confirmação de início. O relatório de estado não equivale a uma transação distribuída.

Desligamento da rota: `bim_gerente.configurar_impeto(None, aprovado=True)`; não cancela trabalho em execução. A pausa, a revogação e o encerramento continuam nos mecanismos existentes.

Validação integrada no repositório ÍMPETO (`exemplos/triade_d26_lab.py`): Gerente, classificador e fala reais com Ollama, agenda e busca de projetos isolados; três critérios, três traduções, três recibos e uma ativação. Microfone, UI real e instalação no PC não testados.
