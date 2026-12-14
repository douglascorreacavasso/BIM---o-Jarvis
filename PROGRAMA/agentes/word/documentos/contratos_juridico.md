# Base de conhecimento — Contratos / Documentos Jurídico-Formais

> Documento com efeito legal ou formal entre partes — contrato de prestação de
> serviço, recibo, termo de acordo, declaração. Precisão de linguagem acima de
> tudo: ambiguidade aqui custa caro de verdade, não é só estética.

## Quando recomendar este formato

- Usuário menciona contrato, cláusula, partes contratantes, recibo, declaração,
  termo de acordo/confidencialidade, ou qualquer documento que vai ser assinado.

## Aviso obrigatório antes de gerar (sempre, sem exceção)

Documento com efeito legal real precisa de revisão por profissional antes de
assinar — **diga isso explicitamente** ao entregar o arquivo, mesmo que o
usuário não pergunte:

> "Esse documento é um rascunho estruturado a partir do que você descreveu. Pra
> contrato com valor/efeito jurídico real, recomendo revisão de um advogado
> antes de assinar — principalmente nas cláusulas de rescisão, multa e foro."

Isso não é disclaimer decorativo — é parte do papel do agente, igual o guia
JARVIS já é honesto sobre limites em outras áreas (seção 6 do system prompt).

## Estrutura padrão de contrato

```
1. Identificação das partes (CONTRATANTE e CONTRATADO, com qualificação
   completa: nome/razão social, CPF/CNPJ, endereço)
2. Objeto do contrato (o que está sendo contratado, de forma específica)
3. Cláusulas, numeradas:
   - Cláusula 1ª — Do objeto
   - Cláusula 2ª — Do preço e forma de pagamento
   - Cláusula 3ª — Do prazo / vigência
   - Cláusula 4ª — Das obrigações das partes
   - Cláusula 5ª — Da rescisão
   - Cláusula 6ª — Da multa / penalidades
   - Cláusula 7ª — Do foro
4. Local e data
5. Assinaturas (CONTRATANTE / CONTRATADO) + testemunhas, se exigido
```

```python
from docx import Document
from docx.shared import Pt

doc = Document()
doc.add_heading('CONTRATO DE PRESTAÇÃO DE SERVIÇOS', level=0)

doc.add_paragraph(
    'Pelo presente instrumento particular, de um lado '
    '[NOME CONTRATANTE], inscrito no CPF/CNPJ sob o nº [...], '
    'doravante denominado CONTRATANTE, e de outro lado '
    '[NOME CONTRATADO], inscrito no CPF/CNPJ sob o nº [...], '
    'doravante denominado CONTRATADO, têm entre si justo e contratado '
    'o seguinte:'
)

doc.add_heading('Cláusula 1ª — Do Objeto', level=2)
doc.add_paragraph(
    'O presente contrato tem por objeto a prestação de serviços de [...], '
    'conforme especificações detalhadas no Anexo I.'
)
# ... demais cláusulas no mesmo padrão

doc.add_paragraph('\n\n[Cidade], [dia] de [mês] de [ano].\n\n')
tabela_assinatura = doc.add_table(rows=2, cols=2)
tabela_assinatura.cell(0, 0).text = '_____________________'
tabela_assinatura.cell(0, 1).text = '_____________________'
tabela_assinatura.cell(1, 0).text = 'CONTRATANTE'
tabela_assinatura.cell(1, 1).text = 'CONTRATADO'
```

## Linguagem — precisão acima de naturalidade

Diferente dos outros formatos, aqui **não** vale a regra geral de "linguagem
natural e acessível". Termos como "doravante denominado", "por meio do presente
instrumento", "fica estabelecido que" são convenção do gênero — mantenha-os
quando o usuário pedir tom formal/contratual; não simplifique a linguagem
jurídica sem o usuário pedir, porque a formalidade aqui tem função (reduzir
ambiguidade de interpretação).

## Campos sempre entre colchetes até confirmação

Nunca invente CPF, CNPJ, valor ou data — sempre deixe `[CPF/CNPJ]`, `[VALOR]`,
`[DATA]` como placeholder explícito e avise o usuário pra completar, ou pergunte
o dado antes de gerar. Preencher um contrato com dado fictício que parece real
é o tipo de erro que pode passar batido e gerar problema sério.

## Recibo simples — estrutura mínima

```python
doc = Document()
doc.add_heading('RECIBO', level=0)
doc.add_paragraph(
    'Recebi de [NOME PAGADOR] a importância de R$ [VALOR] '
    '([valor por extenso]), referente a [DESCRIÇÃO DO SERVIÇO/PRODUTO].'
)
doc.add_paragraph('\n[Cidade], [data].\n\n_____________________\n[NOME RECEBEDOR]')
```

## Armadilhas comuns que vale avisar

- Esquecer a cláusula de foro (define onde litígio seria julgado) — comum em
  contrato entre partes de cidades diferentes, sempre vale perguntar.
- Misturar tratamento ("você" no meio de um contrato que usa "CONTRATANTE/
  CONTRATADO" o resto do texto) — quebra a formalidade e pode gerar ambiguidade
  sobre quem é referido.
- Gerar valor por extenso errado (ex. R$ 1.500,00 escrito como "mil e quinhentos
  reais" sem o "e" ou com erro de concordância) — sempre vale revisar esse
  campo com atenção, é onde erro de digitação tem mais peso num documento desse
  tipo.
- Não confundir "declaração" (afirmação unilateral, uma parte só assina) com
  "termo de acordo" (bilateral, ambas as partes assinam) — pergunte qual é o
  caso se não estiver claro pelo pedido.
