# -*- coding: utf-8 -*-
"""
cerebro.py — ferramenta de linha de comando pra abrir/analisar/consertar o cerebro.

Uso:
  python cerebro.py decompilar <cerebro.json> <pasta_saida>
  python cerebro.py recompilar <pasta_entrada> <cerebro_novo.json> [--indent]
  python cerebro.py verificar  <cerebro.json> [pasta_tmp]      # testa round-trip sem perda
  python cerebro.py diagnostico <cerebro.json> [saida.json]    # aponta os problemas
  python cerebro.py no <cerebro.json> <ID>                     # inspeciona 1 neuronio + vizinhos
"""

import sys
import os
import json

import nucleo
import diagnostico


def _uso():
    print(__doc__)
    sys.exit(1)


def cmd_decompilar(args):
    if len(args) < 2:
        _uso()
    m = nucleo.decompilar(args[0], args[1])
    print(f"OK — {m['n_nos']} neuronios, {m['n_arestas']} sinapses -> {args[1]}")
    print(f"Abra {os.path.join(args[1], '00_INDICE.md')}")


def cmd_recompilar(args):
    if len(args) < 2:
        _uso()
    indent = "--indent" in args
    r = nucleo.recompilar(args[0], args[1], indentado=indent)
    print(f"OK — recompilado {r['n_nos']} neuronios, {r['n_arestas']} sinapses -> {args[1]}")


def cmd_verificar(args):
    if len(args) < 1:
        _uso()
    tmp = args[1] if len(args) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(args[0])), "_verificacao_tmp")
    dif = nucleo.verificar(args[0], tmp)
    if dif is None:
        print("ROUND-TRIP PERFEITO — recompilado identico ao original (sem perda).")
    else:
        print("DIVERGENCIA encontrada:")
        print("  " + dif)
        sys.exit(2)


def cmd_diagnostico(args):
    if len(args) < 1:
        _uso()
    rel = diagnostico.diagnosticar(args[0])
    if len(args) > 1:
        with open(args[1], "w", encoding="utf-8") as f:
            json.dump(rel, f, ensure_ascii=False, indent=2)
        print(f"Relatorio salvo em {args[1]}")
    _resumo_humano(rel)


def cmd_no(args):
    if len(args) < 2:
        _uso()
    c = nucleo.carregar_cerebro(args[0])
    alvo = args[1]
    nos = [n for n in c["nodes"] if n.get("id") == alvo]
    if not nos:
        print(f"Nenhum neuronio com id {alvo}")
        return
    for n in nos:
        print("=== NEURONIO ===")
        print(json.dumps(n, ensure_ascii=False, indent=2))
    entra = [e for e in c["edges"] if e.get("to") == alvo]
    sai = [e for e in c["edges"] if e.get("from") == alvo]
    print(f"\n<- ENTRADAS ({len(entra)}):")
    for e in entra[:20]:
        print(f"   {e.get('from')}  peso={e.get('peso')} hebb={e.get('hebb_count')} tipo={e.get('tipo')}")
    print(f"\n-> SAIDAS ({len(sai)}):")
    for e in sai[:20]:
        print(f"   {e.get('to')}  peso={e.get('peso')} hebb={e.get('hebb_count')} tipo={e.get('tipo')}")


def _resumo_humano(rel):
    ig = rel["integridade"]
    print("\n================ DIAGNOSTICO ================")
    print("[INTEGRIDADE]")
    print(f"  ids de neuronio duplicados : {ig['nos_com_id_duplicado']}")
    print(f"  ids de sinapse duplicados  : {ig['arestas_com_id_duplicado']}")
    print(f"  sinapses 'from' inexistente: {ig['sinapses_from_inexistente']}")
    print(f"  sinapses 'to' inexistente  : {ig['sinapses_to_inexistente']}")
    print(f"  threshold invalido (<=0)   : {ig['threshold_invalido']}")
    print(f"  acumulador invalido (NaN)  : {ig['acumulador_invalido']}")
    print(f"  peso invalido (NaN)        : {ig['peso_invalido']}")
    print(f"  neuronios orfaos (0 conex) : {ig['nos_orfaos']}")
    p = rel["pesos"]
    print("[PESOS]")
    print(f"  peso: {p['peso']}")
    print(f"  _co_disparo|.|: max={p['_co_disparo_abs'].get('max')}  gigantes>1e4={p['arestas_co_disparo_gigante_>1e4']}")
    print(f"  _peso_pre_sono2|.|: max={p['_peso_pre_sono2_abs'].get('max')}  gigantes>1e6={p['arestas_pre_sono_gigante_>1e6']}")
    print("[CAMADAS] mais inchadas (camada, qtd, %):")
    for cam, qtd, pc in rel["camadas"]["dominantes_por_qtd_%"][:6]:
        print(f"  {cam:<16} {qtd:>6}  {pc}%")
    f = rel["area_de_fala"]
    print("[AREA DE FALA]")
    print(f"  config de hubs presente: {f['tem_config_area_fala']}")
    if f.get("hubs_inexistentes"):
        print(f"  !! hubs referenciados que NAO existem: {f['hubs_inexistentes']}")
    if f.get("hubs_detalhe"):
        for d in f["hubs_detalhe"]:
            print(f"   - {d['papel']}={d['id']} existe={d['existe']} thr={d['threshold']} "
                  f"grau_in={d['grau_entrada']} grau_out={d['grau_saida']} disparos={d['disparos']}")
    for cam in ("lexico", "gramatica", "broca", "conceito"):
        d = f.get(f"camada_{cam}", {})
        print(f"   camada {cam:<10}: {d.get('neuronios')} neuronios, "
              f"{d.get('conectados')} conectados, {d.get('com_texto')} com texto")
    print("=============================================")


_COMANDOS = {
    "decompilar": cmd_decompilar,
    "recompilar": cmd_recompilar,
    "verificar": cmd_verificar,
    "diagnostico": cmd_diagnostico,
    "no": cmd_no,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in _COMANDOS:
        _uso()
    _COMANDOS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
