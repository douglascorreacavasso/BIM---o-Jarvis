# Ponte BIM → RIP: projeção de revisão de fontes (candidato)

Overlay de código autoral, não instalação, para a interface R11 que já usa observação nativa validada. A cópia pública deliberadamente não contém identidade, política, pacote, grant, recibo, caminho privado ou hash de pacote de uma instalação real. Nenhum modelo/asset de terceiros incluído; nenhum novo direito de licença é reivindicado.

O módulo `bim_source_patch_bridge.py` publica somente proposta determinística no diretório do próprio supervisor BIM e verifica de forma independente o recibo nativo de revisão. Não cria grant, não modifica perfil RIP, não chama Fazer, não instala ou executa fontes.

## Integração controlada R11
A base do GitHub não contém o supervisor instalado integralmente; não substituir `main`. No adaptador R11, depois de `m.validate(row)` e `result=m.plan(row,previous(stage))`, chamar `cycle(stage, rip_profile, rip_native_root, row, policy_sha=trusted_policy_sha)` do módulo com SHA-256 de código verificado. Os três diretórios e o pin precisam vir do host autorizado, não do modelo, renderer, proposta ou dados do usuário. Pin de política deve corresponder ao manifesto aprovado no RIP; por padrão `None` bloqueia. Anexar retorno somente a `result["sourcePatchReview"]`; em erro, estado HOLD com dispatches=0 e objectiveComplete=false. Atualizar pin do adaptador no sidecar a partir dos bytes finais; não substituir fontes divergentes. Sem alteração na fila ou execução. A política e o package reais permanecem exclusivamente no host privado autorizado. Não usar grant de staging anterior.

Resultado: `bim.rip-source-patch-bridge/1`, proposal list, `native_review_receipt_verified` ou pendência/grant ausente/stale. Critérios funcionais aceitos: zero; `executionConfirmed:false`, `objectiveComplete:false`, `productionPromotion:false`. BIM confere base, identidade, pedido, hash de política, recibo e grant consumido; ZIP é conferido pelo RIP, não diretamente pelo BIM.

CI cobre fixtures sintéticas; não equivale a homologação ou implantação Windows. A integração completa privada tem teste anterior de 38/38, mas não se publica política, artefatos ou evidências privadas e não se afirma que CI público reproduz um programa instalado.

### Reconciliação de recebimento nativo após interrupção (candidato separado)

Se a revisão nativa já confirmou e persistiu seu recibo, mas a sessão
interrompeu entre este registro e o estado terminal do grant, o verificador
agora identifica uma reconciliação pendente. RIP reconcilia somente um
registro existente por ciclo, sob a cerca nativa, após conferir o escopo,
o pedido atual, a origem autorizada e o conteúdo-base atual. O novo evento
`reconciled_consumed` mantém seu horário real, mesmo depois de 15 minutos,
e vincula o horário e os hashes da entrada de recibo e do claim originais.
O recibo original teve de existir dentro do prazo do grant original.
Nenhuma nova autorização, revisão, execução, alteração de fontes, aceite
de critério ou conclusão de objetivo é criada. Se houver claim sem recibo,
o estado permanece HOLD sem repetição automática ou novo grant para o
mesmo pedido. A verificação independente BIM exige a cadeia completa.
A integração e promoção em instalação existente ainda exigem revisão.

Os casos sintéticos usam o provedor nativo real de inspeção e commit de
recibo com adaptadores de host; incluem interrupção após a gravação,
reconciliação idempotente após expiração, ausência de recibo, alteração
de base/recibo, pausa e pedido obsoleto. Nenhum dado de produção é publicado.
