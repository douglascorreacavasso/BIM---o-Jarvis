#!/bin/sh
# ponte de TESTE do BIM para as demonstrações de 07/12: fila do agente, pedidos e PARA_O_CLAUDE numa pasta de teste (nada vai para o executor de verdade)
D="D:/PROGRAMAS/MY_AI/07_APLICATIVOS_PROTOTIPOS_E_TESTES/BIM/testes/demo_programar"
export BIM_PORTA_SITE=8480 BIM_TELA_AJUSTES="$D/ajustes_teste.json" BIM_AGENTE_PASTA="$D/sandbox/agente" \
       BIM_GERENTE_FILA_PEDIDOS="$D/sandbox/fila_pedidos" BIM_GERENTE_PARA_O_CLAUDE="$D/sandbox/PARA_O_CLAUDE.md" PYTHONIOENCODING=utf-8
cd "D:/PROGRAMAS/MY_AI/07_APLICATIVOS_PROTOTIPOS_E_TESTES/BIM"
exec "C:/Users/Douglas/Downloads/ARCH-NEURAL 3D-MNLS v3/.venv/Scripts/python.exe" bat/BIM_bridge.py --port 8481
