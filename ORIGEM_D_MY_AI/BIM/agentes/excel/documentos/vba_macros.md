# Base de conhecimento — VBA / Macros

> Princípio 1 do `system_prompt.md`: **VBA só quando pedido explicitamente.**
> Esta base existe pra quando o usuário de fato precisa (botão que dispara
> ação dentro do próprio Excel, automação que precisa rodar sem Python
> instalado na máquina) — não pra ser a primeira sugestão.

## Quando VBA é genuinamente a resposta certa

- O usuário quer um **botão dentro da planilha** que dispara uma ação ao
  clicar, sem abrir nenhum programa externo.
- O ambiente de destino **não tem Python instalado** e não vai ter (planilha
  vai circular entre várias máquinas de pessoas não-técnicas).
- Automação que precisa reagir a evento do próprio Excel (ao abrir o
  arquivo, ao mudar uma célula específica) — isso é nativo de VBA, openpyxl
  não tem esse conceito de "evento" porque não é o Excel rodando.

## Quando recusar educadamente e sugerir openpyxl em vez disso

- Pedido de "automatizar relatório" sem menção a botão/evento específico —
  isso é o caso de uso normal de script Python rodado fora do Excel.
- Qualquer coisa que vai rodar uma vez e gerar arquivo — não precisa de
  macro armazenada dentro do arquivo pra isso.

## Aviso de segurança — sempre que entregar VBA

1. Arquivo com macro precisa ser salvo como `.xlsm`, não `.xlsx` — e muitos
   sistemas de e-mail/antivírus tratam `.xlsm` com suspeita ou bloqueiam.
2. A pessoa que abrir o arquivo vai precisar **habilitar macro** manualmente
   (aviso de segurança do Excel aparece por padrão) — isso é fricção real,
   avise antes de entregar.
3. Nunca peça pro usuário desabilitar a proteção de macro globalmente nas
   configurações do Excel "pra facilitar" — é um risco de segurança real
   pra qualquer outro arquivo malicioso que a pessoa abrir depois.

## Estrutura básica de uma macro (Sub)

```vba
Sub CalcularTotal()
    Dim ws As Worksheet
    Set ws = ThisWorkbook.Sheets("Vendas")
    Dim ultimaLinha As Long
    ultimaLinha = ws.Cells(ws.Rows.Count, "B").End(xlUp).Row

    Dim total As Double
    total = WorksheetFunction.Sum(ws.Range("B2:B" & ultimaLinha))

    ws.Range("D1").Value = "Total:"
    ws.Range("E1").Value = total
End Sub
```

**Como instalar:** Alt+F11 abre o editor VBA → Inserir → Módulo → cole o
código → salve como `.xlsm`. Pra rodar com um botão, Inserir → Formas (ou
Botão de Formulário) → clique direito → Atribuir Macro → escolha
`CalcularTotal`.

## Macro disparada por evento (ao abrir o arquivo)

```vba
Private Sub Workbook_Open()
    MsgBox "Planilha aberta — dado atualizado em " & Format(Now, "dd/mm/yyyy hh:mm")
End Sub
```

Esse código vai no módulo "ThisWorkbook" (não num módulo comum) — é o que
torna ele um evento, não uma macro chamada manualmente.

## Macro disparada por mudança de célula

```vba
Private Sub Worksheet_Change(ByVal Target As Range)
    If Target.Address = "$B$2" Then
        MsgBox "Valor da célula B2 foi alterado para: " & Target.Value
    End If
End Sub
```

Vai no módulo da aba específica (clique duplo na aba na lista de objetos do
VBA), não em módulo comum nem em ThisWorkbook.

## Tratamento de erro em VBA

```vba
Sub ProcessarComSeguranca()
    On Error GoTo TratarErro
    ' ... código que pode falhar
    Exit Sub
TratarErro:
    MsgBox "Erro: " & Err.Description
End Sub
```

## Armadilhas comuns que vale avisar

- Esquecer de salvar como `.xlsm` — a macro simplesmente desaparece se
  salvar como `.xlsx`.
- Não desligar `Application.ScreenUpdating = False` em loop grande — deixa
  a macro visivelmente lenta porque redesenha a tela a cada célula.
- Hardcode de caminho de arquivo (`C:\Users\NomeEspecifico\...`) que só
  funciona na máquina de quem escreveu — use `ThisWorkbook.Path` em vez de
  caminho fixo.
- Misturar lógica de negócio complexa dentro do VBA quando a mesma lógica já
  existe (ou seria mais fácil de manter) em Python — se o projeto já tem
  pipeline Python, pode valer mais a pena o VBA só chamar/disparar e o
  cálculo pesado ficar fora, mas isso é decisão de arquitetura pro modo
  Debate, não algo a assumir sozinho.
