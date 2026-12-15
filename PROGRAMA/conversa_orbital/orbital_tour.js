/* orbital_tour.js — TOUR GUIADO da tela nova do BIM (Conversa orbital). Claude, 06/12/2026.
   Padrão do doug para todos os programas: balões que apontam cada parte da tela, "primeiro isto, depois isto", e o manual curto em documento
   (MANUAL_DO_BIM.docx, pasta docs). Usa o motor COMUM tour.js (E:\PROJETOS\_COMUM\TOUR_GUIADO; cópia em ..\js\tour.js).
   Abre com F1 ou dizendo/escrevendo "tour", "como eu uso o BIM?", "me ensina a usar" (o código entende em bat\bim_tour.py).
   Navega com "próximo", "voltar", "repete", "espera", "continua", "sair do tour" (escritos ou pelo microfone) ou com as setas e Esc.
   O BIM LÊ cada balão em voz alta e avança sozinho 5 s depois, a menos que você diga "espera". */
(function () {
  'use strict';
  if (!window.Tour) return;
  function vis(sel) {                 // alvo só se estiver na tela agora (no celular o menu e o painel ficam recolhidos): senão o balão fica no centro
    return function () {
      var e = document.querySelector(sel);
      if (!e) return null;
      var b = e.getBoundingClientRect(), cs = getComputedStyle(e);
      return (b.width > 4 && b.height > 4 && cs.visibility !== 'hidden' && b.right > 0 && b.left < innerWidth) ? e : null;
    };
  }
  var PASSOS = [
    { alvo: null, titulo: 'Bem-vindo ao BIM',
      texto: 'Esta é a conversa do BIM. Vou mostrar cada parte da tela, uma de cada vez. Primeiro olhe o balão e a seta; depois diga ou escreva próximo.',
      fala: 'Bem-vindo ao BIM. Esta é a nossa conversa. Vou mostrar cada parte da tela, uma de cada vez. Diga ou escreva próximo para avançar, voltar para rever, espera para eu parar, ou sair do tour.',
      dicas: ['próximo', 'voltar', 'repete', 'espera', 'sair do tour'], rotuloDicas: 'Para andar pelo tour, fale ou escreva:' },
    { alvo: vis('#orbePalco'), titulo: 'A esfera',
      texto: 'A esfera mostra o que o BIM está fazendo. Parada, ele espera. Em escuta, o núcleo acende de leve. Pensando, quatro véus dançam. Falando, raios de luz saem do centro a cada sílaba. Depois da primeira mensagem ela fica menor no topo da conversa.',
      fala: 'Esta é a minha esfera. Parada, eu espero. Quando escuto, o núcleo acende de leve. Quando penso, quatro véus de luz dançam. E quando falo, raios saem do centro a cada sílaba. Depois da primeira mensagem ela fica menor, no topo da conversa.' },
    { alvo: vis('.estado-geral'), titulo: 'O estado',
      texto: 'Aqui o BIM diz em palavras: ouvindo, pensando, falando ou repouso.',
      fala: 'Aqui eu digo em palavras o que estou fazendo: ouvindo, pensando, falando ou em repouso.' },
    { alvo: vis('#entrada'), titulo: 'Escrever para o BIM',
      texto: 'Escreva aqui e aperte Enter (ou a seta). Shift mais Enter pula de linha. Tudo que você escreve passa pelo mesmo caminho da voz.',
      fala: 'Escreva aqui e aperte Enter. Shift mais Enter pula de linha. Tudo que você escreve passa pelo mesmo caminho da voz.',
      dicas: ['Bom dia', 'me explica o que é um grafo'] },
    { alvo: vis('#microfone'), titulo: 'Falar com o BIM',
      texto: 'Toque no microfone, fale uma frase e o texto entra sozinho. Ele escuta uma frase de cada vez. Se o navegador não tiver reconhecimento de voz, escreva normalmente.',
      fala: 'Toque no microfone, fale uma frase, e o texto entra sozinho. Eu escuto uma frase de cada vez. Se o navegador não tiver reconhecimento de voz, escreva normalmente.' },
    { alvo: vis('#novaConversa'), titulo: 'Nova conversa',
      texto: 'Começa uma conversa em branco. A anterior continua guardada na árvore de projetos.',
      fala: 'Aqui começa uma conversa em branco. A anterior continua guardada na árvore de projetos.' },
    { alvo: vis('#arvoreProjetos'), titulo: 'Projetos e conversas',
      texto: 'Esta é a árvore real do BIM: cada projeto e as conversas dele. Clique num projeto para abrir; clique numa conversa para ver uma prévia do relatório indexado, somente leitura.',
      fala: 'Esta é a árvore real: cada projeto e as conversas dele. Clique num projeto para abrir, e numa conversa para ler a prévia do relatório indexado.' },
    { alvo: vis('#buscar'), titulo: 'Pesquisar',
      texto: 'Pesquisa dentro da conversa que está na tela.',
      fala: 'Aqui você pesquisa dentro da conversa que está na tela.' },
    { alvo: vis('#painelThreads'), titulo: 'Threads: o que está andando',
      texto: 'Estas são as atividades de verdade do Gerente e do Executor: em andamento, aguardando uma decisão sua e concluídas. Lê a fila real, nada é de enfeite.',
      fala: 'Estas são as atividades de verdade do meu gerente e do executor: o que está andando, o que aguarda uma decisão sua e o que já terminou. É a fila real, nada é de enfeite.' },
    { alvo: vis('.nav[data-nav="ferramentas"]'), titulo: 'Menu: Conversa, Projetos, Artefatos e Ferramentas',
      texto: 'Conversa volta para a caixa de escrever. Projetos mostra a árvore. Artefatos lista o que eu criei no workspace. Ferramentas mostra tudo o que você pode me pedir; toque numa linha e ela vai para a caixa.',
      fala: 'Neste menu: Conversa volta para a caixa de escrever. Projetos mostra a árvore. Artefatos lista o que eu criei. E Ferramentas mostra tudo o que você pode me pedir.' },
    { alvo: vis('#anexar'), titulo: 'Anexar um arquivo de texto',
      texto: 'O mais, à esquerda da caixa, abre um arquivo de texto do seu computador; eu leio e resumo.',
      fala: 'O botão mais abre um arquivo de texto do seu computador. Eu leio e resumo para você.' },
    { alvo: vis('.abas button[data-painel="conselho"]'), titulo: 'Conselho de agentes',
      texto: 'Seis agentes (Socrático, Cético, Pesquisador, Criativo, Executor e Juiz) discutem o assunto da conversa. Aqui você vê as falas deles e liga ou desliga. Quando têm uma ideia, eu falo, no máximo a cada 3 minutos.',
      fala: 'Esta é a aba do conselho. Seis agentes discutem o assunto da nossa conversa. Você vê as falas deles e pode ligar ou desligar. Quando eles têm uma ideia, eu te conto.' },
    { alvo: vis('.abas'), titulo: 'Contexto',
      texto: 'Na aba Contexto você vê os tokens informados na última geração, a janela solicitada ao Ollama e o histórico elegível. Quando não há métricas, os campos ficam sem valor.',
      fala: 'Na aba Contexto você vê as métricas da última geração, o modelo utilizado e o histórico elegível. Quando não recebo uma métrica, não invento o valor.' },
    { alvo: vis('#textoMaior'), titulo: 'Letra maior',
      texto: 'Aumenta o tamanho do texto, para ler com conforto.',
      fala: 'Este botão aumenta a letra, para você ler com conforto.' },
    { alvo: null, titulo: 'O que você pode pedir',
      texto: 'Primeiro, converse normalmente: o BIM faz perguntas para ajudar você a pensar. Depois, se quiser uma ação, peça assim:',
      fala: 'Primeiro, converse normalmente: eu faço perguntas para ajudar você a pensar. Você pode perguntar da minha tela e me pedir para mudá-la, pesquisar na internet, procurar nos seus dados e fazer contas. Para uma ação, peça assim: anota que, me lembra amanhã às nove, o que eu tenho na agenda, cria um arquivo, roda o script, lê o arquivo, olha a minha tela. E, para trabalho maior, faz a tarefa, seguido do que quer.',
      dicas: ['o que tem na sua tela?', 'deixa a esfera menor', 'muda o fundo para azul escuro', 'pesquisa na internet ...', 'procura nas suas memórias ...', 'quanto é 17 vezes 23?',
              'anota que falta bateria', 'me lembra amanhã às 9 de ...', 'o que eu tenho na agenda?', 'adia meia hora', 'cria um arquivo chamado ...', 'roda o script ...',
              'lê o arquivo ...', 'olha a minha tela', 'faz a tarefa: ...', 'como está a tarefa?', 'desfaz'] },
    { alvo: null, titulo: 'Segurança: eu sempre pergunto',
      texto: 'Antes de criar arquivo, anotar, rodar script, agendar, olhar a tela ou pôr uma tarefa na fila, o BIM diz o que vai fazer e pergunta: posso? Só o seu sim executa. Não, ou outro assunto, cancela. Programa seu só recebe proposta, nunca é alterado sozinho.',
      fala: 'Antes de criar arquivo, anotar, rodar script, agendar, olhar a tela ou pôr uma tarefa na fila, eu digo o que vou fazer e pergunto: posso? Só o seu sim executa. Não, ou outro assunto, cancela. E um programa seu só recebe proposta: eu nunca altero sozinho.',
      dicas: ['sim', 'não'], rotuloDicas: 'Responda:' },
    { alvo: null, titulo: 'Pronto',
      texto: 'Para ver este tour de novo, escreva tour ou aperte F1. O manual curto, em documento, está na pasta do BIM: MANUAL_DO_BIM.',
      fala: 'Pronto. Para ver este tour de novo, escreva tour, ou aperte F1. O manual curto, em documento, está na pasta do BIM, com o nome MANUAL DO BIM.',
      dicas: ['tour', 'F1'], rotuloDicas: 'Para rever:' }
  ];
  var raiz = document.documentElement.style;          // cores suaves (visão sensível do doug)
  raiz.setProperty('--tour-bg', '#f6f2ea'); raiz.setProperty('--tour-fg', '#24262d'); raiz.setProperty('--tour-acc', '#c9d6f2');
  var auto = true, temporizador = null, PAUSA = 5000, geracao = 0, narrando = null;
  function passoValido(token, atual, ativo, passo, esperado) {
    return token === atual && ativo && passo === esperado;
  }
  function vigente(token, i) { return passoValido(token, geracao, window.Tour.ativo() && window.Tour.pronto(), window.Tour.passo(), i); }
  function agendar(i, token) {
    if (!vigente(token, i) || !auto || narrando === token) return;
    clearTimeout(temporizador);
    temporizador = setTimeout(function () { if (auto && vigente(token, i)) window.Tour.proximo(); }, PAUSA);
  }
  window.Tour.registrar({
    nome: 'bim', titulo: 'Tour do BIM', passos: PASSOS,
    aoMostrar: function (p, i) {
      clearTimeout(temporizador);
      var token = ++geracao;
      narrando = token;
      var valido = function () { return vigente(token, i); };
      var fim = function () { if (narrando === token) narrando = null; if (auto && valido()) agendar(i, token); };
      try {
        var pr = (window.BIMVivo && window.BIMVivo.falar) ? window.BIMVivo.falar(p.fala || p.texto, 'calmo', valido) : null;
        Promise.resolve(pr).then(fim, fim);
      } catch (e) { fim(); }
    },
    aoSair: function () { ++geracao; narrando = null; clearTimeout(temporizador); }
  });
  document.addEventListener('keydown', function (e) {            // F1 abre (ou repete); R repete com o tour aberto, fora dos campos de texto
    var campo = /^(INPUT|TEXTAREA)$/.test((document.activeElement || {}).tagName || '');
    if (e.key === 'F1') { e.preventDefault(); if (window.Tour.ativo()) window.Tour.repetir(); else { auto = true; window.Tour.iniciar('bim'); } }
    else if ((e.key === 'r' || e.key === 'R') && window.Tour.ativo() && !campo) { e.preventDefault(); window.Tour.repetir(); }
  }, true);
  window.BIMTour = {
    ativo: function () { return window.Tour.ativo(); },
    iniciar: function () { auto = true; window.Tour.iniciar('bim'); },
    comando: function (c) {
      if (c === 'iniciar') { auto = true; window.Tour.iniciar('bim'); }
      else if (c === 'proximo') window.Tour.proximo();
      else if (c === 'voltar') window.Tour.voltar();
      else if (c === 'repetir') window.Tour.repetir();
      else if (c === 'pausar') { auto = false; clearTimeout(temporizador); }
      else if (c === 'continuar') { auto = true; if (window.Tour.ativo()) agendar(window.Tour.passo(), geracao); }
      else if (c === 'sair') window.Tour.sair();
    },
    _passos: PASSOS
  };
})();
