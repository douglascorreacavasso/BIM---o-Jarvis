# Conversa Orbital do BIM

Tela principal do BIM desde 04/12/2026. Une conversa real, esfera WebGL e visão resumida de threads, contexto e recursos.

## Como abrir

Use o iniciador normal do BIM. `app/bim_programa.py` abre esta tela por padrão.

Telas preservadas:

- `BIM_PAGINA=tela_circulo/index.html`: grafo circular;
- `BIM_PAGINA=tela488/index.html`: réplica histórica criada pelo CIS.

## Peças

- `index.html`: estrutura acessível e responsiva;
- `orbital.css`: layout de computador/celular e conforto visual;
- `orbital_webgl.js`: shaders exatos da orbe do Douglas e adaptador de estados do BIM;
- `orbital.js`: conversa, voz, agenda visível e ligação com a ponte do BIM.

Os shaders do HTML fornecido pelo Douglas foram extraídos sem alterações. Scripts injetados, serviços externos e credenciais temporárias do ambiente que exportou o HTML não foram copiados.
