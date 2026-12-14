# Base de conhecimento — Acadêmico / Científico (ABNT)

> Versão de referência: **ABNT NBR 14724** (trabalhos acadêmicos), **NBR 6023**
> (referências), **NBR 10520** (citações). Use pra TCC, artigo científico,
> monografia, dissertação, resumo acadêmico — qualquer coisa que vai ser
> avaliada por professor/banca com exigência de norma.

## Quando recomendar este formato

- O usuário menciona TCC, artigo, monografia, dissertação, dissertação, banca,
  orientador, ou pede explicitamente "formato ABNT"/"norma acadêmica".
- **Não confundir com `escolar.md`** — trabalho de ensino fundamental/médio
  pedido pelo professor sem exigência de norma vai no formato escolar, mais
  simples. Pergunte se não estiver claro: "é pra faculdade com norma ABNT, ou
  é trabalho de escola mais simples?"

## Estrutura obrigatória (elementos pré-textuais, textuais, pós-textuais)

```
PRÉ-TEXTUAIS
  Capa
  Folha de rosto
  Folha de aprovação (se for defesa)
  Resumo (português) + Abstract (inglês) com palavras-chave
  Sumário

TEXTUAIS
  1. Introdução
  2. Desenvolvimento (referencial teórico, metodologia, resultados)
  3. Conclusão

PÓS-TEXTUAIS
  Referências (NBR 6023, ordem alfabética)
  Apêndices / Anexos (se houver)
```

Sempre pergunte qual elemento o usuário já tem pronto (já tem capa? já tem
resumo?) antes de gerar do zero — evita duplicar trabalho.

## Formatação física padrão ABNT

| Item | Especificação |
| --- | --- |
| Fonte | Arial ou Times New Roman, tamanho 12 (citações longas e notas: 10) |
| Espaçamento | 1,5 entre linhas (citação longa: simples) |
| Margens | Superior/esquerda: 3cm — Inferior/direita: 2cm |
| Parágrafo | Recuo de 1,25cm na primeira linha |
| Numeração de página | Canto superior direito, a partir da primeira folha textual |

```python
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_LINE_SPACING

doc = Document()
secao = doc.sections[0]
secao.top_margin = Cm(3)
secao.left_margin = Cm(3)
secao.bottom_margin = Cm(2)
secao.right_margin = Cm(2)

estilo_normal = doc.styles['Normal']
estilo_normal.font.name = 'Arial'
estilo_normal.font.size = Pt(12)
estilo_normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
estilo_normal.paragraph_format.first_line_indent = Cm(1.25)
```

## Citações (NBR 10520)

- **Citação curta** (até 3 linhas): entre aspas, no corpo do texto.
  `Segundo Silva (2024, p. 45), "o modelo de propagação..."`.
- **Citação longa** (mais de 3 linhas): parágrafo separado, recuo de 4cm da
  margem esquerda, fonte menor (10), sem aspas, espaçamento simples.
- **Citação indireta** (paráfrase): só o sobrenome do autor e ano, sem aspas.
  `Conforme Silva (2024), a propagação Hebbiana...`

```python
def adicionar_citacao_longa(doc, texto, autor_ano):
    p = doc.add_paragraph(texto)
    p.paragraph_format.left_indent = Cm(4)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    for run in p.runs:
        run.font.size = Pt(10)
    fonte = doc.add_paragraph(f'({autor_ano})')
    fonte.alignment = WD_ALIGN_PARAGRAPH.RIGHT
```

## Referências (NBR 6023) — formato por tipo de fonte

```
LIVRO:
SOBRENOME, Nome. Título: subtítulo. Edição. Cidade: Editora, ano.

ARTIGO EM PERIÓDICO:
SOBRENOME, Nome. Título do artigo. Nome do Periódico, Cidade, v. X, n. Y,
p. inicial-final, mês/ano.

SITE/PÁGINA WEB:
SOBRENOME, Nome (ou ORGANIZAÇÃO). Título da página. Disponível em: <URL>.
Acesso em: dia mês ano.
```

Ordem: alfabética pelo sobrenome do primeiro autor, alinhamento à esquerda
(sem recuo de parágrafo, diferente do corpo do texto), espaçamento simples
entre linhas da mesma referência e 1,5 entre referências diferentes.

## Sumário automático com numeração ABNT (1, 1.1, 1.1.1)

Use os estilos nativos `Heading 1/2/3` (não numeração manual digitada) — assim
o Word numera e o sumário automático (`TOC`, ver `relatorios_memorandos.md`)
funciona. Para forçar a numeração decimal (1, 1.1, 1.1.1) automaticamente, é
mais confiável configurar a **lista multinível vinculada aos estilos de
título** direto no Word (Início > Lista de Múltiplos Níveis > Vincular a
estilo) do que tentar via `python-docx` puro — avise o usuário desse passo
manual se ele pedir numeração automática de seção.

## Armadilhas comuns que vale avisar

- Resumo acadêmico tem **limite de palavras** (geralmente 150-500, a instituição
  define) e não pode ter citação direta nem parágrafo — é texto corrido único.
  Não confundir com o "resumo de livro" do formato escolar.
- Citação de site sem data de acesso é erro comum — sempre pergunte/preencha a
  data de acesso, é obrigatória na NBR 6023 pra fonte online.
- Inglês: "Abstract" não é tradução literal do resumo — geralmente é versão mais
  concisa e term técnico em inglês, não tradução automática palavra por palavra.
- Cada instituição tem variações sobre a norma-base (algumas pedem fonte 11,
  outras formatos de capa diferentes) — sempre cheque se o usuário tem o manual
  específico da faculdade antes de travar tudo no padrão genérico ABNT.
