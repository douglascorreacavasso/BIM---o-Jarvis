# D29 — conversa de gerente BIM, missão supervisionada

Candidato opt-in em cima de BIM D26. Não modifica servidor V3, supervisor MOTRIZ/LOTE50, companion, Triângulo, instaladores, perfis, bases de experiência nem rotina de inicialização.

## Lógica

BIM recebe objetivo → esclarece dado faltante → verifica se corresponde à **única missão pré-provisionada pelo host confiável** → expõe revisão íntegra do Gerente D26 → confirmação específica por texto através de `bim_gerente.tratar` (espera mínima 2 s, TTL 180 s, revisão e consumo singulares) → ÍMPETO D28 gerencia ondas e cotas → EXEGESE traduz → Executor Universal verifica e devolve recibos → ÍMPETO replaneja, consultando CAIN HTTP apenas para reordenar candidatos elegíveis após onda sem alvo → BIM observa a conclusão.

A nova atividade/anel só surge após admissão real do evento; `pulse_green` depende de conclusão verificada, não de frase do modelo, lote ou tempo. A atividade apresenta contagem de recibos e fonte de replanejamento. O snapshot é consultivo, não altera o companion em produção.

Escopo único demonstrado: localizar arquivo que tenha no mínimo N linhas, somente leitura, em raiz previamente concedida pelo host D28. Uma missão e um evento por sessão. Não há shell, escrita, caminho por texto, execução arbitrária, delegação externa, modelo autorizador, publicação, auto-start, ou integração de NERAEL. A gramática é limitada; a ficha da bancada usa o fallback real de `bim_gerente.montar_pedido`, sem inferência BIM. Não se pretende substituir o diálogo geral. Um futuro CCS pode chamar `ManagerConversation.route` como adaptador local por mensagem, com o contexto conversacional próprio, sem fabricar confirmação e sem escolher missão ou perfil a partir do modelo.

```python
# Host confiável in-process provisiona objetos D28 existentes, não os lê da conversa.
from bim_impeto_d29 import ManagerConversation
conversation = ManagerConversation(bim_gerente, gerente_host, approved=True)
proposal = conversation.route({"text": "Quero encontrar um arquivo"})
review = conversation.route({"text": "3 linhas"})  # somente se este critério já pertence ao escopo
# Mostre a revisão local e aguarde confirmação específica do operador.
status = conversation.route({"text": "status"})
# Desvincular não para nem retoma o serviço:
conversation.close(approved=True)
```

`route` é um entrypoint local testado; não é uma nova API remota. Não basta chamar a classe a partir do supervisor restrito: o host V3 conversacional tem que provisionar a sessão, validar as raízes, configuração de CAIN e orçamento, exigir autenticação/origem existentes, e vincular a atividade às métricas do painel. A sessão não deve ser conectada diretamente ao worker de mineração.

## Verificação

- Windows real, Python 3.14.6 em ambiente isolado, dependência jsonschema já disponível copiada somente ao ambiente de bancada. Nenhum pacote global instalado.
- Fontes exatas: ÍMPETO `0760bb6e72e8721d6603466fb85ddcbed709ebd7`; EXEGESE `db22548cb1d124191d5e4c174feed0df36417a8b`; Executor `34aa0c3ab208afc69506f96478467e46c6148393`; versões de documentação finais possuem código igual aos commits CI D28. Host BIM `cd13ac2ff1d264542b6c9f92df2fb2ae3e70a26b`, CAIN `98346ff39b085ac3a330559a832c376478271951` verificados por blob.
- Duas missões sintéticas completas, 7 traduções, 7 recibos, 7 reservas e uma ativação por missão. CAIN HTTP real aceitou reordenação válida (3 passos) e rejeitou saída com tentativa de caminho externo (fallback, 4 passos). A resposta de Ollama foi simulada explicitamente. Os arquivos, memória real CAIN, supervisor e instalações não foram alterados.
- Objetivo, esclarecimento, critério divergente, confirmação genérica, eco imediato, interrogação, cancelamento e um único envio após confirmação específica; sem chamada à fila legada. O anel surge somente da admissão; completude comprovada por recibos.
- Prova: `PROGRAMA/docs/evidencias/D29-windows-integrado.json`.
- Executar em laboratório isolado: `python -B PROGRAMA/testes/test_bim_impeto_d29.py --allow-lab --peer-root <snapshots> --host-dir <BIM-D26-pins> --cain-dir <CAIN-pins> --adapter-dir PROGRAMA/bat --model-double`. Diretório de snapshots contém subpastas IMPETO, EXEGESE, EXECUTOR-UNIVERSAL, sem base de dados real. A opção `--model <nome>` exige que Ollama já esteja ativo e modelo instalado; sem iniciar/download. O teste real do modelo permanece pendente (localhost:11434 recusou conexão neste computador durante a preparação). Não há alegação de criatividade neural real ou ganho generalizado.

**Próximo gate:** autenticar/provisionar host BIM V3 conversacional e capacidade CAIN real, verificar cauda tipada; rodar em sandbox homologada e ligar interface/atividade após revisão, preservando atividade de mineração e supervisor atual. Nenhuma instalação ou merge automático.
