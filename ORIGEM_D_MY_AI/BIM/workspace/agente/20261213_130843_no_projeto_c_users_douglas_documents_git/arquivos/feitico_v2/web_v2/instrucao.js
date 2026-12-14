/* Textos do modo instrução (F1), dos balões ao passar o mouse e dos tutoriais. Claude, 01/12 e 02/12/2026. */
window.INSTRUCAO_TELA={
 '/painel':[['.atalhos a:nth-child(1)','Montar: escolha entrada, técnica e saída e preencha o alvo.'],['.atalhos a:nth-child(2)','Revisar e gerar: confere o texto e gera o áudio.'],
      ['.atalhos a:nth-child(3)','Praticar: ouvir com a respiração e o botão de saída segura.'],['.atalhos a:nth-child(4)','Diário: suas práticas e notas.'],
      ['.atalhos a:nth-child(5)','Aprendizado: o que funciona para você, com o N de cada coisa.'],['#sug','Sugestão do grafo, sempre com o motivo.'],
      ['#ult','Últimas práticas e a nota calculada.'],['#aud','Atalho para praticar um áudio já feito.'],['#f1','F1 liga e desliga esta ajuda em qualquer tela.']],
 '/montar':[['#trilho','Trilho: entrada, núcleo e saída, com o tempo de cada pedaço.'],['#sugerir','Sugerir pelo grafo: escolhe entrada e saída pelo seu diário.'],
      ['#sono','Áudio de sono: troca as saídas pelas de dormir.'],['#entradas','Entradas: o começo do ritual (relaxar). Cada uma mostra N e peso.'],
      ['#nucleos','Núcleos: as técnicas, cada uma com a fonte.'],['#saidas','Saídas: como voltar, ou dormir.'],['#intencao','Intenção pronta: preenche as marcas para você.'],
      ['#montar','Montar e conferir: não gera áudio, só mostra o texto e os bloqueios.'],['#enviar','Envia o texto para Revisar e gerar.']],
 '/revisar':[['#roteiro','Abra um roteiro da biblioteca ou escreva um novo.'],['#voz','Voz: a mistura alterna femininas e masculinas do HIPNO·LAB.'],['#fundo','Som de fundo (fones nos binaurais).'],
      ['#texto','Texto guiado: linha em branco separa falas, [pausa 5] silêncio, {palavra} comando.'],['#faixa','Faixa de blocos: fala, silêncio e comando.'],
      ['#conf','Conferência: o que bloqueia e o que só avisa. Clique para ir à linha.'],['#resumo','Estimativa de duração.'],['#gerar','Gerar só libera sem bloqueios.'],['#trabalhos','Acompanhe a geração aqui.']],
 '/praticar':[['#item','Escolha o áudio.'],['#avisos','Avisos: fones e não ouvir dirigindo.'],['#circulo','Respiração 4-2-6: inspire, segure, solte.'],['#parado','Reduzir movimento: só o texto.'],
      ['#player','Play começa a prática.'],['.marcas','Marcas rápidas durante o áudio.'],['#esc','Voltar ao corpo agora (Esc): para tudo e aterra por 40 s.']],
 '/sentiu':[['#nit','Nitidez da imagem: 1 = nenhuma imagem (inverso do VVIQ).'],['#momento','Momento mais forte.'],['#emocoes','Emoções.'],['#corpo','Corpo.'],
      ['#incomodo','Marque se algo incomodou.'],['#adormeci','Adormeci não conta como falha.'],['#salvar','Salvar entra no aprendizado.'],['#pular','Pular só registra que ouviu e não pesa.']],
 '/diario':[['#mapa','Mapa das últimas 4 semanas.'],['#tend','Tendência só com 5 ou mais práticas com nota.'],['#tb','Tabela das práticas, com o que foi marcado.']],
 '/aprendizado':[['#resumo','Resumo do que há de nota.'],['#g','Grafo: tamanho = N, âmbar acima da sua média, cinza sem tendência.'],['#tb','Pesos: diferença para a sua média, só com N de 5 ou mais.']],
 '/vozes':[['#frase','Frase que as duas vozes leem.'],['#xtts','Neurais usam a placa de vídeo e podem esperar.'],['#novo','Novo par: sorteia duas vozes sem mostrar o nome.'],
      ['#votar','Seu voto vira feedback.'],['#rk','Ranking dos seus votos, com N.'],['#pr','Dicionário de pronúncia: a voz lê a grafia da direita.'],['#lic','Licença de cada voz.']],
 '/categorias':[['#tb','Id fixo, rótulo que se pode trocar, padrões de fundo e velocidade.'],['#origem','Mesclar: de qual categoria.'],['#destino','Para qual categoria.'],
      ['#previa','Prévia antes de mexer em qualquer arquivo.'],['#mesclar','Mescla com cópia do valor antigo.'],['#mig','Migrações numeradas: desfaça a mais recente.']],
 '/outra-pessoa':[['#modos','Três modos: para ela ouvir, por ela à distância e casa.'],['#alias','Só um apelido neutro; o nome real não é guardado.'],['#consente','Sem este consentimento não há áudio.'],
      ['#fogo','Aviso de vela e defumador.'],['#comodos','Cômodos do percurso.'],['#montar','Monta o percurso, com pausa em cada cômodo.'],['#exp','Exporta o áudio sem dados do computador.']],
 '/configuracoes':[['#campos','Valores da mixagem, com faixa permitida.'],['#salvar','Salvar valida antes de gravar.'],['#motor','O que há de voz neste computador.'],
      ['#lote','Lote noturno: sempre pela fila do executor.'],['#pastas','Onde estão as coisas.'],['#copia','Cópia do catálogo e dos dados.']]
};

