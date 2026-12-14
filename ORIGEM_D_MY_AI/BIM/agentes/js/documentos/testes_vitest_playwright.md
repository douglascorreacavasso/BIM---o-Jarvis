# Base de conhecimento — Testes: Vitest e Playwright

## Quando usar Vitest

- Teste unitário (função pura) ou de componente isolado, sem precisar de
  browser real.
- Já é o padrão de fato em projetos Vite/React modernos (mais rápido que
  Jest, configuração mais simples quando o projeto já usa Vite).

## Quando usar Playwright

- Teste E2E (end-to-end) — fluxo completo de usuário no browser real:
  clicar, navegar, preencher formulário, ver resultado renderizado.
- Precisa testar em múltiplos browsers (Chromium, Firefox, WebKit) com a
  mesma suíte.

## Setup Vitest

```bash
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom
```

```typescript
// vite.config.ts
export default defineConfig({
  test: {
    environment: "jsdom",
    globals: true,
  },
});
```

## Teste unitário (função pura)

```typescript
// soma.test.ts
import { describe, it, expect } from "vitest";
import { somar } from "./soma";

describe("somar", () => {
  it("soma dois números positivos", () => {
    expect(somar(2, 3)).toBe(5);
  });

  it("soma com número negativo", () => {
    expect(somar(5, -3)).toBe(2);
  });
});
```

**Rodar:** `npx vitest` (modo watch) ou `npx vitest run` (uma vez só, CI).

## Teste de componente React

```tsx
// Autocomplete.test.tsx
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { Autocomplete } from "./Autocomplete";

describe("Autocomplete", () => {
  it("filtra opções conforme digita", () => {
    render(<Autocomplete opcoes={["Maçã", "Banana", "Manga"]} aoSelecionar={vi.fn()} />);
    const input = screen.getByRole("combobox");
    fireEvent.change(input.querySelector("input")!, { target: { value: "Ma" } });
    expect(screen.getByText("Maçã")).toBeInTheDocument();
    expect(screen.queryByText("Banana")).not.toBeInTheDocument();
  });

  it("navega com seta e seleciona com Enter", () => {
    const aoSelecionar = vi.fn();
    render(<Autocomplete opcoes={["Maçã", "Banana"]} aoSelecionar={aoSelecionar} />);
    const inputEl = screen.getByRole("combobox").querySelector("input")!;
    fireEvent.change(inputEl, { target: { value: "a" } });
    fireEvent.keyDown(inputEl, { key: "ArrowDown" });
    fireEvent.keyDown(inputEl, { key: "Enter" });
    expect(aoSelecionar).toHaveBeenCalledWith("Maçã");
  });
});
```

Use `getByRole` em vez de `getByTestId` sempre que possível — testa o que o
usuário/leitor de tela de fato percebe, não um atributo artificial só pra
teste.

## Mock de chamada de API

```typescript
import { vi } from "vitest";

vi.mock("./api", () => ({
  buscarPedidos: vi.fn().mockResolvedValue([{ id: "1", valor: 100 }]),
}));
```

## Setup Playwright

```bash
npm init playwright@latest
```

```typescript
// tests/login.spec.ts
import { test, expect } from "@playwright/test";

test("usuário consegue fazer login", async ({ page }) => {
  await page.goto("http://localhost:3000/login");
  await page.getByLabel("Email").fill("usuario@exemplo.com");
  await page.getByLabel("Senha").fill("senha123");
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page.getByText("Bem-vindo")).toBeVisible();
});
```

**Rodar:** `npx playwright test` (headless) ou `npx playwright test --ui`
(modo interativo, ótimo pra depurar visualmente o que está acontecendo).

## Seletores Playwright — prefira por papel/texto, não CSS frágil

```typescript
// Evite — quebra se a classe CSS mudar
await page.click(".btn-primary-submit-form-v2");

// Prefira — resiliente a mudança de estilo
await page.getByRole("button", { name: "Enviar" }).click();
```

## Esperar elemento de forma correta (sem `sleep` arbitrário)

```typescript
// Evite
await page.waitForTimeout(3000); // adivinha quanto tempo vai demorar

// Prefira — espera o elemento de verdade aparecer
await expect(page.getByText("Carregado")).toBeVisible({ timeout: 5000 });
```

## Quando ter os dois (Vitest + Playwright no mesmo projeto)

Padrão comum: Vitest pra lógica de negócio e componentes isolados (rápido,
roda em milissegundos, parte do ciclo de desenvolvimento normal); Playwright
pra um conjunto menor de fluxos críticos de ponta a ponta (login, checkout,
fluxo principal) que você não quer descobrir quebrado só em produção.

## Armadilhas comuns que vale avisar

- Testar implementação interna (estado privado de hook) em vez de
  comportamento observável pelo usuário — quebra o teste a cada refactor
  sem mudança de comportamento real.
- Suíte Playwright sem isolamento entre testes (depende de estado deixado
  por teste anterior) — cada teste deve poder rodar isolado e em qualquer
  ordem.
- Mockar tanta coisa no teste unitário que ele para de testar algo
  significativo — se o mock já decide o resultado, o teste não verifica
  nada de fato.
- Rodar suíte Playwright completa a cada commit pequeno sem necessidade —
  considere rodar suíte rápida (Vitest) no pre-commit e Playwright só no CI/
  antes de merge.
