# -*- coding: utf-8 -*-
"""Rituais da magia popular e da bruxaria tradicional, feitos como visualização simbólica
(texto próprio de Claude, 15/11/2026). Fonte: tradição oral/folclore (simpatias, amarrações,
garrafa de bruxa, espelho, congelamento, adoçamento, nós, fases da lua), conhecida em vários
livros de bruxaria; a forma guiada é de Claude. Nada aqui pede para fazer mal à saúde de ninguém:
os "ataques" são de devolver, parar, congelar e afastar o que vem contra você.
Campos: «ALVO» o que se quer; «FRASE» a frase de poder; «IMAGEM» a cena.
"""

F_POP = "Magia popular / bruxaria tradicional (folclore e simpatias; forma guiada escrita por Claude)"


def I(titulo, categoria, alvo, frase, imagem, **kw):
    d = dict(titulo=titulo, categoria=categoria, alvo=alvo, frase=frase, imagem=imagem)
    d.update(kw)
    return d


TECNICAS = [
    # ===================================================== AMARRAR
    dict(id="pop_no", tecnica="Nós no cordão: amarrar com sete nós", fonte=F_POP, nucleo="""
Na bruxaria antiga, o nó prende. Cada nó dado com intenção guarda uma parte do feitiço. Hoje vamos dar sete nós num cordão para amarrar «ALVO».

Se tiver um cordão ou uma fita, segure agora. Se não tiver, imagine um cordão vermelho, macio, nas suas mãos.

[pausa 6]

«IMAGEM»

[pausa 8]

Primeiro nó, numa ponta. Aperte e diga: {Com este nó, o feitiço começa.}

[pausa 5]

Segundo nó, na outra ponta. {Com este nó, ele se firma.}

[pausa 5]

Terceiro nó, no meio. {Com este nó, ele se cumpre.}

[pausa 5]

Quarto nó. {Com este nó, ele cresce.}

[pausa 5]

Quinto nó. {Com este nó, ele se guarda.}

[pausa 5]

Sexto nó. {Com este nó, ele se fixa.}

[pausa 5]

Sétimo nó, o último. {Com este nó, está amarrado.}

[pausa 6]

Agora diga, segurando o cordão inteiro: {«FRASE»}

[pausa 10]

Guarde o cordão num lugar escondido. Enquanto os nós estiverem dados, o feitiço segue amarrado.

[pausa 6]""", intencoes=[
        I("Sete Nós: Amarrar a Sorte", "Amarrar", "a sorte, para que ela fique com você",
          "Minha sorte está amarrada a mim e não vai embora.",
          "Pense na sorte como um passarinho dourado que pousou no seu ombro."),
        I("Sete Nós: Amarrar o Compromisso", "Amarrar", "um compromisso entre duas pessoas que querem ficar juntas",
          "O que nós dois escolhemos, fica.",
          "Pense nas duas pessoas de mãos dadas, por escolha das duas."),
        I("Sete Nós: Amarrar o Dinheiro em Casa", "Prosperidade", "o dinheiro, para que ele não escorra",
          "O dinheiro que entra nesta casa, fica nesta casa.",
          "Pense numa bolsa de couro cheia de moedas, com a boca bem fechada."),
        I("Sete Nós: Amarrar a Promessa", "Gestão", "uma promessa ou meta que você precisa cumprir",
          "O que eu prometi, eu cumpro.",
          "Pense na meta escrita num papel, enrolado e amarrado pelo cordão."),
    ]),
    dict(id="pop_mel", tecnica="Pote de mel: adoçamento (simpatia de adoçar)", fonte=F_POP, nucleo="""
O adoçamento é uma das simpatias mais conhecidas da magia popular. Num pote de mel, coloca-se um papel com o nome ou a situação, para que tudo fique mais doce.

Hoje vamos adoçar «ALVO».

[pausa 4]

Imagine à sua frente um pequeno pote de vidro, cheio de mel dourado.

[pausa 6]

Num papel, escreva com calma o que vai ser adoçado.

«IMAGEM»

[pausa 8]

Dobre o papel em direção a você, três vezes. Sempre puxando para o seu lado.

[pausa 6]

Abra o pote e mergulhe o papel no mel. Veja ele afundar devagar.

[pausa 8]

Prove um pouco de mel da ponta do dedo. E diga: {Assim como este mel é doce para mim, que...} «FRASE»

[pausa 10]

Feche o pote. Imagine uma vela pequena acesa sobre a tampa, queimando até o fim.

[pausa 12]""", intencoes=[
        I("Adoçar o Chefe", "Institucional", "a relação com o chefe",
          "o meu chefe seja doce comigo e reconheça o meu trabalho.",
          "Escreva: que o meu chefe me trate com respeito e reconheça o que eu faço."),
        I("Adoçar a Relação do Casal", "Amarrar", "a relação com a pessoa amada",
          "nós dois sejamos doces um com o outro.",
          "Escreva os dois nomes, um em cima do outro, cruzados."),
        I("Adoçar o Cliente", "Prosperidade", "um cliente ou um negócio",
          "este cliente feche comigo e fique satisfeito.",
          "Escreva o nome do cliente e, por cima, a palavra: sim."),
        I("Adoçar a Família", "Proteção", "a convivência com a família",
          "a minha casa seja doce e sem briga.",
          "Escreva o nome de todos da casa, em roda, como num círculo."),
    ]),
    dict(id="pop_lingua", tecnica="Amarrar a língua: calar a fofoca e a calúnia", fonte=F_POP, nucleo="""
Na tradição popular existe a amarração da língua: um feitiço para fazer calar quem fala mal de você. Não é para ferir ninguém. É para que a palavra ruim perca a força e pare.

Hoje vamos amarrar «ALVO».

[pausa 4]

Imagine diante de você uma língua de fumaça escura, que se mexe e espalha palavras feias.

«IMAGEM»

[pausa 8]

Pegue um cordão preto e enrole em volta dela. Uma volta. Duas. Três.

[pausa 8]

A cada volta, a fumaça fica mais lenta, mais quieta.

[pausa 8]

Dê um nó firme e diga: {«FRASE»}

[pausa 8]

Agora pegue esse nó e enterre num vaso de terra, ou imagine que o enterra ao pé de uma árvore velha.

[pausa 8]

A palavra ruim fica presa na terra. E o seu nome fica livre.

[pausa 10]""", intencoes=[
        I("Amarrar a Língua da Fofoca", "Ataques", "a fofoca sobre você",
          "Língua que fala de mim, fica presa e calada.",
          "As palavras feias saem da fumaça, mas caem no chão sem chegar a ninguém."),
        I("Amarrar a Calúnia no Trabalho", "Institucional", "uma calúnia no trabalho",
          "A mentira sobre mim não passa desta porta.",
          "A fumaça tenta sair pela porta da sala, mas o cordão a segura."),
        I("Amarrar a Língua Própria", "Amarrar", "a sua própria língua, quando você fala demais",
          "Eu falo só o que constrói.",
          "Desta vez a fumaça sai da sua própria boca. Amarre com carinho, como quem cuida de si."),
    ]),

    # ===================================================== DESAMARRAR
    dict(id="pop_desatar", tecnica="Desatar os nós: soltar um por um o que está preso", fonte=F_POP, nucleo="""
Assim como o nó prende, desatar solta. Na fé popular, existe até a devoção a Nossa Senhora Desatadora dos Nós. Hoje vamos desatar «ALVO».

[pausa 4]

Imagine nas suas mãos uma fita cheia de nós. Alguns pequenos, alguns enormes, alguns tão apertados que parecem impossíveis.

«IMAGEM»

[pausa 10]

Escolha o primeiro nó. Não force. Com a ponta dos dedos, com paciência, vá afrouxando.

[pausa 12]

Ele se solta. Sinta o alívio.

[pausa 6]

Agora o próximo. Mais apertado. Respire. Paciência.

[pausa 15]

Soltou.

[pausa 6]

Continue sozinho, um por um, até que a fita fique lisa.

[pausa 25]

Estique a fita inteira. Sem nenhum nó.

{«FRASE»}

[pausa 12]""", intencoes=[
        I("Desatar os Nós da Vida", "Desamarrar", "a vida que parece travada",
          "Tudo o que estava preso na minha vida se solta agora.",
          "Cada nó é uma coisa travada: o dinheiro, o amor, o trabalho, a saúde."),
        I("Desatar os Nós do Dinheiro", "Prosperidade", "o dinheiro que não flui",
          "O dinheiro corre livre de novo.",
          "Os nós são contas atrasadas, pagamentos que não chegam, portas fechadas."),
        I("Desatar os Nós da Família", "Desamarrar", "os nós da família",
          "O que travava a minha família se solta com amor.",
          "Os nós são brigas antigas, segredos, mágoas que passaram de geração em geração."),
        I("Desatar os Nós da Garganta", "Amor-próprio", "o que você não conseguiu dizer",
          "Minha voz está livre.",
          "Os nós estão na garganta: tudo o que você engoliu e não disse."),
    ]),
    dict(id="pop_queimar", tecnica="Queimar o cordão: desfazer amarração feita contra você", fonte=F_POP, nucleo="""
Quando alguém amarra, outro pode desamarrar. Na tradição popular, uma das formas é imaginar o cordão da amarração e queimá-lo numa chama limpa.

Hoje vamos desfazer «ALVO».

[pausa 4]

Olhe para o seu corpo, com os olhos da imaginação. Procure cordões que estejam presos em você.

«IMAGEM»

[pausa 12]

Siga com o olhar até onde eles estão amarrados. Não precisa ver quem amarrou.

[pausa 8]

Agora acenda, à sua frente, uma vela branca. A chama é alta e limpa.

[pausa 6]

Pegue o primeiro cordão e encoste na chama. Ele pega fogo e se desfaz em cinza, sem queimar você.

[pausa 10]

O próximo. E o próximo. Até não sobrar nenhum.

[pausa 20]

Sopre as cinzas para longe. E diga: {«FRASE»}

[pausa 12]""", intencoes=[
        I("Queimar a Amarração Amorosa", "Desamarrar", "uma amarração amorosa que não é da sua vontade",
          "Eu sou livre para amar quem eu escolher.",
          "Um cordão vermelho apertado na cintura, puxando você para alguém."),
        I("Queimar a Amarração do Trabalho", "Desamarrar", "uma trava colocada no seu trabalho",
          "Meu trabalho está livre e o meu caminho também.",
          "Um cordão escuro amarrado nas suas mãos, deixando elas pesadas."),
        I("Queimar a Amarração Antiga", "Banimento", "amarrações antigas, de outras épocas",
          "Nada do passado me prende.",
          "Cordões velhos, desbotados, quase esquecidos, presos nos tornozelos."),
    ]),
    dict(id="pop_chave", tecnica="A chave e a fechadura: destrancar o que foi trancado", fonte=F_POP, nucleo="""
Na magia popular, a chave é o símbolo de abrir. Muitas simpatias usam uma chave velha para destrancar caminhos e soltar o que foi fechado.

Hoje a chave vai destrancar «ALVO».

[pausa 4]

Imagine diante de você uma porta pesada, de madeira escura, com um cadeado enorme.

«IMAGEM»

[pausa 8]

Na sua mão, aparece uma chave antiga de ferro. Ela é sua. Sempre foi.

[pausa 6]

Coloque a chave no cadeado. Gire uma vez. Ouça o barulho.

[pausa 5]

Gire mais uma vez. O cadeado se abre e cai no chão.

[pausa 6]

Empurre a porta. Ela abre devagar. Do outro lado, há luz.

[pausa 10]

Atravesse. E diga: {«FRASE»}

[pausa 12]

Guarde a chave. Se a porta tentar fechar de novo, você sabe como abrir.

[pausa 6]""", intencoes=[
        I("A Chave que Destranca o Caminho", "Abertura de caminhos", "o caminho trancado",
          "Meu caminho está aberto e ninguém tranca de novo.",
          "Na porta está escrito: o seu caminho."),
        I("A Chave que Solta a Prisão", "Desamarrar", "uma situação que te prende",
          "Eu saio livre.",
          "Você está do lado de dentro de uma cela, e a porta é a grade."),
        I("A Chave do Coração", "Amor-próprio", "o coração que você fechou depois de sofrer",
          "Eu abro o meu coração de novo, com cuidado e coragem.",
          "A porta está no seu peito, pequena e fechada há muito tempo."),
    ]),

    # ===================================================== ATAQUES (defesa ativa)
    dict(id="pop_espelho", tecnica="Espelho de retorno: devolver ao remetente", fonte=F_POP, nucleo="""
O espelho é a arma mais antiga da bruxaria popular contra feitiço. O que bate no espelho volta para quem mandou. Você não envia nada. Só devolve.

Hoje o espelho vai devolver «ALVO».

[pausa 4]

Imagine um espelho redondo, do seu tamanho, virado para fora, bem à sua frente.

[pausa 6]

Agora mais um atrás de você. Um à direita. Um à esquerda. Um em cima. Um embaixo.

[pausa 8]

Você está dentro de uma caixa de espelhos, todos virados para fora.

[pausa 6]

«IMAGEM»

[pausa 10]

Bate no espelho... e volta. Pelo mesmo caminho, até quem mandou.

[pausa 10]

Diga: {«FRASE»}

[pausa 10]

Deixe os espelhos aí, invisíveis, por quanto tempo for preciso.

[pausa 8]""", intencoes=[
        I("Espelho de Retorno: Feitiço", "Ataques", "um feitiço ou trabalho feito contra você",
          "O que foi mandado para mim volta para quem mandou.",
          "Veja uma bola de fumaça escura voando na sua direção."),
        I("Espelho de Retorno: Olho Gordo", "Ataques", "o olho gordo e a inveja",
          "Olho que me deseja mal, vê só o próprio reflexo.",
          "Veja olhares escuros vindo de vários lados."),
        I("Espelho de Retorno: Praga Rogada", "Ataques", "uma praga rogada por alguém",
          "Palavra jogada contra mim, volta para a boca de onde saiu.",
          "Veja palavras escritas em tinta preta voando até você."),
    ]),
    dict(id="pop_gelo", tecnica="Congelamento: pôr no gelo quem te persegue (simpatia do congelador)", fonte=F_POP, nucleo="""
Na magia popular, o congelamento é usado para parar alguém que está te prejudicando. Não para ferir: para congelar a ação, deixar a pessoa sem força contra você.

Hoje vamos congelar «ALVO».

[pausa 4]

Imagine um papel. Nele está escrito o que precisa parar. Não precisa ser um nome. Pode ser a situação.

«IMAGEM»

[pausa 8]

Dobre o papel para longe de você. Uma vez. Duas. Três.

[pausa 6]

Agora coloque o papel dentro de um pote com água fria.

[pausa 6]

Imagine o pote indo para um lugar gelado. A água começa a endurecer. Vira gelo, em volta do papel.

[pausa 12]

O que está escrito fica preso no gelo. Parado. Sem movimento.

[pausa 8]

Diga: {«FRASE»}

[pausa 12]""", intencoes=[
        I("Congelar o Perseguidor", "Ataques", "alguém que te persegue",
          "Você fica parado e eu sigo em paz.",
          "Escreva: que fique parado tudo o que essa pessoa faz contra mim."),
        I("Congelar o Processo", "Ataques", "um processo ou disputa injusta",
          "Esta disputa congela e não me alcança.",
          "Escreva o nome da disputa ou do processo."),
        I("Congelar a Fofoca no Trabalho", "Institucional", "a fofoca no trabalho",
          "Palavra contra mim congela antes de sair.",
          "Escreva: que se cale a fofoca contra mim neste lugar."),
    ]),
    dict(id="pop_garrafa", tecnica="Garrafa da bruxa: prender o mal num recipiente", fonte=F_POP, nucleo="""
A garrafa da bruxa é uma proteção antiga. Coloca-se dentro de uma garrafa pregos, alfinetes, sal e ervas, e ela é enterrada ou escondida. Tudo de ruim que vier para você fica preso nela.

Hoje vamos fazer a garrafa para «ALVO».

[pausa 4]

Imagine uma garrafa de vidro escuro na sua mão.

[pausa 4]

Coloque dentro dela pregos velhos e alfinetes. Eles furam o que chega.

[pausa 6]

Agora um punhado de sal grosso. Ele limpa.

[pausa 6]

Agora ervas secas: arruda e alecrim. Elas guardam.

[pausa 6]

«IMAGEM»

[pausa 8]

Feche a garrafa com uma rolha. Pingue cera de vela em cima para selar.

[pausa 6]

Agora imagine que você a enterra perto da porta de casa, ou esconde num canto escuro.

[pausa 8]

Diga: {«FRASE»}

[pausa 12]""", intencoes=[
        I("Garrafa da Bruxa: Casa Protegida", "Ataques", "a proteção da casa contra feitiço",
          "Todo mal que vier para esta casa, fica preso na garrafa.",
          "Por último, coloque um fio de cabelo seu, para a garrafa saber quem guardar."),
        I("Garrafa da Bruxa: Negócio Protegido", "Proteção", "a proteção do seu negócio",
          "Todo mal que vier para o meu negócio, fica preso na garrafa.",
          "Por último, coloque uma moeda, para a garrafa saber o que guardar."),
        I("Garrafa da Bruxa: Contra Inimigos", "Ataques", "a proteção contra inimigos",
          "Inimigo que vier, se perde na garrafa.",
          "Por último, coloque um pouco de pimenta, para queimar o que tentar passar."),
    ]),
    dict(id="pop_vinagre", tecnica="Pote de vinagre: azedar o que vem contra você (oposto do adoçamento)", fonte=F_POP, nucleo="""
Se o mel adoça, o vinagre azeda. Na magia popular, o pote de vinagre é usado para azedar um plano feito contra você, para que ele não dê certo.

Hoje vamos azedar «ALVO».

[pausa 4]

Imagine um pote de vidro com vinagre escuro.

[pausa 4]

Num papel, escreva o que vai ser azedado. Não o nome de quem você odeia. O plano. A ação. A armação.

«IMAGEM»

[pausa 8]

Dobre o papel para longe de você. Três vezes.

[pausa 5]

Mergulhe no vinagre. Feche o pote. Sacuda com força.

[pausa 8]

Diga: {«FRASE»}

[pausa 8]

Agora imagine o pote sendo levado para longe da sua casa. Bem longe.

[pausa 10]""", intencoes=[
        I("Azedar a Armação", "Ataques", "uma armação contra você",
          "O que tramaram contra mim azeda e não dá certo.",
          "Escreva: que azede todo plano feito para me prejudicar."),
        I("Azedar a Concorrência Desleal", "Ataques", "uma concorrência desleal",
          "Quem joga sujo contra mim, perde o rumo.",
          "Escreva: que a trapaça contra o meu negócio não dê certo."),
        I("Azedar a Intriga", "Ataques", "uma intriga entre você e alguém que você ama",
          "A intriga azeda e a verdade aparece.",
          "Escreva: que a intriga se desfaça e a verdade apareça."),
    ]),
    dict(id="pop_sombra", tecnica="Pregar a sombra: parar quem te segue", fonte=F_POP, nucleo="""
Em algumas tradições antigas, prega-se a sombra de algo no chão para impedir que ele siga você. É um feitiço de parar.

Hoje vamos pregar a sombra de «ALVO».

[pausa 4]

Imagine-se andando por uma estrada ao entardecer. A luz é baixa e as sombras são longas.

[pausa 6]

Atrás de você vem uma sombra que não é sua.

«IMAGEM»

[pausa 8]

Pare. Vire-se. Olhe para ela sem medo.

[pausa 6]

Na sua mão há um prego de ferro e um martelo. Ajoelhe-se e pregue a sombra no chão. Uma batida. Duas. Três.

[pausa 8]

Ela não se mexe mais.

[pausa 4]

Diga: {«FRASE»}

[pausa 6]

Vire-se e continue andando. A sombra fica para trás, pregada. Cada passo te afasta mais dela.

[pausa 12]""", intencoes=[
        I("Pregar a Sombra do Passado", "Banimento", "um passado que te persegue",
          "Você fica aqui. Eu sigo.",
          "É a sombra de uma época difícil, de uma pessoa antiga, de um erro velho."),
        I("Pregar a Sombra do Inimigo", "Ataques", "alguém que te segue para atrapalhar",
          "Você não me segue mais.",
          "É uma sombra comprida, magra, que imita os seus passos."),
        I("Pregar a Sombra da Doença", "Limpeza energética", "o peso de uma doença que já passou",
          "A doença fica para trás. Eu sigo com saúde.",
          "É uma sombra cinza, cansada, que vem se arrastando."),
    ]),
    dict(id="pop_po", tecnica="Pó de ir embora: sal, pimenta e enxofre para afastar", fonte=F_POP, nucleo="""
Na magia popular há o pó de ir embora: uma mistura de sal, pimenta e outros pós, jogada no caminho de alguém ou de algo para que vá embora e não volte.

Hoje vamos afastar «ALVO».

[pausa 4]

Imagine uma tigela de barro. Coloque nela sal grosso. Ele limpa.

[pausa 5]

Pimenta-do-reino moída. Ela empurra.

[pausa 5]

Uma pitada de pó amarelo de enxofre. Ele espanta.

[pausa 5]

Misture com os dedos, girando para longe de você.

[pausa 6]

«IMAGEM»

[pausa 8]

Sopre o pó em direção à porta. Ele voa, fino como fumaça, e vai varrendo o que tem que ir.

[pausa 8]

Diga: {«FRASE»}

[pausa 12]""", intencoes=[
        I("Pó de Ir Embora: Visita Indesejada", "Ataques", "uma pessoa que só traz confusão",
          "Vai embora e não volta. Siga o seu caminho longe do meu.",
          "Veja a pessoa saindo pela porta, sem raiva, e a porta se fechando."),
        I("Pó de Ir Embora: Má Sorte", "Banimento", "a má sorte",
          "Má sorte, vai embora desta casa.",
          "Veja uma nuvem cinza saindo pela janela e sumindo."),
        I("Pó de Ir Embora: Vizinho Barulhento", "Ataques", "o incômodo de um vizinho",
          "Que cada um fique no seu canto, em paz.",
          "Veja uma linha de pó na divisa entre as casas, como uma cerca invisível."),
    ]),

    # ===================================================== ABERTURA DE CAMINHOS
    dict(id="pop_velas", tecnica="Sete velas nos sete caminhos", fonte=F_POP, nucleo="""
Na magia popular, abre-se caminhos com velas. Sete velas, uma para cada caminho, acesas em roda.

Hoje vamos abrir «ALVO».

[pausa 4]

Imagine sete velas em roda, no chão, ao seu redor. Você está no meio delas.

[pausa 6]

Acenda a primeira, à sua frente. Ela ilumina um caminho.

[pausa 5]

Acenda a segunda. A terceira. A quarta. Uma a uma, girando.

[pausa 10]

A quinta. A sexta. A sétima.

[pausa 8]

Agora as sete chamas iluminam sete estradas que saem do círculo para todas as direções.

«IMAGEM»

[pausa 12]

Diga: {«FRASE»}

[pausa 12]

Deixe as velas queimarem na imaginação até o fim. Os caminhos ficam acesos.

[pausa 8]""", intencoes=[
        I("Sete Velas: Caminhos do Trabalho", "Abertura de caminhos", "os caminhos do trabalho",
          "Todos os caminhos do meu trabalho estão abertos.",
          "Numa das estradas, você vê uma placa com o nome do trabalho que você quer."),
        I("Sete Velas: Caminhos do Amor", "Abertura de caminhos", "os caminhos do amor",
          "O amor encontra o caminho até mim.",
          "Numa das estradas, alguém vem andando na sua direção."),
        I("Sete Velas: Caminhos do Dinheiro", "Prosperidade", "os caminhos do dinheiro",
          "O dinheiro vem de todos os lados.",
          "Por todas as estradas vem uma luz dourada até o centro do círculo."),
    ]),
    dict(id="pop_encruza", tecnica="A encruzilhada: pedir licença e escolher a estrada", fonte=F_POP, nucleo="""
A encruzilhada é o lugar dos caminhos na tradição popular. Ali se pede licença, se agradece e se escolhe a direção.

Hoje você vai à encruzilhada por «ALVO».

[pausa 4]

Imagine-se de noite, numa estrada de terra. Você chega a um lugar onde quatro estradas se cruzam.

[pausa 8]

Pare no centro. Peça licença em voz baixa. Respeite o lugar.

[pausa 6]

Deixe no chão uma oferenda simples: uma moeda, uma vela, um pouco de mel.

[pausa 6]

Agora olhe para cada estrada.

«IMAGEM»

[pausa 15]

Escolha a sua. Dê o primeiro passo nela. E diga: {«FRASE»}

[pausa 10]

Agradeça à encruzilhada. E siga sem olhar para trás.

[pausa 10]""", intencoes=[
        I("Encruzilhada: A Escolha Certa", "Possibilidade", "uma escolha entre caminhos",
          "Eu escolho com coragem, e a estrada me recebe.",
          "Uma estrada é conhecida. Outra é escura. Outra tem curvas. Uma tem uma luz lá no fim."),
        I("Encruzilhada: Abrir o que Travou", "Abertura de caminhos", "o que está travado",
          "Quem guarda os caminhos abre o meu.",
          "Todas as estradas estavam bloqueadas com pedras. Depois da oferenda, as pedras rolam para o lado."),
        I("Encruzilhada: Pedido de Emprego", "Abertura de caminhos", "um emprego",
          "Na estrada que eu escolhi, há trabalho para mim.",
          "Numa das estradas, há uma luz acesa numa janela, como se alguém estivesse esperando você."),
    ]),
    dict(id="pop_vassoura", tecnica="Vassoura da bruxa: varrer de dentro para fora", fonte=F_POP, nucleo="""
A vassoura é um dos objetos mais antigos da bruxaria. Varrer a casa de dentro para fora, com intenção, tira o que está parado.

Hoje vamos varrer «ALVO».

[pausa 4]

Imagine uma vassoura de palha nas suas mãos.

[pausa 4]

Comece pelo cômodo mais fundo da casa. Varra os cantos primeiro. Depois o meio.

«IMAGEM»

[pausa 12]

Vá empurrando tudo em direção à porta da frente. Cômodo por cômodo.

[pausa 15]

Na porta, varra tudo para fora. Até a rua.

[pausa 6]

Diga: {«FRASE»}

[pausa 6]

Bata a vassoura três vezes no chão, do lado de fora. E feche a porta.

[pausa 10]""", intencoes=[
        I("Vassoura: Varrer a Energia Parada", "Limpeza energética", "a energia parada da casa",
          "Sai o velho, entra o novo.",
          "A poeira que você varre é cinzenta e pesada. Ela sai e o chão fica brilhando."),
        I("Vassoura: Varrer a Má Sorte", "Banimento", "a má sorte e o atraso",
          "Atraso e má sorte, para fora desta casa.",
          "Junto com a poeira saem papéis amassados, contas vencidas, coisas quebradas."),
        I("Vassoura: Varrer o Escritório", "Workflow", "a bagunça e o atraso no trabalho",
          "Meu trabalho fica limpo e anda.",
          "Você varre o escritório, e junto saem as tarefas esquecidas e a confusão."),
    ]),

    # ===================================================== LUA
    dict(id="pop_luanova", tecnica="Lua nova: plantar a semente", fonte=F_POP, nucleo="""
Na tradição das bruxas, a lua nova é o tempo de começar. O céu está escuro, e no escuro se planta.

Hoje você vai plantar «ALVO».

[pausa 4]

Imagine-se num jardim, à noite. Não há lua no céu. Só estrelas.

[pausa 8]

Ajoelhe-se na terra. Cave um pequeno buraco com as mãos.

[pausa 6]

Na palma da sua mão aparece uma semente.

«IMAGEM»

[pausa 8]

Coloque a semente no buraco. Cubra com terra. Regue com um pouco de água.

[pausa 8]

Diga sobre a terra: {«FRASE»}

[pausa 10]

Agora espere. A lua vai crescer nos próximos dias. E a semente vai crescer com ela.

[pausa 10]""", intencoes=[
        I("Lua Nova: Semear um Projeto", "Rituais lunares", "um projeto novo",
          "Na lua nova eu planto, na lua cheia eu colho.",
          "A semente brilha levemente. Dentro dela está o seu projeto."),
        I("Lua Nova: Semear um Hábito", "Rituais lunares", "um hábito novo",
          "Este hábito nasce comigo agora.",
          "A semente é pequena e dura. Ela precisa de cuidado todo dia."),
        I("Lua Nova: Semear o Amor", "Rituais lunares", "um amor novo",
          "O amor nasce e cresce com a lua.",
          "A semente é cor-de-rosa e quente na sua mão."),
    ]),
    dict(id="pop_luaming", tecnica="Lua minguante: deixar ir", fonte=F_POP, nucleo="""
A lua minguante é o tempo de diminuir, de soltar, de deixar ir. O que míngua com a lua, sai da sua vida.

Hoje vamos deixar ir «ALVO».

[pausa 4]

Imagine-se à beira de um rio, de noite. No céu, uma lua minguante, fina como uma unha.

[pausa 8]

Na sua mão, um barquinho de papel.

«IMAGEM»

[pausa 8]

Coloque o barquinho na água. A correnteza começa a levá-lo.

[pausa 8]

Ele vai ficando menor... menor... até sumir na curva do rio.

[pausa 10]

Diga: {«FRASE»}

[pausa 12]

A cada noite a lua fica menor. E isso fica menor junto com ela.

[pausa 8]""", intencoes=[
        I("Lua Minguante: Soltar a Mágoa", "Rituais lunares", "uma mágoa",
          "Com a lua que míngua, a mágoa vai embora.",
          "Dentro do barquinho está escrita a mágoa."),
        I("Lua Minguante: Soltar o Vício", "Banimento", "um vício",
          "Com a lua que míngua, o vício perde a força.",
          "Dentro do barquinho está o nome do vício."),
        I("Lua Minguante: Soltar a Dívida", "Prosperidade", "as dívidas",
          "Com a lua que míngua, as dívidas diminuem.",
          "Dentro do barquinho estão as contas que você deve."),
    ]),
    dict(id="pop_luacresc", tecnica="Lua crescente: fazer crescer", fonte=F_POP, nucleo="""
A lua crescente é o tempo de fazer crescer. O que se pede nessa fase cresce junto com a lua, até a cheia.

Hoje vamos fazer crescer «ALVO».

[pausa 4]

Imagine-se olhando o céu do anoitecer. A lua é um arco brilhante, ficando maior.

[pausa 8]

Estenda as mãos para ela, como quem recebe.

[pausa 6]

Um raio prateado desce da lua até as suas mãos.

«IMAGEM»

[pausa 10]

Diga: {«FRASE»}

[pausa 10]

A cada noite, olhe a lua, se puder. E lembre: está crescendo.

[pausa 8]""", intencoes=[
        I("Lua Crescente: Fazer o Dinheiro Crescer", "Rituais lunares", "o dinheiro",
          "Como a lua cresce, o meu dinheiro cresce.",
          "Nas suas mãos, uma moeda de prata que aumenta de tamanho com a luz."),
        I("Lua Crescente: Fazer o Negócio Crescer", "Prosperidade", "o seu negócio",
          "Como a lua cresce, o meu negócio cresce.",
          "Nas suas mãos, uma pequena planta que cresce enquanto a luz cai sobre ela."),
        I("Lua Crescente: Fazer a Coragem Crescer", "Possibilidade", "a coragem",
          "Como a lua cresce, a minha coragem cresce.",
          "Nas suas mãos, uma pequena chama que fica mais alta a cada respiração."),
    ]),

    # ===================================================== PROTEÇÃO POPULAR
    dict(id="pop_patua", tecnica="Patuá: saquinho de proteção para levar junto", fonte=F_POP, nucleo="""
O patuá é um saquinho de pano, fechado, com ervas e objetos de proteção, que se leva junto ao corpo. Ele é muito usado na tradição brasileira.

Hoje vamos montar um patuá para «ALVO».

[pausa 4]

Imagine um pedacinho de pano à sua frente. Pequeno. Da cor certa.

«IMAGEM»

[pausa 8]

Coloque no centro do pano uma folha de arruda. Um galhinho de alecrim. Um dente de alho. Uma pitada de sal grosso.

[pausa 10]

Junte as pontas do pano e amarre com uma linha. Três voltas e um nó.

[pausa 8]

Segure o patuá entre as mãos e sopre sobre ele. Diga: {«FRASE»}

[pausa 10]

Leve ele com você, perto do corpo, sem mostrar a ninguém.

[pausa 8]""", intencoes=[
        I("Patuá de Proteção Pessoal", "Proteção", "a sua proteção pessoal",
          "Onde eu for, vou guardado.",
          "Um pano vermelho, cor da força."),
        I("Patuá para Viagem", "Proteção", "uma viagem segura",
          "Vou e volto em paz.",
          "Um pano branco, cor da paz."),
        I("Patuá para o Trabalho", "Prosperidade", "o seu trabalho",
          "Meu trabalho é guardado e abençoado.",
          "Um pano verde, cor do crescimento."),
    ]),
    dict(id="pop_portao", tecnica="Arruda e guiné no portão: guarda da entrada", fonte=F_POP, nucleo="""
Na tradição popular, plantar arruda, guiné ou espada-de-são-jorge na entrada da casa protege quem mora ali. As plantas ficam de guarda.

Hoje vamos colocar guardas para «ALVO».

[pausa 4]

Imagine o portão ou a porta de entrada da sua casa.

[pausa 6]

De um lado, plante um vaso de arruda. Do outro, um vaso de guiné.

[pausa 8]

Atrás deles, duas espadas-de-são-jorge, altas e retas, como guardas.

[pausa 8]

Regue as plantas e diga a cada uma: obrigado por guardar.

[pausa 8]

«IMAGEM»

[pausa 10]

{«FRASE»}

[pausa 12]""", intencoes=[
        I("Guardas do Portão: A Casa", "Proteção", "a proteção da casa",
          "Nesta casa só entra o bem.",
          "Veja alguém mal-intencionado chegando ao portão, parando, e indo embora sem entrar."),
        I("Guardas do Portão: A Empresa", "Institucional", "a proteção da empresa",
          "Nesta empresa só entra quem traz o bem.",
          "Veja as plantas na entrada do seu local de trabalho, e as pessoas entrando com bom humor."),
        I("Guardas do Portão: Contra Visitas Más", "Ataques", "visitas que trazem coisas ruins",
          "Quem vem para o mal, não passa daqui.",
          "Veja as folhas da arruda murcharem um pouco quando alguém ruim passa. Elas pegam o mal para si."),
    ]),
]
