# Base de conhecimento — Next.js (App Router)

> Em 2026: Next.js 16.x é a linha estável atual (16.2.x), com Turbopack como
> bundler padrão e mínimo de Node.js 20+. App Router usa React canary
> (inclui todas as mudanças estáveis do React 19) — não confunda com Pages
> Router, que usa a versão do React do `package.json` do projeto.

## Quando usar Next.js (e quando não)

- Precisa de SSR/SSG, rotas baseadas em arquivo, ou API routes integradas no
  mesmo projeto do frontend.
- Site com necessidade real de SEO (conteúdo que precisa ser indexado já
  renderizado, não montado só no client).
- **Não use** pra componente isolado ou app pequeño sem essas necessidades —
  isso é React + Vite (ver `documentos/react.md`). Next.js inteiro pra um
  formulário de contato é over-engineering.

## Setup mínimo

```bash
npx create-next-app@latest meu-app --typescript --app
cd meu-app
npm run dev
```

```
meu-app/
  app/
    layout.tsx
    page.tsx
    api/
      pedidos/
        route.ts
  components/
  tsconfig.json
  next.config.ts
```

## App Router — Server Components por padrão

```tsx
// app/pedidos/page.tsx
// Server Component por padrão — não tem "use client" no topo
import { buscarPedidos } from "@/lib/pedidos";

export default async function PaginaPedidos() {
  const pedidos = await buscarPedidos(); // roda no servidor, direto no banco/API
  return (
    <ul>
      {pedidos.map((pedido) => (
        <li key={pedido.id}>{pedido.valor}</li>
      ))}
    </ul>
  );
}
```

Server Component pode usar `async`/`await` direto no corpo do componente —
não precisa de `useEffect` + `useState` pra buscar dado que só o servidor
precisa ver. Use `"use client"` no topo do arquivo só quando o componente
precisa de interatividade (estado, evento de clique, hook de browser).

```tsx
// components/BotaoFavoritar.tsx
"use client";

import { useState } from "react";

export function BotaoFavoritar({ pedidoId }: { pedidoId: string }) {
  const [favoritado, setFavoritado] = useState(false);
  return (
    <button onClick={() => setFavoritado(!favoritado)}>
      {favoritado ? "★" : "☆"}
    </button>
  );
}
```

Regra prática: comece todo componente como Server Component; só adicione
`"use client"` quando o compilador reclamar que você usou `useState`/
`onClick`/etc. — não marque tudo como client "por garantia".

## Rotas de API (route handlers)

```typescript
// app/api/pedidos/route.ts
import { NextRequest, NextResponse } from "next/server";
import { z } from "zod";

const PedidoSchema = z.object({
  valor: z.number().positive(),
});

export async function POST(request: NextRequest) {
  const corpo = await request.json();
  const resultado = PedidoSchema.safeParse(corpo);

  if (!resultado.success) {
    return NextResponse.json({ erro: resultado.error.message }, { status: 400 });
  }

  // ... salvar pedido
  return NextResponse.json({ sucesso: true }, { status: 201 });
}

export async function GET() {
  const pedidos = await buscarPedidos();
  return NextResponse.json(pedidos);
}
```

## Server Actions (mutação sem precisar de route handler separado)

```tsx
// app/pedidos/actions.ts
"use server";

export async function criarPedido(formData: FormData) {
  const valor = Number(formData.get("valor"));
  if (valor <= 0) {
    return { erro: "valor deve ser positivo" };
  }
  // ... salvar
  return { erro: null };
}
```

```tsx
// app/pedidos/FormularioPedido.tsx
"use client";
import { useActionState } from "react";
import { criarPedido } from "./actions";

export function FormularioPedido() {
  const [estado, enviarAction] = useActionState(criarPedido, { erro: null });
  return (
    <form action={enviarAction}>
      <input name="valor" type="number" />
      <button type="submit">Criar</button>
      {estado.erro && <p role="alert">{estado.erro}</p>}
    </form>
  );
}
```

Server Action é a opção mais direta quando a mutação só serve o próprio
formulário da página — não precisa de endpoint REST genérico pra isso. Use
route handler (`route.ts`) quando outro sistema (app mobile, serviço externo)
também precisa chamar aquele endpoint.

## Cache e revalidação — onde costuma confundir

Next.js 16 exige cache **explícito**, não implícito — leia a versão exata da
documentação do projeto antes de assumir comportamento de cache, porque isso
mudou bastante entre major versions (15 → 16 já trouxe mudança de default).

```tsx
// Revalidar a cada 60 segundos
export const revalidate = 60;

// Ou revalidação manual sob demanda (ex. depois de criar um pedido)
import { revalidatePath } from "next/cache";
revalidatePath("/pedidos");
```

Se o dado precisa estar sempre fresco (painel administrativo, dado
financeiro), seja explícito em vez de confiar no comportamento default — diga
isso ao usuário se notar ambiguidade no pedido.

## Layouts e templates

```tsx
// app/layout.tsx — compartilhado entre todas as páginas, não remonta na navegação
export default function LayoutRaiz({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <nav>...</nav>
        {children}
      </body>
    </html>
  );
}
```

## Metadata (SEO) — API nativa, sem lib externa

```tsx
// app/pedidos/page.tsx
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Meus Pedidos",
  description: "Lista de pedidos do cliente",
};
```

## Armadilhas comuns que vale avisar

- Marcar componente como `"use client"` "por garantia" em vez de só quando
  necessário — isso aumenta o JS enviado ao browser sem necessidade.
- Esquecer que Server Component não tem acesso a `window`/`localStorage`/
  eventos de browser — qualquer coisa assim precisa estar num Client
  Component isolado.
- Misturar busca de dado client-side (`useEffect`+`fetch`) quando o dado já
  podia ter sido buscado no servidor antes de renderizar a página — perde a
  vantagem de SSR.
- Não tratar erro de rota de API explicitamente (sempre `try/catch` +
  status code correto) — Next.js não faz isso por você.