window.INSTRUCAO_TELA['/']=[['#atalhos .at:first-child','Abrir o livro: as abas do lado direito são os tipos de ritual.'],['#atNovo','Novo feitiço: monta um ritual seu.'],
  ['#atCont','Continuar o último ritual que você abriu.'],['#atPrat','Praticar o último áudio pronto.'],['.modal','Modalidades: atalhos para os tipos mais usados.'],
  ['#recentes','Recentes: os últimos rituais abertos.'],['#segVoz','Escolha a voz: feminina ou masculina do HIPNO·LAB.'],['#abas','Abas da lista telefônica: passe o mouse para ler, clique para abrir.'],['#capa','Clique na capa para abrir o livro.']];
window.TUTORIAL_TELA={
 '/':[
  {alvo:null,titulo:'Bem-vindo ao Feitiço Guiado',texto:'Este é o livro dos seus rituais de imaginação guiada. Em 2 minutos eu mostro onde fica cada coisa. Use as setas do teclado ou os botões do balão; Esc sai (na primeira vez o tutorial precisa ser terminado).'},
  {alvo:'#atalhos .cx:first-child',titulo:'1. Início rápido',texto:'Os quatro atalhos levam direto ao que se faz mais: abrir o livro, começar um feitiço novo, continuar o último ritual aberto e praticar o último áudio.'},
  {alvo:'.modal',titulo:'2. Modalidades',texto:'Atalhos de tipo: Sono, Proteção, Foco no trabalho e Casa. Cada um abre o livro já na aba certa.'},
  {alvo:'#recentes',titulo:'3. Recentes',texto:'Cada ritual que você abre fica guardado aqui, como os arquivos recentes de qualquer programa. Clique para voltar nele.'},
  {alvo:'#segVoz',titulo:'4. A voz que fala com você',texto:'Escolha Feminina ou Masculina. São as vozes do HIPNO·LAB: Nova e Aaron (neurais). Se a placa de vídeo estiver ocupada por outro trabalho, toca na hora com Maria ou Daniel e troca sozinho para a neural quando ela ficar livre.'},
  {alvo:'#capa',titulo:'5. A capa do livro',texto:'Clique na capa para o livro abrir. Vou abrir agora para mostrar as páginas.',antes:()=>{}},
  {alvo:'#abas',titulo:'6. As abas laterais',texto:'Como numa lista telefônica antiga: cada aba colorida é um tipo de ritual (Proteção, Limpeza, Prosperidade, Sono...). Passe o mouse para ler o nome e quantos rituais tem; clique para abrir as páginas daquele tipo.',antes:()=>{document.getElementById('capa').click();return new Promise(r=>setTimeout(r,1500));}},
  {alvo:'#mandImg',titulo:'7. A mandala do tipo',texto:'Cada tipo tem a sua mandala, desenhada pelo motor de mandalas do HIPNO·LAB, com foco no centro para ajudar a concentração. Ela gira bem devagar (o "parar movimento" no topo desliga).',semAlvo:'Abra uma aba para ver a mandala.'},
  {alvo:'#selEstilo',titulo:'8. Estilos de representação',texto:'Troque o estilo (46 desenhos: lótus, yantra, portal, rosa dos ventos...) e a paleta de cores. O livro lembra a sua escolha para cada tipo.',semAlvo:'Abra uma aba para trocar o estilo.'},
  {alvo:'#ouvirInst',titulo:'9. Guia de concentração',texto:'Abre a mandala grande e a voz conduz cada passo: quando o passo manda falar uma frase três vezes, ela é falada três vezes, devagar. Pausar guarda o ponto onde você parou e Continuar segue dali; Recomeçar volta ao início. O botão Tela cheia aumenta a mandala. Também dá para ler logo abaixo.',semAlvo:'Abra uma aba para abrir o guia.'},
  {alvo:'#lista',titulo:'10. Os rituais escritos',texto:'Na página da direita ficam os rituais daquele tipo, com a duração. O símbolo ♪ quer dizer que já existe áudio pronto.',semAlvo:'Abra uma aba para ver os rituais.'},
  {alvo:'#segModo',titulo:'11. Jeitos de ver o ritual',texto:'Página (texto corrido), Cartões (uma fala por cartão), Trilha (linha do tempo com falas, pausas e comandos) e Roda (as falas em volta de uma mandala).',semAlvo:'Escolha um ritual para ver os modos.'},
  {alvo:'#ouvirTrecho',titulo:'12. Ouvir, praticar ou gerar',texto:'Ouvir trecho toca o começo com a voz escolhida. Praticar abre o áudio pronto com legenda e respiração; Gerar o áudio leva para Revisar e gerar.',semAlvo:'Escolha um ritual para ver estes botões.'},
  {alvo:'#aulaBtn',titulo:'13. A aula (estilo jogo)',texto:'Aqui fica a aula: 13 lições com pontos e níveis. No modo aula a tela usa dados de exemplo e nada é gravado. Dá para pular para qualquer lição e voltar de onde parou.'},
  {alvo:'#f1',titulo:'14. Ajuda e dicas',texto:'F1 mostra os balões numerados da tela. E em qualquer botão, é só parar o mouse em cima para ver um balãozinho dizendo o que ele faz.'}],
 '/praticar':[
  {alvo:null,titulo:'Praticar',texto:'Aqui você ouve o áudio com respiração guiada, legenda e um som de fundo para concentrar. O botão Voltar ao corpo (Esc) para tudo a qualquer momento.'},
  {alvo:'#item',titulo:'1. Escolha o áudio',texto:'Os áudios prontos da biblioteca. Vindo do livro, ele já chega escolhido.'},
  {alvo:'#avisos',titulo:'2. Avisos',texto:'Se o fundo for binaural, use fones. Nunca ouça dirigindo.'},
  {alvo:'#legendaBox',titulo:'3. Legenda mística',texto:'A frase que a voz está dizendo aparece aqui com uma luz suave, para ler enquanto ouve. Dá para desligar se preferir só ouvir.',semAlvo:'A legenda aparece quando o áudio tem texto.'},
  {alvo:'#sinoBox',titulo:'4. Sino tibetano ou zumbido',texto:'Um som de fundo para concentração: sino tibetano a cada tanto, zumbido grave contínuo (om) ou nada. O volume é separado do áudio.',semAlvo:'Escolha o som de fundo aqui.'},
  {alvo:'#circulo',titulo:'5. Respiração 4-2-6',texto:'O círculo cresce ao inspirar, para ao segurar e diminui ao soltar.'},
  {alvo:'#player',titulo:'6. Play começa',texto:'Apertar play começa a prática; pausar para a respiração.'},
  {alvo:'.marcas',titulo:'7. Marcas rápidas',texto:'Toque para anotar um momento (forte, distraiu, imagem nítida) sem parar o áudio.'},
  {alvo:'#esc',titulo:'8. Voltar ao corpo',texto:'Para tudo e leva a 40 segundos de aterramento. A tecla Esc faz o mesmo.'}]
};
window.DICAS_EXTRA={};

