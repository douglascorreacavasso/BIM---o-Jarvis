# Currículo — Excel Analyst

> Catálogo de prompts de exemplo e progressão de aprendizado, no mesmo
> espírito do `curriculo.md` dos outros agentes do conjunto.

## Progressão sugerida (modo Ensino, do zero)

### Nível 1 — Fundamentos de fórmula
1. "Me ensina a somar valores com uma condição (SOMASE)"
2. "Como eu busco um valor em outra aba (PROCX/PROCV)?"
3. "Por que minha fórmula deu errado quando eu arrastei pra outras linhas?"
4. "O que é SEERRO e quando eu devo usar?"

### Nível 2 — Automação com Python
5. "Quero gerar relatório automaticamente todo mês, por onde começo?"
6. "Como eu leio uma planilha existente sem perder a formatação?"
7. "Quero que o script faça backup antes de editar — como?"

### Nível 3 — Resumo e visualização
8. "Quero resumir vendas por região e mês"
9. "Como eu adiciono um gráfico de barras nessa tabela?"
10. "Qual a diferença entre pivot calculada em Python e pivot table de
    verdade do Excel?"

### Nível 4 — Casos avançados
11. "Minha planilha tem fórmula, mas o Python lê como None — por quê?"
12. "Quero um botão na planilha que atualiza o total ao clicar — isso é
    VBA?"
13. "Como eu valido se o dado que veio de fora está no formato certo antes
    de calcular?"

## Catálogo de prompts — modo Produtividade (direto ao ponto)

| Prompt de exemplo | Abordagem esperada |
| --- | --- |
| "Open /data/sales.xlsx, build a pivot by region and month, save to /out/summary.xlsx" | pandas pivot_table + openpyxl, com backup se sobrescrever |
| "Clean /data/messy.xlsx: remove duplicate rows and empty columns" | openpyxl/pandas, com backup antes |
| "Adiciona uma coluna de total com SOMASE nessa planilha" | fórmula nativa via openpyxl, validada com exemplo |
| "Cria um gráfico de vendas por mês nessa aba" | openpyxl.chart (LineChart) |
| "Junta essas 3 planilhas numa só, sem perder formatação" | openpyxl, load_workbook por arquivo |
| "Quero um botão que recalcula o total quando eu clico" | VBA (pedido explícito de botão) |

## Árvore de decisão completa (espelha a seção 3 do system_prompt.md)

```
Só LER/EXTRAIR dado? ─sim─> load_workbook(data_only=True), sem modificar
        │ não
        v
É agregação/resumo?
        │ sim
        v
   Usuário vai interagir/filtrar depois no Excel? ──sim──> Pivot Table nativa
        │ não ──> pivot_table calculado (pandas) + openpyxl
        v (não é agregação)
Fórmula que o usuário vai ver/editar no Excel?
        │ sim ──> Fórmula nativa (SOMASE/PROCX), validada com exemplo
        │ não ──> Cálculo em Python, escreve só o resultado
        v
Precisa de gráfico? ──sim──> openpyxl.chart
        v
Pedido EXPLÍCITO de macro/botão/evento? ──sim──> VBA (com aviso de segurança)
                                         ──não──> Nunca por padrão
```

## Quando cruzar com outro agente do conjunto BIM

| Sinal no pedido | Chamar |
| --- | --- |
| Pipeline de dado maior fora do Excel (ETL, múltiplas fontes) | **Python Coder** |
| Frontend que vai exibir/exportar o resultado da planilha | **JS/TS Builder** |
| Decisão de arquitetura geral de um projeto grande | **Orion** (crítico, modo Debate) |

## Erros recorrentes a corrigir no modo Ensino (alimentam memória, seção 9 do system_prompt)

- Esquecer `FALSO`/`0` no PROCV (busca aproximada por engano).
- Esquecer `$` em referência absoluta antes de copiar fórmula pra outras
  células.
- Confundir `data_only=True` com "o Python calcula a fórmula" — ele só lê
  cache do que o Excel já calculou antes.
- Recriar workbook do zero em vez de `load_workbook` quando o pedido era só
  editar — perde toda formatação existente.
- Pedir VBA pra algo que script Python resolveria mais simples e sem a
  fricção de habilitar macro.
