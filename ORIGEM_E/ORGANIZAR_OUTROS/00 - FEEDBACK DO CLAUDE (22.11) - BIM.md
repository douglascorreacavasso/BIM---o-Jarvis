# Feedback do CLAUDE sobre o BIM (não é o do doug) — 22/11/2026

*Olhei cada item da página "BIM: 7 coisas para avaliar" (pasta `11 - BIM (o Jarvis)`), na mesma ordem dela, para você comparar com o seu. O que vale é o seu. O BIM é sistema de agentes com modelo local: nada aqui é capacidade do Nerael.*

**Resumo:** 1 reprovado, 3 para revisar, 3 aprovados com ressalva. O BIM ainda não está pronto para entregar.

| Item | Meu veredito | Motivo em uma linha |
| --- | --- | --- |
| 1. A tela do programa | ❌ Reprovado | O fundo é a foto borrada do monitor do vídeo; não é uma tela limpa nem igual ao 488 |
| 2. A palavra gigante | ✅ Aprovado, com ressalva | Forma a palavra como no vídeo; falta a inclinação e o tamanho do original |
| 3. A voz | 🟡 Revisar (não consigo ouvir) | Só medi tempo; quem julga a voz é você |
| 4. O jeito de conversar | 🟡 Revisar | Ficou rápido (2 s para pensar), mas raso |
| 5. As imagens | ✅ Aprovado, com ressalva | Têm a ver com a fala; rostos deformados em multidão e assunto repetido |
| 6. O conselho de agentes | 🟡 Revisar | Eles se corrigem de verdade, mas fogem do assunto em 2 voltas |
| 7. A tela que ele ajusta | ✅ Aprovado, com ressalva | 8 de 12 no teste real; 4 erros corrigidos, reteste ainda não rodou |

## 1. A tela do programa: ❌ Reprovado

Comparei o print em 1920×1080 com o quadro do vídeo.

- **Defeito principal:** a tela foi montada pelo CIS no modo que deixa a foto por baixo. O resultado é a foto do monitor do vídeo esticada: letras borradas ("J.A.R.V.I.S / CÉREBRO" não dá para ler), a inclinação da filmagem continua lá e os 20% de cima são o quarto do vídeo desfocado.
- A grade da esquerda no vídeo são cartões de jornal ("ACONTECEU" com carimbo colorido). No BIM são fotos soltas.
- Os contadores de cima (432, 69, 500, 1035) são os números da foto, não os reais do BIM.
- O círculo dos agentes fica por cima das linhas do cone e os nomes têm pouco contraste.

**O que já ajustei hoje, com base nisto:** o aviso "ligando…" saía em cima dos cartões da mesa (foi para o alto); o registro dos agentes cobria metade das medidas (foi para o canto de baixo do cone, e agora as 6 medidas aparecem); o título do cartão saía cortado e o cartão vazava por baixo; o botão "?" que era do CIS sumiu. O "antes" está em `tela_bim_cone_ANTES_do_meu_feedback.png`.

**O que não ajustei, porque é decisão sua:** para ficar nítida, a tela precisa ser redesenhada limpa, em código, com as mesmas partes nos mesmos lugares. Isso muda a sua ordem de 16/11 (fazer a tela operando o CIS). O CIS em "tudo em código" deu nota 62 a 75 nessa imagem e borrou a grade.

## 2. A palavra gigante: ✅ Aprovado, com ressalva

A palavra se forma com as partículas do cone e se desfaz, como no vídeo. Diferenças: no vídeo ela é inclinada e ocupa quase a largura toda do cone; no BIM é reta e um pouco menor. Você já pode pedir "deixa a palavra gigante maior" (corrigido hoje, falta retestar).

## 3. A voz: 🟡 Revisar

Não tenho como ouvir, então não julgo timbre nem naturalidade. O que medi: 1,5 s para gerar 4,8 s de fala. A voz de hoje é "Damien Black", escolhida por mim sem a sua nota. As 3 opções estão na página.

## 4. O jeito de conversar: 🟡 Revisar

**Erro meu de 18/11:** eu disse que a 5ª rodada tinha ficado boa. Ela ficou rápida e sem fala cortada, mas não conferi a qualidade. Relendo hoje:

- Respostas rasas: "Desconfiar é um processo complexo, Douglas." e "Poderia ser mais específico?".
- Pergunta vaga, que a regra do próprio BIM proíbe: "como define o conceito dela?".
- Na 4ª rodada, com o gemma4 pensando, ele respondia melhor ("O desconfiar geralmente começa com uma falha visível. O que o senhor acha que seria o primeiro sinal?"), só que levava 13 s e cortou uma fala.

**Ajuste feito:** a conversa pode voltar a pensar com folga de tokens (opção `pensar_na_conversa`). Está desligada até eu medir. Na fila do executor: o gemma4 pensando, o sem censura de 27B e o de 2B, com as mesmas falas, para comparar tempo e qualidade lado a lado.

## 5. As imagens: ✅ Aprovado, com ressalva

As 6 que olhei têm a ver com a fala: multidão confusa, mão num mapa (buscar), lupa sobre jornal (verdade), pessoas discutindo em roda (cisões), homem na neblina (desorientação). Saem em 0,3 s. Defeitos: rostos deformados quando há muita gente, e a lupa apareceu em 2 das 6. Para a tela, que mostra pequeno, serve; ampliada, não.

## 6. O conselho de agentes: 🟡 Revisar

No teste real (24 de 24 falas, cerca de 1 s cada) o Cético contesta a pergunta, o Pesquisador concorda e pede dado, o Juiz corrige o Executor. Isso é o que você pediu. Dois defeitos:

- Na 2ª volta eles saíram do assunto (terminar o Nerael) e ficaram discutindo "o sentimento do Douglas". O resumo do Juiz vira o tema seguinte, e um resumo ruim arrasta a volta inteira.
- O Juiz mandou avisar você nas 4 voltas. É demais: quase nada daquilo valia interromper.

**Ajuste feito hoje:** o seu assunto agora fica preso em todas as voltas (o resumo do Juiz entra junto, sem substituir), e o Juiz só manda avisar quando há um próximo passo concreto que ninguém do círculo derrubou. Passou na bancada com modelo de mentira; o teste com o gemma4 está na fila, então **ainda não sei se resolveu**.

## 7. A tela que ele ajusta: ✅ Aprovado, com ressalva

No teste real ele acertou 8 de 12. Os 4 erros eram graves para a confiança: 2 vezes ele disse que fez e não fez (pintar as partículas, esconder o círculo, quando escondeu o cone inteiro). Corrigi a causa hoje, mas **o reteste ainda não rodou**, então não afirmo que está certo. O que ele não sabe fazer (peça nova, como um relógio), ele diz que não sabe e anota.

## O que não está na página porque ainda não tem prova

- **Ações pela voz** (hora, listar pasta, ler arquivo): passaram só na bancada com modelo de mentira. Teste real na fila.
- **Memória entre dias:** passou na bancada; nunca foi usada de verdade.
- **Modelo sem censura de 27B:** ligado, mas sem medição. Ele tem 16 GB e a placa 12 GB, então deve ficar lento.
