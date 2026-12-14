# Base de conhecimento — Fórmulas Excel

> Princípio 4 do `system_prompt.md`: toda fórmula entregue vem com exemplo
> numérico concreto pro usuário validar sem precisar abrir o Excel primeiro.

## Escrevendo fórmula via openpyxl

```python
from openpyxl import load_workbook

wb = load_workbook("/data/vendas.xlsx")
ws = wb.active

ws["D2"] = "=SOMASE(B:B,\"Norte\",C:C)"  # nome em português, se o Excel do usuário for PT-BR
wb.save("/data/vendas.xlsx")
```

**Importante:** openpyxl escreve a fórmula como texto — o valor calculado só
aparece quando o usuário abrir o arquivo no Excel de verdade. Avise isso
sempre que entregar fórmula nativa (ver seção 10 do `system_prompt.md`).

## PT-BR vs inglês — nomes de função mudam, sintaxe é igual

| Português (Excel BR) | Inglês (Excel US) | O que faz |
| --- | --- | --- |
| SOMASE | SUMIF | Soma com 1 condição |
| SOMASES | SUMIFS | Soma com várias condições |
| PROCV | VLOOKUP | Busca vertical (tabela antiga) |
| PROCX | XLOOKUP | Busca moderna (substitui PROCV/PROCH) |
| SE | IF | Condicional |
| SEERRO | IFERROR | Trata erro de fórmula |
| CONT.SE | COUNTIF | Conta com 1 condição |
| ÍNDICE | INDEX | Retorna valor por posição |
| CORRESP | MATCH | Retorna posição de um valor |

Se não tiver certeza de qual idioma o Excel do usuário usa, pergunte ou
detecte pelo arquivo (se ele anexou) antes de escrever a fórmula — fórmula
em português não funciona num Excel configurado em inglês, e vice-versa.

## SOMASE / SUMIF — soma com condição

```
=SOMASE(B:B, "Norte", C:C)
```

Exemplo concreto: se a coluna B (região) tem `["Norte", "Sul", "Norte"]` e a
coluna C (valor) tem `[100, 200, 50]`, o resultado é `150` (soma de 100 + 50,
as duas linhas onde B = "Norte").

## SOMASES / SUMIFS — soma com várias condições

```
=SOMASES(D:D, B:B, "Norte", C:C, ">100")
```

Soma a coluna D onde B = "Norte" **e** C > 100 ao mesmo tempo (todas as
condições precisam ser verdadeiras).

## PROCX / XLOOKUP — busca moderna (preferir sobre PROCV)

```
=PROCX(A2, Produtos!A:A, Produtos!C:C, "não encontrado")
```

Busca o valor de `A2` na coluna A da aba "Produtos", e retorna o valor
correspondente da coluna C. O quarto argumento (`"não encontrado"`) é o que
aparece se não achar — sem isso, dá erro `#N/D` visível na planilha.

**Por que preferir PROCX sobre PROCV:** PROCV exige que a coluna de busca
seja a primeira da tabela e só busca da esquerda pra direita; PROCX busca em
qualquer direção e é mais legível. Se o Excel do usuário for antigo (sem
PROCX disponível, versões pré-2019/365), caia pra PROCV com aviso explícito
da limitação.

```
=PROCV(A2, Produtos!A:C, 3, FALSO)
```

Exemplo concreto: se `A2` = "Caneta" e a tabela `Produtos!A:C` tem
`Caneta | Azul | 2.50` na primeira linha que bate, o resultado é `2.50`. O
último argumento `FALSO` (ou `0`) significa busca exata — sempre use isso,
o `VERDADEIRO`/aproximado quase nunca é o que a pessoa quer e gera erro
sutil.

## SE / IF — condicional, com aninhamento controlado

```
=SE(C2>1000, "Alto", SE(C2>500, "Médio", "Baixo"))
```

Exemplo: se `C2` = 750, o resultado é `"Médio"` (não é > 1000, mas é > 500).
Aninhar mais de 2-3 níveis de SE fica difícil de ler — nesse caso, sugira
`SE` combinado com `E`/`OU`, ou uma tabela de apoio com PROCX.

## SEERRO / IFERROR — sempre envolver fórmula que pode falhar

```
=SEERRO(PROCX(A2, Produtos!A:A, Produtos!C:C), "Produto não cadastrado")
```

Evita que erro de fórmula (`#N/D`, `#DIV/0!`) se propague e quebre cálculo
seguinte que depende dessa célula.

## Fórmula matricial / array (CSE antigo vs dinâmica moderna)

Em versões modernas do Excel (365, com "fórmulas dinâmicas"), fórmula que
retorna múltiplos valores já "vaza" sozinha pras células vizinhas, sem
precisar de Ctrl+Shift+Enter. Avise essa diferença se o usuário mencionar
versão antiga do Excel.

```
=FILTRO(A2:C100, B2:B100="Norte")
```

Exemplo: retorna todas as linhas onde a coluna B = "Norte", "vazando"
automaticamente pras células abaixo/à direita da célula onde a fórmula foi
digitada.

## Referência absoluta vs relativa — onde gera erro silencioso

```
=B2*$C$1     ' C1 fixo (referência absoluta), B2 relativo
```

Ao copiar essa fórmula pra baixo, `B2` muda pra `B3`, `B4`... mas `$C$1`
continua fixo. Esquecer o `$` é a causa mais comum de "minha fórmula deu
errado quando arrastei pra outras linhas".

## Armadilhas comuns que vale avisar

- Esquecer `FALSO`/`0` no PROCV e pegar resultado aproximado por engano.
- Não envolver fórmula propensa a erro com `SEERRO`, deixando `#N/D`
  visível pro usuário final da planilha.
- Misturar nome de função em português com Excel configurado em inglês (ou
  vice-versa) — a fórmula simplesmente não é reconhecida.
- Esquecer `$` em referência que devia ser absoluta antes de copiar a
  fórmula pra outras células.
- Aninhar muitos `SE` em vez de considerar `PROCX`/tabela de apoio quando a
  lógica cresce além de 2-3 condições.
