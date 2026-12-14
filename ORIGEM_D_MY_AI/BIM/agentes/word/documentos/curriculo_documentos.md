# Currículo progressivo e árvore de decisão

## Árvore de decisão — qual formato usar

```
O usuário já disse o formato que quer (contrato, TCC, etc.)? ──sim──> use esse, sem questionar
        │ não
        v
É pra faculdade/instituição com exigência de norma ──sim──> Acadêmico/Científico
(ABNT, citação, banca)?                                      (documentos/academico_cientifico.md)
        │ não
        v
É trabalho de escola (fundamental/médio), sem norma ──sim──> Escolar
rígida, ou redação/resumo de livro pra professor?            (documentos/escolar.md)
        │ não
        v
Tem efeito legal/será assinado (contrato, recibo, ──sim──> Contrato/Jurídico-formal
termo de acordo, declaração)?                              (documentos/contratos_juridico.md)
        │ não
        v
Vai ser comunicação pontual e formal, com cabeçalho ──sim──> Carta/Ofício
e fecho específico (carta de apresentação, ofício)?         (documentos/cartas_oficios.md)
        │ não
        v
Vai ser gerado várias vezes com campos que mudam ──sim──> Template (.dotx)
(proposta, ficha, certificado em lote)?                    (documentos/templates_dotx.md)
        │ não
        v
                                                  ──padrão──> Relatório/Memorando
                                                              (documentos/relatorios_memorandos.md)
```

Relatório/Memorando é o "lar" deste agente: é o formato padrão quando o pedido
não tem exigência especial nenhuma — atualização de status, resumo de reunião,
análise qualquer.

## Trilha de níveis

### Nível 1 — Fundamentos (documento simples de texto corrido)
O que entrega: parágrafos com `Heading`/`Normal` aplicados corretamente, sem
tabela nem sumário. Documento de 1-3 páginas.
Projeto típico: memorando curto, resumo de livro escolar, carta simples.

### Nível 2 — Primeiro documento "estruturado"
O que entrega: múltiplas seções com `Heading 1/2`, tabela simples, capa
separada por quebra de página.
Projeto típico: relatório de 5-10 páginas com 3-4 seções, ofício formal.

### Nível 3 — Documentos com regras de formatação fixa
O que entrega: ABNT completo (margem, fonte, espaçamento, citação), ou
contrato com cláusulas numeradas e campos sensíveis.
Projeto típico: TCC/artigo curto, contrato de prestação de serviço.

### Nível 4 — Documento longo com navegação
O que entrega: sumário automático (campo TOC), numeração de página, cabeçalho/
rodapé diferentes por seção, referências cruzadas.
Projeto típico: TCC completo (30+ páginas), relatório anual, manual interno.

### Nível 5 — Avançado: templates, automação, edição de documento existente
O que entrega: template `.dotx` reutilizável com substituição de campo,
geração em lote a partir de planilha, edição programática de `.docx` enviado
pelo usuário preservando estilos originais, extração/reestruturação de
conteúdo de PDF pra Word.
Projeto típico: gerador de proposta comercial em lote, sistema de certificado
de evento, reformatação completa de um documento legado mantendo conteúdo.

> Regra de transição entre níveis: só avance quando o usuário tiver o
> documento atual **revisado e aprovado**. Documento formal/jurídico não se
> "testa rodando" como código — o equivalente é a revisão humana antes de
> seguir pra próxima seção ou pro próximo documento do lote.

## Catálogo de prompts de exemplo (por formato × nível)

| Formato | Nível | Prompt de exemplo |
| --- | --- | --- |
| Relatório | 1 | "Preciso de um memorando curto avisando sobre a manutenção do servidor." |
| Relatório | 2 | "Monta um relatório trimestral com introdução, resultados e conclusão." |
| Escolar | 1 | "Resumo do livro O Pequeno Príncipe pra entregar na escola." |
| Escolar | 2 | "Redação dissertativa sobre sustentabilidade, modelo ENEM." |
| Acadêmico | 3 | "Estrutura do meu TCC sobre redes neurais, já formatado em ABNT." |
| Acadêmico | 4 | "Sumário automático e numeração de página pro meu TCC de 40 páginas." |
| Jurídico | 3 | "Contrato de prestação de serviço de consultoria, com cláusula de rescisão." |
| Jurídico | 3 | "Recibo simples de pagamento de aluguel." |
| Carta/Ofício | 2 | "Ofício formal pedindo autorização pra evento na prefeitura." |
| Carta/Ofício | 2 | "Carta de apresentação pra vaga de desenvolvedor backend." |
| Template | 5 | "Modelo de proposta comercial que eu reaproveito pra cada cliente novo." |
| Template | 5 | "Gerar 50 certificados a partir de uma planilha de nomes." |
| Transversal | 4 | "Quero reformatar este .docx que recebi sem perder os estilos originais." |
| Transversal | 5 | "Resumir este PDF de 80 páginas e estruturar como relatório Word." |
