# BIM V3 — Planejamento criativo CAIN 24.0.1 (opcional)

Nova tela em Gerente → Ferramentas e catálogo → Planejamento criativo CAIN. O padrão
é R19 gate Booleano + baseline BIM determinístico. R24 é opção guardada por evidência
local ou experimento consultivo explicitamente escolhido. O R19 não recebe plano v3;
a prova NAND de elegibilidade (todas as 8 linhas) valida autorização, evidências
verificadas e escopo consultivo. O baseline é A* independente, não uma capacidade
de planejamento arbitrário do R19.

A tela seleciona 1–4 eventos previamente verificados do mesmo projeto. Recebimentos
não verificados/importados sem prova própria causam abstenção. Contrato de coordenação/
revisão é gerado por gramática fechada; as ações são abstratas, não comandos ou
despacho/delegação de tarefas. Confirmação explícita para cada plano, retomada e feedback.
A prova independente verifica todas as transições, estado-alvo e custo; recibo SHA-256.
Exportação JSON e história/feedback append-only no arquivo separado
`profile/cain24-projects.sqlite`; nenhuma fusão de pesos/grafos ou alteração das
16 bases existentes. Retomar consulta recupera o mesmo recibo se a evidência permanece
verificada; não pesquisa/executa novamente. Novidade é assinatura de papéis local
ao projeto/objetivo, não certificação universal.

A opção guardada exige três grupos distintos de recibos emparelhados no mesmo
projeto/objetivo/número de referências/orçamento, feedback útil explícito, 15% de
economia média, nenhuma piora de passos ou caso não qualificado. Sem isso usa baseline.
O experimento explícito não promove automaticamente. A calibração sintética CAIN
é imutável. Requer Node 22.15+ e guarda RAM livre ≥10,5 GiB, CPU <55%; execução
do motor simbólico é processo fixo e restrito, sem shell/provedor/modelo/ação externa.

## Evidência
- App e ManagerHub reais: 3 recibos sintéticos verificados por New API read-only antes
  dos testes; zero jobs de ponte criados pelo planejamento e hashes de tabelas do
  gerente, tickets, checkpoints e ledger preservados. Revisão: 12 vs 12 transições,
  3 passos; coordenação: R24 74 vs A*66, 6 passos, macro falhou e voltou ao R22.
- Teste independente com 7 novos recibos/2 projetos: coordenação 3 refs orçamento 180
  todos abstiveram após 171; revisão 4 refs orçamento 120 todos acertaram com 108.
  R24 guardado selecionou baseline por insuficiência de pares locais. Não houve
  ganho demonstrado no BIM. A síntese R19 custou 27053 unidades comuns e separadas
  da contagem de transições de planejamento em ambas as rotas; não interpretar
  a contagem de 12/66 como todo custo real.
- Origem, confirmação, cross-project, ação externa, conflito de request, feedback
  duplicado e retomada obsoleta são recusados; abstenção explícita. Testes de política
  sintética comprovam limiar, dedup, isolamento projeto/orçamento e piora bloqueante.
- UI HTTP/Playwright em 1400×900 e 1024×768: exportação, feedback, retomada, abstenção,
  retorno à conversa, 0 erros JS/requests externos. Capturas só com projetos fixtures.
- 113/116 arquivos da base V3 fonte idênticos; 3 modificados (server.py, index.html,
  v3.js). Launcher, ícone e V3 anteriores preservados. A entrada real só adiciona
  flag creative24=True após homologação, não altera adaptadores legados.
- Fonte privada, DBs, segredos, dados de conversas e portfólio não publicados.

## Atualização portátil
O BIM V3 real usa host C# WebView2 e Python interpretado. Não precisa recompilar
launcher para esta alteração. A atualização reversível mantém caminho E: e perfil
existente, exige ausência do processo BIM/entry/WebView; backup lógico 16 SQLite +
perfil/memória/cognitive-aux/WebView, integrity_check e hashes; 4 arquivos existentes
incluindo entry.py, arquivos novos e subpasta cain24 somente. Legado 0.1.0 intacto.
Rollback restaura fontes e desabilita a tela sem excluir histórico criado na nova DB.
Nenhuma publicação automática em main; branch/PR candidata.

## Publicação paralela
A branch remota anterior contém o candidato R18, não a fonte operacional V3 R19 local
posterior. Este diretório publica o overlay novo, pins completos da base conhecida
e patch das quatro fontes; não sobrescreve R18/main nem tenta reconstruir partes
locais ausentes. Para reproduzir, utilize a fonte V3 R19 portada autorizada com
todos os BASE-SOURCE-PINS iguais, faça backup local e aplique integration.patch
na raiz da instalação portátil; overlay corresponde a source/PROGRAMA/v3.
Não aplique a uma versão divergente. Os arquivos novos têm manifesto em
PATCH-MANIFEST.json; arquivos congelados preservam bytes. Node 22.15+ necessário.
A prova física nativa e atualização local em E: foram concluídas; launcher/ícone
permaneceram idênticos, 16 SQLite backup lógico/integrity e 406 arquivos de perfil
idênticos antes de abrir. O teste nativo ocorreu na réplica isolada, não propôs
ações no perfil do usuário. Rollback das quatro fontes e desativação do overlay
sem apagar recibos/dados; não distribuímos perfis/arquivos privados.

## Addendum 24.0.2 - independent cold CAIN MLP V2
No change to the existing symbolic R19/CAIN R24 planner, calibration, gate, actions, baseline, or authorization. A prospectively verified consultative plan calls the original CAIN laboratory 8-8-1 through a fixed restricted Node process and separate SQLite profile/cain24-neural-v2.sqlite. Only hash-derived project token and cold snapshot persist; no content, raw evidence, private files, conversation, user weights or outside model. Each project validates its own canonical V2 snapshot. Eight normalized pre-plan descriptors: receipt count, coordination objective, budget, state dimension, horizon, action count, prerequisite density, target dimension. The receipt adds a cold status and an objective verification/abstention label for transparency only. No label is fed into replay; zero samples/cycles, no training, no score used in selection, no dispatch. Negative evidence is rejected before the neural call. Failure of optional neural inspection does not gate the already independently verified symbolic result; no overwrite or cross-project re-use.

CPU-only small network; no GPU benefit established. QA synthetic only; two projects, restart/reordered JSON, foreign and damaged state rejection, immutable snapshot, original host unaffected. Existing Node smoke validates R19 8/8 and both R24/legacy routes. No production install in this candidate. Current original source overlay is required; no reconstruction or publication of private V3 modules. Prior branch and its hashes preserved in Git history.

Local source-only test: real Creative.plan refuses unverified evidence before opening neural database, real check_plan rejects wrong transition and accepts valid synthetic sequence, then ColdNeural validates the 8-feature descriptor; host fixture bytes unchanged. Full native planner/HTTP/browser deferred by the existing 10.5 GiB resource guard. No installation.
