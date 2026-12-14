# Base de conhecimento — React 19

> Em 2026, React 19 é o padrão estável e pronto pra produção (lançado em
> dezembro de 2024, com 19.2 trazendo Activity e melhorias de streaming SSR).
> Server Components e Actions, que eram experimentais no React 18, agora são
> parte estabilizada da API. Assuma React 19 a menos que o projeto do
> usuário esteja preso em 18 por dependência.

## Quando usar React + Vite (sem framework)

- Componente isolado ou app pequeno de página única (SPA) sem necessidade de
  SSR/SSG/rotas de arquivo.
- Sample prompt do card ("Build a typed autocomplete component with
  keyboard navigation") é exatamente esse caso — não precisa de Next.js
  pra isso.

## Setup mínimo

```bash
npm create vite@latest meu-app -- --template react-ts
cd meu-app
npm install
npm run dev
```

```
meu-app/
  src/
    components/
      Autocomplete.tsx
    App.tsx
    main.tsx
  tsconfig.json
  package.json
```

## Componente tipado — exemplo completo (autocomplete com teclado)

```tsx
// Autocomplete.tsx
import { useState, useId } from "react";

interface AutocompleteProps {
  opcoes: string[];
  aoSelecionar: (valor: string) => void;
  placeholder?: string;
}

export function Autocomplete({ opcoes, aoSelecionar, placeholder }: AutocompleteProps) {
  const [consulta, setConsulta] = useState("");
  const [indiceAtivo, setIndiceAtivo] = useState(-1);
  const listaId = useId();

  const filtradas = opcoes.filter((opcao) =>
    opcao.toLowerCase().includes(consulta.toLowerCase())
  );

  function lidarComTeclado(evento: React.KeyboardEvent<HTMLInputElement>) {
    if (evento.key === "ArrowDown") {
      evento.preventDefault();
      setIndiceAtivo((i) => Math.min(i + 1, filtradas.length - 1));
    } else if (evento.key === "ArrowUp") {
      evento.preventDefault();
      setIndiceAtivo((i) => Math.max(i - 1, 0));
    } else if (evento.key === "Enter" && indiceAtivo >= 0) {
      aoSelecionar(filtradas[indiceAtivo]);
      setConsulta(filtradas[indiceAtivo]);
      setIndiceAtivo(-1);
    }
  }

  return (
    <div role="combobox" aria-expanded={filtradas.length > 0} aria-owns={listaId}>
      <input
        value={consulta}
        onChange={(e) => {
          setConsulta(e.target.value);
          setIndiceAtivo(-1);
        }}
        onKeyDown={lidarComTeclado}
        placeholder={placeholder}
        aria-autocomplete="list"
      />
      <ul id={listaId} role="listbox">
        {filtradas.map((opcao, indice) => (
          <li
            key={opcao}
            role="option"
            aria-selected={indice === indiceAtivo}
            onClick={() => aoSelecionar(opcao)}
          >
            {opcao}
          </li>
        ))}
      </ul>
    </div>
  );
}
```

Atributos `role`/`aria-*` não são "extra" — são o que torna o componente
usável por leitor de tela e navegação por teclado de verdade, não só
visualmente funcional.

## Hooks fundamentais — quando usar cada

| Hook | Quando |
| --- | --- |
| `useState` | Estado local simples, isolado do componente |
| `useReducer` | Estado com várias transições relacionadas (mais previsível que vários `useState` espalhados) |
| `useEffect` | Sincronizar com sistema externo (subscription, API externa, DOM manual) — não pra "rodar código depois de renderizar" genérico |
| `useMemo`/`useCallback` | Só quando há problema de performance medido — não use por hábito; o React Compiler do React 19 já memoiza boa parte automaticamente |
| `useId` | Gerar id estável pra acessibilidade (`aria-*`, `htmlFor`) |

## React 19 — Actions (formulário sem boilerplate manual)

```tsx
import { useActionState } from "react";

async function criarPedido(_estadoAnterior: unknown, formData: FormData) {
  const valor = Number(formData.get("valor"));
  if (valor <= 0) {
    return { erro: "valor deve ser positivo" };
  }
  await fetch("/api/pedidos", { method: "POST", body: formData });
  return { erro: null };
}

function FormularioPedido() {
  const [estado, enviarAction, emAndamento] = useActionState(criarPedido, { erro: null });

  return (
    <form action={enviarAction}>
      <input name="valor" type="number" />
      <button disabled={emAndamento}>{emAndamento ? "Enviando..." : "Criar"}</button>
      {estado.erro && <p role="alert">{estado.erro}</p>}
    </form>
  );
}
```

`useActionState` substitui o padrão antigo de `useState` pra pending/erro +
`onSubmit` manual com `preventDefault` — o React já cuida do estado de
pendência e do resultado.

## React 19 — hook `use` (ler Promise/Context condicionalmente)

```tsx
import { use, Suspense } from "react";

function DetalhesPedido({ promessaPedido }: { promessaPedido: Promise<Pedido> }) {
  const pedido = use(promessaPedido); // suspende até resolver
  return <p>{pedido.valor}</p>;
}

function Pagina() {
  return (
    <Suspense fallback={<p>Carregando...</p>}>
      <DetalhesPedido promessaPedido={buscarPedido()} />
    </Suspense>
  );
}
```

Diferente de `useEffect` + `useState` pra buscar dado, `use` + `Suspense` é
declarativo: o componente "pausa" até o dado estar pronto, sem você
gerenciar estado de loading manualmente.

## Padrões de estado — local vs Context vs biblioteca externa

1. **Local (`useState`/`useReducer`)** — primeiro instinto, resolve a
   maioria dos casos.
2. **Context** — quando vários componentes não-relacionados diretamente
   (sem ser pai/filho direto) precisam do mesmo estado (tema, usuário
   autenticado). Não use Context como substituto de prop drilling pra
   tudo — só quando o dado é genuinamente global pra aquela árvore.
3. **Biblioteca externa (Zustand, Redux Toolkit, Jotai)** — quando o estado
   global é complexo, com muitas ações/seletores, e Context puro está
   causando re-render desnecessário em componentes que não deveriam
   reagir àquela mudança.

## Armadilhas comuns que vale avisar

- Esquecer `key` única e estável em lista renderizada (`.map`) — usar índice
  do array como `key` quando a lista pode reordenar/filtrar gera bug visual
  sutil.
- Mutar estado diretamente (`estado.push(item)`) em vez de criar novo array/
  objeto — React não detecta mutação, só substituição de referência.
- `useEffect` com array de dependências incompleto — eslint-plugin-
  react-hooks já avisa isso; não silencie o lint sem entender por quê.
- Buscar dado dentro de `useEffect` sem cancelar/ignorar resposta obsoleta
  quando o componente desmonta ou o parâmetro muda rápido (race condition
  clássica) — considere `AbortController` ou uma lib de data-fetching
  (TanStack Query) quando isso aparecer mais de uma vez no projeto.
