# BIM R19 — prova de interface nativa Edge no Windows (25/12/2026)

Candidato de **homologação de escopo**, não instalação. Segue R17 (59aaf9f97e8173dc439eec6ea7217b11044e900b) e R18 (0bd773adc89d524a30a855a348f6882c9f84de9d) sem alterar o seletor R17, o servidor e UI R16.3.1, a Memory, ManagerHub ou o runtime. Quatro módulos de fonte limpa do ZIP candidato R16.2, necessários para reproduzir os pins R17, estão isolados em `source-overlay`. Nenhum arquivo de dados do ZIP foi publicado.

## Resultado Windows real

[CI Windows 2022 aprovada](https://github.com/douglascorreacavasso/BIM---o-Jarvis/actions/runs/51774605535), commit testado `1c0407b4cbbb9cea1faae52b84a0cd069e1e1140`, Edge 159.0.4402.55, Python 3.12.10. Runner público standard; nenhuma instalação no computador físico. **29/29 verificações**, 19 pins de arquivos da aplicação, 3 de ativos orbitais originais e 1 New API nativa. O script hidrata os Git blobs sem normalização CRLF. RAM disponível de 13862 MiB medida pelo contador nativo, sem override de piso.

- Três recibos sintéticos novos preparados por fila nativa read-only, iniciada explicitamente em bancada. Memory real: 2 `verified`, 1 `verified_failed`; não foram inseridos recibos manualmente na SQLite.
- Oito tarefas registradas por upload de JSON e confirmação na interface Ferramentas. A retentativa autorizada depois de recibo negativo foi selecionada; duplicata de sucesso, dependência negativa e retentativa negada foram excluídas. O diagnóstico negativo e dependência positiva continuaram elegíveis.
- A interface Gerência retornou o mesmo plano; replay idempotente, conflito de orçamento recusado visivelmente, revogação desabilitou os dois botões e novo acesso voltou sem consentimento. Reinício real do App preservou o plano e Memory sem job adicional (0 no novo ManagerHub).
- 30 requests / 30 respostas no navegador, seis POSTs apenas para `/api/r163`, todas locais, uma única resposta 409 intencional. Zero requests externos, falhas de request ou erros JavaScript. Nenhuma proposta executou trabalho: os únicos três jobs foram os recibos sintéticos de preparação explícita da bancada. Zero inferência, alterações de pesos e comandos de projeto. Cadeia nativa válida.
- Os três ativos originais de `PROGRAMA/conversa_orbital` são byte-exatos ao ZIP candidato; CSS carregada HTTP 200, fundo escuro e grid computados no Edge antes e após reinício. Capturas reais conferidas em 1366×900, sem conteúdo pessoal. Trata-se de prova funcional em UI real, **não homologação estética integral**.

## Contraprova de configuração preservada

[CI inicial](https://github.com/douglascorreacavasso/BIM---o-Jarvis/actions/runs/51774223832) (`bb717ea6e38aea371d829714f9d59a67740dac48`) passou 25/25 verificações funcionais no Edge real, mas o harness não havia incluído `orbital.css`. A captura inicial revelou página sem tema. Corrigiu-se apenas a hidratação do harness, não o produto, e acrescentaram-se guardas de estilo/respostas; a primeira execução não conta como homologação de layout e os números **não são somados**. [Recibo inicial](first-functional/proof-r19.json), [captura sem CSS](first-functional/01-tools-result.png).

## Provas permanentes

- [Recibo JSON real](proof/proof-r19.json) SHA-256 `29c946534843cc5e6f797cc517e6e5950d64a03693131b519375b1702b8f8624`.
- [Ferramentas](proof/01-tools-result.png), [Gerência](proof/02-manager-result.png), [reabertura/replay](proof/03-restarted-result.png).
- [ZIP do CI](https://github.com/douglascorreacavasso/BIM---o-Jarvis/actions/runs/51774605535/artifacts/17844571010) (expira 01/01/2027), SHA-256 `b33ff6ec830b341751284bf9e12e86235d2331e56c6b552c052102781c24b9fb`, confirmado após download.

## Reprodução

Em cópia Git autorizada da branch candidata, com clone New API limpo no commit 37da9d3a19ddb030a1fd24359d58b3ae32eb786c, Python 3.12, Edge instalado e dependências do harness (`playwright==1.62.0`, `psutil==7.1.3`):

```powershell
python -B experiencias/r19-native-edge/test_r19_native_edge.py --repo . --native native-api-r19 --out r19-proof
```

O script usa perfis temporários novos, loopback e os hashes públicos fixados em R17/R16.3.1. Não usa histórico privado do BIM, a fila real de Douglas, arquivos de usuário, serviços externos ou modelos. Não demonstra inteligência geral, treinamento neural, autonomia de execução, promoção, integração produtiva, UI completa ou instalação física. Não repetir a prova já concluída sem lacuna nova.
