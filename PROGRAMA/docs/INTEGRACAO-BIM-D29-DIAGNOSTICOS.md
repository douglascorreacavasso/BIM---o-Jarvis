# Host D29 — diagnóstico proativo restrito

O host recebe somente os dois recibos locais emitidos pelo observador BIM: M (MOTRIZ) e D (duplicatas), com nomes fixos, validade temporal, origem vinculada ao supervisor, limites de tamanho e guardas de recursos. Extrai exclusivamente estados e contadores permitidos, nunca retorna caminhos de candidatos, dados brutos de arquivos ou texto livre. Não abre arquivos minerados, imagens ou SQLite de produção. Não registra motores, publica, agenda exclusão nem altera filas.

O triângulo nativo existente oferece **files.stat** no perfil Windows D21 estático com identidade NTFS da raiz. Para cada recibo atual há uma missão limitada a um único stat, agenda ÍMPETO EventSupervisor, tradução EXEGESE, recibo verificado Executor Universal e deduplicação pelo identificador do recibo. A leitura semântica do JSON é uma operação do host, não uma reivindicação de capacidade nova no Executor. Resultado metadata_verified não encerra o objetivo M/D. O agendador cumulativo deve usar a instância já existente, sem novo serviço concorrente.

`run_mission(stage, job, work, peer_root, authorization_ref=ref, approved=True)` é uma chamada local do operador. A configuração aprovada deve fixar cada missão M/D, a raiz exclusiva e um único stat; não derivar aprovação de texto, de recibo ou de modelo. Sem aprovação explícita, `proposal` retorna um encaminhamento, não despacha. Uma missão usa só journals dedicados, não bancos de produção. Falhas não são reexecutadas silenciosamente. A prova preserva o limite temporal e fecha vínculo com recibo atual.

## Capacidade futura: bim.diagnosis.status

Proposta, NÃO registrada no protocolo nativo. Exige evolução coordenada nas três bases, com grant apenas para enum M/D, schema/version/TTL fixos, raízes vinculadas ao operador, validação de projeção allowlist e recibo correlacionado; proibido caminho arbitrário, conteúdo bruto, texto livre interpretado como comandos, SQL genérico e efeitos de escrita. A prova deve usar dados sintéticos, falha/reparo, permissões negativas, replay/dedup e uma observação real somente leitura aprovada. Até homologação, conservar limite files.stat.

## Provas

7 testes em Windows, incluindo duas missões do triângulo em fixtures, guardas, falta de autorização, dados não conformes, vencimento, replay e privacidade da projeção. Prova pontual adicional em recibos reais autorizados, sem modificar os recursos; cada missão comprovou metadados por uma tradução nativa e um recibo do Executor, sem afirmar análise semântica pelo Executor. Evidência privada não incluída nesta publicação. Runtime exige peers D29 pinados e dependências existentes; sem instalação ou inicialização automática nesta PR.
