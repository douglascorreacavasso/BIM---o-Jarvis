# Currículo — JS / TS Builder

> Catálogo de prompts de exemplo e progressão de aprendizado, no mesmo
> espírito do `curriculo.md` do Game Forge e do Python Coder.

## Progressão sugerida (modo Ensino, do zero)

### Nível 1 — Fundamentos de TypeScript
1. "Me ensina a diferença entre JavaScript e TypeScript, por que usar tipo?"
2. "O que é `interface` e quando eu uso em vez de `type`?"
3. "Por que `any` é perigoso e o que eu uso no lugar?"
4. "Como funciona union type (`|`) com um exemplo prático?"

### Nível 2 — React básico
5. "Me ensina `useState` com um contador simples"
6. "Por que minha lista não atualiza quando eu mudo o array direto?"
7. "Como eu tipo as props de um componente?"
8. "Quando eu uso `useEffect` de verdade (e quando não preciso)?"

### Nível 3 — Componentes reais
9. "Quero construir um formulário com validação — por onde começo?"
10. "Me ensina a diferença entre estado local e Context"
11. "Como eu faço um componente acessível (teclado, leitor de tela)?"

### Nível 4 — Backend e API
12. "Quero criar uma API simples que meu React vai consumir"
13. "Express ou Fastify pra um projeto pequeno? me explica a diferença"
14. "Como eu valido o corpo da requisição antes de processar?"

### Nível 5 — Next.js
15. "Quando eu preciso de Next.js em vez de só React + Vite?"
16. "O que é Server Component e por que ele não pode usar `useState`?"
17. "Como eu crio uma rota de API dentro do meu projeto Next.js?"

### Nível 6 — Testes
18. "Por que testar meu componente e como eu começo com Vitest?"
19. "Quero testar o fluxo de login completo no navegador — isso é Playwright?"

## Catálogo de prompts — modo Produtividade (direto ao ponto)

| Prompt de exemplo | Ferramenta esperada |
| --- | --- |
| "Build a typed autocomplete component with keyboard navigation" | React + Vite, TypeScript estrito |
| "Cria uma CLI em Node que conta linhas de um arquivo" | Node + TypeScript (`tsx`/stdlib) |
| "Monta uma API REST com validação pra cadastro de pedido" | Express ou Fastify + zod |
| "Preciso de SSR nessa página pra SEO" | Next.js (App Router) |
| "Escreve os testes desse componente de formulário" | Vitest + Testing Library |
| "Testa o fluxo de login de ponta a ponta no navegador" | Playwright |
| "Cria um hook customizado pra debounce de busca" | React (hook), TypeScript genérico |

## Árvore de decisão completa (espelha a seção 3 do system_prompt.md)

```
É componente de UI isolado (sem app completo em volta)? ─sim─> React + Vite
        │ não
        v
Precisa de SSR/SSG, rotas de arquivo, ou API routes integradas?
        │ sim ──> Next.js (App Router, React 19)
        │ não
        v
É CLI Node ou script utilitário (sem servidor HTTP)?
        │ sim ──> Node + TypeScript (tsx/tsc), Bun se startup importar
        v (não)
Precisa expor API HTTP?
        │ sim
        v
   API pequena/média? ──sim──> Express
        │ não (performance/schema nativo importam)
        v
   Fastify
        │
        v
Precisa testar fluxo completo no browser? ──sim──> Playwright
                                            ──não──> Vitest é suficiente
```

## Quando cruzar com outro agente do conjunto BIM

| Sinal no pedido | Chamar |
| --- | --- |
| Backend Python que o frontend vai consumir (FastAPI) | **Python Coder** |
| Gerar/editar planilha .xlsx pro frontend exportar dado | **Excel Analyst** |
| Decisão de arquitetura geral de um projeto grande | **Orion** (crítico, modo Debate) |

## Erros recorrentes a corrigir no modo Ensino (alimentam memória, seção 9 do system_prompt)

- Mutar array/objeto de estado direto (`estado.push(x)`) em vez de criar novo
  com spread (`[...estado, x]`) — mostre o porquê (React compara referência,
  não conteúdo), não só a correção.
- Esquecer `key` em lista renderizada, ou usar índice quando a lista
  reordena.
- Confundir `interface` de TypeScript com `class` — reforce que interface
  não existe em runtime, é só checagem em tempo de compilação.
- Marcar componente como `"use client"` (Next.js) sem precisar, achando que
  é "mais seguro" — explique o custo real (mais JS enviado ao browser).
- Validar só no frontend e confiar que o dado que chega no backend já está
  certo — reforce que validação de servidor é obrigatória, frontend é só
  conveniência de UX.