/* feitico_pistas_gep (06/12/2026): balões dos dois volumes (Praticar) e do grafo GEP (Aprendizado) */
(function(){var I=window.INSTRUCAO_TELA||{},T=window.TUTORIAL_TELA||{};
  if(I['/praticar'])I['/praticar'].splice(5,0,['#vols','Volume da voz e do fundo, cada um no seu controle (só em áudios gerados com pistas separadas).']);
  if(I['/aprendizado'])I['/aprendizado'].push(['#gep','Grafo GEP: o que o programa guarda no formato dos programas do doug, com a validação do contrato.']);
  if(T['/praticar']){var k=T['/praticar'].findIndex(function(x){return x.alvo==='#player';});
    T['/praticar'].splice(k<0?T['/praticar'].length:k,0,{alvo:'#vols',titulo:'Voz e fundo separados',texto:'Ajuste a voz e o fundo cada um no seu controle. Vale só para áudios gerados com as duas pistas; os antigos saem mixados.',semAlvo:'Esta parte aparece quando o áudio escolhido tem as duas pistas (voz e fundo).'});}
  if(T['/aprendizado'])T['/aprendizado'].push({alvo:'#gep',titulo:'Grafo GEP',texto:'Aqui você vê o arquivo do grafo, quantos nós, arestas e episódios ele tem e se o validador do contrato passou. "Sincronizar agora" confere as práticas novas.'});
})();

