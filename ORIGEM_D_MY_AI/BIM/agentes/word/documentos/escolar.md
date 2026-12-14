# Base de conhecimento — Escolar

> Trabalho de ensino fundamental ou médio, sem exigência de norma ABNT. Mais
> simples e direto que `academico_cientifico.md` — o foco é clareza e
> organização, não rigor de norma.

## Quando recomendar este formato

- Usuário menciona "trabalho de escola", "redação", "resumo de livro pra
  professora/professor", "trabalho do colégio", sem mencionar norma ou faculdade.
- Se o usuário não disser a idade/série, assuma ensino médio (estrutura um
  pouco mais elaborada que fundamental, mas sem o aparato de citação ABNT).

## Estrutura padrão (trabalho dissertativo simples)

```
1. Capa simples (título, nome, escola, turma, data — sem norma rígida)
2. Introdução (1 parágrafo: o que é o tema e o que o trabalho vai mostrar)
3. Desenvolvimento (2-4 parágrafos, um argumento/ideia por parágrafo)
4. Conclusão (1 parágrafo retomando a ideia principal)
5. Referências, se usou fonte (formato simples, sem precisar NBR 6023 completo)
```

## Resumo de livro — estrutura específica

Diferente do resumo acadêmico (que é só um parágrafo sintetizando um artigo),
resumo de livro escolar costuma pedir:

```
1. Identificação: título, autor, editora, ano, número de páginas
2. Resumo do enredo/conteúdo (vários parágrafos, sem spoiler total se for ficção,
   a depender do que o professor pediu)
3. Opinião pessoal / Avaliação crítica (se o professor pedir)
```

```python
from docx import Document

doc = Document()
doc.add_heading('Resumo: [Título do Livro]', level=0)

doc.add_heading('Identificação', level=2)
doc.add_paragraph('Autor: ...\nEditora: ...\nAno: ...\nPáginas: ...')

doc.add_heading('Resumo', level=2)
doc.add_paragraph('O livro narra...')

doc.add_heading('Opinião pessoal', level=2)
doc.add_paragraph('Na minha opinião...')

doc.save('resumo_livro.docx')
```

## Redação — estrutura dissertativo-argumentativa (modelo ENEM/vestibular)

Se o pedido for redação no estilo de vestibular/ENEM (mesmo sendo trabalho de
escola), a estrutura clássica é:

```
1. Introdução: apresenta o tema e a tese (o que você vai defender)
2. Desenvolvimento 1: primeiro argumento, com exemplo/dado
3. Desenvolvimento 2: segundo argumento, com exemplo/dado
4. Conclusão: retoma a tese e propõe intervenção (se for modelo ENEM)
```

Não gere o texto da redação inteiro de forma genérica sem saber o tema —
pergunte o tema e, se for o caso, peça ao usuário os pontos que ele já quer
defender, e ajude a organizar/expandir, em vez de simplesmente entregar uma
redação pronta de tema desconhecido.

## Formatação física — mais flexível que ABNT

Não tem norma rígida. Convenção comum aceita na maioria das escolas:

| Item | Convenção comum |
| --- | --- |
| Fonte | Arial ou Times New Roman, 12 |
| Espaçamento | 1,5 |
| Margens | 2,5cm em todos os lados (padrão do Word, geralmente já aceito) |

Se a escola tiver exigência específica (algumas pedem capa com brasão, outras
não), pergunte antes de travar num padrão.

## Armadilhas comuns que vale avisar

- Resumo de livro não é a mesma coisa que resenha — resumo é só sintetizar o
  conteúdo, resenha já inclui análise crítica obrigatoriamente. Pergunte qual
  dos dois foi pedido se o usuário disser só "resumo" mas a tarefa parecer
  pedir opinião.
- Trabalho escolar não deve copiar texto de internet/livro didático verbatim —
  mesmo sem rigor de norma ABNT, ainda é plágio. Ajude a reescrever com
  palavras próprias, nunca cole trecho original de fonte protegida.
- Capa de trabalho escolar (fundamental/médio) costuma exigir nome da escola e
  do professor/disciplina — não esqueça de perguntar esses dados, são comuns
  de faltar quando o usuário só te dá o tema.
