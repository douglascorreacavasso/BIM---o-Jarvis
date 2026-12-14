# Feitiço Guiado V2 (pacote novo, 01/12/2026)

Escrito pelo Claude a pedido do doug. Infraestrutura; **nada aqui é aprendizado do Nerael**. O `motor.py` e o `servidor.py` de 15/11 não foram alterados (backup em `E:\PROJETOS\Feitiço Guiado\_BACKUPS\2026-12-01`).

## Como abrir
`INICIAR_V2.bat` (porta 8778) abre a tela **Revisar e gerar**. A tela antiga continua em `INICIAR.bat` (porta 8777) ou em `/antigo`.

## O que tem
| Arquivo | Para quê |
|---|---|
| `conferencia.py` | Confere o roteiro ANTES de gerar. **Bloqueia**: texto vazio, marca «…» sem preencher, chaves `{}` abertas/vazias/aninhadas, `[pausa` quebrada ou fora de 0,1 a 300 s, colchetes soltos, caracteres quebrados, só pausas, trecho que deseja mal a alguém, falta de saída. Avisa: sem entrada, pausa longa, parágrafo repetido. Estima a duração. |
| `loudness.py` | Medidor LUFS integrado (ITU-R BS.1770-4, com portões) e pico real (dBTP, 4x) só com NumPy. Conferido com o `ebur128` do FFmpeg. |
| `mixagem.py` | Ducking do fundo (6 dB, ataque 80 ms, soltura 600 ms), fade de entrada e saída, normalização em −16 LUFS, limitador de pico (teto −1 dBTP). |
| `gerar_v2.py` | Geração: conferência → síntese → montagem → mixagem → MP3 → medida do ARQUIVO pronto → catálogo. **Fala sem voz bloqueia** (o motor antigo gravava áudio com buraco). |
| `catalogo.py` | `biblioteca.json` à prova de queda: lê da `.bak` se o principal quebrar; nunca troca uma `.bak` boa por arquivo quebrado. |
| `tijolos.py` | Roteiro `.md` ↔ cabeçalho, entrada, núcleo, saída (volta idêntica nos 316 roteiros). |
| `banco_aberturas.py` | 12 entradas e 6 saídas (+2 de sono) novas, texto próprio. |
| `aberturas.py`, `sequencia.py` | Plano para variar entradas/saídas sem repetir em sequência e misturar as vozes. `planejar()` só calcula; `aplicar()` grava com cópia. |
| `vozes.py` | Mistura de vozes do HIPNO·LAB pedida pelo doug: femininas (Nova, Henriette, Asya) e masculinas (Aaron, Baldur, Luis), alternando. |
| `servidor_v2.py`, `web_v2\revisar.html` | A tela. Visual suave (âmbar), sem animação, sem piscar. |
| `testes\bancada.py` | Bancada de ataque e defesa (ver relatório). |

## Regras que o código segue
- Nenhum modelo novo; as vozes são as já desenvolvidas no HIPNO·LAB (o programa só as chama).
- XTTS só pela trava de processo pesado (`FORJA\TRAVA_PROCESSO_PESADO.json`), como o HIPNO já faz.
- Texto dos roteiros é próprio; técnica com fonte, nunca trecho de livro.
- Aviso na tela: prática simbólica e de imaginação guiada, ferramenta de bem-estar, não substitui profissional; não ouvir dirigindo.

## O que ainda NÃO foi feito (atualizado em 01/12 à noite)
Grafo GEP, pistas separadas de voz e fundo, janela do Windows, troca de pronome do modo "por ela", clone por imagem e réplica, e gerar os 308 áudios (ficha do executor segurada até o OK do doug). As aberturas, saídas e vozes mistas JÁ foram aplicadas nos 316 roteiros; as telas estão feitas (ver a atualização abaixo).

