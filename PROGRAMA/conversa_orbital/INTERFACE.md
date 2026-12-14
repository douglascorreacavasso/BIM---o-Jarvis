# Interface técnica

A tela usa a ponte HTTP já existente na porta seguinte à porta do site:

- `GET /api/conversa/saude`
- `POST /api/conversa/texto`
- `POST /api/conversa/falar`
- `GET /api/agenda/pendentes`

Contrato visual da esfera exposto por `window.BIMOrb`:

- `setMode('repouso' | 'ouvindo' | 'pensando' | 'falando')`
- `pulse(intensidade)`
- `webgl: true`

Se WebGL não estiver disponível, `orbital.js` usa a renderização Canvas 2D.
