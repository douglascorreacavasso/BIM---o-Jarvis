"""Advisory-only BIM checkpoint review. Never imports or runs the agent."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3

STEPS=("rever_evidencia", "rever_checkpoint")
MAX_SIZE=1024*1024
_SCHEMA="""CREATE TABLE IF NOT EXISTS revisoes_bim_v1 (
    identidade TEXT PRIMARY KEY,
    grupo TEXT NOT NULL,
    contexto TEXT NOT NULL,
    acao TEXT NOT NULL,
    util INTEGER NOT NULL CHECK(util IN (0,1))
)"""
_ID=re.compile(r"[0-9]{8}_[0-9]{6}_[a-z0-9_]{1,52}\Z")
_GROUP=re.compile(r"[a-z0-9][a-z0-9_-]{0,39}\Z")

def carregar(raiz, tid):
    if not _ID.fullmatch(tid):
        raise ValueError("ID de tarefa inválido.")
    raiz=Path(raiz).resolve(strict=True)
    pasta=raiz/tid
    arquivo=pasta/"tarefa.json"
    if pasta.is_symlink() or arquivo.is_symlink() or arquivo.resolve(strict=True)!=arquivo or not arquivo.is_file():
        raise ValueError("Checkpoint fora do caminho esperado.")
    with arquivo.open("rb") as f:
        raw=f.read(MAX_SIZE+1)
    if len(raw)>MAX_SIZE:
        raise ValueError("Checkpoint excede o limite.")
    estado=json.loads(raw)
    if not isinstance(estado,dict) or estado.get("id")!=tid:
        raise ValueError("Checkpoint não corresponde à tarefa.")
    return estado

def analisar(estado):
    """Project the native state into allowlisted metadata; never return commands, paths or raw text."""
    status=estado.get("status")
    passo,mudanca,teste=(estado.get(k) for k in ("passo","ultima_mudanca","ultimo_teste_ok"))
    if status not in ("travada","limite"):
        return {"permitidas":(), "motivo":"estado_ativo_final_ou_desconhecido"}
    if type(passo) is not int or type(mudanca) is not int or not 0<=mudanca<=passo<=100000:
        return {"permitidas":(), "motivo":"checkpoint_invalidado"}
    execs=estado.get("executados")
    if not isinstance(execs,list) or len(execs)>1000:
        return {"permitidas":(), "motivo":"historico_invalido"}
    valido=(type(teste) is int and mudanca<=teste<=passo and any(
        isinstance(x,dict) and type(x.get("passo")) is int and x["passo"]==teste and
        type(x.get("codigo")) is int and x["codigo"]==0 for x in execs
    ))
    if not valido:
        return {"permitidas":("rever_checkpoint",), "motivo":"evidencia_ausente_ou_antiga"}
    janela=estado.get("janela")
    ultimo=janela[-1] if isinstance(janela,list) and janela and isinstance(janela[-1],dict) else {}
    ferramenta=ultimo.get("ferramenta")
    falhou=ultimo.get("ok") is False
    tipo="memoria" if ferramenta=="memoria" and falhou else "teste" if ferramenta=="executar" and falhou else "outro"
    return {"permitidas":STEPS, "motivo":"evidencia_registrada_mesma_revisao",
            "contexto":status+":"+tipo, "prova_passo":teste, "passo":passo, "mudanca":mudanca}

def grupo_validado(grupo):
    if not isinstance(grupo,str) or not _GROUP.fullmatch(grupo):
        raise ValueError("Informe um código de projeto sem caminhos nem dados pessoais.")
    return grupo

def recomendar(estado, db=None, grupo=None):
    info=analisar(estado)
    permitidas=info["permitidas"]
    base=permitidas[0] if permitidas else None
    resposta={"baseline":base,"sugestao":base,"executa":False,"modo":"auditoria_manual",**info}
    if permitidas != STEPS or db is None or grupo is None:
        return resposta
    # Independent projects only. Each contributes equally per action.
    projetos=defaultdict(list)
    for acao,n,v in db.execute(
        "SELECT acao,count(*),sum(util) FROM revisoes_bim_v1 WHERE contexto=? AND grupo<>? GROUP BY acao,grupo",
        (info["contexto"],grupo_validado(grupo)),
    ):
        if acao in STEPS and n>=2:
            projetos[acao].append((v+1)/(n+2))
    if any(len(projetos[a])<3 for a in STEPS):
        resposta["modo"]="sem_suporte_independente"
        return resposta
    medias={a:sum(projetos[a])/len(projetos[a]) for a in STEPS}
    outro=STEPS[1]
    resposta.update(modo="aprendizado_consultivo", escores=medias, grupos={a:len(projetos[a]) for a in STEPS})
    if medias[outro]-medias[base]>.15:
        resposta["sugestao"]=outro
    return resposta

def registrar(estado, db, grupo, acao, util):
    info=analisar(estado)
    if info["permitidas"]!=STEPS or acao not in STEPS or type(util) is not int or util not in (0,1):
        raise ValueError("Feedback exige checkpoint revisável e avaliação binária explícita.")
    grupo=grupo_validado(grupo)
    tid=estado.get("id")
    if not isinstance(tid,str) or not _ID.fullmatch(tid):
        raise ValueError("Checkpoint sem identidade nativa.")
    key=json.dumps((tid,info["passo"],info["mudanca"],info["prova_passo"],acao),separators=(",",":"))
    identidade=hashlib.sha256(key.encode()).hexdigest()
    with db:
        db.execute(_SCHEMA)
        cur=db.execute("INSERT OR IGNORE INTO revisoes_bim_v1 VALUES(?,?,?,?,?)",
                       (identidade,grupo,info["contexto"],acao,util))
    return cur.rowcount==1

def cli(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raiz",required=True,type=Path,help="Raiz autorizada da tarefa local do BIM.")
    p.add_argument("--tarefa",required=True,help="ID nativo de uma única tarefa.")
    p.add_argument("--memoria",type=Path,help="Banco exclusivo de avaliações; sem ele, baseline.")
    p.add_argument("--grupo",help="Código opaco do projeto; excluído da própria recomendação.")
    p.add_argument("--feedback",choices=STEPS,help="Registrar avaliação manual, sem executar a sugestão.")
    p.add_argument("--util",type=int,choices=(0,1))
    a=p.parse_args(argv)
    if (a.memoria is None)!=(a.grupo is None) or (a.feedback is None)!=(a.util is None) or (a.feedback and not a.memoria):
        p.error("Use memória e grupo juntos; feedback também exige --util.")
    try:
        estado=carregar(a.raiz,a.tarefa)
        if a.memoria is None:
            data=recomendar(estado)
        else:
            # No arbitrary SQLite files or task/workspace stores opened by the advisor.
            path=a.memoria
            if path.name!="bim-retomada-v1.sqlite3" or path.is_symlink() or path.parent.resolve(strict=True)!=path.parent.absolute() or path.resolve().is_relative_to(a.raiz.resolve()):
                raise ValueError("Use bim-retomada-v1.sqlite3 em pasta local exclusiva, fora da raiz das tarefas.")
            grupo_validado(a.grupo)
            if a.feedback:
                # Create only on explicit feedback, path not already redirected.
                with sqlite3.connect(path) as db:
                    data={"registrado":registrar(estado,db,a.grupo,a.feedback,a.util),"executa":False}
            elif path.exists():
                with sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True) as db:
                    data=recomendar(estado,db,a.grupo)
            else:
                data=recomendar(estado)
        print(json.dumps(data,ensure_ascii=False,sort_keys=True))
        return 0
    except (OSError,ValueError,sqlite3.Error):
        p.exit(2,"Revisão não disponível: checkpoint, memória ou parâmetros inválidos. Nenhuma tarefa foi executada.\n")

if __name__=="__main__":
    raise SystemExit(cli())
