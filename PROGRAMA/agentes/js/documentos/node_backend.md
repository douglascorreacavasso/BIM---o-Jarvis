# Base de conhecimento — Node backend (Express, Fastify, Bun)

> Em 2026: Node.js 24 é a linha LTS ativa, Node 22 ainda em manutenção LTS, e
> Bun maduro como runtime/bundler alternativo (mais rápido em startup e
> instalação de dependência, mas parte do ecossistema ainda assume Node —
> não troque o runtime do usuário sem ele pedir).

## Setup mínimo de projeto Node + TypeScript

```bash
npm init -y
npm install -D typescript tsx @types/node
npx tsc --init
```

```json
// package.json (scripts)
{
  "scripts": {
    "dev": "tsx watch src/index.ts",
    "build": "tsc",
    "start": "node dist/index.js"
  }
}
```

`tsx` roda TypeScript direto sem precisar compilar a cada mudança — use em
desenvolvimento; `tsc` + `node dist/...` pra produção (ou Bun, que executa
`.ts` nativamente sem esse passo).

## CLI Node simples (sem servidor HTTP)

```typescript
// src/cli.ts
#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";

const { values } = parseArgs({
  options: {
    entrada: { type: "string" },
  },
});

function processarArquivo(caminho: string): number {
  const conteudo = readFileSync(caminho, "utf-8");
  return conteudo.split("\n").length;
}

if (values.entrada) {
  console.log(`Linhas: ${processarArquivo(values.entrada)}`);
}
```

`node:util parseArgs` (nativo desde Node 18+) resolve CLI simples sem
precisar de `commander`/`yargs` — só adicione essas libs se a CLI crescer
com muitos subcomandos.

## Quando Express vs Fastify

| Critério | Express | Fastify |
| --- | --- | --- |
| Ecossistema/exemplos | Maior, mais maduro, mais middleware pronto | Menor, mas crescendo |
| Performance | Boa | Mais rápido (benchmarks mostram throughput maior) |
| Validação de schema nativa | Não (precisa de lib externa como zod manual) | Sim, schema JSON nativo + TypeBox/zod integrado |
| Curva de aprendizado | Mais simples, mais familiar | Ligeiramente mais estruturado |

Pra API pequena/média sem requisito de performance extremo, Express ainda é
a escolha mais "segura" por volume de exemplo/Stack Overflow. Pra API que
vai escalar de verdade ou já quer validação de schema nativa, Fastify
compensa o aprendizado extra.

## Express com TypeScript

```typescript
// src/index.ts
import express, { Request, Response } from "express";
import { z } from "zod";

const app = express();
app.use(express.json());

const PedidoSchema = z.object({
  valor: z.number().positive(),
});

app.post("/pedidos", (req: Request, res: Response) => {
  const resultado = PedidoSchema.safeParse(req.body);
  if (!resultado.success) {
    return res.status(400).json({ erro: resultado.error.message });
  }
  res.status(201).json({ sucesso: true, dado: resultado.data });
});

app.listen(3000, () => console.log("Rodando em http://localhost:3000"));
```

## Fastify com TypeScript

```typescript
// src/index.ts
import Fastify from "fastify";
import { z } from "zod";

const app = Fastify();

const PedidoSchema = z.object({
  valor: z.number().positive(),
});

app.post("/pedidos", async (request, reply) => {
  const resultado = PedidoSchema.safeParse(request.body);
  if (!resultado.success) {
    return reply.status(400).send({ erro: resultado.error.message });
  }
  reply.status(201).send({ sucesso: true, dado: resultado.data });
});

app.listen({ port: 3000 }, () => console.log("Rodando em http://localhost:3000"));
```

## Middleware de erro centralizado (Express)

```typescript
// não deixe try/catch espalhado em cada rota — centralize
app.use((erro: Error, req: Request, res: Response, next: NextFunction) => {
  console.error(erro);
  res.status(500).json({ erro: "erro interno" });
});
```

## Bun — quando vale considerar

```bash
bun init
bun add express
bun run src/index.ts   # executa .ts direto, sem tsx/tsc
```

Vantagens reais: instalação de dependência mais rápida, startup mais rápido,
test runner e bundler embutidos (não precisa de Vitest/esbuild separado pra
casos simples). Ressalva honesta: parte do ecossistema npm assume Node
especificamente (bindings nativos, alguns frameworks) — teste antes de
migrar projeto existente, não troque "porque é mais novo" sem necessidade
real.

## Variáveis de ambiente e segredos

```typescript
// nunca hardcode secret no código
const apiKey = process.env.API_KEY;
if (!apiKey) {
  throw new Error("API_KEY não configurada");
}
```

`.env` + `.gitignore` incluindo `.env` sempre — Node 20+ já lê `.env`
nativamente com `node --env-file=.env src/index.ts`, não precisa de
`dotenv` como dependência na maioria dos casos.

## Armadilhas comuns que vale avisar

- `app.listen` sem tratar erro de porta ocupada — em desenvolvimento isso é
  a causa mais comum de "não sei por que não conecta".
- Middleware de JSON (`express.json()`) esquecido — corpo da requisição
  chega `undefined` e o erro real fica escondido.
- Misturar lógica de rota com lógica de negócio no mesmo arquivo — separe
  em camada de serviço (`services/pedidos.ts`) pra poder testar sem precisar
  de servidor HTTP rodando.
- Não validar entrada externa (sempre `zod`/schema antes de confiar em
  `req.body`) — TypeScript não protege contra dado que vem de fora do
  processo.