## Atualização de 01/12 (noite): as 14 telas
Telas (todas em `web_v2\`, com barra comum e ajuda em balões no F1): Início, Montar, Revisar e gerar, Praticar, O que sentiu, Diário, Aprendizado, Vozes, Categorias, Outra pessoa, Configurações.
Módulos novos: `diario.py` (práticas, ficha, pesos só com N >= 5, sugestão com 15% de exploração), `config.py` (faixas e itens que não desligam), `categorias.py` (id fixo, mescla e renomeação com migração numerada reversível), `vozes_ab.py` (teste às cegas, ranking, pronúncia, licença), `casa.py` (consentimento, filtro de dominação, percurso, exportação sem metadados). `tijolos.py` ganhou o catálogo de núcleos, `servidor_v2.py` as rotas `/api/v2/*`.
Variáveis de ambiente de teste: `FEITICO_PASTA_TESTE` (biblioteca à parte), `FEITICO_PORTA_V2`.
Bancada: `testes\bancada.py <parte>` com partes conferencia, mixagem, sequencia, catalogo, geracao, diario, novas (rodar com o Python do HIPNO-LAB e `-I`, direto no arquivo).
Falta: grafo GEP, pistas separadas de voz e fundo, janela do Windows, troca de pronome do modo "por ela", clone por imagem e réplica.

## Atualização de 06/12 (noite): janela, voz tratada, guia, prosperidade
- **Abrir:** `INICIAR_JANELA.bat` (padrão, programa interno). `INICIAR_NAVEGADOR.bat` só se quiser o navegador. `INICIAR_CELULAR.bat` abre a janela e liga o acesso do celular, com PIN novo a cada abertura (peça comum `E:\PROJETOS\_COMUM\CELULAR`; nunca há PIN fixo). Nenhum texto ou tela mostra de onde vieram as técnicas além do nome da técnica e da tradição.
- **Voz:** só clipes prontos da peça comum `E:\PROJETOS\_COMUM\VOZ_PRONTA` (voz feminina Zofija Kendrick, masculina Aaron Dreschner, tom "natural" da rodada 4, com tratamento). O programa não usa mais voz do Windows nem do navegador. Enquanto um trecho não existe, a tela diz "voz em preparo" e fica em silêncio. `pedir_vozes.py` coloca na fila os trechos dos guias e da abertura.
- **Leitor comum:** `E:\PROJETOS\_COMUM\LEITOR_VOZ` (botão sempre visível ×1 → ×1,5 → ×2 → ×2,5 → ×1). Lê o tutorial (balões), a ajuda F1 e a parte teórica da Aula.
- **Guia de concentração** (`web_v2\guia_conc.js`, botão "Abrir o guia de concentração" no Livro): mandala grande (Tela cheia), a voz fala cada passo; "Fale três vezes: frase" é falado três vezes, devagar (`repeticao.py`); Pausar guarda o ponto e Continuar segue dali; Recomeçar volta ao início; uma faixa mostra em qual passo parou.
- **Prosperidade:** 50 rituais novos escritos em `roteiros_fonte\prosperidade.py` (roteiros 323 a 372; 76 de prosperidade no total). `gerar.py` numera a prosperidade a partir de 323 porque 317 a 322 são feitos à mão e não entram em `gerados.txt`. Mandala "Girassol Infinito" corrigida (pétalas amarelas, miolo de sementes) e paleta "Dourado Real".
- **Ainda não feito:** áudio dos 314 + 50 roteiros (ficha do executor espera a vaga pesada), troca de voz nos outros programas, clone por imagem/réplica, troca de pronome "por ela", importação no grafo do cérebro (só por ordem do doug).
## Atualização de 07/12 (varredura dos livros do disco D)

- O programa passou de 364 para 573 roteiros. Os 209 novos vêm de oito fontes lidos com detalhe: São Cipriano O Legítimo Capa Preta (16), A Magia das Velas, de Gerina Dunwich (7), a compilação de simpatias "Poderosos rituais de magia negra" (91), O Livro Mestre de Feitiços e Magias, de Edson Santola (14), O Livro de Magia Hoodoo Voodoo, de Denise Alvarado (15) e Hoodoo Brasil (15), Feitiços e Encantos (13) a Apostila Magias e Encantos (21) e quatro livros de bruxaria moderna em bruxaria_livros.py: um Livro das Sombras, A Bíblia da Feitiçaria, o Grimório de Oberon e a Enciclopédia de Ervas de Cunningham (17).
- Todos seguem a ordem do livro (material, passos, palavra dita), com texto próprio, e a frase de poder falada três vezes (marca "Repita três vezes: {frase}"). Passaram na conferência do programa: 0 bloqueios.
- Fica de fora, de propósito, o que fere, domina ou amarra a vontade de alguém (vingança, amarração, pacto, sacrifício, nome do inimigo). Dos livros entram limpeza, proteção, devolução, corte e prosperidade.
- Código: `roteiros_fonte/` tem agora cipriano.py, dunwich.py, simpatias.py, simpatias2.py, santola.py, hoodoo.py, hoodoo_brasil.py, eddie.py, apostila.py e bruxaria_livros.py, ligados em gerar.py. Para regenerar: guardar cópia de `roteiros`, rodar `python gerar.py` (com PYTHONUTF8=1) e restaurar os seis roteiros feitos à mão 317 a 322 (o gerador os altera).
- Os textos extraídos dos livros e o ranking ficam em E:\PROJETOS\Feitiço Guiado\_VARREDURA_LIVROS (só no disco do doug, nunca publicar).
- Ainda sem áudio: os 573 roteiros (a ficha do executor espera a vaga pesada). Só os textos do guia de cada categoria e a boas-vindas têm voz pronta.
