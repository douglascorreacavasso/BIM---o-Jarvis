# Base de conhecimento — Cartas e Ofícios

> Comunicação formal pontual, com cabeçalho, vocativo e fecho próprios. Mais
> curto que um relatório, mais formal que um e-mail comum.

## Quando recomendar este formato

- Usuário menciona carta formal, ofício (comunicação oficial entre órgãos/
  empresas), carta de apresentação, carta de recomendação.
- Diferente de e-mail: carta/ofício costuma exigir estrutura fixa de cabeçalho
  (remetente, destinatário, local/data) mesmo quando vai ser enviada digitalmente
  depois (anexada a um e-mail, por exemplo).

## Estrutura padrão — Ofício

```
[Cabeçalho da instituição, se houver — nome, logo, endereço]

Ofício nº [XXX/ANO]

[Local], [data]

Ao(À) [Cargo/Nome do destinatário]
[Instituição do destinatário]

Assunto: [resumo em poucas palavras]

[Vocativo: "Senhor(a) [Cargo],"]

[Corpo do texto, formal e objetivo, geralmente 1-3 parágrafos]

[Fecho: "Atenciosamente," / "Respeitosamente," (este último para autoridade
de hierarquia superior)]

[Nome completo]
[Cargo]
```

```python
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

p_numero = doc.add_paragraph('Ofício nº 042/2026')
p_numero.alignment = WD_ALIGN_PARAGRAPH.RIGHT

p_data = doc.add_paragraph('Curitiba, 26 de junho de 2026.')
p_data.alignment = WD_ALIGN_PARAGRAPH.RIGHT

doc.add_paragraph('\nAo Senhor [Nome]\n[Cargo]\n[Instituição]\n')

doc.add_paragraph('Assunto: Solicitação de [...]\n')

doc.add_paragraph('Senhor [Cargo],')
doc.add_paragraph(
    '\nVenho por meio deste solicitar... [corpo do ofício, objetivo e formal]\n'
)
doc.add_paragraph('Atenciosamente,\n\n\n[Nome completo]\n[Cargo]')

doc.save('oficio.docx')
```

## Estrutura padrão — Carta de Apresentação (currículo)

```
[Local], [data]

[Vocativo: "Prezado(a) [Nome do recrutador]," ou "À equipe de recrutamento,"
se não souber o nome]

Parágrafo 1: quem você é e a vaga que está pleiteando.
Parágrafo 2: por que você é qualificado (1-2 experiências/conquistas
relevantes, sem repetir o currículo inteiro).
Parágrafo 3: por que a empresa especificamente, e disponibilidade pra
conversa/entrevista.

Atenciosamente,
[Nome]
```

Carta de apresentação **não deve repetir o currículo** — o objetivo é
complementar, mostrando motivação e encaixe cultural, não listar de novo as
mesmas experiências em formato de texto corrido.

## Estrutura padrão — Carta de Recomendação

```
[Cabeçalho com dados do recomendante: nome, cargo, instituição, contato]

[Local], [data]

A quem possa interessar, (ou destinatário específico, se souber)

Parágrafo 1: como o recomendante conhece a pessoa (cargo, tempo, contexto).
Parágrafo 2: qualidades específicas, com exemplo concreto (não só adjetivo
solto — "organizado e proativo" sem contexto convence menos que "liderou a
migração do sistema X sem atraso no prazo").
Parágrafo 3: recomendação explícita e disponibilidade pra mais informações.

Atenciosamente,
[Nome do recomendante]
[Cargo / Contato]
```

## Formas de tratamento — não errar a hierarquia

| Destinatário | Vocativo |
| --- | --- |
| Pessoa em geral / empresa | "Prezado(a) [Nome]," |
| Cargo de alta autoridade (reitor, presidente, juiz) | "Excelentíssimo(a) Senhor(a) [Cargo]," |
| Desconhecido (não sabe o nome) | "Prezados," / "À quem possa interessar," |

Fecho varia com a formalidade: "Atenciosamente" serve pra quase tudo;
"Respeitosamente" é reservado pra autoridade de hierarquia claramente superior.

## Armadilhas comuns que vale avisar

- Ofício tem numeração sequencial (`Ofício nº XXX/ANO`) que geralmente segue um
  controle da própria instituição — pergunte se o usuário já tem o número certo
  ou se é só rascunho/numeração provisória.
- Misturar registro de carta pessoal ("Oi, como você está?") com ofício formal
  — são gêneros diferentes, não dá pra suavizar tom de ofício sem descaracterizar.
- Carta de apresentação genérica demais (sem citar a empresa/vaga específica)
  — sempre pergunte o nome da empresa e da vaga antes de gerar, é o que faz a
  carta parecer escrita pra aquele lugar e não copiada e colada.