/* feitico_marcacoes (06/12/2026): balões do editor com as ferramentas de fala e da página de tutorial */
(function(){var I=window.INSTRUCAO_TELA||{},T=window.TUTORIAL_TELA||{};
  if(I['/revisar'])I['/revisar'].splice(4,0,['#ferr','Ferramentas de fala: selecione um trecho do texto e clique no efeito (mais alto, sussurrando...). Também tem pausa, sons, lista completa e ouvir o trecho.']);
  if(T['/revisar']){var k=T['/revisar'].findIndex(function(x){return x.alvo==='#texto';});
    T['/revisar'].splice(k<0?T['/revisar'].length:k+1,0,{alvo:'#ferr',titulo:'Ferramentas de fala',texto:'Selecione um trecho do texto e clique num efeito: ele escreve a marcação por você. Três pontinhos fazem pausa sem falar. O botão "ouvir trecho" toca só aquele pedaço antes de gerar tudo.'});}
  I['/marcacoes']=[['#intro','O que são as marcações de fala.'],['#licoes','Dez lições curtas, cada uma com um exemplo que você pode ouvir.'],['#experimente','Escreva o seu e ouça aqui.'],['#ref','Lista completa de efeitos, com sinônimos.'],['#sons','Sons sem voz.'],['#num','Valores exatos de volume, velocidade e tom.']];
})();

/* feitico_mesas (06/12/2026): balões da tela Mesas (ligação com o Laboratório Esotérico) e dos anexos */
(function(){var I=window.INSTRUCAO_TELA||{},T=window.TUTORIAL_TELA||{};
  I['/mesas']=[['#intro','As mesas moram no Laboratório Esotérico; aqui você escolhe um desenho pronto e leva para o feitiço.'],['#abrirLab','Abre o Laboratório, onde ficam as mesas completas.'],['#abasM','Três mesas: sigilos, estudos de ponto riscado e gráficos de radiestesia.'],['#conteudo','Clique em Usar no desenho que quiser.']];
  T['/mesas']=[{alvo:'#intro',titulo:'Mesas do Laboratório',texto:'Sigilos, pontos riscados (só como estudo) e gráficos de radiestesia são criados e testados no Laboratório Esotérico. Aqui você escolhe um desenho pronto e leva para o seu feitiço.'},
    {alvo:'#abrirLab',titulo:'Abrir as mesas',texto:'Se o Laboratório estiver fechado, este botão abre. Espere alguns segundos e os desenhos aparecem.'},
    {alvo:'#abasM',titulo:'As três mesas',texto:'Sigilos, pontos riscados (estudo de composição) e gráficos de radiestesia.'},
    {alvo:'#conteudo',titulo:'Usar um desenho',texto:'Clique em Usar. Depois leve para o Montar, ou anexe a um áudio que já existe: o desenho aparece na tela Praticar.',semAlvo:'Os desenhos aparecem quando o Laboratório está aberto.'}];
  if(I['/praticar'])I['/praticar'].push(['#anexoBox','O sigilo ou gráfico que você ligou a este áudio, escolhido nas Mesas.']);
  if(I['/montar'])I['/montar'].push(['#anexoMontar','Sigilo ou gráfico das Mesas que vai junto com este feitiço (opcional).']);
})();
