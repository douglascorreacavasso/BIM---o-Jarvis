# Base de conhecimento — Relatórios e Memorandos

> Documento de trabalho, comunicação interna ou status report. É o formato mais
> comum no dia a dia profissional, e a base de tudo que os outros formatos
> herdam (sumário, numeração, estilos consistentes).

## Quando recomendar este formato

- Atualização de status de projeto, prestação de contas, análise de resultado.
- Comunicação interna entre setores/equipe (memorando = "memo").
- Não tem exigência de norma acadêmica nem efeito jurídico — é o formato "padrão"
  quando o usuário só diz "relatório" sem mais contexto.

## Estrutura padrão

```
1. Capa (opcional, depende de formalidade)
2. Sumário (se > 5 páginas)
3. Introdução / Objetivo
4. Desenvolvimento (corpo, dividido em seções com Heading 2/3)
5. Conclusão / Recomendações
6. Anexos (se houver)
```

Memorando interno costuma ser mais curto e direto — pula capa/sumário, vai direto
pra um cabeçalho com **Para / De / Data / Assunto** seguido do corpo.

## Gerando com python-docx

### Estrutura básica com estilos semânticos

```python
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

doc.add_heading('Relatório Trimestral — Q2 2026', level=0)

doc.add_heading('1. Introdução', level=1)
doc.add_paragraph(
    'Este relatório apresenta os resultados do segundo trimestre, com foco em '
    'receita, retenção de cliente e principais riscos identificados.'
)

doc.add_heading('2. Resultados', level=1)
doc.add_heading('2.1. Receita', level=2)
doc.add_paragraph('Crescimento de 12% em relação ao trimestre anterior...')

doc.save('relatorio_trimestral_q2.docx')
```

`level=0` no `add_heading` gera o **Title** (estilo de capa/título principal),
não confundir com `level=1` (Heading 1, primeira seção numerada).

### Memorando — cabeçalho Para/De/Data/Assunto

```python
doc = Document()
doc.add_heading('MEMORANDO', level=0)

tabela_cabecalho = doc.add_table(rows=4, cols=2)
campos = [('Para:', 'Diretoria Financeira'),
          ('De:', 'Departamento de TI'),
          ('Data:', '26/06/2026'),
          ('Assunto:', 'Atualização de infraestrutura de servidores')]
for i, (campo, valor) in enumerate(campos):
    tabela_cabecalho.cell(i, 0).text = campo
    tabela_cabecalho.cell(i, 1).text = valor

doc.add_paragraph()  # espaço antes do corpo
doc.add_paragraph('Prezados, vimos por meio deste comunicar...')
```

### Sumário automático (Table of Contents)

`python-docx` não gera o campo de TOC com cálculo automático de página — ele
insere o **campo** `TOC`, que o Word calcula ao abrir (ou com F9). É assim que
se faz:

```python
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

def adicionar_sumario(doc):
    paragrafo = doc.add_paragraph()
    run = paragrafo.add_run()
    fldChar = OxmlElement('w:fldChar')
    fldChar.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = 'TOC \\o "1-3" \\h \\z \\u'
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    r_element = run._r
    r_element.append(fldChar)
    r_element.append(instrText)
    r_element.append(fldChar2)
    r_element.append(fldChar3)
```

Sempre avise o usuário: **"abra o documento e aperte Ctrl+A, F9 (ou clique
direito > Atualizar campo) pra o sumário preencher os números de página."** Isso
não é bug — é como o formato `.docx` funciona, o cálculo de página é do Word, não
do gerador.

## Estilos — usar sempre os nomes nativos do Word

| Uso | Estilo nativo | Não fazer |
| --- | --- | --- |
| Título principal | `Title` | Negrito + fonte 24pt manual num parágrafo Normal |
| Seção | `Heading 1`, `Heading 2`, `Heading 3` | Negrito manual fingindo de título |
| Citação longa | `Quote` ou `Intense Quote` | Itálico solto sem recuo |
| Lista | `List Bullet`, `List Number` | Hífen digitado à mão no início da linha |

Usar o estilo certo (em vez de formatação manual) é o que faz o sumário
automático funcionar, a navegação por título no painel lateral do Word
funcionar, e a exportação pra PDF manter a estrutura semântica (acessibilidade).

## Armadilhas comuns que vale avisar

- Gerar `level=0` pra cada seção (errado — isso cria múltiplos "Title", quebra a
  hierarquia do sumário). Use `level=0` só uma vez, no título do documento.
- Misturar `doc.add_paragraph('texto').bold = True` (não funciona — `bold` é
  propriedade do **run**, não do paragraph) — o jeito certo é
  `p = doc.add_paragraph(); run = p.add_run('texto'); run.bold = True`.
- Esquecer page break entre capa e sumário/corpo — sem isso o sumário "cola" no
  título da capa. Use `doc.add_page_break()`.
- Numeração de página: por padrão `.docx` novo não tem número de página visível —
  precisa adicionar campo `PAGE` no rodapé (`doc.sections[0].footer`), não é
  automático só por ter várias páginas de conteúdo.
