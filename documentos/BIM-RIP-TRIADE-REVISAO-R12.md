# BIM–RIP: revisão de adoção e contrato de evidência D28 (R12)

Candidato aditivo à revisão R11: **não instalado**, sem despacho de produção, sem alteração de autoridades, sem encerramento do estudo global.

## Diagnóstico verificável na árvore pública

- BIM R10 valida o recibo histórico, distingue a capacidade parcial e proíbe reexecução; ainda mantém o estado nativo R10 de revisão do objetivo.
- R11 observa/reconcilia com backoff e diário durável. Não contém integração para ler o registro de adoção nativa do RIP nem dispatcher.
- RIP R10 fornece prévia, confirmação nativa e registro idempotente da capacidade externa, independentemente de fechar o objetivo. A presença de um recibo observado não equivale a sua adoção.
- R13 do RIP adiciona revisão causal e validações de candidato sem autorização implícita.
- Os três candidatos D28 mantêm o contrato de missão/comando/recibo e verificação independente. As PRs de regressão D28 não instalam os peers nem ligam automaticamente a fila RIP ao BIM.

## R12 (proposta de contrato)

1. Reutiliza a validação das cinco frentes R10/R11. Um adaptador nativo confiável pode fornecer evidência ausente da observação atual, desde que escopo e revisão coincidam.
2. Valida o registro de adoção exatamente na chave derivada do escopo, o recibo, a versão e os flags do RIP. A projeção distingue `capability_adopted_verified` do estado nativo `draft_objective_review`; mantém objetivo global aberto. A lição causal é um candidato idempotente para memória/grafo, **não** treinamento nem autoridade nova.
3. Prova inválida, divergente, ausente ou cadastro indisponível não mantém afirmação positiva anterior. Não escreve no ledger RIP. Não despacha nem reinicia trabalho histórico.
4. Em outro cartão elegível, uma missão D28 de verificação SHA-256 de **um** artefato `evidence.json` pode ser construída somente mediante grant de staging independente, vigente, específico, sem efeito externo, sem caminho arbitrário e com revisão exata. O objetivo principal segue sem autorização. Não há launcher/dispatcher.
5. Um host de laboratório pode passar a missão aos três peers D28 existentes. ÍMPETO ordena, EXEGESE traduz a instrução estática e Executor Universal observa o hash usando sua própria política `strict_static`. O BIM só aceita o resultado contra a revisão e o grant atuais e um verificador nativo independente. Retorno divergente gera HOLD.
6. Seleção de no máximo uma nova revisão por ciclo: evidência já existente/duvidosa é reconciliada, sem replay, e a próxima revisão explicitamente autorizada pode ser preparada. MegaVisi em HOLD, ausência de objetivo RoboDK, e a capacidade OctoPrint já adotada nunca geram missão automática.

O módulo não concede grants nem lê/armazena perfis. Os adaptadores de leitura, as verificações independentes, a escolha de staging, o journal e o gateway de autorização são responsabilidades do host confiável; não devem aceitar dados do renderer como prova. A projeção R12 não substitui o checkpoint R11. Não incluir execução genérica baseada em texto, rede, hardware ou acesso fora do staging. Não confundir prova de hash de artefato com prova integral de implementação/engenharia. Não é uma rede neural treinada: a regra aprendida é evidência determinística.

## Verificação

- R10/R11: 34 testes anteriores (6 + 28).
- R12: 22 testes unitários de contrato, incluindo falta de registro/grant, recibos divergentes, mudança de revisão, estados falsos, capacidade parcial, ausência de reexecução, seleção limitada.
- Integração opcional: testes reais de leitura em artefatos sintéticos. Usa **blobs independentes e exatos** dos heads D28 ÍMPETO `3a756d91888d085cd5b542844043a09507a04821`, EXEGESE `f334c7ba96e76b6d40dd39ccb6537548517af605`, Executor `d9c5a410abc8dda8982d7f779e0820aba0b4194c`, e serviço RIP R10 na revisão `b5a407af7f296584fbe7a96e341d70b34809ac30`. A fixture verifica os blobs antes de carregar os peers. Também confere manifesto D28/schema/prova/goal logic. Não exige nem realiza clone. A execução real do serviço RIP ocorre exclusivamente dentro de perfil temporário sintético.
- Execute os testes dedicados no repositório. A integração opcional exige Python 3.12 com jsonschema, Node, e `D28_PINNED_ROOT` contendo os arquivos específicos em subpastas nomeadas pelos repos, todos conferidos; sem o diretório, o teste opcional não executa. CI adicionada roda somente R10/R11/R12 sintéticos em Ubuntu e Windows, não os peers externos.
- Cópia de desenvolvimento em Linux: 34 + 22 + 7 = **63 testes aprovados**. Uma missão real D28 read-only produziu um único recibo mesmo após repetição; alteração de artefato, tentativa de arquivo distinto/efeito externo, prova adulterada ou grant/revisão expirada não concluem. O serviço RIP real em fixture adotou a capacidade uma única vez; a projeção BIM reconheceu a adoção, e seu diário R11 não foi alterado. A próxima revisão só foi selecionada após consulta do recibo verificado.

## Instalação e evolução futuras

Nenhuma implantação ou migração automática. Integrar somente após comparar a instância instalada, confirmar ABI dos peers, prover leitores de evidência e registro confiáveis, instalar uma regra de autorização restrita, testar sem interromper mineração/MOTRIZ, validar no host real e preservar rollback. A instalação não pode inferir capacidade restante, acesso ou exclusão de arquivos a partir desta prova.
