# BIM — pré-processador CCS / conversação R1

Candidato incremental sobre D29, não substitui supervisor, companion, filas ou bancos. Sem instalação, sem merge, sem inicializar modelo local, sem nova autorização.

## Arquitetura de reuso

- CCS **real**: `ccs_bim_route.cjs` usa `motor.js` do Cria Chat Studio instalado V12.21, via Node já fornecido pelo CCS. O host configura caminhos absolutos e SHA-256 independentes. Não há cópia de CCS nem motor paralelo. O adaptador só expõe intenções permitidas, todas com ação CCS `so_texto`. O retorno é validado.
- `bim_ccs_conversation.py`: normalização PT-BR, regras conservadoras, slots da missão D29, contexto de tarefa por identificador, consulta de metadados, vocabulário social, distinção entre proposta e execução. Cada sessão é independente; não persiste frases nem bancos.
- `ManagerConversation` (D29) continua fonte da revisão e autoridade. Apenas missão já provisionada de leitura (encontrar arquivo por número de linhas). Não sintetiza confirmação: o usuário deve fornecer exatamente a confirmação específica e satisfazer os gates D29. Repetição após admissão consulta estado, não cria segunda missão. A atividade é derivada do retorno confiável do D29, jamais de uma frase social/modelo.
- `BIMMetadata`: lê somente um arquivo status JSON explicitamente configurado pelo host, schema `bim-motriz-supervisor/1`, extrai contagens permitidas, nomes fixos e estado; nenhum raw path, segredo, diário ou conversa. Dados >150s aparecem desatualizados. MOTRIZ não fica concluído só por rodada encerrada. Duplicatas aparecem sem confirmação enquanto não houver fonte.
- `model`: callback **consultivo e local**, opt-in e injetado pelo host. Somente texto não reconhecido e contexto limitado a IDs/estados de tarefa, sem histórico bruto. Não há cliente de rede/modelo nem despacho. Quando ausente, abstenção/clarificação; comandos perigosos e ambiguidades de confirmação não são encaminhados.
- Catálogo explica escopos previstos de BIM, CCS, ÍMPETO, EXEGESE, Executor Universal, CAIN e MOTRIZ, sem alegar disponibilidade operacional.

## Base social (LAB independente)

Fonte identificada no README do repositório `LAB_Arch-Neural-v15`: pacote `treinos/treino_5000.json` (blob Git `3d978ee205403e93ae1479ff57f0aeea8923443b`). A leitura foi limitada ao pacote explicitamente autorizado: 5.000 frases, **679 ocorrências e 49 expressões normalizadas genéricas** aprovadas por gramática pequena (saudação, agradecimento, despedida e reconhecimento). O léxico privado derivado não faz parte desta PR. Sem nomes, histórico pessoal, treinamento de modelo, redistribuição de corpus, acesso a outro projeto ARCH ou base NERAEL.

`lab_social_aliases` aceita corpus local previamente autorizado e hashado, filtrando tudo fora da gramática; `load_lab_alias_pack` aceita pacote derivado privado com hash específico. Em ambos, o léxico é social e nunca concede autorização. A gramática e exemplos sintéticos são código público desta PR; **49 expressões não equivalem a compreensão geral de conversa**.

## Uso por host confiável (programação)

```python
ccs = CCSMotor(node_absoluto, motor_absoluto, node_sha, motor_sha)
# manager é o D29 já provisionado, ou None para consulta e proposta sem despacho
chat = Conversation(ccs, BIMMetadata(status_path_autorizado),
                    manager=manager, model=None, lab_aliases=lexico_privado)
resp = chat.turn("Como está a mineração?")
```

O host não deve aceitar caminhos/hashes/callbacks da própria conversa ou do modelo. Deve verificar identidade e autorização antes de provisionar D29; as capacidades continuam limitadas. A interface recebe `message`, `intent`, `source`, `activity` e eventual revisão. Enviar apenas textos do usuário ao chat; nunca construir uma confirmação automática. Conectar a UI/painel exige candidato cumulativo, sessão autenticada e QA de promoção.

## Verificação

Windows nativo, Python real e Node CCS real:
- 29/29 testes unitários locais (27 comuns + controles de corpus e pack privado; pack ausente em CI/clone implica skip explícito daquele teste). Inclui motor instalado, intenções, contexto independente, status stale, duplicatas sem fonte, MOTRIZ não concluído indevidamente, negação, confirmação, escopo, segredo/comando, fallback e integridade.
- `qa_bim_ccs_d29.py` envolve o harness D29 pinado sem alterar seus arquivos. Dois cenários Windows: 7 traduções + 7 recibos + 7 reservas, uma ativação por cenário, CAIN HTTP real com Ollama simulado, alternativa válida aceita e alternativa inválida rejeitada; arquivos fictícios intactos. Anel somente após admissão; verde somente após prova.
- Teste somente leitura com metadados do supervisor ativo: consulta de atividade, referência contextual e fonte indisponível; sem chamar gerente nem criar atividade. Nenhum dado de produção publicado.

Execute em bancada isolada com Python/CCS verificados localmente. Testes unitários pressupõem instalação CCS V12.21 com hashes fixados de referência; revalidar versões diferentes explicitamente. O QA integrado requer conjunto D29 já verificado e a flag `--allow-lab`; consulte a documentação D29. O teste exige hash do harness exato, executa apenas a bancada sintética e não usa Ollama real.

## Pendências

Conversas abrangentes fora do léxico/gramática, histórico retrospectivo de tarefas (hoje só metadado atual e atividades verificadas), catálogo de instalações atualizado por fonte autorizada e novos tipos de missão precisam de contratos e testes adicionais. Modelo local real indisponível nesta rodada. Não há chat visual conectado ao supervisor, não há atualização instalada deste R1, não há missão real despachada. O candidato apenas demonstra a integração delimitada, não homologa autonomia geral.
