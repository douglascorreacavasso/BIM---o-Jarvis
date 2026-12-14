# Base de conhecimento — TypeScript fundamentos

> Em 2026, TypeScript estrito é o padrão esperado em qualquer projeto novo —
> não é "nível avançado", é o ponto de partida (princípio 1 do
> `system_prompt.md`).

## tsconfig.json estrito — o ponto de partida

```json
{
  "compilerOptions": {
    "target": "ES2024",
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true
  }
}
```

`strict: true` já ativa um conjunto de checagens (`strictNullChecks`,
`noImplicitAny`, etc.) — não desative individualmente "pra ir mais rápido".
`noUncheckedIndexedAccess` é extra e vale ativar: sem ele, `array[10]` tem
tipo `T` mesmo quando o índice não existe; com ele, vira `T | undefined`,
forçando você a tratar o caso.

## Tipos básicos vs inferência

```typescript
// Deixe inferir em variável local óbvia
const nome = "Maria"; // inferido como string, não precisa anotar

// Anote em fronteira de função — parâmetro e retorno
function calcularDesconto(valor: number, percentual: number): number {
  return valor - valor * (percentual / 100);
}

// Anote em props de componente, sempre (ver documentos/react.md)
interface BotaoProps {
  rotulo: string;
  aoClicar: () => void;
  desabilitado?: boolean;
}
```

## `interface` vs `type` — quando usar cada

- `interface` pra forma de objeto que pode ser estendida (props de
  componente, contrato de API) — suporta `extends` e merging declarativo.
- `type` pra união, intersecção, tipo utilitário, ou qualquer coisa que não
  seja "forma de objeto simples".

```typescript
interface Usuario {
  id: string;
  nome: string;
}

type Status = "pendente" | "aprovado" | "rejeitado"; // união — sempre `type`

type UsuarioComStatus = Usuario & { status: Status }; // intersecção — `type`
```

## Generics — quando vale a complexidade

```typescript
function primeiroItem<T>(lista: T[]): T | undefined {
  return lista[0];
}

// Genérico com restrição (constraint)
function buscarPorId<T extends { id: string }>(lista: T[], id: string): T | undefined {
  return lista.find((item) => item.id === id);
}
```

Use generic quando a função/componente precisa funcionar com tipos
diferentes mantendo a relação entre entrada e saída. Se só tem um tipo
concreto em uso real, não generalize especulativamente.

## Utility types mais usados

```typescript
interface Pedido {
  id: string;
  valor: number;
  status: Status;
}

type PedidoParcial = Partial<Pedido>;       // todos os campos opcionais
type PedidoSemId = Omit<Pedido, "id">;      // remove um campo
type SoStatus = Pick<Pedido, "status">;     // mantém só um campo
type PedidoSomenteLeitura = Readonly<Pedido>;
```

## `unknown` em vez de `any`

```typescript
// Evite
function processar(dado: any) {
  return dado.valor; // sem checagem, erro só em runtime
}

// Prefira
function processar(dado: unknown) {
  if (typeof dado === "object" && dado !== null && "valor" in dado) {
    return (dado as { valor: number }).valor;
  }
  throw new Error("formato inesperado");
}
```

`unknown` força você a checar o tipo antes de usar — `any` desativa o
TypeScript completamente pra aquele valor. Se um pacote externo não tem tipo
e você não pode evitar `any` ali, isole numa camada fina de adapter, não
deixe `any` se espalhar pelo resto do código.

## Type guards e narrowing

```typescript
type Resposta = { sucesso: true; dado: string } | { sucesso: false; erro: string };

function tratar(resposta: Resposta) {
  if (resposta.sucesso) {
    console.log(resposta.dado); // TypeScript sabe que é o branch "sucesso"
  } else {
    console.error(resposta.erro);
  }
}
```

Discriminated union (campo literal comum, aqui `sucesso`) é o padrão mais
limpo pra representar "ou isso ou aquilo" em vez de um objeto com campos
opcionais espalhados.

## Validação de runtime (zod) — TypeScript não protege contra dado externo

TypeScript só checa em tempo de compilação — dado que vem de API, formulário
ou arquivo precisa de validação em runtime também. `zod` é o padrão de fato
em 2026 pra isso, e dá o tipo TypeScript de graça a partir do schema:

```typescript
import { z } from "zod";

const PedidoSchema = z.object({
  id: z.string(),
  valor: z.number().positive(),
  status: z.enum(["pendente", "aprovado", "rejeitado"]),
});

type Pedido = z.infer<typeof PedidoSchema>; // tipo derivado do schema

function tratarRespostaApi(dado: unknown): Pedido {
  return PedidoSchema.parse(dado); // lança erro se não bater o formato
}
```

## Armadilhas comuns que vale avisar

- `as` (type assertion) usado pra "calar" um erro do compilador em vez de
  corrigir o tipo de verdade — isso esconde bug, não resolve.
- Tipar `Function` ou `object` genérico em vez da assinatura específica —
  perde toda a checagem útil.
- Misturar `null` e `undefined` sem critério no mesmo projeto — escolha um
  padrão (geralmente `undefined` pra "ausente" e `null` só quando a API
  externa já usa `null` de propósito) e siga ele.
